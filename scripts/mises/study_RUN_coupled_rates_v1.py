"""Measurement-only R0/R9 coupled RY/RZ rate feasibility; no candidate bytes."""
import argparse
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import sys
import time
import traceback
import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.mises import diagnose_RUN_rz_strips_v1 as T
S=T.S
from scripts.mises.ground_study_data_v1 import verify_author,baseline,STUDY,need,sha,read
from scripts.mises.ground_study_scene_v1 import GroundScene,assets,actions

LIMIT=.00401
STRIPS_SHA='ae0108b9e72d7260fcd0bbd596a78d9235fac5f6508a5bb10eb30884ecebb481'
PAIR_SHA='fd94de29b2aebc42bccdc8c0b6c4cf0f97ac4421a2e0523e809de25e18649ea8'
CASES=(0,9)
NEIGHBORS={0:(5,79,80),9:(35,41)}


def rate_dependencies(data,scripts):
    """Actual full RATE-all reset before every CUB; no assumed shared tangent."""
    need(len(scripts)==26 and all(v is not None for v in scripts),'Actual complete26 program pointers')
    start=scripts[22];end=start+20+20*60+4
    need(all(body==22 or not(pointer<end and start<pointer+20+20*60+4)
             for body,pointer in enumerate(scripts)),
         'Right-shin program overlaps another body: expand source dependency diagnosis before rate search')
    events=[S.D.native_interval(data,scripts[22],i)for i in range(20)]
    cells={}
    for event in events:
        for channel in range(9):
            for endpoint,offset in (('start',event['RATE_offset']+2+2*channel),
                                    ('end',event['CUB_BLOCK_offset']+4+4*channel+2)):
                need(offset not in cells,'Unexpected physical RATE-word alias requires a new dependency diagnosis')
                cells[offset]=dict(interval=event['interval'],channel=channel,endpoint=endpoint)
    rows=[]
    for interval in CASES:
        event=events[interval];following=events[(interval+1)%20]
        for channel in (1,2):
            start=event['RATE_offset']+2+2*channel;end=event['CUB_BLOCK_offset']+4+4*channel+2
            reset=following['RATE_offset']+2+2*channel
            need(start!=end and end!=reset and cells[start]['interval']==cells[end]['interval']==interval,
                 'A shared native rate word must expand the measured quarter domain')
            # native_interval proves FLAGS-all and one-tick CUB for each event.
            # RATE overwrites rt; CUB copies rt to rb and supplies its new rt.
            # Next RATE-all overwrites that target before the following CUB.
            rows.append(dict(interval=interval,channel=('rx','ry','rz')[channel],
                start_rate_halfword_offset=start,end_rate_halfword_offset=end,
                next_explicit_RATE_all_reset_halfword_offset=reset,
                distinct_physical_halfword_owners=[cells[start],cells[end]],
                value_dependent_quarters=[4*interval+1,4*interval+2,4*interval+3],
                adjacent_value_quarters_affected=[],integer_Hermite_rate_coefficients_zero=True,
                right_shin_program_byte_range_disjoint_from_other25_bodies=True,
                loop_STEP_and_RATE_all_reset_before_next_period=interval==0))
    return events,rows


