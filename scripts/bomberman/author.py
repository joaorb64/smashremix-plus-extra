"""Author the supplied Hero mesh and restrained original motions on its native ABI."""
from pathlib import Path
import json
import math
import sys
import bpy
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'scripts/ssb64_model'))
from scripts.bomberman.prepare import PACKAGE,BASE,REFERENCE,SCALE,OBJECT_JOINTS,arm_fit
from scripts.bomberman.source_preview import setup_render,camera_at
import n64_panel as PANEL

SOURCE=PACKAGE/'source/Bomberman (Hero 64)'
OUT=ROOT/'artifacts/bomberman/fitted-review'
A=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
AI=A.inverted()

# Duration is in game ticks, including an explicit neutral/end key.
CLIPS={'IDLE':(120,True),'WALK':(64,True),'RUN':(32,True),'DASH':(16,False),
       'BRAKE':(16,False),'TURN':(12,False),'RUN_TURN':(18,False),
       'JUMP_SQUAT':(4,False),'JUMP':(28,False),'JUMP_AERIAL':(24,False),'FALL':(30,True),
       'LAND':(12,False),'CROUCH_DOWN':(7,False),'CROUCH':(60,True),'CROUCH_UP':(7,False),
       'NSP_GROUND':(28,False),'NSP_AIR':(28,False),'DSP_GROUND':(26,False),'DSP_AIR':(26,False),'KICK_GROUND':(26,False),
       'USP_GROUND':(52,False),'USP_AIR':(52,False),'FALL_SPECIAL':(30,True),'LAND_SPECIAL':(18,False),
       'JAB1':(18,False),'JAB2':(22,False),'JAB3':(28,False),'DASH_ATTACK':(32,False),
       'FTILT':(26,False),'UTILT':(28,False),'DTILT':(26,False),'FSMASH':(38,False),
       'USMASH':(40,False),'DSMASH':(42,False),'NAIR':(32,False),'FAIR':(36,False),
       'BAIR':(32,False),'UAIR':(34,False),'DAIR':(38,False),'GRAB':(28,False),
       'THROW_F':(36,False),'THROW_B':(40,False),'HURT':(24,False),'DIZZY':(64,True),
       'TAUNT':(72,False),'VICTORY':(90,False),'LOSE':(60,True),'ENTRY':(45,False)}


def envelope(t,start,peak,end):
    if t<=start or t>=end:return 0.
    q=(t-start)/(peak-start) if t<peak else (end-t)/(end-peak)
    return q*q*(3-2*q)


