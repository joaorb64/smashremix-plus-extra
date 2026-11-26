"""Author editable weapon/mount FK Actions on the reviewed sourced-prop candidate.

Keeps the original warrior, native26 profile, idle, source horse rigs/Run and
adapted source cart surfaces. World charge/recovery movement is engine-owned.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.blitz.create_actions import _pose_two_link
from scripts.cu_chulainn.author_vehicle import snapshot
from scripts.cu_chulainn.geometry import Geometry
from scripts.cu_chulainn.signature_data import TIMINGS


def scalar(frame,knots):
    for (a,x),(b,y) in zip(knots,knots[1:]):
        if a<=frame<=b:
            u=(frame-a)/(b-a);u=u*u*(3-2*u);return x+(y-x)*u
    return knots[0][1] if frame<knots[0][0] else knots[-1][1]


def blended(matrix,weight):
    loc,rot,scale=matrix.decompose()
    return Matrix.LocRotScale(loc*weight,Matrix.Identity(4).to_quaternion().slerp(rot,weight),Vector((1,1,1)).lerp(scale,weight))


def sword(rig):
    geometry=Geometry();owner='hand.R';grip=rig.data.bones[owner].head_local+Vector((0,-.018,0))
    materials=[bpy.data.materials['Iron'],bpy.data.materials['Bronze'],bpy.data.materials['Leather']]
    geometry.limb(owner,grip+Vector((0,0,-.10)),grip+Vector((0,0,.085)),.024,.024,2,sides=6)
    geometry.ellipsoid(owner,grip+Vector((0,0,-.115)),(.035,.03,.025),1,sides=6,rings=2)
    geometry.box(owner,grip+Vector((0,0,.095)),(.13,.027,.024),1)
    points=[grip+Vector((x,y,z)) for x,y,z in ((-.048,0,.12),(0,-.015,.12),(.048,0,.12),(0,.015,.12),
        (-.035,0,.67),(0,-.012,.67),(.035,0,.67),(0,.012,.67),(0,0,.83))]
    faces=[(i,(i+1)%4,(i+1)%4+4) for i in range(4)]+[(i,(i+1)%4+4,i+4) for i in range(4)]+[(i+4,(i+1)%4+4,8) for i in range(4)]
    geometry.add(owner,points,faces,0);obj=geometry.save('CuChulainnCruadin',rig,materials,'Original authored double-edged sword interpretation; no game-source prop claim')
    obj['cu_native_prop']='sword';obj['visual_prop']='sword';obj['owner_joint']=owner;obj.hide_render=True
    return obj


def build_action(profile,rig,slot,mounted):
    duration,markers=TIMINGS[slot];scene=bpy.context.scene
    action=bpy.data.actions.new('CUCHULAINN_'+slot);action.use_fake_user=True;poses=[]
    rest={name:bone.head_local.copy() for name,bone in rig.data.bones.items()}
    rig.animation_data.action=None
    for frame in range(duration+1):
        scene.frame_set(frame)
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        if slot.startswith('MOUNT_') and slot!='MOUNT_AIR_WHIFF':
            weight=(scalar(frame,[(0,0),(6,1),(20,1)]) if slot=='MOUNT_START' else
                    1 if slot=='MOUNT_RUN' else scalar(frame,[(0,1),(8,1),(24,0)]))
            for bone in rig.pose.bones:bone.matrix_basis=blended(mounted[bone.name],weight)
        else:
            peak=math.sin(math.pi*frame/duration)**2
            if slot.startswith('SPEAR'):
                weight=scalar(frame,[(0,0),(5,.6),(9,1),(16,1),(duration,0)])
                wind=scalar(frame,[(0,0),(6,1),(12,0),(duration,0)])
                spine=rig.pose.bones['spine'];spine.rotation_mode='XYZ';spine.rotation_euler.y=.12*weight
                bpy.context.view_layer.update()
                for side,sign in (('L',1),('R',-1)):
                    hand=rig.pose.bones['hand.'+side];target=(rest[hand.name].lerp(Vector((-.25,.12,1.58)) if wind>.5 else Vector((-.25,-.59,1.43)),weight)
                        if side=='R' else rest[hand.name].lerp(Vector((.27,-.23,1.36)),weight))
                    if side=='R':
                        # Continuous windup->extension, exact identical G/A release.
                        target=rest[hand.name].lerp(Vector((-.25,-.59+.70*wind,1.43+.15*wind)),weight)
                        rot=Matrix.Identity(4).to_quaternion().slerp((Matrix.Rotation(math.pi/2,4,'Y')@Matrix.Rotation(math.pi/2,4,'X')).to_quaternion(),weight)
                        rotation=rot@hand.bone.matrix_local.to_quaternion()
                    else:rotation=hand.bone.matrix_local.to_quaternion()
                    if weight>0:_pose_two_link(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,target,(sign,.3,-.4),rotation)
            elif slot.startswith('SWORD'):
                weight=scalar(frame,[(0,0),(5,.5),(9,1),(20,1),(duration,0)])
                hand=rig.pose.bones['hand.R'];target=rest['hand.R'].lerp(Vector((-.16,-.18,2.03)),weight)
                if weight>0:_pose_two_link(rig,'upper_arm.R','forearm.R','hand.R',target,(-1,-.25,.1),hand.bone.matrix_local.to_quaternion())
                _pose_two_link(rig,'upper_arm.L','forearm.L','hand.L',rest['hand.L'].lerp(Vector((.28,-.25,1.38)),weight),(1,.25,-.5)) if weight>0 else None
            elif slot in ('FALL_SPECIAL','MOUNT_AIR_WHIFF'):
                for side,sign in (('L',1),('R',-1)):
                    if peak>1e-10:_pose_two_link(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,
                        rest['hand.'+side].lerp(Vector((sign*.3,-.22,1.35)),peak),(sign,.2,-.5))
            elif slot=='LANDING_SPECIAL':
                rig.pose.bones['pelvis'].location.z=-.055*peak
            bpy.context.view_layer.update()
            airborne=(slot.endswith('_AIR') or slot in ('FALL_SPECIAL','MOUNT_AIR_WHIFF') or slot.startswith('SWORD') and frame>=5)
            for side,sign in (('L',1),('R',-1)):
                target=rest['foot.'+side]+(Vector((0,.08,.15))*peak if airborne else Vector())
                if peak>1e-10 and (airborne or slot=='LANDING_SPECIAL'):_pose_two_link(rig,'thigh.'+side,'shin.'+side,'foot.'+side,target,(sign*.2,-1,.1),rig.data.bones['foot.'+side].matrix_local.to_quaternion())
        bpy.context.view_layer.update();poses.append({bone.name:bone.matrix_basis.copy() for bone in rig.pose.bones})
    if slot=='MOUNT_START':reference0={n:Matrix.Identity(4) for n in mounted};reference1=mounted
    elif slot=='MOUNT_RUN':reference0=reference1=mounted
    elif slot.startswith('MOUNT_END'):reference0=mounted;reference1={n:Matrix.Identity(4) for n in mounted}
    else:reference0=reference1={n:Matrix.Identity(4) for n in mounted}
    for pose,reference in ((poses[0],reference0),(poses[-1],reference1)):
        maximum=max(abs(pose[n][r][c]-reference[n][r][c]) for n in pose for r in range(4) for c in range(4))
        if maximum>2e-5:raise ValueError(slot+' exact transition endpoint differs: '+str(maximum))
    rig.animation_data.action=action;previous={}
    for frame,pose in enumerate(poses):
        scene.frame_set(frame)
        for bone in rig.pose.bones:bone.matrix_basis=pose[bone.name]
        for joint in profile['joints']:
            if joint['index'] in profile['authoring']['immutable_joints']:continue
            bone=rig.pose.bones[joint['name']];bone.rotation_mode='XYZ'
            bone.rotation_euler=bone.matrix_basis.to_euler('XYZ',previous[bone.name]) if bone.name in previous else bone.matrix_basis.to_euler('XYZ')
            previous[bone.name]=bone.rotation_euler.copy();bone.keyframe_insert('rotation_euler',frame=frame,group=bone.name)
            if joint['index'] in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=frame,group=bone.name)
    for name,tick in markers.items():action.pose_markers.new(name).frame=tick
    for curve in _curves(action):
        for key in curve.keyframe_points:key.interpolation='LINEAR'
    return action


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    source=Path(bpy.data.filepath);identity=hashlib.sha256(source.read_bytes()).hexdigest()
    if args.output.exists() or args.output.resolve()==source.resolve():raise ValueError('Fresh ignored output required')
    scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(ROOT/'extra_characters/CuChulainn/profile.json')
    originals=[bpy.data.objects[n] for n in ('CuChulainnOriginalWarrior','CuChulainnVisualSpear','CuChulainnVisualShield')]
    before=snapshot(originals,rig);idle,_=export_action(profile,rig,bpy.data.actions['CUCHULAINN_IDLE'],loop=True)
    if any('CUCHULAINN_'+slot in bpy.data.actions for slot in TIMINGS):raise ValueError('Signature Actions already exist; preserve routine scene')
    rig.animation_data.action=bpy.data.actions['CU_PREVIEW_MOUNT'];scene.frame_set(0);bpy.context.view_layer.update()
    mounted={b.name:b.matrix_basis.copy() for b in rig.pose.bones};sword(rig)
    for slot in TIMINGS:build_action(profile,rig,slot,mounted)
    if before!=snapshot(originals,rig):raise ValueError('Signature author changed original warrior/props/native rest')
    if idle!=export_action(profile,rig,bpy.data.actions['CUCHULAINN_IDLE'],loop=True)[0]:raise ValueError('Original idle bytes changed')
    rig.animation_data.action=bpy.data.actions['CUCHULAINN_IDLE'];scene.frame_set(0)
    for obj in scene.objects:
        if obj.get('cu_native_prop'):obj.hide_render=True
    bpy.data.objects['CuChulainnVisualSpear'].hide_render=False
    scene['cu_signatures']=json.dumps(dict(source_candidate_sha256=identity,original_warrior_props_rig_idle_exact=True,
        mechanics='Gae Bulg physical projectile, mounted two-horse charge, rising Cruadin; native world movement',
        acquired_source_motion='Quaternius Horse Run retained and retimed; warrior FK original authored',
        previews_require='scripts/cu_chulainn/render_signatures.py for actual runtime prop visibility'))
    baseline=json.loads((ROOT/'extra_characters/CuChulainn/export-manifest.json').read_text())
    scene['cu_original_model_sha256']=baseline['files']['character.bin']['sha256']
    scene['cu_original_idle_sha256']=hashlib.sha256(idle).hexdigest()
    scene.frame_start=0;scene.frame_end=60;bpy.context.preferences.filepaths.save_version=0
    args.output.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    if hashlib.sha256(source.read_bytes()).hexdigest()!=identity:raise ValueError('Signature author changed input candidate')
    print(json.dumps(dict(output=str(args.output),source_sha256=identity,actions=['CUCHULAINN_'+s for s in TIMINGS],source_saved=False)))


if __name__=='__main__':main()
