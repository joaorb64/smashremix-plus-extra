"""One-time gamekorp mesh fit plus original spear/shield; export saved source.

The acquired OBJ has no rig/animation. This explicit anatomy calibration and
budget reduction is a reversible first pass, not a preserved source skeleton.
"""
from __future__ import annotations
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import create_rig,RIG_NAME,runtime_world_matrices
from scripts.blitz_humanoid.export_model import export_model
from scripts.humanoid.scene import add_diagnostic
from scripts.achilles.obj_source import read_obj


def owner_for(point):
    x,y,z=point;side='L' if x>0 else 'R'
    if y>85:return 'head'
    if abs(x)>14 and y>47:
        return ('hand.' if abs(x)>33.5 else 'forearm.' if abs(x)>24 else 'upper_arm.')+side
    if y>82:return 'neck'
    if y>61:return 'spine'
    if y>47:return 'pelvis'
    if y<6:return 'foot.'+side
    if y<28:return 'shin.'+side
    return 'thigh.'+side


def interpolate(value,keys):
    a,b=next(((a,b) for a,b in zip(keys,keys[1:]) if a[0]<=value<=b[0]),
        keys[:2] if value<keys[0][0] else keys[-2:])
    fraction=(value-a[0])/(b[0]-a[0])
    return a[1]*(1-fraction)+b[1]*fraction


def fitter(rig):
    target={bone.name:bone.matrix_local.translation.copy() for bone in rig.data.bones}
    heights=[(0,.015),(6,target['foot.L'].z),(28,target['shin.L'].z),(51,target['thigh.L'].z),
        (60,target['pelvis'].z),(83,target['neck'].z),(87,target['head'].z),(110,2.10)]
    def fit(point):
        x,y,z=point;side='L' if x>0 else 'R';sign=1 if x>0 else -1
        if abs(x)>14 and y>47 and y<85:
            hand=target['hand.'+side]
            end=hand+(hand-target['forearm.'+side]).normalized()*.11
            controls=[(14,target['upper_arm.'+side]),(25,target['forearm.'+side]),(34,hand),(38,end)]
            center=interpolate(abs(x),controls)
            source_y=interpolate(abs(x),[(14,79),(25,66),(34,53),(38,49)])
            # Rotate the source arm's width direction into the native lowered
            # arm plane. Shared source points always receive the same fit.
            rotation=Vector((sign*11,0,-13)).normalized().rotation_difference(
                (target['forearm.'+side]-target['upper_arm.'+side]).normalized())
            return center+rotation@Vector((0,-z*.018,(y-source_y)*.018))
        if y<51:
            center=interpolate(y,[(6,target['foot.'+side]),(28,target['shin.'+side]),(51,target['thigh.'+side])])
            source_x=interpolate(y,[(6,14.5),(28,11),(51,7.5)])
            return Vector((center.x+(x-sign*source_x)*.018,center.y-z*.018,interpolate(y,heights)))
        depth=target['neck'].y*max(0,min(1,(y-51)/32))
        return Vector((x*.018,depth-z*.018,interpolate(y,heights)))
    return fit


def clip(poly,axis,bound,lower):
    result=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        va,vb=a[1][axis],b[1][axis]
        inside_a=va>=bound-1e-10 if lower else va<=bound+1e-10
        inside_b=vb>=bound-1e-10 if lower else vb<=bound+1e-10
        if inside_a:result.append(a)
        if inside_a!=inside_b:
            fraction=(bound-va)/(vb-va)
            result.append((a[0].lerp(b[0],fraction),a[1].lerp(b[1],fraction)))
    return result


def texture_materials(folder):
    result=[]
    for row in range(4):
        for col in range(4):
            path=folder/f'body_{col}_{row}.png';image=bpy.data.images.load(str(path),check_existing=False)
            image.colorspace_settings.name='sRGB';image.alpha_mode='STRAIGHT';image.pack()
            mat=bpy.data.materials.new('Achilles_gamekorp_'+path.stem);mat.use_nodes=True
            tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=image
            tex.interpolation='Closest';tex.extension='EXTEND'
            mat.node_tree.links.new(tex.outputs['Color'],mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
            result.append(mat)
    return result


def mesh_object(name,vertices,faces,owners,rig,mats,face_uv=None,material_ids=None):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[],faces);mesh.update()
    for mat in mats:mesh.materials.append(mat)
    if face_uv:
        layer=mesh.uv_layers.new(name='AchillesUV')
        for polygon,uv,material in zip(mesh.polygons,face_uv,material_ids):
            polygon.material_index=material
            for loop,value in zip(polygon.loop_indices,uv):layer.data[loop].uv=value
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
    for owner in sorted(set(owners)):
        obj.vertex_groups.new(name=owner).add([i for i,name in enumerate(owners) if name==owner],1,'REPLACE')
    mod=obj.modifiers.new('Achilles_native_rigid_skin','ARMATURE');mod.object=rig
    mod.use_deform_preserve_volume=False
    return obj


