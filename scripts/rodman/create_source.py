"""Author the original athlete body once; export only the saved scene thereafter.

Photographed head views are genuine Hangtime derivatives. Body, jersey lettering,
shoes and rigid fitting are new editable geometry, not a claimed arcade 3D rip.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import create_rig,RIG_NAME
from scripts.blitz_humanoid.export_model import export_model
from scripts.humanoid.scene import add_diagnostic


def material(name,color,path=None):
    mat=bpy.data.materials.new(name);mat.use_nodes=True;mat.diffuse_color=color
    bsdf=mat.node_tree.nodes['Principled BSDF'];bsdf.inputs['Base Color'].default_value=color
    if path:
        image=bpy.data.images.load(str(path),check_existing=False)
        image.colorspace_settings.name='sRGB';image.alpha_mode='STRAIGHT';image.pack()
        node=mat.node_tree.nodes.new('ShaderNodeTexImage');node.image=image
        node.interpolation='Closest';node.extension='EXTEND'
        mat.node_tree.links.new(node.outputs['Color'],bsdf.inputs['Base Color'])
    return mat


def mesh_object(name,vertices,faces,owner,rig,mats,uvs=None,indices=None):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[],faces);mesh.update()
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
    for mat in mats:mesh.materials.append(mat)
    obj.vertex_groups.new(name=owner).add(list(range(len(vertices))),1,'REPLACE')
    modifier=obj.modifiers.new('Rodman_native_rigid_skin','ARMATURE');modifier.object=rig
    modifier.use_deform_preserve_volume=False
    if indices:
        for polygon,index in zip(mesh.polygons,indices):polygon.material_index=index
    if uvs:
        layer=mesh.uv_layers.new(name='RodmanUV')
        for polygon in mesh.polygons:
            for loop in polygon.loop_indices:
                layer.data[loop].uv=uvs[mesh.loops[loop].vertex_index]
    return obj


def segment(name,owner,rig,start,end,sections,mat,sides=10):
    start,end=Vector(start),Vector(end);axis=end-start
    rotation=axis.to_track_quat('Z','Y');vertices=[];faces=[]
    for fraction,rx,ry in sections:
        for n in range(sides):
            angle=n*2*math.pi/sides
            vertices.append(tuple(start+axis*fraction+rotation@Vector((rx*math.sin(angle),ry*math.cos(angle),0))))
    for row in range(len(sections)-1):
        for n in range(sides):
            a=row*sides+n;b=row*sides+(n+1)%sides;c=b+sides;d=a+sides
            faces.extend(((a,b,c),(a,c,d)))
    for row,reverse in ((0,True),(len(sections)-1,False)):
        center=len(vertices);vertices.append(tuple(start+axis*sections[row][0]))
        for n in range(sides):
            a=row*sides+n;b=row*sides+(n+1)%sides
            faces.append((center,b,a) if reverse else (center,a,b))
    return mesh_object(name,vertices,faces,owner,rig,[mat])


def panel(name,owner,rig,coords,mat,back=False):
    # Authoring forward=-Y. UVs preserve the complete original text derivative.
    faces=[(0,1,2),(0,2,3)]
    if back:faces=[tuple(reversed(face)) for face in faces]
    return mesh_object(name,coords,faces,owner,rig,[mat],[(0,0),(1,0),(1,1),(0,1)])


def author(profile,textures):
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    rig=create_rig(profile)
    p=lambda name:rig.data.bones[name].matrix_local.translation.copy()
    skin=material('Rodman_original_body_skin',(.39,.205,.105,1))
    red=material('Rodman_Bulls_red',(.50,.006,.018,1))
    black=material('Rodman_uniform_black_trim',(.012,.014,.018,1))
    white=material('Rodman_shoes_and_socks',(.88,.90,.91,1))
    # A tapered, lean torso and straight limbs avoid oversized capsule muscles.
    segment('Rodman_original_skin_torso','spine',rig,(0,0,1.25),(0,0,1.63),
        [(0,.16,.095),(.25,.15,.10),(.65,.205,.112),(.90,.23,.10),(1,.17,.08)],skin,12)
    segment('Rodman_original_jersey','spine',rig,(0,0,1.255),(0,0,1.54),
        [(0,.168,.105),(.25,.160,.11),(.75,.203,.122),(1,.218,.112)],red,12)
    segment('Rodman_original_waistband','pelvis',rig,(0,0,1.16),(0,0,1.27),
        [(0,.169,.112),(1,.168,.108)],red,12)
    segment('Rodman_waist_trim','pelvis',rig,(0,0,1.235),(0,0,1.255),
        [(0,.171,.115),(1,.171,.115)],black,12)
    segment('Rodman_neck','neck',rig,p('neck')+Vector((0,0,-.015)),p('head')+Vector((0,0,.055)),
        [(0,.060,.055),(1,.058,.055)],skin)
    for side,sign in (('L',1),('R',-1)):
        upper,fore,hand=p('upper_arm.'+side),p('forearm.'+side),p('hand.'+side)
        segment('Rodman_lean_upper_arm_'+side,'upper_arm.'+side,rig,upper,fore,
            [(0,.067,.066),(.18,.073,.070),(.55,.067,.061),(1,.050,.049)],skin)
        segment('Rodman_forearm_'+side,'forearm.'+side,rig,fore,hand,
            [(0,.050,.049),(.25,.057,.052),(1,.036,.037)],skin)
        direction=(hand-fore).normalized()
        segment('Rodman_hand_'+side,'hand.'+side,rig,hand,hand+direction*.105,
            [(0,.039,.036),(.5,.045,.035),(1,.034,.025)],skin)
        thigh,shin,foot=p('thigh.'+side),p('shin.'+side),p('foot.'+side)
        segment('Rodman_athlete_thigh_'+side,'thigh.'+side,rig,thigh,shin,
            [(0,.085,.080),(.4,.076,.075),(1,.053,.052)],skin)
        segment('Rodman_Bulls_shorts_'+side,'thigh.'+side,rig,thigh+Vector((0,0,.08)),shin,
            [(0,.096,.102),(.52,.102,.096)],red)
        segment('Rodman_shorts_hem_'+side,'thigh.'+side,rig,thigh+Vector((0,0,.08)),shin,
            [(.49,.104,.098),(.53,.104,.098)],black)
        segment('Rodman_calf_'+side,'shin.'+side,rig,shin,foot,
            [(0,.052,.052),(.30,.064,.060),(.75,.041,.043),(1,.036,.036)],skin)
        segment('Rodman_white_sock_'+side,'shin.'+side,rig,shin,foot,
            [(.83,.044,.046),(1,.043,.044)],white)
        # Low-profile basketball shoe; every piece uses the native foot joint.
        segment('Rodman_basketball_shoe_'+side,'foot.'+side,rig,
            foot+Vector((0,.04,-.005)),foot+Vector((0,-.13,-.005)),
            [(0,.058,.050),(.65,.066,.045),(1,.055,.035)],white)
        segment('Rodman_shoe_black_sole_'+side,'foot.'+side,rig,
            foot+Vector((0,.045,-.036)),foot+Vector((0,-.135,-.036)),
            [(0,.058,.014),(.65,.066,.014),(1,.055,.012)],black)
        # Narrow tank straps leave natural skin shoulders visible.
        x=sign*.145
        panel('Rodman_tank_strap_'+side,'spine',rig,
            [(x-.025,-.112,1.515),(x+.025,-.112,1.515),(x+.025,-.070,1.622),(x-.025,-.070,1.622)],red)
    front=material('Rodman_original_BULLS91_lettering',(1,1,1,1),textures/'jersey_front.png')
    back=material('Rodman_original_RODMAN91_lettering',(1,1,1,1),textures/'jersey_back.png')
    panel('Rodman_front_jersey_number91','spine',rig,
        [(-.145,-.126,1.285),(.145,-.126,1.285),(.145,-.126,1.535),(-.145,-.126,1.535)],front)
    panel('Rodman_back_jersey_number91','spine',rig,
        [(.145,.126,1.285),(-.145,.126,1.285),(-.145,.126,1.535),(.145,.126,1.535)],back,True)
    head_mats=[material('Rodman_Hangtime_'+view,(1,1,1,1),textures/f'head_{view}.png')
               for view in ('front','side','back')]
    vertices=[];faces=[];uvs=[];indices=[];sides=16
    rows=[(1.697,.057,.063),(1.747,.095,.089),(1.835,.112,.105),(1.925,.102,.096),(1.974,.057,.052)]
    # Separate vertices per quad keep each photographed view's UV projection
    # explicit and editable at the side/front seam.
    for lower,upper in zip(rows,rows[1:]):
        for n in range(sides):
            angles=[(n-.5)*2*math.pi/sides,(n+.5)*2*math.pi/sides]
            middle=n*2*math.pi/sides;sector=0 if math.cos(middle)>.45 else 2 if math.cos(middle)<-.45 else 1
            base=len(vertices)
            for row,angle in ((lower,angles[0]),(lower,angles[1]),(upper,angles[1]),(upper,angles[0])):
                z,rx,ry=row;x=rx*math.sin(angle);y=-ry*math.cos(angle)
                vertices.append((x,y,z))
                u=(x/.224+.5) if sector==0 else (-x/.224+.5) if sector==2 else (-y/.21+.5)
                uvs.append((max(0,min(1,u)),(z-1.697)/.277))
            faces.extend(((base,base+1,base+2),(base,base+2,base+3)));indices.extend((sector,sector))
    mesh_object('Rodman_original_head_with_genuine_Hangtime_views',vertices,faces,'head',rig,head_mats,uvs,indices)
    hair=material('Rodman_Hangtime_green_hair_geometry',(.008,.64,.002,1))
    segment('Rodman_close_cropped_green_hair','head',rig,(0,0,1.935),(0,0,1.98),
        [(0,.104,.097),(.55,.078,.073),(1,.013,.012)],hair,16)
    action=add_diagnostic(rig);action.name='RODMAN_ARTICULATION_CHECK'
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis.identity()
    scene=bpy.context.scene;scene.render.fps=60;scene.frame_set(0)
    scene.unit_settings.system='METRIC'
    scene['rodman_body_origin']='original lean basketball body; not an extracted Hangtime model'
    scene['rodman_head_origin']='Midway Hangtime HDS9 photographed head views, archived revision7748fba'
    scene['rodman_pending_signature']='basketball handling, dunk/rebound/fire mechanics and custom acting'
    return rig


def main():
    p=argparse.ArgumentParser();p.add_argument('--profile',type=Path,required=True)
    p.add_argument('--donor',type=Path,required=True);p.add_argument('--textures',type=Path,required=True)
    p.add_argument('--blend',type=Path,required=True);p.add_argument('--stage',type=Path,required=True)
    p.add_argument('--create',action='store_true');a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    profile=load_profile(a.profile)
    if a.create:
        if a.blend.exists():raise FileExistsError('Preserve the existing authored Rodman scene')
        rig=author(profile,a.textures);a.blend.parent.mkdir(parents=True,exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(a.blend.resolve()))
    else:
        bpy.ops.wm.open_mainfile(filepath=str(a.blend.resolve()),load_ui=False)
        rig=bpy.data.objects.get(RIG_NAME)
    source_hash=hashlib.sha256(a.blend.read_bytes()).hexdigest()
    main,model,report=export_model(profile,rig,(a.donor/'main.bin').read_bytes(),(a.donor/'character.bin').read_bytes())
    a.stage.mkdir(parents=True,exist_ok=True)
    (a.stage/'main.bin').write_bytes(main);(a.stage/'character.bin').write_bytes(model)
    report.update(source_blend_sha256=source_hash,body_origin='new original athlete mesh',
        head_origin='actual archived Hangtime photographed views',custom_basketball_moves_implemented=False,
        live_gameplay_verified=False)
    (a.stage/'model-report.json').write_text(json.dumps(report,indent=2)+'\n')
    if hashlib.sha256(a.blend.read_bytes()).hexdigest()!=source_hash:raise RuntimeError('Export changed source')
    print(json.dumps({k:v for k,v in report.items() if k!='packed_triangles'}),flush=True)


if __name__=='__main__':main()
