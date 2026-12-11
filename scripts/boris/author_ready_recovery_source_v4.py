"""Private recovery-only Boris study; append takes, preserve original80/129.

One direct off-pose -> existing Idle-ready family, never the rejected recovery
retime. No runtime blend, event/timing/physics/weapon/model mutation. Root runs
this through the existing sole lease. Passing numeric takes still need movies.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import bpy
import numpy as np
from mathutils import Euler,Matrix,Vector
from scripts.boris.create_melee_actions import sample,apply,pose_blend
from scripts.boris.source_snapshot import snapshot,compare
from scripts.boris import ready_recovery_support_v2 as SUPPORT
from scripts.boris.weapons import load_weapons
from scripts.boris.up_special import load_up_special
from scripts.humanoid.bindings import load_bindings
from scripts.humanoid.export_animation import export_action,_curves
from scripts.humanoid.export_model import collect_triangles
from scripts.humanoid.animation import decode_tracks,unpack_pose
from scripts.humanoid.profile import load_profile
from scripts.humanoid.rig import runtime_world_matrices

RECIPES={'JAB1':dict(off=9,ready=13,end=22,action='BORIS_JAB1_READY_RECOVERY_V1'),
         'JAB2':dict(off=8,ready=11,end=20,action='BORIS_JAB2_READY_RECOVERY_V1')}
SOURCE='b9962a7657db18da99c8ee1a82a1bfe88ea1a2aee4095432129e53bf32801286'


def need(ok,message):
    if not ok:raise ValueError(message)


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def inventory(p):
    return {x.relative_to(p).as_posix():sha(x)for x in sorted(p.rglob('*'))if x.is_file()}


def matrix_error(a,b):return max(abs(a[r][c]-b[r][c])for r in range(4)for c in range(4))


def dump(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')


def source_worlds(profile,rig,action,tick):
    sample(rig,action,tick)
    evaluated=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4()
    inverse=conversion.inverted();bind=runtime_world_matrices(profile)
    return [conversion@evaluated.pose.bones[j['name']].matrix@
            rig.data.bones[j['name']].matrix_local.inverted()@inverse@bind[j['index']]
            for j in profile['joints']]


def decoded_worlds(profile,tracks,tick):
    rows=[]
    for j in profile['joints']:
        value=unpack_pose(tracks[j['index']].sample(tick))
        local=Matrix.LocRotScale(Vector(value[3:6]),Euler(value[:3],'XYZ').to_quaternion(),Vector(value[6:9]))
        rows.append(local if j['parent']is None else rows[j['parent']]@local)
    return rows


def selected_points(profile,rig,package):
    triangles=collect_triangles(profile,rig,load_weapons(package/'weapons.json'),
        [load_up_special(package/'up_special.json')['prop']])
    chosen=[t for t in triangles if (t.get('role')is None and t['joint']not in(6,12))or
        t.get('role')=='hand_variant' and t['hand_variant_id']in('slapper_2x_l','slapper_2x_r')]
    need(chosen and all(t['joint']in range(25)for t in chosen),'Exact enabled-body/class2 presentation required')
    groups={}
    for t in chosen:
        groups.setdefault(t['joint'],[]).extend(t['vertices'])
    rows={j:np.asarray([(*v,1.)for v in values],dtype=np.float64)for j,values in groups.items()}
    return rows,dict(triangles=len(chosen),corners=sum(len(v)for v in rows.values()),
        point_SHA256=hashlib.sha256(b''.join(j.to_bytes(4,'big')+a.tobytes()for j,a in sorted(rows.items()))).hexdigest(),
        presentation='Normal1.25 linear Slapper class2; original hand faces replaced, weapons/flashes/keyboard/4x class excluded',
        source_material_owner_UV_and_mesh_guard='Full original snapshot + exporter collect_triangles validation')


def surface_metrics(points,source,decoded):
    maximum=0.;worst=None;floor_source=math.inf;floor_decoded=math.inf
    for joint,values in points.items():
        src=values@np.asarray(source[joint],dtype=np.float64).T
        rounded=values.copy();rounded[:,:3]=np.rint(rounded[:,:3])
        native=rounded@np.asarray(decoded[joint],dtype=np.float64).T
        errors=np.linalg.norm(src[:,:3]-native[:,:3],axis=1)
        need(bool(np.isfinite(src).all()and np.isfinite(native).all()and np.isfinite(errors).all()),
             'Nonfinite source/decoded surface measurement')
        at=int(np.argmax(errors));error=float(errors[at])
        if error>maximum:maximum=error;worst=dict(joint=joint,corner=at)
        if joint in(17,18,19,22,23,24):
            floor_source=min(floor_source,float(src[:,1].min()))
            floor_decoded=min(floor_decoded,float(native[:,1].min()))
    return dict(maximum_mesh_error_native=maximum,worst=worst,
        lower_leg_boot_region_minimum_source_native=floor_source,
        lower_leg_boot_region_minimum_decoded_native=floor_decoded)


def physical(profile,worlds):
    need(all(math.isfinite(world[r][c])for world in worlds for r in range(4)for c in range(4)),
         'Nonfinite source bone matrix')
    maximum_scale=maximum_fixed=maximum_shear=0.
    for j,world in zip(profile['joints'],worlds):
        local=world if j['parent']is None else worlds[j['parent']].inverted()@world
        t,q,s=local.decompose();bind=j['bind_local']
        maximum_scale=max(maximum_scale,max(abs(s[i]-bind['scale'][i])for i in range(3)))
        if j['index']not in profile['authoring']['translation_joints']:
            maximum_fixed=max(maximum_fixed,max(abs(t[i]-bind['translation'][i])for i in range(3)))
        maximum_shear=max(maximum_shear,matrix_error(local,Matrix.LocRotScale(t,q,s)))
    return dict(scale=maximum_scale,fixed_translation_native=maximum_fixed,shear=maximum_shear,
        passed=maximum_scale<=2e-5 and maximum_fixed<=.002 and maximum_shear<=2e-4)


def make_take(profile,rig,old,idle,recipe):
    """Copy original channels through off, then direct quaternion-basis recovery."""
    off,ready,end=recipe['off'],recipe['ready'],recipe['end']
    start=sample(rig,old,off);prior={b.name:b.rotation_euler.copy()for b in rig.pose.bones}
    finish=sample(rig,old,end)
    need(all(matrix_error(finish[n],idle[n])<=2e-5 for n in idle),'Original final is not the authenticated Idle-ready pose')
    take=old.copy();take.name=recipe['action'];take.use_fake_user=True
    take['boris_private_ready_recovery_v1']=True
    take['boris_recovery_source_action']=old.name
    need(take.name==recipe['action'],'Private recovery Action already exists')
    immutable={profile['joints'][i]['name']for i in profile['authoring']['immutable_joints']}
    retained=[]
    def fields(curve):
        return [(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation,
                 k.handle_left_type,k.handle_right_type)for k in curve.keyframe_points if k.co.x<=off]
    for curve in _curves(take):
        before=fields(curve)
        # RNA elements can become stale after a remove; fetch each current
        # element by descending fresh index, never retain a deletion list.
        for index in range(len(curve.keyframe_points)-1,-1,-1):
            if curve.keyframe_points[index].co.x>off:
                curve.keyframe_points.remove(curve.keyframe_points[index],fast=True)
        after=fields(curve)
        need(after==before,'Retained through-off key field records changed during cut')
        retained.append(dict(path=curve.data_path,index=curve.array_index,records=before,
            full_fields_after_cut_before_update_exact=True))
        curve.update()
    frames=[off+n/4 for n in range(1,4*(ready-off)+1)]+([float(end)]if end!=ready else [])
    rig.animation_data.action=take;rig.animation_data.action_slot=take.slots[0]
    for frame in frames:
        bpy.context.scene.frame_set(math.floor(frame),subframe=frame-math.floor(frame))
        u=min(1.,(frame-off)/(ready-off));weight=u*u*(3-2*u)
        pose=pose_blend(start,idle,weight) if frame<end else finish
        apply(rig,pose)
        for j in profile['joints']:
            bone=rig.pose.bones[j['name']]
            need(bone.rotation_mode=='XYZ','Recovery uses actual existing XYZ source channels only')
            if bone.name in immutable:
                need(matrix_error(start[bone.name],pose[bone.name])<=2e-5,'Immutable source basis changed')
                continue
            bone.rotation_euler=bone.matrix_basis.to_euler('XYZ',prior[bone.name]);prior[bone.name]=bone.rotation_euler.copy()
            bone.keyframe_insert('rotation_euler',frame=frame,group=bone.name)
            if j['index']in profile['authoring']['translation_joints']:
                bone.keyframe_insert('location',frame=frame,group=bone.name)
    for curve in _curves(take):
        for key in curve.keyframe_points:
            if key.co.x>off:key.interpolation='LINEAR'
        curve.update()
    need(tuple(take.frame_range)==tuple(old.frame_range),'Recovery altered source duration')
    need([(m.name,m.frame)for m in take.pose_markers]==[(m.name,m.frame)for m in old.pose_markers],
         'Recovery altered hit/chain markers')
    final={(c.data_path,c.array_index):fields(c)for c in _curves(take)}
    for row in retained:
        now=final[row['path'],row['index']]
        need([(k[0],k[3])for k in now]==[(k[0],k[3])for k in row['records']],
             'Retained through-off coordinate/interpolation fields changed after insertion')
        row['final_coordinate_and_interpolation_exact']=True
        row['final_all_handle_fields_exact']=now==row['records']
    # Auto-handle coordinates may be recalculated by curve.update. Every
    # protected evaluated quarter and packed channel is still required exact.
    return take,retained


def export_all(profile,rig,bindings):
    rows={};reports={}
    for slot,binding in bindings.items():
        rows[slot],reports[slot]=export_action(profile,rig,bpy.data.actions[binding['action']],
            **{k:binding[k]for k in('loop','start','end','duration_ticks')if k in binding})
    return rows,reports


def audit_take(profile,rig,old,take,packet,old_packet,points,recipe,baseline):
    end=recipe['end'];off=recipe['off'];tracks=decode_tracks(packet,26);old_tracks=decode_tracks(old_packet,26)
    # The exact current129/V2 cache establishes inherited prefix geometry and
    # the original separate floor references. Do not rerun those unchanged
    # source quarters merely to rediscover the existing interpolation debt.
    need(SUPPORT.prefix_fields(old,off)==SUPPORT.prefix_fields(take,off),
         'Protected source curve/channel prefix differs')
    need(all(SUPPORT.quarter_code(tracks[i],q)==SUPPORT.quarter_code(old_tracks[i],q)
         for q in range(off*4+1)for i in range(26)),'Protected native packed prefix differs')
    floor_source=baseline['original_source_lower_region_minimum_native']
    floor_decoded=baseline['original_decoded_lower_region_minimum_native']
    inherited=[r for r in baseline['rows']if r['tick']<=off]
    need(all(r['active_through_off_source_exact']and r['active_through_off_packet_exact']for r in inherited),
         'Actual inherited prefix identity cache differs')
    scale=Matrix(profile['authoring_to_runtime']).to_3x3().col[0].length
    floor_margin_native=2e-5*scale
    rows=[];violations=[]
    for n in range(off*4+1,end*4+1):
        t=n/4;src=source_worlds(profile,rig,take,t);pk=decoded_worlds(profile,tracks,t)
        row=dict(tick=t,**surface_metrics(points,src,pk),physical=physical(profile,src))
        row['body_and_foot_origins_source_native']={j['name']:list(src[j['index']].translation)
            for j in profile['joints']if j['name']in('pelvis','hand.L','hand.R','foot.L','foot.R')}
        row['source_curve_and_native_prefix_identity_proved_before_changed_domain']=True
        row['predicates']=dict(mesh=row['maximum_mesh_error_native']<3.,physical=row['physical']['passed'],
            source_lower_region_floor=row['lower_leg_boot_region_minimum_source_native']>=min(0.,floor_source)-floor_margin_native,
            decoded_lower_region_floor=row['lower_leg_boot_region_minimum_decoded_native']>=min(0.,floor_decoded)-floor_margin_native)
        row['passed']=all(row['predicates'].values());rows.append(row)
        if not row['passed']:violations.append(dict(tick=t,failed=[k for k,v in row['predicates'].items()if not v]))
    endpoints=[]
    for t in(0,end):
        a=source_worlds(profile,rig,old,t);b=source_worlds(profile,rig,take,t)
        endpoints.append(dict(tick=t,maximum_source_matrix_difference=max(matrix_error(x,y)for x,y in zip(a,b))))
    passed=not violations and all(r['maximum_source_matrix_difference']<=2e-5 for r in endpoints)
    return dict(passed=passed,quarters_changed=len(rows),rows=rows,violations=violations,endpoints=endpoints,
        inherited_prefix_quarters_retained=inherited,source_curve_and_exact_packed_prefix_identity=True,
        inherited_prefix_global_mesh_bound_passed=all(r['predicates']['mesh']for r in inherited),
        original_integer_active_hand_test_assertions_unmodified=True,
        qualification_scope='Changed recovery source/decoded surfaces+floor; unchanged prefix identity/history, not a newly universal3-unit prefix assertion.',
        maximum_mesh_error_native=max(r['maximum_mesh_error_native']for r in rows),
        original_source_lower_region_minimum_native=floor_source,original_decoded_lower_region_minimum_native=floor_decoded,
        bounds=dict(mesh_native=3.,mesh_provenance='Existing Boris active-hand fidelity bound expanded here to every selected class2 corner/quarter; not native RSP.',
            integer_local_rotation=.004,integer_translation_native=.1251,source_endpoint_matrix=2e-5,
            lower_region_numerical_allowance_authoring=2e-5,
            lower_region_rule='No new lower-leg/boot-region floor loss beyond original whole-clip minimum or0; not a native contour/sole-contact proof.'),
        no_universal_join_distance_or_slip_threshold=True)


def legal_join_metrics(profile,rig,bindings,selected,envelope):
    def positions(action,tick):
        return np.asarray([tuple(m.translation)for m in source_worlds(profile,rig,action,tick)[:25]])
    def metric(a,b):
        values=np.linalg.norm(a-b,axis=1)
        return dict(maximum25_origin=float(values.max()),hand_L=float(values[6]),hand_R=float(values[12]),
            pelvis_absolute_vertical=abs(float(a[1,1]-b[1,1])),foot_L=float(values[19]),foot_R=float(values[24]))
    result={}
    for predecessor,receiver,observed in(('JAB1','JAB2',10),('JAB2','JAB3',12)):
        old=bpy.data.actions[bindings[predecessor]['action']]
        new=bpy.data.actions[selected[predecessor]['action']]
        target=bpy.data.actions[selected[receiver]['action']]
        destination=positions(target,0);rows=[]
        domain=envelope['moves'][receiver]
        for tick in domain['in_status_legal_pose_clocks']:
            a=metric(positions(old,tick),destination);b=metric(positions(new,tick),destination)
            rows.append(dict(incoming_clock=tick,old=a,new=b,
                increased_origin_diagnostics=[k for k in a if b[k]>a[k]+1e-8]))
        waits=[];idle=bpy.data.actions[bindings['IDLE']['action']]
        for tick in domain['after_Jab1_Wait_followup_pose_domain']:
            waits.append(dict(clock=tick,unchanged=metric(positions(idle,tick),destination)))
        result[receiver]=dict(predecessor=predecessor,script_open=domain['script_flag_open'],
            baseline_actual_SetStatus_incoming=observed,baseline_actual_loaded=0,
            baseline_actual_previous_completed_GC=observed-1,baseline_actual_first_receiver_completed_GC=1,
            source_rows=rows,Wait_followup=waits,
            source_completed_GC_proxy=dict(previous_clock=observed-1,receiver_clock=1,
                old=metric(positions(old,observed-1),positions(target,1)),
                new=metric(positions(new,observed-1),positions(target,1))),
            source_proxy_only_new_native_handoffs_not_executed=True,
            distances_diagnostic_not_universal_aesthetic_predicates=True)
    return result


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in('package','readiness','output'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);package=a.package.resolve();out=a.output.resolve();started=time.monotonic()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing Root sole heavy lease required')
    readiness_hash=sha(a.readiness)
    ready=json.loads(a.readiness.read_bytes());need(ready['schema']=='boris-direct-ready-recovery-source-readiness-v4' and
        ready['Root_source_study_authorized']is True,'DISABLED: Root direct-recovery source review pending')
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts/boris') and not out.is_relative_to(package),
         'Fresh ignored private candidate required')
    before=inventory(package);need(before==ready['package129_RAW'] and before['boris.blend']==SOURCE and
        Path(bpy.data.filepath).resolve()==package/'boris.blend','Exact current129 source scene required')
    for relative,digest in ready['code_and_evidence_RAW'].items():need(sha(ROOT/relative)==digest,'Consumed source/evidence differs: '+relative)
    out.mkdir();report=dict(schema='boris-private-direct-ready-recovery-source-diagnostic-v4',passed=False,source_saved=False,
        package129_RAW=before,original_source_SHA256=SOURCE,readiness_SHA256=readiness_hash,
        recipes=RECIPES,takes={},source_role='New private source, canonical129 unchanged',
        no_runtime_blend_or_hit_data_physics_speed_or_kick_change=True,native_compile_GPU_manual_or_public_accepted=False,
        Blender=bpy.app.version_string,numpy=dict(version=np.__version__,module=np.__file__))
    failure=None;accepted=[]
    try:
        profile=load_profile(package/'profile.json');bindings=load_bindings(package/'animation_sources.json')
        baseline_study=json.loads((ROOT/ready['baseline_source_study_relative']).read_bytes())
        need(baseline_study['package129_RAW']==before and baseline_study['source_saved']is False and
             baseline_study['complete129_unchanged'],'Exact V2 inherited-prefix/floor reference required')
        report['inherited_prefix_and_floor_reference_SHA256']=sha(ROOT/ready['baseline_source_study_relative'])
        rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;original=snapshot()
        need(len(original['actions'])==80 and len(bindings)==82,'Actual80-Action/82-packet source role required')
        report['original_snapshot']=original
        saved_action=rig.animation_data.action;saved_slot=rig.animation_data.action_slot
        saved_frame=(scene.frame_current,scene.frame_subframe);saved_basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones}
        points,report['selected_geometry']=selected_points(profile,rig,package)
        packets,reports=export_all(profile,rig,bindings)
        need(all(blob==(package/'animations'/f'{s}.bin').read_bytes()for s,blob in packets.items()),
             'Fresh complete original82 export differs; do not author against stale source')
        report['fresh_original82_before']=reports
        idle=sample(rig,bpy.data.actions[bindings['IDLE']['action']],0)
        for slot,recipe in RECIPES.items():
            old=bpy.data.actions[bindings[slot]['action']]
            need(tuple(old.frame_range)==(0.,float(recipe['end']))and not bpy.data.actions.get(recipe['action']),
                 'Actual finite source range/new Action name required')
            try:
                take,retained=make_take(profile,rig,old,idle,recipe)
                base_blob,base_report=export_action(profile,rig,take,loop=False)
                need(hashlib.sha256(base_blob).hexdigest()==baseline_study['takes'][slot]['export']['sha256'],
                     'Fresh direct integer recipe does not reproduce actual V2 base packet')
                blob,construction=SUPPORT.correct_take(profile,rig,take,recipe,points,
                    baseline_study['takes'][slot]['audit'],base_blob)
                repeated,export_report=export_action(profile,rig,take,loop=False)
                need(blob==repeated,'Supported source export does not reproduce its exact packet')
                audit=audit_take(profile,rig,old,take,blob,packets[slot],points,recipe,
                    baseline_study['takes'][slot]['audit'])
                report['takes'][slot]=dict(action=take.name,export=export_report,audit=audit,
                    direct_base_replayed_export=base_report,source_support_and_coordinate_construction=construction,
                    retained_through_off_curve_fields=retained)
                (out/'diagnostic-packets').mkdir(exist_ok=True);(out/'diagnostic-packets'/f'{slot}.bin').write_bytes(blob)
                if audit['passed']:accepted.append(slot)
            except Exception as e:
                report['takes'][slot]=dict(action=recipe['action'],passed=False,structural_or_export_refusal=repr(e),
                    traceback=traceback.format_exc(),support_integer_diff=getattr(e,'support_diagnostic',None))
            if slot not in accepted:
                rig.animation_data.action=None
                if bpy.data.actions.get(recipe['action']):bpy.data.actions.remove(bpy.data.actions[recipe['action']])
            dump(out/'authoring.json',report)
        need(not accepted,'Disabled diagnostic cannot admit or save a take')
        report['diagnostic_only_no_admission_or_save']=True
        report['diagnostic_completed']=all(t.get('support_integer_diff')is not None for t in report['takes'].values())
        compare(original,snapshot())
        fresh,_=export_all(profile,rig,bindings)
        need(fresh==packets,'Original82 changed after appending recovery takes')
        report['original82_fresh_after_exact']=True;report['accepted_source_takes']=accepted
        if accepted:
            selected=json.loads(json.dumps(bindings))
            for slot in accepted:selected[slot]['action']=RECIPES[slot]['action']
            envelope=json.loads((ROOT/ready['legal_envelope_relative']).read_bytes())
            report['all_legal_source_join_diagnostics']=legal_join_metrics(profile,rig,bindings,selected,envelope)
            all_selected,selected_reports=export_all(profile,rig,selected)
            need(all(all_selected[s]==packets[s]for s in packets if s not in accepted),'Unselected original packets changed')
            rig.animation_data.action=saved_action
            if saved_action:rig.animation_data.action_slot=saved_slot
            scene.frame_set(saved_frame[0],subframe=saved_frame[1]);apply(rig,saved_basis)
            compare(original,snapshot())
            need(len(bpy.data.actions)==80+len(accepted),'Private source must retain every original Action')
            bpy.context.preferences.filepaths.save_version=0
            destination=out/'boris-ready-recovery.blend'
            bpy.ops.wm.save_as_mainfile(filepath=str(destination))
            report.update(source_saved=True,saved_source=str(destination),saved_source_SHA256=sha(destination))
            bpy.ops.wm.open_mainfile(filepath=str(destination))
            compare(original,snapshot());need(len(bpy.data.actions)==80+len(accepted),'Saved source Action domain differs')
            rig=bpy.data.objects['HumanoidRig'];readbacks={}
            for slot in accepted:
                recipe=RECIPES[slot]
                readbacks[slot]=audit_take(profile,rig,bpy.data.actions[bindings[slot]['action']],
                    bpy.data.actions[recipe['action']],all_selected[slot],packets[slot],points,recipe,
                    baseline_study['takes'][slot]['audit'])
                need(readbacks[slot]['passed'],'Saved source quarter readback failed: '+slot)
            repeated,repeated_reports=export_all(profile,rig,selected)
            need(repeated==all_selected,'Saved source matched82 packet repeat differs')
            originals,_=export_all(profile,rig,bindings);need(originals==packets,'Saved original82 history differs')
            directory=out/'selected-motions';directory.mkdir()
            for slot,blob in repeated.items():(directory/f'{slot}.bin').write_bytes(blob)
            dump(out/'selected-bindings.json',selected)
            report.update(saved_source_snapshot=snapshot(),saved_source_quarter_readbacks=readbacks,
                selected82_exports=selected_reports,saved_repeat82_exports=repeated_reports,
                full_selected82_RAW_repeat_exact=True,full_original82_RAW_history_exact=True,
                original80_actions_assets_rig_exact=True,source_Action_count=80+len(accepted),
                passed=True,visual_and_native_qualification_pending=True)
        else:report['reason']='Both fixed direct-recovery takes refused; no scene saved.'
    except BaseException as e:
        failure=e;report.update(passed=False,error=repr(e),traceback=traceback.format_exc())
    finally:
        report['complete129_unchanged']=inventory(package)==before
        report['consumed_source_helpers_unchanged']=all(sha(ROOT/p)==h for p,h in ready['code_and_evidence_RAW'].items())
        report['readiness_unchanged']=sha(a.readiness)==readiness_hash
        report['elapsed_seconds']=time.monotonic()-started
        report['passed']=report['passed']and report['complete129_unchanged']and report['consumed_source_helpers_unchanged']and report['readiness_unchanged']
        dump(out/'authoring.json',report)
    print(json.dumps(dict(output=str(out/'authoring.json'),SHA256=sha(out/'authoring.json'),
        passed=report['passed'],source_saved=report['source_saved'],accepted_takes=accepted)),flush=True)
    if failure:raise failure
    need(report['passed'],'Direct recovery source feasibility refused; retain full per-take diagnostics')


if __name__=='__main__':main()
