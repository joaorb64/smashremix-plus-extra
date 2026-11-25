"""One-time RC-P90 fitting and replaceable neutral-B animation handoff.

Ordinary builds never run this script. It reads the supplied asset data, adds a
rigid weapon to the existing authored scene, and preserves the skeleton and
existing Actions. Run against a backup first; replacing a source requires an
explicit --replace-source. The generated test Actions are placeholders for the
user's authored animation, not a second build-time source of motion.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.humanoid.profile import load_profile
from scripts.humanoid.rig import RIG_NAME, runtime_world_matrices

EVENTS = {'GUN_SHOW': 5, 'SHOT_1': 12, 'SHOT_2': 17, 'SHOT_3': 22, 'GUN_HIDE': 33}
DURATION = 42


def aim_arm(rig, side, wrist):
    """Solve a fixed two-link target, then store ordinary FK pose rotations."""
    upper = rig.pose.bones['upper_arm.' + side]
    fore = rig.pose.bones['forearm.' + side]
    hand = rig.pose.bones['hand.' + side]
    shoulder = upper.head.copy()
    upper_length = (fore.bone.head_local - upper.bone.head_local).length
    fore_length = (hand.bone.head_local - fore.bone.head_local).length
    delta = wrist - shoulder
    distance = delta.length
    if not abs(upper_length - fore_length) < distance < upper_length + fore_length:
        raise ValueError(f'{side} wrist target is outside the existing arm reach')
    direction = delta.normalized()
    along = (upper_length**2 - fore_length**2 + distance**2) / (2 * distance)
    height = math.sqrt(upper_length**2 - along**2)
    outward = Vector((-1 if side == 'R' else 1, .05, -.45))
    outward = (outward - direction * outward.dot(direction)).normalized()
    elbow = shoulder + direction * along + outward * height
    for bone, end in ((upper, elbow), (fore, wrist)):
        bpy.context.view_layer.update()
        start = bone.head.copy()
        rest_rotation = bone.bone.matrix_local.to_quaternion()
        rest_direction = rest_rotation @ Vector((0, 1, 0))
        rotation = rest_direction.rotation_difference((end - start).normalized()) @ rest_rotation
        bone.matrix = Matrix.LocRotScale(start, rotation, (1, 1, 1))
        bone.location = (0, 0, 0)
        bone.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    hand.matrix = Matrix.LocRotScale(hand.head, hand.bone.matrix_local.to_quaternion(), (1, 1, 1))
    hand.location = (0, 0, 0)
    hand.scale = (1, 1, 1)
    bpy.context.view_layer.update()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--replace-source', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if args.output.exists() and not args.replace_source:
        raise FileExistsError('Existing authored source requires --replace-source')
    if bpy.data.objects.get('BorisRCP90'):
        raise ValueError('RC-P90 already exists; edit the authored mesh instead of reimporting')
    rig = bpy.data.objects[RIG_NAME]
    before_bones = [(b.name, b.parent.name if b.parent else None,
                     tuple(tuple(r) for r in b.matrix_local)) for b in rig.data.bones]
    original_actions = set(bpy.data.actions)
    old_action = rig.animation_data.action
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()

    # World-space fitting pose. The front of this authored Boris is -Y.
    right_wrist = Vector((-.17, -.24, 1.40))
    aim_arm(rig, 'R', right_wrist)
    aim_hand = rig.pose.bones['hand.R'].matrix.copy()
    rest_hand = rig.data.bones['hand.R'].matrix_local.copy()
    to_rest = rest_hand @ aim_hand.inverted()
    scale = .0035
    source_grip = Vector((12, 0, 4))

    def in_aim(source_xyz):
        d = (Vector(source_xyz) - source_grip) * scale
        # OBJ muzzle is -X, up is +Y, depth is Z.
        return right_wrist + Vector((-d.z, d.x, d.y))

    support = in_aim((-33, -5, -9))
    aim_arm(rig, 'L', support)
    aimed = {bone.name: bone.rotation_euler.copy() for bone in rig.pose.bones}

    # Parse OBJ/MTL data directly so arbitrary document content is never code.
    positions, uvs, faces = [], [], []
    current_material = None
    material_maps = {}
    for line in (args.input_dir / 'RCP90.mtl').read_text().splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == 'newmtl':
            current_material = fields[1]
        elif fields[0] == 'map_Kd':
            material_maps[current_material] = fields[1]
    for line in (args.input_dir / 'RCP90.obj').read_text().splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == 'v':
            positions.append(Vector(tuple(map(float, fields[1:4]))))
        elif fields[0] == 'vt':
            uvs.append(tuple(map(float, fields[1:3])))
        elif fields[0] == 'usemtl':
            current_material = fields[1]
        elif fields[0] == 'f':
            if len(fields) != 4:
                raise ValueError('The supplied gun is expected to contain triangles')
            corners = [tuple(int(c) - 1 for c in f.split('/')[:2]) for f in fields[1:]]
            faces.append((current_material, corners))
    verts, indices, face_uvs, face_materials = [], [], [], []
    unique = {}
    for material, corners in faces:
        face = []
        for index, uv in corners:
            point = tuple(positions[index])
            if point not in unique:
                unique[point] = len(verts)
                verts.append(to_rest @ in_aim(point))
            face.append(unique[point])
        indices.append(face)
        face_uvs.append([uvs[uv] for _, uv in corners])
        face_materials.append(material)
    data = bpy.data.meshes.new('BorisRCP90Mesh')
    data.from_pydata(verts, [], indices)
    data.update()
    gun = bpy.data.objects.new('BorisRCP90', data)
    bpy.context.scene.collection.objects.link(gun)
    gun['boris_role'] = 'rcp90'
    group = gun.vertex_groups.new(name='hand.R')
    group.add(list(range(len(data.vertices))), 1.0, 'REPLACE')
    mod = gun.modifiers.new('Humanoid rigid attachment', 'ARMATURE')
    mod.object = rig
    mod.use_vertex_groups = True
    mod.use_bone_envelopes = False
    material_indices = {}
    textures = []
    for name, image_name in material_maps.items():
        mat = bpy.data.materials.new('RCP90_' + name)
        mat.use_nodes = True
        mat.node_tree.nodes.clear()
        bsdf = mat.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
        output = mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
        mat.node_tree.links.new(bsdf.outputs[0], output.inputs['Surface'])
        path = (args.input_dir / image_name).resolve()
        if path.parent != args.input_dir.resolve():
            raise ValueError('Texture must be inside the supplied asset folder')
        image = bpy.data.images.load(str(path), check_existing=False)
        image.pack()
        image.colorspace_settings.name = 'sRGB'
        if tuple(image.size) == (1, 1):
            # The one-pixel swatch is an opaque flat color, avoiding a tiny tile.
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
        textures.append({'source': image_name, 'size': list(image.size), 'packed': bool(image.packed_file)})
    uv_layer = data.uv_layers.new(name='UVMap')
    for poly, uvs_for_face, material in zip(data.polygons, face_uvs, face_materials):
        poly.material_index = material_indices[material]
        for loop, uv in zip(poly.loop_indices, uvs_for_face):
            uv_layer.data[loop].uv = uv
    profile = load_profile()
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    muzzle = to_rest @ in_aim((-88.572144, 1.6, 0))
    local_muzzle = runtime_world_matrices(profile)[12].inverted() @ conversion @ muzzle
    gun['boris_muzzle_local'] = list(local_muzzle)
    gun['authoring_note'] = 'Rigid RC-P90; runtime visibility is controlled by neutral-B events, not Blender hide keys.'

    # Key every permitted pose rotation, with ordinary FK channels. Existing
    # Actions remain untouched. New Actions are explicitly marked placeholders.
    visible = {j['name'] for j in profile['joints'] if j['index'] not in profile['authoring']['immutable_joints']}
    keys = [(0, 0, 0), (5, .45, 0), (10, 1, 0), (12, 1, 0), (13, 1, .055),
            (16, 1, 0), (17, 1, 0), (18, 1, .055), (21, 1, 0),
            (22, 1, 0), (23, 1, .055), (27, 1, 0), (33, .35, 0), (42, 0, 0)]
    for name in ('BORIS_NSP_GROUND', 'BORIS_NSP_AIR'):
        action = bpy.data.actions.new(name)
        action.use_fake_user = True
        action['boris_placeholder'] = True
        action['authoring_note'] = 'Replaceable RC-P90 test animation; preserve marker names and matching ground/air timing.'
        rig.animation_data.action = action
        for frame, weight, recoil in keys:
            for bone in rig.pose.bones:
                bone.location = (0, 0, 0)
                bone.scale = (1, 1, 1)
                rotation = Euler(tuple(value * weight for value in aimed[bone.name]), 'XYZ')
                if bone.name in ('forearm.R', 'forearm.L'):
                    rotation.x += recoil
                bone.rotation_euler = rotation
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
    after_bones = [(b.name, b.parent.name if b.parent else None,
                    tuple(tuple(r) for r in b.matrix_local)) for b in rig.data.bones]
    assert before_bones == after_bones
    assert original_actions.issubset(set(bpy.data.actions))
    rig.animation_data.action = bpy.data.actions['BORIS_NSP_GROUND']
    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = DURATION
    bpy.context.scene.frame_set(12)
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report = {'triangles': len(indices), 'vertices': len(verts), 'textures': textures,
              'muzzle_local': list(local_muzzle), 'source_scale': scale,
              'placeholder_actions': ['BORIS_NSP_GROUND', 'BORIS_NSP_AIR'],
              'events': EVENTS, 'duration_ticks': DURATION, 'skeleton_unchanged': before_bones == after_bones,
              'prior_action': old_action.name if old_action else None}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
