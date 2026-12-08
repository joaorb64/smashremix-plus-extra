"""Complete21-frame private RUN source/packed views, using existing renderers.

Four independent calls: --subject source|packed and --view front|side. Source
uses Blender CPU Cycles; packed uses the existing RGBA16/Z-buffer raster.
Neither is native RSP/RDP/VI execution. All output paths must be fresh.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
PACKAGE = ROOT / 'extra_characters/SubZero'
ACTION = 'SUBZERO_RUN_ARTICULATED_V2'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def verify(study):
    author = read(study / 'authoring.json')
    if author['schema'] != 'subzero-run-articulated-source60-study-v2' or author['passed'] is not True:
        raise ValueError('Require actual saved/reloaded private author completion')
    if (author['candidate_action_count'], author['candidate_Action'], author['protected_quarters']) != (60, ACTION, 81):
        raise ValueError('Exact private source60/RUN/81 subject required')
    if sha(Path(author['candidate'])) != author['candidate_sha256']:
        raise ValueError('Saved source candidate changed')
    for name, expected in author['current_canonical95_RAW'].items():
        if sha(PACKAGE / name) != expected:
            raise ValueError('Original current95 changed: ' + name)
    if len(author['current_canonical95_RAW']) != 95:
        raise ValueError('Exact current95 inventory required')
    for name, expected in author['helpers_RAW'].items():
        if sha(ROOT / name) != expected:
            raise ValueError('Actual author/serializer/source-guard read set changed: ' + name)
    prefix = read(study / 'prefix.json')
    if prefix['schema'] != 'subzero-run-articulated-source-packed-prefix-v2':
        raise ValueError('Require the actual V2 articulated source/packed prefix')
    if sha(study / 'prefix.json') != author['prefix_sha256'] or prefix['complete81'] is not True or len(prefix['rows']) != 81:
        raise ValueError('Require actual complete source/packed prefix')
    binary = study / 'animations/RUN_ARTICULATED_V2.bin'
    if sha(binary) != author['candidate_native']['sha256'] or author['candidate_native']['duration_ticks'] != 20:
        raise ValueError('Exact passing20-tick candidate packet required')
    return author


def packed(author, study, view, output):
    import model_files as MF
    from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
    from scripts.subzero.native_specials import triangles, multiply, transform, local
    from scripts.subzero.render_motions_packed import render
    profile, manifest = read(PACKAGE / 'profile.json'), read(PACKAGE / 'export-manifest.json')
    f = MF.load(PACKAGE / 'main.bin', PACKAGE / 'character.bin',
        main_int_head=profile['donor']['main']['table_head'],
        main_ext_head=profile['donor']['main']['resource_head'],
        char_int_head=profile['donor']['character']['table_head'])
    detail = f.details['hi']
    geo, unused = MF.decode_model(f, detail['joints'], detail['mobjs'], [(j.index, j.dl) for j in detail['joints']])
    expected, actual = Counter(), Counter()
    for j in detail['joints']:
        if j.dl is not None and f.char[j.dl] != 0xDF:
            expected.update((j.index, tuple((tuple(p), tuple(c)) for p, c in tri))
                for tri in triangles(f.char, j.dl, profile['donor']['character']['table_head']))
    for tri in geo.tris:
        actual[(tri.joint, tuple((tuple(c[1]), tuple(c[4])) for c in tri.corners))] += 1
    if expected != actual or len(geo.tris) != 741:
        raise ValueError('Existing native decoder/walker must agree on all741 source triangles')
    materials, textures = {}, {}
    for key, desc in geo.materials.items():
        if not desc['tex_on']:
            materials[key] = None
            continue
        width, height = MF.texture_dimensions(desc['size'], desc['wrap'])
        fmt, siz = desc['tile']
        offset = desc['img']
        if (fmt, siz) != (0, 2) or offset is None or not 1 <= width * height <= 2048:
            raise ValueError('Unexpected original native RGBA16 surface')
        materials[key] = MF.decode_texture(f.char, offset, fmt, siz, width, height, desc['pal'])
        textures[offset] = dict(offset=offset, width=width, height=height,
            sha256=hashlib.sha256(f.char[offset:offset + width * height * 2]).hexdigest())
    expected_tiles = {t['offset']: t for t in manifest['model']['textures']}
    if len(textures) != 32 or set(textures) != set(expected_tiles):
        raise ValueError('All32 selected original diffuse tiles required')
    for offset, row in textures.items():
        if any(row[k] != expected_tiles[offset][k] for k in ('width', 'height', 'sha256')):
            raise ValueError('Original selected native texture changed')
    size = struct.unpack_from('>f', (PACKAGE / 'main.bin').read_bytes(), profile['engine']['attribute_offset'])[0]
    tracks = decode_tracks((study / 'animations/RUN_ARTICULATED_V2.bin').read_bytes(), 26)
    def rows_at(tick):
        matrices = []
        for j in profile['joints']:
            m = local(unpack_pose(tracks[j['index']].sample(tick)))
            matrices.append(m if j['parent'] is None else multiply(matrices[j['parent']], m))
        rows = []
        for tri in geo.tris:
            points = [tuple(size * v for v in transform(matrices[src], p)) for src, p, n, st, rgba in tri.corners]
            # Orthographic camera basis only: +X/+Y/+Z front; -Z/+Y/+X side.
            # The side heading now matches the source camera at authoring +X.
            if view == 'side':
                points = [(-p[2], p[1], p[0]) for p in points]
            rows.append((points, [c[4] for c in tri.corners],
                [(c[3][0] - tri.tile_ul[0], c[3][1] - tri.tile_ul[1]) for c in tri.corners], materials[tri.material]))
        return rows
    clouds = [np.asarray([p for points, *unused in rows_at(t) for p in points]) for t in range(21)]
    low, high = np.min(np.concatenate(clouds), axis=0), np.max(np.concatenate(clouds), axis=0)
    records = []
    for tick in range(21):
        path = output / f'frame-{tick:03}.png'
        label = f'Sub-Zero private RUN articulatedV2 / packed / {view} / {tick}'
        margin = render(rows_at(tick), path, (0, 1, 2), low, high, label)
        records.append(dict(frame=tick, source_frame=tick, image=str(path), sha256=sha(path), margin_pixels=margin))
    repeat = output / 'repeat-first.png'
    render(rows_at(0), repeat, (0, 1, 2), low, high,
        f'Sub-Zero private RUN articulatedV2 / packed / {view} / 0', early_z=False)
    if sha(repeat) != records[0]['sha256']:
        raise ValueError('Existing early-depth optimization changed first image')
    return records, dict(actual_packed_triangles=741, original_RGBA16_tiles=list(textures.values()),
        raster_helper='scripts/subzero/render_motions_packed.py',
        raster_helper_sha256=sha(ROOT / 'scripts/subzero/render_motions_packed.py'),
        camera_basis=('X,Y,Z' if view == 'front' else '-Z,Y,X'),
        source_packet_sha256=author['candidate_native']['sha256'],
        actual_native_RSP_RDP_execution=False)


def source(author, study, view, output):
    import bpy
    from mathutils import Matrix, Vector
    from bpy_extras.object_utils import world_to_camera_view
    from scripts.subzero.source_contract import snapshot, compare
    from scripts.render_action_preview import use_native_unlit_surfaces
    def select(name, tick):
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
        action = bpy.data.actions[name]
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        scene.frame_set(tick)
        bpy.context.view_layer.update()
    bpy.ops.wm.open_mainfile(filepath=str(PACKAGE / 'subzero.blend'), load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    bindings = read(PACKAGE / 'animation_sources.json')
    select(bindings['IDLE']['action'], 0)
    original = snapshot()
    bpy.ops.wm.open_mainfile(filepath=author['candidate'], load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    select(bindings['IDLE']['action'], 0)
    candidate_snapshot = snapshot()
    if compare(original, candidate_snapshot) or set(candidate_snapshot['actions']) != set(original['actions']) | {ACTION}:
        raise ValueError('Private source changed an original59 Action/asset')
    meshes = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render]
    def cloud():
        result, graph = [], bpy.context.evaluated_depsgraph_get()
        for obj in meshes:
            evaluated = obj.evaluated_get(graph)
            mesh = evaluated.to_mesh()
            result.extend(evaluated.matrix_world @ v.co for v in mesh.vertices)
            evaluated.to_mesh_clear()
        if not result:
            raise ValueError('Actual selected source mesh is empty')
        return result
    complete = []
    for tick in range(21):
        select(ACTION, tick)
        complete.extend(cloud())
    use_native_unlit_surfaces(meshes)
    for obj in list(scene.objects):
        if obj.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(obj, do_unlink=True)
    scene.render.engine = 'CYCLES'
    scene.cycles.device, scene.cycles.samples, scene.cycles.max_bounces = 'CPU', 4, 1
    scene.cycles.use_denoising = False
    scene.render.threads_mode, scene.render.threads = 'FIXED', 2
    scene.render.resolution_x = scene.render.resolution_y = 480
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'Standard'
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.025, .035, .055, 1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .5
    direction = Vector((0, -6, .15) if view == 'front' else (6, 0, .15)).normalized()
    rotation = (-direction).to_track_quat('-Z', 'Y')
    right, up = rotation @ Vector((1, 0, 0)), rotation @ Vector((0, 1, 0))
    xs, ys = [p.dot(right) for p in complete], [p.dot(up) for p in complete]
    low = Vector(tuple(min(p[i] for p in complete) for i in range(3)))
    high = Vector(tuple(max(p[i] for p in complete) for i in range(3)))
    center = (low + high) / 2
    center += right * ((min(xs) + max(xs)) / 2 - center.dot(right)) + up * ((min(ys) + max(ys)) / 2 - center.dot(up))
    bpy.ops.object.camera_add(location=center + direction * max(6, (high - low).length * 2))
    camera = bpy.context.object
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = max(max(xs) - min(xs), max(ys) - min(ys)) * 1.20
    camera.rotation_euler = rotation.to_euler()
    scene.camera = camera
    records = []
    for tick in range(21):
        select(ACTION, tick)
        projected = [world_to_camera_view(scene, camera, p) for p in cloud()]
        margin = min(min(p.x, p.y, 1 - p.x, 1 - p.y) * 480 for p in projected)
        if margin < 20 or any(p.z <= 0 for p in projected):
            raise ValueError('Actual source cloud violates fixed20px framing')
        path = output / f'frame-{tick:03}.png'
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        after = [world_to_camera_view(scene, camera, p) for p in cloud()]
        if len(after) != len(projected) or max((a - b).length for a, b in zip(after, projected)) > 1e-5:
            raise ValueError('Render changed the actual evaluated pose')
        records.append(dict(frame=tick, source_frame=tick, image=str(path), sha256=sha(path), margin_pixels=margin))
    return records, dict(actual_source_Action=ACTION, original59_source_guard=True,
        camera_basis=('authoring-front' if view == 'front' else 'authoring-positive-X-side'),
        renderer='Blender CPU Cycles4 samples; existing use_native_unlit_surfaces',
        renderer_helper_sha256=sha(ROOT / 'scripts/render_action_preview.py'), source_scene_saved=False)


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use the coordinator existing sole heavy-resource lease')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--subject', choices=('source', 'packed'), required=True)
    parser.add_argument('--view', choices=('front', 'side'), required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
    study, output = args.study_dir.resolve(), args.output_dir.resolve()
    if output.exists() or not output.is_relative_to((ROOT / 'artifacts/subzero').resolve()):
        raise ValueError('Fresh ignored Sub-Zero output required')
    author = verify(study)
    output.mkdir(parents=True)
    records, details = (source if args.subject == 'source' else packed)(author, study, args.view, output)
    verify(study)
    report = dict(schema='subzero-private-run-articulated-complete-preview-v2', subject=args.subject,
        view=args.view, source=author['candidate'], source_sha256=author['candidate_sha256'],
        authoring_sha256=sha(study / 'authoring.json'), prefix_sha256=sha(study / 'prefix.json'),
        preview_helper_sha256=sha(Path(__file__)), records=records,
        frames=21, ticks=list(range(21)), fps=60, complete_integer_cycle=True,
        minimum_margin_pixels=min(r['margin_pixels'] for r in records), details=details,
        current95_unchanged=True, native_world_movement_omitted=True,
        native_RSP_RDP_VI_gameplay_visual_approval_or_install=False)
    (output / 'preview-manifest.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(dict(subject=args.subject, view=args.view, frames=21, source_sha256=author['candidate_sha256'])))


if __name__ == '__main__':
    main()
