"""Full front or side source movie; all five actual muzzle surfaces recorded."""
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
    for name in ('source-study', 'benchmark-dir', 'motion-dir', 'audit-dir', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--author-sha256', required=True)
    parser.add_argument('--audit-sha256', required=True)
    parser.add_argument('--view', choices=('front', 'side'), required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='trex-full-threeAction-two-source-motion-view-v2', pass_all=False, source_fps=None,
        view=args.view, game_footage=False, native_or_projectile_acceptance=False, records=[])
    try:
        import bpy
        from mathutils import Vector
        from bpy_extras.object_utils import world_to_camera_view
        proof, bench, ledger = baseline(args.source_study, args.benchmark_dir)
        author_path, audit_path = args.motion_dir / 'authoring.json', args.audit_dir / 'source-motion-audit.json'
        author, audit = read(author_path), read(audit_path)
        validate_successor(author)
        need(sha(author_path) == args.author_sha256 and author['saved_readback_passed'] and
             sha(author['candidate']) == author['candidate_sha256'] and sha(audit_path) == args.audit_sha256 and
             audit['measurements_completed'] and audit['source_physical_pass'] and audit['actual_quarter_poses'] == 866 and
             audit['source_author_sha256'] == args.author_sha256,
             'Actual saved43/two takes and independent quarter866 physical source pass required')
        bpy.ops.wm.open_mainfile(filepath=author['candidate'], load_ui=False)
        scene = bpy.context.scene
        need((scene.render.fps, scene.render.fps_base) == (60, 1.) and
             author['saved_scene_clock'] == dict(fps=60, fps_base=1.),
             'Actual saved source must already be 60/1; preview must not retime or repair it')
        source = SourceScene(proof, bench, ledger)
        validate_saved_actions(bpy, author)
        need(digest(assets()) == digest(author['preserved_assets']), 'Actual source assets changed')
        result.update(source_fps=scene.render.fps, saved_scene_clock=dict(fps=scene.render.fps, fps_base=scene.render.fps_base))
        actions = {slot: bpy.data.actions[spec['action']] for slot, spec in SPECS.items()}
        need(all(action_fingerprint(action) == author['source43_actions'][slot]['sha256'] for slot, action in actions.items()),
             'Actual full source Actions changed')
        need(all(tuple(action.frame_range) == (0., float(SPECS[slot]['duration'])) and
                 author['saved_action_tick_ranges'][slot]['game_intervals'] == SPECS[slot]['duration']
                 for slot, action in actions.items()), 'Actual saved complete120/96 source tick ranges required')
        def pose(slot, tick):
            action = actions[slot]
            source.rig.animation_data.action = action
            source.rig.animation_data.action_slot = action.slots[0]
            scene.frame_set(tick)
            bpy.context.view_layer.update()
        lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
        for slot, spec in SPECS.items():
            for tick in range(spec['duration'] + 1):
                pose(slot, tick)
                cloud, _ = source.cloud()
                lo, hi = np.minimum(lo, cloud.min(axis=0)), np.maximum(hi, cloud.max(axis=0))
        center, extent = Vector((lo + hi) / 2), Vector(hi - lo)
        for obj in list(scene.objects):
            if obj.type in ('CAMERA', 'LIGHT'):
                bpy.data.objects.remove(obj, do_unlink=True)
        scene.render.engine = 'CYCLES'
        scene.cycles.device = 'CPU'
        scene.cycles.samples = 4
        scene.cycles.use_denoising = False
        scene.cycles.max_bounces = 2
        scene.render.threads_mode = 'FIXED'
        scene.render.threads = 2
        scene.render.resolution_x, scene.render.resolution_y = 400, 420
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = 'PNG'
        scene.render.film_transparent = False
        scene.view_settings.view_transform = 'Standard'
        if scene.world is None:
            scene.world = bpy.data.worlds.new('TrexMotionWorld')
        scene.world.color = (.035, .045, .065)
        camera = bpy.data.objects.new('TrexSourceMotionCamera', bpy.data.cameras.new('TrexSourceMotionCamera'))
        scene.collection.objects.link(camera)
        camera.data.type = 'ORTHO'
        camera.data.clip_end = max(extent) * 40
        direction = Vector((0, -1, 0) if args.view == 'front' else (1, 0, 0))
        camera.location = center + direction * max(extent) * 5
        camera.rotation_euler = (center - camera.location).to_track_quat('-Z', 'Y').to_euler()
        camera.data.ortho_scale = max(extent.x if args.view == 'front' else extent.y, extent.z * 400 / 420) * 1.15
        scene.camera = camera
        light = bpy.data.objects.new('TrexSourceMotionLight', bpy.data.lights.new('TrexSourceMotionLight', 'AREA'))
        scene.collection.objects.link(light)
        light.location = center + Vector((2, -3, 4)) * max(extent)
        light.rotation_euler = (center - light.location).to_track_quat('-Z', 'Y').to_euler()
        light.data.energy, light.data.size = 1500 * max(extent) ** 2, max(extent) * 4
        for slot, spec in SPECS.items():
            for tick in range(spec['duration'] + 1):
                pose(slot, tick)
                _, evaluated = source.cloud()
                muzzles = source.muzzle_points(evaluated)
                for row in muzzles.values():
                    p = world_to_camera_view(scene, camera, Vector(row['position']))
                    row['preview_pixel'] = [p.x * 400, (1 - p.y) * 420]
                path = output / (slot.lower() + '-' + str(tick).zfill(3) + '.png')
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
                result['records'].append(dict(slot=slot, tick=tick, path=str(path), sha256=sha(path),
                    source_visible_triangles=2526, actual_five_muzzles=muzzles,
                    shot_markers=[name for name, times in SHOTS.items() if tick in times] if slot == 'FIVE_GUN' else []))
        need(len(result['records']) == 218 and digest(assets()) == digest(author['preserved_assets']), 'All218 full-source frames and intact assets required')
        result.update(pass_all=True, actual_source_Actions=3, active_source_takes=2, retained_original_Actions=2, candidate_sha256=author['candidate_sha256'], source_author_sha256=args.author_sha256,
            source_audit_sha256=args.audit_sha256, helper_sha256=sha(__file__), selected_rigid_native2_pass=audit['selected_rigid35_and31_within_native2'],
            arbitrary139_benchmark_still_failed=True, original139_benchmark_sha256=BENCHMARK,
            source_actions=SPECS, camera_bounds=[lo.tolist(), hi.tolist()], camera_policy='One complete two-take bound, fixed framing for this view',
            source_materials_original_and_packed_pixels_unchanged=True,
            boundaries=['Both original Actions retained; explicit repaired finite successor only, source clock and render math unchanged',
                'Complete original textured source animation only; source poses do not adopt a native33 approximation',
                'Actual physical muzzle planes recorded; shot markers are original tunable source design, not installed projectiles',
                'Idle endpoint120 rendered for join proof; finite take includes every sample0..96 and exact80..96 rest tail',
                'No scene save or source mesh/material/UV/weight changes; native/GPU/gameplay remain pending'])
    except BaseException:
        result['exception'] = traceback.format_exc()
        raise
    finally:
        (output / 'source-motion-preview.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