def motion(name,t,end):
    """World-axis rotation deltas, root offset; compact silhouettes, no idle thrash."""
    r={};root=[0.,0.,0.]
    def rot(j,x=0,y=0,z=0):r[j]=(x,y,z)
    # Small elbow bend establishes a ready silhouette without a fighting bounce.
    rot(5,.06);rot(11,.06)
    if name=='IDLE':
        rot(4,0,0,.012*math.sin(2*math.pi*t/end));rot(10,0,0,-.012*math.sin(2*math.pi*t/end))
    elif name in ('WALK','RUN','DASH'):
        amp=.42 if name=='WALK' else .64
        phase=2*math.pi*t/(64 if name=='WALK' else 32)
        q=math.sin(phase)
        rot(15,amp*q);rot(20,-amp*q)
        rot(16,-.45*max(0,-q));rot(21,-.45*max(0,q))
        rot(4,-amp*.45*q);rot(10,amp*.45*q)
        root[1]=1.4*(1-math.cos(phase*2))
        rot(2,.06 if name!='WALK' else .025)
    elif name in ('BRAKE','TURN','RUN_TURN'):
        k=envelope(t,0,end*.35,end);rot(2,-.10*k);rot(15,.12*k);rot(20,-.10*k)
    elif name in ('JUMP_SQUAT','LAND','LAND_SPECIAL','CROUCH_DOWN','CROUCH','CROUCH_UP'):
        if name=='CROUCH':k=1.
        elif name=='CROUCH_DOWN':k=t/end
        elif name=='CROUCH_UP':k=1-t/end
        else:k=math.sin(math.pi*t/end)
        bend=.70 if name.startswith('CROUCH') else .50
        rot(15,bend*k);rot(20,bend*k);rot(16,-2*bend*k);rot(21,-2*bend*k)
        rot(18,bend*k);rot(23,bend*k);rot(2,.08*k)
    elif name in ('JUMP','JUMP_AERIAL','FALL','FALL_SPECIAL'):
        k=1 if name.startswith('FALL') else math.sin(math.pi*t/end)
        rot(4,-.15*k,0,.10*k);rot(10,-.15*k,0,-.10*k)
        rot(15,.10*k);rot(20,.04*k);rot(16,-.16*k);rot(21,-.08*k)
    elif name.startswith('NSP'):
        wind=envelope(t,0,5,10);release=envelope(t,5,9,23)
        rot(10,-.90*wind+1.02*release,0,-.13*release);rot(11,.45*wind+.18*release)
        rot(2,-.06*wind+.06*release)
    elif name=='KICK_GROUND':
        k=envelope(t,0,9,end-1);rot(15,.88*k);rot(16,-.12*k)
        rot(2,-.05*k);rot(4,0,0,.10*k);rot(10,0,0,-.10*k)
    elif name.startswith('DSP'):
        k=envelope(t,0,9,24);root[1]=-12*k;rot(2,.18*k)
        rot(10,.54*k,0,-.10*k);rot(11,.25*k);rot(15,.50*k);rot(20,.50*k);rot(16,-1.*k);rot(21,-1.*k)
        rot(18,.50*k);rot(23,.50*k)
    elif name.startswith('USP'):
        k=envelope(t,0,10,end);rot(4,-.12*k,0,.32*k);rot(10,-.12*k,0,-.32*k)
        rot(15,.12*k);rot(20,.12*k);rot(16,-.14*k);rot(21,-.14*k);rot(2,-.04*k)
    elif name in ('JAB1','JAB2','JAB3','FTILT','UTILT','FSMASH','USMASH','GRAB','THROW_F','THROW_B'):
        peak={'JAB1':5,'JAB2':7,'JAB3':9,'FTILT':8,'UTILT':9,'FSMASH':14,'USMASH':13,'GRAB':8,'THROW_F':14,'THROW_B':17}[name]
        k=envelope(t,1,peak,end-2)
        arm=4 if name=='JAB2' else 10
        angle=1.4 if name in ('UTILT','USMASH') else 1.05
        rot(arm,angle*k,0,(-.18 if arm==10 else .18)*k)
        rot(11 if arm==10 else 5,.42*k)
        rot(2,.06*k,.14*k if name=='THROW_B' else .04*k)
    elif name=='DAIR':
        tuck=envelope(t,0,7,13);stamp=envelope(t,8,13,23)
        rot(15,.90*tuck+.05*stamp);rot(16,-1.65*tuck)
        rot(4,0,0,.10*stamp);rot(10,0,0,-.10*stamp);rot(2,.06*stamp)
    elif name in ('DTILT','DSMASH','DASH_ATTACK','NAIR','FAIR','BAIR','UAIR'):
        peak={'DTILT':8,'DSMASH':14,'DASH_ATTACK':10,'NAIR':9,'FAIR':12,'BAIR':10,'UAIR':10,'DAIR':13}[name]
        k=envelope(t,1,peak,end-3)
        leg=20 if name in ('BAIR','DSMASH') else 15
        angle=-1.10 if name=='BAIR' else 1.28 if name=='UAIR' else .55 if name=='DTILT' else .95
        rot(leg,angle*k);rot(16 if leg==15 else 21,-.12*k)
        rot(2,-.10*k);rot(4,0,0,.10*k);rot(10,0,0,-.10*k)
        if name=='DSMASH':
            rot(20,.95*envelope(t,1,14,22));rot(21,-.30*envelope(t,1,14,22))
            rot(15,.85*envelope(t,18,25,38));rot(16,-.30*envelope(t,18,25,38))
    elif name in ('HURT','DIZZY'):
        k=envelope(t,0,5,end) if name=='HURT' else .3*math.sin(2*math.pi*t/end)
        rot(2,-.18*k,0,.08*k);rot(8,.08*k)
    elif name in ('TAUNT','VICTORY','LOSE','ENTRY'):
        k=envelope(t,4,end*.45,end-5)
        if name=='LOSE':rot(2,.14);rot(8,.1);root[1]=-4
        elif name=='ENTRY':rot(8,.10*k)
        else:rot(10,0,0,-.65*k);rot(11,-.25*k);rot(8,0,.10*k,0)
    # Positive worldX raises a downward limb BACKWARD. Source forward is+Z;
    # torso/head axes point upward and deliberately retain their lean sign.
    for joint in (4,5,6,10,11,12,15,16,18,20,21,23):
        if joint in r:r[joint]=(-r[joint][0],r[joint][1],r[joint][2])
    from scripts.bomberman.grounding import GROUND,plant
    if name in GROUND:root=plant(r,root)
    return r,root


