"""Read-only R0/R9 exact raw-matrix rz feasibility; no candidate bytes.

Keeps every endpoint and other channel. The raw trace predicate yields three
linear strips in the two Hermite rates, within the existing unwrapped source
rz branch. Distinguishes continuous feasibility from native1/512 rate lattice.
"""
import argparse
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

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.mises import study_RUN_rate_pairs_v1 as S
from scripts.mises.ground_study_data_v1 import verify_author,baseline,STUDY,need,sha,read
from scripts.mises.ground_study_scene_v1 import GroundScene,assets,actions

LIMIT = .00401
ACTUAL_STUDY = 'fd94de29b2aebc42bccdc8c0b6c4cf0f97ac4421a2e0523e809de25e18649ea8'


def clip_polygon(polygon, normal, bound):
    """Float64 half-plane intersection; no widened raw-metric threshold."""
    if not polygon:
        return []
    result = []
    for first, second in zip(polygon,polygon[1:]+polygon[:1]):
        x, y = float(np.dot(normal,first)-bound), float(np.dot(normal,second)-bound)
        if x <= 0:
            result.append(first)
        if (x <= 0) != (y <= 0):
            need(x != y,'A crossing half-plane edge has zero denominator')
            result.append(first+(second-first)*(x/(x-y)))
    return result


def trace_window(raw, fixed_pose, desired_rz):
    def trace_at(rz):
        pose = fixed_pose.copy(); pose[2] = rz
        return float(np.trace(raw.T@S.matrix(pose)[:3,:3]))
    z0, zpi, zhalf = trace_at(0.),trace_at(math.pi),trace_at(math.pi/2)
    constant = (z0+zpi)/2; a = (z0-zpi)/2; b = zhalf-constant
    radius = math.hypot(a,b); phase = math.atan2(b,a)
    phase += math.tau*round((desired_rz-phase)/math.tau)
    threshold = 1+2*math.cos(LIMIT)
    errors = [abs(trace_at(z)-(constant+a*math.cos(z)+b*math.sin(z)))
              for z in (float(fixed_pose[2]),float(desired_rz),math.pi/3)]
    need(max(errors) <= 2e-14,'Exact fixed RX/RY/scale trace is not the expected sine/cosine family')
    possible = constant+radius >= threshold
    width = math.acos(max(-1.,min(1.,(threshold-constant)/radius))) if possible and radius else None
    return dict(cosine_coefficient=a,sine_coefficient=b,constant=constant,
        threshold=threshold,maximum_trace=constant+radius,
        best_possible_raw_angle_with_free_rz=math.acos(max(-1.,min(1.,(constant+radius-1)/2))),
        same_source_unwrapped_branch_center=phase,additional_2pi_turns=0,
        lower_rz=phase-width if width is not None else None,
        upper_rz=phase+width if width is not None else None,
        fixed_other_channels_individually_feasible=possible,
        trace_formula_component_reconstruction_error=max(errors))


