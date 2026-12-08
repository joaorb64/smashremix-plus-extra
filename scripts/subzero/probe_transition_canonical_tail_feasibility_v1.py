"""One host-only CUB prefix/canonical BRAKE20 LIN transport proposal.

Uses only authenticated unsaved source arrays and the actual six-rotation
screen. No source/fit change, Blender, native CPU, saved65 or public acceptance.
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
from scripts.subzero import probe_transition_six_rotation_feasibility_v1 as H
from scripts.subzero import transition_canonical_tail_cubic_v1 as T
from scripts.subzero import transition_six_rotation_cubic_v1 as S
from scripts.subzero import rotation_cubic_v1 as R
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose

SCREEN_SHA='21c5b4ff7bf9ccfe15b3949e7d8e11185e3460b6d4917eab243329e52abbba68'
DASH_SHA='5b05093cbc414f5abee824180ae229b283787d68ace483fe850f5ef09ad5a688'
BRAKE_SIX_SHA='6fd6612fe0983cf443272789f8e677b556b7babf843cef8eabbdcf2ff5cc48ed'
CANONICAL_BRAKE_SHA='ee960a1810b6a3ee6cc42046820a526dd2e5d60be841b210fd553d6c2ffa0a92'


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise ValueError('Root existing sole lease required')
    ap=argparse.ArgumentParser(description=__doc__)
    for name in('package','archive','witness','six-screen','plan','output-dir'):ap.add_argument('--'+name,type=Path,required=True)
    args=ap.parse_args();package=args.package.resolve();output=args.output_dir.resolve();prior=args.six_screen.resolve()
    if output.exists()or not output.is_relative_to((ROOT/'artifacts/subzero').resolve())or any(output.is_relative_to(p)or p.is_relative_to(output)for p in(package,prior)):
        raise ValueError('Fresh disjoint ignored host output required')
    if H.sha(args.archive)!=H.ARCHIVE_SHA or H.sha(args.witness)!=H.WITNESS_SHA or H.sha(prior/'feasibility.json')!=SCREEN_SHA:raise ValueError('Actual measured subjects required')
    plan=json.loads(args.plan.read_text());before=H.P.guard(package)['RAW']
    if(plan['schema']!='subzero-transition-canonical-tail-host-plan-v1'or plan['current102_RAW']!=before
            or plan['archive_sha256']!=H.ARCHIVE_SHA or plan['witness_sha256']!=H.WITNESS_SHA or plan['six_screen_sha256']!=SCREEN_SHA):
        raise ValueError('Exact current102/archived-source proposal required')
    for name,sha in plan['helpers_RAW'].items():
        if H.sha(ROOT/name)!=sha:raise ValueError('Consumed helper changed: '+name)
    old_screen=json.loads((prior/'feasibility.json').read_text())
    if old_screen['host_screen_passed']is not False or len(old_screen['source_TRS_proxy_rows'])!=319 or any(row['passed']is not True for row in old_screen['source_TRS_proxy_rows']):raise ValueError('Keep actual prior geometry-pass/seam-negative scope')
    archive=json.loads(args.archive.read_text());profile=json.loads((package/'profile.json').read_text())
    if profile!=archive['profile']or archive['saved_source65_scene_or_native_CPU_or_full319_geometry_accepted']is not False:raise ValueError('Unsaved actual source arrays only')
    source={slot:np.asarray(row['source_native_samples'],float)for slot,row in archive['slots'].items()}
    original={slot:np.asarray(row['actual_scalar_quarters'],float)for slot,row in archive['slots'].items()}
    controls={slot:H.archived_controls(slot,archive['slots'][slot],source[slot],original[slot])for slot in H.DURATIONS}
    canonical=(package/'animations/RUN_BRAKE.bin').read_bytes()
    if hashlib.sha256(canonical).hexdigest()!=CANONICAL_BRAKE_SHA:raise ValueError('Exact current canonical tail authority required')
    six={slot:(prior/f'{slot}-six-rotation-unqualified.bin').read_bytes()for slot in('DASH','RUN_BRAKE')}
    if hashlib.sha256(six['DASH']).hexdigest()!=DASH_SHA or hashlib.sha256(six['RUN_BRAKE']).hexdigest()!=BRAKE_SIX_SHA:raise ValueError('Actual one-proposal six packets required')
    refs={slot:bytes.fromhex(row['linear_reference_hex'])for slot,row in archive['slots'].items()}
    packets={'RUN':bytes.fromhex(archive['slots']['RUN']['packet_hex']),'DASH':six['DASH'],'RUN_BRAKE':T.packet(six['RUN_BRAKE'],refs['RUN_BRAKE'],canonical)}
    if hashlib.sha256(packets['RUN']).hexdigest()!=H.RUN_SHA:raise ValueError('Accepted RUN changed')
    samples={'RUN':R.sample(packets['RUN'],refs['RUN'],step=.25,cycles=2),
        'DASH':S.sample('DASH',packets['DASH'],refs['DASH'],step=.25,suffix=8),
        'RUN_BRAKE':T.sample(packets['RUN_BRAKE'],six['RUN_BRAKE'],refs['RUN_BRAKE'],canonical,step=.25,suffix=8)}
    if not np.array_equal(samples['RUN'],original['RUN']):raise ValueError('Accepted RUN replay changed')
    integer=T.sample(packets['RUN_BRAKE'],six['RUN_BRAKE'],refs['RUN_BRAKE'],canonical,step=1.,suffix=8)
    if not np.array_equal(samples['RUN_BRAKE'][::4],integer):raise ValueError('New mixed-grammar integer/quarter timing differs')
    grammar=T.validate(packets['RUN_BRAKE'],six['RUN_BRAKE'],refs['RUN_BRAKE'],canonical)
    output.mkdir(parents=True);packet_rows={}
    for slot in('DASH','RUN_BRAKE'):
        path=output/f'{slot}-canonical-tail-proposal.bin';path.write_bytes(packets[slot])
        packet_rows[slot]=dict(bytes=len(packets[slot]),sha256=H.sha(path),codec=S.CODEC if slot=='DASH'else T.CODEC,
            other20_RAW_exact=True,all_integer_source_writer_codes_preserved=slot=='DASH',
            authority='source writer/CUB whole clip'if slot=='DASH'else'source writer/CUB before20; canonical STEP/LIN at20..30+suffix')
    size=struct.unpack_from('>f',(package/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]
    records={name:{key:np.asarray(value)for key,value in row.items()}for name,row in archive['source_vertex_correspondence'].items()};clouds={}
    for rec in records.values():
        for owner in sorted(set(rec['owners'])):clouds.setdefault(int(owner),[]).append(rec['packed_local'][rec['owners']==owner])
    clouds={j:np.concatenate(parts)for j,parts in clouds.items()}
    idle=decode_tracks((package/'animations/IDLE.bin').read_bytes(),26)
    baseline=H.worlds(np.asarray([unpack_pose(idle[j].sample(0))for j in range(26)]),profile)
    soles={j:float(H.transformed(clouds[j],baseline[j])[:,1].min()*size)for j in(19,24)}
    floor0=min(float(H.transformed(points,baseline[j])[:,1].min()*size)for j,points in clouds.items())
    old_brake=decode_tracks(canonical,26);rows=[];world_cache={slot:{}for slot in H.DURATIONS};observed=None
    for slot,duration in H.DURATIONS.items():
        for step in range(4*duration+1):
            sw=H.worlds(source[slot][step],profile);nw=H.worlds(samples[slot][step],profile);world_cache[slot][step]=nw
            authority=original[slot][step]
            if slot=='RUN_BRAKE'and step>=80:authority=np.asarray([unpack_pose(old_brake[j].sample(step/4))for j in range(26)])
            aw=H.worlds(authority,profile)
            if any(not np.array_equal(nw[j][:3,3],aw[j][:3,3])for j in(6,12)):raise ValueError('Native wrist differs from its declared authority')
            wrist=max(float(np.linalg.norm(sw[j][:3,3]-nw[j][:3,3]))*size for j in(6,12))
            maximum=direct=0.;worst=None
            for name,rec in records.items():
                for owner in sorted(set(rec['owners'])):
                    ix=np.flatnonzero(rec['owners']==owner);j=int(owner);p=rec['source_local'][ix];q=rec['packed_local'][ix]
                    errors=np.linalg.norm(H.transformed(p,sw[j])-H.transformed(q,nw[j]),axis=1)*size;k=int(errors.argmax())
                    if float(errors[k])>maximum:maximum=float(errors[k]);worst=dict(mesh=name,source_joint=j,vertex=int(ix[k]))
                    direct=max(direct,float(np.linalg.norm(H.transformed(q,sw[j])-H.transformed(q,nw[j]),axis=1).max())*size)
            feet={j:float(H.transformed(clouds[j],nw[j])[:,1].min()*size)-soles[j]for j in(19,24)}
            floor=min(float(H.transformed(points,nw[j])[:,1].min()*size)for j,points in clouds.items())-floor0
            passed=maximum<=2 and direct<=2 and wrist<=2 and min(feet.values())>=-2 and floor>=-2
            rows.append(dict(slot=slot,tick=step/4,source_TRS_mesh_proxy_error_default=maximum,direct_transform_proxy_error_default=direct,
                source_TRS_wrist_origin_error_default=wrist,feet_delta_native=feet,floor_delta_native=floor,passed=bool(passed),worst=worst))
            if slot=='DASH'and step==10:
                error=0.
                for name,rec in records.items():
                    for owner in sorted(set(rec['owners'])):
                        ix=rec['owners']==owner;j=int(owner)
                        error=max(error,float(np.linalg.norm(np.asarray(archive['observed_actual_source_meshes_native'][name])[ix]-H.transformed(rec['packed_local'][ix],nw[j]),axis=1).max())*size)
                observed=dict(slot=slot,tick=2.5,actual_archived_evaluated_mesh_error_default=error,no_new_source_pose_evaluation=True)
    joins=[];seam_error=None
    try:
        for step in range(64,69):joins.append(dict(role='DASH_to_RUN',tick=step/4,proof=H.physical_seam(profile,world_cache['DASH'][step],world_cache['RUN'][0],clouds,size)))
        joins.append(dict(role='RUN_to_BRAKE',tick=0,proof=H.physical_seam(profile,world_cache['RUN'][0],world_cache['RUN_BRAKE'][0],clouds,size)))
        for slot,ticks in(('DASH',(0,29)),('RUN_BRAKE',tuple(i/4 for i in range(80,121)))):
            tracks=decode_tracks((package/'animations'/f'{slot}.bin').read_bytes(),26)
            for tick in ticks:
                target=H.worlds(np.asarray([unpack_pose(tracks[j].sample(tick))for j in range(26)]),profile)
                joins.append(dict(role='protected_own_endpoint_or_tail',slot=slot,tick=tick,proof=H.physical_seam(profile,world_cache[slot][round(tick*4)],target,clouds,size)))
    except ValueError as error:seam_error=str(error)
    passed=all(row['passed']for row in rows)and len(rows)==319 and seam_error is None and len(joins)==49 and observed['actual_archived_evaluated_mesh_error_default']<=2
    if(H.P.guard(package)['RAW']!=before or H.sha(args.archive)!=H.ARCHIVE_SHA or H.sha(args.witness)!=H.WITNESS_SHA
            or H.sha(prior/'feasibility.json')!=SCREEN_SHA):raise ValueError('Read-only subject changed')
    for name,sha in plan['helpers_RAW'].items():
        if H.sha(ROOT/name)!=sha:raise ValueError('Consumed helper changed')
    for slot,expected in(('DASH',DASH_SHA),('RUN_BRAKE',BRAKE_SIX_SHA)):
        if H.sha(prior/f'{slot}-six-rotation-unqualified.bin')!=expected:raise ValueError('Prior one-proposal bytes changed')
    result=dict(schema='subzero-canonical-tail-source65-host-feasibility-v1',host_screen_passed=bool(passed),
        saved_source65_actual319mesh902hurt_native_visual_public_accepted=False,source_arrays_unchanged_sha256=H.ARCHIVE_SHA,
        prior_six_screen_sha256=SCREEN_SHA,canonical_BRAKE_authority_sha256=CANONICAL_BRAKE_SHA,current102_unchanged=True,
        RUN_preserved_sha256=H.RUN_SHA,DASH_preserved_sha256=DASH_SHA,packets=packet_rows,declared_mixed_grammar=grammar,
        all26_BRAKE20_through30_plus8_suffix_quarters_exact_to_canonical=True,
        all26_BRAKE_before20_quarters_exact_to_six_proposal=True,original_all26_translation_scale_exact=True,
        all_source_writer_integer_codes_preserved_across_declared_chart_switch=False,
        fresh_rate_fits=0,reused_CUB_intervals=294,reused_analytic_intervals=288,reused_DASH_constant_hold_intervals=6,
        archived_original_controls=controls,source_TRS_proxy_rows=rows,observed_actual_mesh_control=observed,
        physical_seams=joins,physical_seam_refusal=seam_error,maximum_source_TRS_proxy_error_default=max(row['source_TRS_mesh_proxy_error_default']for row in rows),
        helpers_RAW=plan['helpers_RAW'],plan_sha256=H.sha(args.plan),
        scope='Host arrays/typed stream timing only; fresh sourceV3 actual319 mesh/902hurt/source-wrist/body/seams/save-reopen remains required.')
    H.write(output/'feasibility.json',result)
    print(json.dumps(dict(host_screen_passed=bool(passed),rows=len(rows),seams=len(joins),maximum_proxy=result['maximum_source_TRS_proxy_error_default'],packets=packet_rows,seam_refusal=seam_error)))
    return 0 if passed else 1


if __name__=='__main__':raise SystemExit(main())
