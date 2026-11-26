"""Save two preview-only kick Actions in a fresh ignored Boris scene copy.

No package bindings, moves, geometry, presentation or canonical scene changes.
Existing Action timing is retained as a proposal, awaiting the user's slots.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.boris.source_snapshot import snapshot,compare
from scripts.boris.create_melee_actions import apply,sample,pose_blend,smooth,solve_chain,orient_hand
from scripts.humanoid.export_animation import export_action
from scripts.humanoid.profile import load_profile


def pose_at(rig,idle,feet,kind,phase):
    apply(rig,idle)
    if phase=='idle':return {bone.name:bone.matrix_basis.copy() for bone in rig.pose.bones}
    low=kind=='sweep'
    pelvis=rig.pose.bones['pelvis']
    drop=.25 if low else .035
    pelvis.matrix=Matrix.Translation((.035,0,-drop))@pelvis.matrix
    rig.pose.bones['spine'].rotation_euler.x += .10 if low else -.045
    bpy.context.view_layer.update()
    base=feet['R']
    if low:
        offsets={'wind':(-.08,.10,.13),'contact':(0,-.82,.07),
                 'follow':(.30,-.76,.07),'retract':(.04,-.12,.15),'guard':(0,0,.02)}
    else:
        offsets={'wind':(0,-.14,.36),'contact':(0,-1.00,.60),
                 'follow':(.015,-.94,.56),'retract':(0,-.24,.30),'guard':(0,0,.03)}
    for side in ('L','R'):
        foot=rig.pose.bones['foot.'+side]
        rotation=foot.matrix.to_quaternion()
        target=feet[side] if side=='L' else base+Vector(offsets[phase])
        solve_chain(rig,'thigh.'+side,'shin.'+side,'foot.'+side,target,(0,-1,.18))
        if side=='R' and not low and phase in ('contact','follow'):
            rotation=Matrix.Rotation(-.16,4,'X').to_quaternion()@rotation
        foot.matrix=Matrix.LocRotScale(foot.head,rotation,(1,1,1));foot.location=(0,0,0);foot.scale=(1,1,1)
    # The accepted Slapper presentation remains visible in the proposal. Keep
    # its palms outboard of the face/foot instead of inventing new hand assets.
    for side,sign in (('R',-1),('L',1)):
        target=((-.33,.15,.95 if low else 1.03) if side=='R'
                else (.33,-.18,1.05 if low else 1.22))
        solve_chain(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,target,(sign,.05,-.45))
        orient_hand(rig,side,(0,.12,-1),(sign,0,0))
    return {bone.name:bone.matrix_basis.copy() for bone in rig.pose.bones}


def bake(rig,profile,name,keys,duration,markers):
    if bpy.data.actions.get(name):raise ValueError('Proposal Action already exists')
    action=bpy.data.actions.new(name);action.use_fake_user=True
    action['proposal_only']=True;action['native_installed']=False
    rig.animation_data.action=None;previous={}
    ordered=sorted(keys)
    for frame in range(duration+1):
        rig.animation_data.action=None;bpy.context.scene.frame_set(frame)
        left=max(key for key in ordered if key<=frame);right=min(key for key in ordered if key>=frame)
        blend=0 if left==right else smooth((frame-left)/(right-left))
        apply(rig,pose_blend(keys[left],keys[right],blend))
        rig.animation_data.action=action
        for joint in profile['joints']:
            if joint['index'] in profile['authoring']['immutable_joints']:continue
            bone=rig.pose.bones[joint['name']]
            bone.rotation_mode='XYZ'
            bone.rotation_euler=(bone.matrix_basis.to_euler('XYZ',previous[bone.name])
                                 if bone.name in previous else bone.matrix_basis.to_euler('XYZ'))
            previous[bone.name]=bone.rotation_euler.copy()
            bone.keyframe_insert('rotation_euler',frame=frame,group=bone.name)
            if joint['index'] in profile['authoring']['translation_joints']:
                bone.keyframe_insert('location',frame=frame,group=bone.name)
    for marker,frame in markers.items():action.pose_markers.new(marker).frame=frame
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:key.interpolation='LINEAR'
    return action


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--evidence-dir',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.output=args.output.resolve();args.evidence_dir=args.evidence_dir.resolve()
    source=Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output==source or not args.output.is_relative_to((ROOT/'artifacts').resolve()):
        raise ValueError('Write a fresh ignored artifacts scene; canonical overwrite refused')
    source_hash=hashlib.sha256(source.read_bytes()).hexdigest();before=snapshot()
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    profile=load_profile();rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
    old_action=rig.animation_data.action;old_slot=rig.animation_data.action_slot
    old_frame=(scene.frame_current,scene.frame_subframe)
    idle=sample(rig,bpy.data.actions['USER_IDLE'],0)
    feet={side:rig.pose.bones['foot.'+side].head.copy() for side in ('L','R')}
    reports={};measurements={}
    for base_name,kind,name,slot in (
        ('BORIS_JAB1','front','PROPOSAL_BORIS_FRONT_KICK','JAB1'),
        ('BORIS_DTILT','sweep','PROPOSAL_BORIS_LOW_SWEEP','DTILT')):
        original=bpy.data.actions[base_name];marks={m.name:m.frame for m in original.pose_markers}
        duration=int(original.frame_range[1]);on,off=marks['HIT_1_ON'],marks['HIT_1_OFF']
        baseline=[]
        for frame in sorted({0,on,off,duration}):
            sample(rig,original,frame)
            baseline.append(dict(frame=frame,pelvis=list(rig.pose.bones['pelvis'].head),
                wrist_R=list(rig.pose.bones['hand.R'].head),foot_R=list(rig.pose.bones['foot.R'].head)))
        measurements[base_name]=baseline
        phases={0:'idle',max(1,on-3):'wind',on:'contact',off-1:'follow',
                min(duration-2,off+4):'retract',duration:'idle'}
        keys={frame:pose_at(rig,idle,feet,kind,phase) for frame,phase in phases.items()}
        action=bake(rig,profile,name,keys,duration,marks)
        data,report=export_action(profile,rig,action,loop=False)
        (args.evidence_dir/f'{name}.bin').write_bytes(data)
        report.update(proposal_only=True,native_installed=False,proposed_slot=slot,retained_timing_from=base_name,
            markers=marks,original_action_sha256=before['actions'][base_name],
            future_contact_joint=next(j['engine_id'] for j in profile['joints'] if j['name']=='foot.R'))
        reports[name]=report
    rig.animation_data.action=None;scene.frame_set(old_frame[0],subframe=old_frame[1]);apply(rig,idle)
    rig.animation_data.action=old_action
    if old_action:rig.animation_data.action_slot=old_slot
    compare(before,snapshot())
    args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output))
    if hashlib.sha256(source.read_bytes()).hexdigest()!=source_hash:raise ValueError('Canonical Boris source changed')
    evidence=dict(source=str(source),source_sha256=source_hash,candidate=str(args.output),
        candidate_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
        installed=False,original_blocks_preserved=True,original_counts={k:len(v) for k,v in before.items()},
        source_snapshot=before,clips=reports,baseline_measurements=measurements)
    (args.evidence_dir/'proposal-manifest.json').write_text(json.dumps(evidence,indent=2)+'\n')
    print('Saved two editable kick proposals; canonical source and all original blocks preserved')


if __name__=='__main__':main()
