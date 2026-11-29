"""Half-centroid-only forecast and exact neutral-reference diagnosis; no new bytes.

Exactly half of the actual frozen centroid constants is applied in two separate
precision subjects. All neutral references are reported without changing the
original own-initial equality gate, fitting a row or writing a packet.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import time
import traceback

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.godzilla import audit_atomic_codec_bytes_v2 as A
from scripts.godzilla import diagnose_atomic_codec_corners_v1 as W

PROGRAMS = (2, 3, 4, 7, 8, 11, 12, 15)
COMPENSATED = (2, 3)
PROTECTED = (0, 1, 5, 14, 17, 22, 27)


def word(value):
    return struct.unpack('>I', struct.pack('>f', float(value)))[0]


def require(ready):
    encoding, role, negative = W.require_subjects(ready)
    subjects = ready['actual_compensation_subjects']
    values = {}
    for name in ('corner_report', 'corner_root'):
        item = subjects[name]
        W.need(isinstance(item, dict) and isinstance(item.get('path'), str)
               and isinstance(item.get('sha256'), str), 'Actual corner/root literal held: ' + name)
        W.need(W.sha(ROOT / item['path']) == item['sha256'], 'Actual corner subject changed: ' + name)
        values[name] = W.read(ROOT / item['path'])
    report, review = values['corner_report'], values['corner_root']
    W.need(report['schema'] == 'godzilla-source4-four-row-packed-corner-attribution-v1'
           and report['measurement_completed'] and report['actual_selected_rows'] == 4
           and report['corners_per_row'] == 1800 and report['source_vertices_per_row'] == 1094
           and report['actual_negative_audit_sha256'] == ready['actual_attribution_subjects']['new_byte_audit']['sha256'],
           'Actual complete four-row attribution required')
    W.need(review['actual_corner_attribution_sha256'] == subjects['corner_report']['sha256']
           and review['actual_negative_audit_sha256'] == ready['actual_attribution_subjects']['new_byte_audit']['sha256']
           and review['accepted_for_bounded_two_group_translation_feasibility_only'],
           'Actual bounded compensation-only root review required')
    previous = ready['actual_half_centroid_subjects']
    records = {}
    for name in ('forecast_report', 'forecast_root'):
        item = previous[name]
        W.need(isinstance(item, dict) and isinstance(item.get('path'), str)
               and isinstance(item.get('sha256'), str), 'Actual prior forecast/root held: ' + name)
        W.need(W.sha(ROOT/item['path']) == item['sha256'], 'Actual prior forecast changed: ' + name)
        records[name] = W.read(ROOT/item['path'])
    p, r = records['forecast_report'], records['forecast_root']
    W.need(p['schema'] == 'godzilla-two-group-constant-export-compensation-full578-v1'
           and p['measurements_completed'] and len(p['candidates']) == 6
           and all(len(c['rows']) == 578 and not c['pass_all_unchanged_bounds'] for c in p['candidates']),
           'Actual six complete negative finite controls required')
    W.need(r['actual_compensation_forecast_sha256'] == previous['forecast_report']['sha256']
           and r['accepted_for_half_centroid_and_neutral_reference_diagnosis_only'],
           'Actual root review of one half-centroid pair required')
    return encoding, role, negative, p


def typed_source_poses(targets, rest, joints):
    values = np.repeat(rest[None, :, :], 578, axis=0)
    reconstruction = 0.
    for body in PROGRAMS:
        parent = joints[body].parent
        previous = None
        for clip in (0, 1):
            previous = None
            for quarter in range(289):
                at = clip * 289 + quarter
                local = targets[at, body] if parent is None else np.linalg.inv(targets[at, parent]) @ targets[at, body]
                pose = A.JA.decompose(local, previous); previous = pose
                reconstruction = max(reconstruction, float(np.abs(A.JA.matrix(pose) - local).max()))
                values[at, body] = np.asarray([pose[k] for k in A.JA.EDITABLE], np.float32)
    W.need(reconstruction <= 2e-5, 'Unchanged source TRS reconstruction bound; not a NULL reference waiver')
    return values, reconstruction


def groups(owners, joints):
    result = []
    for owner in owners:
        current = int(owner)
        while current not in PROGRAMS and joints[current].parent is not None:
            current = joints[current].parent
        result.append(current if current in PROGRAMS else -1)
    return np.asarray(result, int)


def finite_biases(poses, source0, owners, q, vertices, joints):
    matrices = np.asarray(A.worlds(poses, joints))
    packed = W.world_points(matrices, owners, q)
    membership = groups(owners, joints)
    candidates = {name: {body: np.zeros(3) for body in COMPENSATED}
                  for name in ('zero', 'neutral_bbox_midpoint', 'neutral_centroid')}
    evidence = []
    for body in COMPENSATED:
        selected = np.flatnonzero(membership == body)
        seen = set(); unique = []
        for corner in selected:
            key = (int(owners[corner]), int(vertices[corner]), *q[corner].tolist())
            if key not in seen:
                seen.add(key); unique.append(corner)
        W.need(bool(unique), 'Measured compensation group has no original model corners')
        # This is native-local placement compensation, not an equivalent frame
        # rewrite: the fixed packed vertices do not move with the frame origin.
        error = (np.linalg.inv(matrices[body, :3, :3]) @ ((packed[unique] - source0[unique]) / 2.5).T).T
        lo, hi = error.min(axis=0), error.max(axis=0)
        midpoint, centroid = -(lo + hi) / 2., -error.mean(axis=0)
        candidates['neutral_bbox_midpoint'][body] = midpoint
        candidates['neutral_centroid'][body] = centroid
        evidence.append(dict(body=body, game_joint=body + 4, original_owners=sorted(set(owners[selected].tolist())),
                             corners=len(selected), unique_owner_source_packed_points=len(unique),
                             neutral_error_local_min=lo.tolist(), neutral_error_local_max=hi.tolist(),
                             fixed_midpoint_compensation=midpoint.tolist(), fixed_centroid_compensation=centroid.tolist()))
    return candidates, evidence


def compensated_pose(original, joints, biases):
    base_world = np.asarray(A.worlds(original, joints))
    if all(not np.any(value) for value in biases.values()):
        return original.copy(), base_world
    pose = original.copy(); worlds = []
    for body, joint in enumerate(joints):
        if body in PROGRAMS:
            desired = base_world[body].copy()
            if body in biases:
                desired[:3, 3] += desired[:3, :3] @ biases[body]
            parent_world = np.eye(4) if joint.parent is None else worlds[joint.parent]
            # Only these three translation fields can change. All R/S values
            # stay word-exact to this explicitly declared precision subject.
            pose[body, 3:6] = np.asarray((np.linalg.inv(parent_world) @ desired)[:3, 3], np.float32)
        matrix = A.JA.matrix(dict(zip(A.JA.EDITABLE, pose[body])))
        worlds.append(matrix if joint.parent is None else worlds[joint.parent] @ matrix)
    W.need(all(word(a) == word(b) for body in range(28) for a, b in zip(pose[body, :3], original[body, :3]))
           and all(word(a) == word(b) for body in range(28) for a, b in zip(pose[body, 6:9], original[body, 6:9])),
           'Compensation may not retune any angular or scale value word')
    W.need(all(np.array_equal(pose[body], original[body]) for body in range(28) if body not in PROGRAMS),
           'Every NULL/protected/static-role local word must remain unchanged')
    return pose, np.asarray(worlds)


def measure(ready):
    encoding, role, negative, previous = require(ready)
    with np.load(ROOT / ready['actual_source4_prerequisites']['transport_npz']['path'], allow_pickle=False) as archive:
        source = archive['source_world']; target = archive['native_target_world']
    W.need(source.shape == (578, 1094, 3) and target.shape == (578, 28, 4, 4), 'All original578 source rows required')
    c = W.read(ROOT / 'artifacts/godzilla/actual-main-model-v1/actual-main-model.json')['candidate']
    own = A.MF.load(c['main'], c['character'], main_int_head=c['main_internal_head'],
                    main_ext_head=c['main_external_head'], char_int_head=c['character_internal_head'])
    payload = W.read(ROOT / 'artifacts/godzilla/native-source-v5/source-geometry.json')
    owners, points, q, indices, faces = A.actual_geometry(own, payload)
    W.need(faces == 600 and len(owners) == 1800 and set(indices.tolist()) == set(range(1094)), 'Complete unchanged source surface required')
    joints = own.details['hi']['joints'][:28]
    W.need(all(j.parent is None or j.parent < i for i, j in enumerate(joints)), 'Actual source28 topological order required')
    rest = np.asarray([[A.JA.rest_values(j)[k] for k in A.JA.EDITABLE] for j in joints])
    foot = np.isin(indices, A.D.anatomy()['foot_indices']); W.need(foot.any(), 'Actual source foot roles required')
    order = A.FT.joint_order(own, 0); W.need(order == role['ordinary_unbound_carrier_candidate']['game_joint_order'], 'Measured source30 order required')
    decoded16 = []
    for slot in ('GROUND', 'AIR'):
        p = encoding['packets'][slot]
        data = (ROOT / p['path']).read_bytes(); W.need(W.sha(ROOT / p['path']) == p['sha256'], 'Actual current16 packet changed')
        decoded16.append(A.decode(data, p['internal_head'], own, order)[0][:289])
    actual16 = np.concatenate(decoded16)
    source32, reconstruction = typed_source_poses(target, rest, joints)
    precision_changes = []
    for body in PROGRAMS:
        for field, label in enumerate(A.JA.EDITABLE):
            changed = [at for at in range(578) if word(source32[at, body, field]) != word(actual16[at, body, field])]
            if changed:
                precision_changes.append(dict(body=body, game_joint=body + 4, field=label,
                                              changed_source_samples=len(changed),
                                              maximum_value_delta=float(np.abs(source32[:,body,field]-actual16[:,body,field]).max()),
                                              first_source_row=changed[0],
                                              current16_value_word=f'{word(actual16[changed[0],body,field]):08X}',
                                              source_Float32_value_word=f'{word(source32[changed[0],body,field]):08X}'))
    prior_centroids = [c for c in previous['candidates'] if c['finite_candidate'] == 'neutral_centroid']
    W.need(len(prior_centroids) == 2 and prior_centroids[0]['fixed_compensation_model'] == prior_centroids[1]['fixed_compensation_model'],
           'Both actual precision controls used the same frozen centroid constants')
    frozen_centroid = prior_centroids[0]['fixed_compensation_model']
    W.need(set(frozen_centroid) == {'2', '3'}, 'Exactly the two measured upper-body constants')
    candidates = {'half_neutral_centroid': {body: .5*np.asarray(frozen_centroid[str(body)], float) for body in COMPENSATED}}
    neutral_evidence = dict(actual_prior_forecast=ready['actual_half_centroid_subjects']['forecast_report'],
                            frozen_centroid=frozen_centroid, multiplier_exact=.5,
                            no_new_center_derivation_search_or_per_row_fit=True)
    results = []; row_keys = {(r['slot'], r['tick']): r for r in negative['rows']}
    for precision, baseline in (('current_decoded16_values_preserved', actual16),
                                ('source_target_Float32_precision_forecast_only', source32)):
        for name, biases in candidates.items():
            rows = []; failed = []; local_rows = []; changed = {}; initial = None; endpoints = []; protected_exact = True; neutral_references = []
            for at in range(578):
                slot, quarter = ('GROUND' if at < 289 else 'AIR'), at % 289
                pose, matrices = compensated_pose(baseline[at], joints, biases)
                W.need(all(np.array_equal(pose[b], rest[b]) for b in PROTECTED), 'Root/pelvis/helper/foot local rules must remain exact')
                protected_exact = protected_exact and all(np.array_equal(pose[b], baseline[at, b]) for b in range(28) if b not in PROGRAMS)
                packed = W.world_points(matrices, owners, q); floating = W.world_points(matrices, owners, points)
                expected = source[at, indices]
                total = float(np.linalg.norm(packed - expected, axis=1).max()); motion = float(np.linalg.norm(floating - expected, axis=1).max())
                if quarter == 0:
                    initial = packed.copy(); endpoints.append(pose.copy())
                support = float(np.linalg.norm(packed[foot] - initial[foot], axis=1).max()); floor = float(packed[:, 1].min())
                frame_delta = float(np.linalg.norm(matrices[:, :3, 3] - target[at, :, :3, 3], axis=1).max()) * 2.5
                row = dict(slot=slot, tick=quarter / 4, TOTAL_world=total, float_motion_world=motion,
                           source_support_world_drift=support, floor_world=floor, maximum_source_frame_origin_delta_world=frame_delta)
                if precision == 'current_decoded16_values_preserved' and name == 'zero':
                    original = row_keys[(slot, quarter / 4)]
                    W.need(abs(total - original['TOTAL_world']) <= 1e-8 and abs(motion - original['float_motion_world']) <= 1e-8,
                           'Zero current16 control must reproduce every actual completed audit row')
                for body in PROGRAMS:
                    for field in range(3, 6):
                        if word(pose[body, field]) != word(baseline[at, body, field]):
                            key = f'body{body}.' + A.JA.EDITABLE[field]
                            ledger = changed.setdefault(key, dict(body=body, game_joint=body + 4, field=A.JA.EDITABLE[field],
                                                                 changed_source_samples=0, maximum_delta_model=0., first_example=None))
                            ledger['changed_source_samples'] += 1
                            ledger['maximum_delta_model'] = max(ledger['maximum_delta_model'], abs(float(pose[body, field] - baseline[at, body, field])))
                            if ledger['first_example'] is None:
                                ledger['first_example'] = dict(slot=slot, tick=quarter / 4, before_word=f'{word(baseline[at,body,field]):08X}',
                                                               after_word=f'{word(pose[body,field]):08X}', before=float(baseline[at,body,field]), after=float(pose[body,field]))
                local_failure = False
                if quarter % 4 == 0:
                    maxima = np.zeros(3)
                    for body, joint in enumerate(joints):
                        wanted = target[at, body] if joint.parent is None else np.linalg.inv(target[at, joint.parent]) @ target[at, body]
                        want = A.JA.decompose(wanted)
                        error = [np.abs(A.MF.rot_zyx(*pose[body,:3]) - A.MF.rot_zyx(*(want[k] for k in A.JA.ROT))).max(),
                                 np.abs(pose[body,3:6] - wanted[:3,3]).max(),
                                 np.abs(pose[body,6:9] - [want[k] for k in ('sx','sy','sz')]).max()]
                        maxima = np.maximum(maxima, error)
                    local_failure = bool(maxima[0] > .0021 or maxima[1] > .131 or maxima[2] > .00014)
                    row['integer_local_R_T_S'] = maxima.tolist(); local_rows.append(maxima)
                neutral_failure = False
                if quarter >= 264:
                    neutral_failure = not all(word(a) == word(b) for a, b in zip(pose.flat, endpoints[-1].flat))
                    row['finite66_72_neutral_value_words_exact'] = not neutral_failure
                    initial_at = 0 if slot == 'GROUND' else 289
                    refs = dict(candidate_own_initial=endpoints[-1], old16_initial=actual16[initial_at],
                                actual_Main_descriptor_rest=rest, source_target_initial_Float32_values=source32[initial_at])
                    comparisons = {}
                    for label, reference in refs.items():
                        different = []
                        for body in range(28):
                            for field in range(9):
                                a, b = word(pose[body,field]), word(reference[body,field])
                                if a != b:
                                    different.append(dict(body=body, game_joint=body+4, channel=A.JA.EDITABLE[field],
                                                           candidate_word=f'{a:08X}', reference_word=f'{b:08X}',
                                                           candidate_value=float(pose[body,field]), reference_value=float(reference[body,field])))
                        comparisons[label] = dict(all28_value_words_equal=not different, differing_fields=len(different),
                                                  first_differing_field=different[0] if different else None,
                                                  all_differing_value_words=different,
                                                  reference_local_matrices=[A.JA.matrix(dict(zip(A.JA.EDITABLE, v))).tolist() for v in reference])
                    neutral_references.append(dict(slot=slot, tick=quarter/4,
                        original_V1_guard_reference='candidate_own_initial after compensation, separately for each clip/precision subject',
                        unchanged_guard_result=not neutral_failure, comparisons=comparisons,
                        candidate_all28_local_matrices=[A.JA.matrix(dict(zip(A.JA.EDITABLE,v))).tolist() for v in pose],
                        actual_source_derived_target_world_at_row=target[at].tolist(),
                        actual_source_derived_target_world_initial=target[initial_at].tolist(),
                        direct_Blender_RNA_or_saved_key_value_reference=None,
                        source_target_initial_is_pinned_transport_archive_not_direct_RNA=True))
                rows.append(row)
                if total > 2 or motion > 2 or support > 2 or floor < -2 or local_failure or neutral_failure:
                    failed.append(row)
            W.need(len(rows) == 578 and len(local_rows) == 146 and protected_exact, 'All578/146 and complete local-word scope required')
            results.append(dict(precision_subject=precision, finite_candidate=name,
                                fixed_compensation_model={str(b): v.tolist() for b, v in biases.items()},
                                all578_prediction_completed=True, pass_all_unchanged_bounds=not failed,
                                rows=rows, violations=failed, changed_translation_field_ledger=changed,
                                all_NULL_protected_static_R_and_S_subject_words_exact=True,
                                max_TOTAL=max(r['TOTAL_world'] for r in rows), max_float_motion=max(r['float_motion_world'] for r in rows),
                                max_source_frame_origin_delta_world=max(r['maximum_source_frame_origin_delta_world'] for r in rows),
                                original_integer_local_R_T_S_max=np.max(local_rows, axis=0).tolist(),
                                all50_neutral_reference_diagnoses=neutral_references))
    W.need(len(results) == 2 and all(len(r['rows']) == 578 and len(r['all50_neutral_reference_diagnoses']) == 50 for r in results),
           'Exactly two complete half-centroid578/neutral50 controls required')
    return dict(schema='godzilla-two-group-half-centroid-neutral-reference-full578-v2', measurements_completed=True,
                source_rows_per_candidate=578, packed_corners_per_candidate=1040400, float_corners_per_candidate=1040400,
                actual_corner_report_sha256=ready['actual_compensation_subjects']['corner_report']['sha256'],
                actual_negative16_audit_sha256=ready['actual_attribution_subjects']['new_byte_audit']['sha256'],
                neutral0_bias_derivation=neutral_evidence, source_target_TRS_reconstruction_max=reconstruction,
                candidates=results, actual_source_angle_and_scale_channels_not_retuned=True,
                source_Float32_forecast_is_separate_from_current16_angle_word_control=True,
                source_Float32_precision_subject_value_word_differences_from_actual16=precision_changes,
                fractional_source_Float32_oracle_is_not_encoded_integer_time_interpolation=True,
                no_fractional_time_or_native_parser_interpolation_or_flags8_acceptance=True,
                changing_bone_placement_is_export_compensation_not_equivalent_origin_rewrite=True,
                no_global_translation_only_optimality_or_impossibility_claim=True,
                encoded_packet_native_model_Size_firing_GPU_or_binding_positive=None,
                source_Main_model_original156_trial_packets_or_native_state_written=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness', type=Path, required=True)
    parser.add_argument('--readiness-sha256', required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    W.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1' and W.sha(args.readiness) == args.readiness_sha256,
           'Exact coordinator lease/readiness required')
    out = args.output_dir.resolve(); W.need(not out.exists() and (ROOT/'artifacts') in out.parents, 'Fresh external numerical output required')
    out.mkdir(parents=True); started = time.monotonic()
    result = dict(schema='godzilla-two-group-half-centroid-neutral-reference-full578-v2', measurements_completed=False)
    try:
        result = measure(W.read(args.readiness)); result['helper_sha256'] = W.sha(__file__)
    except BaseException:
        result['exception'] = traceback.format_exc(); raise
    finally:
        result['elapsed_seconds'] = time.monotonic() - started
        (out/'half-centroid-neutral-reference578.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