def conditional_rz_domain(event,poses,desired,raw):
    t=np.asarray((.25,.5,.75));endpoints=np.asarray((event['start_value_words'],event['end_value_words']))
    h=np.column_stack((t**3-2*t**2+t,t**3-t**2))/512
    fixed=(2*t**3-3*t**2+1)*endpoints[0,2]/512+(-2*t**3+3*t**2)*endpoints[1,2]/512
    windows=[T.trace_window(raw[n+1][:3,:3],poses[n+1],desired[n+1,2])for n in range(3)]
    polygon=[np.array((-32768.,-32768.)),np.array((32767.,-32768.)),
             np.array((32767.,32767.)),np.array((-32768.,32767.))]
    constraints=[]
    for n,window in enumerate(windows):
        if not window['fixed_other_channels_individually_feasible']:
            polygon=[];break
        lower,upper=window['lower_rz']-fixed[n],window['upper_rz']-fixed[n]
        constraints.append(dict(quarter=float(t[n]),a=h[n].tolist(),lower=lower,upper=upper))
        polygon=T.clip_polygon(polygon,h[n],upper)
        polygon=T.clip_polygon(polygon,-h[n],-lower)
    pairs=[];complete=True;at_least=0
    if polygon:
        first=max(-32768,math.ceil(min(v[0]for v in polygon)))
        last=min(32767,math.floor(max(v[0]for v in polygon)))
        for w0 in range(first,last+1):
            lower,upper=-32768.,32767.
            for strip in constraints:
                a,b=strip['a'];need(b!=0,'Actual quarter requires both Hermite rates')
                lo=(strip['lower']-a*w0)/b;hi=(strip['upper']-a*w0)/b
                lower=max(lower,min(lo,hi));upper=min(upper,max(lo,hi))
            begin=max(-32768,math.ceil(lower));end=min(32767,math.floor(upper))
            for w1 in range(begin,end+1):
                at_least+=1
                if len(pairs)==81:
                    complete=False;break
                pairs.append((w0,w1))
            if not complete:break
    return dict(windows=windows,linear_strips=constraints,continuous_polygon=[v.tolist()for v in polygon],
                continuous_intersection_nonempty=bool(polygon),RZ_pairs=pairs,
                RZ_lattice_domain_complete=complete,at_least_RZ_pair_count=at_least,
                cap=81,cap_exceeded_is_incomplete_not_infeasible=not complete)


def analyse(interval,event,old,desired,raw,previous,strip,samples,source_profile,dependencies,counter):
    control=T.analyse_case(event,old[4*interval:4*interval+5,22],desired,raw,previous)
    need(np.array_equal(control['original_control_raw_angles'],strip['original_control_raw_angles'])and
         control['actual25_grid_best']==strip['actual25_grid_best']and
         control['continuous_polygon_vertices']==strip['continuous_polygon_vertices'],
         'Exact original and actual fd94 scores/strip result must reproduce before coupled search')
    endpoints=np.asarray((event['start_value_words'],event['end_value_words']))
    rates,analytic=S.chebyshev_rates(desired[1:4,1],endpoints[:,1]/512.)
    center=np.rint(rates*512).astype(int)
    pairs=[(int(center[0]+x),int(center[1]+y))for x,y in itertools.product(range(-2,3),repeat=2)]
    need(len(pairs)==25 and all(-32768<=w<=32767 for pair in pairs for w in pair),
         'Exactly25 complete signed16 RY neighbors, never clamped or silently trimmed')
    neighbor_q=list(NEIGHBORS[interval]);results=[];feasible=[];joint=source_profile['joints'][22]
    original_neighbors=[]
    for q in neighbor_q:
        true=samples[q][2];matrix=np.linalg.inv(true[joint['parent']])@true[22]
        score=S.D.angle(matrix[:3,:3],S.matrix(old[q,22])[:3,:3])['angle_radians']
        original_neighbors.append(dict(quarter=q,tick=q/4,raw_rotation=score))
    for ry in pairs:
        poses=old[4*interval:4*interval+5,22].copy()
        for n in range(5):
            poses[n,1]=S.hermite(endpoints[0,1]/512,endpoints[1,1]/512,ry[0]/512,ry[1]/512,n/4)
        need(np.array_equal(poses[[0,4]],old[[4*interval,4*interval+4],22])and
             np.array_equal(poses[:,[0,2,3,4,5,6,7,8]],old[4*interval:4*interval+5,22][:,[0,2,3,4,5,6,7,8]]),
             'RY hypothesis changed endpoints/RX/RZ or any unrelated scalar')
        domain=conditional_rz_domain(event,poses,desired,raw);checks=[]
        for rz in domain['RZ_pairs']:
            counter[0]+=1;need(counter[0]<=4050,'At most4050 exact coupled candidates across R0/R9')
            candidate=poses.copy()
            for n in range(5):
                candidate[n,2]=S.hermite(endpoints[0,2]/512,endpoints[1,2]/512,rz[0]/512,rz[1]/512,n/4)
            need(np.array_equal(candidate[[0,4]],old[[4*interval,4*interval+4],22])and
                 np.array_equal(candidate[:,[0,3,4,5,6,7,8]],old[4*interval:4*interval+5,22][:,[0,3,4,5,6,7,8]]),
                 'Coupled hypothesis changed an endpoint, RX or an unrelated field')
            scores=[S.D.angle(raw[n][:3,:3],S.matrix(candidate[n])[:3,:3])['angle_radians']for n in range(5)]
            # These adjacent values are invariant by the actual reset/physical-
            # word ledger; compare them under their own saved raw source matrix.
            neighbors=[dict(row,unchanged_by_actual_RATE_reset_and_zero_outside_interval_dependency=True)
                       for row in original_neighbors]
            maximum=max(scores+[row['raw_rotation']for row in neighbors])
            row=dict(RY_rate_words=list(ry),RZ_rate_words=list(rz),all5_raw_rotations=scores,
                     neighbor_rows=neighbors,maximum_raw_rotation=maximum,passes_exact_raw_cap=maximum<=LIMIT)
            checks.append(row)
            if row['passes_exact_raw_cap']:feasible.append(row)
        results.append(dict(RY_rate_words=list(ry),conditional_RZ=domain,exact_candidates=checks,
                            complete_conditional_domain=domain['RZ_lattice_domain_complete']))
    complete=all(row['complete_conditional_domain']for row in results)
    if feasible:cause='feasible_exact_raw_candidate_in_measurement_only_no_packet_authorized'
    elif not complete:cause='incomplete_unproved_because_conditional_RZ_domain_exceeds81'
    else:cause='no_feasible_candidate_in_declared25_RY_pair_conditioned_RZ_family_only'
    return dict(body=22,game_joint=26,interval=interval,original_event=event,
        original_and_fd94_scores_reproduced_exact=True,original_control_raw_angles=control['original_control_raw_angles'],
        actual_fd94_best=control['actual25_grid_best'],RY_analytic_three_quarter_minimax=analytic,
        RY_rounded_center_words=center.tolist(),RY_neighbor_radius=2,RY_pairs=25,
        actual_RATE_word_dependency=[row for row in dependencies if row['interval']==interval],
        neighboring_control_rows=original_neighbors,all_conditional_measurements=results,
        bounded_family_complete=complete,measured_feasible_pairs=feasible,
        chosen_by_maximum_then_lexicographic=None if not feasible else min(feasible,key=lambda row:(
            row['maximum_raw_rotation'],row['RY_rate_words'],row['RZ_rate_words'])),
        measured_distinction=cause,no_global_or_other_format_impossibility_claim=True)


