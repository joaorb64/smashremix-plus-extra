"""Append a sign-continuous finite Action copy; preserve both saved V1 references."""
import argparse
import copy
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.trex.rotary_motion_v2 import *

JSON_GUARD_WITNESS = "011d618e4c93e71f54d97a92f7ff8697187e385980eb4717ee44de0de192f743"


def curve_record(curve):
    return dict(path=curve.data_path, index=curve.array_index, extrapolation=curve.extrapolation,
        mute=curve.mute, lock=curve.lock, auto_smoothing=curve.auto_smoothing,
        color_mode=curve.color_mode, color=list(curve.color), sampled_points=[list(k.co) for k in curve.sampled_points],
        group=curve.group.name if curve.group else None, modifiers=[m.type for m in curve.modifiers],
        keys=[dict(co=list(k.co), left=list(k.handle_left), right=list(k.handle_right), interpolation=k.interpolation,
            left_type=k.handle_left_type, right_type=k.handle_right_type, easing=k.easing, type=k.type,
            amplitude=k.amplitude, back=k.back, period=k.period) for k in curve.keyframe_points])


def action_details(action):
    return dict(curves=[curve_record(c) for c in curves(action)],
        markers=[(m.name, m.frame) for m in action.pose_markers], fake_user=action.use_fake_user,
        properties={k: action[k] for k in action.keys()})


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.output = args.output.resolve(); args.output.mkdir(parents=True, exist_ok=False)
    result = dict(schema=REPAIR_SCHEMA, repair_schema=REPAIR_SCHEMA, saved_readback_passed=False,
        installed=False, native_fit_accepted=False, rotary_key_and_handle_signs_only=False)
    try:
        import bpy
        old, witness = previous_evidence()
        container_path = ROOT / 'artifacts/trex/source-motion-v2/guard-diagnosis-v1/guard-diagnosis.json'
        container = read(container_path)
        need(sha(container_path) == JSON_GUARD_WITNESS and container['diagnosis_completed'] and
            container['all_original_two_Action_fingerprints_exact'] and container['all_asset_keys_lengths_and_scalar_values_exact'] and
            container['JSON_roundtrip_assets_exact'] and container['representation_changes_are_tuple_to_JSON_list_only'] and
            not container['value_or_schema_differences'] and container['actual_assets_JSON_SHA256'] == container['saved_assets_JSON_SHA256'] and
            container['helper_sha256'] == sha(ROOT / 'scripts/trex/diagnose_repair_source_guard_v1.py') and
            container['original_candidate_sha256'] == OLD_CANDIDATE and not container['source_saved'] and not container['source_changed'],
            'Actual read-only4558 tuple-to-JSON-list witness required; no asset/scalar/Action normalization')
        proof, bench, ledger = baseline(ROOT / 'artifacts/trex/source-rig-v1', ROOT / 'artifacts/trex/native33-feasibility-v2')
        bpy.ops.wm.open_mainfile(filepath=old['candidate'], load_ui=False)
        scene = SourceScene(proof, bench, ledger)
        rig = scene.rig
        need((bpy.context.scene.render.fps, bpy.context.scene.render.fps_base) == (60, 1.) and
            len(bpy.data.actions) == 2 and len(rig.data.bones) == 43 and len(scene.positive) == 35 and len(scene.muzzles) == 5,
            'Actual saved60/1 source43/35skin/five guns/two reference Actions required')
        references = {a.name: action_fingerprint(a) for a in bpy.data.actions}
        need(references == {r['action']: r['sha256'] for r in old['source43_actions'].values()} and json.loads(json.dumps(assets(), allow_nan=False)) == old['preserved_assets'],
            'Saved V1 source geometry/UV/skin/pixels/Actions changed')
        old_details = {a.name: digest(action_details(a)) for a in bpy.data.actions}
        before = assets()
        rotation_modes = {b.name: b.rotation_mode for b in rig.pose.bones}
        original = bpy.data.actions[old['source43_actions']['FIVE_GUN']['action']]
        need(ACTION not in bpy.data.actions, 'Append only; repaired finite Action already exists')
        bones = [b.name for b in rig.pose.bones]
        def integer_matrices(action):
            rig.animation_data.action = action; rig.animation_data.action_slot = action.slots[0]
            basis, world = [], []
            for tick in range(97):
                bpy.context.scene.frame_set(tick); bpy.context.view_layer.update()
                basis.append([np.asarray(rig.pose.bones[n].matrix_basis, np.float32).copy() for n in bones])
                world.append([np.asarray(rig.matrix_world @ rig.pose.bones[n].matrix, np.float32).copy() for n in bones])
            return np.asarray(basis), np.asarray(world)
        original_basis, original_world = integer_matrices(original)
        repaired = original.copy(); repaired.name = ACTION; repaired.use_fake_user = True
        expected = copy.deepcopy(action_details(original)); signs = {}; changed = []
        lookup = {(c.data_path, c.array_index): c for c in curves(repaired)}
        for name in ('TrexRotaryL_Spin', 'TrexRotaryR_Spin'):
            path = f'pose.bones["{name}"].rotation_quaternion'
            table = [lookup[path, i] for i in range(4)]
            need(all(not c.modifiers and [float(k.co.x) for k in c.keyframe_points] == list(range(97)) and
                all(k.interpolation == 'LINEAR' for k in c.keyframe_points) for c in table), 'Exact saved97 linear quaternion keys required')
            raw = np.asarray([[table[i].keyframe_points[t].co.y for i in range(4)] for t in range(97)])
            need(np.array_equal(raw, np.asarray(witness['bones'][name]['actual_saved_keys'])), 'Actual saved rotor keys differ from installed witness')
            lifted = raw.copy(); flipped = []
            for tick in range(1, 97):
                if float(lifted[tick-1] @ raw[tick]) < 0:
                    lifted[tick] = -raw[tick]; flipped.append(tick)
            need(np.all(np.sum(lifted[:-1] * lifted[1:], axis=1) >= 0), 'Saved hemisphere lift is not continuous')
            signs[name] = dict(negated_key_ticks=flipped, integer_key_positions_unchanged=True,
                actual_negative_dot_intervals=witness['bones'][name]['negative_key_dot_intervals'])
            for tick in flipped:
                for curve in table:
                    key = curve.keyframe_points[tick]
                    key.co.y = -key.co.y
            # LINEAR interpolation does not use handles. Retain their exact
            # declared sign transform too, without an AUTO-handle recalculation.
            for tick in flipped:
                for curve in table:
                    source_curve = next(c for c in expected['curves'] if c['path'] == path and c['index'] == curve.array_index)
                    row = source_curve['keys'][tick]
                    key = curve.keyframe_points[tick]
                    key.handle_left = (row['left'][0], -row['left'][1])
                    key.handle_right = (row['right'][0], -row['right'][1])
                    row['co'][1] = -row['co'][1]; row['left'][1] = -row['left'][1]; row['right'][1] = -row['right'][1]
                    changed.append((name, tick, curve.array_index))
        repaired.update_tag()
        need(action_details(repaired) == expected, 'Repair changed something beyond exact two-rotor key/handle signs')
        repaired_basis, repaired_world = integer_matrices(repaired)
        need(np.array_equal(repaired_basis, original_basis) and np.array_equal(repaired_world, original_world),
            'A preserved integer43-bone source basis/world matrix changed')
        need(assets() == before and all(digest(action_details(bpy.data.actions[n])) == h for n, h in old_details.items()),
            'Repair changed original two Actions or43/35skin/geometry/UV/pixels')
        actions = {slot: dict(row) for slot, row in old['source43_actions'].items()}
        actions['FIVE_GUN'].update(action=ACTION, sha256=action_fingerprint(repaired))
        rig.animation_data.action = bpy.data.actions[SPECS['IDLE']['action']]
        rig.animation_data.action_slot = rig.animation_data.action.slots[0]
        bpy.context.scene.frame_set(0); bpy.context.view_layer.update()
        candidate = args.output / 'trex-five-gun-source-motion.blend'
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate), relative_remap=False)
        bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
        scene = SourceScene(proof, bench, ledger); rig = scene.rig
        need((bpy.context.scene.render.fps, bpy.context.scene.render.fps_base) == (60, 1.) and
            len(bpy.data.actions) == 3 and len(scene.positive) == 35 and len(scene.muzzles) == 5 and assets() == before and
            {b.name: b.rotation_mode for b in rig.pose.bones} == rotation_modes and
            all(digest(action_details(bpy.data.actions[n])) == h for n, h in old_details.items()) and
            action_details(bpy.data.actions[ACTION]) == expected and tuple(bpy.data.actions[ACTION].frame_range) == (0., 96.),
            'Saved readback changed source clock/43rig/35skin/five guns/three Actions or exact repair domain')
        read_basis, read_world = integer_matrices(bpy.data.actions[ACTION])
        need(np.array_equal(read_basis, original_basis) and np.array_equal(read_world, original_world),
            'Saved readback changed an original integer43-bone basis/world matrix')
        matrix_archive = args.output / 'original-repaired-integer43-matrices.npz'
        np.savez_compressed(matrix_archive, original_basis=original_basis, original_world=original_world,
            repaired_basis=read_basis, repaired_world=read_world)
        need(sha(old['candidate']) == OLD_CANDIDATE and all(sha(p) == h for p, h in proof['original_files'].items()),
            'Fresh repair changed original saved source/reference bytes')
        result.update(json_container_guard_witness_sha256=JSON_GUARD_WITNESS, saved_readback_passed=True, rotary_key_and_handle_signs_only=True, candidate=str(candidate), candidate_sha256=sha(candidate),
            source_parent_author_sha256=OLD_AUTHOR, source_parent_candidate_sha256=OLD_CANDIDATE,
            actual_quaternion_witness_sha256=WITNESS, preserved_first_failed866_sha256=FAILED866,
            retained_FPS9_readiness_sha256=FPS_READY, actual_source_Actions=3, retained_original_Actions=references,
            retained_original_Action_details_SHA256=old_details, source43_actions=actions, source43_sha256=SOURCE_SHA,
            source43_proof_sha256=SOURCE_PROOF, original139_benchmark_sha256=BENCHMARK,
            original139_within_native2_bound=False, preserved_assets=before, source_bones=43, positive_skin_roles=35,
            visible_triangles=2526, original_full1650_reference_preserved=True, source_fps=60,
            saved_scene_clock=dict(fps=60, fps_base=1.), saved_action_tick_ranges=old['saved_action_tick_ranges'],
            maximum_integer43_basis_error=0., maximum_integer43_world_error=0., actual_integer_pose_pairs=97,
            integer43_matrix_archive_sha256=sha(matrix_archive), repaired_signs=signs, changed_rotor_key_components=len(changed),
            all_original43_rotation_modes_exact=rotation_modes,
            actual_five_muzzles=old['actual_five_muzzles'], physical_muzzle_selectors=old['physical_muzzle_selectors'],
            measured_actual_rotary_local_spin_axes=old['measured_actual_rotary_local_spin_axes'],
            independent_rotary_turns=old['independent_rotary_turns'], proposed_shot_markers=SHOTS,
            helper_sha256=sha(__file__), design_helper_sha256=sha(ROOT / 'scripts/trex/source_motion.py'),
            successor_binding_helper_sha256=sha(ROOT / 'scripts/trex/rotary_motion_v2.py'),
            source866_physical_rigid_winding_and_full_movies_pending=True, projectile_spawn_or_damage_or_callback_installed=False)
        validate_successor(result); validate_saved_actions(bpy, result)
    except BaseException:
        result['saved_readback_passed'] = False
        result['rotary_key_and_handle_signs_only'] = False
        result['exception'] = traceback.format_exc()
        (args.output / 'exception.txt').write_text(result['exception'], encoding='utf-8')
        raise
    finally:
        (args.output / 'authoring.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
