"""Render a supplied OBJ/FBX without changing the original source files.

Use scripts/heavy_resource.py. Views and the packed inspection scene are local
evidence only; they do not fit a native fighter rig or establish runtime support.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bounds(meshes):
    points = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    return [Vector([fn(p[i] for p in points) for i in range(3)])
            for fn in (min, max)]


def render_views(output, meshes):
    scene = bpy.context.scene
    lo, hi = bounds(meshes)
    center, extent = (lo + hi) / 2, hi - lo
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 8
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 2
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 2
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 850
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    if scene.world is None:
        scene.world = bpy.data.worlds.new('InspectionWorld')
    scene.world.color = (0.15, 0.15, 0.15)
    scene.view_settings.view_transform = 'Standard'
    scene.render.film_transparent = False
    camera_data = bpy.data.cameras.new('InspectionCamera')
    camera = bpy.data.objects.new('InspectionCamera', camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera_data.type = 'ORTHO'
    camera_data.ortho_scale = max(extent) * 1.28
    camera_data.clip_end = max(extent) * 40
    light_data = bpy.data.lights.new('InspectionLight', 'AREA')
    light = bpy.data.objects.new('InspectionLight', light_data)
    scene.collection.objects.link(light)
    light.location = center + Vector((2, -3, 4)) * max(extent)
    light.rotation_euler = (center - light.location).to_track_quat('-Z', 'Y').to_euler()
    light_data.energy = 1500 * max(extent) ** 2
    light_data.shape = 'DISK'
    light_data.size = max(extent) * 4
    views = {}
    for label, direction in [('negative-Y', (0, -1, 0)),
                             ('positive-X', (1, 0, 0)),
                             ('three-quarter', (1, -1, .45)),
                             ('reverse-three-quarter', (-1, -1, .45))]:
        camera.location = center + Vector(direction).normalized() * max(extent) * 5
        camera.rotation_euler = (center - camera.location).to_track_quat('-Z', 'Y').to_euler()
        rotation = camera.rotation_euler.to_quaternion()
        right, up = rotation @ Vector((1, 0, 0)), rotation @ Vector((0, 1, 0))
        corners = [Vector((x, y, z)) for x in (lo.x, hi.x)
                   for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
        width = max(p.dot(right) for p in corners) - min(p.dot(right) for p in corners)
        height = max(p.dot(up) for p in corners) - min(p.dot(up) for p in corners)
        camera_data.ortho_scale = max(width, height * scene.render.resolution_x / scene.render.resolution_y) * 1.12
        scene.render.filepath = str(output / f'{label}.png')
        bpy.ops.render.render(write_still=True)
        views[label] = {'path': scene.render.filepath, 'sha256': sha(scene.render.filepath)}
    return views


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Run through the existing shared heavy-resource helper')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--z-up', action='store_true', help='Preserve source Z-up OBJ coordinates')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source, output = args.source.resolve(), args.output.resolve()
    before = sha(source)
    output.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if source.suffix.lower() == '.obj':
        options = {'forward_axis': 'Y', 'up_axis': 'Z'} if args.z_up else {}
        bpy.ops.wm.obj_import(filepath=str(source), **options)
    elif source.suffix.lower() == '.fbx':
        bpy.ops.import_scene.fbx(filepath=str(source))
    else:
        raise ValueError('Use an actual supplied OBJ or FBX')
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    for material in bpy.data.materials:
        if material.node_tree:
            for node in material.node_tree.nodes:
                if node.type == 'BSDF_PRINCIPLED':
                    node.inputs['Roughness'].default_value = .8
                    color_link = next(iter(node.inputs['Base Color'].links), None)
                    if color_link and color_link.from_node.type == 'TEX_IMAGE':
                        texture = color_link.from_node
                        if texture.image and texture.image.channels == 4:
                            material.node_tree.links.new(texture.outputs['Alpha'], node.inputs['Alpha'])
    rows = []
    for o in meshes:
        o.data.calc_loop_triangles()
        rows.append({'name': o.name, 'vertices': len(o.data.vertices),
                     'triangles': len(o.data.loop_triangles),
                     'materials': [m.name for m in o.data.materials],
                     'vertex_groups': [g.name for g in o.vertex_groups]})
    record = {'source': str(source), 'source_sha256': before,
              'obj_preserve_z_up': args.z_up,
              'blender': bpy.app.version_string, 'meshes': rows,
              'bounds': [list(v) for v in bounds(meshes)],
              'rigs': [{'name': o.name, 'bones': len(o.data.bones)}
                       for o in bpy.context.scene.objects if o.type == 'ARMATURE'],
              'actions': [a.name for a in bpy.data.actions],
              'images': [{'name': i.name, 'path': i.filepath, 'size': list(i.size)}
                         for i in bpy.data.images],
              'native_fit': False}
    record['views'] = render_views(output, meshes)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(output / 'source-inspection.blend'))
    assert sha(source) == before
    record['source_unchanged'] = True
    (output / 'inspection.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps({'output': str(output), 'meshes': len(meshes), 'pass': True}))


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        import traceback
        Path('artifacts/giants/supplied-preview-error.txt').write_text(traceback.format_exc())
        raise
