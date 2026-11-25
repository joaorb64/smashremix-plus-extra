"""One-time Klobb asset import; ordinary builds only read the saved .blend.

Run with the accepted Boris source open and --input-dir pointing at the safely
extracted OBJ/MTL/PNG folder. Existing meshes, materials, rig and Actions are
preserved. The two new Down-B Actions are replaceable animation placeholders.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.humanoid.profile import load_profile
from scripts.humanoid.rig import RIG_NAME, runtime_world_matrices

SOURCE_GRIP = (-13.5, 3.5, -.0188135)
SOURCE_MUZZLE = (19.485147, 13.474246, -.0188135)
SOURCE_SCALE = .0075
FLASH_SCALE = .6
EVENTS = {'SWITCH_WEAPON': 6, 'GUN_HIDE': 14}
QUANTIZATION_FIT = ((40, -.18), (104, .08))


def parse_asset(folder):
    """Parse the supplied triangle asset as data, with local-only texture paths."""
    positions, uvs, faces, maps = [], [], [], {}
    material = None
    for line in (folder / 'Klobb.mtl').read_text().splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == 'newmtl':
            material = fields[1]
        elif fields[0] == 'map_Kd':
            image = (folder / fields[1]).resolve()
            if image.parent != folder.resolve():
                raise ValueError('Texture must remain inside the supplied asset folder')
            maps[material] = image
    for line in (folder / 'Klobb.obj').read_text().splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == 'v':
            positions.append(Vector(tuple(map(float, fields[1:4]))))
        elif fields[0] == 'vt':
            uvs.append(tuple(map(float, fields[1:3])))
        elif fields[0] == 'usemtl':
            material = fields[1]
        elif fields[0] == 'f':
            if len(fields) != 4:
                raise ValueError('The supplied Klobb must already be triangulated')
            corners = [tuple(int(c) - 1 for c in field.split('/')[:2]) for field in fields[1:]]
            if material not in maps:
                raise ValueError(f'Missing Klobb material {material}')
            faces.append((material, corners))
    if len(faces) != 350 or len(set(map(tuple, positions))) != 215:
        raise ValueError('Unexpected supplied Klobb geometry')
    return positions, uvs, faces, maps


def attach(obj, rig):
    # Blender 5.2 mesh copies retain vertex-group names and weights.
    obj.vertex_groups.clear()
    group = obj.vertex_groups.new(name='hand.R')
    group.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')
    modifier = obj.modifiers.new('Humanoid rigid attachment', 'ARMATURE')
    modifier.object = rig
    modifier.use_vertex_groups = True
    modifier.use_bone_envelopes = False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--replace-source', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if args.output.exists() and not args.replace_source:
        raise FileExistsError('Existing authored source requires --replace-source')
    if any(bpy.data.objects.get(name) for name in ('BorisKlobb', 'BorisKlobbMuzzleFlash')):
        raise ValueError('Klobb already exists; edit its authored meshes instead of reimporting')
    if any(bpy.data.actions.get(name) for name in ('BORIS_DSP_GROUND', 'BORIS_DSP_AIR')):
        raise ValueError('Switch Actions already exist; never overwrite user-authored Actions')
    profile = load_profile()
    rig = bpy.data.objects[RIG_NAME]
    original_action = rig.animation_data.action
    original_slot = rig.animation_data.action_slot
    scene = bpy.context.scene
    original_frame, original_subframe = scene.frame_current, scene.frame_subframe
    original_basis = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    before_bones = [(b.name, b.parent.name if b.parent else None,
                     tuple(tuple(row) for row in b.matrix_local)) for b in rig.data.bones]
    firing = bpy.data.actions['BORIS_NSP_GROUND']
    rig.animation_data.action = firing
    rig.animation_data.action_slot = firing.slots[0]
    scene.frame_set(0)
    lowered = {b.name: b.rotation_euler.copy() for b in rig.pose.bones}
    scene.frame_set(firing.pose_markers['SHOT_1'].frame)
    bpy.context.view_layer.update()
    raised = {b.name: b.rotation_euler.copy() for b in rig.pose.bones}
    pose_hand = rig.pose.bones['hand.R'].matrix.copy()
    to_rest = rig.data.bones['hand.R'].matrix_local @ pose_hand.inverted()
    wrist = pose_hand.translation

    def fit(point):
        delta = (Vector(point) - Vector(SOURCE_GRIP)) * SOURCE_SCALE
        # This asset is +X forward, +Y up, unlike the RC-P90 OBJ.
        return to_rest @ (wrist + Vector((-delta.z, -delta.x, delta.y)))

    positions, uvs, faces, maps = parse_asset(args.input_dir)
    verts, indices, face_uvs, face_materials, unique = [], [], [], [], {}
    for material, corners in faces:
        face = []
        for position, uv in corners:
            point = tuple(positions[position])
            if point not in unique:
                unique[point] = len(verts)
                verts.append(fit(point))
            face.append(unique[point])
        indices.append(face)
        face_uvs.append([uvs[uv] for _, uv in corners])
        face_materials.append(material)
    data = bpy.data.meshes.new('BorisKlobbMesh')
    data.from_pydata(verts, [], indices)
    data.update()
    gun = bpy.data.objects.new('BorisKlobb', data)
    scene.collection.objects.link(gun)
    gun['boris_role'], gun['boris_weapon_id'] = 'weapon', 'klobb'
    attach(gun, rig)
    textures, material_indices = [], {}
    for name, path in maps.items():
        mat = bpy.data.materials.new('Klobb_' + name)
        mat.use_nodes = True
        mat.node_tree.nodes.clear()
        bsdf = mat.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
        output = mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
        mat.node_tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
        image = bpy.data.images.load(str(path), check_existing=False)
        image.pack()
        image.colorspace_settings.name = 'sRGB'
        if tuple(image.size) == (1, 1):
            bsdf.inputs['Base Color'].default_value = tuple(image.pixels[:4])
        else:
            tex = mat.node_tree.nodes.new('ShaderNodeTexImage')
            tex.image = image
            tex.interpolation = 'Closest'
            tex.extension = 'REPEAT'
            mat.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = 1
        bsdf.inputs['Specular IOR Level'].default_value = 0
        material_indices[name] = len(data.materials)
        data.materials.append(mat)
        textures.append({'source': path.name, 'size': list(image.size),
                         'packed': bool(image.packed_file), 'flat_color': tuple(image.size) == (1, 1)})
    uv_layer = data.uv_layers.new(name='UVMap')
    for poly, uv_values, material in zip(data.polygons, face_uvs, face_materials):
        poly.material_index = material_indices[material]
        for loop, uv in zip(poly.loop_indices, uv_values):
            uv_layer.data[loop].uv = uv
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    native_hand = runtime_world_matrices(profile)[12]
    # Two narrow supplied edge pairs otherwise round to identical native
    # signed-16 positions. Sub-millimeter fitting corrections preserve all
    # 350 source triangles and UVs without weakening export validation.
    to_local = native_hand.inverted() @ conversion
    for index, delta in QUANTIZATION_FIT:
        point = to_local @ data.vertices[index].co
        point.x += delta
        data.vertices[index].co = to_local.inverted() @ point
    muzzle = fit(SOURCE_MUZZLE)
    gun['boris_muzzle_local'] = list(native_hand.inverted() @ conversion @ muzzle)
    gun['authoring_note'] = 'Rigid Klobb, fitted to the accepted right-hand firing pose. Runtime controls weapon visibility.'

    old_gun = bpy.data.objects['BorisRCP90']
    old_flash = bpy.data.objects['BorisMuzzleFlash']
    old_muzzle = conversion.inverted() @ native_hand @ Vector(old_gun['boris_muzzle_local'])
    flash_data = old_flash.data.copy()
    flash_data.name = 'BorisKlobbMuzzleFlashMesh'
    for vertex in flash_data.vertices:
        vertex.co = muzzle + (vertex.co - old_muzzle) * FLASH_SCALE
    flash = bpy.data.objects.new('BorisKlobbMuzzleFlash', flash_data)
    scene.collection.objects.link(flash)
    flash['boris_role'], flash['boris_weapon_id'] = 'weapon_flash', 'klobb'
    flash['authoring_note'] = 'Accepted pointed flash at 60% dimensions, anchored to Klobb barrel tip. Three animation ticks per shot.'
    attach(flash, rig)
    old_gun['boris_role'], old_gun['boris_weapon_id'] = 'weapon', 'rcp90'
    old_flash['boris_role'], old_flash['boris_weapon_id'] = 'weapon_flash', 'rcp90'

    visible = {j['name'] for j in profile['joints'] if j['index'] not in profile['authoring']['immutable_joints']}
    for name in ('BORIS_DSP_GROUND', 'BORIS_DSP_AIR'):
        action = bpy.data.actions.new(name)
        action.use_fake_user = True
        action['boris_placeholder'] = True
        action['authoring_note'] = 'Replaceable one-handed weapon presentation. SWITCH_WEAPON commits at 6; GUN_HIDE 14; finish 20. Keep ground/air schedules matched.'
        rig.animation_data.action = action
        for frame, weight in ((0, 0), (3, .55), (6, 1), (13, 1), (14, .5), (20, 0)):
            for bone in rig.pose.bones:
                bone.location = (0, 0, 0)
                bone.scale = (1, 1, 1)
                bone.rotation_euler = tuple(a + (b - a) * weight for a, b in zip(lowered[bone.name], raised[bone.name]))
                if bone.name in visible:
                    bone.keyframe_insert('rotation_euler', frame=frame, group=bone.name)
            rig.pose.bones['pelvis'].keyframe_insert('location', frame=frame, group='pelvis')
        for marker, frame in EVENTS.items():
            action.pose_markers.new(marker).frame = frame
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for point in curve.keyframe_points:
                            point.interpolation = 'LINEAR'
    rig.animation_data.action = original_action
    rig.animation_data.action_slot = original_slot
    scene.frame_set(original_frame, subframe=original_subframe)
    for name, basis in original_basis.items():
        rig.pose.bones[name].matrix_basis = basis
    bpy.context.view_layer.update()
    after_bones = [(b.name, b.parent.name if b.parent else None,
                    tuple(tuple(row) for row in b.matrix_local)) for b in rig.data.bones]
    assert after_bones == before_bones
    bpy.context.preferences.filepaths.save_version = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report = dict(vertices=len(verts), triangles=len(faces), textures=textures,
                  source_scale=SOURCE_SCALE, source_grip=SOURCE_GRIP, source_muzzle=SOURCE_MUZZLE,
                  quantization_fit=[{'vertex': i, 'native_local_x_delta': delta} for i, delta in QUANTIZATION_FIT],
                  muzzle_local=list(gun['boris_muzzle_local']), flash_scale=FLASH_SCALE,
                  flash_vertices=len(flash_data.vertices), flash_triangles=len(flash_data.polygons),
                  placeholder_actions=['BORIS_DSP_GROUND', 'BORIS_DSP_AIR'], events=EVENTS,
                  duration_ticks=20, skeleton_unchanged=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
