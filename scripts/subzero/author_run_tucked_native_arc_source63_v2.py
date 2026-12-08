"""Append a quarter-coordinate corrected compact RUN study; no package writes.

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
from mathutils import Matrix, Euler

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.subzero import entry_low_ready_public_contract_v1 as P
from scripts.subzero.author_run_articulated_study_v2 import context_record,encoded,write_json,sha
from scripts.subzero.source_contract import snapshot,compare,retain_original_ids,value
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.blitz_humanoid.animation import decode_tracks, pack_pose
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.subzero.motion_source_vertices import correspondence,actual_parity
from scripts.subzero.motion_hurtboxes import descriptors,compare_new
from scripts.subzero.audit_motions import worlds,transform
from scripts.subzero.air_stage import record_json as air_record
from scripts.subzero.air_data import SLOTS as AIR
from scripts.subzero.air_layout import native_clip as air_clip
from scripts.subzero.dash_data import native_clip as dash_clip

ACTION='SUBZERO_RUN_TUCKED_NATIVE_ARC_V4'
TRIAL_PACKET='a1e8c381e22fe3038e99c2bbb58ec96530582659b082d06979a2df9864005e76'
EDITED=('upper_arm.L','forearm.L','upper_arm.R','forearm.R')
SOURCE62='5de13cafcf01de519e7171176ab9063377c18c250a1a5b6093031d44cac85adb'
CURRENT_RUN='ca19e00eff882e3a3f83c982e65d641b04f69fc10279daa81b9119f1e43b58e9'
RECIPE=dict(anchor='current elbow projected into carried torso sagittal plane through shoulder',
    elbow='closest feasible point on unchanged two-link wrist circle',
    weight='constant1 at all21 keys; same solution at0/20; no amplitude sweep',
    roll='minimum swing from each current upper/lower pose',
    wrist='current RUN wrist goals; no target or reach clamp',
    inherited_DASH16_RUN0_BRAKE0_arm_join_accepted=False,
    fractional_source_coordinates='only four arm curves gain quarter keys from unquantized native-local Euler interpolation; integer poses/values and emittedBIN unchanged')


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise RuntimeError('Use the coordinator existing sole heavy lease')
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--package',type=Path,required=True)
    ap.add_argument('--plan',type=Path,required=True)
    ap.add_argument('--output-dir',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    package=args.package.resolve();output=args.output_dir.resolve()
    if output.exists()or not output.is_relative_to((ROOT/'artifacts/subzero').resolve())or output.is_relative_to(package):
        raise ValueError('Fresh disjoint ignored SubZero output required')
    view=P.guard(package);inventory=view['RAW'];plan=json.loads(args.plan.read_text())
    if (plan['schema']!='subzero-run-tucked-native-arc-source63-plan-v2'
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
    write_json(output/'preflight.json',dict(schema='subzero-run-tucked-native-arc-source63-preflight-v2',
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
    # The integer-plane trial is unchanged. Correct only the source fractional
    # coordinate path to the already emitted native-local Euler interpolation.
    if hashlib.sha256(binary).hexdigest()!=TRIAL_PACKET:
        raise ValueError('Fresh integer plane trial differs from retained a1e8 negative')
    if sha(ROOT/'scripts/subzero/author_run_tucked_plane_source63_v1.py')!='80d909883fe6501c463dad19d5367eac55ee6a79fba6828c566cc3f60301833e':
        raise ValueError('Retain original failed V1 author')
    if sha(Path(plan['first_failure_witness']))!='732a6927afd4526a46b043d0d8d93df893f1945e5900ba1720bed102fdf15b68':
        raise ValueError('Actual corrected1.5 source interpolation counterexample required')
    initial_binary=binary
    integer_poses={tick:pose(candidate,tick)for tick in range(21)}
    integer_values={(name,channel):[[float(k.co.x),float(k.co.y)]for k in curves[(f'pose.bones["{name}"].rotation_euler',channel)].keyframe_points]
        for name in EDITED for channel in range(3)}
    to_runtime_m=Matrix(profile['authoring_to_runtime']).to_4x4();to_authoring_m=to_runtime_m.inverted()
    rest_i_m=[rig.data.bones[j['name']].matrix_local.inverted()for j in profile['joints']]
    bind_m=runtime_world_matrices(profile);bind_inverse=[m.inverted()for m in bind_m]
    def native_pose():
        wm=[];lm=[]
        for j in profile['joints']:
            i=j['index'];deform=rig.pose.bones[j['name']].matrix@rest_i_m[i]
            target=to_runtime_m@deform@to_authoring_m@bind_m[i];wm.append(target)
            lm.append(target if j['parent']is None else wm[j['parent']].inverted()@target)
        return wm,lm
    integer_native=[];previous_native=[None]*26;endpoint_rows=[]
    for tick in range(21):
        pose(candidate,tick);wm,lm=native_pose();samples=[]
        for j in profile['joints']:
            i=j['index'];translation,quaternion,scale=lm[i].decompose()
            angles=lm[i].to_euler('XYZ')if previous_native[i]is None else lm[i].to_euler('XYZ',previous_native[i])
            previous_native[i]=angles.copy();v=tuple((*angles,*translation,*scale));samples.append(v)
            expected=pack_pose(v);actual=tuple(tracks[i].sample(tick))
            endpoint_rows.append(dict(tick=tick,joint=i,expected=list(expected),actual=list(actual),exact=expected==actual))
        integer_native.append(samples)
    write_json(output/'writer-endpoint-sampling.json',dict(rows=endpoint_rows,all546_exact=len(endpoint_rows)==26*21 and all(r['exact']for r in endpoint_rows)))
    if len(endpoint_rows)!=26*21 or not all(r['exact']for r in endpoint_rows):
        raise ValueError('Unquantized writer sampling failed actual all26x21 endpoint-code parity')
    quarter_context={}
    for step in range(1,80):
        if step%4==0:continue
        tick=step/4;pose(candidate,tick);wm,lm=native_pose()
        quarter_context[step]=dict(world=[m.copy()for m in wm],local=[m.copy()for m in lm],
            parent_pose={i:rig.pose.bones[profile['joints'][i]['name']].parent.matrix.copy()for i in(4,10)},
            prior={i:rig.pose.bones[profile['joints'][i]['name']].rotation_euler.copy()for i in(4,5,10,11)})
    quarter_coordinate_rows=[]
    for step,context in quarter_context.items():
        tick=step/4;left=math.floor(tick);fraction=tick-left;desired_native={};desired_bpy={}
        for i in(4,5,10,11):
            j=profile['joints'][i];parent=j['parent'];name=j['name']
            if parent not in((3,)if i==4 else(4,)if i==5 else(9,)if i==10 else(10,)):
                raise ValueError('Actual source/native arm-parent relation changed')
            angles=[a+(b-a)*fraction for a,b in zip(integer_native[left][i][:3],integer_native[left+1][i][:3])]
            translation,oldq,scale=context['local'][i].decompose()
            local_target=Matrix.LocRotScale(translation,Euler(angles,'XYZ').to_quaternion(),scale)
            parent_native=desired_native[parent]if parent in desired_native else context['world'][parent]
            target_native=parent_native@local_target;desired_native[i]=target_native
            target_bpy=to_authoring_m@target_native@bind_inverse[i]@to_runtime_m@rig.data.bones[name].matrix_local
            parent_bpy=desired_bpy[parent]if parent in desired_bpy else context['parent_pose'][i]
            bone=rig.pose.bones[name]
            chain=parent_bpy@bone.parent.bone.matrix_local.inverted()@bone.bone.matrix_local
            basis=chain.inverted()@target_bpy;t,q,sc=basis.decompose()
            shear=max(abs(Matrix.LocRotScale(t,q,sc)[r][c]-basis[r][c])for r in range(4)for c in range(4))
            row=dict(tick=tick,joint=i,bone=name,native_local_translation=list(translation),native_local_scale=list(scale),
                native_unquantized_Euler=angles,basis_translation_residual=list(t),basis_scale_residual=[v-1 for v in sc],
                basis_recomposition_residual=shear)
            quarter_coordinate_rows.append(row)
            if t.length>5e-6 or max(abs(v-1)for v in sc)>2e-5 or shear>2e-4:
                write_json(output/'quarter-coordinate-refusal.json',dict(rows=quarter_coordinate_rows,passed=False))
                raise ValueError('Native-to-source quarter map has translation/scale/shear residual; no field suppression')
            euler=q.to_euler('XYZ',context['prior'][i]);desired_bpy[i]=target_bpy
            for channel in range(3):
                curve=curves[(f'pose.bones["{name}"].rotation_euler',channel)]
                key=curve.keyframe_points.insert(tick,euler[channel],options={'FAST'});key.interpolation='LINEAR';curve.update()
    for (name,channel),values in integer_values.items():
        curve=curves[(f'pose.bones["{name}"].rotation_euler',channel)]
        actual=[[float(k.co.x),float(k.co.y)]for k in curve.keyframe_points if float(k.co.x).is_integer()]
        if actual!=values or len(curve.keyframe_points)!=81 or any(k.interpolation!='LINEAR'for k in curve.keyframe_points):
            raise ValueError('Quarter source correction changed integer curve values or declared81-key domain')
    for tick in range(21):
        if any(not np.array_equal(a,b)for a,b in zip(pose(candidate,tick),integer_poses[tick])):
            raise ValueError('Quarter coordinates changed actual integer IK pose')
    preserved();binary,report=export_action(profile,rig,candidate,loop=True);tracks=decode_tracks(binary,26)
    if binary!=initial_binary or hashlib.sha256(binary).hexdigest()!=TRIAL_PACKET:
        raise ValueError('Quarter source coordinate correction changed emitted integer-plane native packet')
    write_json(output/'quarter-coordinate-correction.json',dict(schema='subzero-source63-native-arc-quarter-coordinates-v2',
        writer_endpoint_code_rows=endpoint_rows,all546_endpoint_codes_exact=True,quarter_coordinate_rows=quarter_coordinate_rows,
        integer_curve_values_exact=True,integer_source_poses_exact=True,initial_integer_trial_packet_sha256=TRIAL_PACKET,
        regenerated_native_packet_exact=True,source_fractional_interpolation_intentionally_changed=True,
        native_CPU_or_visual_accepted=False))
    protected=[j['index']for j in profile['joints']if j['index']not in(4,5,6,10,11,12,13)]
    rows=[];hurt_rows=[];candidate_quarters={};candidate_points={};numeric_passed=False
    try:
        for step in range(81):
            tick=step/4;sw=pose(candidate,tick);candidate_quarters[step]=sw;candidate_points[step]=points()
            nw=worlds(tracks,tick,profile);ow=worlds(original_tracks,tick,profile)
            source_error=max(float(np.abs(sw[i]-source_quarters[step][i]).max())for i in protected)
            packed_error=max(abs(a-b)for i in range(26)for k,(a,b)in enumerate(zip(tracks[i].sample(tick),original_tracks[i].sample(tick)))
                if i not in(4,5,10,11)or k>=3)
            if source_error!=0 or packed_error!=0:raise ValueError('Protected body/local channels changed')
            wrist_error=max((Matrix(profile['authoring_to_runtime'])@(candidate_points[step][s]['wrist']-point_quarters[step][s]['wrist'])).length*size for s in('L','R'))
            # Retain the raw wrist value in the same failing row before refusal.
            feet={i:float(transform(clouds[i],nw[i])[:,1].min()*size)-soles[i]for i in(19,24)}
            floor=min(float(transform(v,nw[i])[:,1].min()*size)for i,v in clouds.items())-floor0
            direct=max(float(np.linalg.norm(transform(v,sw[i])-transform(v,nw[i]),axis=1).max())*size for i,v in clouds.items())
            parity=actual_parity(records,meshes(),sw,nw,size)
            predicates=dict(feet_floor=min(feet.values())>=-2 and floor>=-2,direct=direct<=2,
                evaluated_source_packed=parity['actual_evaluated_source_packed_vertex_default']<=2,wrist_trajectory=wrist_error<=2)
            guide=next(g for g in manifest['motion_authoring']['source_support_guides']if g['slot']=='RUN'and g['frame']==int(tick))if step%4==0 else None
            support=max((abs(feet[i])for i,side in((19,'L'),(24,'R'))if side in guide['support']),default=0.)if guide else None
            if support is not None and support>2:raise ValueError('Retained integer support bound failed')
            row=dict(tick=tick,protected_source_matrix_error=source_error,protected_packed_local_error=packed_error,
                source_packed_vertex_native=direct,source_wrist_trajectory_delta_native=wrist_error,
                boot_sole_delta_native=feet,body_floor_delta_native=floor,support_sole_native=support,predicates=predicates,**parity)
            rows.append(row)
            if not all(predicates.values()):raise ValueError('Unchanged2-unit actual geometry/floor bounds failed; raw failing row retained')
            if step%4==0:
                for box in boxes:hurt_rows.append(dict(tick=tick,**compare_new(box,sw,nw,clouds,inherited[str(box['engine_joint'])])))
        if any(not np.array_equal(a,b)for a,b in zip(candidate_quarters[0],candidate_quarters[80]))or any(
                tracks[i].sample(0)!=tracks[i].sample(20)for i in range(26)):
            raise ValueError('New source/native RUN0/20 loop seam differs')
        joins=[]
        for slot,tick in(('DASH',16),('RUN_BRAKE',0)):
            other=pose(bpy.data.actions[bindings[slot]['action']],tick)
            delta=max(float(np.linalg.norm(transform(v,other[i])-transform(v,candidate_quarters[0][i]),axis=1).max())*size for i,v in clouds.items())
            joins.append(dict(slot=slot,tick=tick,new_RUN_tick=0,maximum_actual_vertex_delta_default=delta,
                historical_exact_arm_join_not_retained=True,new_transition_accepted=False))
        wrist_velocity=[]
        for side in('L','R'):
            for steps in(1,4):
                dt=steps/4
                for name,positions in(('current',point_quarters),('candidate',candidate_points)):
                    def at(i):return positions[i][side]['wrist']-positions[i][side]['shoulder']
                    first=Matrix(profile['authoring_to_runtime'])@((at(steps)-at(0))/dt)*size
                    last=Matrix(profile['authoring_to_runtime'])@((at(80)-at(80-steps))/dt)*size
                    wrist_velocity.append(dict(side=side,subject=name,interval_ticks=dt,first=list(first),last=list(last),
                        seam_delta=list(first-last),diagnostic_only_no_C1_bound=True))
        preserved();numeric_passed=True
    finally:
        write_json(output/'prefix.json',dict(schema='subzero-run-tucked-native-arc-source63-prefix-v2',rows=rows,hurt_rows=hurt_rows,
            complete81=len(rows)==81,passed=numeric_passed,old_numeric_evidence_not_reused=True,native_CPU_RSP_GPU_or_install_accepted=False))
    target=output/'package/entry_source/subzero-run-tucked-native-arc-source63-v2.blend';target.parent.mkdir(parents=True)
    dependencies=[]
    for image in bpy.data.images:
        if image.source!='FILE'or image.packed_file or not image.filepath:continue
        old=Path(bpy.path.abspath(image.filepath,start=str(source.parent))).resolve()
        new=Path(bpy.path.abspath(image.filepath,start=str(target.parent))).resolve()
        if not old.is_file():raise ValueError('Missing unchanged external image')
        if old!=new:
            if not new.is_relative_to(output):raise ValueError('Unchanged relative image path escapes private study')
            new.parent.mkdir(parents=True,exist_ok=True)
            if new.exists()and sha(new)!=sha(old):raise ValueError('Image transport destination collision')
            if not new.exists():shutil.copyfile(old,new)
        dependencies.append(dict(image=image.name,filepath=image.filepath,source=str(old),private_resolution=str(new),sha256=sha(old)))
    preserved();candidate_record=snapshot()['actions'][ACTION]
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False)
    scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig']
    original,candidate=bpy.data.actions[bindings['RUN']['action']],bpy.data.actions[ACTION]
    idle=bpy.data.actions[bindings['IDLE']['action']]
    preserved()
    if encoded(snapshot()['actions'][ACTION])!=encoded(candidate_record):raise ValueError('Saved new Action changed')
    for step in range(81):
        if any(not np.array_equal(a,b)for a,b in zip(pose(candidate,step/4),candidate_quarters[step])):
            raise ValueError('Saved evaluated quarter matrices changed')
    reread,rereport=export_action(profile,rig,candidate,loop=True)
    if reread!=binary or hashlib.sha256(reread).hexdigest()!=TRIAL_PACKET or json.dumps(rereport,sort_keys=True)!=json.dumps(report,sort_keys=True):raise ValueError('Saved new packet/report changed')
    if old_packets()!=old_native:raise ValueError('Saved original61 packets changed')
    if P.guard(package)['RAW']!=inventory:raise ValueError('Read-only source study mutated canonical102')
    for name,h in plan['helpers_RAW'].items():
        if sha(ROOT/name)!=h:raise ValueError('Consumed helper changed during author: '+name)
    (output/'animations').mkdir();(output/'animations/RUN_TUCKED_NATIVE_ARC_V4.bin').write_bytes(binary)
    write_json(output/'authoring.json',dict(schema='subzero-run-tucked-native-arc-source63-study-v2',passed=True,
        source=str(source),source_sha256=SOURCE62,candidate=str(target),candidate_sha256=sha(target),
        candidate_Action=ACTION,candidate_action_count=len(bpy.data.actions),old62_Actions_preserved=True,
        current102_RAW=inventory,old61_packets=old_native,historical_unbound_RUN_preserved=True,
        helpers_RAW=plan['helpers_RAW'],plan_sha256=sha(args.plan),retained_zero_user_ids=retained,
        candidate_native=report,recipe=RECIPE,arm_IK_rows=ik_rows,prefix_sha256=sha(output/'prefix.json'),
        fractional_coordinate_correction_sha256=sha(output/'quarter-coordinate-correction.json'),
        all546_writer_endpoint_codes_exact=True,quarter_coordinate_rows=len(quarter_coordinate_rows),
        all_integer_curve_values_and40_IK_poses_exact=True,emitted_packet_exact_failed_integer_trial=TRIAL_PACKET,
        maximum_source_wrist_trajectory_delta_native=max(r['source_wrist_trajectory_delta_native']for r in rows),
        protected_quarters=81,integer_IK_rows=40,source_loop0_20_and_native_words_exact=True,
        inherited_DASH16_RUN0_BRAKE0_arm_joins_retained=False,transition_diagnostics=joins,
        wrist_endpoint_velocity_diagnostic=wrist_velocity,source_external_image_transport=dependencies,
        complete_paired_front_side_visual_review_required=True,
        public_binding_install_native_CPU_RSP_GPU_or_visual_accepted=False))
    print(json.dumps(dict(passed=True,source_actions=63,old62_preserved=True,quarters=81,candidate_sha256=sha(target),packet_bytes=len(binary))))


if __name__=='__main__':
    main()
