"""Read-only attribution of the actual source4 new-byte578 counterexamples.

This replays four selected rows under the coordinator's existing heavy lease.
It writes diagnostic records only. No packet, source, Main/model or reference is
changed; continuous FK is not a native LUT/cache/Size or gameplay proof.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.godzilla import audit_atomic_codec_bytes_v2 as A


def need(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def error_rows(value, owners, source_vertices):
    lengths = np.linalg.norm(value, axis=1)
    index = int(np.argmax(lengths))
    rows = []
    for owner in sorted(set(owners.tolist())):
        selected = np.flatnonzero(owners == owner)
        at = int(selected[np.argmax(lengths[selected])])
        rows.append(dict(body_owner=int(owner), game_joint=int(owner) + 4,
                         maximum_world=float(lengths[at]), corner=at,
                         source_vertex=int(source_vertices[at])))
    return dict(maximum_world=float(lengths[index]), corner=index,
                source_vertex=int(source_vertices[index]),
                body_owner=int(owners[index]), game_joint=int(owners[index]) + 4,
                vector_world=value[index].tolist(), per_owner=rows)


def world_points(matrices, owners, points):
    selected = matrices[owners]
    return 2.5 * (np.einsum('nij,nj->ni', selected[:, :3, :3], points)
                  + selected[:, :3, 3])


def require_subjects(ready):
    encoding, role = A.prerequisite(ready)
    records = {}
    for key in ('new_byte_audit', 'new_byte_audit_root'):
        item = ready['actual_attribution_subjects'][key]
        need(isinstance(item, dict) and isinstance(item.get('path'), str)
             and isinstance(item.get('sha256'), str),
             'Actual audit and bounded-attribution root literals are held: ' + key)
        need(sha(ROOT / item['path']) == item['sha256'], 'Actual attribution input changed: ' + key)
        records[key] = read(ROOT / item['path'])
    report = records['new_byte_audit']
    review = records['new_byte_audit_root']
    need(report['schema'] == 'godzilla-new-byte-source4-full578-audit-v2'
         and report['measurements_completed'] and not report['pass_all']
         and len(report['rows']) == 578 and len(report['post_END']) == 48
         and report['encoding_sha256'] == ready['actual_codec_subjects']['encoding_report']['sha256'],
         'Actual completed negative578 and separate48 domain required')
    need(review['actual_audit_sha256'] == ready['actual_attribution_subjects']['new_byte_audit']['sha256']
         and review['actual_encoding_sha256'] == ready['actual_codec_subjects']['encoding_report']['sha256']
         and review['accepted_for_bounded_worst_corner_attribution_only'],
         'Only actual negative audit root permission for bounded diagnosis required')
    return encoding, role, report


def measure(ready):
    encoding, role, report = require_subjects(ready)
    original = ready['actual_source4_prerequisites']
    with np.load(ROOT / original['transport_npz']['path'], allow_pickle=False) as archive:
        source_world = archive['source_world']
        target_world = archive['native_target_world']
    need(source_world.shape == (578, 1094, 3) and target_world.shape == (578, 28, 4, 4),
         'Exact original full578 target/source archive required')
    proof = read(ROOT / 'artifacts/godzilla/actual-main-model-v1/actual-main-model.json')
    candidate = proof['candidate']
    own = A.MF.load(candidate['main'], candidate['character'],
                    main_int_head=candidate['main_internal_head'],
                    main_ext_head=candidate['main_external_head'],
                    char_int_head=candidate['character_internal_head'])
    payload = read(ROOT / 'artifacts/godzilla/native-source-v5/source-geometry.json')
    owners, local_float, local_packed, source_vertices, faces = A.actual_geometry(own, payload)
    need(faces == 600 and len(owners) == 1800 and len(set(source_vertices.tolist())) == 1094,
         'Every actual unchanged model corner and original source vertex required')
    joints = own.details['hi']['joints'][:28]
    rest = np.asarray([[A.JA.rest_values(j)[k] for k in A.JA.EDITABLE] for j in joints])
    rest_world = np.asarray(A.worlds(rest, joints))
    declared_bind = np.asarray([j['bind_world_native'] for j in payload['joints']])
    source_geometry_positions = np.asarray([payload['pos'][i] for _, indices in payload['tris'] for i in indices]) * 2.5
    reference_bind_float = world_points(declared_bind, owners, local_float)
    reference_bind_packed = world_points(declared_bind, owners, local_packed)
    descriptor_rest_float = world_points(rest_world, owners, local_float)
    descriptor_rest_packed = world_points(rest_world, owners, local_packed)
    order = A.FT.joint_order(own, 0)
    need(order == role['ordinary_unbound_carrier_candidate']['game_joint_order'], 'Measured flags0/order30 required')
    decoded = {}
    for slot, item in encoding['packets'].items():
        data = (ROOT / item['path']).read_bytes()
        need(sha(ROOT / item['path']) == item['sha256'], 'Actual packet changed: ' + slot)
        decoded[slot] = A.decode(data, item['internal_head'], own, order)[0]
    maxima = [max(report['rows'], key=lambda r: r['TOTAL_world']),
              max(report['rows'], key=lambda r: r['float_motion_world']),
              max((r for r in report['rows'] if r['tick'] % 1), key=lambda r: r['TOTAL_world'])]
    selections = [('GROUND', 0.)] + [(r['slot'], r['tick']) for r in maxima]
    need(len(set(selections)) == 4, 'Four distinct actual selected counterexamples required')
    original_rows = {(r['slot'], r['tick']): r for r in report['rows']}
    rows = []
    arrays = dict(owners=owners, source_vertex_indices=source_vertices,
                  original_float_local=local_float, original_packed_local=local_packed)
    for index, (slot, tick) in enumerate(selections):
        quarter = int(round(tick * 4)); offset = (0 if slot == 'GROUND' else 289) + quarter
        poses = decoded[slot]; actual_matrices = np.asarray(A.worlds(poses[quarter], joints))
        source = source_world[offset, source_vertices]
        packed = world_points(actual_matrices, owners, local_packed)
        floating = world_points(actual_matrices, owners, local_float)
        ideal_float = world_points(target_world[offset], owners, local_float)
        ideal_packed = world_points(target_world[offset], owners, local_packed)
        grid = packed - floating
        codec = floating - ideal_float
        transport = ideal_float - source
        combined = packed - source
        need(float(np.abs((grid + codec + transport) - combined).max()) <= 1e-10,
             'Full error-vector attribution must close, without reclassifying source error')
        observed = float(np.linalg.norm(combined, axis=1).max())
        motion = float(np.linalg.norm(floating - source, axis=1).max())
        recorded = original_rows[(slot, tick)]
        need(abs(observed - recorded['TOTAL_world']) <= 1e-10
             and abs(motion - recorded['float_motion_world']) <= 1e-10,
             'Selected-row reconstruction must reproduce the actual negative audit')
        low = int(tick); high = min(low + 1, 72); fraction = tick - low
        chord = poses[low * 4] + fraction * (poses[high * 4] - poses[low * 4])
        chord_float = world_points(np.asarray(A.worlds(chord, joints)), owners, local_float)
        local = []
        for joint in payload['joints']:
            body, parent = joint['index'], joint['parent']
            wanted = target_world[offset, body] if parent is None else np.linalg.inv(target_world[offset, parent]) @ target_world[offset, body]
            got = A.JA.matrix(dict(zip(A.JA.EDITABLE, poses[quarter, body])))
            local.append(dict(body=body, game_joint=body + 4, parent=parent,
                              actual_decoded_TRS=poses[quarter, body].tolist(),
                              ideal_target_local=wanted.tolist(), actual_local=got.tolist(),
                              maximum_matrix_difference=float(np.abs(got - wanted).max())))
        worst = int(np.argmax(np.linalg.norm(combined, axis=1)))
        rows.append(dict(slot=slot, tick=tick, original_audit_row=recorded,
                         TOTAL=error_rows(combined, owners, source_vertices),
                         actual_grid_only=error_rows(grid, owners, source_vertices),
                         encoded_FK_minus_target_float=error_rows(codec, owners, source_vertices),
                         whole_owner_transport_minus_authored_source=error_rows(transport, owners, source_vertices),
                         target_FK_packed_minus_authored_source=error_rows(ideal_packed - source, owners, source_vertices),
                         floating_minus_source=error_rows(floating - source, owners, source_vertices),
                         quarter_sample_minus_decoded_integer_TRS_chord=error_rows(floating - chord_float, owners, source_vertices),
                         worst_corner=dict(corner=worst, source_vertex=int(source_vertices[worst]),
                                           body_owner=int(owners[worst]), game_joint=int(owners[worst]) + 4,
                                           packed_local=local_packed[worst].tolist(), float_local=local_float[worst].tolist(),
                                           grid_vector=grid[worst].tolist(), codec_vector=codec[worst].tolist(),
                                           transport_vector=transport[worst].tolist(), TOTAL_vector=combined[worst].tolist()),
                         all28_actual_and_ideal_local_matrices=local))
        for name, value in dict(source=source, actual_packed=packed, actual_float=floating,
                                ideal_float=ideal_float, ideal_packed=ideal_packed,
                                grid_error=grid, codec_error=codec, transport_error=transport).items():
            arrays[f'row{index}_{name}'] = value
    baseline = dict(
        declared_bind_float_reconstruction=error_rows(reference_bind_float - source_geometry_positions, owners, source_vertices),
        unchanged_stored_model_declared_bind_grid=error_rows(reference_bind_packed - reference_bind_float, owners, source_vertices),
        Main_descriptor_float_minus_declared_bind=error_rows(descriptor_rest_float - reference_bind_float, owners, source_vertices),
        Main_descriptor_packed_minus_source_geometry=error_rows(descriptor_rest_packed - source_geometry_positions, owners, source_vertices))
    return dict(schema='godzilla-source4-four-row-packed-corner-attribution-v1', measurement_completed=True,
                actual_negative_audit_sha256=ready['actual_attribution_subjects']['new_byte_audit']['sha256'],
                actual_encoding_sha256=ready['actual_codec_subjects']['encoding_report']['sha256'],
                selected_rows=rows, unchanged_model_baseline=baseline, actual_selected_rows=4,
                corners_per_row=1800, source_vertices_per_row=1094, body_owners=sorted(set(owners.tolist())),
                world2_unchanged=True, Size_once=2.5, continuous_prediction_only=True,
                angular_or_translation_or_grid_corrective_candidate=None,
                native_LUT_Size_pipeline_cache_File_binding_or_visual_accepted=None,
                source_Main_model_original156_and_trial_packets_written=False), arrays


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness', type=Path, required=True)
    parser.add_argument('--readiness-sha256', required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1' and sha(args.readiness) == args.readiness_sha256,
         'Exact coordinator lease/readiness required')
    out = args.output_dir.resolve()
    need(not out.exists() and (ROOT / 'artifacts') in out.parents, 'Fresh external diagnostic directory required')
    out.mkdir(parents=True)
    started = time.monotonic()
    result = dict(schema='godzilla-source4-four-row-packed-corner-attribution-v1', measurement_completed=False)
    try:
        result, arrays = measure(read(args.readiness))
        archive = out / 'packed-corner-attribution.npz'
        np.savez_compressed(archive, **arrays)
        result.update(archive_path=str(archive), archive_sha256=sha(archive), helper_sha256=sha(__file__))
    except BaseException:
        result['exception'] = traceback.format_exc()
        raise
    finally:
        result['elapsed_seconds'] = time.monotonic() - started
        (out / 'packed-corner-attribution.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
