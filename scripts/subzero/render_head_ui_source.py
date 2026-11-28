"""UNEXECUTED read-only actual-head study, gated on completed taunt113.

Creates only ignored high-resolution studies. It does not save a scene, derive
UI pixels, replace materials, render unused source meshes or install assets.
If menu work changes the qualified source first, an explicit new source/art
bridge is required rather than silently rebasing this5ea87 study.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.subzero.source_contract import snapshot, compare
from scripts.subzero.head_ui_data import (geometry_contract, SELECTED_SOURCE_OBJECT,
    ORIGINAL_FACE_ATTRIBUTE, PROFILE_SHA256)

SOURCE = '5ea88e156986c0d3226640086a84a15c0ec30783f058b0fd99b0884608fbf1fd'
MANIFEST = '8538f4f89376f588170879cd26d474fcba315e37abbf5a60495f0b67fd4b4c8d'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease only, after113 qualification')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    capture, output = args.capture.resolve(), args.output_dir.resolve()
    allowed = ROOT / 'artifacts/subzero/presentation-next-20261127'
    if output.parent != allowed.resolve() or not output.name.startswith('head-ui-'):
        raise ValueError('Fresh ignored head-ui-* study folder only; no canonical/captured-source output')
    if output.exists():
        raise FileExistsError('Preserve every actual-head source study')
    build = read(capture / 'build.json')
    qualification = read(capture / 'taunt-qualification.json')
    package = capture / 'source-inputs'
    manifest = read(package / 'export-manifest.json')
    source = package / 'subzero.blend'
    if not qualification['pass_all'] or not build['taunt_qualified_offline'] or (qualification['unique_checks'], qualification['data_checks'], qualification['native_checks']) != (113, 40, 73) or sha(capture / 'taunt-qualification.json') != build['taunt_qualification_sha256'] or qualification['source_sha256'] != SOURCE or sha(source) != SOURCE or sha(package / 'export-manifest.json') != MANIFEST or sha(build['captured_rom']) != qualification['rom_sha256'] or sha(build['symbols']) != qualification['symbols_sha256']:
        raise ValueError('Completed actual113/current87/5ea source qualification required before any image generation')
    current = ROOT / 'extra_characters/SubZero'
    names = set(manifest['files']) | {'export-manifest.json'}
    before = {n: sha(package / n) for n in names}
    if len(names) != 87 or any(sha(current / n) != value for n, value in before.items()) or sha(package / 'profile.json') != PROFILE_SHA256:
        raise ValueError('Exact current/captured87 and measured blue profile required')
    profile = read(package / 'profile.json')
    contract = geometry_contract(profile, manifest)
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    original = snapshot()
    if len(original['actions']) != 54:
        raise ValueError('All54 qualified editable source Actions required')
    meshes = [obj for obj in scene.objects if obj.type == 'MESH' and not obj.hide_render]
    if [obj.name for obj in meshes] != [SELECTED_SOURCE_OBJECT] or len(meshes[0].data.polygons) != 741:
        raise ValueError('Render only the actual selected blue741 mesh, never a retained procedural object')
    mesh = meshes[0]
    group = mesh.vertex_groups['head'].index
    indices = [v.index for v in mesh.data.vertices if any(g.group == group and abs(g.weight - 1.) < 1e-7 for g in v.groups)]
    if not indices:
        raise ValueError('Actual rigid head weights required')
    chosen = set(indices)
    face_ids = {mesh.data.attributes[ORIGINAL_FACE_ATTRIBUTE].data[p.index].value
        for p in mesh.data.polygons if all(i in chosen for i in p.vertices)}
    if len(face_ids) != 88:
        raise ValueError('Actual Face27+Mask61 source-face coverage required for crop ownership')
    bindings = read(package / 'animation_sources.json')
    rig.animation_data.action = bpy.data.actions[bindings['IDLE']['action']]
    scene.frame_set(0)
    bpy.context.view_layer.update()
    evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    data = evaluated.to_mesh()
    try:
        if len(data.vertices) != len(mesh.data.vertices) or len(data.polygons) != 741:
            raise ValueError('Evaluated actual source topology changed')
        points = [evaluated.matrix_world @ data.vertices[i].co for i in indices]
    finally:
        evaluated.to_mesh_clear()
    center = Vector(tuple((min(p[i] for p in points) + max(p[i] for p in points)) / 2 for i in range(3)))
    for obj in scene.objects:
        if obj.type in ('CAMERA', 'LIGHT'):
            obj.hide_render = True  # original datablocks stay present; no scene is saved
    world = bpy.data.worlds.new('SubZeroHeadStudyWorld')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (.08, .08, .08, 1.)
    scene.world = world
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 12
    scene.cycles.device = 'CPU'
    scene.render.threads_mode, scene.render.threads = 'FIXED', 2
    scene.render.resolution_x = scene.render.resolution_y = 512
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.view_settings.view_transform = 'Standard'
    for offset, energy in (((2., -4., 3.), 350.), ((-2., -2., 1.), 150.)):
        bpy.ops.object.light_add(type='AREA', location=center + Vector(offset))
        light = bpy.context.object
        light.data.energy, light.data.size = energy, 3.
        light.rotation_euler = (center - light.location).to_track_quat('-Z', 'Y').to_euler()
    output.mkdir(parents=True)
    rows = []
    for name, direction in (('front', (0., -4., 0.)), ('three-quarter', (1.3, -4., .2))):
        bpy.ops.object.camera_add(location=center + Vector(direction))
        camera = bpy.context.object
        camera.data.type = 'ORTHO'
        camera.rotation_euler = (center - camera.location).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.view_layer.update()
        orientation = camera.matrix_world.to_3x3()
        right, up = orientation.col[0], orientation.col[1]
        half = max(abs((point - center).dot(axis)) for point in points for axis in (right, up))
        camera.data.ortho_scale = 2 * half / .75  # head framing margin, not a geometry tolerance
        scene.camera = camera
        path = output / (name + '.png')
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        rows.append(dict(view=name, image=str(path), sha256=sha(path),
            camera_matrix=[list(row) for row in camera.matrix_world],
            actual_head_ortho_scale=camera.data.ortho_scale, source_head_vertices=len(points),
            full_character_below_head_intentionally_cropped=True))
    if compare(original, snapshot()) or any(sha(package / n) != value or sha(current / n) != value for n, value in before.items()):
        raise ValueError('Read-only head study changed original source IDs/art/Actions/files')
    report = dict(pass_all=True, purpose='actual qualified source-head study only; UI asset derivation still pending',
        source_sha256=SOURCE, qualification_sha256=sha(capture / 'taunt-qualification.json'),
        current87_RAW_unchanged=True, all54_source_Actions_art_and_unused_IDs_unchanged=True,
        geometry_contract=contract, original_head_source_faces=sorted(face_ids), records=rows,
        source_space_only=True, engine_root_Size_world_motion_not_applied=True,
        no_AI_or_mobile_geometry_substitution=True, no_native32_or_stock_pixels_generated=True,
        no_canonical_or_scene_write=True, live_gameplay_verified=False)
    (output / 'head-source-study.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