def analyse_case(event, old_values, desired, raw, previous):
    endpoints = np.asarray((event['start_value_words'],event['end_value_words']))
    t = np.asarray((.25,.5,.75)); h = np.column_stack((t**3-2*t**2+t,t**3-t**2))/512
    fixed = (2*t**3-3*t**2+1)*endpoints[0,2]/512+(-2*t**3+3*t**2)*endpoints[1,2]/512
    windows = [trace_window(raw[i+1][:3,:3],old_values[i+1],desired[i+1,2]) for i in range(3)]
    def score(words):
        angles = []
        for n in range(5):
            pose = old_values[n].copy()
            pose[2] = S.hermite(endpoints[0,2]/512,endpoints[1,2]/512,words[0]/512,words[1]/512,n/4)
            angles.append(S.D.angle(raw[n][:3,:3],S.matrix(pose)[:3,:3])['angle_radians'])
        return angles
    original = [event['start_rate_words'][2],event['end_rate_words'][2]]
    original_scores = score(original)
    need(np.array_equal(np.asarray(original_scores),np.asarray(previous['original_control_all5'])),
         'All five original raw scores must reproduce exactly before strip analysis')
    chosen = previous['chosen_by_maximum_raw_rotation_then_lexicographic_rate_words']
    need(np.array_equal(np.asarray(score(chosen['rate_words'])),np.asarray(chosen['all5_raw_rotations'])),
         'Actual negative integer-grid scores must reproduce exactly')
    polygon = [np.array((-32768.,-32768.)),np.array((32767.,-32768.)),
               np.array((32767.,32767.)),np.array((-32768.,32767.))]
    constraints = []
    for n,window in enumerate(windows):
        if not window['fixed_other_channels_individually_feasible']:
            polygon = []; break
        lower,upper = window['lower_rz']-fixed[n],window['upper_rz']-fixed[n]
        constraints.append(dict(quarter=float(t[n]),rate_word_coefficients=h[n].tolist(),
                                lower=lower,upper=upper,fixed_endpoint_rz=float(fixed[n])))
        polygon = clip_polygon(polygon,h[n],upper)
        polygon = clip_polygon(polygon,-h[n],-lower)
    real_vertices = [p.tolist() for p in polygon]
    vertices_checked = [dict(rate_words=p.tolist(),all5_raw_rotation=score(p)) for p in polygon]
    feasible_lattice = []; lattice_points_examined = 0
    if polygon:
        first = max(-32768,math.ceil(min(p[0] for p in polygon)))
        last = min(32767,math.floor(max(p[0] for p in polygon)))
        for w0 in range(first,last+1):
            lower,upper = -32768.,32767.
            for strip in constraints:
                a,b = strip['rate_word_coefficients']; need(b != 0,'Quarter strip requires both actual rates')
                lo=(strip['lower']-a*w0)/b; hi=(strip['upper']-a*w0)/b
                lower=max(lower,min(lo,hi));upper=min(upper,max(lo,hi))
            for w1 in range(max(-32768,math.ceil(lower)),min(32767,math.floor(upper))+1):
                lattice_points_examined += 1
                need(lattice_points_examined <= 1000000,'Bounded strip-lattice diagnostic exceeded explicit finite work domain')
                angles=score((w0,w1))
                if max(angles) <= LIMIT:
                    feasible_lattice.append(dict(rate_words=[w0,w1],all5_raw_rotation=angles,maximum=max(angles)))
    analytic = [r*512 for r in previous['analytic_three_quarter_Chebyshev']['rates']]
    if not all(w['fixed_other_channels_individually_feasible'] for w in windows):
        cause = 'fixed_RX_RY_scale_raw_matrix_residual_alone_excludes_at_least_one_quarter'
    elif not polygon:
        cause = 'three_exact_raw_predicate_strips_have_no_continuous_two_rate_intersection_in_same_source_branch'
    elif not feasible_lattice:
        cause = 'continuous_same_branch_feasible_but_no_native_1_over_512_rate_lattice_pair_passes'
    else:
        cause = 'raw_trace_feasible_lattice_pair_exists_outside_scalar_objective_choice_no_packet_authorized'
    return dict(raw_source_local_matrices=[r.tolist() for r in raw],actual_all5_source_TRS=desired.tolist(),
        original_all5_native_values=old_values.tolist(),event=event,quarter_allowed_rz_windows=windows,
        continuous_rate_word_box=[-32768,32767],linear_strip_constraints=constraints,
        continuous_intersection_nonempty=bool(polygon),continuous_polygon_vertices=real_vertices,
        continuous_vertex_actual_predicate_checks=vertices_checked,lattice_pairs_examined=lattice_points_examined,
        native_1_over_512_feasible_lattice_pairs=feasible_lattice,
        scalar_Chebyshev_unquantized_rate_words=analytic,
        scalar_Chebyshev_unquantized_actual_raw_angles=score(analytic),
        original_control_raw_angles=original_scores,
        actual25_grid_best=chosen,actual25_grid_best_offset_from_center=[a-b for a,b in zip(chosen['rate_words'],previous['integer_center_words'])],
        measured_distinction=cause,scope='same unwrapped source-rz branch only; no extra2pi turns, candidate or global impossibility claim')


