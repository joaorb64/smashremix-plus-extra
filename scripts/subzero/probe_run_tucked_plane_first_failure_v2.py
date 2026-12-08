"""Reproduce the first source63 bound failure in memory; do not save a candidate.

Only four arm Euler curves change in the new Action. Existing source62 Actions,
model, rest, pixels, body/feet, current packets and historical sources stay exact.
The old RUN remains available. Root executes through the existing heavy lease.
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
import traceback

import bpy
import numpy as np
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.subzero import entry_low_ready_public_contract_v1 as P
from scripts.subzero.author_run_articulated_study_v2 import context_record,encoded,write_json,sha
from scripts.subzero.source_contract import snapshot,compare,retain_original_ids,value
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.subzero.motion_source_vertices import correspondence,actual_parity
from scripts.subzero.motion_hurtboxes import descriptors,compare_new
from scripts.subzero.audit_motions import worlds,transform
from scripts.subzero.air_stage import record_json as air_record
from scripts.subzero.air_data import SLOTS as AIR
from scripts.subzero.air_layout import native_clip as air_clip
from scripts.subzero.dash_data import native_clip as dash_clip

ACTION='SUBZERO_RUN_TUCKED_PLANE_V3'
EDITED=('upper_arm.L','forearm.L','upper_arm.R','forearm.R')
SOURCE62='5de13cafcf01de519e7171176ab9063377c18c250a1a5b6093031d44cac85adb'
CURRENT_RUN='ca19e00eff882e3a3f83c982e65d641b04f69fc10279daa81b9119f1e43b58e9'
RECIPE=dict(anchor='current elbow projected into carried torso sagittal plane through shoulder',
    elbow='closest feasible point on unchanged two-link wrist circle',
    weight='constant1 at all21 keys; same solution at0/20; no amplitude sweep',
    roll='minimum swing from each current upper/lower pose',
    wrist='current RUN wrist goals; no target or reach clamp',
    inherited_DASH16_RUN0_BRAKE0_arm_join_accepted=False)


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise RuntimeError('Use the coordinator existing sole heavy lease')
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--package',type=Path,required=True)
    ap.add_argument('--plan',type=Path,required=True)
    ap.add_argument('--output-dir',type=Path,required=True)
    ap.add_argument('--negative-prefix',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    package=args.package.resolve();output=args.output_dir.resolve()
    frozen=ROOT/'scripts/subzero/author_run_tucked_plane_source63_v1.py'
    if sha(frozen)!='80d909883fe6501c463dad19d5367eac55ee6a79fba6828c566cc3f60301833e':raise ValueError('Original failed author must remain frozen')
    negative=args.negative_prefix.resolve();negative_sha=sha(negative)
    if negative_sha!='7def8d0600f6a90fd6133063a1d8de60f6485a3b059d4d6efd9bf6a52d4d1aaf':raise ValueError('Exact actual V1 negative prefix required')
    failed=json.loads(negative.read_text())
    if failed['schema']!='subzero-run-tucked-plane-source63-prefix-v1'or failed['complete81']is not False:
        raise ValueError('Actual preserved partial negative prefix required')
    if [r['tick']for r in failed['rows']]!=[t/4 for t in range(6)]:raise ValueError('Expected actual six successful quarters before first failure')
    tick=len(failed['rows'])/4
    if tick!=1.5:raise ValueError('One fixed measured failure quarter only')
    if output.exists()or not output.is_relative_to((ROOT/'artifacts/subzero').resolve())or output.is_relative_to(package):
        raise ValueError('Fresh disjoint ignored SubZero output required')
    view=P.guard(package);inventory=view['RAW'];plan=json.loads(args.plan.read_text())
    if (plan['schema']!='subzero-run-tucked-plane-source63-plan-v1'
            or plan['current102_RAW']!=inventory or plan['recipe']!=RECIPE):
        raise ValueError('Exact current public102 and one explicit recipe required')
    for name,h in plan['helpers_RAW'].items():
        if sha(ROOT/name)!=h:raise ValueError('Planned helper changed: '+name)
    source=package/P.Q.SCENE
    if sha(source)!=SOURCE62 or inventory['animations/RUN.bin']!=CURRENT_RUN:
        raise ValueError('Use source62/current ca19 RUN, never the restrained entrance as a defect')
    bindings={s:r for s,r in json.loads((package/'animation_sources.json').read_text()).items()
        if isinstance(r,dict)and'action'in r}
    if len(bindings)!=61 or bindings['RUN']!=dict(action='SUBZERO_RUN_ARTICULATED_V2',loop=True):
        raise ValueError('Exact current61 active bindings required')
    manifest=json.loads((package/'export-manifest.json').read_text())
    profile=load_profile(package/'profile.json')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig']
    if len(bpy.data.actions)!=62 or ACTION in bpy.data.actions or scene.render.fps/scene.render.fps_base!=60:
        raise ValueError('Append exactly one Action to real source62 at60Hz')
    original=bpy.data.actions[bindings['RUN']['action']]
    idle=bpy.data.actions[bindings['IDLE']['action']]
    if tuple(original.frame_range)!=(0.,20.):raise ValueError('Retain RUN20 clock')
    conversion=np.eye(4);conversion[:3,:3]=profile['authoring_to_runtime'];inverse=np.linalg.inv(conversion)
    bind=[np.asarray(m)for m in runtime_world_matrices(profile)]
    rest_inverse=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']]
    right=(Matrix(profile['authoring_to_runtime']).inverted()@Matrix.Identity(3).col[0]).normalized()
    if (right-Matrix.Identity(3).col[0]).length>1e-7:
        raise ValueError('Explicit authoring-X/native-X right axis required')
    if max(abs(rig.matrix_world[i][j]-float(i==j))for i in range(4)for j in range(4))>1e-8:
        raise ValueError('Retain actual identity rig object transform')

    def pose(action,tick):
        rig.animation_data_create();rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update()
        rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        whole=math.floor(tick);scene.frame_set(whole,subframe=tick-whole);bpy.context.view_layer.update()
        return [conversion@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)
            @rest_inverse[j['index']]@inverse@bind[j['index']]for j in profile['joints']]

    def meshes():
        result={};graph=bpy.context.evaluated_depsgraph_get()
        for obj in scene.objects:
            if obj.type!='MESH'or obj.hide_render:continue
            evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
            matrix=conversion@np.asarray(evaluated.matrix_world)
            result[obj.name]=np.asarray([(matrix@np.asarray((*v.co,1.)))[:3]for v in mesh.vertices])
            evaluated.to_mesh_clear()
        if not result:raise ValueError('Actual source meshes required')
        return result

    def points():
        return {s:{k:rig.pose.bones[n+'.'+s].head.copy()for k,n in
            [('shoulder','upper_arm'),('elbow','forearm'),('wrist','hand')]}for s in('L','R')}

    air_reference=air_record(json.loads((package/'air-source.json').read_text()),'reference')
    def export_slot(slot,action,loop):
        binary,report=export_action(profile,rig,action,loop=loop)
        if slot=='DASH_ATTACK':
            d=manifest['dash_authoring'];binary=dash_clip(binary,bytes.fromhex(d['original_root_script_hex']),d['native_reference'])
        elif slot in AIR:binary=air_clip(slot,binary,air_reference)
        return binary,report

    def old_packets():
        result={}
        for slot,row in bindings.items():
            binary,_=export_slot(slot,bpy.data.actions[row['action']],row['loop'])
            if binary!=(package/'animations'/f'{slot}.bin').read_bytes():
                raise ValueError('Fresh current packet changed: '+slot)
            result[slot]=hashlib.sha256(binary).hexdigest()
        r=json.loads((package/'run_source/profile.json').read_text())
        name=json.loads(r['historical_bindings_RAW'])['RUN']['action']
        binary,_=export_action(profile,rig,bpy.data.actions[name],loop=True)
        if binary!=bytes.fromhex(r['historical_RUN_hex']):raise ValueError('Historical unbound RUN changed')
        return result

    pose(idle,0);before=snapshot();original_context=context_record()
    original_scene={k:value(scene[k])for k in scene.keys()}
    retained=retain_original_ids();old_native=old_packets()
    raw,original_report=export_action(profile,rig,original,loop=True)
    if raw!=(package/'animations/RUN.bin').read_bytes():raise ValueError('Saved current RUN roundtrip failed')
    original_tracks=decode_tracks(raw,26)
    source_quarters={};point_quarters={}
    for step in range(81):
        source_quarters[step]=pose(original,step/4);point_quarters[step]=points()
    pose(idle,0)
    main=(package/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
    fighter=MF.load(package/'main.bin',package/'character.bin',
        main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],
        char_int_head=profile['donor']['character']['table_head'])
    detail=fighter.details['hi']
    geometry,_=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
    if len(geometry.tris)!=741:raise ValueError('Selected741 triangles required')
    records=correspondence(scene,rig,profile,conversion,bind,geometry)
    clouds={}
    for tri in geometry.tris:
        for c in tri.corners:clouds.setdefault(c[0],set()).add(tuple(c[1]))
    clouds={i:np.asarray(sorted(v),float)for i,v in clouds.items()}
    baseline=worlds(decode_tracks((package/'animations/IDLE.bin').read_bytes(),26),0,profile)
    soles={i:float(transform(clouds[i],baseline[i])[:,1].min()*size)for i in(19,24)}
    floor0=min(float(transform(v,baseline[i])[:,1].min()*size)for i,v in clouds.items())
    hurt_raw,boxes=descriptors(main,profile)
    inherited=manifest['motion_geometry']['inherited_hurtbox_envelope']['maximum_signed_joint_local_exposure_native']
    if hashlib.sha256(hurt_raw).hexdigest()!=manifest['motion_geometry']['hurt_descriptor_sha256']:
        raise ValueError('Original hurt descriptor changed')
    output.mkdir(parents=True)
    write_json(output/'preflight.json',dict(schema='subzero-run-tucked-plane-source63-preflight-v1',
        current102_RAW=inventory,source62_sha256=sha(source),plan_sha256=sha(args.plan),
        old61_packets=old_native,old62_source_sha256=hashlib.sha256(encoded(before)).hexdigest(),
        original_context_sha256=hashlib.sha256(encoded(original_context)).hexdigest()))
    candidate=original.copy();candidate.name=ACTION;candidate.use_fake_user=True
    curves={(c.data_path,c.array_index):c for c in _curves(candidate)}
    for name in EDITED:
        bone=rig.pose.bones[name]
        if bone.rotation_mode!='XYZ'or bone.constraints:raise ValueError('Unconstrained XYZ arm required')
        for channel in range(3):
            c=curves[(f'pose.bones["{name}"].rotation_euler',channel)]
            if c.mute or c.modifiers or[c.co.x for c in c.keyframe_points]!=list(range(21))or any(
                    k.interpolation!='LINEAR'for k in c.keyframe_points):
                raise ValueError('Retain dense integer LINEAR keys')
    pose(original,0);spine0=rig.pose.bones['spine'].matrix.to_quaternion();guides={}
    for side in('L','R'):
        upper,lower,hand=(rig.pose.bones[n+'.'+side]for n in('upper_arm','forearm','hand'))
        lateral=(upper.head-rig.pose.bones['spine'].head).dot(right)
        if abs(lateral)<1e-6:raise ValueError('Source side axis ambiguous')
        guides[side]=dict(a=(lower.head-upper.head).length,b=(hand.head-lower.head).length,
            outward=right*(1. if lateral>0 else-1.))
    previous={n:None for n in EDITED};ik_rows=[]

    def key_euler(name,tick,euler):
        for channel in range(3):
            c=curves[(f'pose.bones["{name}"].rotation_euler',channel)];k=c.keyframe_points[tick]
            delta=euler[channel]-k.co.y;k.co.y=euler[channel];k.handle_left.y+=delta;k.handle_right.y+=delta;c.update()
        previous[name]=euler.copy()

    def local_euler(bone,desired,parent_pose):
        chain=((parent_pose@bone.parent.bone.matrix_local.inverted())if bone.parent else Matrix.Identity(4))@bone.bone.matrix_local
        trans,quat,scale=(chain.inverted()@desired).decompose()
        if trans.length>5e-6 or max(abs(v-1)for v in scale)>2e-5:
            raise ValueError('IK introduced source translation/scale')
        return quat.to_euler('XYZ',previous[bone.name]if previous[bone.name]is not None else bone.rotation_euler)

    for tick in range(20):
        pose(original,tick);carry=rig.pose.bones['spine'].matrix.to_quaternion()@spine0.inverted();goals={}
        for side in('L','R'):
            upper,lower,hand=(rig.pose.bones[n+'.'+side]for n in('upper_arm','forearm','hand'))
            start,elbow,target=upper.head.copy(),lower.head.copy(),hand.head.copy()
            um,lm=upper.matrix.copy(),lower.matrix.copy();a,b=guides[side]['a'],guides[side]['b']
            if max(abs((elbow-start).length-a),abs((target-elbow).length-b))>2e-6:raise ValueError('Fixed rest links changed')
            delta=target-start;distance=delta.length
            if not abs(a-b)+1e-6<distance<a+b-1e-7:raise ValueError('Existing wrist unreachable; no clamp')
            direction=delta.normalized();along=(a*a-b*b+distance*distance)/(2*distance)
            height=math.sqrt(max(0.,a*a-along*along));center=start+direction*along
            outward=carry@guides[side]['outward'];anchor=elbow-outward*(elbow-start).dot(outward)
            projected=anchor-center;projected-=direction*projected.dot(direction)
            ratio=projected.length/max(a,b)
            if not math.isfinite(ratio)or ratio<=1e-4 or height<=1e-7:
                raise ValueError('Degenerate compact plane; no fallback')
            middle=center+projected.normalized()*height
            uq=(elbow-start).normalized().rotation_difference((middle-start).normalized())@um.to_quaternion()
            lq=(target-elbow).normalized().rotation_difference((target-middle).normalized())@lm.to_quaternion()
            desired_upper=Matrix.LocRotScale(start,uq,(1,1,1));desired_lower=Matrix.LocRotScale(middle,lq,(1,1,1))
            key_euler(upper.name,tick,local_euler(upper,desired_upper,upper.parent.matrix.copy()))
            key_euler(lower.name,tick,local_euler(lower,desired_lower,desired_upper))
            goals[side]=(middle,target)
            ik_rows.append(dict(tick=tick,side=side,a=a,b=b,shoulder=list(start),current_elbow=list(elbow),
                compact_anchor=list(anchor),actual_feasible_elbow=list(middle),hand_goal=list(target),
                outward=list(outward),plane_ratio=ratio,reach_margin=a+b-distance,no_wrist_or_reach_clamp=True))
        pose(candidate,tick)
        for side,(middle,target)in goals.items():
            ee=(rig.pose.bones['forearm.'+side].head-middle).length;we=(rig.pose.bones['hand.'+side].head-target).length
            if max(ee,we)>5e-5:raise ValueError('Actual source IK misses unchanged wrist or fixed-link elbow')
            row=next(r for r in reversed(ik_rows)if r['tick']==tick and r['side']==side)
            row.update(actual_elbow_error=ee,actual_hand_error=we)
    for name in EDITED:
        for channel in range(3):
            c=curves[(f'pose.bones["{name}"].rotation_euler',channel)];delta=c.keyframe_points[0].co.y-c.keyframe_points[20].co.y
            k=c.keyframe_points[20];k.co.y+=delta;k.handle_left.y+=delta;k.handle_right.y+=delta;c.update()
    edited_paths={f'pose.bones["{n}"].rotation_euler'for n in EDITED}

    def preserved():
        pose(idle,0);after=snapshot();errors=compare(before,after)
        if errors or set(after['actions'])!=set(before['actions'])|{ACTION}:raise ValueError('All62 old Actions/art/rest changed: '+json.dumps(errors))
        context=context_record();del context['actions'][ACTION]
        if encoded(context)!=encoded(original_context)or {k:value(scene[k])for k in scene.keys()}!=original_scene:
            raise ValueError('Original scene/RNA/NLA/constraints/modes/custom properties changed')
        left=[c for c in before['actions'][original.name]if c['path']not in edited_paths]
        right_curves=[c for c in after['actions'][ACTION]if c['path']not in edited_paths]
        if encoded(left)!=encoded(right_curves):raise ValueError('Candidate changed non-arm rotations/translations/scales/hand grips')
        if [[m.name,m.frame]for m in candidate.pose_markers]!=original_context['actions'][original.name]['markers']:
            raise ValueError('Original20-tick markers changed')

    preserved();binary,report=export_action(profile,rig,candidate,loop=True);tracks=decode_tracks(binary,26)
    measured_tick=len(failed['rows'])/4
    if measured_tick!=1.5:raise ValueError('Immutable measured failure time must remain1.5 after source generation')
    # Stop before the original full audit/save/publication. Measure one actual
    # negative quarter and the same oldRUN quarter without raising its2-unit gate.
    from scripts.blitz_humanoid.animation import pack_pose,unpack_pose
    from scripts.subzero.native_specials import local
    def interpolation_witness(action,decoded):
        to_runtime=Matrix(profile['authoring_to_runtime']).to_4x4();to_authoring=to_runtime.inverted()
        rest_i=[rig.data.bones[j['name']].matrix_local.inverted()for j in profile['joints']]
        bind_m=runtime_world_matrices(profile);previous_eulers=[None]*26;sampled=[];parity_rows=[]
        left=math.floor(measured_tick);right=left+1
        for frame in range(right+1):
            pose(action,frame);wm=[];values=[]
            for j in profile['joints']:
                i=j['index'];deform=rig.pose.bones[j['name']].matrix@rest_i[i]
                target=to_runtime@deform@to_authoring@bind_m[i];wm.append(target)
                lm=target if j['parent']is None else wm[j['parent']].inverted()@target
                translation,quaternion,scale=lm.decompose()
                angles=lm.to_euler('XYZ')if previous_eulers[i]is None else lm.to_euler('XYZ',previous_eulers[i])
                previous_eulers[i]=angles.copy();values.append(tuple((*angles,*translation,*scale)))
                if frame in(left,right):
                    actual=tuple(decoded[i].sample(frame));expected=pack_pose(values[-1])
                    parity_rows.append(dict(tick=frame,joint=i,expected=list(expected),actual=list(actual),exact=expected==actual))
            sampled.append(values)
        fraction=measured_tick-left;result=[];channels=[]
        for j in profile['joints']:
            i=j['index'];v=tuple(a+(b-a)*fraction for a,b in zip(sampled[left][i],sampled[right][i]));lm=np.asarray(local(v),float)
            result.append(lm if j['parent']is None else result[j['parent']]@lm)
            channels.append(dict(joint=i,unquantized_native_integer_interpolation=list(v),
                actual_packed_interpolation=list(unpack_pose(decoded[i].sample(measured_tick)))))
        return result,dict(integer_endpoint_code_parity_all=all(r['exact']for r in parity_rows),
            integer_endpoint_code_rows=parity_rows,channel_values=channels,
            scope='Counterfactual float64 native-Euler interpolation of exact writer integer samples; not nativeCPU or a proposed format change')

    measurements={}
    for name,action,data,decoded in(('old_current_RUN',original,raw,original_tracks),('constant_plane_trial',candidate,binary,tracks)):
        sw=pose(action,measured_tick);actual_meshes=meshes();actual_points=points();nw=worlds(decoded,measured_tick,profile)
        feet={i:float(transform(clouds[i],nw[i])[:,1].min()*size)-soles[i]for i in(19,24)}
        floor=min(float(transform(v,nw[i])[:,1].min()*size)for i,v in clouds.items())-floor0
        direct=max(float(np.linalg.norm(transform(v,sw[i])-transform(v,nw[i]),axis=1).max())*size for i,v in clouds.items())
        parity=actual_parity(records,actual_meshes,sw,nw,size)
        wrist=max((Matrix(profile['authoring_to_runtime'])@(actual_points[s]['wrist']-point_quarters[6][s]['wrist'])).length*size for s in('L','R'))
        protected=[j['index']for j in profile['joints']if j['index']not in(4,5,6,10,11,12,13)]
        protected_source=max(float(np.abs(sw[i]-source_quarters[6][i]).max())for i in protected)
        protected_local=max(abs(a-b)for i in range(26)for k,(a,b)in enumerate(zip(decoded[i].sample(measured_tick),original_tracks[i].sample(measured_tick)))if i not in(4,5,10,11)or k>=3)
        unquantized,interpolation=interpolation_witness(action,decoded)
        per_owner=[]
        for mesh_name,record in records.items():
            for owner in sorted(set(record['owners'])):
                mask=record['owners']==owner;source_local=record['source_local'][mask];packed_local=record['packed_local'][mask]
                aa=actual_meshes[mesh_name][mask];ss=transform(source_local,sw[owner]);ps=transform(packed_local,sw[owner])
                pn=transform(packed_local,nw[owner]);pi=transform(packed_local,unquantized[owner])
                total=np.linalg.norm(aa-pn,axis=1)*size;peak=int(np.argmax(total));indices=np.flatnonzero(mask)
                per_owner.append(dict(mesh=mesh_name,joint=int(owner),bone=profile['joints'][int(owner)]['name'],vertices=int(mask.sum()),
                    actual_rigid_error_native=float(np.linalg.norm(aa-ss,axis=1).max()),
                    source_rest_vertex_quantization_default=float(np.linalg.norm(aa-ps,axis=1).max()*size),
                    actual_packet_transform_delta_on_packed_vertices_default=float(np.linalg.norm(ps-pn,axis=1).max()*size),
                    unquantized_native_Euler_interpolation_transform_delta_default=float(np.linalg.norm(ps-pi,axis=1).max()*size),
                    packet_quantization_vs_unquantized_interpolation_default=float(np.linalg.norm(pi-pn,axis=1).max()*size),
                    actual_total_default=float(total.max()),peak_source_vertex=int(indices[peak]),
                    peak_actual_source_position=aa[peak].tolist(),peak_packed_native_position=pn[peak].tolist(),
                    source_matrix=sw[owner].tolist(),actual_packet_matrix=nw[owner].tolist()))
        predicates=dict(feet_floor=min(feet.values())>=-2 and floor>=-2,direct=direct<=2,
            evaluated_source_packed=parity['actual_evaluated_source_packed_vertex_default']<=2,wrist_trajectory=wrist<=2,
            protected_source=protected_source==0,protected_local_fields=protected_local==0)
        measurements[name]=dict(tick=measured_tick,packet_sha256=hashlib.sha256(data).hexdigest(),packet_bytes=len(data),
            source_packed_vertex_native=direct,boot_sole_delta_native=feet,body_floor_delta_native=floor,
            source_wrist_trajectory_delta_native=wrist,protected_source_matrix_error=protected_source,
            protected_packed_local_error=protected_local,**parity,predicates=predicates,
            per_owner=sorted(per_owner,key=lambda r:r['actual_total_default'],reverse=True),interpolation_diagnostic=interpolation)
    preserved()
    if P.guard(package)['RAW']!=inventory or sha(negative)!=negative_sha:raise ValueError('Read-only subjects changed')
    for name,h in plan['helpers_RAW'].items():
        if sha(ROOT/name)!=h:raise ValueError('Frozen input helper changed')
    if measured_tick!=1.5 or any(r['tick']!=1.5 for r in measurements.values()):raise ValueError('Both actual measurements must be1.5')
    result=dict(schema='subzero-source63-first-quarter-bound-failure-witness-v2',diagnostic_complete=True,
        expected_negative_tick=measured_tick,negative_prefix=str(negative),negative_prefix_sha256=negative_sha,
        frozen_author_sha256=sha(frozen),diagnostic_helper_sha256=sha(Path(__file__)),
        plan_sha256=sha(args.plan),source62_sha256=sha(source),current102_RAW=inventory,
        previous_diagnostic_V1_tick_shadow_error_retained=True,measurement_tick_asserted_after_generation=True,
        same_constant_plane_source_generation=True,all62_Actions_art_context_preserved=True,
        current61_packet_preflight_exact=True,candidate_created_only_in_memory=True,
        candidate_saved=False,source63_author_passed=False,bound2_unchanged=True,
        measurements=measurements,
        same_evaluated_vertex_failure_reproduced=not measurements['constant_plane_trial']['predicates']['evaluated_source_packed'],
        native_CPU_RSP_GPU_visual_or_install_accepted=False)
    write_json(output/'diagnostic.json',result)
    print(json.dumps(dict(diagnostic_complete=True,tick=measured_tick,candidate_saved=False,
        rows={name:{k:v for k,v in row.items()if k not in('per_owner','interpolation_diagnostic')}for name,row in measurements.items()}),indent=2))


if __name__=='__main__':main()