def import_body(profile,rig,source,textures):
    parsed=read_obj(source/'mesh.obj');lock=json.loads(Path(__file__).with_name('source-lock.json').read_text())
    if parsed['sha256']!=lock['files']['mesh.obj']['sha256']:raise ValueError('Body differs from source lock')
    fit=fitter(rig);groups=defaultdict(list)
    for face in parsed['faces']:
        source_points=[Vector(parsed['vertices'][v]) for v,uv in face['corners']]
        center=sum(source_points,Vector())/3;owner=owner_for(center)
        records=[]
        for point,(_,uv) in zip(source_points,face['corners']):
            if uv is None:raise ValueError('Source OBJ lacks a texture coordinate')
            records.append((fit(point),Vector(parsed['uvs'][uv])))
        groups[owner].append(records)
    mats=texture_materials(textures);records=[];reduction=[]
    total=len(parsed['faces'])
    for owner,triangles in groups.items():
        vertices=[];faces=[];face_uv=[];dedup={}
        for triangle in triangles:
            face=[]
            for point,uv in triangle:
                key=tuple(round(v,7) for v in (*point,*uv))
                if key not in dedup:dedup[key]=len(vertices);vertices.append(tuple(point))
                face.append(dedup[key])
            faces.append(face);face_uv.append([uv for p,uv in triangle])
        obj=mesh_object('Achilles_temporary_'+owner,vertices,faces,[owner]*len(vertices),rig,mats,
            face_uv,[0]*len(faces))
        # Remove skin while reducing the rest mesh, then replace with the single
        # native Armature modifier after constructing the final UV-clipped mesh.
        obj.modifiers.clear();bpy.context.view_layer.objects.active=obj;obj.select_set(True)
        budget=max(20,round(1700*len(triangles)/total))
        if len(triangles)>budget:
            modifier=obj.modifiers.new('One_time_native_budget','DECIMATE')
            modifier.ratio=budget/len(triangles);modifier.use_collapse_triangulate=True
            bpy.ops.object.modifier_apply(modifier=modifier.name)
        triangulate=obj.modifiers.new('Triangulate','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=triangulate.name)
        reduction.append(dict(owner=owner,source_triangles=len(triangles),reduced_triangles=len(obj.data.polygons)))
        for polygon in obj.data.polygons:
            triangle=[(obj.data.vertices[obj.data.loops[i].vertex_index].co.copy(),
                       obj.data.uv_layers.active.data[i].uv.copy()) for i in polygon.loop_indices]
            for row in range(4):
                for col in range(4):
                    clipped=triangle
                    for axis,bound,lower in ((0,col/4,True),(0,(col+1)/4,False),(1,row/4,True),(1,(row+1)/4,False)):
                        clipped=clip(clipped,axis,bound,lower)
                        if len(clipped)<3:break
                    for i in range(1,len(clipped)-1):
                        poly=[clipped[0],clipped[i],clipped[i+1]]
                        records.append((owner,[p for p,uv in poly],[(uv.x*4-col,uv.y*4-row) for p,uv in poly],(3-row)*4+col))
        bpy.data.objects.remove(obj,do_unlink=True)
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4()
    local={j['name']:w.inverted()@conversion for j,w in zip(profile['joints'],runtime_world_matrices(profile))}
    points=[];owners=[];faces=[];face_uv=[];material_ids=[];dropped=0
    for owner,triangle,uv,material in records:
        packed=[Vector(tuple(round(v) for v in local[owner]@p)) for p in triangle]
        if (packed[1]-packed[0]).cross(packed[2]-packed[0]).length_squared==0:dropped+=1;continue
        start=len(points);points.extend(tuple(p) for p in triangle);owners.extend([owner]*3)
        faces.append((start,start+1,start+2));face_uv.append(uv);material_ids.append(material)
    mesh_object('Achilles_actual_gamekorp_body',points,faces,owners,rig,mats,face_uv,material_ids)
    return dict(original_vertices=len(parsed['vertices']),original_triangles=total,
        reduced_regions=reduction,uv_clipped_triangles=len(records),native_body_triangles=len(faces),
        quantization_degenerates_removed=dropped,source_rig_available=False,
        fit='explicit first-pass source anatomy calibration, native26 rest transforms unchanged',
        source_body='gamekorp CC0 Achilles OBJ and diffuse',props='new original spear and shield geometry')


def solid(name,color):
    mat=bpy.data.materials.new(name);mat.use_nodes=True;mat.diffuse_color=color
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=color
    return mat


def tube(name,owner,rig,start,end,radius,mat,sides=10):
    start,end=Vector(start),Vector(end);axis=end-start;rotation=axis.to_track_quat('Z','Y')
    vertices=[];faces=[]
    for center in (start,end):
        for n in range(sides):
            angle=n*2*math.pi/sides
            vertices.append(tuple(center+rotation@Vector((radius*math.cos(angle),radius*math.sin(angle),0))))
    for n in range(sides):
        nxt=(n+1)%sides;faces.extend(((n,nxt,nxt+sides),(n,nxt+sides,n+sides)))
    vertices.extend((tuple(start),tuple(end)))
    for n in range(sides):
        nxt=(n+1)%sides;faces.extend(((2*sides,nxt,n),(2*sides+1,n+sides,nxt+sides)))
    return mesh_object(name,vertices,faces,[owner]*len(vertices),rig,[mat])


def authored_props(rig):
    bronze=solid('Achilles_original_bronze_props',(.47,.265,.075,1))
    wood=solid('Achilles_original_wood_shaft',(.16,.075,.028,1))
    dark=solid('Achilles_original_shield_inset',(.09,.055,.018,1))
    hand=rig.data.bones['hand.R'].matrix_local.translation.copy()
    base=hand+Vector((0,-.025,-.60));top=hand+Vector((0,-.025,1.00))
    tube('Achilles_original_right_spear_shaft','hand.R',rig,base,top,.014,wood,8)
    # Leaf spearhead: clearly visible geometry only, no added weapon hitbox.
    center=top+Vector((0,0,.055));vertices=[tuple(top+Vector((0,0,-.025))),
        tuple(center+Vector((-.047,0,0))),tuple(top+Vector((0,0,.205))),
        tuple(center+Vector((.047,0,0))),tuple(center+Vector((0,-.014,0))),tuple(center+Vector((0,.014,0)))]
    faces=[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(1,0,5),(2,1,5),(3,2,5),(0,3,5)]
    mesh_object('Achilles_original_leaf_spearhead',vertices,faces,['hand.R']*6,rig,[bronze])
    center=rig.data.bones['hand.L'].matrix_local.translation+Vector((0,-.09,.10))
    # Convex circular shield follows the left hand under inherited animations.
    vertices=[tuple(center+Vector((0,-.07,0)))];faces=[];sides=24
    for radius,depth in ((.07,-.065),(.24,-.025),(.275,0)):
        for n in range(sides):
            angle=n*2*math.pi/sides;vertices.append(tuple(center+Vector((radius*math.cos(angle),depth,radius*math.sin(angle)))))
    for n in range(sides):faces.append((0,1+n,1+(n+1)%sides))
    for row in range(2):
        for n in range(sides):
            a=1+row*sides+n;b=1+row*sides+(n+1)%sides;c=b+sides;d=a+sides
            faces.extend(((a,d,c),(a,c,b)))
    back_center=len(vertices);vertices.append(tuple(center+Vector((0,.012,0))))
    for n in range(sides):faces.append((back_center,49+(n+1)%sides,49+n))
    obj=mesh_object('Achilles_original_left_round_shield',vertices,faces,['hand.L']*len(vertices),rig,[bronze,dark])
    for poly in obj.data.polygons:poly.material_index=1 if 24<=poly.index<72 or poly.index>=120 else 0
    return dict(spear_owner='hand.R',shield_owner='hand.L',weapon_hitboxes_implemented=False,
        shield_reflector_implemented=False)


def main():
    p=argparse.ArgumentParser();p.add_argument('--profile',type=Path,required=True)
    p.add_argument('--source',type=Path,required=True);p.add_argument('--textures',type=Path,required=True)
    p.add_argument('--donor',type=Path,required=True);p.add_argument('--stage',type=Path,required=True)
    p.add_argument('--blend',type=Path,required=True);p.add_argument('--create',action='store_true')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);profile=load_profile(a.profile)
    if a.create:
        if a.blend.exists():raise FileExistsError('Preserve the authored Achilles scene')
        bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
        rig=create_rig(profile);report=import_body(profile,rig,a.source,a.textures)
        report['authored_props']=authored_props(rig)
        action=add_diagnostic(rig);action.name='ACHILLES_ARTICULATION_CHECK';rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis.identity()
        scene=bpy.context.scene;scene['achilles_import_report']=json.dumps(report)
        scene['achilles_asset_origin']='gamekorp CC0 body/diffuse; original spear/shield; no source rig or motions'
        scene['achilles_pending_signatures']='damage-linked strength/red anger; DownB reflection; NeutralB charging spear; Marth-like spear A attacks'
        scene.render.fps=60;scene.frame_set(0);scene.unit_settings.system='METRIC'
        a.blend.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(a.blend.resolve()))
    else:
        bpy.ops.wm.open_mainfile(filepath=str(a.blend.resolve()),load_ui=False)
        rig=bpy.data.objects[RIG_NAME];report=json.loads(bpy.context.scene['achilles_import_report'])
    before=hashlib.sha256(a.blend.read_bytes()).hexdigest()
    main,model,export=export_model(profile,rig,(a.donor/'main.bin').read_bytes(),(a.donor/'character.bin').read_bytes())
    a.stage.mkdir(parents=True,exist_ok=True);(a.stage/'main.bin').write_bytes(main);(a.stage/'character.bin').write_bytes(model)
    export.update(source_blend_sha256=before,import_report=report,custom_signature_mechanics_implemented=False,live_gameplay_verified=False)
    (a.stage/'model-report.json').write_text(json.dumps(export,indent=2)+'\n')
    if hashlib.sha256(a.blend.read_bytes()).hexdigest()!=before:raise RuntimeError('Export changed source')
    print(json.dumps({k:v for k,v in export.items() if k!='packed_triangles'}),flush=True)


if __name__=='__main__':main()
