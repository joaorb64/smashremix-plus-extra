"""Held read-only original32 -> existing own28 breath transport measurement.

Actual source578 and complete-source visual/root receipts must be pinned in a
named successor before execution. No scene, packet, model, binding or actor
state is written. Continuous frame transport is not native LUT/codec proof.
"""
import argparse
import importlib.util
import json
import math
import os
from pathlib import Path
import sys
import traceback

import bpy
import numpy as np

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'Pipfile').is_file())
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import jointanim as JA

from scripts.godzilla.atomic_coherent_data_v1 import authority,NEGATIVE_SHA,NEGATIVE_ROOT_SHA,GROUPS,INTERNAL
SOURCE_HELPER=ROOT/'scripts/godzilla/atomic_coherent_source_v2.py'
AUTHOR=None
AUTHOR_SHA=None
FIT=ROOT/'artifacts/godzilla/native-axis-fit-v3/native-fit-study.json'
FIT_SHA='58cf86f343cdf0dd9c87217328e06b129997b198a32c1747f08ea0b8eb99b424'
PROTECTED={5,14,27}
ALIASES={28:1,29:2,30:3,31:4}
WORLD_BOUND=2.
OWNED_OUTPUT=None


def need(value, message):
    if not value:
        raise ValueError(message)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def sha(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def import_source():
    sys.path.insert(0, str(SOURCE_HELPER.parent))
    spec = importlib.util.spec_from_file_location('godzilla_atomic_original32_frozen_v4', SOURCE_HELPER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def prerequisites(a):
    global AUTHOR,AUTHOR_SHA
    ready=read(a.readiness);authority(ready)
    AUTHOR=a.study_dir/'authoring.json';AUTHOR_SHA=a.author_sha256
    need(isinstance(AUTHOR_SHA,str)and len(AUTHOR_SHA)==64 and sha(AUTHOR)==AUTHOR_SHA and
         ready['actual_source4_author_sha256']==AUTHOR_SHA and
         ready['actual_source4_audit_sha256']==a.source_audit_sha256 and
         ready['actual_source4_audit_root_sha256']==a.source_root_sha256 and
         sha(a.source_audit)==a.source_audit_sha256 and sha(a.source_root_review)==a.source_root_sha256,
         'Held: actual source4 author/full578/root literals required before owner transport')
    author,audit,review=map(read,(AUTHOR,a.source_audit,a.source_root_review))
    need(author['schema']=='godzilla-original32-coherent-source4-author-v2'and author['source_Actions']==4 and
         author['helper_sha256']==sha(SOURCE_HELPER)and
         audit['pass_source_only']and audit['author_sha256']==AUTHOR_SHA and len(audit['rows'])==578 and
         len(audit['joins'])==4 and len(audit['holds'])==50 and
         review['actual_source4_author_sha256']==AUTHOR_SHA and review['actual_source4_audit_sha256']==a.source_audit_sha256 and
         review['accepted_for_coherent_source4_whole_owner_transport_only'],
         'Actual source4 strict scope; source2 visual/negative cannot substitute')
    need(sha(FIT)==FIT_SHA,'Actual source28 fit/helper contracts unchanged')
    return ready


def transform(matrix, points):
    return (matrix @ np.column_stack((points, np.ones(len(points)))).T).T[:, :3]


def pair_distances(points):
    i, j = np.triu_indices(len(points), 1)
    return np.linalg.norm(points[i] - points[j], axis=1), i, j


def measure(a):
    ready = prerequisites(a)
    S = import_source()
    record, actor, rig = S.load_author(AUTHOR.parent, AUTHOR_SHA)
    fit = read(FIT)
    need(record['candidate_sha256'] == read(a.source_audit)['candidate_sha256'], 'Source audit must name this exact saved scene')
    scene = bpy.context.scene
    need((scene.render.fps, scene.render.fps_base) == (60, 1.), 'Keep actual original72/60Hz source clock')
    data = S.anatomy()
    native = fit['joints']
    need(len(native) == 28 and [j['index'] for j in native] == list(range(28)) and
         all(j['parent'] is None or j['parent'] < j['index'] for j in native), 'Complete original own28 hierarchy required')
    C = np.asarray(fit['authoring_to_runtime'], dtype=np.float64)
    need(np.array_equal(C, S.C) and fit['proposed_default_actor_size'] == S.PROPOSED_SIZE == 2.5,
         'Unchanged fourfold axis conversion and separate Size2.5 applied once')
    invC = np.linalg.inv(C)
    binds = np.array([j['bind_world_native'] for j in native], dtype=np.float64)
    inv_binds = np.linalg.inv(binds)
    bind_source = {n: np.array(rig.data.bones[n].matrix_local, dtype=np.float64) for n in data['names']}
    inv_source = {n: np.linalg.inv(m) for n, m in bind_source.items()}
    vertices = np.array([list(v.co) for v in actor.data.vertices], dtype=np.float64)
    owners = np.array([fit['source_owner_to_native_body_joint'][data['names'][i]] for i in data['owners']], dtype=int)
    need(len(vertices) == len(owners) == 1094 and len(actor.data.polygons) == 600 and
         not set(owners) & PROTECTED, 'All selected source vertices/faces/owners; no helper geometry substitution')
    model_positions = transform(C, vertices)
    local = np.array([(inv_binds[o] @ [*p, 1.])[:3] for o, p in zip(owners, model_positions)])
    merged = {i: np.flatnonzero(owners == i) for i in range(28)
              if len({data['names'][data['owners'][k]] for k in np.flatnonzero(owners == i)}) > 1}
    rest_world = model_positions * S.PROPOSED_SIZE
    distances = {i: pair_distances(rest_world[indices]) for i, indices in merged.items()}
    rows, stored_source, stored_fitted, stored_worlds = [], [], [], []
    max_decomposition, previous = 0., {}
    max_group_relative=0.;exact_internal_channels=True
    for slot, name in S.STUDY.items():
        rig.animation_data.action = bpy.data.actions[name]
        previous[slot] = {}
        for q in range(289):
            tick = q / 4
            S.set_time(scene, tick)
            expected = S.world(S.source_cloud(actor))
            frames = {n: np.array(rig.pose.bones[n].matrix, dtype=np.float64) for n in data['names']}
            for names in GROUPS.values():
                group_root=names[0]
                for member in names[1:]:
                    bone=rig.pose.bones[member];neutral=record['neutral_channels'][member]
                    need(list(bone.location)==neutral['location']and list(bone.rotation_quaternion)==neutral['rotation']and
                         list(bone.scale)==neutral['scale'],'Collapsed member source channels must remain exactly neutral '+str((slot,tick,member)))
                    relative=np.linalg.inv(frames[group_root])@frames[member]
                    bind_relative=np.linalg.inv(bind_source[group_root])@bind_source[member]
                    error=float(np.abs(relative-bind_relative).max());max_group_relative=max(max_group_relative,error)
                    need(error<=2e-5,'Coherent group bind-relative frame changed beyond original local bound '+str((slot,tick,member,error)))
            skin = {n: C @ frames[n] @ inv_source[n] @ invC for n in data['names']}
            targets, decomposed = [], []
            for j in native:
                i, parent = j['index'], j['parent']
                if i in PROTECTED:
                    # Stored native local TRS is authoritative; Blender's helper
                    # matrix roundtrip is explicitly not a replacement.
                    local_matrix = JA.matrix(j['bind_local_values'])
                    target = local_matrix if parent is None else targets[parent] @ local_matrix
                else:
                    need(j['source_anchor'] in skin, 'Actual named source anchor required for every nonhelper')
                    target = skin[j['source_anchor']] @ binds[i]
                    local_matrix = target if parent is None else np.linalg.inv(targets[parent]) @ target
                values = JA.decompose(local_matrix, previous[slot].get(i))
                residual = float(np.max(np.abs(JA.matrix(values) - local_matrix)))
                need(residual <= 2e-5, 'Source transport requires unsupported shear/TRS projection: ' + str((slot, tick, i, residual)))
                max_decomposition = max(max_decomposition, residual)
                previous[slot][i] = values
                decomposed.append(values)
                targets.append(target)
            targets = np.array(targets)
            fitted = np.array([(targets[o] @ [*p, 1.])[:3] for o, p in zip(owners, local)]) * S.PROPOSED_SIZE
            errors = np.linalg.norm(fitted - expected, axis=1)
            worst = int(errors.argmax())
            rigid_limits = {}
            for body, indices in merged.items():
                posed_distance, ii, jj = pair_distances(expected[indices])
                changed = np.abs(posed_distance - distances[body][0])
                k = int(changed.argmax())
                rigid_limits[str(body)] = dict(max_pair_distance_change_world=float(changed[k]),
                    necessary_max_vertex_error_lower_bound_world=float(changed[k] / 2),
                    original_vertex_pair=[int(indices[ii[k]]), int(indices[jj[k]])],
                    proves_existing_single_rigid_owner_cannot_meet_world2=bool(changed[k] > 2 * WORLD_BOUND))
            rows.append(dict(slot=slot, tick=tick, ideal_anchor_transport_total_world=float(errors[worst]),
                worst_vertex=worst, native_body_owner=int(owners[worst]),
                actual_original_source_owner=data['names'][int(data['owners'][worst])],
                per_body_max_world={str(i): float(errors[owners == i].max()) for i in sorted(set(owners))},
                fixed_root_skin_error=float(np.max(np.abs(skin['root'] - np.eye(4)))),
                source_floor_world=float(expected[:, 1].min()), fitted_floor_world=float(fitted[:, 1].min()),
                foot_source_fit_world=float(np.linalg.norm(fitted[data['foot_indices']] - expected[data['foot_indices']], axis=1).max()),
                merged_owner_rigid_distance_lower_bounds=rigid_limits))
            stored_source.append(expected)
            stored_fitted.append(fitted)
            stored_worlds.append(targets)
    need(len(rows) == 578 and len(stored_source) == len(stored_fitted) == len(stored_worlds) == 578, 'Both complete original source72 quarter domains required')
    need(S.digest(S.asset_state(actor, rig)) == S.digest(record['protected_assets']) and
         S.actions() == dict(record['preserved_old_Actions'], **record['new_Actions']),
         'Read-only retarget measurement must preserve original source assets and exact two Action records')
    for table in ('helper_sha256', 'actual_input_RAW_sha256'):
        for path, digest in ready[table].items():
            need(sha(ROOT / path) == digest, 'Input changed during read-only measurement: ' + path)
    a.output_dir.mkdir(parents=True, exist_ok=False)
    archive = a.output_dir / 'native28-source-transport.npz'
    np.savez_compressed(archive, source_world=np.array(stored_source), fitted_world=np.array(stored_fitted),
                        native_target_world=np.array(stored_worlds), native_owners=owners,
                        source_local_positions=vertices, native_float_local_positions=local)
    unsupported = [r for r in rows if r['ideal_anchor_transport_total_world'] > WORLD_BOUND]
    impossible = [dict(slot=r['slot'], tick=r['tick'], native_body=int(body), **v)
                  for r in rows for body, v in r['merged_owner_rigid_distance_lower_bounds'].items()
                  if v['proves_existing_single_rigid_owner_cannot_meet_world2']]
    result = dict(schema='godzilla-coherent-source4-native28-atomic-transport-measurement-v1', measurements_completed=True,
        source_only=True, actual_author_sha256=AUTHOR_SHA, actual_source578_sha256=a.source_audit_sha256,
        actual_source_root_sha256=a.source_root_sha256, actual_full_source_visual_sha256=None,
        actual_source2_negative_sha256=NEGATIVE_SHA,actual_negative_root_sha256=NEGATIVE_ROOT_SHA,
        all_internal_source_channels_exact_neutral=exact_internal_channels,maximum_group_bind_relative_frame_error=max_group_relative,
        source_vertices=1094, source_faces=600, original_source_joints=32, native_body_joints=28,
        source_rows=578, both_periods=72, source_fps=60, actual_actor_Size_applied_once=2.5,
        source_to_runtime=C.tolist(), rows=rows, actual_source_owner_collapse=fit['source_owner_to_native_body_joint'],
        existing_source_anchors={str(j['index']): j['source_anchor'] for j in native},
        original_stored_helpers_5_14_27_preserved=True, aliases_are_render_only_NULL_with_no_deformation_role=ALIASES,
        maximum_local_TRS_reconstruction_error=max_decomposition,
        maximum_ideal_anchor_transport_world_error=max(r['ideal_anchor_transport_total_world'] for r in rows),
        failed_anchor_transport_rows=len(unsupported), rigorous_existing_rigid_owner_counterexamples=impossible,
        no_counterexample_is_not_a_feasibility_proof=True,
        pair_lower_bound_applies_to_single_rigid_transform_without_scale_or_geometry_change=True,
        source_to_existing28_continuous_anchor_transport_meets_world2=not unsupported,
        unquantized_continuous_reference_not_native_LUT_or_codec=True,
        archive_sha256=sha(archive), helper_sha256=sha(__file__),
        actual_two_packets=None, codec=None, emitted_surface=None, native_File=None, native_player=None,
        hurtboxes=None, native_muzzle=None, firing=None, effects=None, contact=None, physics=None, installed=False, GPU=False)
    (a.output_dir / 'native28-source-transport.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    need(not unsupported and not impossible,'Actual coherent source4 owner transport/world2 failed; preserve every row and counterexample')


def main():
    global OWNED_OUTPUT
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Root existing sole heavy lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--readiness', type=Path, required=True)
    p.add_argument('--source-audit', type=Path, required=True)
    p.add_argument('--source-root-review', type=Path, required=True)
    p.add_argument('--study-dir',type=Path,required=True)
    p.add_argument('--author-sha256',required=True)
    p.add_argument('--source-audit-sha256',required=True)
    p.add_argument('--source-root-sha256',required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    need(not a.output_dir.exists(), 'Preserve every old attempt; fresh diagnostic output required')
    OWNED_OUTPUT = a.output_dir
    measure(a)


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        traceback.print_exc()
        if OWNED_OUTPUT is not None:
            try:
                OWNED_OUTPUT.mkdir(parents=True, exist_ok=True)
                (OWNED_OUTPUT / 'exception.txt').write_text(traceback.format_exc(), encoding='utf-8')
            except BaseException:
                traceback.print_exc()
        raise
