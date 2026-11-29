"""Distinct uninstalled flags8/order30 half-centroid Float32 finite72 trial.

Uses existing matanim/figatree serializers with every integer/all nine tracks.
Only exact zero signs are canonicalized in the eight explicit programs. It
does not change a source pose, Main/model, static role or original156 packet.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
import matanim as MA
from scripts.godzilla import encode_atomic_coherent_packets_v1 as P
from scripts.godzilla import forecast_atomic_translation_compensation_v1 as C
from scripts.godzilla import audit_atomic_codec_bytes_v2 as A


def prerequisites(ready):
    author, transport, role = P.prerequisites(ready)
    records = {}
    for name in ('half_forecast', 'signed_zero_review', 'trial_root'):
        item = ready['actual_float32_trial_subjects'][name]
        P.need(isinstance(item, dict) and isinstance(item.get('path'), str) and isinstance(item.get('sha256'), str),
               'Held actual half-centroid/zero-sign/root literal: '+name)
        P.need(P.sha(ROOT/item['path']) == item['sha256'], 'Actual Float32 trial input changed: '+name)
        records[name] = P.read(ROOT/item['path'])
    half, zeros, review = records['half_forecast'], records['signed_zero_review'], records['trial_root']
    P.need(half['schema'] == 'godzilla-two-group-half-centroid-neutral-reference-full578-v2'
           and half['measurements_completed'] and len(half['candidates']) == 2,
           'Actual two complete half-centroid controls required')
    candidate = next(c for c in half['candidates'] if c['precision_subject'] == 'source_target_Float32_precision_forecast_only')
    P.need(candidate['finite_candidate'] == 'half_neutral_centroid' and len(candidate['rows']) == 578
           and not candidate['pass_all_unchanged_bounds'] and len(candidate['violations']) == 50,
           'Original half-centroid subject remains negative solely at exact-zero words')
    for row in candidate['rows']:
        P.need(row['TOTAL_world'] <= 2 and row['float_motion_world'] <= 2 and row['source_support_world_drift'] <= 2 and row['floor_world'] >= -2,
               'Every actual half-centroid physical cap must pass before a new byte trial')
        if 'integer_local_R_T_S' in row:
            r, t, s = row['integer_local_R_T_S']; P.need(r <= .0021 and t <= .131 and s <= .00014, 'Original integer local caps remain mandatory')
    P.need(zeros['actual_half_centroid_forecast_sha256'] == ready['actual_float32_trial_subjects']['half_forecast']['sha256']
           and zeros['only_differences_are_exact_IEEE_positive_vs_negative_zero']
           and zeros['actual_failed_neutral_rows'] == 50 and zeros['all_differing_scalar_fields'] == 200
           and zeros['candidate_to_own_initial_local_matrix_numeric_component_differences'] == 0
           and zeros['source_target_world_initial_numeric_component_differences'] == 0,
           'Actual all50 zero-only neutral diagnosis, not a numeric endpoint waiver')
    P.need(review['actual_half_centroid_forecast_sha256'] == ready['actual_float32_trial_subjects']['half_forecast']['sha256']
           and review['actual_signed_zero_reference_review_sha256'] == ready['actual_float32_trial_subjects']['signed_zero_review']['sha256']
           and review['accepted_for_unbound_Float32_flags8_order30_byte_trial_only']
           and review['exact_zero_canonicalization_only_in_explicit_programs'],
           'Actual distinct unbound flags8 byte-trial review required')
    return author, role, candidate


def encode(ready):
    author, role, measured = prerequisites(ready)
    with np.load(ROOT/ready['actual_source4_prerequisites']['transport_npz']['path'], allow_pickle=False) as archive:
        targets = archive['native_target_world']
    P.need(targets.shape == (578, 28, 4, 4), 'Complete actual source target578 required')
    candidate = P.read(ROOT/'artifacts/godzilla/actual-main-model-v1/actual-main-model.json')['candidate']
    own = P.MF.load(candidate['main'], candidate['character'], main_int_head=candidate['main_internal_head'],
                    main_ext_head=candidate['main_external_head'], char_int_head=candidate['character_internal_head'])
    joints = own.details['hi']['joints'][:28]
    rest = np.asarray([[P.JA.rest_values(j)[k] for k in P.JA.EDITABLE] for j in joints])
    source32, reconstruction = C.typed_source_poses(targets, rest, joints)
    biases = {int(k): np.asarray(v) for k, v in measured['fixed_compensation_model'].items()}
    P.need(set(biases) == {2, 3}, 'Only the two actual fixed half-centroid placements')
    order = P.FT.joint_order(own, 8)
    P.need(order == P.FT.joint_order(own, 0) == role['ordinary_unbound_carrier_candidate']['game_joint_order']
           and len(order) == 30 and 1 not in order, 'Distinct flags8 must retain the actual ordinary30, without TransN')
    binaries = {}; reports = {}
    for clip, slot in enumerate(('GROUND', 'AIR')):
        values = []; zero_changes = []
        for tick in range(73):
            pose, _ = C.compensated_pose(source32[clip*289+4*tick], joints, biases)
            for body in C.PROGRAMS:
                for field in range(9):
                    before = C.word(pose[body, field])
                    if pose[body, field] == 0.:
                        pose[body, field] = 0.
                    after = C.word(pose[body, field])
                    P.need(before == after or (before == 0x80000000 and after == 0), 'Only exact negative-zero sign may change')
                    if before != after:
                        zero_changes.append(dict(tick=tick, body=body, game_joint=body+4, channel=P.JA.EDITABLE[field],
                                                 input_word=f'{before:08X}', output_word=f'{after:08X}'))
            P.need(all(np.array_equal(pose[b], rest[b]) for b in C.PROTECTED), 'Protected source/control/helper/foot roles unchanged')
            values.append(pose)
        values = np.asarray(values); P.need(all(C.word(a) == C.word(b) for tick in range(66, 73) for a, b in zip(values[tick].flat, values[0].flat)),
                                         'Exact emitted-input own-initial/held neutral words, no endpoint overwrite')
        scripts = []; program_reports = []
        for game in order:
            body = game-4
            if body not in C.PROGRAMS:
                scripts.append(None); continue
            # All integer values are explicit keys. Do not use tolerance-based
            # key reduction, drop tiny nonzero values or synthesize extra keys.
            keys = {name: [(t, float(values[t,body,f]), 'LINEAR', 0., 0.) for t in range(73)]
                    for f, name in enumerate(P.JA.EDITABLE)}
            raw, fixups = MA.encode(keys, 72, False, names=P.JA.NAMES)
            P.need(not fixups, 'Finite72 scalar streams must contain no jump/loop pointers')
            scalar, end = P.MF.simulate_anim(raw, {}, 0, 79)
            P.need(end == 72 and all(C.word(scalar[t][P.JA.NAMES.index(name)]) == C.word(values[t,body,f])
                                    for t in range(73) for f, name in enumerate(P.JA.EDITABLE)),
                   'Existing32-bit integer reader must preserve every canonical input word')
            scripts.append((raw, fixups)); program_reports.append(dict(body=body, game_joint=game,
                stream_sha256=hashlib.sha256(raw).hexdigest(), stream_bytes=len(raw), integer_keys=73, explicit_channels=9))
        data = P.FT.write_file(scripts); head = P.FT.first_pointer_head(data); array, links = P.FT.pointer_array(data, head)
        P.need(len(data) <= 0x3FFFC and len(array) == 30 and len(links) == 8
               and set(links) == {4*i for i, p in enumerate(array) if p is not None}
               and all(f % 4 == t % 4 == 0 and t < len(data) and max(f,t) <= 0x3FFFC for f,t in links.items()),
               'Exact bounded ordinary30/eight native internal pointers required')
        P.need([g-4 for g,p in zip(order,array) if p is not None] == list(C.PROGRAMS), 'No extra helper/NULL/static program')
        binaries[slot] = data; reports[slot] = dict(sha256=hashlib.sha256(data).hexdigest(), bytes=len(data),
            internal_head=head, external_head=0x3FFFC, flags=8, duration=72, loop=False, actual_game_joint_order=order,
            programs=program_reports, exact_zero_sign_changes=zero_changes, every_nonzero_input_value_word_preserved=True)
    return binaries, dict(schema='godzilla-source4-half-centroid-float32-encoding-v1', encoding_completed=True,
        actual_source_author_sha256=ready['actual_source4_prerequisites']['author']['sha256'],
        actual_source578_sha256=ready['actual_source4_prerequisites']['source578']['sha256'],
        actual_half_forecast_sha256=ready['actual_float32_trial_subjects']['half_forecast']['sha256'],
        actual_zero_sign_review_sha256=ready['actual_float32_trial_subjects']['signed_zero_review']['sha256'],
        actual_trial_root_sha256=ready['actual_float32_trial_subjects']['trial_root']['sha256'],
        source_TRS_reconstruction_max=reconstruction, fixed_half_centroid_model={str(k):v.tolist() for k,v in biases.items()},
        logical_duration=72, source_fps=60, candidate_flags=8, actual_pointer_count=30, packets=reports,
        exact_zero_only_canonicalization_in_explicit_programs=True, actual_source4_visual_is_separate=True,
        independent_byte578_interpolation_native_parser_File_binding_or_GPU_positive=None,
        source_Main_model_original156_old16_packets_and_Size_changed=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness', type=Path, required=True); parser.add_argument('--readiness-sha256', required=True)
    parser.add_argument('--output-dir', type=Path, required=True); args = parser.parse_args()
    P.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1' and P.sha(args.readiness) == args.readiness_sha256, 'Exact root lease/readiness required')
    out = args.output_dir.resolve(); P.need(not out.exists() and ROOT/'artifacts' in out.parents, 'Fresh external Float32 trial required')
    out.mkdir(parents=True); result = dict(schema='godzilla-source4-half-centroid-float32-encoding-v1', encoding_completed=False)
    try:
        binaries, result = encode(P.read(args.readiness))
        for slot, data in binaries.items():
            path = out/(slot+'.bin'); path.write_bytes(data); result['packets'][slot]['path'] = path.relative_to(ROOT).as_posix()
        result['helper_sha256'] = P.sha(__file__)
    except BaseException:
        result['exception'] = traceback.format_exc(); raise
    finally:
        (out/'Float32-two-packet-encoding.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
