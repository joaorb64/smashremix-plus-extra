"""Add15 owned spear smash/aerial/landing Actions to the exact17-clip actor."""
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
from scripts.achilles.combat_data import COMBAT,AERIALS,markers


def pose(rig,slot,tick):
    row=COMBAT[slot];duration=row['duration'];landing=slot.startswith('LANDING_');air=slot in AERIALS
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    if landing:weight=scalar(tick,[(0,0),(3,1),(duration,0)]);hit=0.;yaw=0.;elevation=0.;gather=Vector((-.30,0,1.18));strike=gather
    else:
        on,off=row['windows'][0];last_off=row['windows'][-1][1];gather_tick=row.get('charge',max(2,on-2))
        weight=scalar(tick,[(0,0),(gather_tick,1),(last_off,1),(duration,0)])
        hit=scalar(tick,[(0,0),(gather_tick,0),(on,1),(last_off,1),(duration,0)])
        yaw=0.;elevation=.04;gather=Vector((-.32,.16,1.40));strike=Vector((-.13,-.67,1.34))
        if slot.startswith('FSMASH'):elevation={'FSMASH_HIGH':.31,'FSMASH':.02,'FSMASH_LOW':-.25}[slot]
        elif slot in ('USMASH','UAIR'):elevation=math.radians(40+60*hit);strike=Vector((-.12,-.18,1.60))
        elif slot=='DSMASH':
            yaw=scalar(tick,[(0,0),(18,0),(28,math.pi),(32,math.pi),(duration,0)]);elevation=-.16
            travel=(1-math.cos(yaw))/2;strike=Vector((-.20,-.50+.85*travel,1.27))
        elif slot=='NAIR':
            yaw=scalar(tick,[(0,0),(4,-.7),(6,-.7),(12,3.6),(duration,0)]);strike=Vector((-.26,-.30,1.35))
        elif slot=='BAIR':yaw=math.pi*hit;strike=Vector((-.28,.40,1.35));elevation=.05
        elif slot=='DAIR':elevation=-math.pi/2*hit;strike=Vector((-.22,-.18,1.12))
    if weight<1e-10:return
    rest={b.name:b.head_local.copy() for b in rig.data.bones}
    crouch=(.055*weight if landing else .065*hit if not air else .025*weight)
    pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,-.035*hit,-crouch))@pelvis.matrix;bpy.context.view_layer.update()
    spine=rig.pose.bones['spine'];twist=max(-.55,min(.55,yaw*.20))
    rotation=Matrix.Rotation(.12*hit,4,'X')@Matrix.Rotation((-.16+.25*hit)*weight+twist,4,'Z')
    spine.matrix=Matrix.Translation(spine.head)@rotation@spine.bone.matrix_local.to_quaternion().to_matrix().to_4x4();spine.location=(0,0,0);bpy.context.view_layer.update()
    for side,sign in (('L',1),('R',-1)):
        hand=rig.pose.bones['hand.'+side]
        if side=='R':
            target=gather.lerp(strike,hit);aim=Matrix.Rotation(yaw,4,'Z')@Matrix.Rotation(-elevation,4,'X')@Matrix.Rotation(math.pi/2,4,'Y')@Matrix.Rotation(math.pi/2,4,'X')
            desired=Matrix.Identity(4).to_quaternion().slerp(aim.to_quaternion(),weight)@hand.bone.matrix_local.to_quaternion()
        else:target=Vector((.28,-.14,1.27-crouch));desired=hand.bone.matrix_local.to_quaternion()
        _pose_two_link(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,rest[hand.name].lerp(target,weight),(sign,.25,-.4),desired)
    for side,sign in (('L',1),('R',-1)):
        foot=rig.pose.bones['foot.'+side];target=rest[foot.name]+(Vector((0,.035,.16))*weight if air else Vector())
        if air:_pose_two_link(rig,'thigh.'+side,'shin.'+side,'foot.'+side,target,(sign*.2,-1,.1),foot.bone.matrix_local.to_quaternion())
        else:plant_foot(rig,side,target,(sign*.2,-1,.1))
    bpy.context.view_layer.update()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--evidence-dir',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(bpy.data.filepath);source_sha=hashlib.sha256(source.read_bytes()).hexdigest()
    package=ROOT/'extra_characters/Achilles';manifest=json.loads((package/'source-manifest.json').read_text())
    if manifest['schema']!='achilles-signature-attacks-source-export-v3' or manifest['blend_sha256']!=source_sha:raise ValueError('Start from exact reviewed17-clip source')
    if args.output.exists():raise FileExistsError('Use fresh ignored combat candidate')
    scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(package/'profile.json');before=snapshot(rig)
    old={a.name:action_snapshot(a) for a in bpy.data.actions};encoded={}
    for slot in (*SLOTS,*ATTACKS):
        data,unused=export_action(profile,rig,bpy.data.actions['ACHILLES_'+slot],loop='HOLD' in slot)
        if data!=(package/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Input reviewed Action differs: '+slot)
        encoded[slot]=hashlib.sha256(data).hexdigest()
    rig.animation_data.action=None;scene.render.fps=60;rest={b.name:b.head_local.copy() for b in rig.data.bones};reports={};feet=[]
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    for slot,row in COMBAT.items():
        rig.animation_data.action=None;poses=[]
        for tick in range(row['duration']+1):
            scene.frame_set(tick);pose(rig,slot,tick);poses.append({b.name:b.matrix_basis.copy() for b in rig.pose.bones})
            if slot not in AERIALS:
                drift=max((rig.pose.bones['foot.'+side].head-rest['foot.'+side]).length for side in ('L','R'))
                feet.append(dict(slot=slot,frame=tick,actual_foot_joint_drift=drift))
                if drift>.015:raise ValueError('Actual planted source foot exceeds15mm: '+str(feet[-1]))
        for tick in (0,row['duration']):
            error=max(abs(poses[tick][name][r][c]-float(r==c)) for name in poses[tick] for r in range(4) for c in range(4))
            if error>2e-5:raise ValueError('Actual rest transition differs: '+str((slot,tick,error)))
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
        data,report=export_action(profile,rig,action);reports[slot]=dict(report=report,markers=[(m.name,m.frame) for m in action.pose_markers],sha256=hashlib.sha256(data).hexdigest())
    if before!=snapshot(rig):raise ValueError('Original body/props/UV/materials/weights/native rest changed')
    if any(action_snapshot(bpy.data.actions[name])!=value for name,value in old.items()):raise ValueError('Existing reviewed Action curves changed')
    for slot,digest in encoded.items():
        data,unused=export_action(profile,rig,bpy.data.actions['ACHILLES_'+slot],loop='HOLD' in slot)
        if hashlib.sha256(data).hexdigest()!=digest:raise ValueError('Reviewed17clip native bytes changed')
    report=dict(source=str(source),source_sha256=source_sha,original_body_props_textures_rest_exact=True,original_actions_exact=list(old),
        original_reviewed_bytes=encoded,actions=reports,actual_source_foot_guides=feet,source_game_motion_supplied=False,
        world_motion_omitted='Actor-only FK; native physics/terrain/landing services determine trajectory',
        identity='Original finite spear smashes/aerials and planted landings; no imported game animation')
    scene['achilles_combat_authoring']=json.dumps(report);rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update();scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0
    args.output.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    if hashlib.sha256(source.read_bytes()).hexdigest()!=source_sha:raise ValueError('Original reviewed source changed')
    report['candidate_sha256']=hashlib.sha256(args.output.read_bytes()).hexdigest();(args.evidence_dir/'authoring.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(output=str(args.output),actions=len(reports),original17clips_exact=True)))


if __name__=='__main__':main()
