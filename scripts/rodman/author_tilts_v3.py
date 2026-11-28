"""Retiming-only V1 right-arm orientation path; no new aiming frame or mesh.

V1's validated closed-socket orientations are redistributed across startup
and recovery by measured native angular arc. All active poses, Idle joins,
Mid/Low, UpLeft and current21/12/63 stay exact. The failed V2 remains intact.
The unchanged strict524 audit, including source.05/native2 shoulders, decides
whether resampling/packing remains acceptable; arc estimates are not a pass.
"""
import bisect
import json
import math
import os
from pathlib import Path
import sys
import traceback
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.rodman import author_tilts as A
from scripts.rodman import kit_pose as K
from scripts.rodman import tilt_data as T
from scripts.rodman.author_kit import curves
from scripts.rodman.audit_kit import worlds
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action

BASE_AUTHOR='ae0e168b8716a71bb39d6e1be6101399e19aaf6dc1a782c41569fe41a09fec2a'
BASE_AUDIT='bad3d0e9f687259cae1a7e397fbee3c49af44828dcf609074dfd0bbb494b0ba0'
V1_SOURCE='2d1ae035cbe57ad545f64f1f97edd774df84f611163f98b7fe12def4f0dc32b0'
V2_SOURCE='87b95ca6578a38906f24bd23f2bdad2530e88f106ea5e0e9d97974ca8380d4e5'
ARC_BUDGET='82ccf7c37d72498c4211571c4afc4f294675a7145fa2c33c53656f66d25876cf'
ORIGINAL_SOLVE=K.solve;ORIGINAL_WEIGHT=T.weight
CURRENT=None;SOURCE_CURVES={};WARP={};WARP_ROWS=[];USED=[]


def angle(a,b):return math.acos(float(np.clip((np.trace(a.T@b)-1)/2,-1,1)))


def prepare_v1(folder):
    author=A.read(folder/'authoring.json');source=Path(author['candidate']);profile=load_profile(ROOT/'extra_characters/Rodman/profile.json')
    if A.sha(source)!=V1_SOURCE or not author['pass_all']:raise ValueError('Exact original V1 source25 required for shoulder-safe orientation path')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];indices=[j['index']for j in profile['joints']if j['name']in('upper_arm.R','forearm.R','hand.R')]
    for slot,row in T.TILTS.items():
        action=bpy.data.actions[row['action']];data=(folder/'animations'/(slot+'.bin')).read_bytes()
        if export_action(profile,rig,action,loop=False)[0]!=data or A.sha(folder/'animations'/(slot+'.bin'))!=author['new_animation_reports'][slot]['sha256']:raise ValueError('Actual immutable V1 source/native identity changed')
        if slot not in('FTILT_HIGH','UP_TILT'):continue
        selected={}
        for name in('upper_arm.R','forearm.R'):
            selected[name]=[]
            for axis in range(3):
                matches=[c for c in curves(action)if(c.data_path,c.array_index)==(f'pose.bones["{name}"].rotation_euler',axis)]
                if len(matches)!=1 or any(k.interpolation!='LINEAR'for k in matches[0].keyframe_points):raise ValueError('Actual V1 right path must remain explicit linear Euler keys')
                selected[name].append([(float(k.co[0]),float(k.co[1]))for k in matches[0].keyframe_points])
        SOURCE_CURVES[slot]=selected;tracks=decode_tracks(data,26)
        for start,end in((1,row['markers']['HIT_ON']),(row['markers']['HIT_OFF'],row['duration'])):
            times=[q/64 for q in range(start*64,end*64+1)];cost=[0.];prior=[np.asarray(worlds(tracks,start,profile)[i])[:3,:3]for i in indices];arc=0.
            for tick in times[1:]:
                now=[np.asarray(worlds(tracks,tick,profile)[i])[:3,:3]for i in indices];step=max(angle(a,b)for a,b in zip(prior,now));arc+=step;cost.append(cost[-1]+step+.1/64);prior=now
            WARP[slot,start,end]=(times,cost);WARP_ROWS.append(dict(slot=slot,original_interval=[start,end],native_sampling_step=1/64,actual_max_joint_angular_arc=arc,phase_bias_radians_per_tick=.1,estimated_quintic_maximum_quarter_step=1.875*cost[-1]/(end-start)/4,estimate_is_not_strict_or_contact_acceptance=True))


def interpolate(points,t):
    times=[p[0]for p in points];i=bisect.bisect_right(times,t)-1
    if i<0:return points[0][1]
    if i>=len(points)-1:return points[-1][1]
    x,a=points[i];y,b=points[i+1];return a+(b-a)*(t-x)/(y-x)


def source_tick(slot,tick):
    row=T.TILTS[slot];on,off=row['markers']['HIT_ON'],row['markers']['HIT_OFF']
    if tick<=1 or on<=tick<=off or tick>=row['duration']:return tick
    start,end=(1,on)if tick<on else(off,row['duration']);times,cost=WARP[slot,start,end];u=(tick-start)/(end-start);u=u*u*u*(10+u*(-15+6*u));target=u*cost[-1];i=max(0,min(len(cost)-2,bisect.bisect_right(cost,target)-1));return times[i]+(times[i+1]-times[i])*(target-cost[i])/(cost[i+1]-cost[i])


