"""Actual full source62/rigid33 Idle/slither front/side normal/shiny movies.

Original packed source colors and unchanged source filter. This is a CPU
source study, never a native tile/filter/cache/decoded-ROM or GPU preview.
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
    for name in ('source-dir', 'audit', 'output'):
        p.add_argument('--' + name, type=Path, required=True)
    for name in ('source-sha256', 'author-sha256', 'audit-sha256'):
        p.add_argument('--' + name, required=True)
    p.add_argument('--subject', choices=tuple(S.SUBJECTS), required=True)
    p.add_argument('--palette', choices=('normal', 'shiny'), required=True)
    p.add_argument('--view', choices=('front', 'side'), required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source_dir, audit_path, output = a.source_dir.resolve(), a.audit.resolve(), a.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='gyarados-full-source-motion-preview-v1', pass_all=False,
        source_saved=False, native_GPU_or_decoded_model_verified=False, frames=[])
    def save():
        (output / 'preview.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    try:
        import bpy
        from mathutils import Vector
        author = S.read(source_dir / 'authoring.json')
        audit = S.read(audit_path)
        S.need(S.sha(source_dir / 'authoring.json') == a.author_sha256 and author['pass_source_author'] and
               S.sha(author['candidate']) == author['candidate_sha256'] == a.source_sha256 and
               S.sha(audit_path) == a.audit_sha256 and audit['pass_source_checks'] and audit['actual_quarter_rows'] == 642 and
               audit['actual_author_sha256'] == a.author_sha256 and audit['actual_source_sha256'] == a.source_sha256 and
               author['support_helper_sha256'] == S.sha(S.__file__), 'Actual same-source author/full642 source audit required')
        bpy.ops.wm.open_mainfile(filepath=str(Path(author['candidate']).resolve()), load_ui=False)
        S.need(S.actions_record(bpy) == author['all_Actions'] and S.image_records(bpy) == author['all_original_packed_images'],
               'Saved source takes or original normal/shiny PNGs changed')
        scene = bpy.context.scene
        actor = bpy.data.objects[S.SUBJECTS[a.subject]['mesh']]
        rig = bpy.data.objects[S.SUBJECTS[a.subject]['rig']]
        for obj in list(scene.objects):
            if obj.type in ('CAMERA', 'LIGHT'):
                bpy.data.objects.remove(obj, do_unlink=True)
            elif obj.type == 'MESH':
                obj.hide_render = obj != actor
        actor.hide_set(False)
        rig.hide_set(False)
        if a.palette == 'shiny':
            base = ROOT / 'artifacts/giants/supplied-20261127/Gyarados/original/Pokemon XY/Gyarados'
            swap = {}
            for name in ('pm0130_00_BodyA1.png', 'pm0130_00_BodyB1.png', 'pm0130_00_Eye1.png', 'pm0130_00_Iris1.png'):
                image = bpy.data.images['Gyarados_ShinySource_' + name]
                S.need(S.image_records(bpy)[image.name] == S.sha(base / 'images_shiny' / name),
                       'Actual packed shiny source image changed')
                swap[S.sha(base / 'images' / name)] = image
            for index, material in enumerate(actor.data.materials):
                clone = material.copy()
                actor.data.materials[index] = clone
                if clone.node_tree:
                    for node in clone.node_tree.nodes:
                        if node.type == 'TEX_IMAGE' and node.image and node.image.packed_file:
                            original = S.image_records(bpy)[node.image.name]
                            S.need(original in swap, 'Source texture is outside the exact four original diffuse PNGs')
                            node.image = swap[original]
        low, high = (Vector(v) for v in audit['source_world_bounds'])
        center, extent = (low + high) / 2, max(high - low)
        scene.render.engine = 'CYCLES'
        scene.cycles.device, scene.cycles.samples = 'CPU', 4
        scene.cycles.use_denoising = scene.cycles.use_adaptive_sampling = False
        scene.cycles.max_bounces = 2
        scene.render.threads_mode, scene.render.threads = 'FIXED', 2
        scene.render.resolution_x = scene.render.resolution_y = 640
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = 'PNG'
        scene.render.film_transparent = False
        scene.view_settings.view_transform = 'Standard'
        if scene.world is None:
            scene.world = bpy.data.worlds.new('GyaradosSourceMotionWorld')
        scene.world.use_nodes = True
        scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.035, .045, .065, 1)
        scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .6
        data = bpy.data.cameras.new('GyaradosSourceMotionFixedCamera')
        camera = bpy.data.objects.new('GyaradosSourceMotionFixedCamera', data)
        scene.collection.objects.link(camera)
        scene.camera = camera
        direction = Vector((0, -1, 0) if a.view == 'front' else (1, 0, 0))
        camera.location = center + direction * extent * 5
        camera.rotation_euler = (center - camera.location).to_track_quat('-Z', 'Y').to_euler()
        right, up = camera.rotation_euler.to_quaternion() @ Vector((1, 0, 0)), camera.rotation_euler.to_quaternion() @ Vector((0, 1, 0))
        corners = [Vector((x, y, z)) for x in (low.x, high.x) for y in (low.y, high.y) for z in (low.z, high.z)]
        width = max(p.dot(right) for p in corners) - min(p.dot(right) for p in corners)
        height = max(p.dot(up) for p in corners) - min(p.dot(up) for p in corners)
        data.type, data.ortho_scale, data.clip_end = 'ORTHO', max(width, height) * 1.12, extent * 40
        light_data = bpy.data.lights.new('GyaradosSourceMotionLight', 'AREA')
        light = bpy.data.objects.new('GyaradosSourceMotionLight', light_data)
        scene.collection.objects.link(light)
        light.location = center + Vector((2, -3, 4)) * extent
        light.rotation_euler = (center - light.location).to_track_quat('-Z', 'Y').to_euler()
        light_data.energy, light_data.shape, light_data.size = 1500 * extent ** 2, 'DISK', extent * 4
        for slot, clip in S.CLIPS.items():
            S.assign(bpy, a.subject, slot)
            for tick in range(clip['duration'] + 1):
                scene.frame_set(tick)
                bpy.context.view_layer.update()
                path = output / (slot.lower() + '-%04d.png' % tick)
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
                result['frames'].append(dict(slot=slot, tick=tick, image=path.name, sha256=S.sha(path),
                    action=S.action_name(a.subject, slot) + '-' + a.palette,
                    view=a.view, subject=a.subject, palette=a.palette, actual_source_faces=5598))
            clip_proof = dict(pass_all=True, source_fps=60, source_sha256=a.source_sha256,
                duration_ticks=clip['duration'], loop=True, subject=a.subject, palette=a.palette,
                frames=[r for r in result['frames'] if r['slot'] == slot], native_GPU_or_decoded_model_verified=False)
            (output / (slot.lower() + '-preview.json')).write_text(json.dumps(clip_proof, indent=2) + '\n', encoding='utf-8')
            save()
        S.need(len(result['frames']) == 162 and S.sha(author['candidate']) == a.source_sha256 and
               S.image_records(bpy) == author['all_original_packed_images'], 'All162 frames and unchanged saved source/pixels required')
        result.update(pass_all=True, source_fps=60, source_sha256=a.source_sha256,
            author_sha256=a.author_sha256, audit_sha256=a.audit_sha256,
            subject=a.subject, palette=a.palette, view=a.view, source_M_UVs_retained=True,
            female_own_UV_binding_pending=True, source_filter_unchanged=True,
            helper_sha256=S.sha(__file__), full_loop_endpoints_included=True,
            boundary='CPU Cycles actual saved full source surface/original PNGs only; no emitted native tiles/codec/cache/File/GPU proof')
        save()
        print(json.dumps(dict(pass_all=True, RAW_frames=162, subject=a.subject, palette=a.palette, view=a.view)), flush=True)
    except BaseException:
        result['exception'] = traceback.format_exc()
        (output / 'exception.txt').write_text(result['exception'], encoding='utf-8')
        save()
        raise


if __name__ == '__main__':
    main()
