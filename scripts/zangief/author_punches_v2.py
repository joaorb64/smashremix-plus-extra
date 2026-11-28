"""Fresh V2 chest-level acting on original17; V1 source23 stays immutable.

Reuses the frozen successful author/codec/preservation engine, declaring only
spine plus four arm rotations as the new acting domain. Actual source anatomy
sets chest guard/reach; actual packed V1/V2 metrics prove the visual correction.
"""
import json
import os
from pathlib import Path
import sys
import traceback
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.zangief import author_punches as A
from scripts.zangief import punch_visual_v2 as D
from scripts.zangief.punch_data import PUNCHES,acting
from scripts.zangief.tilt_pose import apply,solve_hinge_chain

BASE_AUTHOR='de19196bcf4e26e1cc569eb54b6866e3ba203ca9c906d53793f847eff78a1646'
V1_SOURCE='d94919bc25c662f05c9c9331aa9115214a4fba613c5d0eee6df1427caa30e45b'
V1_AUTHOR='6576e9963499996beb8815062fefe6d89b8fe8058e2ae25fcb35a6e81ca31d03'
MEASURED_GUIDE={}
ORIGINAL_GUIDE=A.guide_from_reference


def parts(rig):
    result={n:[]for n in('pelvis','spine','hand.L','hand.R')};graph=bpy.context.evaluated_depsgraph_get();faces=0
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH':continue
        e=obj.evaluated_get(graph);mesh=e.to_mesh()
        try:
            if len(mesh.vertices)!=len(obj.data.vertices):raise ValueError('Actual source topology changed')
            faces+=len(mesh.polygons)
            for original,vertex in zip(obj.data.vertices,mesh.vertices):
                groups=[g for g in original.groups if g.weight>1e-6]
                if len(groups)!=1 or abs(groups[0].weight-1)>1e-6:raise ValueError('Preserve actual rigid source ownership')
                name=obj.vertex_groups[groups[0].group].name
                if name in result:result[name].append(e.matrix_world@vertex.co)
        finally:e.to_mesh_clear()
    if faces!=4093 or any(not q for q in result.values()):raise ValueError('Actual4093 source torso/hands required')
    return result


def measured(rig):
    p=parts(rig);front=min(v.y for name in('pelvis','spine')for v in p[name]);result={}
    for side in('L','R'):
        hand=p['hand.'+side];upper=rig.pose.bones['upper_arm.'+side];wrist=rig.pose.bones['hand.'+side]
        result[side]=dict(wrist_m=list(wrist.head),whole_hand_forward_from_torso_m=front-min(v.y for v in hand),whole_hand_rear_plane_clearance_m=front-max(v.y for v in hand),wrist_forward_from_shoulder_m=upper.head.y-wrist.head.y,wrist_height_relative_shoulder_m=wrist.head.z-upper.head.z)
    return result


def pose(rig,idle,guides,slot,tick):
    apply(rig,idle);guard,strikes=acting(slot,tick);envelope=max(strikes.values());guard=max(guard,envelope)if slot.startswith('JAB_')else guard
    if guard==0 and envelope==0:return dict(guard_weight=0.,strike_weights=strikes,arms=[],exact_Idle=True,torso_yaw=0.,torso_lean=0.)
    yaw=(-strikes['L']+strikes['R'])*D.TORSO_YAW.get(slot,0.);lean=D.TORSO_LEAN*max(guard,envelope);rig.pose.bones['spine'].rotation_euler.z+=yaw;rig.pose.bones['spine'].rotation_euler.x+=lean;bpy.context.view_layer.update();carry=rig.pose.bones['spine'].matrix.to_quaternion()@guides['spine_q'].inverted();details=[]
    for side in('L','R'):
        g=guides['arms'][side];span=g['offset'].lerp(guides['v2_guard_spans'][side],guard)
        if strikes[side]:span=span.lerp(guides['v2_strike_spans'][slot][side],strikes[side])
        if(span-g['offset']).length<1e-10:continue
        target=rig.pose.bones['upper_arm.'+side].head+carry@span;details.append(solve_hinge_chain(rig,side,g,idle,carry,target))
    fixed=max(abs(b.matrix_basis[r][c]-idle[b.name][r][c])for b in rig.pose.bones if b.name not in D.CHANGED for r in range(4)for c in range(4))
    if fixed>2e-5:raise ValueError('V2 moved an undeclared pelvis/foot/hand/finger/source basis')
    return dict(guard_weight=guard,strike_weights=strikes,arms=details,torso_yaw=yaw,torso_lean=lean,maximum_unchanged_basis_error=fixed,actual_source_hand_metrics=measured(rig))


