"""DASH-only native16..17 RUN join; preserve reviewed RUN and six other study clips."""
import argparse
import copy
import json
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'.venv/Lib/site-packages')]
from scripts.scorpion.source_contract import PACKAGE,sha,scene_fingerprint,action_fingerprint,curves,assert_preserved,digest
from scripts.scorpion.pose import copy_pose,apply_pose
from scripts.scorpion.combat_pose import CombatPosing
from scripts.scorpion.motion_data import MOTIONS,action_name
from scripts.scorpion.motion_pose import pose
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.scorpion.dash_layout import native_clip

DASH_MARKERS=dict(START=0,DRIVE_PEAK=8,NATIVE_RUN_JOIN=16,NATIVE_RUN_JOIN_END=17,COAST_BRACE=23,END=29)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use parent existing lease')
    p=argparse.ArgumentParser();p.add_argument('--reference-study',type=Path,required=True);p.add_argument('--native-transition-proof',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);reference_dir=args.reference_study.resolve();folder=args.output_dir.resolve();old=json.loads((reference_dir/'authoring.json').read_text(encoding='utf-8'));source=Path(old['candidate']);proof=json.loads(args.native_transition_proof.read_text(encoding='utf-8'))
    if folder.exists():raise FileExistsError('Preserve prior candidate/evidence')
    if sha(source)!=old['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in old['canonical_package_sha256'].items()):raise ValueError('Reviewed RUN source/qualified139 baseline changed')
    positives=[r for r in proof['rows']if r['requested_statuses']]
    if not proof['pass_all']or proof['candidate_sha256']!=old['candidate_sha256']or proof['rom_sha256']!=old['captured_native_baseline']['rom_sha256']or len(proof['rows'])!=14 or len(positives)!=6 or any(not r['first_run_pose_replaces_old_pose_without_tween']or r['actual_first_run_pose_max_error']>=1e-5 or r['actual_first_run_clock']!=0 or r['native_dash_to_run']!=16 for r in positives):raise ValueError('Actual native nonblending16..17 transition proof differs')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json');assert_preserved(old['preserved_assets']);before=scene_fingerprint();old_actions={a.name:action_fingerprint(a)for a in bpy.data.actions}
    if len(old_actions)!=42 or action_fingerprint(bpy.data.actions[action_name('RUN')])!=old['run_refinement']['run_action_fingerprint']:raise ValueError('Reviewed42 Actions/RUN curve identity differs')
    bindings=json.loads((PACKAGE/'animation_sources.json').read_text())['bindings'];neutral=bpy.data.actions[bindings['NSP_GROUND']['action']];rig.animation_data.action=neutral;rig.animation_data.action_slot=neutral.slots[0];scene.frame_set(0);base=copy_pose(rig);rig.animation_data.action=None;posing=CombatPosing(rig,base,profile)
    ids={kind:[i.name for i in getattr(bpy.data,kind)]for kind in old['original_datablock_ids']};name=action_name('DASH');bpy.data.actions.remove(bpy.data.actions[name]);action=bpy.data.actions.new(name);action.use_fake_user=True;previous={};guides=[]
    for tick in range(30):
        rig.animation_data.action=None;scene.frame_set(tick)
        if tick<=16:source_phase=tick*29/16;targets,support=pose(posing,'DASH',source_phase);phase='drive-return'
        else:source_phase=(tick-17)*30/12;targets,support=pose(posing,'RUN_BRAKE',source_phase);phase='declined-run-coast-brace'
        errors={s:(rig.pose.bones['foot.'+s].head-targets[s]).length for s in 'LR'};reach={}
        for side in 'LR':
            upper,lower,end=[rig.pose.bones[n+'.'+side]for n in ('thigh','shin','foot')];maximum=(lower.bone.head_local-upper.bone.head_local).length+(end.bone.head_local-lower.bone.head_local).length;reach[side]=maximum-(targets[side]-upper.head).length
            if reach[side]<1e-5:raise ValueError('Actual DASH target unreachable: '+str((tick,side,reach[side])))
        heights={s:abs(rig.pose.bones['foot.'+s].head.z-posing.feet[s].z)for s in support}
        if max(errors.values())>.005 or max(heights.values(),default=0)>.005 or any(abs(targets[s].z-posing.feet[s].z)>1e-6 for s in support):raise ValueError('Unchanged DASH5mm target/support guard fails: '+str((tick,errors,heights)))
        if tick in (0,16,17,29)and max(abs(rig.pose.bones[n].matrix_basis[r][c]-m[r][c])for n,m in base.items()for r in range(4)for c in range(4))>2e-5:raise ValueError('Actual DASH native join/neutral differs: '+str(tick))
        guides.append(dict(slot='DASH',frame=tick,support_sides=support,source_foot_targets={s:list(v)for s,v in targets.items()},source_ankle_error_m=errors,source_fixed_link_reach_margin_m=reach,source_support_height_error_m=heights,authored_phase=phase,original_pose_phase=source_phase));rig.animation_data.action=action
        for j in profile['joints']:
            if j['index']in profile['authoring']['immutable_joints']:continue
            bone=rig.pose.bones[j['name']];angle=bone.matrix_basis.to_euler('XYZ',previous[bone.name])if bone.name in previous else bone.matrix_basis.to_euler('XYZ');bone.rotation_euler=angle;previous[bone.name]=angle.copy();bone.keyframe_insert('rotation_euler',frame=tick,group=bone.name)
            if j['index']in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=tick,group=bone.name)
        rig.animation_data.action=None
    for c in curves(action):
        for k in c.keyframe_points:k.interpolation='LINEAR'
    for marker,tick in DASH_MARKERS.items():action.pose_markers.new(marker).frame=tick
    data,entry=export_action(profile,rig,action,loop=False);entry['markers']=DASH_MARKERS;tracks=decode_tracks(data,26);run=decode_tracks((reference_dir/'animations/RUN.bin').read_bytes(),26)
    if any(t.duration!=29 or t.loop or t.initial!=t.final for t in tracks.values()):raise ValueError('Native DASH duration/finite endpoints changed')
    for tick in (16,16.25,16.5,16.75,17):
        if any(tracks[i].sample(tick)!=run[i].sample(0)for i in range(26)):raise ValueError('Actual native DASH transition does not exactly match RUN0: '+str(tick))
    folder.mkdir(parents=True);(folder/'animations').mkdir();(folder/'animations/DASH.bin').write_bytes(data)
    for slot,row in MOTIONS.items():
        if slot=='DASH':continue
        payload,unused=export_action(profile,rig,bpy.data.actions[action_name(slot)],loop=row['loop'])
        if payload!=(reference_dir/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Protected RUN/other6 native changed: '+slot)
        (folder/'animations'/f'{slot}.bin').write_bytes(payload)
    preserved={n:h for n,h in old_actions.items()if n!=name};new_dash_fingerprint=action_fingerprint(action)
    if scene_fingerprint()!=before or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in preserved.items()):raise ValueError('Original art/rig/other41 source Actions changed')
    rig.animation_data.action=None;apply_pose(rig,base);scene.frame_set(0);scene['scorpion_major_motion_study']='Original8 major motions: measured RUN stride and DASH native16..17 join. Native world travel omitted; C0 attack/TransN unchanged.'
    target=folder/'scorpion-motions.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target));bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False);rig=bpy.data.objects['HumanoidRig']
    if scene_fingerprint()!=before or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in preserved.items())or action_fingerprint(bpy.data.actions[name])!=new_dash_fingerprint:raise ValueError('Saved original art/rig/41Actions/newDASH curve identity changed')
    for kind,names in ids.items():
        if set(names)-{i.name for i in getattr(bpy.data,kind)}:raise ValueError('Saved source ID lost: '+kind)
    for slot,row in MOTIONS.items():
        payload,unused=export_action(profile,rig,bpy.data.actions[action_name(slot)],loop=row['loop'])
        if payload!=(folder/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Saved8 motion/BIN differs: '+slot)
    root=bytes.fromhex(json.loads((PACKAGE/'dash-source.json').read_text())['root_script_hex'])
    for slot,binding in bindings.items():
        payload,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop']);payload=native_clip(payload,root)if slot=='DASH_ATTACK'else payload
        if payload!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Old33 clip/C0 changed: '+slot)
    if sha(source)!=old['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in old['canonical_package_sha256'].items()):raise ValueError('Reviewed RUN/canonical139 changed')
    result=copy.deepcopy(old);result.update(candidate=str(target),candidate_sha256=sha(target),actual_source_support_guides=[r for r in old['actual_source_support_guides']if r['slot']!='DASH']+guides);result['animation_reports']['DASH']=entry
    result['minimum_source_fixed_link_reach_margin_m']=min(x for r in result['actual_source_support_guides']for x in r['source_fixed_link_reach_margin_m'].values())
    result['dash_transition_refinement']=dict(reference_candidate_sha256=old['candidate_sha256'],reference_authoring_sha256=sha(reference_dir/'authoring.json'),native_transition_proof_sha256=sha(args.native_transition_proof),native_transition_proof=str(args.native_transition_proof.resolve()),prior_run_refinement_digest=digest(old['run_refinement']),preserved_other41_action_fingerprints=preserved,preserved_other7_native_sha256={s:sha(reference_dir/'animations'/f'{s}.bin')for s in MOTIONS if s!='DASH'},dash_action_fingerprint=new_dash_fingerprint,markers=DASH_MARKERS,actual_native_run_threshold=16.,exact_native_join_samples=[16,16.25,16.5,16.75,17],source_drive_phase_retimed_to_native_join=True,source_late_brace_only_when_run_not_selected=True,original_native_dash_duration_ticks=29,physics_clocks_flags_unchanged=True,c0_dash_attack_and_transn_unchanged=True)
    (folder/'authoring.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(candidate=str(target),sha256=sha(target),dash_only=True,other41_actions_exact=True,run_and_other6_native_exact=True,native_join_exact_16_through17=True)))


if __name__=='__main__':main()
