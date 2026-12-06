"""Inspect the supplied Hero model before fitting; run in Blender under the lease."""
from pathlib import Path
import json
import math
import sys
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / 'extra_characters/Bomberman'
OUT = ROOT / 'artifacts/bomberman/source-review'


def camera_at(position, target, scale):
    cam = bpy.data.objects['ReviewCamera']
    cam.location = position
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.ortho_scale = scale


def setup_render(scene):
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 600
    scene.render.resolution_y = 650
    scene.render.resolution_percentage = 100
    if scene.world is None:
        scene.world = bpy.data.worlds.new('ReviewWorld')
    scene.world.color = (.32, .32, .32)
    scene.view_settings.view_transform = 'Standard'
    cam = bpy.data.objects.new('ReviewCamera', bpy.data.cameras.new('ReviewCamera'))
    scene.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    scene.camera = cam
    for name, pos, energy, size in [('Key', (4, -6, 7), 700, 5), ('Fill', (-4, -2, 4), 350, 5)]:
        lamp = bpy.data.objects.new(name, bpy.data.lights.new(name, 'AREA'))
        scene.collection.objects.link(lamp)
        lamp.location = pos
        lamp.rotation_euler = (Vector((0, 0, 1.5))-lamp.location).to_track_quat('-Z', 'Y').to_euler()
        lamp.data.energy, lamp.data.shape, lamp.data.size = energy, 'DISK', size
    scene.render.image_settings.file_format = 'PNG'


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    OUT.mkdir(parents=True, exist_ok=True)
    source = PACKAGE / 'source/Bomberman (Hero 64)/Bomberman (T-Pose).obj'
    bpy.ops.wm.obj_import(filepath=str(source), forward_axis='NEGATIVE_Z', up_axis='Y')
    scene = bpy.context.scene
    objects = [o for o in scene.objects if o.type == 'MESH']
    for obj in objects:
        obj['source_object'] = obj.name
        for mat in obj.data.materials:
            for node in mat.node_tree.nodes:
                if node.type == 'TEX_IMAGE':
                    node.interpolation = 'Closest'
                    node.image.pack()
    # The rip contains camera-facing quads for the hands and helmet ball.
    # Keep the original geometry intact for the source inspection.
    setup_render(scene)
    scene['source_variant'] = 'User-supplied Nintendo 64 Bomberman Hero T-pose OBJ'
    for name, pos in [('front', (0, -8, 1.75)), ('side', (8, 0, 1.75)), ('three-quarter', (5, -8, 3.6)), ('back', (0, 8, 1.75))]:
        camera_at(pos, (0, 0, 1.75), 4.1)
        scene.render.filepath = str(OUT / (name+'.png'))
        bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'source.blend'))
    (OUT/'inventory.json').write_text(json.dumps({o.name: dict(vertices=len(o.data.vertices), faces=len(o.data.polygons), bounds=[list(o.matrix_world @ Vector(c)) for c in o.bound_box]) for o in objects}, indent=2)+'\n')


if __name__ == '__main__':
    main()
