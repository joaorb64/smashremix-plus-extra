"""Four RUN local-codec counterexamples: original metric, matrices and events.

Root-only Blender diagnostic. No scene, packet, source Action or codec change;
normalized/polar comparisons are measurements, not replacements for the guard.
"""
import argparse
import hashlib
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

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
import figatree as FT
from scripts.mises.ground_study_data_v1 import verify_author, baseline, STUDY, need, sha, read
from scripts.mises.ground_study_scene_v1 import GroundScene, assets, actions
from scripts.mises.cubic_interval import BITS, FLAGS, fit_rates
from scripts.mises.audit_packed_motion import matrix
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.godzilla.motion_samples import sample16

TICKS = (.5, 9.5, 10.5, 19.5)
INTERVALS = (0, 9, 10, 19)


def angle(a, b):
    argument = float((np.trace(a.T @ b)-1)/2)
    return dict(unclipped_acos_argument=argument,
                angle_radians=math.acos(float(np.clip(argument, -1, 1))))


def rotation_measurement(value):
    block = np.asarray(value)
    u, singular, vt = np.linalg.svd(block.astype(np.float64))
    correction = np.eye(3); correction[2, 2] = np.linalg.det(u @ vt)
    polar = u @ correction @ vt
    lengths = np.linalg.norm(block, axis=0)
    need(bool((lengths > 0).all()), 'Actual invertible local basis required')
    return dict(dtype=str(block.dtype), matrix=block.tolist(),
                determinant=float(np.linalg.det(block)), column_lengths=lengths.tolist(),
                Gram_maximum=float(np.abs(block.T @ block-np.eye(3)).max()),
                singular_values=singular.tolist(), closest_proper_polar_rotation=polar.tolist(),
                normalized_columns=(block/lengths[None, :]).tolist()), polar


def native_interval(data, script, interval):
    start = script+20+60*interval
    need(FT.u16(data, script) == (10 << 11 | FLAGS << 1), 'Actual initial STEP-all grammar')
    need(FT.u16(data, start) == (6 << 11 | FLAGS << 1), 'Actual RATE-all event grammar')
    cubic = start+20
    need(FT.u16(data, cubic) == (4 << 11 | FLAGS << 1 | 1) and FT.u16(data, cubic+2) == 1,
         'Actual one-tick CUB_BLOCK-all grammar')
    first = struct.unpack_from('>9h', data, script+2) if interval == 0 else struct.unpack_from('>18h', data, start-40+4)[::2]
    pairs = np.asarray(struct.unpack_from('>18h', data, cubic+4)).reshape(9, 2)
    return dict(interval=interval, RATE_offset=start, CUB_BLOCK_offset=cubic,
                raw_RATE_CUB_hex=data[start:start+60].hex(), start_value_words=list(first),
                end_value_words=pairs[:, 0].tolist(), start_rate_words=list(struct.unpack_from('>9h', data, start+2)),
                end_rate_words=pairs[:, 1].tolist(), duration=1)


def nearby_curves(action, name, tick):
    result = []
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    if curve.data_path != f'pose.bones["{name}"].rotation_euler':
                        continue
                    keys = [k for k in curve.keyframe_points if abs(k.co.x-tick) <= 1.5]
                    result.append(dict(data_path=curve.data_path, array_index=curve.array_index,
                                       sampled_value=float(curve.evaluate(tick)),
                                       keys=[dict(co=list(k.co), interpolation=k.interpolation,
                                                  handle_left=list(k.handle_left), handle_right=list(k.handle_right)) for k in keys]))
    return result


