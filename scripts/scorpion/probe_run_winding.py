"""Read-only comparison of raw knee pole versus its true baseline bend component."""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import bpy
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'.venv/Lib/site-packages')]
from scripts.scorpion.source_contract import PACKAGE,sha,curves
from scripts.scorpion.pose import copy_pose
from scripts.scorpion.combat_pose import CombatPosing
from scripts.scorpion.run_pose import pose
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use parent existing lease')
    p=argparse.ArgumentParser();p.add_argument('--reference-study',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);r=json.loads((args.reference_study/'authoring.json').read_text(encoding='utf-8'));source=Path(r['candidate'])
    if args.output.exists():raise FileExistsError('Preserve earlier diagnosis')
    if sha(source)!=r['candidate_sha256']:raise ValueError('Reviewed v1 changed')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json');binding=json.loads((PACKAGE/'animation_sources.json').read_text())['bindings']['NSP_GROUND'];neutral=bpy.data.actions[binding['action']];rig.animation_data.action=neutral;rig.animation_data.action_slot=neutral.slots[0];scene.frame_set(0);base=copy_pose(rig);rig.animation_data.action=None
    forward=-profile['authoring_to_runtime'][2][1];step=75./(forward*1.0499999523162842);results={};legs=[f'{b}.{s}'for s in 'LR'for b in ('thigh','shin','ankle','foot')]
    for mode in ('original_raw_knee_vector','baseline_perpendicular_bend'):
        posing=CombatPosing(rig,base,profile);posing.run_guard_parent_local={s:rig.pose.bones['upper_arm.'+s].parent.matrix.inverted()@posing.hands[s]for s in 'LR'};poles={}
        for side in 'LR':
            origin=rig.pose.bones['thigh.'+side].head;axis=(posing.feet[side]-origin).normalized();raw=posing.poles[side].copy();bend=raw-axis*raw.dot(axis)
            if bend.length<1e-5:raise ValueError('Baseline source knee has no defined bend plane')
            poles[side]=dict(raw=list(raw),baseline_leg_axis=list(axis),perpendicular_bend=list(bend),raw_axial_component_m=raw.dot(axis))
            if mode=='baseline_perpendicular_bend':posing.poles[side]=bend
        action=bpy.data.actions.new('SCORPION_RUN_POLE_PROBE_'+mode);previous={};frames=[]
        for tick in range(21):
            rig.animation_data.action=None;scene.frame_set(tick);targets,support,hands,arm_fit=pose(posing,tick,step);angles={};pole_rows={}
            for side in 'LR':
                origin=rig.pose.bones['thigh.'+side].head;axis=(targets[side]-origin).normalized();projected=posing.poles[side]-axis*posing.poles[side].dot(axis)
                pole_rows[side]=dict(projected_length_m=projected.length,alignment_with_baseline_bend=projected.normalized().dot(type(axis)(poles[side]['perpendicular_bend']).normalized()),foot_error_m=(rig.pose.bones['foot.'+side].head-targets[side]).length)
            rig.animation_data.action=action
            for j in profile['joints']:
                if j['index']in profile['authoring']['immutable_joints']:continue
                bone=rig.pose.bones[j['name']];angle=bone.matrix_basis.to_euler('XYZ',previous[bone.name])if bone.name in previous else bone.matrix_basis.to_euler('XYZ');bone.rotation_euler=angle;previous[bone.name]=angle.copy();bone.keyframe_insert('rotation_euler',frame=tick,group=bone.name)
                if j['index']in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=tick,group=bone.name)
                if bone.name in legs:angles[bone.name]=list(angle)
            frames.append(dict(frame=tick,source_eulers=angles,poles=pole_rows));rig.animation_data.action=None
        for c in curves(action):
            for k in c.keyframe_points:k.interpolation='LINEAR'
        binary,entry=export_action(profile,rig,action,loop=False);tracks=decode_tracks(binary,26);mismatches={j['name']:dict(initial=list(tracks[j['index']].initial),final=list(tracks[j['index']].final),radian_change=[b-a for a,b in zip(unpack_pose(tracks[j['index']].initial)[:3],unpack_pose(tracks[j['index']].final)[:3])])for j in profile['joints']if tracks[j['index']].initial!=tracks[j['index']].final}
        try:export_action(profile,rig,action,loop=True);loop_error=None
        except ValueError as exc:loop_error=str(exc)
        rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];quarter=[];prior=None;maximum=0.;maximum_near=0.
        for index in range(81):
            t=index/4;scene.frame_set(math.floor(t),subframe=t-math.floor(t));bpy.context.view_layer.update();current={n:rig.pose.bones[n].matrix_basis.to_quaternion()for n in legs}
            if prior:
                deltas={n:min(prior[n].rotation_difference(current[n]).angle,abs(2*math.pi-prior[n].rotation_difference(current[n]).angle))for n in legs};maximum=max(maximum,max(deltas.values()));near=t<=1 or t>=19
                if near:maximum_near=max(maximum_near,max(deltas.values()))
                quarter.append(dict(frame=t,per_quarter_tick_leg_rotation_radians=deltas,near_loop=near))
            prior=current
        rig.animation_data.action=None;results[mode]=dict(poles=poles,integer_frames=frames,packed_endpoint_mismatches=mismatches,loop_export_error=loop_error,fractional_samples=quarter,maximum_quarter_tick_leg_rotation_radians=maximum,maximum_near_loop_quarter_tick_leg_rotation_radians=maximum_near)
    if sha(source)!=r['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in r['canonical_package_sha256'].items()):raise ValueError('Read-only diagnostic changed source139')
    result=dict(reference_sha256=sha(source),source_saved=False,canonical_and_reference_untouched=True,actual_native_speed_used=75.,source_contact_backstroke_m_per_tick=step,variants=results)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps({mode:dict(loop_error=x['loop_export_error'],mismatched_joints=list(x['packed_endpoint_mismatches']),max_quarter=x['maximum_quarter_tick_leg_rotation_radians'],near_loop_max_quarter=x['maximum_near_loop_quarter_tick_leg_rotation_radians'])for mode,x in results.items()}))


if __name__=='__main__':main()