def measure(ready):
    for group in ('helper_sha256','actual_input_RAW_sha256'):
        for name,h in ready[group].items(): need(sha(ROOT/name)==h,'Frozen exact-strip input changed: '+name)
    actual=ready['actual_RUN_strip_subjects']; item=actual['rate_study']; parent=read(ROOT/item['path'])
    need(item['sha256']==ACTUAL_STUDY and sha(ROOT/item['path'])==ACTUAL_STUDY and parent['measurements_completed']
         and not parent['all4_local_cases_feasible'] and 'candidate_path' not in parent,'Actual failed four-case family, no candidate')
    review=read(ROOT/actual['root_review']['path'])
    need(sha(ROOT/actual['root_review']['path'])==actual['root_review']['sha256']
         and review['actual_RUN_rate_pair_study_sha256']==ACTUAL_STUDY
         and review['accepted_for_R0_R9_exact_raw_rotation_strip_diagnosis_only']
         and review['raw_local_rotation_cap']==LIMIT and review['no_candidate_or_full81_authorized'],
         'Actual root restricts this to two exact raw-matrix strip measurements')
    source=ready['actual_RUN_subjects']; study=ROOT/source['study_dir'];author=verify_author(study,source['source_sha256'],source['author_sha256'])
    bpy.ops.wm.open_mainfile(filepath=author['candidate'],load_ui=False);subject=GroundScene()
    need(len(bpy.data.actions)==32 and assets()==author['preserved_assets']
         and all(actions()[n]==v for n,v in author['preserved25_actions'].items()),'Exact original source32/old25 assets')
    action=subject.select(STUDY['RUN']['action']);linear_bytes,report=S.export_action(subject.profile,subject.rig,action,loop=True)
    need(S.hashlib.sha256(linear_bytes).hexdigest()==author['clips']['RUN']['report']['sha256'] and report['duration_ticks']==20,
         'Exact unchanged original integer-reference recipe')
    linear=S.decode_tracks(linear_bytes,26);subject.select(action.name)
    path=study/'animations/RUN.bin';data=path.read_bytes();need(sha(path)==source['packet_sha256'],'Original RUN bytes unchanged')
    scripts,links=S.FT.pointer_array(data,0);old=S.parsed_values(data,scripts)
    need(S.rebuild(data,scripts,{})==data,'Typed original serializer must reproduce the original complete packet')
    samples={q:subject.sample(q/4,linear) for q in sorted({q for at in (0,9) for q in range(4*at,4*at+5)})}
    joint=subject.profile['joints'][22];need(joint['name']=='shin.R' and joint['engine_id']==26,'Actual right-shin identity')
    cases=[]
    for at in (0,9):
        desired=np.asarray([samples[q][0][22] for q in range(4*at,4*at+5)])
        previous=next(c for c in parent['cases'] if c['body']==22 and c['interval']==at)
        need(np.array_equal(desired,np.asarray(previous['actual_source_all5_TRS'])),'Saved actual source-quarter TRS reproducibility')
        raw=[]
        for q in range(4*at,4*at+5):
            true=samples[q][2];raw.append(np.linalg.inv(true[joint['parent']])@true[22])
        event=S.D.native_interval(data,scripts[22],at)
        cases.append(dict(body=22,game_joint=26,interval=at,**analyse_case(event,old[4*at:4*at+5,22],desired,raw,previous)))
    need(assets()==author['preserved_assets'] and all(actions()[n]==v for n,v in author['preserved25_actions'].items())
         and sha(author['candidate'])==source['source_sha256'] and baseline()[0]==author['protected41_RAW'],
         'Read-only witness changed source/current27/staged41/old25 assets')
    return dict(schema='mises-RUN-R0-R9-exact-raw-rz-strip-diagnosis-v1',measurements_completed=True,
        actual_rate_pair_study_sha256=ACTUAL_STUDY,source_sha256=source['source_sha256'],old_packet_sha256=sha(path),
        original_raw_rotation_cap=LIMIT,cases=cases,source_quarters=10,changed_source_or_packet_bytes=0,
        all_original_endpoints_other_channels_and_20tick_clock_preserved=True,
        candidate_full81_native_or_visual_positive=None)


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole heavy lease required')
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--readiness',type=Path,required=True)
    parser.add_argument('--readiness-sha256',required=True);parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);need(sha(args.readiness)==args.readiness_sha256,'Exact source freeze')
    out=args.output_dir.resolve();need(not out.exists(),'Fresh external diagnostic output');out.mkdir(parents=True)
    start=time.monotonic();report=dict(schema='mises-RUN-R0-R9-exact-raw-rz-strip-diagnosis-v1',measurements_completed=False)
    try: report=measure(read(args.readiness));report['helper_sha256']=sha(__file__)
    except BaseException: report['exception']=traceback.format_exc();raise
    finally:
        report['elapsed_seconds']=time.monotonic()-start
        (out/'RUN-rz-strips.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')


if __name__=='__main__':
    main()
