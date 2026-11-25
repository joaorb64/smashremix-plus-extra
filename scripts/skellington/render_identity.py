"""Render a tightly framed source-model portrait without saving the scene."""
import argparse
import hashlib
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.skellington.render_preview import prepare_materials, split_preview_heads


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--size', type=int, default=256)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.output = args.output.resolve()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    source = Path(bpy.data.filepath)
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    rig = bpy.data.objects['HumanoidRig']
    rig.animation_data.action = bpy.data.actions['SKELLINGTON_IDLE']
    rig.animation_data.action_slot = rig.animation_data.action.slots[0]
    bpy.context.scene.frame_set(0)
    heads = split_preview_heads()
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH' and obj not in heads:
            obj.hide_render = True
    prepare_materials()
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 32
    scene.render.resolution_x = args.size
    scene.render.resolution_y = args.size
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'Standard'
    # The 32px CSS portrait needs a face rather than a small bust. Derive its
    # framing from the ordinary head's evaluated vertices, excluding displays
    # used for the held/scare alternatives.
    dependency_graph = bpy.context.evaluated_depsgraph_get()
    points = []
    for obj in scene.objects:
        if obj.type != 'MESH' or obj.get('skellington_role'):
            continue
        group = obj.vertex_groups.get('head')
        if not group:
            continue
        evaluated = obj.evaluated_get(dependency_graph)
        mesh = evaluated.to_mesh()
        for vertex in obj.data.vertices:
            if any(weight.group == group.index and weight.weight > .5
                   for weight in vertex.groups):
                points.append(evaluated.matrix_world @ mesh.vertices[vertex.index].co)
        evaluated.to_mesh_clear()
    if not points:
        raise ValueError('No ordinary head geometry for portrait framing')
    low = Vector(tuple(min(point[axis] for point in points) for axis in range(3)))
    high = Vector(tuple(max(point[axis] for point in points) for axis in range(3)))
    target = (low + high) / 2
    bpy.ops.object.camera_add(location=target + Vector((.65, -6, .18)))
    camera = bpy.context.object
    camera.rotation_euler = (target-camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = max(high.x-low.x, high.z-low.z) * 1.18
    scene.camera = camera
    scene.render.filepath = str(args.output)
    bpy.ops.render.render(write_still=True)
    assert hashlib.sha256(source.read_bytes()).hexdigest() == digest


if __name__ == '__main__':
    main()
