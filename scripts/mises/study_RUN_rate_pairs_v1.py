"""Bounded RUN-only rz rate-pair study; original endpoints/source unchanged.

Four named joint/interval cases, analytic three-quarter Chebyshev rates then a
fixed25 integer-neighbor grid. No shared recipe, source or raw-BIN patch.
"""
import argparse
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import struct
import sys
import time
import traceback

import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import figatree as FT
from scripts.mises import diagnose_run_local_rotation_v1 as D
from scripts.mises.ground_study_data_v1 import verify_author,baseline,STUDY,need,sha,read
from scripts.mises.ground_study_scene_v1 import GroundScene,assets,actions
from scripts.mises.cubic_interval import fit_rates,encode_interval,hermite,BITS
from scripts.mises.audit_packed_motion import matrix
from scripts.blitz_humanoid.animation import decode_tracks,serialize_tracks,_command
from scripts.blitz_humanoid.export_animation import export_action
from scripts.godzilla.motion_samples import sample16

CASES=((22,0),(22,9),(17,10),(17,19))
LIMIT=.00401


def chebyshev_rates(desired,endpoints):
    t=np.asarray((.25,.5,.75));a=np.column_stack((t**3-2*t**2+t,t**3-t**2))
    fixed=(2*t**3-3*t**2+1)*endpoints[0]+(-2*t**3+3*t**2)*endpoints[1]
    y=desired-fixed;solutions=[]
    for signs in itertools.product((-1.,1.),repeat=3):
        system=np.column_stack((a,-np.asarray(signs)))
        if abs(float(np.linalg.det(system)))<=1e-12:continue
        rates=np.linalg.solve(system,y)
        if rates[2]<0:continue
        error=float(np.abs(a@rates[:2]-y).max())
        if abs(error-rates[2])<=1e-12:solutions.append((error,float(rates[0]),float(rates[1]),list(signs)))
    need(bool(solutions),'Finite analytic three-quarter two-rate system has no supported active-set solution')
    chosen=min(solutions,key=lambda row:(row[0],row[1],row[2],row[3]))
    return np.asarray(chosen[1:3]),dict(maximum_scalar_error=chosen[0],rates=chosen[1:3],active_signs=chosen[3],finite_active_sets=len(solutions))


def parsed_values(data,scripts):
    result=np.empty((81,26,9))
    for body,start in enumerate(scripts):
        info={};rows,end=sample16(data,start,81,info=info,step=.25)
        need(end==80 and info.get('looped'),'Actual20tick native LOOP remains mandatory')
        result[:,body]=[[row[bit]for bit in BITS]for row in rows]
    return result


def rebuild(data,scripts,overrides):
    tracks={}
    for body,start in enumerate(scripts):
        parts=[]
        for interval in range(20):
            row=D.native_interval(data,start,interval)
            endpoints=np.asarray((row['start_value_words'],row['end_value_words']))
            rates=np.asarray((row['start_rate_words'],row['end_rate_words']))
            if (body,interval)in overrides:rates[:,2]=overrides[(body,interval)]
            block=encode_interval(endpoints,rates)
            if not parts:parts.append(block[:20])
            parts.append(block[20:80])
        payload=b''.join(parts);displacement=-(len(payload)+2)
        need(-32768<=displacement<0,'Original signed16 loop relocation remains bounded')
        payload+=_command(13)+struct.pack('>h',displacement);tracks[body]=payload+bytes(-len(payload)%4)
    return serialize_tracks(tracks,26)


