"""Observe inherited fields/full arrays in the same source65 DASH2.5 refusal (V2).

Read-only line observer: no author globals/locals, poses, rates or guards change.
Original author reaches its original refusal and writes its own negative prefix.
Counterfactual CUBIC transforms below are host math, not new packet proposals.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback

import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.subzero import author_run_transitions_source65_v2 as A
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose

AUTHOR_SHA='aeb8e00f52e69773946cc6c39678eefe6ff6be6da75e2c95b078efc77b00c730'
PLAN_SHA='c1f913a499fd1dfdccd674086a996619de48d36639c723132d8b31d85230aa7b'
NEGATIVE_SHA='384563fd78d79d13cc3a459766c7fec483f7af72eda58789b4636c84267139c2'
TICK=2.5
STEP=10
ARMS=(4,5,10,11)


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def plain(value):
    if isinstance(value,np.ndarray):return plain(value.tolist())
    if isinstance(value,np.generic):return value.item()
    if isinstance(value,dict):return{k:plain(v)for k,v in value.items()}
    if isinstance(value,(list,tuple)):return[plain(v)for v in value]
    return value


def matrices(values,profile):
    result=[]
    for joint in profile['joints']:
        m=np.asarray(A.local(values[joint['index']]),float)
        result.append(m if joint['parent']is None else result[joint['parent']]@m)
    return result


def hermite(endpoints,rates,fraction):
    t=fraction
    return(2*t**3-3*t*t+1)*endpoints[0]+(t**3-2*t*t+t)*rates[0]+(-2*t**3+3*t*t)*endpoints[1]+(t**3-t*t)*rates[1]


def unrounded_rates(desired,endpoints):
    t=np.array((.25,.5,.75));basis=np.column_stack((t**3-2*t*t+t,t**3-t*t))
    fixed=(2*t**3-3*t*t+1)[:,None]*endpoints[0]+(-2*t**3+3*t*t)[:,None]*endpoints[1]
    return np.linalg.lstsq(basis,desired[1:4]-fixed,rcond=None)[0]


def field_attribution(values,actual,profile,worst,size):
    owner=worst['source_joint'];p=np.array(worst['source_local']);q=np.array(worst['packed_local'])
    source_point=np.array(worst['positions_default']['actual_source'])
    baseline=values.copy();baseline[list(ARMS),:3]=actual[list(ARMS),:3]
    def positions(v):
        m=matrices(v,profile)[owner]
        return (m[:3,:3]@p+m[:3,3])*size,(m[:3,:3]@q+m[:3,3])*size
    base_float,base_round=positions(baseline);full_float,full_round=positions(actual)
    if float(np.linalg.norm(base_float-np.array(worst['positions_default']['packed_endpoints_rounded_rates'])))>1e-9:
        raise ValueError('Inherited-field baseline differs from original witness')
    full_error=float(np.linalg.norm(full_round-source_point));groups=[];channels=[];sequential=[];running=baseline.copy();prior=base_float
    names=('RX','RY','RZ','TX','TY','TZ','SX','SY','SZ')
    for joint in range(26):
        for label,indices in(('rotation',(0,1,2)),('translation',(3,4,5)),('scale',(6,7,8))):
            only=baseline.copy();only[joint,list(indices)]=actual[joint,list(indices)];single,unused=positions(only)
            rescue=actual.copy();rescue[joint,list(indices)]=values[joint,list(indices)];rescue_float,rescue_round=positions(rescue)
            running[joint,list(indices)]=actual[joint,list(indices)];after,unused=positions(running)
            sequential.append(dict(joint=joint,bone=profile['joints'][joint]['name'],group=label,
                delta_default=after-prior,delta_norm_default=float(np.linalg.norm(after-prior))));prior=after
            groups.append(dict(joint=joint,bone=profile['joints'][joint]['name'],group=label,
                source_values=values[joint,list(indices)],actual_packed_values=actual[joint,list(indices)],
                already_packed_in_baseline=joint in ARMS and label=='rotation',
                only_this_group_delta_default=single-base_float,only_this_group_delta_norm_default=float(np.linalg.norm(single-base_float)),
                restore_source_group_float_error_default=float(np.linalg.norm(rescue_float-source_point)),
                restore_source_group_rounded_error_default=float(np.linalg.norm(rescue_round-source_point)),
                restore_source_group_rounded_error_reduction=full_error-float(np.linalg.norm(rescue_round-source_point))))
        for k,name in enumerate(names):
            only=baseline.copy();only[joint,k]=actual[joint,k];single,unused=positions(only)
            rescue=actual.copy();rescue[joint,k]=values[joint,k];rescue_float,rescue_round=positions(rescue)
            channels.append(dict(joint=joint,bone=profile['joints'][joint]['name'],channel=name,
                source_value=float(values[joint,k]),actual_packed_value=float(actual[joint,k]),
                literal_component_delta=float(actual[joint,k]-values[joint,k]),
                only_this_channel_delta_norm_default=float(np.linalg.norm(single-base_float)),
                restore_source_channel_float_error_default=float(np.linalg.norm(rescue_float-source_point)),
                restore_source_channel_rounded_error_default=float(np.linalg.norm(rescue_round-source_point)),
                restore_source_channel_rounded_error_reduction=full_error-float(np.linalg.norm(rescue_round-source_point))))
    if not np.array_equal(running,actual)or float(np.linalg.norm(prior-full_float))>1e-9:
        raise ValueError('Sequential inherited-field accounting did not reach actual packed pose')
    return dict(source26_local_TRS=values,actual_packed26_local_TRS=actual,
        baseline_four_arm_ROTs_packed_other_fields_source=baseline,
        full_rounded_error_default=full_error,baseline_float_error_default=float(np.linalg.norm(base_float-source_point)),
        groups=sorted(groups,key=lambda r:-r['restore_source_group_rounded_error_reduction']),
        channels=sorted(channels,key=lambda r:-r['restore_source_channel_rounded_error_reduction']),
        fixed_root_to_leaf_RTScale_sequence=sequential,
        scope='One-component/group counterfactuals and reverse restores at the SAME observed corner; not additive maxima or native/source edits. Euler component substitutions are interpreted alongside whole-rotation-group effects.')


def capture(frame,output):
    local=frame.f_locals;parent=frame.f_back.f_locals
    if local['slot']!='DASH'or local['tick']!=TICK or len(local['rows'])!=92:raise ValueError('Wrong first-refusal observation')
    ik=parent['ik_rows'];ids=[(r['slot'],r['tick'],r['side'])for r in ik]
    expected=[(slot,i/4,side)for slot,d in(('DASH',29),('RUN_BRAKE',30))for i in range(4*d+1)if A.PLANE.weight(slot,i/4)>0 for side in('L','R')]
    if ids!=expected or len(ik)!=390:raise ValueError('Actual complete390 IK rows required')
    if max(max(r['actual_elbow_error'],r['actual_wrist_error'])for r in ik)>5e-5:raise ValueError('An earlier actual source IK guard failed')
    exported=local['exported']['DASH'];desired=exported['source_native_samples'];quantized=exported['scalar_quarters'][STEP]
    profile=parent['profile'];size=float(parent['size']);records=parent['records'];actual=local['sm'];source=local['sw'];actual_native=local['nw']
    interval=2;fraction=.5;fit_rows=[]
    values={name:desired[STEP].copy()for name in('source_TRS','ideal_CUB_unquantized','packed_endpoints_unrounded_rates','packed_endpoints_rounded_rates')}
    for joint in ARMS:
        row=next(r for r in exported['fit_rows']if r['joint']==joint and r['interval']==interval)
        if row['kind']!='one_analytic_two_rate_fit':raise ValueError('Observe the actual analytic interval, never DASH16 hold')
        targets=desired[4*interval:4*interval+5,joint,:3]
        ideal_endpoints=targets[[0,4]];packed_endpoints=np.asarray(row['fixed_packed_endpoints'],float)/512.
        ideal_rates=unrounded_rates(targets,ideal_endpoints);packed_unrounded=unrounded_rates(targets,packed_endpoints)
        packed_rates=np.asarray(row['packed_start_end_rates'],float)/512.
        if not np.array_equal(np.rint(packed_unrounded*512),np.asarray(row['packed_start_end_rates'])):raise ValueError('Actual one-pass rate-code parity failed')
        values['ideal_CUB_unquantized'][joint,:3]=hermite(ideal_endpoints,ideal_rates,fraction)
        values['packed_endpoints_unrounded_rates'][joint,:3]=hermite(packed_endpoints,packed_unrounded,fraction)
        values['packed_endpoints_rounded_rates'][joint,:3]=hermite(packed_endpoints,packed_rates,fraction)
        error=float(np.abs(values['packed_endpoints_rounded_rates'][joint,:3]-quantized[joint,:3]).max())
        if error>1e-12:raise ValueError('Counterfactual arm evaluation does not reproduce actual packet')
        fit_rows.append(dict(joint=joint,interval=interval,actual_source_native_quarters=targets,
            ideal_endpoints=ideal_endpoints,ideal_unrounded_rates=ideal_rates,
            actual_packed_endpoints=packed_endpoints,packed_endpoints_unrounded_rates=packed_unrounded,
            actual_packed_rates=packed_rates,actual_packet_rotation_parity_error=error))
    worlds={name:matrices(v,profile)for name,v in values.items()}
    reconstructed=matrices(quantized,profile)
    if any(not np.array_equal(x,y)for x,y in zip(reconstructed,actual_native)):raise ValueError('Actual native-world reconstruction differs')
    worlds['actual_all_packed_TRS']=actual_native
    order=['actual_source','rigid_source','source_TRS','ideal_CUB_unquantized','packed_endpoints_unrounded_rates',
           'packed_endpoints_rounded_rates','actual_all_packed_floatvertex','actual_all_packed_roundedvertex']
    maxima={name:0. for name in order[1:]};delta_max={a+' -> '+b:0. for a,b in zip(order,order[1:])};per_joint={};worst=None
    all_rows=[]
    for name,record in records.items():
        if len(actual[name])!=len(record['owners']):raise ValueError('Actual source correspondence changed')
        for index,owner in enumerate(record['owners']):
            joint=int(owner);p=np.asarray(record['source_local'][index]);q=np.asarray(record['packed_local'][index])
            def transform(m,v):return(m[:3,:3]@v+m[:3,3])*size
            points=dict(actual_source=np.asarray(actual[name][index])*size,rigid_source=transform(source[joint],p))
            for stage in values:points[stage]=transform(worlds[stage][joint],p)
            points['actual_all_packed_floatvertex']=transform(actual_native[joint],p)
            points['actual_all_packed_roundedvertex']=transform(actual_native[joint],q)
            errors={stage:float(np.linalg.norm(point-points['actual_source']))for stage,point in points.items()if stage!='actual_source'}
            deltas={a+' -> '+b:float(np.linalg.norm(points[b]-points[a]))for a,b in zip(order,order[1:])}
            for stage,error in errors.items():maxima[stage]=max(maxima[stage],error)
            for stage,error in deltas.items():delta_max[stage]=max(delta_max[stage],error)
            joint_row=per_joint.setdefault(joint,dict(source_joint=joint,bone=profile['joints'][joint]['name'],maximum_actual_source_packed_default=0.,vertices=0))
            joint_row['vertices']+=1;joint_row['maximum_actual_source_packed_default']=max(joint_row['maximum_actual_source_packed_default'],errors['actual_all_packed_roundedvertex'])
            row=dict(mesh=name,source_vertex_index=index,source_joint=joint,bone=profile['joints'][joint]['name'],
                source_local=p,packed_local=q,positions_default=points,errors_from_actual_source_default=errors,successive_delta_default=deltas)
            if worst is None or errors['actual_all_packed_roundedvertex']>worst['errors_from_actual_source_default']['actual_all_packed_roundedvertex']:worst=row
            all_rows.append(row)
    if abs(maxima['actual_all_packed_roundedvertex']-local['rows'][-1]['actual_evaluated_source_packed_vertex_default'])>1e-9:
        raise ValueError('Observed full vertex error differs from unchanged author')
    joint=worst['source_joint'];vertex=worst['source_vertex_index'];obj=bpy.data.objects[worst['mesh']]
    worst['source_face_corners']=[dict(source_polygon=p.index,corner=k)for p in obj.data.polygons for k,i in enumerate(p.vertices)if i==vertex]
    worst['native_position_matches']=[dict(triangle=i,corner=k,draw_joint=tri.joint,position_owner=c[0],packed_xyz=list(c[1]),normal=None if c[2]is None else list(c[2]),ST=list(c[3]),RGBA=list(c[4]))
        for i,tri in enumerate(parent['geometry'].tris)for k,c in enumerate(tri.corners)if c[0]==joint and np.array_equal(c[1],worst['packed_local'])]
    if not worst['native_position_matches']:raise ValueError('Worst source corner has no actual native positional correspondence')
    chain=[];cursor=joint
    while cursor is not None:chain.append(cursor);cursor=profile['joints'][cursor]['parent']
    worst['ancestor_chain']=chain;worst['changed_arm_ancestors']=[j for j in chain if j in ARMS]
    vectors=[worst['positions_default'][b]-worst['positions_default'][a]for a,b in zip(order,order[1:])]
    telescoping=float(np.linalg.norm(sum(vectors,np.zeros(3))-(worst['positions_default'][order[-1]]-worst['positions_default'][order[0]])))
    for slot,result in local['exported'].items():
        (output/f'{slot}-unqualified-replay.bin').write_bytes(result['packet'])
    archived={}
    for slot,result in local['exported'].items():
        duration={'RUN':20,'DASH':29,'RUN_BRAKE':30}[slot]
        expected_source=(4*duration+1,26,9)
        expected_scalar=(161 if slot=='RUN'else 4*(duration+8)+1,26,9)
        if result['source_native_samples'].shape!=expected_source or result['scalar_quarters'].shape!=expected_scalar:
            raise ValueError('Full three-role local-array dimensions changed')
        if len(result['writer_endpoint_rows'])!=26*(duration+1)or len(result['fit_rows'])!=4*duration:
            raise ValueError('Actual full writer/fit controls changed')
        archived[slot]=dict(source_native_samples=result['source_native_samples'],
            source_native_samples_shape=list(result['source_native_samples'].shape),
            actual_scalar_quarters=result['scalar_quarters'],actual_scalar_quarters_shape=list(result['scalar_quarters'].shape),
            writer_endpoint_rows=result['writer_endpoint_rows'],fit_rows=result['fit_rows'],recomposition_rows=result['recomposition_rows'],
            linear_reference_hex=result['linear_reference'].hex(),packet_hex=result['packet'].hex(),
            duration=result['duration'],loop=result['loop'],flags=result['flags'])
    archive=dict(schema='subzero-source65-unsaved-all3-local-array-archive-v1',slots=archived,
        profile=profile,source_vertex_correspondence=records,
        observed_actual_source_meshes_native=actual,observed_actual_source_world_matrices=source,
        observed_actual_packed_world_matrices=actual_native,
        evaluated_mesh_acceptance_scope='Original92-row/264hurt NEGATIVE only; remaining arrays are sampled unsaved localTRS, not evaluated-mesh acceptance.',
        saved_source65_scene_or_native_CPU_or_full319_geometry_accepted=False)
    archive_path=output/'unsaved-all3-arrays.json'
    archive_raw=(json.dumps(plain(archive),indent=2,sort_keys=True,allow_nan=False)+'\n').encode('utf-8')
    if len(archive_raw)>64*1024*1024:raise ValueError('Unexpected array-archive size; no unbounded output')
    archive_path.write_bytes(archive_raw)
    inherited=field_attribution(desired[STEP],quantized,profile,worst,size)
    current=(parent['package']/'animations/DASH.bin').read_bytes();old_scripts=A.R.slices(current);new_scripts=A.R.slices(exported['packet'])
    inherited['other22_original_script_RAW_exact']=all(old_scripts[j]==new_scripts[j]for j in range(26)if j not in ARMS)
    inherited['per_joint_script_RAW_equal_original_DASH']=[old_scripts[j]==new_scripts[j]for j in range(26)]
    if inherited['other22_original_script_RAW_exact']is not True:raise ValueError('Original other22 RAW rule was not retained')

    return plain(dict(schema='subzero-source65-DASH2p5-inherited-field-attribution-v2',diagnostic_complete=True,
        actual_source65_accepted=False,observed_slot='DASH',observed_tick=TICK,
        actual390_IK_rows_completed=True,maximum_actual_IK_source_error=max(max(r['actual_elbow_error'],r['actual_wrist_error'])for r in ik),
        actual_refused_row=local['rows'][-1],observed_completed_geometry_rows=92,observed_hurt_rows=len(local['hurt']),
        unsaved_all3_arrays_sha256=sha(archive_path),unsaved_all3_arrays_path=str(archive_path),
        inherited_field_attribution=inherited,arm_fit_controls=fit_rows,stage_order=order,maxima_default=maxima,successive_stage_delta_maxima_default=delta_max,
        per_joint=sorted(per_joint.values(),key=lambda r:-r['maximum_actual_source_packed_default']),worst_corner=worst,
        worst_corner_vector_chain_closure_error=telescoping,
        error_accounting='Stage delta maxima are separate maxima, not additive bounds. Listed worst-corner vectors telescope on that single actual corner.',
        counterfactual_scope='Host exact-source TRS and same-one-LS unquantized/quantized controls; no alternative packet, rate search, source edit or native CPU/GPU proof.',
        actual_reference_RUN0={side:g['reference_R0']for side,g in parent['guides'].items()},
        unqualified_replayed_packets={slot:dict(bytes=len(e['packet']),sha256=hashlib.sha256(e['packet']).hexdigest())for slot,e in local['exported'].items()}))


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise ValueError('Root existing sole heavy lease required')
    ap=argparse.ArgumentParser(description=__doc__)
    for name in('package','run-study','run-visual-review','bridge-math-review','author-plan','expected-negative','output-dir'):
        ap.add_argument('--'+name,type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);output=args.output_dir.resolve()
    if output.exists()or not output.is_relative_to((ROOT/'artifacts/subzero').resolve())or any(output.is_relative_to(p.resolve())for p in(args.package,args.run_study,args.expected_negative.parent)):
        raise ValueError('Fresh disjoint ignored attribution output required')
    if sha(Path(A.__file__))!=AUTHOR_SHA or sha(args.author_plan)!=PLAN_SHA or sha(args.expected_negative)!=NEGATIVE_SHA:
        raise ValueError('Exact frozen author/plan/actual negative required')
    previous=ROOT/'artifacts/subzero/run-endpoint-bridge-source65-20261208-v2/attribution-tick2p5-v1/diagnostic.json'
    if sha(ROOT/'scripts/subzero/probe_transition_cubic_failure_v1.py')!='484894b18d46e01f6ccaad4c52090d243e962058bc0e1ac8801042584fde034c'or sha(previous)!='a9e87125d9ec7a3a80098f5389fdcaf83615f00086c91e8d8caf0e0ec6c9312e':
        raise ValueError('Preserve actual original measured witness')
    expected=json.loads(args.expected_negative.read_text());before=A.P.guard(args.package)['RAW']
    author_plan=json.loads(args.author_plan.read_text());helpers=author_plan['helpers_RAW']
    if len(helpers)!=37 or any(sha(ROOT/name)!=h for name,h in helpers.items()):raise ValueError('Exact frozen37 replay closure required')
    output.mkdir(parents=True);observed=False;witness=None;observer_error=None;author_error=None
    author_filename=A.main.__code__.co_filename
    def trace(frame,event,arg):
        nonlocal observed,witness,observer_error
        if frame.f_code.co_filename!=author_filename:return None
        if frame.f_code.co_name!='audit':return None
        if event=='line'and not observed:
            loc=frame.f_locals;rows=loc.get('rows')
            if loc.get('slot')=='DASH'and loc.get('tick')==TICK and rows and rows[-1].get('slot')=='DASH'and rows[-1].get('tick')==TICK:
                observed=True
                try:witness=capture(frame,output)
                except Exception:observer_error=traceback.format_exc()
        return trace
    argv=sys.argv[:]
    try:
        sys.argv=[argv[0],'--','--package',str(args.package),'--run-study',str(args.run_study),'--run-visual-review',str(args.run_visual_review),
            '--bridge-math-review',str(args.bridge_math_review),'--plan',str(args.author_plan),'--output-dir',str(output/'author-replay')]
        sys.settrace(trace)
        try:A.main()
        except Exception as error:author_error=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
    finally:sys.settrace(None);sys.argv[:]=argv
    actual_path=output/'author-replay/geometry-prefix.json'
    actual=json.loads(actual_path.read_text())if actual_path.is_file()else None
    prefix_exact=actual is not None and A.encoded(actual)==A.encoded(expected)
    complete=(observed and observer_error is None and witness is not None and prefix_exact and author_error is not None
              and author_error['type']=='ValueError'and author_error['message']=='Original geometry/wrist/floor/protection predicate failed; raw row retained')
    if A.P.guard(args.package)['RAW']!=before:raise ValueError('Original current102 package changed')
    if any(sha(ROOT/name)!=h for name,h in helpers.items()):raise ValueError('Frozen replay helper changed')
    result=dict(schema='subzero-source65-first-CUBIC-inherited-field-observer-v2',diagnostic_complete=bool(complete),author_passed=False,
        original92_geometry264_hurt_negative_exact=bool(prefix_exact),author_exception=author_error,observer_exception=observer_error,
        previous_measured_witness_sha256=sha(previous),expected_negative_sha256=NEGATIVE_SHA,replayed_negative_sha256=sha(actual_path)if actual_path.is_file()else None,
        author_helper_sha256=AUTHOR_SHA,author_plan_sha256=PLAN_SHA,observer_helper_sha256=sha(Path(__file__)),
        replay37helpers_RAW=helpers,current102_unchanged=True,all37_helper_files_unchanged=True,
        no_pose_rate_guard_or_author_global_mutation=True,attribution=witness)
    (output/'diagnostic.json').write_text(json.dumps(plain(result),indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(dict(diagnostic_complete=bool(complete),author_passed=False,original_negative_exact=bool(prefix_exact),
        output=str(output/'diagnostic.json'),sha256=sha(output/'diagnostic.json'))))
    if not complete:raise ValueError('Attribution protocol incomplete; original negative remains unaccepted')


if __name__=='__main__':main()
