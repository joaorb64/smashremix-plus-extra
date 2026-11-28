"""Visual V3: measured V2 acting with one actual keyed guard RNA reference.

The failed V2 compared evaluated keyframes to a pre-keying matrix. This take
defines GUARD once from evaluated RAPID_LOOP0, then writes those exact shared
rotation channels at every native guard checkpoint. Source/native geometry and
ready/loop bounds are unchanged; original17 and rejected V1/V2 stay immutable.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback
import bpy

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief import author_punches as A
from scripts.zangief import author_punches_v2 as G
from scripts.zangief import punch_visual_v2 as D
from scripts.zangief.punch_data import PUNCHES,join_reference
from scripts.blitz_humanoid.export_animation import export_action

BASE_AUTHOR=G.BASE_AUTHOR
V2_AUTHOR='aad2260cf06ea094086f19a3f9f4b694254d5fe0275b9467cf3b48a3425e8ad0'


def canonical_guard_keys(action,slot,channels):
    curves={(c.data_path,c.array_index):c for c in A.inspect.curves(action)};count=0
    for quarter in range(PUNCHES[slot]['duration']*4+1):
        tick=quarter/4
        if join_reference(slot,tick)!='GUARD':continue
        for name,values in channels.items():
            for axis,value in enumerate(values):
                curve=curves[(f'pose.bones["{name}"].rotation_euler',axis)]
                key=curve.keyframe_points.insert(tick,value,options={'FAST','REPLACE'});key.interpolation='LINEAR';count+=1
    for curve in curves.values():curve.update()
    action.update_tag();return count


def main():
    p=argparse.ArgumentParser();p.add_argument('--ground-capture',type=Path,required=True);p.add_argument('--dispatch',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--plan',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output.resolve();v1=ROOT/'artifacts/zangief/jabs-20261128/source-v1';v2=ROOT/'artifacts/zangief/jabs-20261128/source-v2';result=dict(pass_all=False,installed=False,new_native_or_gameplay_accepted=False)
    if out.exists():raise FileExistsError('Fresh keyed-guard V3 output required')
    out.mkdir(parents=True)
    def save():(out/'authoring.json').write_bytes(A.contract.encode(result))
    try:
        if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or A.contract.sha(A.__file__)!=BASE_AUTHOR or A.contract.sha(G.__file__)!=V2_AUTHOR or A.contract.sha(v1/'root-full-punch-visual-review-v1.json')!=D.NEGATIVE_ROOT_REVIEW:raise ValueError('Frozen V1/base/V2 helpers and actual negative root review/sole lease required')
        old=A.read(v1/'authoring.json');failed=A.read(v2/'authoring.json');design=A.read(a.plan)
        if not old['pass_all']or A.contract.sha(v1/'authoring.json')!=G.V1_AUTHOR or A.contract.sha(old['candidate'])!=G.V1_SOURCE or failed['pass_all']or "('RAPID_LOOP', 0.25, 'GUARD', 3.7044283089926466e-05)"not in failed.get('exception','')or design['visual_refinement_v2']['data_sha256']!=A.contract.sha(D.__file__):raise ValueError('Actual failed V2 raw-vs-keyed GUARD witness and measured visual plan required')
        v1_files={s:A.contract.sha(v1/'animations'/(s+'.bin'))for s in PUNCHES};failed_sha=A.contract.sha(v2/'authoring.json');seed=A.qualified_seed(ROOT/'extra_characters/Zangief',a.ground_capture,a.dispatch,a.reference,a.plan);rig,profile,proof=seed['rig'],seed['profile'],seed['proof'];original=proof['all17_Actions'];idle=A.inspect.sample(rig,bpy.data.actions[proof['animations']['IDLE']['action']],0);guides=G.guide(rig,idle,profile)
        G.pose(rig,idle,guides,'RAPID_LOOP',0);raw_guard={b.name:b.matrix_basis.copy()for b in rig.pose.bones};raw_RNA={n:list(rig.pose.bones[n].rotation_euler)for n in D.CHANGED};A.ARMS=set(D.CHANGED);guard=None;guard_channels=None;reports={};construction=[];joins=[];precision={}
        # LOOP first establishes one cross-action reference, never a per-row
        # self-reference. Source order does not alter any native clock/event.
        order=['RAPID_LOOP']+[s for s in PUNCHES if s!='RAPID_LOOP']
        for slot in order:
            row=PUNCHES[slot]
            if row['action']in bpy.data.actions:raise ValueError('Never overwrite a preserved source Action')
            poses=[]
            for tick in range(row['duration']+1):
                detail=G.pose(rig,idle,guides,slot,tick);poses.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones});construction.append(dict(slot=slot,tick=tick,**detail))
            action=bpy.data.actions.new(row['action']);action.use_fake_user=True;action['original_design']='Original chest-level open-hand wrestling strikes; acquired fingers unchanged';rig.animation_data.action=action;previous={}
            for tick,bases in enumerate(poses):
                bpy.context.scene.frame_set(tick)
                for b in rig.pose.bones:b.matrix_basis=bases[b.name]
                for j in profile['joints']:
                    if j['index']in profile['authoring']['immutable_joints']:continue
                    b=rig.pose.bones[j['name']];b.rotation_euler=b.matrix_basis.to_euler('XYZ',previous[b.name])if b.name in previous else b.matrix_basis.to_euler('XYZ');previous[b.name]=b.rotation_euler.copy();b.keyframe_insert('rotation_euler',frame=tick,group=b.name)
                    if j['index']in profile['authoring']['translation_joints']:b.keyframe_insert('location',frame=tick,group=b.name)
            for curve in A.inspect.curves(action):
                for key in curve.keyframe_points:key.interpolation='LINEAR'
            if slot=='RAPID_LOOP':
                guard=A.inspect.sample(rig,action,0);guard_channels={n:list(rig.pose.bones[n].rotation_euler)for n in D.CHANGED}
                precision=dict(definition='Single actual evaluated initial keyed RAPID_LOOP0 before native interpolation refinement',raw_guard_RNA=raw_RNA,actual_keyed_guard_rotation_channels=guard_channels,raw_to_keyed_basis_error_by_joint={n:max(abs(guard[n][r][c]-raw_guard[n][r][c])for r in range(4)for c in range(4))for n in raw_guard},all_guard_rows_use_this_one_reference=True,no_join_tolerance_change=True)
            canonical_guard_keys(action,slot,guard_channels)
            for i,(on,off)in enumerate(row['windows']):action.pose_markers.new('HIT_'+str(i)+'_ON').frame=on;action.pose_markers.new('HIT_'+str(i)+'_OFF').frame=off
            if 'ready'in row:action.pose_markers.new('NATIVE_READY').frame=row['ready']
            binary,report=export_action(profile,rig,action,loop=row['loop']);interpolation=A.refine_native_coordinates(rig,profile,action,row['duration'],binary,row['loop']);canonical_count=canonical_guard_keys(action,slot,guard_channels);again,_=export_action(profile,rig,action,loop=row['loop'])
            if again!=binary:raise ValueError('Actual keyed guard normalization changed native integer BIN; inspect before accepting')
            path=out/'animations'/(slot+'.bin');path.parent.mkdir(exist_ok=True);path.write_bytes(binary);reports[slot]=dict(action=action.name,sha256=A.contract.sha(path),report=report,interpolation=interpolation,canonical_actual_guard_rotation_keys=canonical_count)
            for quarter in range(row['duration']*4+1):
                tick=quarter/4;actual=A.inspect.sample(rig,action,tick)
                if any(max(abs(actual[b.name][r][c]-idle[b.name][r][c])for r in range(4)for c in range(4))>2e-5 for b in rig.pose.bones if b.name not in D.CHANGED):raise ValueError('V3 moved unowned Idle pelvis/feet/hand bases')
                label=join_reference(slot,tick)
                if label:
                    target=idle if label=='IDLE'else guard;error=max(abs(actual[n][r][c]-m[r][c])for n,m in target.items()for r in range(4)for c in range(4))
                    if error>2e-5:raise ValueError('V3 misses actual keyed status/ready join: '+str((slot,tick,label,error)))
                    joins.append(dict(slot=slot,tick=tick,reference=label,maximum_basis_error=error))
        if len(joins)!=204 or A.inspect.digest(A.inspect.assets(rig))!=proof['source_asset_sha256']or any(A.inspect.digest(A.inspect.action_record(bpy.data.actions[n]))!=h for n,h in original.items())or len(bpy.data.actions)!=23:raise ValueError('Original17/assets/source23 or actual204 joins changed')
        candidate=out/'zangief-punches.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False);bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);rig=bpy.data.objects['HumanoidRig']
        if A.inspect.digest(A.inspect.assets(rig))!=proof['source_asset_sha256']or any(A.inspect.digest(A.inspect.action_record(bpy.data.actions[n]))!=h for n,h in original.items())or len(bpy.data.actions)!=23:raise ValueError('Actual save/readback changed original17/assets/source23')
        for slot,row in{**proof['animations'],**{s:dict(action=r['action'],loop=PUNCHES[s]['loop'])for s,r in reports.items()}}.items():
            binary,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop']);folder=ROOT/'extra_characters/Zangief'if slot in proof['animations']else out
            if binary!=(folder/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Saved old17/new6 native reexport changed: '+slot)
        before=G.packed_metrics(v1,profile);after=G.packed_metrics(out,profile);comparisons=[]
        def find(rows,slot,tick,side):return next(r for r in rows if(r['slot'],r['tick'],r['side'])==(slot,tick,side))
        for slot,row in PUNCHES.items():
            for pulse,(on,off)in enumerate(row['windows']):
                side=row['sides'][pulse]if'sides'in row else row['side'];oldm,newm=find(before,slot,on,side),find(after,slot,on,side);comparisons.append(dict(slot=slot,tick=on,side=side,V1_actual_packed=oldm,V3_actual_packed=newm))
                if newm['whole_hand_rear_plane_clearance_m']<.010 or newm['wrist_height_relative_shoulder_m']<oldm['wrist_height_relative_shoulder_m']+.15:raise ValueError('V3 actual packed strike lacks measured chest-height/clearance improvement')
        for side in('L','R'):
            oldm,newm=find(before,'RAPID_LOOP',0,side),find(after,'RAPID_LOOP',0,side);comparisons.append(dict(slot='RAPID_LOOP',tick=0,side=side,V1_actual_packed=oldm,V3_actual_packed=newm))
            if newm['whole_hand_rear_plane_clearance_m']<.010 or newm['wrist_height_relative_shoulder_m']<oldm['wrist_height_relative_shoulder_m']+.12:raise ValueError('V3 actual packed rapid guard remains low or crosses torso projection')
        if find(after,'JAB_3',5,'L')['wrist_forward_from_shoulder_m']<find(after,'JAB_1',5,'L')['wrist_forward_from_shoulder_m']+.040:raise ValueError('V3 third strike is not measurably longer')
        if A.contract.inventory(ROOT/'extra_characters/Zangief')!=seed['before']or A.contract.sha(old['candidate'])!=G.V1_SOURCE or A.contract.sha(v2/'authoring.json')!=failed_sha or any(A.contract.sha(v1/'animations'/(s+'.bin'))!=h for s,h in v1_files.items()):raise ValueError('Source-only V3 altered current43 or immutable V1/V2 evidence')
        result.update(pass_all=True,candidate=str(candidate),candidate_sha256=A.contract.sha(candidate),source_lineage_sha256=proof['source_sha256'],canonical43_RAW=seed['before'],source_asset_sha256=proof['source_asset_sha256'],preserved17_actions=original,new6_actions={r['action']:A.inspect.digest(A.inspect.action_record(bpy.data.actions[r['action']]))for r in reports.values()},preserved17_native=proof['animations'],new_animation_reports=reports,actual_old_Action_count=17,actual_new_Action_count=23,qualified_ground_capture=str(a.ground_capture.resolve()),qualified_ground_ROM_sha256=seed['build']['rom_sha256'],qualified_native_proof_sha256=seed['qualified_native_proof_sha256'],dispatch_sha256=seed['dispatch_sha256'],reference_sha256=seed['reference_sha256'],plan_sha256=seed['plan_sha256'],source_status_ready_joins=joins,source_integer_construction=construction,own_guard_basis={n:[list(r)for r in m]for n,m in guard.items()},save_reload_all17_and_new6_reexports_passed=True,helper_sha256=A.contract.sha(__file__),punch_data_sha256=A.contract.sha(ROOT/'scripts/zangief/punch_data.py'),native_dispatch_scope=A.read(a.dispatch)['boundaries'],native_dispatch_non1P_control=A.read(a.dispatch)['native_non1P_bonus_control'],base_author_helper_sha256=BASE_AUTHOR,actual_keyed_guard_precision=precision,visual_refinement_v2=dict(source_revision=3,data_sha256=A.contract.sha(D.__file__),negative_root_review_sha256=D.NEGATIVE_ROOT_REVIEW,preserved_V1_source_sha256=G.V1_SOURCE,preserved_V1_author_sha256=G.V1_AUTHOR,preserved_failed_V2_author_sha256=failed_sha,changed_basis_domain=sorted(D.CHANGED),pelvis_feet_hand_finger_bases_exact=True,actual_measured_source_guide=G.MEASURED_GUIDE,actual_packed_V1_V3_comparisons=comparisons,all_V1_actual_packed_metrics=before,all_V3_actual_packed_metrics=after,open_hand_geometry_preserved=True,closed_fist_claim=False,strict522_and_whole_movies_pending=True))
        save();print(json.dumps(dict(pass_all=True,source_Actions=23,single_actual_keyed_guard=True,strict522_and_visual_acceptance_pending=True)))
    except BaseException:
        result.update(pass_all=False,exception=traceback.format_exc());save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
