"""Append unchanged endpoint-radial takes with six-rotation/canonical-tail V3.

Artifact-only source65; root executes via the existing sole heavy lease.
Old63 Actions/current102 stay intact. No binding, native, or public adoption.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import struct
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.subzero import entry_low_ready_public_contract_v1 as P
from scripts.subzero import cubic_source_export_canonical_tail_v1 as CX
from scripts.subzero import transition_six_rotation_cubic_v1 as SIX
from scripts.subzero import rotation_cubic_v1 as R
from scripts.subzero import transition_radial_bridge_v1 as PLANE
from scripts.subzero.preview_run_exact_plane_source63_v1 import verify as verify_run
from scripts.subzero.author_run_articulated_study_v2 import context_record,encoded,write_json,sha
from scripts.subzero.source_contract import snapshot,compare,retain_original_ids,value
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.subzero.motion_source_vertices import correspondence,actual_parity
from scripts.subzero.motion_hurtboxes import descriptors,compare_new
from scripts.subzero.motion_seams import compare as physical_seam
from scripts.subzero.audit_motions import worlds,transform
from scripts.subzero.native_specials import local
from scripts.subzero.air_stage import record_json as air_record
from scripts.subzero.air_data import SLOTS as AIR
from scripts.subzero.air_layout import native_clip as air_clip
from scripts.subzero.dash_data import native_clip as dash_clip

RUN_ACTION='SUBZERO_RUN_EXACT_PLANE_CUBIC_V6'
NEW={'DASH':'SUBZERO_DASH_CANONICAL_TAIL_CUBIC_V3','RUN_BRAKE':'SUBZERO_BRAKE_CANONICAL_TAIL_CUBIC_V3'}
DURATIONS={'RUN':20,'DASH':29,'RUN_BRAKE':30}
EDITED=('upper_arm.L','forearm.L','upper_arm.R','forearm.R')
SOURCE63='0be0fc30622be18961950e9641adedb6170107e899aac7de0b6a762ee26e9bad'
RUN_PACKET='d07e112169bc081a77c0eb7533481801420d10b2551748121a3ce90d4a908fc0'
VISUAL_SHA='9ff43c28fe91353ed9d30754fd0f84f97b08d2d995eb918a74607d772aa56fcb'
ARRAY_SHA='c6ea137e031b2707cb78f396f2b8e0ba0fac8cd0bcfe17d3ca34fe6283e6fe4a'
HOST_SHA='a90486e8b0ba70d2a11c9c101914ed53868723285f25193c50251bf29ac2d6cb'


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Root existing sole heavy lease required')
    ap=argparse.ArgumentParser(description=__doc__)
    for name in('package','run-study','run-visual-review','bridge-math-review','array-archive','tail-host-review','plan','output-dir'):ap.add_argument('--'+name,type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    package,study,output=args.package.resolve(),args.run_study.resolve(),args.output_dir.resolve()
    if output.exists()or not output.is_relative_to((ROOT/'artifacts/subzero').resolve())or any(output.is_relative_to(p)or p.is_relative_to(output)for p in(package,study)):
        raise ValueError('Fresh disjoint ignored source65 output required')
    run_author=verify_run(package,study);inventory=P.guard(package)['RAW'];plan=json.loads(args.plan.read_text())
    if (plan['schema']!='subzero-canonical-tail-transitions-source65-plan-v3'or plan['current102_RAW']!=inventory
            or plan['source63_sha256']!=SOURCE63 or plan['RUN_packet_sha256']!=RUN_PACKET):
        raise ValueError('Exact current102/accepted source63/RUN plan required')
    for name,h in plan['helpers_RAW'].items():
        if sha(ROOT/name)!=h:raise ValueError('Consumed helper changed: '+name)
    if (sha(study/'authoring.json')!='2e648af7212a2206b14e1e1c7f2f894aa20e738d8898dad0310cd0a69a7a848d'
            or run_author['candidate_sha256']!=SOURCE63 or run_author['candidate_native']['sha256']!=RUN_PACKET):
        raise ValueError('Use the actual V6 source, never the held V5 scene')
    if sha(args.run_visual_review)!=VISUAL_SHA:raise ValueError('Actual whole-cycle root visual seal required')
    review=json.loads(args.run_visual_review.read_text())
    if (review['schema']!='subzero-exact-plane-source63-V6-root-whole-cycle-visual-review-v1'
            or review['offline_compact_elbow_refinement_accepted_for_transition_integration']is not True
            or review['source65_transition_heavy_may_proceed_after_review']is not True
            or review['source63_sha256']!=SOURCE63 or review['packet_sha256']!=RUN_PACKET):
        raise ValueError('Whole-cycle approval does not grant old transition/native credit')
    if sha(args.bridge_math_review)!='cb26478f8c738eee3a66abb2159fa457eeef223a99ffbfe13b5d394dfcccce0e':
        raise ValueError('Actual endpoint-radial bridge assessment required')
    bridge_math=json.loads(args.bridge_math_review.read_text())
    if (bridge_math['schema']!='subzero-source65-endpoint-radial-bridge-math-review-v1'
            or bridge_math['failed_V1_refusal_sha256']!='df1621d939c8eafc79a464874a9d550128f8ece29ab587e422f0f3f55ccd4c07'
            or bridge_math['all_DASH_BRAKE_source_quarters_accepted']is not False):
        raise ValueError('Read-only bridge math must not be treated as a source pass')
    if sha(args.array_archive)!=ARRAY_SHA or sha(args.tail_host_review)!=HOST_SHA or plan['array_archive_sha256']!=ARRAY_SHA or plan['tail_host_review_sha256']!=HOST_SHA:
        raise ValueError('Actual archived source arrays and complete host-tail screen required')
    archived=json.loads(args.array_archive.read_text());host=json.loads(args.tail_host_review.read_text())
    if(host['schema']!='subzero-canonical-tail-source65-host-feasibility-v1'or host['host_screen_passed']is not True
            or len(host['source_TRS_proxy_rows'])!=319 or len(host['physical_seams'])!=49
            or archived['saved_source65_scene_or_native_CPU_or_full319_geometry_accepted']is not False):
        raise ValueError('Host proof cannot replace fresh actual source geometry')
    source=Path(run_author['candidate'])
    if sha(source)!=SOURCE63:raise ValueError('Protected source63 changed')
    profile=load_profile(package/'profile.json');manifest=json.loads((package/'export-manifest.json').read_text())
    if profile!=archived['profile']:raise ValueError('Archived actual source profile changed')
    def export_current(action,slot):
        return CX.export(profile,rig,action,slot,archived['slots'][slot],(package/'animations'/f'{slot}.bin').read_bytes())
    bindings={s:r for s,r in json.loads((package/'animation_sources.json').read_text()).items()if isinstance(r,dict)and'action'in r}
    if len(bindings)!=61:raise ValueError('Actual complete61 historical active roles required')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig']
    if len(bpy.data.actions)!=63 or any(n in bpy.data.actions for n in NEW.values()):raise ValueError('Append only2 to actual source63')
    if max(abs(rig.matrix_world[i][j]-float(i==j))for i in range(4)for j in range(4))>1e-8:raise ValueError('Original identity rig transform required')
    original={slot:bpy.data.actions[bindings[slot]['action']]for slot in NEW}
    idle=bpy.data.actions[bindings['IDLE']['action']]
    run=bpy.data.actions[RUN_ACTION]
    conversion=np.eye(4);conversion[:3,:3]=profile['authoring_to_runtime'];inverse=np.linalg.inv(conversion)
    bind=[np.asarray(m)for m in runtime_world_matrices(profile)]
    rest_i=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']]
    axes=Matrix(profile['authoring_to_runtime']).inverted()
    right,forward,up=(axes@Vector(v)for v in((1,0,0),(0,0,1),(0,1,0)))
    right.normalize();forward.normalize();up.normalize()

    def pose(action,tick):
        rig.animation_data_create();rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update();rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        whole=math.floor(tick);scene.frame_set(whole,subframe=tick-whole);bpy.context.view_layer.update()
        return[conversion@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest_i[j['index']]@inverse@bind[j['index']]for j in profile['joints']]

    def meshes():
        result={};graph=bpy.context.evaluated_depsgraph_get()
        for obj in scene.objects:
            if obj.type!='MESH'or obj.hide_render:continue
            evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh();m=conversion@np.asarray(evaluated.matrix_world)
            result[obj.name]=np.asarray([(m@np.asarray((*v.co,1.)))[:3]for v in mesh.vertices]);evaluated.to_mesh_clear()
        if not result:raise ValueError('Actual selected source meshes required')
        return result

    def hand_points():return{s:rig.pose.bones['hand.'+s].head.copy()for s in('L','R')}

    air_reference=air_record(json.loads((package/'air-source.json').read_text()),'reference')
    def old_packets():
        result={}
        for slot,row in bindings.items():
            raw,report=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
            if slot=='DASH_ATTACK':
                d=manifest['dash_authoring'];raw=dash_clip(raw,bytes.fromhex(d['original_root_script_hex']),d['native_reference'])
            elif slot in AIR:raw=air_clip(slot,raw,air_reference)
            if raw!=(package/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Historical packet changed: '+slot)
            result[slot]=hashlib.sha256(raw).hexdigest()
        r=json.loads((package/'run_source/profile.json').read_text());name=json.loads(r['historical_bindings_RAW'])['RUN']['action']
        raw,_=export_action(profile,rig,bpy.data.actions[name],loop=True)
        if raw!=bytes.fromhex(r['historical_RUN_hex']):raise ValueError('Original unbound RUN changed')
        return result

    pose(idle,0);before=snapshot();context_before=context_record();scene_before={k:value(scene[k])for k in scene.keys()}
    retained=retain_original_ids();old_native=old_packets()
    run_replay=export_current(run,'RUN')
    if hashlib.sha256(run_replay['packet']).hexdigest()!=RUN_PACKET:raise ValueError('Fresh source63 RUN CUBIC derivation differs')
    old_worlds={};old_hands={}
    for slot in DURATIONS:
        action=run if slot=='RUN'else original[slot]
        old_worlds[slot]={};old_hands[slot]={}
        for step in range(4*DURATIONS[slot]+1):
            old_worlds[slot][step]=pose(action,step/4);old_hands[slot][step]=hand_points()
    pose(run,0);spine0=rig.pose.bones['spine'].matrix.to_quaternion();guides={}
    for side in('L','R'):
        upper,lower,hand=(rig.pose.bones[n+'.'+side]for n in('upper_arm','forearm','hand'))
        lateral=(upper.head-rig.pose.bones['spine'].head).dot(right)
        if abs(lateral)<1e-6:raise ValueError('Actual source side is ambiguous')
        guides[side]=dict(a=(lower.head-upper.head).length,b=(hand.head-lower.head).length,outward=right*(1 if lateral>0 else-1))
        guides[side]['reference_R0']=PLANE.reference(upper.head,lower.head,hand.head,guides[side]['a'],guides[side]['b'])
    pose(idle,0)
    main=(package/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
    fighter=MF.load(package/'main.bin',package/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    detail=fighter.details['hi'];geometry,_=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
    if len(geometry.tris)!=741:raise ValueError('Selected741 triangles required')
    records=correspondence(scene,rig,profile,conversion,bind,geometry);clouds={}
    for tri in geometry.tris:
        for c in tri.corners:clouds.setdefault(c[0],set()).add(tuple(c[1]))
    clouds={i:np.asarray(sorted(v),float)for i,v in clouds.items()}
    baseline=worlds(decode_tracks((package/'animations/IDLE.bin').read_bytes(),26),0,profile)
    soles={i:float(transform(clouds[i],baseline[i])[:,1].min()*size)for i in(19,24)}
    floor0=min(float(transform(v,baseline[i])[:,1].min()*size)for i,v in clouds.items())
    hurt_raw,boxes=descriptors(main,profile);inherited=manifest['motion_geometry']['inherited_hurtbox_envelope']['maximum_signed_joint_local_exposure_native']
    if hashlib.sha256(hurt_raw).hexdigest()!=manifest['motion_geometry']['hurt_descriptor_sha256']:raise ValueError('Original hurt descriptors changed')
    output.mkdir(parents=True)
    write_json(output/'preflight.json',dict(schema='subzero-source65-transitions-preflight-v3',current102_RAW=inventory,source63_sha256=SOURCE63,old61_packets=old_native,root_visual_review_sha256=VISUAL_SHA,helpers_RAW=plan['helpers_RAW']))
    candidates={slot:original[slot].copy()for slot in NEW}
    for slot,action in candidates.items():action.name=NEW[slot];action.use_fake_user=True
    ik_rows=[]
    for slot,action in candidates.items():
        duration=DURATIONS[slot];curves={(c.data_path,c.array_index):c for c in _curves(action)}
        for name in EDITED:
            bone=rig.pose.bones[name]
            if bone.rotation_mode!='XYZ'or bone.constraints:raise ValueError('Original unconstrained XYZ arm required')
            for channel in range(3):
                c=curves[(f'pose.bones["{name}"].rotation_euler',channel)]
                if c.mute or c.modifiers or[k.co.x for k in c.keyframe_points]!=list(range(duration+1))or any(k.interpolation!='LINEAR'for k in c.keyframe_points):raise ValueError('Original dense LINEAR source curves required')
        previous={n:None for n in EDITED};hold={}
        def put(name,tick,euler):
            for channel in range(3):
                c=curves[(f'pose.bones["{name}"].rotation_euler',channel)];p=next((p for p in c.keyframe_points if p.co.x==tick),None)
                if p is None:p=c.keyframe_points.insert(tick,euler[channel],options={'FAST'});p.interpolation='LINEAR'
                else:
                    delta=euler[channel]-p.co.y;p.co.y=euler[channel];p.handle_left.y+=delta;p.handle_right.y+=delta
                c.update()
            previous[name]=euler.copy()
        def local_euler(bone,desired,parent):
            chain=parent@bone.parent.bone.matrix_local.inverted()@bone.bone.matrix_local
            t,q,s=(chain.inverted()@desired).decompose()
            if t.length>5e-6 or max(abs(v-1)for v in s)>2e-5:raise ValueError('Fixed-link solve introduced translation/scale')
            return q.to_euler('XYZ',previous[bone.name]if previous[bone.name]is not None else bone.rotation_euler)
        for step in range(4*duration+1):
            tick=step/4;pose(original[slot],tick);w=PLANE.weight(slot,tick)
            if w==0:
                for name in EDITED:previous[name]=rig.pose.bones[name].rotation_euler.copy()
                continue
            carry=rig.pose.bones['spine'].matrix.to_quaternion()@spine0.inverted();goals={}
            for side in('L','R'):
                upper,lower,hand=(rig.pose.bones[n+'.'+side]for n in('upper_arm','forearm','hand'))
                start,old,target=upper.head.copy(),lower.head.copy(),hand.head.copy();um,lm=upper.matrix.copy(),lower.matrix.copy();g=guides[side]
                try:middle,meta=PLANE.elbow(slot,tick,start,old,target,g['a'],g['b'],carry@Vector(g['reference_R0']['radial']))
                except ValueError as error:
                    write_json(output/'IK-refusal.json',dict(passed=False,reason=str(error),slot=slot,tick=tick,side=side,
                        shoulder=list(start),old_elbow=list(old),hand_goal=list(target),a=g['a'],b=g['b'],
                        reference_R0=g['reference_R0'],transported_R0=list(carry@Vector(g['reference_R0']['radial'])),spine_RUN0_quaternion=list(spine0),current_spine_quaternion=list(rig.pose.bones['spine'].matrix.to_quaternion()),carry_quaternion=list(carry),completed_rows=ik_rows));raise
                middle=Vector(middle)
                uq=(old-start).normalized().rotation_difference((middle-start).normalized())@um.to_quaternion()
                lq=(target-old).normalized().rotation_difference((target-middle).normalized())@lm.to_quaternion()
                du=Matrix.LocRotScale(start,uq,(1,1,1));dl=Matrix.LocRotScale(middle,lq,(1,1,1))
                eu,el=local_euler(upper,du,upper.parent.matrix.copy()),local_euler(lower,dl,du)
                for name,e in((upper.name,eu),(lower.name,el)):
                    if slot=='DASH'and 16<tick<=17:e=hold[name].copy()
                    put(name,tick,e)
                    if slot=='DASH'and tick==16:hold[name]=e.copy()
                goals[side]=(middle,target)
                ik_rows.append(dict(slot=slot,tick=tick,side=side,a=g['a'],b=g['b'],shoulder=list(start),old_elbow=list(old),hand_goal=list(target),target_elbow=list(middle),carry_quaternion=list(carry),geometry=meta))
            pose(action,tick)
            for side,(middle,target)in goals.items():
                ee=(rig.pose.bones['forearm.'+side].head-middle).length;we=(rig.pose.bones['hand.'+side].head-target).length
                row=next(r for r in reversed(ik_rows)if(r['slot'],r['tick'],r['side'])==(slot,tick,side));row.update(actual_elbow_error=ee,actual_wrist_error=we)
                if max(ee,we)>5e-5:write_json(output/'IK-refusal.json',dict(passed=False,rows=ik_rows));raise ValueError('Actual transition IK missed exact wrist/fixed-link target')

    def preserved():
        pose(idle,0);after=snapshot();errors=compare(before,after)
        if errors or set(after['actions'])!=set(before['actions'])|set(NEW.values()):raise ValueError('Original63 source Actions/assets changed: '+str(errors))
        context=context_record()
        for name in NEW.values():del context['actions'][name]
        if encoded(context)!=encoded(context_before)or{k:value(scene[k])for k in scene.keys()}!=scene_before:raise ValueError('Original source63 context changed')
        paths={f'pose.bones["{n}"].rotation_euler'for n in EDITED}
        for slot,action in candidates.items():
            if encoded([c for c in before['actions'][original[slot].name]if c['path']not in paths])!=encoded([c for c in after['actions'][action.name]if c['path']not in paths]):raise ValueError('Transition changed protected source channels')
            if [[m.name,m.frame]for m in action.pose_markers]!=context_before['actions'][original[slot].name]['markers']:raise ValueError('Original motion markers changed')
    preserved()
    actions={'RUN':run,**candidates}
    expected_IK=[(slot,step/4,side)for slot,steps in(('DASH',range(1,116)),('RUN_BRAKE',range(80)))for step in steps for side in('L','R')]
    if[(row['slot'],row['tick'],row['side'])for row in ik_rows]!=expected_IK:raise ValueError('Exact390 unchanged construction identities required')
    exports={slot:export_current(action,slot)for slot,action in actions.items()}
    if hashlib.sha256(exports['RUN']['packet']).hexdigest()!=RUN_PACKET:raise ValueError('Source65 altered accepted RUN')
    for slot in NEW:
        old=R.slices((package/'animations'/f'{slot}.bin').read_bytes());fresh=R.slices(exports[slot]['packet'])
        if any(old[j]!=fresh[j]for j in range(26)if j not in SIX.CHANGED):raise ValueError('Transition changed other20 native scripts')
    # Full fresh geometry/seams/save-readback follows below; no file is saved
    # merely because the two new Actions or their CUBIC packets were produced.
    protected=[j['index']for j in profile['joints']if j['index']not in(4,5,6,10,11,12,13)]

    def native_world(values):
        result=[]
        for j in profile['joints']:
            m=np.asarray(local(values[j['index']]),float)
            result.append(m if j['parent']is None else result[j['parent']]@m)
        return result

    def source_equal(left,right,a,b):
        if set(a)!=set(b)or any(a[k].shape!=b[k].shape for k in a):raise ValueError('Source seam mesh inventory differs')
        rotation=max(float(np.abs(x[:3,:3]-y[:3,:3]).max())for x,y in zip(left,right))
        translation=max(float(np.abs(x[:3,3]-y[:3,3]).max())for x,y in zip(left,right))
        vertex=max(float(np.linalg.norm(a[k]-b[k],axis=1).max())for k in a)
        if rotation>2e-5 or translation>.003 or vertex>.003:raise ValueError('Source-equal seam failed original pose bounds: '+str((rotation,translation,vertex)))
        return dict(source_rotation_matrix_error=rotation,source_origin_error_native=translation,source_mesh_vertex_error_native=vertex)

    def audit(exported,path,prior_worlds=None):
        rows=[];hurt=[];joins=[];active_phase=None;source_worlds={slot:{}for slot in DURATIONS};source_meshes={slot:{}for slot in DURATIONS};native={slot:{}for slot in DURATIONS};passed=False
        try:
            for slot,duration in DURATIONS.items():
                old_tracks=decode_tracks((package/'animations'/f'{slot}.bin').read_bytes(),26)
                for step in range(4*duration+1):
                    active_phase=dict(phase='geometry',slot=slot,tick=step/4)
                    tick=step/4;sw=pose(actions[slot],tick);sm=meshes();values=exported[slot]['scalar_quarters'][step];nw=native_world(values)
                    source_worlds[slot][step]=sw;native[slot][step]=nw
                    if step in(0,4*duration)or(slot=='DASH'and 64<=step<=68)or(slot=='RUN_BRAKE'and step>=80):source_meshes[slot][step]=sm
                    protected_error=max(float(np.abs(sw[i]-old_worlds[slot][step][i]).max())for i in protected)
                    old_values=np.asarray([unpack_pose(old_tracks[j].sample(tick))for j in range(26)])
                    local_error=float(max(abs(values[j,k]-old_values[j,k])for j in range(26)for k in range(9)if j not in(R.ARMS if slot=='RUN'else SIX.CHANGED)or k>=3))
                    hand_author={side:(rig.pose.bones['hand.'+side].head-old_hands[slot][step][side]).length for side in('L','R')}
                    hand_default={side:(Matrix(profile['authoring_to_runtime'])@(rig.pose.bones['hand.'+side].head-old_hands[slot][step][side])).length*size for side in('L','R')}
                    feet={i:float(transform(clouds[i],nw[i])[:,1].min()*size)-soles[i]for i in(19,24)}
                    floor=min(float(transform(v,nw[i])[:,1].min()*size)for i,v in clouds.items())-floor0
                    direct=max(float(np.linalg.norm(transform(v,sw[i])-transform(v,nw[i]),axis=1).max())*size for i,v in clouds.items())
                    parity=actual_parity(records,sm,sw,nw,size);support=None
                    if step%4==0:
                        guide=next(g for g in manifest['motion_authoring']['source_support_guides']if g['slot']==slot and g['frame']==int(tick))
                        support=max((abs(feet[i])for i,s in((19,'L'),(24,'R'))if s in guide['support']),default=0.)
                    unchanged_pose=(slot=='DASH'and tick in(0,29))or(slot=='RUN_BRAKE'and tick>=20)
                    all_source_error=max(float(np.abs(x-y).max())for x,y in zip(sw,old_worlds[slot][step]))if unchanged_pose else None
                    reload_error=max(float(np.abs(x-y).max())for x,y in zip(sw,prior_worlds[slot][step]))if prior_worlds is not None else None
                    predicates=dict(protected_source=protected_error==0,protected_local=local_error==0,
                        exact_source_wrist_goal=max(hand_author.values())<=5e-5,wrist_default=max(hand_default.values())<=2,
                        feet_floor=min(feet.values())>=-2 and floor>=-2,direct=direct<=2,
                        evaluated_source_packed=parity['actual_evaluated_source_packed_vertex_default']<=2,
                        integer_support=support is None or support<=2,original_own_endpoint_or_tail=all_source_error is None or all_source_error==0,
                        saved_source_matrix=reload_error is None or reload_error==0)
                    predicates={k:bool(v)for k,v in predicates.items()}
                    rows.append(dict(slot=slot,tick=tick,predicates=predicates,protected_source_matrix_error=protected_error,
                        protected_local_TRS_error=local_error,source_wrist_goal_error_source_by_side=hand_author,
                        source_wrist_goal_error_default_by_side=hand_default,boot_sole_delta_native=feet,body_floor_delta_native=floor,
                        support_sole_native=support,source_packed_vertex_default=direct,
                        original_own_endpoint_or_tail_matrix_error=all_source_error,saved_source_matrix_error=reload_error,**parity))
                    if not all(predicates.values()):raise ValueError('Original geometry/wrist/floor/protection predicate failed; raw row retained')
                    if step%4==0:
                        for box in boxes:hurt.append(dict(slot=slot,tick=tick,**compare_new(box,sw,nw,clouds,inherited[str(box['engine_joint'])])))
            if len(rows)!=319 or len(hurt)!=902:raise ValueError('Exact319/902 complete domains required')
            if any(not np.array_equal(a,b)for a,b in zip(source_worlds['RUN'][0],source_worlds['RUN'][80]))or not np.array_equal(exported['RUN']['scalar_quarters'][0],exported['RUN']['scalar_quarters'][80]):raise ValueError('Protected RUN0/20 seam changed')
            for step in range(64,69):
                active_phase=dict(phase='DASH_to_RUN_physical_seam',slot='DASH',tick=step/4)
                if not np.array_equal(exported['DASH']['scalar_quarters'][step],exported['DASH']['scalar_quarters'][64]):raise ValueError('Full26 DASH16..17 native hold changed')
                joins.append(dict(role='DASH_to_RUN',tick=step/4,source=source_equal(source_worlds['DASH'][step],source_worlds['RUN'][0],source_meshes['DASH'][step],source_meshes['RUN'][0]),
                    native=physical_seam(profile,native['DASH'][step],native['RUN'][0],clouds,size)))
            active_phase=dict(phase='RUN_to_BRAKE_physical_seam',slot='RUN_BRAKE',tick=0)
            joins.append(dict(role='RUN_to_BRAKE',tick=0,source=source_equal(source_worlds['RUN'][0],source_worlds['RUN_BRAKE'][0],source_meshes['RUN'][0],source_meshes['RUN_BRAKE'][0]),
                native=physical_seam(profile,native['RUN'][0],native['RUN_BRAKE'][0],clouds,size)))
            for slot,ticks in(('DASH',(0,29)),('RUN_BRAKE',tuple(i/4 for i in range(80,121)))):
                old_tracks=decode_tracks((package/'animations'/f'{slot}.bin').read_bytes(),26)
                for tick in ticks:
                    active_phase=dict(phase='protected_own_endpoint_or_tail_physical_seam',slot=slot,tick=tick)
                    joins.append(dict(role='protected_own_endpoint_or_tail',slot=slot,tick=tick,
                        native=physical_seam(profile,native[slot][round(tick*4)],worlds(old_tracks,tick,profile),clouds,size)))
            preserved();passed=True
            return source_worlds,joins
        except Exception as error:
            write_json(output/('saved-refusal.json'if prior_worlds is not None else'first-refusal.json'),
                dict(passed=False,reason=str(error),active_phase=active_phase,completed_geometry_rows=len(rows),completed_hurt_rows=len(hurt),completed_physical_seam_rows=joins))
            raise
        finally:
            write_json(path,dict(schema='subzero-source65-three-motion-geometry-v3',passed=passed,rows=rows,hurt_rows=hurt,
                source_quarters_requested=319,integer_hurt_rows_requested=902,active_phase=active_phase,no_native_CPU_or_visual_or_public_acceptance=True))

    source_worlds,joins=audit(exports,output/'geometry-prefix.json')
    if old_packets()!=old_native:raise ValueError('Pre-save source65 changed historical61 packet roles')
    if len(bpy.data.actions)!=65:raise ValueError('Exact65 editable Actions required')
    preserved();new_fingerprints={slot:snapshot()['actions'][name]for slot,name in NEW.items()}
    target=output/'extra_characters/SubZero/run_source/subzero-run-transitions-source65-v3.blend';target.parent.mkdir(parents=True)
    dependencies=[]
    for image in bpy.data.images:
        if image.source!='FILE'or image.packed_file or not image.filepath:continue
        old_path=Path(bpy.path.abspath(image.filepath,start=str(source.parent))).resolve();new_path=Path(bpy.path.abspath(image.filepath,start=str(target.parent))).resolve()
        if not old_path.is_file():raise ValueError('Missing unchanged source image')
        if new_path!=old_path:
            if not new_path.is_relative_to(output):raise ValueError('Unchanged relative source image escapes study')
            new_path.parent.mkdir(parents=True,exist_ok=True)
            if new_path.exists()and sha(new_path)!=sha(old_path):raise ValueError('Image transport collision')
            if not new_path.exists():shutil.copyfile(old_path,new_path)
        dependencies.append(dict(image=image.name,filepath=image.filepath,source=str(old_path),private_resolution=str(new_path),sha256=sha(old_path)))
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False)
    scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig'];idle=bpy.data.actions[bindings['IDLE']['action']];run=bpy.data.actions[RUN_ACTION]
    original={slot:bpy.data.actions[bindings[slot]['action']]for slot in NEW};candidates={slot:bpy.data.actions[name]for slot,name in NEW.items()};actions={'RUN':run,**candidates}
    rest_i=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']]
    preserved()
    if len(bpy.data.actions)!=65 or any(encoded(snapshot()['actions'][NEW[slot]])!=encoded(record)for slot,record in new_fingerprints.items()):raise ValueError('Saved source65/newAction fingerprint differs')
    if old_packets()!=old_native:raise ValueError('Saved source65 changed old61 packet roles')
    fresh={slot:export_current(action,slot)for slot,action in actions.items()}
    for slot in DURATIONS:
        if fresh[slot]['packet']!=exports[slot]['packet']or not np.array_equal(fresh[slot]['scalar_quarters'],exports[slot]['scalar_quarters']):raise ValueError('Actual saved-source CUBIC derivation changed: '+slot)
    fresh_worlds,fresh_joins=audit(fresh,output/'saved-source-geometry.json',source_worlds)
    if encoded(joins)!=encoded(fresh_joins):raise ValueError('Saved source65 physical seam proof changed')
    preserved()
    if P.guard(package)['RAW']!=inventory or sha(source)!=SOURCE63:raise ValueError('Canonical102/protected source63 changed')
    for name,h in plan['helpers_RAW'].items():
        if sha(ROOT/name)!=h:raise ValueError('Consumed helper changed')
    if sha(args.array_archive)!=ARRAY_SHA or sha(args.tail_host_review)!=HOST_SHA:raise ValueError('Immutable source arrays/host authority changed')
    for dependency in dependencies:
        if sha(dependency['source'])!=dependency['sha256']or sha(dependency['private_resolution'])!=dependency['sha256']:raise ValueError('Unchanged source-image bytes changed')
    (output/'animations').mkdir();native_rows={}
    for slot,result in fresh.items():
        p=output/'animations'/f'{slot}_CUBIC.bin';p.write_bytes(result['packet'])
        report={k:v for k,v in result.items()if k not in('packet','linear_reference','scalar_quarters','source_native_samples')}
        report.update(linear_reference_sha256=hashlib.sha256(result['linear_reference']).hexdigest(),packet_sha256=sha(p),packet_bytes=len(result['packet']))
        write_json(output/f'{slot}-codec-readback.json',report)
        native_rows[slot]=dict(action=actions[slot].name,sha256=sha(p),bytes=len(result['packet']),duration_ticks=DURATIONS[slot],loop=slot=='RUN',flags=1,codec=result['codec'],integer_endpoint_authority=result['integer_endpoint_authority'],source_writer_integer_packet_codes_exact=result['source_writer_integer_packet_codes_exact'],readback_sha256=sha(output/f'{slot}-codec-readback.json'))
    write_json(output/'physical-seams.json',dict(schema='subzero-source65-physical-seams-v3',passed=True,rows=fresh_joins,no_cross_clip_Euler_word_identity_claim=True))
    write_json(output/'source-construction.json',dict(schema='subzero-source65-endpoint-radial-construction-v3',rows=ik_rows,source_IK_rows=len(ik_rows),branch_search=False,reference_RUN0={side:g['reference_R0']for side,g in guides.items()},spine_RUN0_quaternion=list(spine0),reference_frame='author-space accepted RUN0; carry once by currentSpine*RUN0Spine.inverse',bridge_math_review_sha256=sha(args.bridge_math_review)))
    author=dict(schema='subzero-run-transitions-source65-author-v3',passed=True,candidate=str(target),candidate_sha256=sha(target),source63_sha256=SOURCE63,
        source_actions=65,all319_fresh_desired_arrays_equal_archive=True,array_archive_sha256=ARRAY_SHA,tail_host_review_sha256=HOST_SHA,
        all_source_writer_integer_packet_codes_exact=False,declared_BRAKE20_endpoint_authority='original canonical STEP/LIN, not source writer codes',
        emitted_CUB_intervals=sum(v['emitted_CUB_intervals']for v in fresh.values()),non_emitted_source_fit_intervals=sum(v['non_emitted_source_fit_intervals']for v in fresh.values()),
        protected63_Actions_art_context_preserved=True,current102_RAW=inventory,old61_native_packets_exact=old_native,
        accepted_RUN_packet_reproduced=RUN_PACKET,root_RUN_visual_review_sha256=VISUAL_SHA,bridge_math_review_sha256=sha(args.bridge_math_review),preserved_V1_negative_refusal_sha256='df1621d939c8eafc79a464874a9d550128f8ece29ab587e422f0f3f55ccd4c07',animations=native_rows,
        source_quarters=319,integer_hurt_rows=902,source_IK_rows=len(ik_rows),
        writer_endpoint_rows=sum(len(v['writer_endpoint_rows'])for v in fresh.values()),
        interval_rows=sum(len(v['fit_rows'])for v in fresh.values()),
        analytic_interval_fits=sum(r['kind']=='one_analytic_two_rate_fit'for v in fresh.values()for r in v['fit_rows']),
        exact_constant_DASH_hold_intervals=sum(r['kind']=='exact_constant_native_hold'for v in fresh.values()for r in v['fit_rows']),
        geometry_prefix_sha256=sha(output/'geometry-prefix.json'),saved_source_geometry_sha256=sha(output/'saved-source-geometry.json'),physical_seams_sha256=sha(output/'physical-seams.json'),
        construction_sha256=sha(output/'source-construction.json'),helpers_RAW=plan['helpers_RAW'],plan_sha256=sha(args.plan),source_external_image_transport=dependencies,
        saved_source_all319_matrices_exact=True,all_three_saved_typed_packets_exact=True,
        fresh_transition_visual_native_compiled_actor_File_8Mi_GPU_public_manual_accepted=False)
    write_json(output/'authoring.json',author)
    print(json.dumps(dict(passed=True,source65_sha256=sha(target),animations=native_rows,source_quarters=319,integer_hurt_rows=902,native_GPU_public_accepted=False)))


if __name__=='__main__':main()