def main():
    bpy.ops.wm.open_mainfile(filepath=str(REFERENCE/'model.blend'),load_ui=False)
    scene=bpy.context.scene
    rig=next(o for o in scene.objects if o.type=='ARMATURE' and o.name=='fighter')
    # Keep ABI metadata and bones, replace every donor presentation mesh.
    for obj in list(bpy.data.objects):
        if obj.type=='MESH':bpy.data.objects.remove(obj,do_unlink=True)
    for action in list(bpy.data.actions):bpy.data.actions.remove(action)
    rig.animation_data_clear()
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    bpy.ops.wm.obj_import(filepath=str(SOURCE/'Bomberman (T-Pose).obj'),forward_axis='NEGATIVE_Z',up_axis='Y')
    imported=[o for o in bpy.context.selected_objects if o.type=='MESH']
    c0=bpy.data.collections['Costume 0']
    inventory=[]
    face=None
    for obj in imported:
        suffix=obj.name.removeprefix('Shape_IndexedFaceSet')
        joint=OBJECT_JOINTS[suffix]
        side=1 if joint in (4,5,6) else -1 if joint in (10,11,12) else 0
        obj['bomberman_source_object']=obj.name
        obj['bomberman_sprite']=suffix in ('.006','.009','.016')
        for v in obj.data.vertices:
            source=AI@(obj.matrix_world@v.co)
            p=arm_fit(tuple(source[:3]),side)*SCALE
            v.co=A@Vector(p)
        obj.matrix_world=Matrix.Identity(4)
        for coll in list(obj.users_collection):coll.objects.unlink(obj)
        c0.objects.link(obj)
        obj.name=f'hi_j{joint:02d}_'+suffix.replace('.','piece')
        obj.vertex_groups.clear();group=obj.vertex_groups.new(name=f'joint_{joint:02d}')
        group.add(list(range(len(obj.data.vertices))),1.,'REPLACE')
        mod=obj.modifiers.new('Native rigid owner','ARMATURE');mod.object=rig
        # Imported MTL sends normal shoes to the blue shocked variant. Correct
        # fitted material only; retain every original input byte in source/.
        for mat in obj.data.materials:
            mat.use_backface_culling=False
            mat['n64_format']='RGBA16';mat['n64_lighting']='on'
            for node in mat.node_tree.nodes:
                if node.type!='TEX_IMAGE':continue
                filename=Path(bpy.path.abspath(node.image.filepath)).name
                mat.name={'Face.png':'BombermanBody','Buckle.png':'BombermanBuckle','Shoes.png':'BombermanBoots','Balls.png':'BombermanBalls'}[filename]
                if filename=='Shoes.png':node.image=bpy.data.images.load(str(SOURCE/'Shoes.png'),check_existing=True)
                node.image.pack();node.image.filepath=str(SOURCE/filename)
                node.interpolation='Closest'
                bsdf=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
                mat.node_tree.links.new(node.outputs['Alpha'],bsdf.inputs['Alpha'])
                if filename=='Balls.png':mat['n64_state']='F9000000 00000008; E2001E01 00000001; E2001300 00001000'
                if filename=='Face.png':face=mat
        inventory.append(dict(source=obj['bomberman_source_object'],joint=joint,triangles=len(obj.data.polygons),sprite=bool(obj['bomberman_sprite'])))
    assert sum(x['triangles'] for x in inventory)==292
    low=bpy.data.collections['Low detail']
    for obj in imported:
        copy=obj.copy();copy.data=obj.data
        copy.name=obj.name.replace('hi_','lo_',1)
        low.objects.link(copy)
    # Reuse full source image/UV contract. Same original face shading is present
    # on torso/limbs; put the expression list only on the head's material copy.
    head_material=face.copy();head_material.name='BombermanFace'
    for obj in imported:
        if obj.vertex_groups[0].name!='joint_08':continue
        for i,mat in enumerate(obj.data.materials):
            if mat==face:obj.data.materials[i]=head_material
    face_files=['Face.png','Faces/Eyes closed.png','Faces/Pain.png','Faces/Scared.png',
                'Faces/knocked1.png','Faces/Knocked2.png','Faces/Knocked3.png','Faces/Knocked4.png',
                'Faces/Death.png','Faces/Happy.png','Faces/serious.png']
    for i,file in enumerate(face_files):
        node=PANEL.frame_node(head_material,'Frame',i)
        node.image=bpy.data.images.load(str(SOURCE/file),check_existing=True);node.image.pack()
    rig.data['n64_texpart_0_joint']='joint_08'
    rig.data['n64_texpart_0_hi']=0;rig.data['n64_texpart_0_lo']=0
    from scripts.bomberman.jet_model import add_jet
    add_jet(rig)
    # New own material order is explicitly face first on the head.
    scene['n64_export_dir']=str(REFERENCE)
    # All source actions have explicit complete tracks and fixed native order.
    for name,(end,loop) in CLIPS.items():
        action=bpy.data.actions.new('BOMBERMAN_'+name);action.use_fake_user=True
        action['bomberman_native_slot']=name;action['bomberman_loop']=loop;action['bomberman_ticks']=end
        rig.animation_data_create().action=action
        for t in range(end+1):
            r,root=motion(name,t,end)
            for bone in rig.pose.bones:
                bone.rotation_mode='QUATERNION'
                bone.matrix_basis=Matrix.Identity(4)
                if not bone.name.startswith('joint_'):continue
                idx=int(bone.name[-2:])
                if idx in r:
                    rx,ry,rz=r[idx]
                    D=Matrix.Rotation(rz,3,'Z')@Matrix.Rotation(ry,3,'Y')@Matrix.Rotation(rx,3,'X')
                    B=bone.bone.matrix_local.to_3x3().normalized()
                    bone.rotation_mode='QUATERNION'
                    bone.rotation_quaternion=(B.inverted()@A.to_3x3()@D@AI.to_3x3()@B).to_quaternion()
                if idx==0:
                    B=bone.bone.matrix_local.to_3x3().normalized()
                    bone.location=B.inverted()@A.to_3x3()@Vector(root)
                bone.keyframe_insert('location',frame=t,group=bone.name)
                bone.keyframe_insert('rotation_quaternion',frame=t,group=bone.name)
                bone.keyframe_insert('scale',frame=t,group=bone.name)
        action['n64_flags']='00000001';action['n64_loop']=loop
    rig.animation_data.action=bpy.data.actions['BOMBERMAN_IDLE'];scene.frame_set(0)
    scene['bomberman_source_inventory']=json.dumps(inventory)
    scene['bomberman_expression_files']=json.dumps(face_files)
    scene['bomberman_pass']='source base and intentional motion; native compatibility pending'
    # Review with original pixels and corrected normal material bindings.
    for obj in list(scene.objects):
        if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    setup_render(scene)
    for light in [o for o in scene.objects if o.type=='LIGHT']:
        light.location*=SCALE;light.data.energy*=SCALE*SCALE;light.data.size*=SCALE
        light.data.cutoff_distance=10000
    scene.camera.data.clip_end=10000
    OUT.mkdir(parents=True,exist_ok=True)
    for name,pos in [('front',(0,-8*SCALE,1.75*SCALE)),('side',(8*SCALE,0,1.75*SCALE)),('three-quarter',(5*SCALE,-8*SCALE,3.6*SCALE))]:
        camera_at(pos,(0,0,1.75*SCALE),4.1*SCALE)
        scene.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(PACKAGE/'bomberman.blend'))
    (OUT/'authoring.json').write_text(json.dumps(dict(actions=CLIPS,source_inventory=inventory,expression_files=face_files),indent=2)+'\n')


if __name__=='__main__':main()
