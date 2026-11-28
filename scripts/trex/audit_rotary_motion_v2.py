"""Measure selected source takes independently of rejected arbitrary native33 poses."""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.trex.rotary_motion_v2 import *


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator sole existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source-study', 'benchmark-dir', 'motion-dir', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--author-sha256', required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='trex-selected-threeAction-two-takes-quarter866-measurement-v2', measurements_completed=False,
        source_physical_pass=False, selected_rigid35_and31_within_native2=False,
        arbitrary139_benchmark_within_native2=False, native_exported=False, installed=False, rows=[])
    try:
        import bpy
        from mathutils import Matrix, Quaternion, Vector
        proof, bench, ledger = baseline(args.source_study, args.benchmark_dir)
        author_path = args.motion_dir / 'authoring.json'
        author = read(author_path)
        validate_successor(author)
        need(sha(author_path) == args.author_sha256 and author['saved_readback_passed'] and
             author['source43_sha256'] == SOURCE_SHA and author['original139_benchmark_sha256'] == BENCHMARK and
             sha(author['candidate']) == author['candidate_sha256'] and author['design_helper_sha256'] == sha(ROOT / 'scripts/trex/source_motion.py'),
             'Actual saved two-take source43 author proof required')
        bpy.ops.wm.open_mainfile(filepath=author['candidate'], load_ui=False)
        source = SourceScene(proof, bench, ledger)
        validate_saved_actions(bpy, author)
        need(digest(assets()) == digest(author['preserved_assets']), 'Actual source43/body/UV/35skin/pixels changed')
        maxima = dict(analytic=0., original35_rigid=0., proposed31_rigid=0., merge_delta=0., foot_source=0., return_basis=0., rotary_centerline_source=0.)
        floor_min = 0.
        packed_source, packed_rigid35, packed_rigid31, muzzle_archive = [], [], [], []
        for slot, spec in SPECS.items():
            action = bpy.data.actions[spec['action']]
            need(action_fingerprint(action) == author['source43_actions'][slot]['sha256'], 'Actual source Action changed')
            source.rig.animation_data.action = action
            source.rig.animation_data.action_slot = action.slots[0]
            bpy.context.scene.frame_set(0)
            first = {b.name: np.asarray(b.matrix_basis).copy() for b in source.rig.pose.bones}
            previous = {name: Quaternion((1, 0, 0, 0)) for name in source.axes}
            spin_angles = {name: 0. for name in source.axes}
            for quarter in range(spec['duration'] * 4 + 1):
                tick = quarter / 4
                bpy.context.scene.frame_set(quarter // 4, subframe=(quarter % 4) / 4)
                bpy.context.view_layer.update()
                actual, evaluated = source.cloud()
                deform = {name: source.rig_world @ np.asarray(source.rig.pose.bones[name].matrix) @ source.inverse[name] @ source.inverse_rig_world for name in source.positive}
                full, rigid35, rigid31 = [], [], []
                for row in ledger:
                    point = [*row['original_world_point'], 1.]
                    full.append(sum((w * (deform[n] @ point)[:3] for n, w in row['original_weights']), np.zeros(3)))
                    rigid35.append((deform[row['original_dominant_owner']] @ point)[:3])
                    rigid31.append((deform[row['proposed_rigid_owner']] @ point)[:3])
                full, rigid35, rigid31 = map(np.asarray, (full, rigid35, rigid31))
                values = dict(analytic=float(np.linalg.norm(actual - full, axis=1).max()) * source.scale,
                    original35_rigid=float(np.linalg.norm(actual - rigid35, axis=1).max()) * source.scale,
                    proposed31_rigid=float(np.linalg.norm(actual - rigid31, axis=1).max()) * source.scale,
                    merge_delta=float(np.linalg.norm(rigid35 - rigid31, axis=1).max()) * source.scale,
                    foot_source=max(float(np.linalg.norm(actual[ids] - source.bind[ids], axis=1).max()) for ids in source.support.values()))
                need(values['analytic'] <= .02, 'Actual Blender/full analytic blended reference disagrees; do not mislabel it native rigid error')
                floor = float(actual[:, 2].min() - source.bind[:, 2].min()) * source.scale
                floor_min = min(floor_min, floor)
                basis_error = max(float(np.abs(np.asarray(b.matrix_basis) - first[b.name]).max()) for b in source.rig.pose.bones)
                if quarter == spec['duration'] * 4 or (slot == 'FIVE_GUN' and tick >= spec['return_tick']):
                    values['return_basis'] = basis_error
                muzzles = source.muzzle_points(evaluated)
                center_error = 0.
                for label in ('Left rotary', 'Right rotary'):
                    row = proof['actual_five_muzzles'][label]
                    bone = source.rig.pose.bones[row['source_bone']]
                    expected = source.rig.matrix_world @ bone.matrix @ Vector(row['bone_local'])
                    center_error = max(center_error, float(np.linalg.norm(np.asarray(muzzles[label]['position']) - np.asarray(expected))))
                values['rotary_centerline_source'] = center_error
                for name, axis in source.axes.items():
                    current = source.rig.pose.bones[name].matrix_basis.to_quaternion()
                    delta = previous[name].conjugated() @ current
                    if delta.w < 0:
                        delta.negate()
                    vector = np.asarray((delta.x, delta.y, delta.z))
                    length = float(np.linalg.norm(vector))
                    angle = 2 * math.atan2(length, delta.w)
                    spin_angles[name] += math.copysign(angle, float(np.dot(vector, axis))) if length > 1e-12 else 0.
                    previous[name] = current.copy()
                for name, value in values.items():
                    maxima[name] = max(maxima[name], value)
                result['rows'].append(dict(slot=slot, tick=tick, actual_all_vertices=1388,
                    maximum_native_errors=values, native_floor_delta=floor, firing=[name for name, ticks in SHOTS.items() if tick in ticks] if slot == 'FIVE_GUN' else []))
                packed_source.append(actual)
                packed_rigid35.append(rigid35)
                packed_rigid31.append(rigid31)
                muzzle_archive.append([[*row['position'], *row['forward']] for row in muzzles.values()])
            if slot == 'FIVE_GUN':
                need(abs(spin_angles['TrexRotaryL_Spin'] - 12 * math.pi) <= 2e-3 and
                     abs(spin_angles['TrexRotaryR_Spin'] + 8 * math.pi) <= 2e-3,
                     'Actual independently sampled rotary turns differ from the original6/-4 design')
                result['actual_source_rotary_angle_integrals'] = spin_angles
        need(len(result['rows']) == 866 and digest(assets()) == digest(author['preserved_assets']), 'Full866 source measurements and protected assets required')
        archive = output / 'full-source35-proposed31-surfaces-and-muzzles.npz'
        np.savez_compressed(archive, actual_source=np.asarray(packed_source), original35_rigid=np.asarray(packed_rigid35),
            proposed31_rigid=np.asarray(packed_rigid31), muzzle_position_direction=np.asarray(muzzle_archive))
        physical = maxima['foot_source'] <= 2e-5 and maxima['return_basis'] <= 2e-5 and floor_min >= -.02 and maxima['rotary_centerline_source'] <= 2e-5
        rigid = max(maxima['original35_rigid'], maxima['proposed31_rigid'], maxima['merge_delta']) <= 2.
        result.update(measurements_completed=True, source_physical_pass=physical, selected_rigid35_and31_within_native2=rigid,
            actual_source_Actions=3, active_source_takes=2, retained_original_Actions=2, actual_quarter_poses=866, all43_bones_35_weights_2526_faces_preserved=True,
            maximum=maxima, minimum_native_floor_delta=floor_min, native_units_per_source_unit=source.scale,
            surface_archive_sha256=sha(archive), source_author_sha256=args.author_sha256,
            candidate_sha256=author['candidate_sha256'], helper_sha256=sha(__file__), owner_ledger_sha256=LEDGER,
            physical_muzzle_selectors=source.muzzles, actual_source_spin_axes=source.axes, source_support_vertex_rows=source.support,
            original139_negative_benchmark_sha256=BENCHMARK, original139_original35_maximum=bench['maximum_original35_role_dominant_skin_error_native'],
            original139_four_merge_maximum=bench['maximum_additional_four_merge_displacement_native'],
            boundaries=['Both original Actions retained; only explicit finite successor binding differs in this unchanged866 audit',
                'Selected newly authored two takes only; no claim that they fix the original arbitrary139 negative benchmark',
                'All1388 actual blended vertices compared independently with original35-dominant and proposed31 rigid counterfactuals at the actual436.649... native ratio',
                'No native quantization/codec/frame/helper/cache/File/weapon/projectile/callback/heap/GPU or gameplay acceptance',
                'Physical muzzle trajectories are actual evaluated front/breech surfaces; no guessed spawn point or borrowed donor body'])
        need(sha(proof['candidate']) == SOURCE_SHA and sha(args.benchmark_dir / 'native33-feasibility.json') == BENCHMARK,
             'Actual original source or negative benchmark changed')
    except BaseException:
        result['exception'] = traceback.format_exc()
        raise
    finally:
        (output / 'source-motion-audit.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
