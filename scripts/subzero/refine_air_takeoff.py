"""Fresh V2: measured rapid-arm weighting and target-preserving Squat1/2 fold.

All43 canonical Actions/BINs and the other five first-study clips stay exact.
This edits only the ignored working copy; original source/helpers are retained.
"""
import argparse
import copy
import hashlib
import inspect
import json
import math
import os
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Euler,Matrix,Vector

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.subzero import air_pose
from scripts.subzero.author_air_motions import sample,matrix_error
from scripts.subzero.source_contract import snapshot,compare
from scripts.subzero.dash_data import native_clip as dash_clip
from scripts.subzero.air_layout import native_clip
from scripts.subzero.probe_air_takeoff_fit import redistribute_fold_keys
from scripts.subzero.native_specials import local

PACKAGE=ROOT/'extra_characters/SubZero'
CHANGED=('JUMP_SQUAT','JUMP_F','JUMP_B','LANDING_LIGHT','LANDING_HEAVY')
ARM_BONES=('upper_arm.L','forearm.L','upper_arm.R','forearm.R')


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,value):Path(path).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole lease only')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--fit',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=args.output_dir.resolve()
    if folder.exists():raise FileExistsError('Keep every original candidate/attempt')
    old=json.loads((args.study_dir/'authoring.json').read_text(encoding='utf-8'));fit=json.loads(args.fit.read_text(encoding='utf-8'));candidate=fit['candidates'][0];source=Path(old['candidate'])
    if not fit['pass_all']or not candidate['strict_preset_pass']or len(fit['candidates'])!=1 or candidate['amplitude']!=.25 or fit['source_sha256']!=old['candidate_sha256']or sha(source)!=old['candidate_sha256']or not candidate['original_foot_targets_preserved']:raise ValueError('Exact approved one-candidate strict trial required')
    if any(sha(PACKAGE/n)!=h for n,h in old['baseline72_files'].items()):raise ValueError('Keep current72 canonical inputs')
    reference_path=args.study_dir.parent/'reference-v1/reference.json';phase_path=args.study_dir.parent/'native-phase-v1.json';reference=json.loads(reference_path.read_text(encoding='utf-8'));phase=json.loads(phase_path.read_text(encoding='utf-8'))
    if sha(reference_path)!=old['reference_sha256']or sha(phase_path)!=old['native_phase_sha256']:raise ValueError('Keep exact own reference/phase')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json');before=snapshot();base_contract=json.loads(scene['subzero_air_original_source_contract'])
    if len(bpy.data.actions)!=53 or compare(base_contract,before)or len(base_contract['actions'])!=43:raise ValueError('All43 original art/rig/Actions plus10 first-study Actions required')
    original_markers={a.name:[[m.name,m.frame]for m in a.pose_markers]for a in bpy.data.actions};manifest=json.loads((PACKAGE/'export-manifest.json').read_text(encoding='utf-8'));bindings={s:r for s,r in json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8')).items()if isinstance(r,dict)and'action'in r}
    def old_export(slot):
        row=bindings[slot];data,unused=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
        if slot=='DASH_ATTACK':d=manifest['dash_authoring'];data=dash_clip(data,bytes.fromhex(d['original_root_script_hex']),d['native_reference'])
        return data
    for slot in bindings:
        if old_export(slot)!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Old43 source/native mismatch before refinement: '+slot)
    neutral=sample(rig,bpy.data.actions[bindings['IDLE']['action']],0);roots={(r['slot'],r['tick']):r for r in phase['root_rows']if r['initial_facing']==1};report=copy.deepcopy(old);guides={(r['slot'],r['tick']):r for r in report['source_ground_guides']}
    template=inspect.getsource(air_pose.pose);needle='acting=max(gather,tuck,settle)'
    if template.count(needle)!=1:raise ValueError('Frozen original arm-weight expression differs')
    namespace=dict(air_pose.__dict__);exec(compile(template.replace(needle,'acting=max(.25*gather,tuck,.25*settle)'),'<SubZero approved rapid-contact refinement>','exec'),namespace);private_pose=namespace['pose']
    changes=[];expected_arms={};updated_guides={};arm_paths={'pose.bones["'+n+'"].rotation_euler'for n in ARM_BONES}
    for slot in CHANGED:
        row=old['motion_tuning'][slot];action=bpy.data.actions[row['action_name']];curves={(c.data_path,c.array_index):c for c in _curves(action)};values={}
        for tick in range(row['duration_ticks']+1):
            original_angles={n:Euler(tuple(curves['pose.bones["'+n+'"].rotation_euler',i].evaluate(tick)for i in range(3)),'XYZ')for n in ARM_BONES}
            guide=private_pose(rig,slot,tick,row,neutral,neutral,roots.get((slot,tick)),Matrix(profile['authoring_to_runtime']).inverted());updated_guides[slot,tick]=guide
            # Retain the original numeric charts/handles when slow tuck is
            # already dominant; only the rapid-contact arm construction changes.
            original_weight=max(guide['gather'],guide['tuck'],guide['settle']);new_weight=max(.25*guide['gather'],guide['tuck'],.25*guide['settle'])
            if new_weight==original_weight:continue
            for name in ARM_BONES:values[name,tick]=list(rig.pose.bones[name].matrix_basis.to_euler('XYZ',original_angles[name]))
        for curve in _curves(action):
            if curve.data_path not in arm_paths:continue
            name=curve.data_path.split('"')[1];saved=[(list(k.co),list(k.handle_left),list(k.handle_right))for k in curve.keyframe_points];touched=[]
            for key in curve.keyframe_points:
                tick=round(key.co.x)
                if(name,tick)not in values:continue
                target=values[name,tick][curve.array_index]
                if target!=key.co.y:changes.append(dict(slot=slot,bone=name,tick=tick,axis=curve.array_index,old=key.co.y,new=target));key.co.y=target;touched.append(tick)
                expected_arms[slot,tick,name]=values[name,tick]
            curve.update()
            for key,prior in zip(curve.keyframe_points,saved):
                if round(key.co.x)not in touched:key.handle_left=prior[1];key.handle_right=prior[2]
        action.update_tag();rig.update_tag(refresh={'OBJECT'});scene.frame_set(-3);bpy.context.view_layer.update()
    fold_rows=redistribute_fold_keys(rig,bpy.data.actions[old['motion_tuning']['JUMP_SQUAT']['action_name']],old['motion_tuning']['JUMP_SQUAT'],guides)
    if max(abs(a['new_common_hip_shift_m']-b['new_common_hip_shift_m'])for a,b in zip(fold_rows,candidate['target_preserving_fold_keys']))>1e-7:raise ValueError('Approved measured fold construction changed')
    for slot,tick,name in expected_arms:
        sample(rig,bpy.data.actions[old['motion_tuning'][slot]['action_name']],tick)
        if max(abs(a-b)for a,b in zip(rig.pose.bones[name].rotation_euler,expected_arms[slot,tick,name]))>2e-6:raise ValueError('Actual refined arm key evaluation differs')
    allowed={old['motion_tuning'][s]['action_name']for s in CHANGED};differences=compare(before,snapshot())
    if any(d.get('kind')!='actions'or d.get('name')not in allowed for d in differences):raise ValueError('Refinement changed art/rig/old43 or another new Action: '+str(differences[:3]))
    if original_markers!={n:[[m.name,m.frame]for m in bpy.data.actions[n].pose_markers]for n in original_markers}:raise ValueError('No source markers may change')
    C=np.eye(4);C[:3,:3]=profile['authoring_to_runtime'];Ci=np.linalg.inv(C);bind=[np.asarray(m)for m in runtime_world_matrices(profile)];rest_inverse=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']]
    def source_world():return[C@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inverse[j['index']]@Ci@bind[j['index']]for j in profile['joints']]
    fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);detail=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']]);clouds={}
    if len(geometry.tris)!=741:raise ValueError('Exact selected741 required')
    for triangle in geometry.tris:
        for corner in triangle.corners:clouds.setdefault(corner[0],set()).add(tuple(corner[1]))
    clouds={i:np.asarray(sorted(points),float)for i,points in clouds.items()};size=reference['actual_attribute_size']
    reports={};payloads={};bodies={};protected={}
    for slot,row in old['motion_tuning'].items():
        action=bpy.data.actions[row['action_name']];body,detail=export_action(profile,rig,action,loop=row['loop']);binary=native_clip(slot,body,reference)
        if slot not in CHANGED:
            if body!=(args.study_dir/'body-animations'/f'{slot}.bin').read_bytes()or binary!=(args.study_dir/'animations'/f'{slot}.bin').read_bytes()or snapshot()['actions'][action.name]!=before['actions'][action.name]:raise ValueError('Another new Action/BIN changed: '+slot)
            protected[slot]=dict(action_curves_raw_exact=True,body_sha256=hashlib.sha256(body).hexdigest(),native_sha256=hashlib.sha256(binary).hexdigest())
        reports[slot]=dict(action=action.name,report=detail,body_sha256=hashlib.sha256(body).hexdigest(),sha256=hashlib.sha256(binary).hexdigest(),markers=old['actions'][slot]['markers'],native_flags=old['actions'][slot]['native_flags']);bodies[slot]=body;payloads[slot]=binary
    # Re-evaluate integer construction metadata against the actual modified
    # curves. Foot targets remain the original explicit targets for all five.
    fold_by_tick={r['tick']:r for r in fold_rows}
    for(slot,tick),guide in updated_guides.items():
        action=bpy.data.actions[old['motion_tuning'][slot]['action_name']];sample(rig,action,tick);stored=guides[slot,tick];compensation=Vector(guide.get('source_root_translation_compensation_m',(0,0,0)))
        acting={k:v for k,v in guide.items()if k not in('targets','support')};acting['rapid_contact_arm_factor']=.25
        if slot=='JUMP_SQUAT'and tick in fold_by_tick:
            acting['source_pelvis_vertical_acting_m']=fold_by_tick[tick]['new_common_hip_shift_m'];acting['target_preserving_knee_fold_refinement']=fold_by_tick[tick]
            for reach in acting['reach']:
                if reach['kind']!='leg':continue
                side=reach['side'];target=Vector(stored['targets'][side]);distance=(target-rig.pose.bones['thigh.'+side].head).length;a=reach['upper_length_m'];b=reach['lower_length_m'];reach.update(requested_distance_m=distance,reach_reserve_m=min(distance-abs(a-b),a+b-distance),target_error_m=(rig.pose.bones['foot.'+side].head-target).length)
        errors={side:(rig.pose.bones['foot.'+side].head-Vector(target)-compensation).length for side,target in stored['targets'].items()}
        if max(errors.values(),default=0)>5e-5:raise ValueError('Refined source changed an original explicit foot target')
        ground=slot in('JUMP_SQUAT','LANDING_LIGHT','LANDING_HEAVY');world=source_world();floor=min(float((points@world[i][:3,:3].T+world[i][:3,3])[:,1].min())*size for i,points in clouds.items())if ground else None
        if floor is not None and floor< -2:raise ValueError('Integer source-ground floor escaped existing2 bound')
        stored.update(source_grounded_foot_error_m=errors,actual_source_ground_floor_native=floor,acting=acting)
    source_joins=[];squat3=sample(rig,bpy.data.actions[old['motion_tuning']['JUMP_SQUAT']['action_name']],3);squat4=sample(rig,bpy.data.actions[old['motion_tuning']['JUMP_SQUAT']['action_name']],4)
    if matrix_error(squat3,squat4)>2e-5:raise ValueError('Shared3..4 hold changed')
    for slot in('JUMP_F','JUMP_B'):
        start=sample(rig,bpy.data.actions[old['motion_tuning'][slot]['action_name']],0);error=matrix_error(squat3,start);source_joins.append(dict(slot=slot,all26_source_basis_matrix_error=error))
        if error>2e-5:raise ValueError('Coherent ground jump0 does not match shared takeoff3')
    def composed(slot,tick):
        sample(rig,bpy.data.actions[old['motion_tuning'][slot]['action_name']],tick);values=source_world();root=roots.get((slot,tick));prefix=np.asarray(local(root['actual_root_trs']))if root is not None and slot!='RUN_TURN'else np.eye(4)
        return[prefix@m for m in values]
    def visible_error(left,right):return max(float(np.linalg.norm((points@left[i][:3,:3].T+left[i][:3,3])-(points@right[i][:3,:3].T+right[i][:3,3]),axis=1).max())*size for i,points in clouds.items())
    sample(rig,bpy.data.actions[bindings['IDLE']['action']],0);neutral_world=source_world();sample(rig,bpy.data.actions[bindings['RUN']['action']],0);run_world=source_world();fresh_joins=[]
    def join(name,left,right):
        error=visible_error(left,right);fresh_joins.append(dict(name=name,actual_source_composed_vertex_native=error,limit_native=.003,calculated_rigid_FK_evaluated_skin_audit_still_pending=True))
        if error>.003:raise ValueError('Fresh full741 rigid-FK source boundary differs: '+name)
    join('RunTurn0_to_actual_owned_RUN0',composed('RUN_TURN',0),run_world)
    turn_end=old['motion_tuning']['RUN_TURN']['duration_ticks']
    for facing in(-1,1):
        before_top=np.asarray(local((0,facing*math.pi/2,0,0,0,0,1,1,1)));after_top=np.asarray(local((0,-facing*math.pi/2,0,0,0,0,1,1,1)))
        join('RunTurn_terminal_opposed_TopN_to_actual_RUN0_facing'+str(facing),[before_top@m for m in composed('RUN_TURN',turn_end)],[after_top@m for m in run_world])
    for slot in('JUMP_F','JUMP_B'):join(slot+'0_to_shared_squat3',composed(slot,0),composed('JUMP_SQUAT',3))
    for slot,row in old['motion_tuning'].items():
        if slot=='RUN_TURN':continue
        if slot not in('JUMP_F','JUMP_B'):join(slot+'0_to_shared_neutral',composed(slot,0),neutral_world)
        if slot=='AIR_JUMP_B':
            retained=roots[slot,row['duration_ticks']];prefix=np.asarray(local(retained['actual_root_trs']));translation=np.eye(4);translation[:3,3]=retained['prospective_pelvis_translation_native'];expected=[prefix@translation@m for m in neutral_world]
            join('AIR_JUMP_B_terminal_source_neutral_under_exact_retained_root',composed(slot,row['duration_ticks']),expected);residual=visible_error(expected,neutral_world)
            if residual>2:raise ValueError('Preserved AIR_B exit residual exceeds existing2 bound')
            fresh_joins.append(dict(name='AIR_JUMP_B_retained_native_terminal_rotation_residual',actual_source_composed_vertex_native=visible_error(composed(slot,row['duration_ticks']),neutral_world),derived_actual_native_root_only_residual=residual,actual_root_ejection_exit_expected_residual=residual,unchanged_visible_seam_bound_native=2.,root_rotation_not_cancelled=True))
        else:join(slot+'_terminal_to_shared_neutral',composed(slot,row['duration_ticks']),neutral_world)
    if len(fresh_joins)!=22:raise ValueError('All22 fresh full-body source boundaries required')
    for slot in bindings:
        if old_export(slot)!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Refinement changed original43 native clips')
    report.update(actions=reports,source_ground_guides=list(guides.values()),first_candidate_source_composed_full_body_joins=old['source_composed_full_body_joins'],source_composed_full_body_joins=fresh_joins,rapid_contact_refinement=dict(first_candidate=str(source),first_candidate_sha256=old['candidate_sha256'],approved_trial_sha256=sha(args.fit),changed_new_actions=list(CHANGED),arm_weight='max(.25*gather,tuck,.25*settle)',slow_tuck_and_Fall_unchanged=True,arm_key_changes=changes,fold_keys=fold_rows,protected_other_five=protected,coherent_source_takeoff_joins=source_joins,original_foot_targets_preserved=True,all43_original_source_native_and72_inputs_preserved=True),strict_full_quarter_hurt_evaluated_native_world_and_visuals_pending=True)
    for key in('candidate','candidate_sha256','saved_readback_passed','all43_original_actions_and43_original_clips_and72_files_exact'):report.pop(key,None)
    scene['subzero_air_authoring']=json.dumps(report);air_pose.restore(rig,neutral);scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0;folder.mkdir(parents=True);(folder/'animations').mkdir();(folder/'body-animations').mkdir()
    for slot in bodies:(folder/'body-animations'/f'{slot}.bin').write_bytes(bodies[slot]);(folder/'animations'/f'{slot}.bin').write_bytes(payloads[slot])
    output=folder/'subzero-air-motions.blend';bpy.ops.wm.save_as_mainfile(filepath=str(output));bpy.ops.wm.open_mainfile(filepath=str(output),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];after=snapshot();differences=compare(before,after)
    if len(bpy.data.actions)!=53 or any(d.get('kind')!='actions'or d.get('name')not in allowed for d in differences):raise ValueError('Saved readback changed protected old43/otherfive/art/unused IDs')
    if original_markers!={n:[[m.name,m.frame]for m in bpy.data.actions[n].pose_markers]for n in original_markers}:raise ValueError('Saved source markers changed')
    for slot in bindings:
        if old_export(slot)!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Saved source old43 native differs')
    for slot,row in report['motion_tuning'].items():
        body,unused=export_action(profile,rig,bpy.data.actions[row['action_name']],loop=row['loop'])
        if body!=bodies[slot]or native_clip(slot,body,reference)!=payloads[slot]:raise ValueError('Saved new clip differs from re-export: '+slot)
    if any(sha(PACKAGE/n)!=h for n,h in old['baseline72_files'].items())or sha(source)!=old['candidate_sha256']:raise ValueError('Refinement changed canonical72 or first candidate')
    report.update(candidate=str(output),candidate_sha256=sha(output),saved_readback_passed=True,all43_original_actions_and43_original_clips_and72_files_exact=True,source_saved_only_to_ignored_candidate=True);write(folder/'authoring.json',report);print(json.dumps(dict(candidate=str(output),sha256=report['candidate_sha256'],all_old_and_other_five_preserved=True)),flush=True)


if __name__=='__main__':main()