def weight(slot,tick):
    global CURRENT
    CURRENT=slot,tick;return ORIGINAL_WEIGHT(slot,tick)


def solve(rig,side,target,carry,guide):
    slot,tick=CURRENT
    if side!='R'or slot not in SOURCE_CURVES:return ORIGINAL_SOLVE(rig,side,target,carry,guide)
    old_time=source_tick(slot,tick)
    for name,channels in SOURCE_CURVES[slot].items():rig.pose.bones[name].rotation_euler=tuple(interpolate(points,old_time)for points in channels)
    bpy.context.view_layer.update();hand=rig.pose.bones['hand.R'].head.copy();record=dict(slot=slot,tick=tick,actual_V1_source_tick=old_time,actual_hand_m=list(hand),unwarped_planned_target_m=list(target),hand_deviation_from_original_linear_target_m=(hand-target).length,orientation_source='Exact immutable V1 right Euler path; no pole or new absolute aiming frame')
    USED.append(record);return dict(side=side,**record)


def main():
    args=sys.argv[sys.argv.index('--')+1:];out=Path(args[args.index('--output')+1]).resolve();v1=ROOT/'artifacts/rodman/tilts-20261128/source-v1';v2=ROOT/'artifacts/rodman/tilts-20261128/source-v2'
    if out.exists():raise FileExistsError('Fresh V3 path-retiming output required')
    try:
        if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or A.sha(A.__file__)!=BASE_AUTHOR or A.sha(ROOT/'scripts/rodman/audit_tilts.py')!=BASE_AUDIT or A.sha(v1/'right-path-arc-budget-v1.json')!=ARC_BUDGET:raise ValueError('Exact frozen V1 author/audit/arc study and sole lease required')
        old=A.read(v1/'authoring.json');failed=A.read(v2/'audit-v1/source-native-tilt-audit.json');v2author=A.read(v2/'authoring.json')
        if A.sha(v2author['candidate'])!=V2_SOURCE or failed['pass_all']or len(failed['violations'])!=113 or any(r['kind']!='shoulder'or r['slot']!='UP_TILT'for r in failed['violations']):raise ValueError('Actual failed V2 shoulder contact study required')
        evidence={str(p):A.sha(p)for p in(v1/'authoring.json',v1/'audit-v1/source-native-tilt-audit.json',v2/'authoring.json',v2/'audit-v1/source-native-tilt-audit.json',Path(old['candidate']),Path(v2author['candidate']))};bins={s:A.sha(v1/'animations'/(s+'.bin'))for s in T.TILTS};prepare_v1(v1);K.solve=solve;T.weight=weight;A.main();result=A.read(out/'authoring.json');(out/'base-authoring.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n');profile=A.read(ROOT/'extra_characters/Rodman/profile.json');kept=0;active=0
        for slot,row in T.TILTS.items():
            before=decode_tracks((v1/'animations'/(slot+'.bin')).read_bytes(),26);after=decode_tracks((out/'animations'/(slot+'.bin')).read_bytes(),26)
            if slot in('FTILT','FTILT_LOW')and A.sha(out/'animations'/(slot+'.bin'))!=bins[slot]:raise ValueError('V3 retiming changed a Mid/Low native BIN')
            for joint in profile['joints']:
                for q in range(row['duration']*4+1):
                    t=q/4;contact=row['markers']['HIT_ON']<=t<=row['markers']['HIT_OFF'];unowned=joint['name']not in('upper_arm.R','forearm.R')or slot not in SOURCE_CURVES
                    if unowned or contact or t<=1 or t==row['duration']:
                        i=joint['index']
                        if before[i].sample(t)!=after[i].sample(t):raise ValueError('V3 retiming changed an undeclared native local/active/Idle pose: '+str((slot,joint['name'],t)))
                        kept+=int(unowned);active+=int(contact)
        if any(A.sha(p)!=h for p,h in evidence.items())or any(A.sha(v1/'animations'/(s+'.bin'))!=h for s,h in bins.items()):raise ValueError('Fresh V3 changed immutable V1/V2 evidence')
        result.update(helper_sha256=A.sha(__file__),base_author_helper_sha256=BASE_AUTHOR,right_path_retiming_v3=dict(preserved_V1_V2_evidence_sha256=evidence,actual_native_angular_budget_sha256=ARC_BUDGET,orientation_reference_source_sha256=V1_SOURCE,actual_phase_maps=WARP_ROWS,integer_source_times_and_hand_paths=USED,changed_only_HIGH_UP_R_startup_recovery=True,unchanged_native_local_rows=kept,unchanged_native_active_rows=active,Mid_Low_native_BINs_exact=True,UpLeft_and_other_native_local_tracks_exact=True,all_active_and_Idle_poses_exact=True,body_mesh_and_pole_frames_not_changed=True,strict524_source_point05_native2_shoulders_all_geometry_and_full_movies_pending=True))
        (out/'authoring.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(dict(pass_all=True,source_Actions=25,V1_path_retimed_only=True,strict524_and_visual_acceptance_pending=True)))
    except BaseException:
        out.mkdir(parents=True,exist_ok=True);failure=traceback.format_exc();(out/'exception-v3.txt').write_text(failure,encoding='utf-8',newline='\n');path=out/'authoring.json'
        if path.exists():
            result=A.read(path);result.update(pass_all=False,V3_exception=failure);path.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
        raise


if __name__=='__main__':main()
