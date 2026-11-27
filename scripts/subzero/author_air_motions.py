"""Fresh ten-Action blue ninja air study, preserving72/43/43 and actual roots."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.subzero.source_contract import snapshot,compare,retain_original_ids
from scripts.subzero.native_specials import local
from scripts.subzero.dash_data import native_clip as dash_clip
from scripts.subzero.air_data import SLOTS,configuration,markers
from scripts.subzero.air_layout import native_clip,split_body
from scripts.subzero.air_pose import pose,restore

PACKAGE=ROOT/'extra_characters/SubZero'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,value):Path(path).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')


def sample(rig,action,tick):
    rig.animation_data.action=None
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update();rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];whole=math.floor(tick);bpy.context.scene.frame_set(whole,subframe=tick-whole);bpy.context.view_layer.update()
    return{b.name:b.matrix_basis.copy()for b in rig.pose.bones}


def matrix_error(a,b):return max(abs(a[n][r][c]-b[n][r][c])for n in a for r in range(4)for c in range(4))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing lease required')
    p=argparse.ArgumentParser();p.add_argument('--reference-dir',type=Path,required=True);p.add_argument('--native-phase',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.output_dir.resolve()
    if folder.exists():raise FileExistsError('Keep every source attempt')
    reference=json.loads((a.reference_dir/'reference.json').read_text(encoding='utf-8'));phase=json.loads(a.native_phase.read_text(encoding='utf-8'));specs=configuration(reference,phase)
    if phase['reference_sha256']!=sha(a.reference_dir/'reference.json')or reference['rom_sha256']!=phase['rom_sha256']:raise ValueError('Exact own native/source proofs required')
    baseline=reference['canonical72_files'];source=PACKAGE/'subzero.blend'
    if sha(source)!=reference['source_sha256']or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Current blue72 source differs')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;scene.render.fps=60;scene.render.fps_base=1.;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json');before=snapshot();old_markers={v.name:[[m.name,m.frame]for m in v.pose_markers]for v in bpy.data.actions};retained=retain_original_ids();bindings={s:r for s,r in json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8')).items()if isinstance(r,dict)and'action'in r};manifest=json.loads((PACKAGE/'export-manifest.json').read_text(encoding='utf-8'))
    if len(before['actions'])!=43 or before['actions']!=reference['all43_action_curves']or len(bindings)!=43:raise ValueError('All43 exact source Actions and43 native bindings required')
    def old_export(slot):
        row=bindings[slot];data,unused=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
        if slot=='DASH_ATTACK':d=manifest['dash_authoring'];data=dash_clip(data,bytes.fromhex(d['original_root_script_hex']),d['native_reference'])
        return data
    old_native={}
    for slot in bindings:
        data=old_export(slot)
        if data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Original43 source/native mismatch: '+slot)
        old_native[slot]=hashlib.sha256(data).hexdigest()
    neutral=sample(rig,bpy.data.actions[bindings['IDLE']['action']],0);run_action=bpy.data.actions[bindings['RUN']['action']];run_duration=manifest['animations']['RUN']['report']['duration_ticks'];run_start=sample(rig,run_action,0);run_end=sample(rig,run_action,run_duration);run_loop=matrix_error(run_start,run_end)
    if run_loop>2e-5:raise ValueError('Actual owned RUN source loop differs')
    run_samples=[sample(rig,run_action,tick*run_duration/specs['RUN_TURN']['duration_ticks'])for tick in range(specs['RUN_TURN']['duration_ticks']+1)]
    roots={(r['slot'],r['tick']):r for r in phase['root_rows']if r['initial_facing']==1}
    if any(r['actual_root_trs']!=roots[r['slot'],r['tick']]['actual_root_trs']for r in phase['root_rows']):raise ValueError('Root programme TRS must remain the measured facing-independent local contract')
    fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);detail=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
    if len(geometry.tris)!=741:raise ValueError('Actual selected blue741 faces required')
    clouds={}
    for tri in geometry.tris:
        for corner in tri.corners:clouds.setdefault(corner[0],set()).add(tuple(corner[1]))
    clouds={i:np.asarray(sorted(q),float)for i,q in clouds.items()};size=reference['actual_attribute_size'];conversion=np.eye(4);conversion[:3,:3]=profile['authoring_to_runtime'];inverse=np.linalg.inv(conversion);rest_inverse=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']];bind=[np.asarray(m)for m in runtime_world_matrices(profile)]
    def world():return[conversion@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inverse[j['index']]@inverse@bind[j['index']]for j in profile['joints']]
    def maximum(left,right):return max(float(np.linalg.norm((q@left[i][:3,:3].T+left[i][:3,3])-(q@right[i][:3,:3].T+right[i][:3,3]),axis=1).max())*size for i,q in clouds.items())
    def floor(matrices):return min(float((q@matrices[i][:3,:3].T+matrices[i][:3,3])[:,1].min())*size for i,q in clouds.items())
    restore(rig,neutral);neutral_world=world();restore(rig,run_start);run_world=world();family=dict(run0_to_idle_source_basis_max_difference=matrix_error(run_start,neutral),run0_to_idle_actual_vertex_native=maximum(run_world,neutral_world),run0_to_actual_loop_source_matrix_error=run_loop,run0_to_actual_loop_semantic_exact=True)
    poses={};worlds={};guides=[];bodies={};payloads={};reports={};joins=[]
    for slot,row in specs.items():
        name=row['action_name']
        if name in bpy.data.actions:raise ValueError('Do not overwrite old source Action: '+name)
        current=[];current_world=[]
        for tick in range(row['duration_ticks']+1):
            root=roots.get((slot,tick));guide=pose(rig,slot,tick,row,neutral,run_samples[tick]if slot=='RUN_TURN'else run_start,root,Matrix(profile['authoring_to_runtime']).inverted());matrices=world();current.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones});prefix=np.asarray(local(root['actual_root_trs']))if root is not None and slot!='RUN_TURN'else np.eye(4);current_world.append([prefix@m for m in matrices])
            support=guide['support'];errors={side:(rig.pose.bones['foot.'+side].head-guide['targets'][side]).length for side in support if side in guide['targets']}
            ground=slot in('RUN_TURN','JUMP_SQUAT','LANDING_LIGHT','LANDING_HEAVY');ground_floor=floor(matrices)if ground else None
            if max(errors.values(),default=0)>.002:raise ValueError('Source grounded foot target differs: '+str((slot,tick,errors)))
            if ground_floor is not None and ground_floor< -2:raise ValueError('Actual source-ground floor escapes unchanged2native bound: '+str((slot,tick,ground_floor)))
            guides.append(dict(slot=slot,tick=tick,support=support,source_grounded_foot_error_m=errors,actual_source_ground_floor_native=ground_floor,targets={s:list(v)for s,v in guide['targets'].items()},acting={k:v for k,v in guide.items()if k not in('targets','support')},native_world_travel_omitted=True))
        poses[slot]=current;worlds[slot]=current_world;action=bpy.data.actions.new(name);action.use_fake_user=True;rig.animation_data.action=action;previous={}
        for tick,bases in enumerate(current):
            scene.frame_set(tick)
            for b in rig.pose.bones:b.matrix_basis=bases[b.name]
            for j in profile['joints']:
                if j['index']in profile['authoring']['immutable_joints']:continue
                b=rig.pose.bones[j['name']];b.rotation_mode='XYZ';angle=b.matrix_basis.to_euler('XYZ',previous[b.name])if b.name in previous else b.matrix_basis.to_euler('XYZ');b.rotation_euler=angle;previous[b.name]=angle.copy();b.keyframe_insert('rotation_euler',frame=tick,group=b.name)
                if j['index']in profile['authoring']['translation_joints']:b.keyframe_insert('location',frame=tick,group=b.name)
        for c in _curves(action):
            for key in c.keyframe_points:key.interpolation='LINEAR'
        for label,tick in markers(slot,row).items():action.pose_markers.new(label).frame=tick
        body,report=export_action(profile,rig,action,loop=row['loop']);data=native_clip(slot,body,reference);split_body(slot,data,body,reference);bodies[slot]=body;payloads[slot]=data;reports[slot]=dict(action=name,report=report,body_sha256=hashlib.sha256(body).hexdigest(),sha256=hashlib.sha256(data).hexdigest(),markers=markers(slot,row),native_flags=row['native_flags'])
    def join(label,left,right,limit=.003):
        error=maximum(left,right);joins.append(dict(name=label,actual_source_composed_vertex_native=error,limit_native=limit))
        if error>limit:raise ValueError('Full source/actual741 composed join differs: '+str(joins[-1]))
    join('RunTurn0_to_actual_owned_RUN0',worlds['RUN_TURN'][0],run_world)
    for facing in(-1,1):
        old_top=np.asarray(local((0,facing*math.pi/2,0,0,0,0,1,1,1)));new_top=np.asarray(local((0,-facing*math.pi/2,0,0,0,0,1,1,1)));join('RunTurn28_opposed_TopN_to_actual_RUN0_facing'+str(facing),[old_top@m for m in worlds['RUN_TURN'][-1]],[new_top@m for m in run_world])
    if matrix_error(poses['JUMP_SQUAT'][3],poses['JUMP_SQUAT'][4])>2e-5:raise ValueError('Whole shared takeoff pose must hold at both3 and4')
    for slot in('JUMP_F','JUMP_B'):join(slot+'0_to_shared_squat3',worlds[slot][0],worlds['JUMP_SQUAT'][3])
    for slot,row in specs.items():
        if slot=='RUN_TURN':continue
        if slot not in('JUMP_F','JUMP_B'):join(slot+'0_to_shared_neutral',worlds[slot][0],neutral_world)
        if slot=='AIR_JUMP_B':
            retained=roots[slot,row['duration_ticks']];root=np.asarray(local(retained['actual_root_trs']));compensation=np.eye(4);compensation[:3,3]=retained['prospective_pelvis_translation_native'];expected=[root@compensation@m for m in neutral_world]
            join('AIR_JUMP_B_terminal_source_neutral_under_exact_retained_root',worlds[slot][-1],expected)
            residual=maximum(expected,neutral_world)
            if residual>2:raise ValueError('Actual preserved native terminal rotation residual exceeds existing2native visible seam bound: '+str(residual))
            joins.append(dict(name='AIR_JUMP_B_retained_native_terminal_rotation_residual',actual_source_composed_vertex_native=maximum(worlds[slot][-1],neutral_world),derived_actual_native_root_only_residual=residual,actual_root_ejection_exit_expected_residual=residual,unchanged_visible_seam_bound_native=2.,root_rotation_not_cancelled=True))
        else:join(slot+'_terminal_to_shared_neutral',worlds[slot][-1],neutral_world)
    if compare(before,snapshot()):raise ValueError('All43 original Actions/art/shaders/pixels/rig must stay exact')
    if any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Read-only author changed canonical input')
    report=dict(source_sha256=sha(source),profile_sha256=sha(PACKAGE/'profile.json'),model_sha256=sha(PACKAGE/'character.bin'),baseline72_files=baseline,reference_sha256=sha(a.reference_dir/'reference.json'),native_phase_sha256=sha(a.native_phase),motion_tuning=specs,original_native_clips=old_native,original43_pose_markers=old_markers,original_source_contract_sha256=hashlib.sha256(json.dumps(before,sort_keys=True).encode()).hexdigest(),retained_zero_user_ids=retained,actual_native_faces=741,actions=reports,source_run_family_comparison=family,source_composed_full_body_joins=joins,source_ground_guides=guides,shared_takeoff_hold=[3,4],unused_squat_resource_tail=[5,specs['JUMP_SQUAT']['duration_ticks']],placeholder_Fall_holds=False,root_programs_and_complete_opaque_spans_preserved=True,world_physics_and25_body_native_playback_pending=True,live_gameplay_verified=False)
    scene['subzero_air_authoring']=json.dumps(report);scene['subzero_air_original_source_contract']=json.dumps(before);restore(rig,neutral);scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0;folder.mkdir(parents=True);(folder/'animations').mkdir();(folder/'body-animations').mkdir()
    for slot,data in payloads.items():(folder/'animations'/f'{slot}.bin').write_bytes(data);(folder/'body-animations'/f'{slot}.bin').write_bytes(bodies[slot])
    candidate=folder/'subzero-air-motions.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate));bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);rig=bpy.data.objects['HumanoidRig'];differences=compare(before,snapshot())
    if differences:raise ValueError('Saved source changed original43/art/unusedIDs: '+json.dumps(differences[:3]))
    if old_markers!={name:[[m.name,m.frame]for m in bpy.data.actions[name].pose_markers]for name in old_markers}:raise ValueError('Saved old43 markers differ')
    for slot in bindings:
        if hashlib.sha256(old_export(slot)).hexdigest()!=old_native[slot]:raise ValueError('Saved original43 source/native mismatch: '+slot)
    if len(bpy.data.actions)!=53:raise ValueError('Saved source must have exactly43 old plus10 new editable Actions')
    for slot,row in specs.items():
        data,unused=export_action(profile,rig,bpy.data.actions[row['action_name']],loop=row['loop'])
        if data!=bodies[slot]or native_clip(slot,data,reference)!=payloads[slot]:raise ValueError('Saved new source/native mismatch: '+slot)
    if any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Saved study changed canonical72')
    report.update(candidate=str(candidate),candidate_sha256=sha(candidate),all43_original_actions_and43_original_clips_and72_files_exact=True,saved_readback_passed=True,source_saved_only_to_ignored_candidate=True);write(folder/'authoring.json',report);print(json.dumps(dict(candidate=str(candidate),sha256=report['candidate_sha256'],new_actions=len(specs),all_old_preserved=True)))


if __name__=='__main__':main()