def guide(rig,idle,profile):
    global MEASURED_GUIDE
    g=ORIGINAL_GUIDE(rig,idle,profile);p=parts(rig);front=min(v.y for n in('pelvis','spine')for v in p[n]);g['v2_guard_spans']={};g['v2_strike_spans']={s:{}for s in D.STRIKE_FORWARD_SPAN};anatomy={}
    for side in('L','R'):
        arm=g['arms'][side];length=arm['upper_length_m']+arm['lower_length_m'];sign=-1 if side=='L'else 1;depth=max(abs(v.y-arm['wrist'].y)for v in p['hand.'+side]);span=Vector((sign*D.GUARD_INWARD_SPAN*length,front-depth-D.GUARD_CLEARANCE_M-arm['shoulder'].y,-D.GUARD_BELOW_SHOULDER_SPAN*length));g['v2_guard_spans'][side]=span
        for slot,reach in D.STRIKE_FORWARD_SPAN.items():g['v2_strike_spans'][slot][side]=Vector((sign*D.STRIKE_INWARD_SPAN*length,-reach*length,-D.STRIKE_BELOW_SHOULDER_SPAN*length))
        anatomy[side]=dict(actual_upper_link_m=arm['upper_length_m'],actual_lower_link_m=arm['lower_length_m'],actual_Idle_shoulder_m=list(arm['shoulder']),actual_Idle_wrist_m=list(arm['wrist']),actual_Idle_hand_depth_m=depth)
    calibration=[]
    for attempt in range(4):
        detail=pose(rig,idle,g,'RAPID_LOOP',0);metrics=detail['actual_source_hand_metrics'];calibration.append(dict(attempt=attempt,actual_guard_metrics=metrics,guard_spans={s:list(v)for s,v in g['v2_guard_spans'].items()}))
        if min(m['whole_hand_rear_plane_clearance_m']for m in metrics.values())>=D.GUARD_CLEARANCE_M:break
        if attempt==3:raise ValueError('Actual measured guard clearance did not converge within four declared trials')
        for side,m in metrics.items():
            deficit=D.GUARD_CLEARANCE_M-m['whole_hand_rear_plane_clearance_m']
            if deficit>0:g['v2_guard_spans'][side].y-=deficit+.003
            length=g['arms'][side]['upper_length_m']+g['arms'][side]['lower_length_m']
            if g['v2_guard_spans'][side].length>.92*length:raise ValueError('Measured compact guard uses too much actual fixed-link reach')
    MEASURED_GUIDE=dict(actual_torso_front_Y_m=front,actual_arm_anatomy=anatomy,guard_calibration=calibration,actual_guard_spans={s:list(v)for s,v in g['v2_guard_spans'].items()},actual_strike_spans={slot:{s:list(v)for s,v in rows.items()}for slot,rows in g['v2_strike_spans'].items()},source_hand_finger_geometry_unchanged=True,closed_fist_claim=False)
    apply(rig,idle);return g


def packed_metrics(folder,profile):
    import numpy as np
    import model_files as MF
    from scripts.blitz_humanoid.animation import decode_tracks
    from scripts.zangief.pose_coverage import worlds
    package=ROOT/'extra_characters/Zangief';f=MF.load(package/'main.bin',package/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);h=f.details['hi'];mesh,_=MF.decode_model(f,h['joints'],h['mobjs'],[(j.index,j.dl)for j in h['joints']]);wanted={'pelvis','spine','hand.L','hand.R'};indices={j['name']:j['index']for j in profile['joints']};clouds={i:set()for n,i in indices.items()if n in wanted}
    for t in mesh.tris:
        for c in t.corners:
            if c[0]in clouds:clouds[c[0]].add(tuple(c[1]))
    clouds={i:np.asarray(sorted(q),float)for i,q in clouds.items()};inverse=np.linalg.inv(np.asarray(profile['authoring_to_runtime']));result=[]
    for slot,row in PUNCHES.items():
        tracks=decode_tracks((folder/'animations'/(slot+'.bin')).read_bytes(),26)
        for tick in range(row['duration']+1):
            matrices=[np.asarray(m)for m in worlds(profile,tracks,tick)];posed={i:(q@matrices[i][:3,:3].T+matrices[i][:3,3])@inverse.T for i,q in clouds.items()};front=min(posed[indices[n]][:,1].min()for n in('pelvis','spine'))
            for side in('L','R'):
                i=indices['hand.'+side];upper=indices['upper_arm.'+side];hand=posed[i];wrist=inverse@matrices[i][:3,3];shoulder=inverse@matrices[upper][:3,3]
                result.append(dict(slot=slot,tick=tick,side=side,whole_hand_forward_from_torso_m=float(front-hand[:,1].min()),whole_hand_rear_plane_clearance_m=float(front-hand[:,1].max()),wrist_forward_from_shoulder_m=float(shoulder[1]-wrist[1]),wrist_height_relative_shoulder_m=float(wrist[2]-shoulder[2])))
    return result


