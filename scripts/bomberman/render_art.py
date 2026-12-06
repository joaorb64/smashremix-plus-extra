"""Render original Bomberman Hero head geometry for native presentation art.

Run in Blender under the existing shared resource lease. Opens the authored
fighter scene, renders only its three original head pieces, and never saves it.
Output is a transparent 256x256 front portrait plus a provenance receipt in
artifacts/bomberman/art-source. Native-size images are derived separately.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman.source_preview import setup_render, camera_at

PACKAGE = ROOT / 'extra_characters/Bomberman'
SOURCE = PACKAGE / 'source/Bomberman (Hero 64)'
SCALE = 85.
HEAD = {'Shape_IndexedFaceSet.001', 'Shape_IndexedFaceSet.002', 'Shape_IndexedFaceSet.016'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def neutral_material(name, filename):
    """Original pixels and UVs, with explicit PNG alpha for the source ball."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.use_backface_culling = False
    nodes = material.node_tree.nodes
    bsdf = nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = 1.
    bsdf.inputs['Specular IOR Level'].default_value = 0.
    image = bpy.data.images.load(str(SOURCE / filename), check_existing=False)
    image.alpha_mode = 'STRAIGHT'
    image.colorspace_settings.name = 'sRGB'
    texture = nodes.new('ShaderNodeTexImage')
    texture.image = image
    texture.interpolation = 'Closest'
    texture.extension = 'REPEAT'
    material.node_tree.links.new(texture.outputs['Color'], bsdf.inputs['Base Color'])
    material.node_tree.links.new(texture.outputs['Alpha'], bsdf.inputs['Alpha'])
    return material


def unexclude(layer):
    layer.exclude = False
    layer.hide_viewport = False
    for child in layer.children:
        unexclude(child)


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use the existing scripts/heavy_resource.py shared lease')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--blend', type=Path, default=PACKAGE / 'bomberman.blend')
    ap.add_argument('--out', type=Path, default=ROOT / 'artifacts/bomberman/art-source')
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    blend, out = args.blend.resolve(), args.out.resolve()
    if (ROOT / 'artifacts').resolve() not in out.parents:
        raise ValueError('Presentation source renders belong under the ignored artifacts directory')
    source_hash = sha(blend)
    bpy.ops.wm.open_mainfile(filepath=str(blend), load_ui=False)
    scene = bpy.context.scene
    costume = bpy.data.collections['Costume 0']
    heads = [o for o in costume.all_objects if o.type == 'MESH' and o.get('bomberman_source_object') in HEAD]
    if len(heads) != 3 or {o['bomberman_source_object'] for o in heads} != HEAD:
        raise ValueError('The authored scene lacks the three exact original head pieces')
    # Rest display removes the saved Action's pose without modifying geometry,
    # source rig, texture files or the canonical saved scene.
    for obj in bpy.data.objects:
        obj.hide_render = obj not in heads
        if obj.type == 'ARMATURE':
            obj.animation_data_clear()
            obj.data.pose_position = 'REST'
            for bone in obj.pose.bones:
                bone.matrix_basis = Matrix.Identity(4)
    for collection in bpy.data.collections:
        collection.hide_render = False
    unexclude(bpy.context.view_layer.layer_collection)
    scene.frame_set(0)
    face = neutral_material('PortraitOriginalFace', 'Face.png')
    ball = neutral_material('PortraitOriginalPinkBall', 'Balls.png')
    for obj in heads:
        # Work in memory on a mesh copy: no other source/costume material slots
        # are changed even in the ephemeral scene.
        obj.data = obj.data.copy()
        obj.data.materials.clear()
        obj.data.materials.append(ball if obj['bomberman_source_object'].endswith('.016') else face)
        for polygon in obj.data.polygons:
            polygon.material_index = 0
    for obj in list(scene.objects):
        if obj.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(obj, do_unlink=True)
    setup_render(scene)
    target = Vector((0, 0, 2.55 * SCALE))
    for light in [o for o in scene.objects if o.type == 'LIGHT']:
        light.location *= SCALE
        light.data.energy *= SCALE * SCALE
        light.data.size *= SCALE
        light.data.cutoff_distance = 10000
        light.rotation_euler = (target - light.location).to_track_quat('-Z', 'Y').to_euler()
    camera_at((0, -8 * SCALE, 2.55 * SCALE), target, 2.3 * SCALE)
    scene.camera.data.clip_start = .1
    scene.camera.data.clip_end = 10000
    scene.render.resolution_x = scene.render.resolution_y = 256
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.color_depth = '8'
    scene.render.use_file_extension = True
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    out.mkdir(parents=True, exist_ok=True)
    image_path = out / 'head.png'
    scene.render.filepath = str(image_path)
    bpy.ops.render.render(write_still=True)
    # Confirm actual saved RGBA output rather than assuming film transparency.
    image = bpy.data.images.load(str(image_path), check_existing=False)
    rgba = np.array(image.pixels[:]).reshape(256, 256, 4)
    alpha = rgba[:, :, 3]
    if not np.all(alpha[[0, 0, 255, 255], [0, 255, 0, 255]] == 0):
        raise ValueError('Portrait crop does not leave transparent corners')
    if not np.any(alpha == 0) or not np.any(alpha > .99):
        raise ValueError('Portrait output lacks its actual cutout silhouette')
    if sha(blend) != source_hash:
        raise RuntimeError('Canonical source scene changed during the read-only render')
    receipt = dict(schema='bomberman-source-head-art-v1', source_blend=str(blend),
        source_blend_sha256=source_hash, source_blend_unchanged=True,
        output='head.png', output_sha256=sha(image_path), pixels=[256, 256], transparent=True,
        camera=dict(view='front', target_native=[0, 2.55 * SCALE, 0],
                    target_blender=list(target), ortho_scale=2.3 * SCALE),
        texture_sha256={name: sha(SOURCE / name) for name in ('Face.png', 'Balls.png')},
        geometry_source='Exact original head meshes retained in the authored source scene',
        head_objects=[dict(name=o.name, original=o['bomberman_source_object'],
            vertices=len(o.data.vertices), polygons=len(o.data.polygons),
            world_bounds=[list(o.matrix_world @ Vector(c)) for c in o.bound_box]) for o in heads],
        alpha_zero_pixels=int((alpha == 0).sum()), alpha_opaque_pixels=int((alpha > .99).sum()))
    (out / 'head-source.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(dict(output=str(image_path), sha256=receipt['output_sha256'],
                          source_unchanged=True, original_head_pieces=3)), flush=True)


if __name__ == '__main__':
    main()
