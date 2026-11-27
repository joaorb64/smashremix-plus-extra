"""Fresh RUN-only derivative of reviewed/uninstalled8-motion v1; preserve other7 exactly."""
import argparse
import copy
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'.venv/Lib/site-packages')]
from scripts.scorpion.source_contract import PACKAGE,sha,scene_fingerprint,action_fingerprint,curves,assert_preserved
from scripts.scorpion.pose import copy_pose,apply_pose
from scripts.scorpion.combat_pose import CombatPosing
from scripts.scorpion.motion_data import MOTIONS,action_name
from scripts.scorpion.run_pose import pose,RUN_MARKERS
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing parent lease')
    p=argparse.ArgumentParser();p.add_argument('--reference-study',type=Path,required=True);p.add_argument('--native-run-trace',type=Path,required=True);p.add_argument('--knee-pole-proof',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    folder=args.output_dir.resolve();source_dir=args.reference_study.resolve();reference=json.loads((source_dir/'authoring.json').read_text(encoding='utf-8'));source=Path(reference['candidate']);trace=json.loads(args.native_run_trace.read_text(encoding='utf-8'))
    if folder.exists():raise FileExistsError('Preserve prior source/evidence; use a fresh folder')
    if sha(source)!=reference['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in reference['canonical_package_sha256'].items()):raise ValueError('Reviewed v1 source/139 baseline changed')
    if not trace['pass_all']or trace['rom_sha256']!=reference['captured_native_baseline']['rom_sha256']or trace['proposal_animation_sha256']!=sha(source_dir/'animations/RUN.bin')or len(trace['frames'])!=42:raise ValueError('Actual native Run trace does not describe this reviewed v1')
    pole_proof=json.loads(args.knee_pole_proof.read_text(encoding='utf-8'));pole_variant=pole_proof['variants']['baseline_perpendicular_bend']
    if pole_proof['reference_sha256']!=reference['candidate_sha256']or pole_variant['loop_export_error']is not None or pole_variant['packed_endpoint_mismatches']or pole_variant['maximum_quarter_tick_leg_rotation_radians']>=.5:raise ValueError('Measured RUN-only knee-plane/closed-loop proof differs')
    native_speed={r['native_run_speed']for r in trace['frames']};native_scale={tuple(r['actual_top_scale'])for r in trace['frames']};rates={r['native_animation_rate']for r in trace['frames']}
    if native_speed!={75.}or len(native_scale)!=1 or rates!={1.}or any(r['actual_original_run_clock']!=r['frame']%20 for r in trace['frames']):raise ValueError('Actual measured native Run clock/rate/scale changed')
    profile=load_profile(PACKAGE/'profile.json');conversion=profile['authoring_to_runtime'];forward=-float(conversion[2][1]);size=next(iter(native_scale))[2]
    if forward<=0 or any(abs(conversion[2][i])>1e-8 for i in (0,2)):raise ValueError('Source forward axis does not match measured native Run lane')
    backstroke=75./(forward*size)
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];assert_preserved(reference['preserved_assets']);before=scene_fingerprint();old={a.name:action_fingerprint(a)for a in bpy.data.actions}
    if len(old)!=42 or any(old[n]!=h for n,h in reference['preserved_actions'].items()):raise ValueError('All original34 +reviewed8 source Actions required')
    name=action_name('RUN');bindings=json.loads((PACKAGE/'animation_sources.json').read_text())['bindings'];neutral=bpy.data.actions[bindings['NSP_GROUND']['action']];rig.animation_data.action=neutral;rig.animation_data.action_slot=neutral.slots[0];scene.frame_set(0);base=copy_pose(rig);rig.animation_data.action=None;posing=CombatPosing(rig,base,profile)
    posing.run_guard_parent_local={s:rig.pose.bones['upper_arm.'+s].parent.matrix.inverted()@posing.hands[s]for s in 'LR'}
    knee_poles={}
    for side in 'LR':
        axis=(posing.feet[side]-rig.pose.bones['thigh.'+side].head).normalized();raw=posing.poles[side].copy();bend=raw-axis*raw.dot(axis)
        if bend.length<1e-5 or max(abs(a-b)for a,b in zip(bend,pole_variant['poles'][side]['perpendicular_bend']))>2e-6:raise ValueError('Actual source knee plane differs from measured winding proof')
        posing.poles[side]=bend;knee_poles[side]=dict(raw=list(raw),baseline_leg_axis=list(axis),perpendicular_bend=list(bend),discarded_axial_component_m=raw.dot(axis))
    ids={k:[i.name for i in getattr(bpy.data,k)]for k in reference['original_datablock_ids']}
    bpy.data.actions.remove(bpy.data.actions[name]);action=bpy.data.actions.new(name);action.use_fake_user=True;previous={};guides=[];arm_guides=[]
    for tick in range(21):
        rig.animation_data.action=None;scene.frame_set(tick);targets,support,hands,arm_fit=pose(posing,tick,backstroke)
        errors={s:(rig.pose.bones['foot.'+s].head-targets[s]).length for s in 'LR'};reach={};arm_reach={}
        for side in 'LR':
            upper,lower,end=[rig.pose.bones[n+'.'+side]for n in ('thigh','shin','foot')];maximum=(lower.bone.head_local-upper.bone.head_local).length+(end.bone.head_local-lower.bone.head_local).length;reach[side]=maximum-(targets[side]-upper.head).length
            if reach[side]<1e-5:raise ValueError('Actual fixed-link run foot target unreachable: '+str((tick,side,reach[side])))
            upper,lower,end=[rig.pose.bones[n+'.'+side]for n in ('upper_arm','forearm','hand')];maximum=(lower.bone.head_local-upper.bone.head_local).length+(end.bone.head_local-lower.bone.head_local).length;arm_reach[side]=maximum-(hands[side]-upper.head).length
            if arm_reach[side]<1e-5 or (end.head-hands[side]).length>.005:raise ValueError('Actual fixed-link run arm exhausted: '+str((tick,side,arm_reach[side])))
        heights={s:abs(rig.pose.bones['foot.'+s].head.z-posing.feet[s].z)for s in support}
        if max(errors.values())>.005 or max(heights.values(),default=0)>.005 or any(abs(targets[s].z-posing.feet[s].z)>1e-6 for s in support):raise ValueError('Unchanged5mm source foot/support guide fails: '+str((tick,errors,heights)))
        if tick in (0,20)and max(abs(rig.pose.bones[n].matrix_basis[r][c]-m[r][c])for n,m in base.items()for r in range(4)for c in range(4))>2e-5:raise ValueError('Run neutral/loop endpoint differs')
        guides.append(dict(slot='RUN',frame=tick,support_sides=support,source_foot_targets={s:list(v)for s,v in targets.items()},source_ankle_error_m=errors,source_fixed_link_reach_margin_m=reach,source_support_height_error_m=heights));arm_guides.append(dict(frame=tick,actual_arm_reach_margin_m=arm_reach,explicit_guarded_target_fit=arm_fit))
        rig.animation_data.action=action
        for joint in profile['joints']:
            if joint['index']in profile['authoring']['immutable_joints']:continue
            bone=rig.pose.bones[joint['name']];angle=bone.matrix_basis.to_euler('XYZ',previous[bone.name])if bone.name in previous else bone.matrix_basis.to_euler('XYZ');bone.rotation_euler=angle;previous[bone.name]=angle.copy();bone.keyframe_insert('rotation_euler',frame=tick,group=bone.name)
            if joint['index']in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=tick,group=bone.name)
        rig.animation_data.action=None
    for curve in curves(action):
        for key in curve.keyframe_points:key.interpolation='LINEAR'
    for marker,tick in RUN_MARKERS.items():action.pose_markers.new(marker).frame=tick
    # Check the actual interpolated source curve around the complete loop,
    # especially19..20..0..1. A forced last-frame Euler unwinding fails this
    # bounded angular-step check as well as the unchanged native packed loop.
    rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];legs=[f'{b}.{s}'for s in 'LR'for b in ('thigh','shin','ankle','foot')];quarters=[];prior=None;max_quarter=max_near_quarter=0.
    for index in range(81):
        t=index/4;scene.frame_set(math.floor(t),subframe=t-math.floor(t));bpy.context.view_layer.update();current={n:rig.pose.bones[n].matrix_basis.to_quaternion()for n in legs}
        if prior is not None:
            angles={n:min(prior[n].rotation_difference(current[n]).angle,abs(2*math.pi-prior[n].rotation_difference(current[n]).angle))for n in legs};maximum=max(angles.values());near=t<=1 or t>=19;max_quarter=max(max_quarter,maximum)
            if near:max_near_quarter=max(max_near_quarter,maximum)
            if maximum>=.5:raise ValueError('Actual fractional RUN source leg turns too sharply: '+str((t,angles)))
            quarters.append(dict(frame=t,per_quarter_tick_leg_rotation_radians=angles,near_loop=near))
        prior=current
    rig.animation_data.action=None
    folder.mkdir(parents=True);(folder/'animations').mkdir()
    report=copy.deepcopy(reference);data,entry=export_action(profile,rig,action,loop=True);entry['markers']=RUN_MARKERS;report['animation_reports']['RUN']=entry;(folder/'animations/RUN.bin').write_bytes(data)
    if any(t.duration!=20 or not t.loop or t.initial!=t.final for t in decode_tracks(data,26).values()):raise ValueError('Run native loop/neutral endpoint differs')
    for slot,row in MOTIONS.items():
        if slot=='RUN':continue
        data,unused=export_action(profile,rig,bpy.data.actions[action_name(slot)],loop=row['loop'])
        if data!=(source_dir/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Reviewed other7 native clip changed: '+slot)
        (folder/'animations'/f'{slot}.bin').write_bytes(data)
    preserved={n:h for n,h in old.items()if n!=name};new_run_fingerprint=action_fingerprint(action)
    if scene_fingerprint()!=before or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in preserved.items()):raise ValueError('Original art/rig or other41 source Actions changed')
    rig.animation_data.action=None;apply_pose(rig,base);scene.frame_set(0);scene['scorpion_major_motion_study']='RUN-only measured short-contact/flight stride derivative; original7 reviewed motions/native physics unchanged. World travel omitted.'
    target=folder/'scorpion-motions.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target));bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False);rig=bpy.data.objects['HumanoidRig']
    if scene_fingerprint()!=before or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in preserved.items())or action_fingerprint(bpy.data.actions[name])!=new_run_fingerprint:raise ValueError('Saved original art/rig/other41 Actions or refined RUN curves changed')
    for kind,names in ids.items():
        if set(names)-{i.name for i in getattr(bpy.data,kind)}:raise ValueError('Saved source datablock missing: '+kind)
    for slot,row in MOTIONS.items():
        data,unused=export_action(profile,rig,bpy.data.actions[action_name(slot)],loop=row['loop'])
        if data!=(folder/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Saved8 source/native differs: '+slot)
    root=bytes.fromhex(json.loads((PACKAGE/'dash-source.json').read_text())['root_script_hex'])
    from scripts.scorpion.dash_layout import native_clip
    for slot,binding in bindings.items():
        data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop']);data=native_clip(data,root)if slot=='DASH_ATTACK'else data
        if data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Saved old33 native changed: '+slot)
    if sha(source)!=reference['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in reference['canonical_package_sha256'].items()):raise ValueError('Reviewed v1/canonical139 changed')
    report.update(candidate=str(target),candidate_sha256=sha(target),actual_source_support_guides=[g for g in reference['actual_source_support_guides']if g['slot']!='RUN']+guides)
    report['minimum_source_fixed_link_reach_margin_m']=min(v for g in report['actual_source_support_guides']for v in g['source_fixed_link_reach_margin_m'].values())
    report['run_refinement']=dict(reference_candidate_sha256=reference['candidate_sha256'],reference_authoring_sha256=sha(source_dir/'authoring.json'),native_world_trace_sha256=sha(args.native_run_trace),native_world_trace=str(args.native_run_trace.resolve()),measured_native_run_speed=75.,actual_top_size=size,source_forward_units_per_m=forward,source_contact_backstroke_m_per_tick=backstroke,contact_windows=[[0,2,'L'],[10,12,'R']],markers=RUN_MARKERS,run_action_fingerprint=new_run_fingerprint,preserved_other41_action_fingerprints=preserved,preserved_other7_native_sha256={s:sha(source_dir/'animations'/f'{s}.bin')for s in MOTIONS if s!='RUN'},arm_reach_guides=arm_guides,knee_pole_proof_sha256=sha(args.knee_pole_proof),knee_poles=knee_poles,actual_source_quarter_tick_leg_guards=quarters,maximum_quarter_tick_leg_rotation_radians=max_quarter,maximum_near_loop_quarter_tick_leg_rotation_radians=max_near_quarter,quarter_tick_leg_rotation_limit_radians=.5,reference_source_and_canonical_untouched=True,airborne_foot_recovery_is_animation_only=True,physics_clocks_flags_unchanged=True)
    (folder/'authoring.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(candidate=str(target),sha256=sha(target),run_only=True,other7_native_exact=True,other41_actions_exact=True,contact_backstroke_m_per_tick=backstroke)))


if __name__=='__main__':main()
