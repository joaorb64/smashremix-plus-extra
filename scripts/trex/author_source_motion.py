"""Append source-only Idle120 and finite original five-gun take96 to MechAlpha43."""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.trex.source_motion import *


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator sole existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-study', type=Path, required=True)
    parser.add_argument('--benchmark-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='trex-original-source43-two-motion-firstpass-v1', saved_readback_passed=False,
        installed=False, native_fit_accepted=False, proposed_input='Neutral B original tunable design; not bound',
        historical_or_supplied_motion_claim=False)
    try:
        import bpy
        proof, bench, ledger = baseline(args.source_study, args.benchmark_dir)
        bpy.ops.wm.open_mainfile(filepath=proof['candidate'], load_ui=False)
        scene = SourceScene(proof, bench, ledger)
        need(not bpy.data.actions and not scene.rig.animation_data, 'Preserve original no-motion source; append to a fresh candidate only')
        before = assets()
        original_source_scene_clock = dict(fps=bpy.context.scene.render.fps, fps_base=bpy.context.scene.render.fps_base)
        # Only the fresh candidate receives a game-tick clock. The selected
        # no-motion source file and all of its saved bytes stay untouched.
        bpy.context.scene.render.fps = 60
        bpy.context.scene.render.fps_base = 1
        need(max(abs(b.matrix_basis[r][k] - int(r == k)) for b in scene.rig.pose.bones for r in range(4) for k in range(4)) < 1e-7,
             'Actual source reference pose is not identity; no silent rebase')
        initial, evaluated = scene.cloud()
        initial_muzzles = scene.muzzle_points(evaluated)
        need(float(np.linalg.norm(initial - scene.bind, axis=1).max()) < 2e-6, 'Actual source/benchmark bind differs')
        need(all(float(np.linalg.norm(np.asarray(row['position']) - proof['actual_five_muzzles'][name]['world'])) < 2e-5
                 for name, row in initial_muzzles.items()), 'Actual physical muzzle planes differ from source43 proof')
        scene.rig.animation_data_create()
        actions = {}
        for slot, spec in SPECS.items():
            action = bpy.data.actions.new(spec['action'])
            action.use_fake_user = True
            action['trex_original_tunable_game_design'] = True
            action['supplied_game_animation'] = False
            action['native_bound'] = False
            scene.rig.animation_data.action = action
            for tick in range(spec['duration'] + 1):
                bpy.context.scene.frame_set(tick)
                apply_design(scene, slot, tick)
                for bone in scene.rig.pose.bones:
                    for path in ('location', 'rotation_quaternion', 'scale'):
                        bone.keyframe_insert(path, frame=tick, group=bone.name)
            for curve in curves(action):
                curve.extrapolation = 'CONSTANT'
                for key in curve.keyframe_points:
                    key.interpolation = 'LINEAR'
            action.pose_markers.new('LOOP_JOIN' if spec['loop'] else 'RETURN').frame = spec['duration'] if spec['loop'] else spec['return_tick']
            if slot == 'FIVE_GUN':
                for label, ticks in SHOTS.items():
                    for index, tick in enumerate(ticks):
                        action.pose_markers.new(label.replace(' ', '_').upper() + '_SHOT_' + str(index + 1)).frame = tick
                action.pose_markers.new('FINITE_END').frame = spec['duration']
            actions[slot] = dict(spec, sha256=action_fingerprint(action), original_game_design=True)
        def verify_saved_clock_and_ticks():
            render = bpy.context.scene.render
            need((render.fps, render.fps_base) == (60, 1.), 'Saved candidate must map one source frame to one 60Hz game tick')
            channels = {(f'pose.bones["{bone.name}"].{prop}', axis)
                for bone in bpy.data.objects['TrexAuthoringRig43'].pose.bones
                for prop, size in (('location', 3), ('rotation_quaternion', 4), ('scale', 3)) for axis in range(size)}
            ranges = {}
            for slot, spec in SPECS.items():
                action = bpy.data.actions[spec['action']]
                actual = curves(action)
                need(tuple(action.frame_range) == (0., float(spec['duration'])) and len(actual) == len(channels) and
                     {(c.data_path, c.array_index) for c in actual} == channels and
                     all([float(k.co.x) for k in c.keyframe_points] == list(range(spec['duration'] + 1)) for c in actual),
                     'Every original43-bone channel requires its exact complete integer tick range: ' + slot)
                ranges[slot] = dict(first_tick=0, last_tick=spec['duration'], keyed_integer_poses=spec['duration'] + 1,
                    bone_channels=len(actual), game_intervals=spec['duration'])
            return ranges
        actual_tick_ranges = verify_saved_clock_and_ticks()
        scene.rig.animation_data.action = bpy.data.actions[SPECS['IDLE']['action']]
        scene.rig.animation_data.action_slot = scene.rig.animation_data.action.slots[0]
        bpy.context.scene.frame_set(0)
        bpy.context.view_layer.update()
        need(assets() == before, 'New source Actions changed geometry/skin/UV/textures/rest rigs')
        candidate = output / 'trex-five-gun-source-motion.blend'
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate), relative_remap=False)
        bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
        readback = SourceScene(proof, bench, ledger)
        need(len(readback.rig.data.bones) == 43 and len(readback.positive) == 35 and len(readback.muzzles) == 5 and
             verify_saved_clock_and_ticks() == actual_tick_ranges,
             'Saved 60/1 source clock, exact tick ranges, original43 rig/35 weighted roles/five guns differ')
        need(assets() == before and len(bpy.data.actions) == 2 and
             all(action_fingerprint(bpy.data.actions[r['action']]) == r['sha256'] for r in actions.values()),
             'Saved source43/2526/35skin/two Actions readback differs')
        need(sha(proof['candidate']) == SOURCE_SHA and all(sha(p) == h for p, h in proof['original_files'].items()), 'Original source bytes changed')
        result.update(saved_readback_passed=True, candidate=str(candidate), candidate_sha256=sha(candidate),
            helper_sha256=sha(__file__), design_helper_sha256=sha(ROOT / 'scripts/trex/source_motion.py'),
            source43_sha256=SOURCE_SHA, source43_proof_sha256=SOURCE_PROOF, original139_benchmark_sha256=BENCHMARK,
            original139_within_native2_bound=False, original139_maximum_original35_error=bench['maximum_original35_role_dominant_skin_error_native'],
            original139_maximum_four_merge_delta=bench['maximum_additional_four_merge_displacement_native'],
            preserved_assets=before, source_bones=43, positive_skin_roles=35, visible_triangles=2526,
            original_full1650_reference_preserved=True, source43_actions=actions, source_fps=bpy.context.scene.render.fps,
            saved_scene_clock=dict(fps=bpy.context.scene.render.fps, fps_base=bpy.context.scene.render.fps_base),
            original_no_motion_source_scene_clock=original_source_scene_clock, saved_action_tick_ranges=actual_tick_ranges,
            actual_five_muzzles=proof['actual_five_muzzles'], physical_muzzle_selectors=scene.muzzles,
            measured_actual_rotary_local_spin_axes=scene.axes, independent_rotary_turns={'Left': 6, 'Right': -4},
            proposed_shot_markers=SHOTS, projectile_spawn_or_damage_or_callback_installed=False,
            physical_feet_and_full_quarter_skin_audit_pending=True,
            remaining=['Independent quarter physical muzzle/feet/end/loop and full blended vs35-dominant vs31-owner measurement',
                'Full source front/side movies and visual review', 'Original139 rigid/native33 rejection remains; native fit/skin/cache/material/File/callback/projectile gates unresolved'])
    except BaseException:
        result['exception'] = traceback.format_exc()
        raise
    finally:
        (output / 'authoring.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