def measure(ready,out):
    for group in('helper_sha256','actual_input_RAW_sha256'):
        for path,h in ready[group].items():need(sha(ROOT/path)==h,'Frozen rate-study input changed: '+path)
    actual=ready['actual_RUN_rate_subjects'];witness=read(ROOT/actual['diagnosis']['path']);review=read(ROOT/actual['root_review']['path'])
    need(sha(ROOT/actual['diagnosis']['path'])==actual['diagnosis']['sha256']and
         sha(ROOT/actual['root_review']['path'])==actual['root_review']['sha256']and
         witness['measurement_completed']and witness['all_actual_failed_metrics_reproduced']and
         witness['exact_rate_reproduction_cases']==witness['actual_joint_event_cases']==104,
         'Actual104-case matrix/rate witness required')
    need(review['actual_RUN_local_diagnosis_sha256']==actual['diagnosis']['sha256']and
         review['accepted_for_bounded_RUN_rz_rate_pair_study_only'],'Actual root permits only this four-case rate study')
    study=ROOT/ready['actual_RUN_subjects']['study_dir'];source=ready['actual_RUN_subjects']
    author=verify_author(study,source['source_sha256'],source['author_sha256'])
    bpy.ops.wm.open_mainfile(filepath=author['candidate'],load_ui=False);subject=GroundScene()
    need(len(bpy.data.actions)==32 and assets()==author['preserved_assets']and
         all(actions()[name]==value for name,value in author['preserved25_actions'].items()),'Exact old assets/25 plus source32')
    action=subject.select(STUDY['RUN']['action']);linear_bytes,report=export_action(subject.profile,subject.rig,action,loop=True)
    need(hashlib.sha256(linear_bytes).hexdigest()==author['clips']['RUN']['report']['sha256']and report['duration_ticks']==20,
         'Original integer reference reproduces without source edits')
    linear=decode_tracks(linear_bytes,26);subject.select(action.name)
    path=study/'animations/RUN.bin';data=path.read_bytes();need(sha(path)==source['packet_sha256'],'Original RUN bytes immutable')
    scripts,links=FT.pointer_array(data,0);need(len(scripts)==26 and all(p is not None for p in scripts),'Actual complete26 source/compat programs')
    old=parsed_values(data,scripts);need(rebuild(data,scripts,{})==data,'Typed existing serializer must reproduce complete31928B control RAW')
    samples={}
    for quarter in sorted({q for _,interval in CASES for q in range(interval*4,interval*4+5)}):samples[quarter]=subject.sample(quarter/4,linear)
    results=[];overrides={};all_feasible=True
    for body,interval in CASES:
        joint=subject.profile['joints'][body];need(joint['name']==('shin.R'if body==22 else'shin.L')and joint['engine_id']==body+4,
             'Exact measured own shin/game-joint mapping')
        event=D.native_interval(data,scripts[body],interval);endpoints=np.asarray((event['start_value_words'],event['end_value_words']))
        desired=np.asarray([samples[q][0][body]for q in range(interval*4,interval*4+5)])
        need(np.array_equal(fit_rates(desired,endpoints)[0],event['start_rate_words'])and
             np.array_equal(fit_rates(desired,endpoints)[1],event['end_rate_words']),'Current least-squares integer rates must reproduce')
        source_local=[]
        for q in range(interval*4,interval*4+5):
            true=samples[q][2];parent=joint['parent'];source_local.append(true[body]if parent is None else np.linalg.inv(true[parent])@true[body])
        def score(pair):
            rows=[]
            for n,q in enumerate(range(interval*4,interval*4+5)):
                pose=old[q,body].copy();pose[2]=hermite(endpoints[0,2]/512.,endpoints[1,2]/512.,pair[0]/512.,pair[1]/512.,n/4)
                raw=D.angle(source_local[n][:3,:3],matrix(pose)[:3,:3])['angle_radians'];rows.append(raw)
            return max(rows),rows
        control_pair=(event['start_rate_words'][2],event['end_rate_words'][2]);control_max,control_rows=score(control_pair)
        actual_row=next(row for row in witness['actual_measured_failed_rows']if row['tick']==interval+.5)
        need(actual_row['worst_joint_index']==body and abs(control_rows[2]-actual_row['repeated_raw_metric'])<=1e-10,
             'Actual least-squares failed-half control must reproduce unchanged raw metric')
        continuous,analytic=chebyshev_rates(desired[1:4,2],endpoints[:,2]/512.)
        center=np.rint(continuous*512).astype(int);grid=[]
        for x,y in itertools.product(range(-2,3),repeat=2):
            pair=(int(center[0]+x),int(center[1]+y))
            if not all(-32768<=r<=32767 for r in pair):continue
            maximum,angles=score(pair);grid.append(dict(rate_words=list(pair),maximum_raw_rotation=maximum,all5_raw_rotations=angles))
        need(len(grid)==25,'Complete fixed25 neighbor grid; no clamp or case trimming')
        chosen=min(grid,key=lambda row:(row['maximum_raw_rotation'],row['rate_words'][0],row['rate_words'][1]))
        feasible=chosen['maximum_raw_rotation']<=LIMIT;all_feasible=all_feasible and feasible
        overrides[(body,interval)]=chosen['rate_words']
        results.append(dict(body=body,game_joint=joint['engine_id'],name=joint['name'],interval=interval,channel='rz',
                            original_event=event,original_control_maximum=control_max,original_control_all5=control_rows,
                            actual_source_all5_TRS=desired.tolist(),analytic_three_quarter_Chebyshev=analytic,
                            integer_center_words=center.tolist(),integer_neighbor_radius=2,all25_candidates=grid,
                            chosen_by_maximum_raw_rotation_then_lexicographic_rate_words=chosen,local_rotation_feasible=feasible))
    output=dict(schema='mises-RUN-four-rz-rate-pair-study-v1',measurements_completed=True,all4_local_cases_feasible=all_feasible,
                cases=results,raw_local_rotation_cap=LIMIT,source_sha256=source['source_sha256'],
                old_packet_sha256=sha(path),actual_diagnosis_sha256=actual['diagnosis']['sha256'],
                analytic_method_has_no_source_angle_endpoint_or_shared_recipe_change=True,
                actual_full81_geometry_hurt_joins_native_or_visual_pass=None,source_Main_profile_or_old_packet_written=False)
    if all_feasible:
        candidate=rebuild(data,scripts,overrides);array,newlinks=FT.pointer_array(candidate,0);values=parsed_values(candidate,array)
        need(len(candidate)==len(data)and array==scripts and newlinks==links,'Exact File length/header/relocations remain unchanged')
        need(np.array_equal(values[::4],old[::4]),'ALL21x26x9 integer endpoint values remain exact')
        allowed=set()
        for body,interval in CASES:
            event=D.native_interval(data,scripts[body],interval)
            for offset in(event['RATE_offset']+2+2*2,event['CUB_BLOCK_offset']+4+4*2+2):allowed.update((offset,offset+1))
        differences=[i for i,(a,b)in enumerate(zip(data,candidate))if a!=b]
        need(bool(differences)and set(differences)<=allowed,'Only exact four rz start/end rate fields may change')
        saved=out/'RUN-rate-candidate.bin';saved.write_bytes(candidate)
        output.update(candidate_path=str(saved),candidate_sha256=sha(saved),candidate_bytes=len(candidate),
                      all_integer_endpoint_words_exact=True,changed_byte_offsets=differences,allowed_byte_offsets=sorted(allowed),
                      all_other_channel_event_pointer_clock_and_padding_bytes_exact=True)
    need(assets()==author['preserved_assets']and all(actions()[name]==value for name,value in author['preserved25_actions'].items())and
         sha(author['candidate'])==source['source_sha256']and baseline()[0]==author['protected41_RAW'],
         'Study changed original source32/old25/assets/current27/staged41')
    return output


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole lease only')
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--readiness',type=Path,required=True)
    parser.add_argument('--readiness-sha256',required=True);parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);need(sha(args.readiness)==args.readiness_sha256,'Exact readonly readiness')
    out=args.output_dir.resolve();need(not out.exists(),'Fresh external rate-study output required');out.mkdir(parents=True)
    started=time.monotonic();report=dict(schema='mises-RUN-four-rz-rate-pair-study-v1',measurements_completed=False)
    try:report=measure(read(args.readiness),out);report['helper_sha256']=sha(__file__)
    except BaseException:report['exception']=traceback.format_exc();raise
    finally:
        report['elapsed_seconds']=time.monotonic()-started
        (out/'RUN-rate-pair-study.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')


if __name__=='__main__':main()
