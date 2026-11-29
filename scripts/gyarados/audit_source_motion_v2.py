"""Full source642-quarter Idle/slither loop/ground/soft-vs-rigid study.

Optional physical native-scale/s16 comparison requires a separately pinned
actual neutral33 fit. No emitted motion/model, cache, constructor or GPU claim.
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.gyarados import source_motion as S


def main():
    S.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-dir', type=Path, required=True)
    p.add_argument('--author-sha256', required=True)
    p.add_argument('--fit-dir', type=Path)
    p.add_argument('--fit-sha256')
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source_dir, output = a.source_dir.resolve(), a.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='gyarados-full642-source-motion-ground-loop-surface-study-v1',
        pass_source_checks=False, native_scaled_comparison_executed=False,
        native_animation_exported=False, native_animation_qualified=False, installed=False, rows=[], failures=[])
    def save():
        (output / 'source-motion-audit.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    try:
        import bpy
        import numpy as np
        from scripts.gyarados.recover_source_rig import mesh_record, bone_record
        author_path = source_dir / 'authoring.json'
        author = S.read(author_path)
        S.need(S.sha(author_path) == a.author_sha256 and author['pass_source_author'] and
               author['helper_sha256'] == S.sha(ROOT / 'scripts/gyarados/author_source_motion.py') and
               author['support_helper_sha256'] == S.sha(S.__file__) and
               author['original_scene_sha256'] == S.SOURCE and S.sha(author['candidate']) == author['candidate_sha256'],
               'Actual passed source-only author/readback receipt and exact helpers required')
        S.need((a.fit_dir is None) == (a.fit_sha256 is None), 'Both actual fit arguments or neither required')
        fit, payload = None, None
        if a.fit_dir is not None:
            from scripts.gyarados import source_motion_fit_v2 as F
            fit, payload = F.load(a.fit_dir.resolve(), a.fit_sha256)
        bpy.ops.wm.open_mainfile(filepath=str(Path(author['candidate']).resolve()), load_ui=False)
        S.need(S.digest(S.original_records(bpy)) == author['original_records_sha256'] and
               S.actions_record(bpy) == author['all_Actions'] and S.image_records(bpy) == author['all_original_packed_images'],
               'Actual original assets, source pixels or four new Actions changed')
        plan_path = ROOT / 'artifacts/gyarados/native-plan-20261128/v1/contract.json'
        S.need(S.sha(plan_path) == S.PLAN, 'Actual source33 ancestry mapping changed')
        plan = S.read(plan_path)
        reference = S.original_records(bpy)
        for subject in S.SUBJECTS:
            rig, actor = (bpy.data.objects[S.SUBJECTS[subject][key]] for key in ('rig', 'mesh'))
            original = reference['source62' if subject == 'soft62' else 'provisional33']
            S.need(mesh_record(actor) == original['mesh'] and bone_record(rig) == original['bones'],
                   'New source motion copy changed source ancestry/UV/weights/geometry')
            rig.hide_set(False)
            actor.hide_set(False)
        owners = []
        rigid_actor = bpy.data.objects[S.SUBJECTS['rigid33']['mesh']]
        groups = {g.index: g.name for g in rigid_actor.vertex_groups}
        for vertex in rigid_actor.data.vertices:
            weights = [(groups[g.group], g.weight) for g in vertex.groups if g.weight > 1e-6]
            S.need(len(weights) == 1 and abs(weights[0][1] - 1) <= 1e-6, 'Rigid comparison owner row changed')
            owners.append(int(weights[0][0][6:]))
        owners = np.asarray(owners)
        conversion = np.asarray(payload['authoring_world_to_native_model']) if payload else None
        inverse_conversion = np.linalg.inv(conversion) if payload else None
        packed_positions = np.asarray(payload['source_vertex_native_local_s16']) if payload else None
        inverse_bind_source = {joint['index']: np.linalg.inv(np.asarray(joint['original_selected_source_frame_world']))
            for joint in payload['joints']} if payload else {}
        max_error, max_vertical, loop_error = 0., 0., 0.
        low, high = np.full(3, np.inf), np.full(3, -np.inf)
        first_pose = {}
        for slot, clip in S.CLIPS.items():
            rigs = {subject: S.assign(bpy, subject, slot) for subject in S.SUBJECTS}
            first_points, first_quarter, penultimate = {}, {}, {}
            for quarter in range(clip['duration'] * 4 + 1):
                tick = quarter / 4
                bpy.context.scene.frame_set(math.floor(tick), subframe=tick % 1)
                bpy.context.view_layer.update()
                soft, rigid = (np.asarray(S.vertices(bpy, bpy.data.objects[S.SUBJECTS[subject]['mesh']]))
                    for subject in ('soft62', 'rigid33'))
                low = np.minimum(low, np.minimum(soft.min(0), rigid.min(0)))
                high = np.maximum(high, np.maximum(soft.max(0), rigid.max(0)))
                row = dict(slot=slot, tick=tick, actual_source_vertices=2940, full_source_faces=5598,
                    maximum_soft_vs_rigid_source_world=float(np.linalg.norm(soft - rigid, axis=1).max()),
                    RMS_soft_vs_rigid_source_world=float(np.sqrt(np.mean(np.sum((soft - rigid) ** 2, axis=1)))))
                matrices = {subject: [np.asarray(b.matrix).copy() for b in rigs[subject].pose.bones]
                    for subject in S.SUBJECTS}
                if quarter == 0:
                    first_points = dict(soft=soft.copy(), rigid=rigid.copy())
                    first_pose[slot] = matrices
                if quarter == 1:
                    first_quarter = dict(soft=soft.copy(), rigid=rigid.copy())
                if quarter == clip['duration'] * 4 - 1:
                    penultimate = dict(soft=soft.copy(), rigid=rigid.copy())
                vertical = float(np.abs(soft[:, 2] - first_points['soft'][:, 2]).max())
                row['source_vertical_drift_world'] = vertical
                row['minimum_source_belly_z_world'] = float(soft[:, 2].min())
                max_error = max(max_error, row['maximum_soft_vs_rigid_source_world'])
                max_vertical = max(max_vertical, vertical)
                failures = []
                if vertical > .0002:
                    failures.append('source_yaw_belly_height_drift_exceeds_existing_rest_surface_guard0.0002')
                if payload:
                    size = payload['default_Size']
                    soft_native = (soft @ conversion[:3, :3].T + conversion[:3, 3]) * size
                    rigid_native = (rigid @ conversion[:3, :3].T + conversion[:3, 3]) * size
                    native = np.zeros_like(rigid_native)
                    ortho = 0.
                    for joint in payload['joints']:
                        index = joint['index']
                        posed = np.asarray(rigs['rigid33'].matrix_world @ rigs['rigid33'].pose.bones['joint_' + str(index).zfill(2)].matrix)
                        current = conversion @ posed @ inverse_bind_source[index] @ inverse_conversion @ np.asarray(joint['bind_world_native'])
                        ortho = max(ortho, float(np.abs(current[:3, :3].T @ current[:3, :3] - np.eye(3)).max()))
                        selected = owners == index
                        packed = packed_positions[selected]
                        native[selected] = (packed @ current[:3, :3].T + current[:3, 3]) * size
                    total = float(np.linalg.norm(native - soft_native, axis=1).max())
                    motion = float(np.linalg.norm(rigid_native - soft_native, axis=1).max())
                    source_floor, fitted_floor = float(soft_native[:, 1].min()), float(native[:, 1].min())
                    row.update(actual_default_Size_applied_once=size, maximum_soft_vs_s16_fit_physical_native=total,
                        maximum_soft_vs_unquantized_rigid_physical_native=motion, maximum_rigid_matrix_error=ortho,
                        source_belly_floor_physical_native=source_floor, fitted_belly_floor_physical_native=fitted_floor,
                        grounded_sliding_contact=True, emitted_native_codec_not_involved=True)
                    if total > 2. or motion > 2.:
                        failures.append('full_surface_2_physical_native_bound')
                    if max(abs(source_floor), abs(fitted_floor)) > 2.:
                        failures.append('grounded_belly_2_physical_native_bound')
                    if ortho > .003:
                        failures.append('rigid_matrix0.003_bound')
                if quarter == clip['duration'] * 4:
                    loop = max(float(np.abs(a - b).max()) for subject in S.SUBJECTS
                        for a, b in zip(first_pose[slot][subject], matrices[subject]))
                    row['loop_matrix_error_source'] = loop
                    row['loop_surface_gap_source'] = float(max(np.linalg.norm(soft - first_points['soft'], axis=1).max(),
                        np.linalg.norm(rigid - first_points['rigid'], axis=1).max()))
                    row['loop_finite_quarter_velocity_jump_source_per_tick'] = float(max(
                        np.linalg.norm(((last - penultimate[label]) - (first_quarter[label] - first_points[label])) * 4, axis=1).max()
                        for label, last in [('soft', soft), ('rigid', rigid)]))
                    loop_error = max(loop_error, loop, row['loop_surface_gap_source'])
                    if max(loop, row['loop_surface_gap_source']) > .0002:
                        failures.append('source_loop_existing_rest_surface_guard0.0002')
                if failures:
                    result['failures'].append(dict(slot=slot, tick=tick, failed_guards=failures, actual=row))
                result['rows'].append(row)
            save()
        join = max(float(np.abs(a - b).max()) for subject in S.SUBJECTS
            for a, b in zip(first_pose['IDLE'][subject], first_pose['WALK'][subject]))
        if join > .0002:
            result['failures'].append(dict(failed_guards=['source_Idle_Walk_neutral_join0.0002'], actual=join))
        S.need(len(result['rows']) == 642, 'All642 actual quarters required')
        S.need(S.digest(S.original_records(bpy)) == author['original_records_sha256'] and
               S.actions_record(bpy) == author['all_Actions'] and S.image_records(bpy) == author['all_original_packed_images'] and
               S.sha(author['candidate']) == author['candidate_sha256'], 'Read-only motion audit changed original assets/source')
        result.update(pass_source_checks=not result['failures'], actual_quarter_rows=642,
            actual_vertex_pair_observations=642 * 2940, unchanged_full5598_corresponding_triangle_surfaces=True,
            maximum_soft_vs_rigid_source_world=max_error, maximum_vertical_source_drift=max_vertical,
            maximum_source_loop_gap=loop_error, source_Idle_Walk_neutral_join=join,
            source_world_bounds=[low.tolist(), high.tolist()],
            actual_author_sha256=a.author_sha256, actual_source_sha256=author['candidate_sha256'],
            helper_sha256=S.sha(__file__), support_helper_sha256=S.sha(S.__file__),
            native_scaled_comparison_executed=payload is not None, actual_neutral_fit_sha256=a.fit_sha256,
            full_surface_2_physical_native_fit_bound_passed=not result['failures'] if payload else False,
            source_unit_surface_error_measured_without_native_acceptance=payload is None,
            boundaries=['Full5598 topology/UV/weights/pixels/ancestry exact; all2940 corresponding vertices cover the shared piecewise-linear triangle surfaces',
                'Ground slither is in-place sliding belly contact; no planted feet, root speed, native kinetics or callback assumed',
                'Soft62 source and selected33 rigid approximation are distinct; source-unit metrics alone do not establish native bounds',
                'Optional fit comparison uses actual reviewed33 bind and signed16 positions at actual defaultSize once; it is not emitted native playback',
                'Actual native codec, tiles/cache/File, collision/constructor/heap/GPU/female matched UV binding/gameplay remain pending'])
        save()
        S.need(not result['failures'], 'Actual source/optional fitted comparison failed; preserve all recorded rows')
        print(json.dumps(dict(pass_source_checks=True, quarters=642, scaled_comparison=payload is not None, native_animation_qualified=False)), flush=True)
    except BaseException:
        result['exception'] = traceback.format_exc()
        (output / 'exception.txt').write_text(result['exception'], encoding='utf-8')
        save()
        raise


if __name__ == '__main__':
    main()