def measure(ready):
    for group in ('helper_sha256','actual_input_RAW_sha256'):
        for name,h in ready[group].items():need(sha(ROOT/name)==h,'Frozen coupled-rate input changed: '+name)
    actual=ready['actual_coupled_subjects'];item=actual['strips'];root_item=actual['root']
    need(isinstance(root_item,dict)and sha(ROOT/item['path'])==item['sha256']==STRIPS_SHA and
         sha(ROOT/root_item['path'])==root_item['sha256'],'Actual completed strip/root literals required')
    strips,root=read(ROOT/item['path']),read(ROOT/root_item['path'])
    need(strips['measurements_completed']and strips['original_raw_rotation_cap']==LIMIT and
         strips['changed_source_or_packet_bytes']==0 and
         root['schema']=='mises-root-exact-RUN-strips-coupled-rate-review-v1'and
         root['actual_RUN_rz_strips_sha256']==STRIPS_SHA and
         root['accepted_for_bounded_R0_R9_RY_RZ_rate_measurement_only']and
         root['raw_local_rotation_cap']==LIMIT and not root['candidate_source_packet_full81_native_or_adoption_accepted'],
         'Root authorizes only this fixed-source bounded coupled-rate measurement')
    parent_item=ready['actual_RUN_strip_subjects']['rate_study'];parent=read(ROOT/parent_item['path'])
    need(sha(ROOT/parent_item['path'])==parent_item['sha256']==PAIR_SHA,'Original fd94 exact control')
    source=ready['actual_RUN_subjects'];study=ROOT/source['study_dir']
    author=verify_author(study,source['source_sha256'],source['author_sha256'])
    bpy.ops.wm.open_mainfile(filepath=author['candidate'],load_ui=False);subject=GroundScene()
    need(len(bpy.data.actions)==32 and assets()==author['preserved_assets']and
         all(actions()[n]==v for n,v in author['preserved25_actions'].items()),'Exact original source32/old25 assets')
    action=subject.select(STUDY['RUN']['action']);linear_bytes,report=S.export_action(subject.profile,subject.rig,action,loop=True)
    need(S.hashlib.sha256(linear_bytes).hexdigest()==author['clips']['RUN']['report']['sha256']and
         report['duration_ticks']==20,'Exact original integer reference, not new source/codec')
    linear=S.decode_tracks(linear_bytes,26);subject.select(action.name)
    path=study/'animations/RUN.bin';data=path.read_bytes();need(sha(path)==source['packet_sha256'],'Old RUN bytes immutable')
    scripts,links=S.FT.pointer_array(data,0);old=S.parsed_values(data,scripts)
    need(S.rebuild(data,scripts,{})==data,'Exact original31928B typed control reconstruction')
    events,dependencies=rate_dependencies(data,scripts)
    quarters=sorted({q for interval in CASES for q in[*range(4*interval,4*interval+5),*NEIGHBORS[interval]]})
    need(len(quarters)==15,'Ten original source quarters plus five explicit neighbor controls')
    samples={q:subject.sample(q/4,linear)for q in quarters}
    joint=subject.profile['joints'][22];need(joint['name']=='shin.R'and joint['engine_id']==26,'Actual own right shin')
    cases=[];counter=[0]
    for interval in CASES:
        desired=np.asarray([samples[q][0][22]for q in range(4*interval,4*interval+5)])
        previous=next(c for c in parent['cases']if c['body']==22 and c['interval']==interval)
        strip=next(c for c in strips['cases']if c['body']==22 and c['interval']==interval)
        need(np.array_equal(desired,np.asarray(previous['actual_source_all5_TRS'])),
             'Actual original Float32 source-quarter values reproduce')
        raw=[]
        for q in range(4*interval,4*interval+5):
            true=samples[q][2];raw.append(np.linalg.inv(true[joint['parent']])@true[22])
        cases.append(analyse(interval,events[interval],old,desired,raw,previous,strip,samples,
                             subject.profile,dependencies,counter))
    need(assets()==author['preserved_assets']and all(actions()[n]==v for n,v in author['preserved25_actions'].items())and
         sha(author['candidate'])==source['source_sha256']and baseline()[0]==author['protected41_RAW']and
         sha(path)==source['packet_sha256'],'Measurement changed source/current27/staged41 or old packet')
    for group in ('helper_sha256','actual_input_RAW_sha256'):
        for name,h in ready[group].items():need(sha(ROOT/name)==h,'Coupled measurement changed frozen input: '+name)
    return dict(schema='mises-RUN-R0-R9-coupled-RY-RZ-bounded-measurement-v1',measurements_completed=True,
        actual_exact_strips_sha256=STRIPS_SHA,actual_fd94_rate_study_sha256=PAIR_SHA,
        source_sha256=source['source_sha256'],original_packet_sha256=source['packet_sha256'],
        original_raw_rotation_cap=LIMIT,source_quarters=15,cases=cases,exact_coupled_candidates=counter[0],
        maximum_exact_candidates=4050,RZ_per_RY_domain_cap=81,domain_cap_never_infeasibility=True,
        original_RX_all_endpoint_value_words_all_unrelated_bytes_and20tick_clock_preserved=True,
        changed_source_or_packet_bytes=0,candidate_packet_or_source_geometry_full81_native_or_adoption_output=None,
        measurement_is_not_a_new_encoded_stream_or_shared_recipe=True)


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator sole existing lease required')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness',type=Path,required=True);parser.add_argument('--readiness-sha256',required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);need(sha(args.readiness)==args.readiness_sha256,'Exact current closure')
    out=args.output_dir.resolve();need(not out.exists()and ROOT/'artifacts'in out.parents,'Fresh numerical report only')
    out.mkdir(parents=True);started=time.monotonic();report=dict(measurements_completed=False)
    try:report=measure(read(args.readiness));report['helper_sha256']=sha(__file__)
    except BaseException:report['exception']=traceback.format_exc();raise
    finally:
        report['elapsed_seconds']=time.monotonic()-started
        (out/'RUN-coupled-rate-feasibility.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')


if __name__=='__main__':main()