def measure(ready):
    for key in ('helper_sha256', 'actual_input_RAW_sha256'):
        for path, expected in ready[key].items():
            need(sha(ROOT/path) == expected, 'Frozen diagnostic input changed: '+path)
    actual = ready['actual_RUN_subjects']
    audit = read(ROOT/actual['audit']['path'])
    need(sha(ROOT/actual['audit']['path']) == actual['audit']['sha256'] and
         audit['schema'] == 'mises-ground7-source-packed-quarter-v1' and audit['measurements_completed'] and
         not audit['pass_all'] and audit['slot'] == 'RUN' and audit['quarter_rows'] == 81 and
         [v['tick'] for v in audit['violations']] == list(TICKS), 'Actual completed four-row RUN negative required')
    study = ROOT/actual['study_dir']
    author = verify_author(study, actual['source_sha256'], actual['author_sha256'])
    bpy.ops.wm.open_mainfile(filepath=author['candidate'], load_ui=False)
    subject = GroundScene(); spec = STUDY['RUN']
    need(len(bpy.data.actions) == 32 and assets() == author['preserved_assets'] and
         all(actions()[name] == value for name, value in author['preserved25_actions'].items()),
         'Exact saved source32/old25/assets, not a reauthored pose')
    action = subject.select(spec['action'])
    linear_bytes, linear_report = export_action(subject.profile, subject.rig, action, loop=True)
    need(hashlib.sha256(linear_bytes).hexdigest() == author['clips']['RUN']['report']['sha256'] and
         linear_report['duration_ticks'] == 20, 'Exact existing linear reference must reproduce in memory')
    linear = decode_tracks(linear_bytes, 26); subject.select(spec['action'])
    data = (study/'animations/RUN.bin').read_bytes()
    need(hashlib.sha256(data).hexdigest() == audit['native_format_sha256'] == author['clips']['RUN']['packet_sha256'],
         'Actual complete31928B RUN packet must remain unchanged')
    scripts, links = FT.pointer_array(data, 0)
    need(len(scripts) == 26 and all(v is not None for v in scripts), 'Actual complete26 script/compat entries')
    parsed = np.empty((81, 26, 9))
    for joint, script in enumerate(scripts):
        info = {}; sequence, end = sample16(data, script, 81, info=info, step=.25)
        need(end == 80 and info.get('looped'), 'Actual RUN20 LOOP and quarter scalar grammar')
        parsed[:, joint] = [[row[bit] for bit in BITS] for row in sequence]
    samples = {}
    for quarter in sorted({q for start in INTERVALS for q in range(4*start, 4*start+5)}):
        desired, skin, true = subject.sample(quarter/4, linear)
        samples[quarter] = (desired, skin, true)
    rows = []; matches = []; rate_matches = 0
    for tick in TICKS:
        quarter = int(tick*4); interval = int(tick)
        desired, skin, true = samples[quarter]
        joint_rows = []
        for joint in subject.profile['joints']:
            i, parent = joint['index'], joint['parent']
            raw = true[i] if parent is None else np.linalg.inv(true[parent]) @ true[i]
            accurate = np.asarray(true[i], np.float64) if parent is None else np.linalg.inv(np.asarray(true[parent], np.float64)) @ np.asarray(true[i], np.float64)
            packed = matrix(parsed[quarter, i])
            source_metrics, source_polar = rotation_measurement(raw[:3, :3])
            native_metrics, native_polar = rotation_measurement(packed[:3, :3])
            event = native_interval(data, scripts[i], interval)
            endpoint = np.asarray([[linear[i].sample(t)[k] for k in range(9)] for t in (interval, interval+1)])
            need(np.array_equal(endpoint[0], event['start_value_words']) and np.array_equal(endpoint[1], event['end_value_words']),
                 'Actual CUBIC integer endpoints must match the immutable linear reference')
            desired_interval = np.asarray([samples[q][0][i] for q in range(interval*4, interval*4+5)])
            rates = fit_rates(desired_interval, endpoint)
            match = np.array_equal(rates[0], event['start_rate_words']) and np.array_equal(rates[1], event['end_rate_words'])
            rate_matches += int(match)
            raw_angle = angle(raw[:3, :3], packed[:3, :3])
            normalized = angle(np.asarray(source_metrics['normalized_columns']), np.asarray(native_metrics['normalized_columns']))
            source_from_values = matrix(desired[i])
            joint_rows.append(dict(index=i, name=joint['name'], parent=parent, source_dtype=str(true.dtype),
                                   source_raw_local=raw.tolist(), source_Float64_inverse_local=accurate.tolist(), native_local=packed.tolist(),
                                   source_raw_rotation=source_metrics, native_rotation=native_metrics,
                                   original_raw_metric=raw_angle, Float64_inverse_raw_metric=angle(accurate[:3,:3], packed[:3,:3]),
                                   normalized_column_metric=normalized, proper_polar_geodesic=angle(source_polar, native_polar),
                                   source_raw_vs_source_TRS_reconstruction=float(np.abs(raw-source_from_values).max()),
                                   desired_source_TRS=desired[i].tolist(), actual_native_TRS=parsed[quarter,i].tolist(),
                                   actual_rate_events=event, same_source_fit_rates_exact=bool(match),
                                   recomputed_fit_rate_words=rates.tolist()))
        worst = max(joint_rows, key=lambda j:j['original_raw_metric']['angle_radians'])
        expected = next(row['local_rotation'] for row in audit['rows'] if row['tick'] == tick)
        measured = worst['original_raw_metric']['angle_radians']; delta = abs(measured-expected)
        matches.append(delta <= 1e-10)
        worst['source_rotation_key_neighborhood'] = nearby_curves(action, worst['name'], tick)
        rows.append(dict(tick=tick, actual_audit_local_rotation=expected, repeated_raw_metric=measured,
                         repeated_metric_absolute_difference=delta, raw_metric_reproduced=delta <= 1e-10,
                         worst_joint=worst['name'], worst_joint_index=worst['index'], all26_joint_measurements=joint_rows))
    need(assets() == author['preserved_assets'] and all(actions()[name] == value for name, value in author['preserved25_actions'].items()) and
         sha(author['candidate']) == actual['source_sha256'] and baseline()[0] == author['protected41_RAW'],
         'Read-only witness changed old assets/Actions/source/current27/staged41')
    return dict(schema='mises-RUN-four-local-rotation-counterexamples-v1', measurement_completed=True,
                actual_RUN_audit_sha256=actual['audit']['sha256'], source_sha256=actual['source_sha256'],
                author_sha256=actual['author_sha256'], packet_sha256=hashlib.sha256(data).hexdigest(),
                original_guard_rotation_radians=.00401, actual_measured_failed_rows=rows,
                actual_source_quarter_samples=len(samples), actual_joint_event_cases=104,
                exact_rate_reproduction_cases=rate_matches, all_actual_failed_metrics_reproduced=all(matches),
                diagnostic_normalization_is_not_guard_replacement=True,
                corrected_source_codec_or_actual_full81_pass=None,
                source_packet_Main_profile_pose_or_bound_written=False)


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Root existing sole lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness', type=Path, required=True)
    parser.add_argument('--readiness-sha256', required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    need(sha(args.readiness) == args.readiness_sha256, 'Exact immutable diagnostic readiness required')
    out = args.output_dir.resolve(); need(not out.exists(), 'Fresh diagnostic output required')
    out.mkdir(parents=True); started = time.monotonic()
    report = dict(schema='mises-RUN-four-local-rotation-counterexamples-v1', measurement_completed=False)
    try:
        report = measure(read(args.readiness)); report['helper_sha256'] = sha(__file__)
    except BaseException:
        report['exception'] = traceback.format_exc(); raise
    finally:
        report['elapsed_seconds'] = time.monotonic()-started
        (out/'RUN-local-rotation-diagnosis.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
