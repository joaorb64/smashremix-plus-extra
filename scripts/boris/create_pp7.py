"""One-time PP7 source authoring from the supplied silenced-pistol references.

Creates ordinary editable low-poly meshes in the accepted Boris .blend. The
build reads that saved source and never runs this script. No existing object,
material, Action, rig name or rest transform is modified.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.humanoid.profile import load_profile
from scripts.humanoid.rig import RIG_NAME, runtime_world_matrices


def attach(obj, rig):
    obj.vertex_groups.clear()
    group = obj.vertex_groups.new(name='hand.R')
    group.add(list(range(len(obj.data.vertices))), 1., 'REPLACE')
    modifier = obj.modifiers.new('Humanoid rigid attachment', 'ARMATURE')
    modifier.object = rig
    modifier.use_vertex_groups = True
    modifier.use_bone_envelopes = False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--replace-source', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if args.output.exists() and not args.replace_source:
        raise FileExistsError('Existing authored source requires --replace-source')
    if any(bpy.data.objects.get(name) for name in ('BorisPP7', 'BorisPP7MuzzleFlash')):
        raise ValueError('PP7 already exists; edit the authored meshes instead of recreating')
    source_hash = hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
    profile = load_profile()
    rig = bpy.data.objects[RIG_NAME]
    scene = bpy.context.scene
    prior_action, prior_slot = rig.animation_data.action, rig.animation_data.action_slot
    prior_frame, prior_subframe = scene.frame_current, scene.frame_subframe
    basis = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
    action = bpy.data.actions['BORIS_NSP_GROUND']
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    scene.frame_set(action.pose_markers['SHOT_1'].frame)
    bpy.context.view_layer.update()
    hand = rig.pose.bones['hand.R'].matrix.copy()
    to_rest = rig.data.bones['hand.R'].matrix_local @ hand.inverted()
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    native_hand = runtime_world_matrices(profile)[12]
    units = (conversion @ Vector((1, 0, 0))).length

    def fitted(point):
        forward, side, up = point
        return to_rest @ (hand.translation + Vector((side, -forward, up)) / units)

    vertices, triangles, colors = [], [], []

    def face(indices, material):
        for index in range(1, len(indices) - 1):
            triangles.append((indices[0], indices[index], indices[index + 1]))
            colors.append(material)

    def prism(outline, half_width, side_color, edge_color):
        start, count = len(vertices), len(outline)
        for side in (-half_width, half_width):
            vertices.extend((forward, side, up) for forward, up in outline)
        face(list(range(start, start + count)), side_color)
        face(list(reversed(range(start + count, start + count * 2))), side_color)
        for index in range(count):
            following = (index + 1) % count
            face((start + index, start + count + index,
                  start + count + following, start + following), edge_color)

    # The reference's angular slide, slanted grip, open trigger guard and long
    # octagonal suppressor carry its silhouette without expensive textures.
    prism([(-18, 19), (-18, 34), (-4, 44), (65, 45), (79, 46),
           (82, 42), (82, 31), (57, 19)], 8, 0, 1)
    prism([(-16, 19), (20, 19), (9, -39), (-29, -39)], 7.5, 2, 0)

    # Open quadrilateral trigger guard, modelled as a closed extruded ring.
    outer = [(17, 19), (53, 19), (44, -5), (14, -5)]
    inner = [(20, 15), (47, 15), (41, -1), (18, -1)]
    start = len(vertices)
    for side in (-5., 5.):
        for loop in (outer, inner):
            vertices.extend((forward, side, up) for forward, up in loop)
    for index in range(4):
        following = (index + 1) % 4
        face((start + index, start + following, start + 4 + following, start + 4 + index), 0)
        face((start + 8 + index, start + 12 + index, start + 12 + following, start + 8 + following), 0)
        face((start + index, start + 8 + index, start + 8 + following, start + following), 2)
        face((start + 4 + index, start + 4 + following, start + 12 + following, start + 12 + index), 2)

    # Long 8-sided suppressor. The muzzle face has an integrated dark centre,
    # avoiding coplanar decals and preserving a correct front-most barrel tip.
    start = len(vertices)
    for forward, radius in ((80., 9.), (168., 9.), (168., 3.8)):
        vertices.extend((forward, math.cos((i + .5) * math.tau / 8) * radius,
                         39. + math.sin((i + .5) * math.tau / 8) * radius) for i in range(8))
    face(list(reversed(range(start, start + 8))), 3)
    for index in range(8):
        following = (index + 1) % 8
        face((start + index, start + following, start + 8 + following, start + 8 + index),
             4 if index in (0, 1, 2) else 3)
        face((start + 8 + index, start + 8 + following, start + 16 + following, start + 16 + index), 0)
    face(list(range(start + 16, start + 24)), 5)
    # Single front-sight wedge matches the reference's raised notch at the
    # slide/suppressor junction; rear profile is already shaped by the slide.
    prism([(65, 45), (73, 45), (69, 49)], 2.5, 2, 1)

    data = bpy.data.meshes.new('BorisPP7Mesh')
    data.from_pydata([fitted(point) for point in vertices], [], triangles)
    data.update()
    gun = bpy.data.objects.new('BorisPP7', data)
    scene.collection.objects.link(gun)
    gun['boris_role'], gun['boris_weapon_id'] = 'weapon', 'pp7'
    gun['authoring_note'] = 'Silenced PP7 from supplied visual references; rigid to the accepted right-hand pose. Single-round runtime configuration lives in weapons.json.'
    attach(gun, rig)
    for name, rgb in (
            ('PP7_Slide', (44, 47, 52)), ('PP7_SlideEdge', (66, 70, 76)),
            ('PP7_Grip', (24, 26, 29)), ('PP7_Suppressor', (29, 31, 35)),
            ('PP7_SuppressorEdge', (43, 46, 51)), ('PP7_Bore', (5, 6, 7))):
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        material.node_tree.nodes.clear()
        bsdf = material.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
        output = material.node_tree.nodes.new('ShaderNodeOutputMaterial')
        material.node_tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
        bsdf.inputs['Base Color'].default_value = (*(value / 255 for value in rgb), 1)
        bsdf.inputs['Roughness'].default_value = 1
        bsdf.inputs['Specular IOR Level'].default_value = 0
        data.materials.append(material)
    for polygon, color in zip(data.polygons, colors):
        polygon.material_index = color
    # Consistent outward winding is necessary for native backface culling.
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    muzzle = fitted((168, 0, 39))
    gun['boris_muzzle_local'] = list(native_hand.inverted() @ conversion @ muzzle)

    klobb = bpy.data.objects['BorisKlobb']
    klobb_muzzle = conversion.inverted() @ native_hand @ Vector(klobb['boris_muzzle_local'])
    flash_data = bpy.data.objects['BorisKlobbMuzzleFlash'].data.copy()
    flash_data.name = 'BorisPP7MuzzleFlashMesh'
    for vertex in flash_data.vertices:
        vertex.co += muzzle - klobb_muzzle
    flash = bpy.data.objects.new('BorisPP7MuzzleFlash', flash_data)
    scene.collection.objects.link(flash)
    flash['boris_role'], flash['boris_weapon_id'] = 'weapon_flash', 'pp7'
    flash['authoring_note'] = 'Same pointed flash dimensions and colors as Klobb, translated to the PP7 suppressor tip.'
    attach(flash, rig)
    rig.animation_data.action, rig.animation_data.action_slot = prior_action, prior_slot
    scene.frame_set(prior_frame, subframe=prior_subframe)
    for name, matrix in basis.items():
        rig.pose.bones[name].matrix_basis = matrix
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report = dict(vertices=len(data.vertices), triangles=len(data.polygons),
                  muzzle_local=list(gun['boris_muzzle_local']), muzzle_pose_forward_up=[168, 39],
                  flash_vertices=len(flash_data.vertices), flash_triangles=len(flash_data.polygons),
                  flash_matches_klobb_dimensions=True, materials=[m.name for m in data.materials],
                  source_before_sha256=source_hash,
                  source_after_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest())
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
