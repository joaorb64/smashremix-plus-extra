"""Add nine actor-only recovery/catch/throw clips without altering old32 clips."""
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
from scripts.achilles.author_signatures import snapshot,action_snapshot,scalar,plant_foot
from scripts.achilles.signature_data import SLOTS
from scripts.achilles.attack_data import ATTACKS
from scripts.achilles.combat_data import COMBAT
from scripts.achilles.recovery_data import RECOVERY,GRABS,markers


def pose(rig,slot,tick):
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    row=RECOVERY[slot];duration=row['duration'];rest={b.name:b.head_local.copy() for b in rig.data.bones}
    air=slot in ('USP_AIR','FALL_SPECIAL') or slot=='USP_GROUND' and tick>=6
    up=slot.startswith('USP_');fall=slot=='FALL_SPECIAL';landing=slot=='LANDING_SPECIAL'
    yaw=0.;elevation=.08;crouch=0.;tuck=0.;weight=0.
    right=Vector((-.28,-.12,1.30));left=Vector((.30,-.18,1.28))
    if up:
        weight=scalar(tick,[(0,0),(4,1),(duration,1)])
        strike=scalar(tick,[(0,0),(6,0),(8,1),(14,1),(30,0),(duration,0)])
        elevation=.08+math.radians(92)*strike
        right=right.lerp(Vector((-.12,-.16,1.58)),strike)
        crouch=.045*scalar(tick,[(0,0),(4,1),(6,0),(duration,0)])
        tuck=.10*scalar(tick,[(0,0),(6,0),(10,1),(duration,1)])
    elif fall:weight=1.;tuck=.10
    elif landing:
        weight=scalar(tick,[(0,0),(3,1),(duration,0)]);crouch=.055*weight
    else:
        if slot=='GRAB':weight=scalar(tick,[(0,0),(6,1),(10,1),(duration,0)]);reach=weight;hold=0.
        elif slot=='GRAB_PULL':weight=1.;reach=1.;hold=tick/duration
        elif slot=='GRAB_WAIT':weight=1.;reach=1.;hold=1.
        else:
            release=row['release'];weight=scalar(tick,[(0,1),(release+2,1),(duration,0)])
            reach=1.;hold=1.;throw=scalar(tick,[(0,0),(release-6,0),(release,1),(release+2,1),(duration,0)])
            if slot=='THROW_B':yaw=math.pi*throw
            else:left=left.lerp(Vector((.22,-.64,1.35)),throw)
        left=Vector((.25,-.62,1.28)).lerp(left,hold)
        if slot=='THROW_B':left=left.lerp(Vector((.25,.54,1.31)),throw)
        right=Vector((-.30,.13,1.35));elevation=.12;crouch=.035*weight
    if weight<1e-10:return
    pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,0,-crouch))@pelvis.matrix;bpy.context.view_layer.update()
    spine=rig.pose.bones['spine'];rotation=Matrix.Rotation(min(.50,yaw*.20),4,'Z')@Matrix.Rotation(.05*weight,4,'X')
    spine.matrix=Matrix.Translation(spine.head)@rotation@spine.bone.matrix_local.to_quaternion().to_matrix().to_4x4();spine.location=(0,0,0);bpy.context.view_layer.update()
    for side,sign in (('L',1),('R',-1)):
        hand=rig.pose.bones['hand.'+side];target=right if side=='R' else left
        if side=='R':
            aim=Matrix.Rotation(yaw*.25,4,'Z')@Matrix.Rotation(-elevation,4,'X')@Matrix.Rotation(math.pi/2,4,'Y')@Matrix.Rotation(math.pi/2,4,'X')
            desired=Matrix.Identity(4).to_quaternion().slerp(aim.to_quaternion(),weight)@hand.bone.matrix_local.to_quaternion()
        else:desired=hand.bone.matrix_local.to_quaternion()
        _pose_two_link(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,rest[hand.name].lerp(target,weight),(sign,.25,-.4),desired)
    for side,sign in (('L',1),('R',-1)):
        foot=rig.pose.bones['foot.'+side];target=rest[foot.name]+Vector((0,.035 if tuck else 0,tuck))
        if air:_pose_two_link(rig,'thigh.'+side,'shin.'+side,'foot.'+side,target,(sign*.2,-1,.1),foot.bone.matrix_local.to_quaternion())
        else:plant_foot(rig,side,target,(sign*.2,-1,.1))
    bpy.context.view_layer.update()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--evidence-dir',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(bpy.data.filepath);source_sha=hashlib.sha256(source.read_bytes()).hexdigest()
    package=ROOT/'extra_characters/Achilles';manifest=json.loads((package/'source-manifest.json').read_text())
    if manifest['schema']!='achilles-combat-source-export-v4' or manifest['blend_sha256']!=source_sha:raise ValueError('Start from exact reviewed32-clip source')
    if args.output.exists():raise FileExistsError('Use a fresh ignored recovery candidate')
    scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(package/'profile.json');before=snapshot(rig)
    old={a.name:action_snapshot(a) for a in bpy.data.actions};encoded={}
    for slot in (*SLOTS,*ATTACKS,*COMBAT):
        data,unused=export_action(profile,rig,bpy.data.actions['ACHILLES_'+slot],loop='HOLD' in slot)
        if data!=(package/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Input reviewed Action differs: '+slot)
        encoded[slot]=hashlib.sha256(data).hexdigest()
    rig.animation_data.action=None;scene.render.fps=60;rest={b.name:b.head_local.copy() for b in rig.data.bones};reports={};feet=[];poses_by_slot={};grips=[]
    for slot,row in RECOVERY.items():
        rig.animation_data.action=None;poses=[]
        for tick in range(row['duration']+1):
            scene.frame_set(tick);pose(rig,slot,tick);poses.append({b.name:b.matrix_basis.copy() for b in rig.pose.bones})
            grounded=slot in GRABS or slot=='LANDING_SPECIAL' or slot=='USP_GROUND' and tick<6
            if grounded:
                drift=max((rig.pose.bones['foot.'+side].head-rest['foot.'+side]).length for side in ('L','R'))
                feet.append(dict(slot=slot,frame=tick,actual_foot_joint_drift=drift))
                if drift>.015:raise ValueError('Actual planted source foot exceeds15mm: '+str(feet[-1]))
            if slot in GRABS:grips.append(dict(slot=slot,tick=tick,left_hand_source=list(rig.pose.bones['hand.L'].head),native_victim_or_world_motion_proven=False))
        poses_by_slot[slot]=poses
        action=bpy.data.actions.new('ACHILLES_'+slot);action.use_fake_user=True;rig.animation_data.action=action;previous={}
        for tick,matrices in enumerate(poses):
            scene.frame_set(tick)
            for bone in rig.pose.bones:bone.matrix_basis=matrices[bone.name]
            for joint in profile['joints']:
                if joint['index'] in profile['authoring']['immutable_joints']:continue
                bone=rig.pose.bones[joint['name']];bone.rotation_mode='XYZ'
                bone.rotation_euler=bone.matrix_basis.to_euler('XYZ',previous[bone.name]) if bone.name in previous else bone.matrix_basis.to_euler('XYZ')
                previous[bone.name]=bone.rotation_euler.copy();bone.keyframe_insert('rotation_euler',frame=tick,group=bone.name)
                if joint['index'] in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=tick,group=bone.name)
        for name,tick in markers(slot).items():action.pose_markers.new(name).frame=tick
        for curve in _curves(action):
            for key in curve.keyframe_points:key.interpolation='LINEAR'
        data,report=export_action(profile,rig,action,loop=row.get('loop',False));reports[slot]=dict(report=report,markers=[(m.name,m.frame) for m in action.pose_markers],sha256=hashlib.sha256(data).hexdigest())
    boundaries=[('GRAB',6,'GRAB_PULL',0),('GRAB_PULL',12,'GRAB_WAIT',0),('GRAB_WAIT',0,'GRAB_WAIT',24),
        ('GRAB_WAIT',0,'THROW_F',0),('GRAB_WAIT',0,'THROW_B',0),('USP_GROUND',38,'FALL_SPECIAL',0),('USP_AIR',38,'FALL_SPECIAL',0),('FALL_SPECIAL',0,'FALL_SPECIAL',24)]
    endpoints=[]
    for a,ta,b,tb in boundaries:
        error=max(abs(poses_by_slot[a][ta][n][r][c]-poses_by_slot[b][tb][n][r][c]) for n in poses_by_slot[a][ta] for r in range(4) for c in range(4))
        endpoints.append(dict(first=[a,ta],second=[b,tb],max_matrix_error=error))
        if error>2e-5:raise ValueError('Actual phase endpoints differ: '+str(endpoints[-1]))
    for slot in ('GRAB','LANDING_SPECIAL','THROW_F','THROW_B'):
        error=max(abs(m[r][c]-float(r==c)) for m in poses_by_slot[slot][-1].values() for r in range(4) for c in range(4))
        if error>2e-5:raise ValueError('Actual rest endpoint differs: '+str((slot,error)))
    if before!=snapshot(rig):raise ValueError('Original body/props/UV/materials/weights/native rest changed')
    if any(action_snapshot(bpy.data.actions[name])!=value for name,value in old.items()):raise ValueError('Existing reviewed Action curves changed')
    for slot,digest in encoded.items():
        data,unused=export_action(profile,rig,bpy.data.actions['ACHILLES_'+slot],loop='HOLD' in slot)
        if hashlib.sha256(data).hexdigest()!=digest:raise ValueError('Reviewed32clip native bytes changed')
    report=dict(source=str(source),source_sha256=source_sha,original_body_props_textures_rest_exact=True,original_actions_exact=list(old),
        original_reviewed_bytes=encoded,actions=reports,actual_source_foot_guides=feet,phase_boundaries=endpoints,left_hand_guides=grips,
        source_game_motion_supplied=False,world_motion_omitted='Actor-only FK; victim attachment, launch, terrain and damage are separate native checks',
        identity='Original physical rising spear and ordinary shield-hand catch/forward/back throws; no imported game animation')
    scene['achilles_recovery_authoring']=json.dumps(report);rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update();scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0
    args.output.parent.mkdir(parents=True,exist_ok=True);args.evidence_dir.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    if hashlib.sha256(source.read_bytes()).hexdigest()!=source_sha:raise ValueError('Original reviewed source changed')
    report['candidate_sha256']=hashlib.sha256(args.output.read_bytes()).hexdigest();(args.evidence_dir/'authoring.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(output=str(args.output),actions=len(reports),original32clips_exact=True)))


if __name__=='__main__':main()
