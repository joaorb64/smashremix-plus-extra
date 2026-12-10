"""Actual saved movement70 source review; explicit selected five Action names.

V3 corrects only the proven Python-tuple/JSON-list asset boundary. Complete
serialized asset equality remains required; the V2 preview schema is unchanged.

Use under the coordinator's existing lease. Contacts precede complete movies.
This previews the source body only; native fire, movement physics and entry hill
are not simulated, and the source scene is never saved.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.skellington import movement_source70_preview_context_v2 as C
from scripts.skellington import polish_airborne as AIR
from scripts.skellington import render_preview as R
from scripts.skellington.import_animation_return import action_fingerprint, asset_fingerprints
from scripts.skellington.create_scare_head import fingerprint_materials


def encode(value):
    return (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument('--study-dir', type=Path, required=True)
    p.add_argument('--author-sha256', required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    p.add_argument('--view', choices=('front', 'right'), required=True)
    p.add_argument('--sequence', choices=('contacts', 'all'), required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    C.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing single lease required')
    ctx = C.require_study(args.study_dir, args.author_sha256)
    out = C.fresh_output(ctx, args.output_dir)
    helpers = {str(Path(x).relative_to(ROOT)).replace('\\', '/'): C.sha(x)
               for x in (__file__, C.__file__, AIR.__file__, R.__file__,
                         sys.modules[action_fingerprint.__module__].__file__,
                         sys.modules[fingerprint_materials.__module__].__file__)}
    source = ctx['package'] / 'movement_feedback.blend'
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    rig = bpy.data.objects['HumanoidRig']
    C.need(len(bpy.data.actions) == 70 and all(action_fingerprint(bpy.data.actions[n]) == h
        for n, h in ctx['metadata']['original65_Actions'].items()), 'Original65 inside source70 changed')
    C.need(json.dumps(asset_fingerprints(), sort_keys=True, separators=(',', ':'), allow_nan=False)
           == json.dumps(ctx['metadata']['source_assets'], sort_keys=True, separators=(',', ':'), allow_nan=False),
           'Selected source/rig assets changed')
    for slot in C.SLOTS:
        action = bpy.data.actions[ctx['takes'][slot]['action']]
        C.need(action_fingerprint(action) == ctx['takes'][slot]['fingerprint']
               and tuple(action.frame_range) == (0., float(C.DURATIONS[slot]))
               and all(R.head_presentation(action, t) == dict(ordinary_head=True, held_head=False, scare_head=False)
                       for t in C.ticks(slot, args.sequence)), 'Actual new take/ordinary-head role differs')
    # Capture fingerprints before the established preview-only material/head split.
    actions_before = {a.name: action_fingerprint(a) for a in bpy.data.actions}
    materials_before = fingerprint_materials()
    normal_heads = R.split_preview_heads()
    R.prepare_materials()
    for obj in bpy.context.scene.objects:
        if obj.get('skellington_role'):
            obj.hide_set(False)
            obj.hide_render = True
    for obj in normal_heads:
        obj.hide_set(False)
        obj.hide_render = False
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 4
    scene.cycles.use_denoising = False
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 2
    scene.render.resolution_x, scene.render.resolution_y = 256, 320
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'Standard'
    scene.render.film_transparent = False
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.025, .035, .055, 1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .6
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    camera.data.type, camera.data.ortho_scale = 'ORTHO', 2.75
    camera.location = dict(front=(0, -6, 1.3), right=(6, -.5, 1.3))[args.view]
    target = Vector((0, -.05, 1.03))
    camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = camera
    bpy.context.view_layer.update()
    rotation = camera.matrix_world.to_quaternion()
    cam = dict(location=list(camera.location), target=list(target),
        right=list(rotation @ Vector((1, 0, 0))), up=list(rotation @ Vector((0, 1, 0))),
        toward_viewer=list(rotation @ Vector((0, 0, 1))), orthographic_scale=2.75,
        width=256, height=320, sensor_fit=camera.data.sensor_fit,
        source_meters=True, actor_Size_or_gameplay_root_applied=False)
    # Store Blender's actual affine orthographic projection, avoiding a guessed
    # AUTO sensor-fit/aspect convention in the independent decoded renderer.
    origin_projection = world_to_camera_view(scene, camera, Vector((0, 0, 0)))
    cam['world_to_normalized_columns'] = [list(world_to_camera_view(scene, camera, Vector(axis))
        - origin_projection) for axis in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    cam['world_to_normalized_origin'] = list(origin_projection)
    meshes = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render]
    C.need(meshes, 'Actual visible source meshes required')
    out.mkdir(parents=True)
    report = dict(schema='skellington-source70-source-preview-v2', pass_all=False,
        mode='source', source_sha256=ctx['RAW']['movement_feedback.blend'],
        authoring_sha256=args.author_sha256, package107_RAW=ctx['RAW'], helpers_RAW=helpers,
        view=args.view, sequence=args.sequence, camera=cam, records=[], sheets=[],
        source_saved=False, native_CPU_GPU_gameplay_or_visual_acceptance=False,
        native_fire_hill_and_world_motion_simulated=False, source_fps=60,
        preview_only_material_changes=True, original_material_fingerprint=materials_before,
        boundaries=['Actual saved source70 and its explicitly selected new5 takes; original65 retained',
                    'Actor-local source geometry, no native FP travel/terrain/gravity/hit or particles',
                    'Source Cycles material preview; decoded RGBA16 review is separate'])
    def save():
        (out / 'preview.json').write_bytes(encode(report))
    try:
        for slot in C.SLOTS:
            group = []
            action = bpy.data.actions[ctx['takes'][slot]['action']]
            for tick in C.ticks(slot, args.sequence):
                AIR._sample(rig, action, tick)
                deps = bpy.context.evaluated_depsgraph_get()
                projected = []
                vertices = 0
                for obj in meshes:
                    evaluated = obj.evaluated_get(deps)
                    mesh = evaluated.to_mesh()
                    projected.extend(world_to_camera_view(scene, camera, evaluated.matrix_world @ v.co)
                                     for v in mesh.vertices)
                    vertices += len(mesh.vertices)
                    evaluated.to_mesh_clear()
                bounds = [min(v.x for v in projected), min(v.y for v in projected),
                          max(v.x for v in projected), max(v.y for v in projected)]
                margin = min(bounds[0] * 256, bounds[1] * 320,
                             (1 - bounds[2]) * 256, (1 - bounds[3]) * 320)
                C.need(margin >= 2 and min(v.z for v in projected) > 0,
                       'Actual selected source body cropped: ' + str((slot, tick, bounds)))
                image = out / f'{slot.lower()}-{args.view}-{tick:06.2f}.png'
                scene.render.filepath = str(image)
                bpy.ops.render.render(write_still=True)
                record = dict(slot=slot, action=action.name, tick=tick, duration_ticks=C.DURATIONS[slot],
                    image=image.name, image_sha256=C.sha(image), evaluated_vertices=vertices,
                    projected_bounds=bounds, margin_pixels=float(margin))
                report['records'].append(record)
                group.append(dict(image=str(image)))
                save()
            for first in range(0, len(group), 24):
                path = out / f'{slot.lower()}-{args.view}-page{first//24:02}.png'
                R.write_sheet(group[first:first+24], path, columns=6)
                report['sheets'].append(dict(image=path.name, image_sha256=C.sha(path),
                    slot=slot, first_record=first, records=min(24, len(group)-first)))
        C.need({a.name: action_fingerprint(a) for a in bpy.data.actions} == actions_before,
               'Read-only preview altered Action curves')
        C.unchanged(ctx)
        C.need(all(C.sha(ROOT / n) == h for n, h in helpers.items()), 'Consumed preview helper changed')
        expected = sum(len(C.ticks(slot,args.sequence)) for slot in C.SLOTS)
        C.need(len(report['records']) == expected, 'Complete declared five-motion preview required')
        report.update(pass_all=True, frame_count=expected, input_readset_unchanged=True)
        save()
        print(json.dumps(dict(pass_all=True, mode='source', view=args.view,
            frames=expected, manifest_sha256=C.sha(out / 'preview.json'))))
    except BaseException:
        report['exception'] = traceback.format_exc()
        save()
        raise


if __name__ == '__main__':
    main()
