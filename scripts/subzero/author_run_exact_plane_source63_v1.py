"""Save/reopen one exact-plane source63/native16 CUBIC RUN from current source62.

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
from mathutils import Matrix,Euler,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.subzero import entry_low_ready_public_contract_v1 as P
from scripts.subzero.exact_elbow_plane_v1 import elbow as exact_elbow
from scripts.subzero.author_run_articulated_study_v2 import context_record,encoded,write_json,sha
from scripts.subzero.source_contract import snapshot,compare,retain_original_ids,value
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.blitz_humanoid.animation import decode_tracks,pack_pose,unpack_pose
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.subzero.motion_source_vertices import correspondence,actual_parity
from scripts.subzero.motion_hurtboxes import descriptors,compare_new
from scripts.subzero.audit_motions import worlds,transform
from scripts.subzero.air_stage import record_json as air_record
from scripts.subzero.air_data import SLOTS as AIR
from scripts.subzero.air_layout import native_clip as air_clip
from scripts.subzero.dash_data import native_clip as dash_clip

ACTION='SUBZERO_RUN_EXACT_PLANE_CUBIC_V6'
EDITED=('upper_arm.L','forearm.L','upper_arm.R','forearm.R')
SOURCE62='5de13cafcf01de519e7171176ab9063377c18c250a1a5b6093031d44cac85adb'
CURRENT_RUN='ca19e00eff882e3a3f83c982e65d641b04f69fc10279daa81b9119f1e43b58e9'
RECIPE=dict(anchor='exact carried shoulder sagittal-plane intersection with unchanged two-link wrist circle',
    elbow='fixed algebraic minus branch from direction cross carried right; never nearest-per-sample',
    branch_checks='minus less-forward than plus and below shoulder in actual carried frame; no absolute behind-shoulder condition',
    weight='constant1 at all81 quarter poses; identical solution at0/20; no amplitude sweep',
    roll='minimum swing from each current upper/lower pose',
    wrist='current RUN exact integer and quarter wrist goals; no target or reach clamp',
    inherited_DASH16_RUN0_BRAKE0_arm_join_accepted=False,
    source_quarters='same exact current wrist goals and fixed-link exact-plane solve at all81quarters',
    native_fit='fresh546 integer codes; only four rotation tracks; one analytic2-rate fit per interval; signed16 rejectoverflow; flags1')


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise RuntimeError('Use the coordinator existing sole heavy lease')
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--package',type=Path,required=True)
    ap.add_argument('--plan',type=Path,required=True)
    ap.add_argument('--output-dir',type=Path,required=True)
    ap.add_argument('--plane-assessment',type=Path,required=True)
    ap.add_argument('--visual-hold-review',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    package=args.package.resolve();output=args.output_dir.resolve()
    if output.exists()or not output.is_relative_to((ROOT/'artifacts/subzero').resolve())or output.is_relative_to(package):
        raise ValueError('Fresh disjoint ignored SubZero output required')
    view=P.guard(package);inventory=view['RAW'];plan=json.loads(args.plan.read_text())
    if (plan['schema']!='subzero-run-exact-plane-CUBIC-source63-plan-v1'
            or plan['current102_RAW']!=inventory or plan['recipe']!=RECIPE):
        raise ValueError('Exact current public102 and one explicit recipe required')
    for name,h in plan['helpers_RAW'].items():
        if sha(ROOT/name)!=h:raise ValueError('Planned helper changed: '+name)
    if sha(args.plane_assessment)!='238ca5de2c1c6183a7a545b2d4f6533e58b33f8a6771a411324f83acee6a55dd':
        raise ValueError('Exact read-only two-sphere/plane assessment required')
    assessment=json.loads(args.plane_assessment.read_text())
    if (assessment['schema']!='subzero-source63-exact-elbow-plane-readonly-assessment-v1'
            or assessment['summary']['all81_quarters_both_sides_plane_intersection_feasible']is not True
            or assessment['explicit_IK_rows']!=160 or assessment['seam_derived_endpoint_rows']!=2
            or assessment['no_pose_packet_or_native_execution']is not True):
        raise ValueError('Prior mathematical assessment is not source/native acceptance')
    if sha(args.visual_hold_review)!='453b15a961340ee9873de4bc717baea45a5545e920c0c30884973cd630e5f079':
        raise ValueError('Actual complete V5 visual HOLD authority required')
    visual_hold=json.loads(args.visual_hold_review.read_text())
    if (visual_hold['schema']!='subzero-actualsaved63-CUBIC-root-critical-visual-review-v1'
            or visual_hold['all8_RAW_and8_decoded_boards_personally_viewed']is not True
            or visual_hold['complete_run_polish_accepted']is not False
            or visual_hold['source65_handoff_execution_held']is not True):
        raise ValueError('Preserve prior V5 visual HOLD and source65 execution hold')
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
    write_json(output/'preflight.json',dict(schema='subzero-run-exact-plane-source63-preflight-v1',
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
    forward0,up0=Vector((0,-1,0)),Vector((0,0,1))
    previous={n:None for n in EDITED};ik_rows=[]

    def exact_middle(start,target,a,b,carry,side,tick):
        try:
            middle,metadata=exact_elbow(start,target,a,b,carry@guides[side]['outward'],
                carry@right,carry@forward0,carry@up0)
        except ValueError as error:
            write_json(output/'exact-plane-IK-refusal.json',dict(passed=False,reason=str(error),
                tick=tick,side=side,shoulder=list(start),hand_goal=list(target),a=a,b=b,
                outward=list(carry@guides[side]['outward']),carried_right=list(carry@right),
                carried_forward=list(carry@forward0),carried_up=list(carry@up0),completed_rows=ik_rows))
            raise
        return Vector(middle),metadata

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
            middle,plane_metadata=exact_middle(start,target,a,b,carry,side,tick)
            uq=(elbow-start).normalized().rotation_difference((middle-start).normalized())@um.to_quaternion()
            lq=(target-elbow).normalized().rotation_difference((target-middle).normalized())@lm.to_quaternion()
            desired_upper=Matrix.LocRotScale(start,uq,(1,1,1));desired_lower=Matrix.LocRotScale(middle,lq,(1,1,1))
            key_euler(upper.name,tick,local_euler(upper,desired_upper,upper.parent.matrix.copy()))
            key_euler(lower.name,tick,local_euler(lower,desired_lower,desired_upper))
            goals[side]=(middle,target)
            ik_rows.append(dict(tick=tick,side=side,a=a,b=b,shoulder=list(start),current_elbow=list(elbow),
                actual_feasible_elbow=list(middle),hand_goal=list(target),
                outward=list(carry@guides[side]['outward']),exact_plane=plane_metadata,
                reach_margin=a+b-distance,no_wrist_or_reach_clamp=True))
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
    # Derive fresh integer writer codes from this new exact-plane construction,
    # then solve the same fixed branch at original-source fractional hand goals.
    from scripts.subzero import rotation_cubic_v1 as C
    from scripts.subzero.native_specials import local
    initial_linear=binary;integer_poses={t:pose(candidate,t)for t in range(21)}
    integer_values={(name,k):[[float(p.co.x),float(p.co.y)]for p in curves[(f'pose.bones["{name}"].rotation_euler',k)].keyframe_points]
        for name in EDITED for k in range(3)}
    priors={}
    for step in range(1,80):
        if step%4==0:continue
        pose(candidate,step/4);priors[step]={n:rig.pose.bones[n].rotation_euler.copy()for n in EDITED}
    def insert_quarter(name,tick,euler):
        for channel in range(3):
            curve=curves[(f'pose.bones["{name}"].rotation_euler',channel)]
            key=curve.keyframe_points.insert(tick,euler[channel],options={'FAST'});key.interpolation='LINEAR';curve.update()
        previous[name]=euler.copy()
    for step in range(1,80):
        if step%4==0:continue
        tick=step/4;pose(original,tick);carry=rig.pose.bones['spine'].matrix.to_quaternion()@spine0.inverted();goals={}
        for name in EDITED:previous[name]=priors[step][name]
        for side in('L','R'):
            upper,lower,hand=(rig.pose.bones[n+'.'+side]for n in('upper_arm','forearm','hand'))
            start,elbow,target=upper.head.copy(),lower.head.copy(),hand.head.copy()
            um,lm=upper.matrix.copy(),lower.matrix.copy();a,b=guides[side]['a'],guides[side]['b']
            if max(abs((elbow-start).length-a),abs((target-elbow).length-b))>2e-6:raise ValueError('Quarter fixed rest link changed')
            delta=target-start;distance=delta.length
            if not abs(a-b)+1e-6<distance<a+b-1e-7:raise ValueError('Exact current quarter wrist unreachable; no clamp')
            middle,plane_metadata=exact_middle(start,target,a,b,carry,side,tick)
            uq=(elbow-start).normalized().rotation_difference((middle-start).normalized())@um.to_quaternion()
            lq=(target-elbow).normalized().rotation_difference((target-middle).normalized())@lm.to_quaternion()
            desired_upper=Matrix.LocRotScale(start,uq,(1,1,1));desired_lower=Matrix.LocRotScale(middle,lq,(1,1,1))
            insert_quarter(upper.name,tick,local_euler(upper,desired_upper,upper.parent.matrix.copy()))
            insert_quarter(lower.name,tick,local_euler(lower,desired_lower,desired_upper))
            goals[side]=(middle,target)
            ik_rows.append(dict(tick=tick,side=side,a=a,b=b,shoulder=list(start),current_elbow=list(elbow),
                actual_feasible_elbow=list(middle),hand_goal=list(target),
                outward=list(carry@guides[side]['outward']),exact_plane=plane_metadata,
                reach_margin=a+b-distance,no_wrist_or_reach_clamp=True))
        pose(candidate,tick)
        for side,(middle,target)in goals.items():
            ee=(rig.pose.bones['forearm.'+side].head-middle).length;we=(rig.pose.bones['hand.'+side].head-target).length
            row=next(r for r in reversed(ik_rows)if r['tick']==tick and r['side']==side);row.update(actual_elbow_error=ee,actual_hand_error=we)
            if max(ee,we)>5e-5:
                write_json(output/'quarter-IK-refusal.json',dict(rows=ik_rows,passed=False))
                raise ValueError('Actual81-quarter source IK missed its exact old-source wrist goal')
    for (name,k),values in integer_values.items():
        curve=curves[(f'pose.bones["{name}"].rotation_euler',k)]
        if [[float(p.co.x),float(p.co.y)]for p in curve.keyframe_points if float(p.co.x).is_integer()]!=values or len(curve.keyframe_points)!=81:
            raise ValueError('New quarter IK changed integer curve values or81-key domain')
    for t in range(21):
        if any(not np.array_equal(a,b)for a,b in zip(pose(candidate,t),integer_poses[t])):raise ValueError('New quarter IK changed an actual integer pose')
    preserved();linear,linear_report=export_action(profile,rig,candidate,loop=True)
    if linear!=initial_linear:raise ValueError('Quarter IK changed immutable integerwriter codes')
    reference=decode_tracks(linear,26);reference_scripts=C.slices(linear)
    current_scripts=C.slices(raw)
    if any(reference_scripts[j]!=current_scripts[j]for j in range(26)if j not in C.ARMS):raise ValueError('Other22 fresh scriptRAW changed')
    to_runtime_m=Matrix(profile['authoring_to_runtime']).to_4x4();to_authoring_m=to_runtime_m.inverted()
    rest_i_m=[rig.data.bones[j['name']].matrix_local.inverted()for j in profile['joints']];bind_m=runtime_world_matrices(profile)
    def native_pose():
        wm=[];lm=[]
        for j in profile['joints']:
            i=j['index'];deform=rig.pose.bones[j['name']].matrix@rest_i_m[i]
            target=to_runtime_m@deform@to_authoring_m@bind_m[i];wm.append(target)
            lm.append(target if j['parent']is None else wm[j['parent']].inverted()@target)
        return wm,lm
    integer_native=[];previous_native=[None]*26;endpoint_rows=[]
    for tick in range(21):
        pose(candidate,tick);wm,lm=native_pose();values=[]
        for j in profile['joints']:
            i=j['index'];t,q,s=lm[i].decompose();angles=lm[i].to_euler('XYZ')if previous_native[i]is None else lm[i].to_euler('XYZ',previous_native[i])
            previous_native[i]=angles.copy();v=tuple((*angles,*t,*s));values.append(v)
            expected=pack_pose(v);actual=tuple(reference[i].sample(tick))
            endpoint_rows.append(dict(tick=tick,joint=i,expected=list(expected),actual=list(actual),exact=expected==actual))
        integer_native.append(values)
    write_json(output/'writer-endpoint-sampling.json',dict(rows=endpoint_rows,all546_exact=len(endpoint_rows)==546 and all(r['exact']for r in endpoint_rows)))
    if len(endpoint_rows)!=546 or not all(r['exact']for r in endpoint_rows):raise ValueError('Actual sourcewriter endpoint-code parity failed')
    desired=np.zeros((81,26,9));source_worlds={};source_points={};reconstruction=[]
    for step in range(81):
        tick=step/4;source_worlds[step]=pose(candidate,tick);source_points[step]=points();wm,lm=native_pose()
        for j in profile['joints']:
            i=j['index'];t,q,s=lm[i].decompose()
            if step%4==0:v=integer_native[step//4][i]
            else:
                left=step//4;f=tick-left;prior=Euler([a+(b-a)*f for a,b in zip(integer_native[left][i][:3],integer_native[left+1][i][:3])],'XYZ')
                angles=lm[i].to_euler('XYZ',prior);v=tuple((*angles,*t,*s))
            desired[step,i]=v
            m=Matrix.LocRotScale(v[3:6],Euler(v[:3],'XYZ').to_quaternion(),v[6:9])
            error=max(abs(m[r][c]-lm[i][r][c])for r in range(4)for c in range(4))
            reconstruction.append(dict(tick=tick,joint=i,actual_recomposition_error=error))
            if error>2e-4:
                write_json(output/'source-coordinate-refusal.json',dict(rows=reconstruction,passed=False))
                raise ValueError('Unwrapped source nativeTRS reconstruction fails unchanged shear guard')
    fitted={};fit_rows=[]
    for j in C.ARMS:
        endpoints=np.asarray([reference[j].sample(t)[:3]for t in range(21)]);rates=[]
        for interval in range(20):
            target=desired[4*interval:4*interval+5,j,:3]
            try:packed_rates=C.fit_rates(target,endpoints[interval:interval+2])
            except ValueError as error:
                write_json(output/'fit-refusal.json',dict(joint=j,interval=interval,source_native_quarter_rotations=target.tolist(),fixed_packed_endpoints=endpoints[interval:interval+2].tolist(),reason=str(error),passed=False))
                raise
            rates.append(packed_rates)
            fit_rows.append(dict(joint=j,interval=interval,source_native_quarter_rotations=target.tolist(),
                fixed_packed_endpoints=endpoints[interval:interval+2].tolist(),packed_start_end_rates=packed_rates.tolist()))
        fitted[j]=C.encode_arm(reference[j].sample(0),endpoints,np.asarray(rates))
    packet=C.packet(linear,fitted);parsed=C.sample(packet,linear,step=.25,cycles=2)
    parsed_integer=C.sample(packet,linear,step=1.,cycles=2)
    if not np.array_equal(parsed[::4],parsed_integer):raise ValueError('Native16 integer/fractional host readers disagree')
    write_json(output/'fit-report.json',dict(schema='subzero-only-rotation-CUBIC-one-pass-fit-v1',rows=fit_rows,
        fits=80,all546_integer_codes_exact=True,other22scripts_RAW_exact=True,packet_bytes=len(packet),
        proposed_packet_sha256=hashlib.sha256(packet).hexdigest(),two_period_scalar_rows=161,
        source_quarter_IK_rows=sorted(ik_rows,key=lambda r:(r['tick'],r['side'])),
        native_CPU_executed=False))
    protected=[j['index']for j in profile['joints']if j['index']not in(4,5,6,10,11,12,13)]
    rows=[];hurt_rows=[];passed=False
    try:
        for step in range(81):
            tick=step/4;sw=pose(candidate,tick);nw=[]
            for j in profile['joints']:
                i=j['index'];m=np.asarray(local(parsed[step,i]),float);nw.append(m if j['parent']is None else nw[j['parent']]@m)
            source_error=max(float(np.abs(sw[i]-source_quarters[step][i]).max())for i in protected)
            old_values=np.asarray([unpack_pose(original_tracks[j].sample(tick))for j in range(26)])
            local_error=float(max(abs(parsed[step,j,k]-old_values[j,k])for j in range(26)for k in range(9)if j not in C.ARMS or k>=3))
            source_hand_errors_author={s:(rig.pose.bones['hand.'+s].head-point_quarters[step][s]['wrist']).length for s in('L','R')}
            carry=rig.pose.bones['spine'].matrix.to_quaternion()@spine0.inverted()
            source_plane_error={side:abs((rig.pose.bones['forearm.'+side].head-rig.pose.bones['upper_arm.'+side].head).dot((carry@guides[side]['outward']).normalized()))for side in('L','R')}
            source_hand_errors={s:(Matrix(profile['authoring_to_runtime'])@(rig.pose.bones['hand.'+s].head-point_quarters[step][s]['wrist'])).length*size for s in('L','R')}
            feet={i:float(transform(clouds[i],nw[i])[:,1].min()*size)-soles[i]for i in(19,24)}
            floor=min(float(transform(v,nw[i])[:,1].min()*size)for i,v in clouds.items())-floor0
            direct=max(float(np.linalg.norm(transform(v,sw[i])-transform(v,nw[i]),axis=1).max())*size for i,v in clouds.items())
            parity=actual_parity(records,meshes(),sw,nw,size)
            support=None
            if step%4==0:
                guide=next(g for g in manifest['motion_authoring']['source_support_guides']if g['slot']=='RUN'and g['frame']==int(tick))
                support=max((abs(feet[i])for i,s in((19,'L'),(24,'R'))if s in guide['support']),default=0.)
            predicates=dict(protected_source=source_error==0,protected_local=local_error==0,
                exact_evaluated_source_plane=max(source_plane_error.values())<=5e-5,
                exact_source_wrist_goal=max(source_hand_errors_author.values())<=5e-5,
                wrist_default=max(source_hand_errors.values())<=2,feet_floor=min(feet.values())>=-2 and floor>=-2,
                direct=direct<=2,evaluated_source_packed=parity['actual_evaluated_source_packed_vertex_default']<=2,
                integer_support=support is None or support<=2)
            predicates={name:bool(value)for name,value in predicates.items()}
            row=dict(tick=tick,protected_source_matrix_error=source_error,protected_local_TRS_error=local_error,
                evaluated_source_plane_error_source_by_side=source_plane_error,
                source_wrist_goal_error_source_by_side=source_hand_errors_author,source_wrist_goal_error_default_by_side=source_hand_errors,boot_sole_delta_native=feet,body_floor_delta_native=floor,
                support_sole_native=support,source_packed_vertex_native=direct,predicates=predicates,**parity)
            rows.append(row)
            if not all(predicates.values()):raise ValueError('Unchanged source/geometry/wrist/floor predicate failed; full rawrow retained')
            if step%4==0:
                for box in boxes:hurt_rows.append(dict(tick=tick,**compare_new(box,sw,nw,clouds,inherited[str(box['engine_joint'])])))
        if any(not np.array_equal(a,b)for a,b in zip(source_worlds[0],source_worlds[80]))or not np.array_equal(parsed[0],parsed[80]):
            raise ValueError('Actual source/native0/20 seam differs')
        preserved();passed=True
    finally:
        write_json(output/'geometry-prefix.json',dict(schema='subzero-source63-exact-plane-CUBIC-geometry-v1',passed=passed,
            rows=rows,hurt_rows=hurt_rows,source_quarters_requested=81,old_native_or_source_proofs_not_reused=True,
            no_saved_scene_or_native_data_CPU_GPU_public_acceptance=True))
    if P.guard(package)['RAW']!=inventory:raise ValueError('Read-only feasibility changed canonical102')
    for name,h in plan['helpers_RAW'].items():
        if sha(ROOT/name)!=h:raise ValueError('Consumed helper changed')
    result=dict(schema='subzero-source63-exact-plane-CUBIC-in-memory-gates-v1',feasible=True,
        source62_sha256=sha(source),current102_RAW=inventory,in_memory_Action=ACTION,source_Actions_in_memory=len(bpy.data.actions),
        old62_Actions_art_context_preserved=True,current61_packet_preflight_exact=True,
        integer_plane_linear_reference_sha256=hashlib.sha256(linear).hexdigest(),proposed_packet_sha256=hashlib.sha256(packet).hexdigest(),
        proposed_packet_bytes=len(packet),four_arm_rotation_scripts_only=True,other22_script_RAW_exact=True,flags=1,
        source_quarters=81,source_IK_rows=160,source_integer_writer_codes=546,analytic_interval_fits=80,
        geometry_prefix_sha256=sha(output/'geometry-prefix.json'),fit_report_sha256=sha(output/'fit-report.json'),
        no_scene_or_BIN_saved=True,source_saved=False,compiled_File_or_native_data_qualified=False,native_CPU_GPU_File_actor_8Mi_visual_or_public_accepted=False,
        maximum_actual_source_packed_vertex_default=max(r['actual_evaluated_source_packed_vertex_default']for r in rows),
        maximum_source_wrist_goal_error_default=max(max(r['source_wrist_goal_error_default_by_side'].values())for r in rows))
    write_json(output/'replay-feasibility.json',dict(result,scope='Fresh replay boundary before materialization'))

    target=output/'extra_characters/SubZero/run_source/subzero-run-exact-plane-source63-v1.blend'
    target.parent.mkdir(parents=True);dependencies=[]
    for image in bpy.data.images:
        if image.source!='FILE'or image.packed_file or not image.filepath:continue
        old_path=Path(bpy.path.abspath(image.filepath,start=str(source.parent))).resolve()
        new_path=Path(bpy.path.abspath(image.filepath,start=str(target.parent))).resolve()
        if not old_path.is_file():raise ValueError('Missing unchanged source image dependency')
        if new_path!=old_path:
            if not new_path.is_relative_to(output):raise ValueError('Unchanged relative image dependency escapes own study')
            new_path.parent.mkdir(parents=True,exist_ok=True)
            if new_path.exists()and sha(new_path)!=sha(old_path):raise ValueError('Image dependency destination collision')
            if not new_path.exists():shutil.copyfile(old_path,new_path)
        dependencies.append(dict(image=image.name,filepath=image.filepath,source=str(old_path),private_resolution=str(new_path),sha256=sha(old_path)))
    preserved();candidate_record=snapshot()['actions'][ACTION]
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False)
    scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig']
    original,candidate=bpy.data.actions[bindings['RUN']['action']],bpy.data.actions[ACTION]
    idle=bpy.data.actions[bindings['IDLE']['action']]
    preserved()
    if len(bpy.data.actions)!=63 or encoded(snapshot()['actions'][ACTION])!=encoded(candidate_record):
        raise ValueError('Saved actual source63 or full newAction fingerprint changed')
    for step in range(81):
        if any(not np.array_equal(a,b)for a,b in zip(pose(candidate,step/4),source_worlds[step])):
            raise ValueError('Saved/reloaded complete81 actual source matrices changed')
    if old_packets()!=old_native:raise ValueError('Saved source63 changed any of61 original native packets')
    # Recompute the matched proposal from the actual saved source, never from a
    # previous data blob or serialized fit ledger.
    rest_i_m=[rig.data.bones[j['name']].matrix_local.inverted()for j in profile['joints']]
    bind_m=runtime_world_matrices(profile)
    fresh_linear,fresh_linear_report=export_action(profile,rig,candidate,loop=True)
    if fresh_linear!=linear:raise ValueError('Saved integer sourcewriter reference changed')
    fresh_reference=decode_tracks(fresh_linear,26);fresh_integer=[];prev=[None]*26;fresh_endpoint_rows=[]
    for tick in range(21):
        pose(candidate,tick);wm,lm=native_pose();values=[]
        for j in profile['joints']:
            i=j['index'];t,q,sc=lm[i].decompose();angles=lm[i].to_euler('XYZ')if prev[i]is None else lm[i].to_euler('XYZ',prev[i])
            prev[i]=angles.copy();v=tuple((*angles,*t,*sc));values.append(v)
            actual=tuple(fresh_reference[i].sample(tick));expected=pack_pose(v)
            fresh_endpoint_rows.append(dict(tick=tick,joint=i,expected=list(expected),actual=list(actual),exact=expected==actual))
        fresh_integer.append(values)
    if len(fresh_endpoint_rows)!=546 or not all(r['exact']for r in fresh_endpoint_rows):raise ValueError('Saved source all546 writer endpoint codes differ')
    fresh_desired=np.zeros((81,26,9))
    for step in range(81):
        tick=step/4;pose(candidate,tick);wm,lm=native_pose()
        for j in profile['joints']:
            i=j['index'];t,q,sc=lm[i].decompose()
            if step%4==0:v=fresh_integer[step//4][i]
            else:
                left=step//4;f=tick-left;prior=Euler([a+(b-a)*f for a,b in zip(fresh_integer[left][i][:3],fresh_integer[left+1][i][:3])],'XYZ')
                angles=lm[i].to_euler('XYZ',prior);v=tuple((*angles,*t,*sc))
            fresh_desired[step,i]=v
            m=Matrix.LocRotScale(v[3:6],Euler(v[:3],'XYZ').to_quaternion(),v[6:9])
            if max(abs(m[r][c]-lm[i][r][c])for r in range(4)for c in range(4))>2e-4:
                raise ValueError('Saved source nativeTRS reconstruction changed')
    fresh_scripts={};fresh_fit=[]
    for j in C.ARMS:
        endpoints=np.asarray([fresh_reference[j].sample(t)[:3]for t in range(21)]);rates=[]
        for interval in range(20):
            packed_rates=C.fit_rates(fresh_desired[4*interval:4*interval+5,j,:3],endpoints[interval:interval+2]);rates.append(packed_rates)
            fresh_fit.append(dict(joint=j,interval=interval,packed_start_end_rates=packed_rates.tolist()))
        fresh_scripts[j]=C.encode_arm(fresh_reference[j].sample(0),endpoints,np.asarray(rates))
    fresh_packet=C.packet(fresh_linear,fresh_scripts)
    if fresh_packet!=packet:raise ValueError('Actual saved-source regenerated CUBIC packet changed')
    fresh_samples=C.sample(fresh_packet,fresh_linear,step=.25,cycles=2)
    if not np.array_equal(fresh_samples,parsed):raise ValueError('Saved-source complete2period scalar replay changed')
    readback_rows=[]
    for step in range(81):
        tick=step/4;sw=pose(candidate,tick);nw=[]
        for j in profile['joints']:
            i=j['index'];m=np.asarray(local(fresh_samples[step,i]),float);nw.append(m if j['parent']is None else nw[j['parent']]@m)
        parity=actual_parity(records,meshes(),sw,nw,size)
        errors_author={side:(rig.pose.bones['hand.'+side].head-point_quarters[step][side]['wrist']).length for side in('L','R')}
        errors_default={side:(Matrix(profile['authoring_to_runtime'])@(rig.pose.bones['hand.'+side].head-point_quarters[step][side]['wrist'])).length*size for side in('L','R')}
        carry=rig.pose.bones['spine'].matrix.to_quaternion()@spine0.inverted()
        errors_plane={side:abs((rig.pose.bones['forearm.'+side].head-rig.pose.bones['upper_arm.'+side].head).dot((carry@guides[side]['outward']).normalized()))for side in('L','R')}
        row=dict(tick=tick,source_matrix_delta=0.,evaluated_source_plane_error_source_by_side=errors_plane,source_wrist_goal_error_source_by_side=errors_author,
            source_wrist_goal_error_default_by_side=errors_default,**parity);readback_rows.append(row)
        if parity['actual_evaluated_source_packed_vertex_default']>2 or max(errors_author.values())>5e-5 or max(errors_default.values())>2 or max(errors_plane.values())>5e-5:
            write_json(output/'readback-refusal.json',dict(rows=readback_rows,passed=False))
            raise ValueError('Saved source geometry/wrist guard failed')
    joins=[]
    for slot,tick in(('DASH',16),('RUN_BRAKE',0)):
        other=pose(bpy.data.actions[bindings[slot]['action']],tick)
        delta=max(float(np.linalg.norm(transform(v,other[i])-transform(v,source_worlds[0][i]),axis=1).max())*size for i,v in clouds.items())
        joins.append(dict(slot=slot,tick=tick,new_RUN_tick=0,maximum_actual_vertex_delta_default=delta,
            old_geometric_arm_join_not_retained=True,new_transition_accepted=False))
    preserved()
    if P.guard(package)['RAW']!=inventory:raise ValueError('Private source materialization changed canonical102')
    for name,h in plan['helpers_RAW'].items():
        if sha(ROOT/name)!=h:raise ValueError('Consumed frozen helper changed')
    for dependency in dependencies:
        if sha(dependency['source'])!=dependency['sha256']or sha(dependency['private_resolution'])!=dependency['sha256']:
            raise ValueError('Unchanged external source-image bytes changed')
    (output/'animations').mkdir();binary_path=output/'animations/RUN_EXACT_PLANE_CUBIC_V6.bin';binary_path.write_bytes(fresh_packet)
    write_json(output/'saved-source-codec-readback.json',dict(schema='subzero-source63-exact-plane-saved-CUBIC-readback-v1',passed=True,
        writer_endpoint_rows=fresh_endpoint_rows,analytic_fits=fresh_fit,actual_source_quarter_rows=readback_rows,
        exact546_writer_codes=True,exact_packet_after_saved_source_replay=True,exact161_host_scalar_rows=True,
        no_native_CPU_RSP_GPU_or_public_acceptance=True))
    author=dict(schema='subzero-run-exact-plane-CUBIC-source63-author-v1',passed=True,candidate=str(target),candidate_sha256=sha(target),
        candidate_Action=ACTION,candidate_action_count=63,source62=str(source),source62_sha256=sha(source),current102_RAW=inventory,
        old62_Actions_art_context_preserved=True,old61_native_packets_exact=old_native,
        all81_saved_source_matrices_exact=True,all546_writer_endpoint_codes_exact=True,source_IK_rows=160,analytic_interval_fits=80,
        source_quarters=81,integer_hurt_rows=231,ordinary_native_DObjs=25,source_programs=26,native_flags=1,
        candidate_native=dict(bytes=len(fresh_packet),sha256=sha(binary_path),duration_ticks=20,loop=True,game_fps=60,
            codec='subzero-four-arm-rotation-CUBIC-native16-v1',four_arm_scripts=[4,5,10,11],other22_script_RAW_exact=True),
        helpers_RAW=plan['helpers_RAW'],plan_sha256=sha(args.plan),plane_assessment_sha256=sha(args.plane_assessment),prior_visual_hold_review_sha256=sha(args.visual_hold_review),
        geometry_prefix_sha256=sha(output/'geometry-prefix.json'),fit_report_sha256=sha(output/'fit-report.json'),
        saved_source_readback_sha256=sha(output/'saved-source-codec-readback.json'),source_external_image_transport=dependencies,
        integer_writer_linear_reference_sha256=hashlib.sha256(fresh_linear).hexdigest(),
        transition_debt=joins,complete_paired_source_packed_visual_review_pending=True,
        fresh_native_CUBIC_consumer_allocation_compile_GPU_actor_8Mi_or_public_accepted=False)
    write_json(output/'authoring.json',author)
    print(json.dumps(dict(passed=True,source63_sha256=sha(target),packet_sha256=sha(binary_path),packet_bytes=len(fresh_packet),
        saved_source_quarters=81,native_CPU_GPU_or_public=False)))


if __name__=='__main__':main()
