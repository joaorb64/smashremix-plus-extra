"""One archived-source transition-only six-rotation native16 CUBIC proposal.

Host source-TRS/packed screening only. No Blender, source pose authoring, saved65,
native execution or public adoption. Four-arm protocol remains immutable.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.subzero import entry_low_ready_public_contract_v1 as P
from scripts.subzero import rotation_cubic_v1 as R
from scripts.subzero import finite_rotation_cubic_v1 as F
from scripts.subzero import transition_six_rotation_cubic_v1 as S
from scripts.subzero.native_specials import local
from scripts.subzero.motion_seams import compare as physical_seam
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose

ARCHIVE_SHA='c6ea137e031b2707cb78f396f2b8e0ba0fac8cd0bcfe17d3ca34fe6283e6fe4a'
WITNESS_SHA='c88986f7f2b2e214d3a6b16a0bc380afc8767d897cd046e455f0d748a8bd9fdc'
RUN_SHA='d07e112169bc081a77c0eb7533481801420d10b2551748121a3ce90d4a908fc0'
DURATIONS={'RUN':20,'DASH':29,'RUN_BRAKE':30}


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path,data):
    path.write_text(json.dumps(data,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf-8',newline='\n')


def worlds(values,profile):
    result=[]
    for row in profile['joints']:
        m=np.asarray(local(values[row['index']]),float)
        result.append(m if row['parent']is None else result[row['parent']]@m)
    return result


def transformed(points,matrix):return np.asarray(points)@matrix[:3,:3].T+matrix[:3,3]


def archived_controls(slot,entry,source,original):
    duration=DURATIONS[slot];quarter_count=4*duration+1
    if type(entry['duration'])is not int or entry['duration']!=duration or type(entry['flags'])is not int or entry['flags']!=1 or entry['loop']is not(slot=='RUN'):
        raise ValueError('Exact authenticated slot duration/flags/loop required')
    R.finite_array(source,(quarter_count,26,9))
    R.finite_array(original,((161 if slot=='RUN'else 4*(duration+8)+1),26,9))
    reference=bytes.fromhex(entry['linear_reference_hex']);linear=decode_tracks(reference,26)
    expected={(j,t)for t in range(duration+1)for j in range(26)};seen=set()
    for row in entry['writer_endpoint_rows']:
        key=(row['joint'],row['tick'])
        if key not in expected or key in seen or row['exact']is not True:raise ValueError('Missing/duplicate original writer endpoint control')
        seen.add(key)
        codes=tuple(linear[key[0]].sample(key[1]))
        if tuple(row['expected'])!=codes or tuple(row['actual'])!=codes:raise ValueError('Original writer endpoint control differs from actual reference')
    if seen!=expected:raise ValueError('Incomplete original writer endpoint domain')
    expected={(j,t/4)for t in range(quarter_count)for j in range(26)};seen=set();errors=[]
    for row in entry['recomposition_rows']:
        key=(row['joint'],row['tick']);error=float(row['error'])
        if key not in expected or key in seen or not np.isfinite(error)or error<0:raise ValueError('Invalid original source-local recomposition domain')
        seen.add(key);errors.append(error)
    if seen!=expected:raise ValueError('Incomplete original source-local recomposition domain')
    return dict(writer_endpoint_controls=len(entry['writer_endpoint_rows']),source_recomposition_controls=len(errors),
        maximum_original_source_recomposition_error=max(errors),source_quarters=quarter_count,
        actual_mesh_acceptance=False)


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise ValueError('Coordinator existing sole lease required')
    ap=argparse.ArgumentParser(description=__doc__)
    for name in('package','archive','witness','plan','output-dir'):ap.add_argument('--'+name,type=Path,required=True)
    args=ap.parse_args();package=args.package.resolve();output=args.output_dir.resolve()
    if output.exists()or not output.is_relative_to((ROOT/'artifacts/subzero').resolve())or output.is_relative_to(package):
        raise ValueError('Fresh disjoint ignored host-feasibility output required')
    if sha(args.archive)!=ARCHIVE_SHA or sha(args.witness)!=WITNESS_SHA:raise ValueError('Actual measured array archive required')
    view=P.guard(package);before=view['RAW'];plan=json.loads(args.plan.read_text())
    if(plan['schema']!='subzero-transition-six-rotation-host-feasibility-plan-v1'or plan['current102_RAW']!=before
            or plan['archive_sha256']!=ARCHIVE_SHA or plan['witness_sha256']!=WITNESS_SHA or plan['unchanged_RUN_sha256']!=RUN_SHA):
        raise ValueError('Exact source/codec study plan required')
    for path,h in plan['helpers_RAW'].items():
        if sha(ROOT/path)!=h:raise ValueError('Consumed helper changed: '+path)
    archive=json.loads(args.archive.read_text());witness=json.loads(args.witness.read_text())
    if witness['diagnostic_complete']is not True or witness['original92_geometry264_hurt_negative_exact']is not True:raise ValueError('Keep actual failed source scope')
    if archive['saved_source65_scene_or_native_CPU_or_full319_geometry_accepted']is not False:raise ValueError('Unsaved source arrays only')
    if set(archive['slots'])!=set(DURATIONS):raise ValueError('Exactly three authenticated clip-array domains required')
    profile=json.loads((package/'profile.json').read_text())
    if profile!=archive['profile']:raise ValueError('Array source/profile differs from current selected rig')
    size=struct.unpack_from('>f',(package/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]
    records={name:{k:np.asarray(v)for k,v in row.items()}for name,row in archive['source_vertex_correspondence'].items()}
    original={slot:np.asarray(row['actual_scalar_quarters'],float)for slot,row in archive['slots'].items()}
    source={slot:np.asarray(row['source_native_samples'],float)for slot,row in archive['slots'].items()}
    controls={slot:archived_controls(slot,archive['slots'][slot],source[slot],original[slot])for slot in DURATIONS}
    packets={};samples={};fit_rows=[];packet_rows={}
    run=archive['slots']['RUN'];packets['RUN']=bytes.fromhex(run['packet_hex'])
    if hashlib.sha256(packets['RUN']).hexdigest()!=RUN_SHA:raise ValueError('Accepted RUN packet changed')
    samples['RUN']=R.sample(packets['RUN'],bytes.fromhex(run['linear_reference_hex']),step=.25,cycles=2)
    if not np.array_equal(samples['RUN'],original['RUN']):raise ValueError('Accepted RUN host replay changed')
    output.mkdir(parents=True)
    for slot in('DASH','RUN_BRAKE'):
        duration=DURATIONS[slot];entry=archive['slots'][slot];reference=bytes.fromhex(entry['linear_reference_hex']);old=bytes.fromhex(entry['packet_hex'])
        F.validate(slot,old,reference)
        if not np.array_equal(F.sample(slot,old,reference,step=.25,suffix=8),original[slot]):raise ValueError('Original four-arm archive changed')
        linear=decode_tracks(reference,26);old_scripts=R.slices(old);replacements={}
        for joint in S.CHANGED:
            endpoints=np.asarray([linear[joint].sample(t)[:3]for t in range(duration+1)]);rates=[]
            for interval in range(duration):
                target=source[slot][4*interval:4*interval+5,joint,:3]
                if slot=='DASH'and interval==16:packed=np.zeros((2,3),int);kind='exact_constant_native_hold'
                else:packed=R.fit_rates(target,endpoints[interval:interval+2]);kind='one_analytic_two_rate_fit'
                rates.append(packed)
                fit_rows.append(dict(slot=slot,joint=joint,interval=interval,kind=kind,
                    source_quarters=target.tolist(),fixed_packed_endpoints=endpoints[interval:interval+2].tolist(),packed_start_end_rates=packed.tolist()))
            replacements[joint]=S.encode_arm(slot,linear[joint].sample(0),endpoints,np.asarray(rates))
            if joint in R.ARMS and replacements[joint]!=old_scripts[joint]:raise ValueError('Frozen four-arm proposal changed')
        packets[slot]=S.packet(slot,reference,replacements);samples[slot]=S.sample(slot,packets[slot],reference,step=.25,suffix=8)
        integers=S.sample(slot,packets[slot],reference,step=1.,suffix=8)
        if not np.array_equal(samples[slot][::4],integers):raise ValueError('New integer/quarter scalar parity failed')
        if any(samples[slot][t,j,k]!=original[slot][t,j,k]for t in range(len(samples[slot]))for j in range(26)for k in range(9)if j not in S.CHANGED or k>=3):raise ValueError('Protected local scalar changed')
        old_current=R.slices((package/'animations'/f'{slot}.bin').read_bytes());new=R.slices(packets[slot])
        if any(old_current[j]!=new[j]for j in range(26)if j not in S.CHANGED):raise ValueError('Original other20 script RAW changed')
        path=output/f'{slot}-six-rotation-unqualified.bin';path.write_bytes(packets[slot])
        packet_rows[slot]=dict(bytes=len(packets[slot]),sha256=sha(path),codec=S.CODEC,changed_scripts=list(S.CHANGED),
            other20_RAW_exact=True,original_four_arm_scripts_RAW_exact=True,fixed_all_integer_endpoints_and_TS=True)
    if(len(fit_rows)!=354 or len({(r['slot'],r['joint'],r['interval'])for r in fit_rows})!=354
            or sum(r['kind']=='one_analytic_two_rate_fit'for r in fit_rows)!=348
            or sum(r['kind']=='exact_constant_native_hold'for r in fit_rows)!=6):
        raise ValueError('Exact six-script single-fit/constant-hold domain changed')
    clouds={}
    for rec in records.values():
        for owner in sorted(set(rec['owners'])):
            points=rec['packed_local'][rec['owners']==owner];clouds.setdefault(int(owner),[]).append(points)
    clouds={j:np.concatenate(parts)for j,parts in clouds.items()}
    idle=decode_tracks((package/'animations/IDLE.bin').read_bytes(),26)
    baseline=worlds(np.array([unpack_pose(idle[j].sample(0))for j in range(26)]),profile)
    soles={j:float(transformed(clouds[j],baseline[j])[:,1].min()*size)for j in(19,24)}
    floor0=min(float(transformed(p,baseline[j])[:,1].min()*size)for j,p in clouds.items())
    rows=[];world_cache={slot:{}for slot in DURATIONS};observed=None
    for slot,duration in DURATIONS.items():
        if source[slot].shape!=(4*duration+1,26,9):raise ValueError('Exact archived source-quarter domain required')
        for step in range(4*duration+1):
            sw=worlds(source[slot][step],profile);nw=worlds(samples[slot][step],profile);world_cache[slot][step]=nw
            old_world=worlds(original[slot][step],profile)
            if any(not np.array_equal(nw[j][:3,3],old_world[j][:3,3])for j in(6,12)):
                raise ValueError('Six-script codec changed an original native wrist origin')
            maximum=direct=0.;worst=None
            for name,rec in records.items():
                for owner in sorted(set(rec['owners'])):
                    indices=np.flatnonzero(rec['owners']==owner);i=int(owner);p=rec['source_local'][indices];q=rec['packed_local'][indices]
                    errors=np.linalg.norm(transformed(p,sw[i])-transformed(q,nw[i]),axis=1)*size
                    k=int(errors.argmax())
                    if float(errors[k])>maximum:maximum=float(errors[k]);worst=dict(mesh=name,source_joint=i,vertex=int(indices[k]))
                    direct=max(direct,float(np.linalg.norm(transformed(q,sw[i])-transformed(q,nw[i]),axis=1).max())*size)
            feet={j:float(transformed(clouds[j],nw[j])[:,1].min()*size)-soles[j]for j in(19,24)}
            floor=min(float(transformed(p,nw[j])[:,1].min()*size)for j,p in clouds.items())-floor0
            passed=maximum<=2 and direct<=2 and min(feet.values())>=-2 and floor>=-2
            rows.append(dict(slot=slot,tick=step/4,source_TRS_mesh_proxy_error_default=maximum,direct_transform_proxy_error_default=direct,
                feet_delta_native=feet,floor_delta_native=floor,passed=bool(passed),worst=worst))
            if slot=='DASH'and step==10:
                actual=archive['observed_actual_source_meshes_native'];actual_error=0.
                for name,rec in records.items():
                    for owner in sorted(set(rec['owners'])):
                        ix=rec['owners']==owner;i=int(owner)
                        actual_error=max(actual_error,float(np.linalg.norm(np.asarray(actual[name])[ix]-transformed(rec['packed_local'][ix],nw[i]),axis=1).max())*size)
                observed=dict(slot=slot,tick=2.5,actual_archived_evaluated_mesh_error_default=actual_error,
                    source_TRS_proxy_error_default=maximum,no_new_source_pose_evaluation=True)
    joins=[];seam_error=None
    try:
        for step in range(64,69):joins.append(dict(role='DASH_to_RUN',tick=step/4,proof=physical_seam(profile,world_cache['DASH'][step],world_cache['RUN'][0],clouds,size)))
        joins.append(dict(role='RUN_to_BRAKE',tick=0,proof=physical_seam(profile,world_cache['RUN'][0],world_cache['RUN_BRAKE'][0],clouds,size)))
        for slot,ticks in(('DASH',(0,29)),('RUN_BRAKE',tuple(i/4 for i in range(80,121)))):
            old=decode_tracks((package/'animations'/f'{slot}.bin').read_bytes(),26)
            for tick in ticks:
                target=worlds(np.array([unpack_pose(old[j].sample(tick))for j in range(26)]),profile)
                joins.append(dict(role='protected_own_endpoint_or_tail',slot=slot,tick=tick,proof=physical_seam(profile,world_cache[slot][round(tick*4)],target,clouds,size)))
    except ValueError as error:seam_error=str(error)
    screen=all(r['passed']for r in rows)and len(rows)==319 and seam_error is None and len(joins)==49 and observed['actual_archived_evaluated_mesh_error_default']<=2
    if P.guard(package)['RAW']!=before or sha(args.archive)!=ARCHIVE_SHA or sha(args.witness)!=WITNESS_SHA:raise ValueError('Read-only input changed')
    for path,h in plan['helpers_RAW'].items():
        if sha(ROOT/path)!=h:raise ValueError('Consumed helper changed')
    result=dict(schema='subzero-six-rotation-source65-host-feasibility-v1',host_screen_passed=bool(screen),
        source65_saved_or_actual319mesh902hurt_native_visual_public_accepted=False,
        archive_sha256=ARCHIVE_SHA,witness_sha256=WITNESS_SHA,helpers_RAW=plan['helpers_RAW'],plan_sha256=sha(args.plan),
        current102_unchanged=True,RUN_preserved_sha256=RUN_SHA,packets=packet_rows,fit_rows=fit_rows,
        archived_original_controls=controls,native_wrist_origins_exact_to_original_four_arm=True,
        finite_interval_rows=len(fit_rows),finite_single_analytic_fits=sum(r['kind']=='one_analytic_two_rate_fit'for r in fit_rows),
        finite_constant_DASH_hold_intervals=sum(r['kind']=='exact_constant_native_hold'for r in fit_rows),
        source_TRS_proxy_rows=rows,observed_actual_mesh_control=observed,physical_seams=joins,physical_seam_refusal=seam_error,
        maximum_source_TRS_proxy_error_default=max(r['source_TRS_mesh_proxy_error_default']for r in rows),
        scope='319 sourceTRS/packed proxy rows; only archived DASH2.5 has actual evaluated mesh coordinates. Fresh sourceV3 actual319/902/seams/save/reopen remains required.')
    write(output/'feasibility.json',result)
    print(json.dumps(dict(host_screen_passed=bool(screen),rows=len(rows),fits=len(fit_rows),maximum_proxy=result['maximum_source_TRS_proxy_error_default'],observed_actual_control=observed,packets=packet_rows)))
    return 0 if screen else 1


if __name__=='__main__':raise SystemExit(main())