def main():
    args=sys.argv[sys.argv.index('--')+1:];out=Path(args[args.index('--output')+1]).resolve();plan=Path(args[args.index('--plan')+1]).resolve();v1=ROOT/'artifacts/zangief/jabs-20261128/source-v1';negative=v1/'root-full-punch-visual-review-v1.json'
    try:
        if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or A.contract.sha(Path(A.__file__))!=BASE_AUTHOR or A.contract.sha(negative)!=D.NEGATIVE_ROOT_REVIEW or A.contract.sha(v1/'authoring.json')!=V1_AUTHOR:raise ValueError('Exact frozen V1/negative root review/base author and sole lease required')
        old=A.read(v1/'authoring.json');review=A.read(negative);design=A.read(plan)
        if A.contract.sha(old['candidate'])!=V1_SOURCE or review['accepted_for_native_punch_kit']or not review['refinement_required']or design['visual_refinement_v2']['data_sha256']!=A.contract.sha(Path(D.__file__)):raise ValueError('Actual rejected V1 and explicit new measured visual plan required')
        v1_files={n:A.contract.sha(v1/'animations'/(n+'.bin'))for n in PUNCHES};A.ARMS=set(D.CHANGED);A.pose=pose;A.guide_from_reference=guide;A.main();result=A.read(out/'authoring.json');(out/'base-authoring.json').write_bytes(A.contract.encode(result));before=packed_metrics(v1,A.load_profile(ROOT/'extra_characters/Zangief/profile.json'));after=packed_metrics(out,A.load_profile(ROOT/'extra_characters/Zangief/profile.json'));comparisons=[]
        def find(rows,slot,tick,side):return next(r for r in rows if(r['slot'],r['tick'],r['side'])==(slot,tick,side))
        for slot,row in PUNCHES.items():
            for pulse,(on,off)in enumerate(row['windows']):
                side=row['sides'][pulse]if'sides'in row else row['side'];oldm,newm=find(before,slot,on,side),find(after,slot,on,side);comparisons.append(dict(slot=slot,tick=on,side=side,V1_actual_packed=oldm,V2_actual_packed=newm))
                if newm['whole_hand_rear_plane_clearance_m']<.010 or newm['wrist_height_relative_shoulder_m']<oldm['wrist_height_relative_shoulder_m']+.15:raise ValueError('V2 actual packed strike lacks measured chest-height/clearance improvement')
        for side in('L','R'):
            oldm,newm=find(before,'RAPID_LOOP',0,side),find(after,'RAPID_LOOP',0,side);comparisons.append(dict(slot='RAPID_LOOP',tick=0,side=side,V1_actual_packed=oldm,V2_actual_packed=newm))
            if newm['whole_hand_rear_plane_clearance_m']<.010 or newm['wrist_height_relative_shoulder_m']<oldm['wrist_height_relative_shoulder_m']+.12:raise ValueError('V2 actual packed guard remains low or intersects torso projection')
        if find(after,'JAB_3',5,'L')['wrist_forward_from_shoulder_m']<find(after,'JAB_1',5,'L')['wrist_forward_from_shoulder_m']+.040:raise ValueError('V2 third strike is not measurably longer than first')
        if A.contract.sha(old['candidate'])!=V1_SOURCE or any(A.contract.sha(v1/'animations'/(n+'.bin'))!=h for n,h in v1_files.items()):raise ValueError('V2 changed preserved V1 source or native clips')
        result.update(helper_sha256=A.contract.sha(__file__),base_author_helper_sha256=BASE_AUTHOR,visual_refinement_v2=dict(data_sha256=A.contract.sha(Path(D.__file__)),negative_root_review_sha256=D.NEGATIVE_ROOT_REVIEW,preserved_V1_source_sha256=V1_SOURCE,preserved_V1_author_sha256=V1_AUTHOR,preserved_V1_native6=v1_files,changed_basis_domain=sorted(D.CHANGED),pelvis_feet_hand_finger_bases_exact=True,actual_measured_source_guide=MEASURED_GUIDE,actual_packed_V1_V2_comparisons=comparisons,all_V1_actual_packed_metrics=before,all_V2_actual_packed_metrics=after,open_hand_geometry_preserved=True,closed_fist_claim=False,strict522_and_whole_movies_pending=True))
        (out/'authoring.json').write_bytes(A.contract.encode(result));print(json.dumps(dict(pass_all=True,source_Actions=23,measured_visual_V2=True,strict_and_visual_acceptance_pending=True)))
    except BaseException:
        out.mkdir(parents=True,exist_ok=True);failure=traceback.format_exc();(out/'exception.txt').write_text(failure,encoding='utf-8',newline='\n')
        if(out/'authoring.json').exists():
            result=A.read(out/'authoring.json');result.update(pass_all=False,visual_V2_exception=failure);(out/'authoring.json').write_bytes(A.contract.encode(result))
        raise


if __name__=='__main__':main()
