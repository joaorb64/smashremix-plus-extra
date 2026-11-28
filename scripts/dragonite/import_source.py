"""Recover all supplied Dragonite source joints and the original rigid skin.

The Collada exporter stores raw Z-up geometry, a bind-shape rotation into its
Y-up scene, and an inconsistent unit label. Apply the actual scene/bind-shape
matrices, preserve authored units, and compare to the accepted OBJ geometry.
No native donor, fit, animation or fighter is created by this source import.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.giants.render_supplied_source import render_views

NS = {'c': 'http://www.collada.org/2005/11/COLLADASchema'}
DAE_SHA = '909a8fde593c173b193e31844df8e1a8c1772e7f9a0f4f01618847c22e8df27e'
TEXTURE_SHA = '5fbb39322e63ebff4be26ea57b9d6ecb39e24e34c6f922b57165e83f9bcafb2b'
OBJ_SHA = '9c147957c1701636e62c83a89264671143e4bfbeb00ca510a916fb6111d0ccfc'
A = Matrix(((1., 0., 0., 0.), (0., 0., -1., 0.),
            (0., 1., 0., 0.), (0., 0., 0., 1.)))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def numbers(node, kind=float):
    return [kind(value) for value in node.text.split()]


def matrix(node):
    values = numbers(node)
    return Matrix([values[i:i + 4] for i in range(0, 16, 4)])


def triangle_key(points):
    corners = [tuple(round(float(v), 4) for v in point) for point in points]
    return min(tuple(corners[i:] + corners[:i]) for i in range(3))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use the coordinator existing shared heavy-resource lease')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source, output = args.source_dir.resolve(), args.output_dir.resolve()
    dae, texture, obj = source / 'dragonite.DAE', source / 'model138.png', source / 'dragonite.obj'
    if (sha(dae), sha(texture), sha(obj)) != (DAE_SHA, TEXTURE_SHA, OBJ_SHA) or output.exists():
        raise ValueError('Exact supplied selected source and fresh output required')
    original_hashes = {str(p): sha(p) for p in source.iterdir() if p.is_file()}
    document = ET.parse(dae).getroot()
    if document.findtext('c:asset/c:up_axis', namespaces=NS) != 'Y_UP':
        raise ValueError('Actual Collada scene-axis contract changed')
    nodes = {node.get('id'): node for node in document.iter() if node.get('id')}

    def array(reference):
        node = nodes[reference.lstrip('#')]
        stride = int(node.find('c:technique_common/c:accessor', NS).get('stride', '1'))
        values = numbers(node.find('c:float_array', NS))
        return [values[i:i + stride] for i in range(0, len(values), stride)]

    mesh_xml = document.find('c:library_geometries/c:geometry/c:mesh', NS)
    triangles = mesh_xml.find('c:triangles', NS)
    inputs = {node.get('semantic'): node for node in triangles.findall('c:input', NS)}
    vertices_xml = nodes[inputs['VERTEX'].get('source').lstrip('#')]
    raw_positions = array(vertices_xml.find('c:input[@semantic="POSITION"]', NS).get('source'))
    normals = array(inputs['NORMAL'].get('source'))
    uv = array(inputs['TEXCOORD'].get('source'))
    width = max(int(node.get('offset')) for node in inputs.values()) + 1
    encoded = numbers(triangles.find('c:p', NS), int)
    corners = [encoded[i:i + width] for i in range(0, len(encoded), width)]
    vertex_offset, normal_offset, uv_offset = (int(inputs[key].get('offset'))
                                             for key in ('VERTEX', 'NORMAL', 'TEXCOORD'))
    faces = [[row[vertex_offset] for row in corners[i:i + 3]] for i in range(0, len(corners), 3)]
    if len(raw_positions) != 785 or len(faces) != 1554:
        raise ValueError('All actual source vertices/faces are required')
    skin = document.find('c:library_controllers/c:controller/c:skin', NS)
    bind_shape = matrix(skin.find('c:bind_shape_matrix', NS))
    geometry_conversion = A @ bind_shape
    if max(abs(geometry_conversion[r][c] - float(r == c)) for r in range(4) for c in range(4)) > 1e-7:
        raise ValueError('Actual source scene/bind-shape rotations no longer cancel')
    positions = [geometry_conversion @ Vector(row[:3]) for row in raw_positions]
    world, parents = {}, {}

    def visit(node, parent_world, parent_joint=None):
        transform = node.find('c:matrix', NS)
        current = parent_world @ (matrix(transform) if transform is not None else Matrix.Identity(4))
        name = node.get('sid') or node.get('name')
        if node.get('type') == 'JOINT':
            world[name], parents[name] = current, parent_joint
            parent_joint = name
        for child in node.findall('c:node', NS):
            visit(child, current, parent_joint)

    for node in document.findall('c:library_visual_scenes/c:visual_scene/c:node', NS):
        visit(node, Matrix.Identity(4))
    joint_source = skin.find('c:joints/c:input[@semantic="JOINT"]', NS).get('source')
    weighted_names = nodes[joint_source.lstrip('#')].find('c:Name_array', NS).text.split()
    if len(world) != 27 or len(weighted_names) != 24 or not set(weighted_names) <= set(world):
        raise ValueError('Preserve all27 original source joints and24 weighted owners')
    inverse_source = skin.find('c:joints/c:input[@semantic="INV_BIND_MATRIX"]', NS).get('source')
    inverse_binds = array(inverse_source)
    residual = 0.
    for name, values in zip(weighted_names, inverse_binds):
        original_bind = world[name] @ Matrix([values[i:i + 4] for i in range(0, 16, 4)])
        residual = max(residual, max(abs(original_bind[r][c] - float(r == c)) for r in range(4) for c in range(4)))
    if residual > .00008:
        raise ValueError('Original scene joints and inverse binds disagree')

    # The inspected OBJ is Y-up. Its existing default import applies A.
    obj_vertices, obj_faces = [], []
    for line in obj.read_text().splitlines():
        if line.startswith('v '):
            obj_vertices.append(A @ Vector(list(map(float, line.split()[1:4]))))
        elif line.startswith('f '):
            face = [int(value.split('/')[0]) - 1 for value in line.split()[1:]]
            if len(face) != 3:
                raise ValueError('Accepted source OBJ triangulation changed')
            obj_faces.append(face)
    source_triangles = Counter(triangle_key([positions[v] for v in face]) for face in faces)
    obj_triangles = Counter(triangle_key([obj_vertices[v] for v in face]) for face in obj_faces)
    if source_triangles != obj_triangles:
        raise ValueError('Actual Collada source surface differs from the inspected OBJ at1e-4 source precision')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh = bpy.data.meshes.new('DragoniteOriginalWiiUGeometry')
    mesh.from_pydata(positions, [], faces)
    mesh.update()
    normal_matrix = geometry_conversion.to_3x3().inverted().transposed()
    mesh.normals_split_custom_set([normal_matrix @ Vector(normals[row[normal_offset]][:3]) for row in corners])
    actor = bpy.data.objects.new('DragoniteOriginalWiiU', mesh)
    bpy.context.scene.collection.objects.link(actor)
    layer = mesh.uv_layers.new(name='OriginalDiffuseUV')
    for loop, row in zip(mesh.loops, corners):
        layer.data[loop.index].uv = uv[row[uv_offset]][:2]
    material = bpy.data.materials.new('DragoniteOriginalDiffuse512')
    material.use_nodes = True
    graph = material.node_tree
    graph.nodes.clear()
    image = bpy.data.images.load(str(texture), check_existing=True)
    image.pack()
    node = graph.nodes.new('ShaderNodeTexImage')
    node.image, node.interpolation = image, 'Closest'
    shader = graph.nodes.new('ShaderNodeBsdfPrincipled')
    shader.inputs['Roughness'].default_value = 1.
    graph.links.new(node.outputs['Color'], shader.inputs['Base Color'])
    graph.links.new(node.outputs['Alpha'], shader.inputs['Alpha'])
    graph.links.new(shader.outputs['BSDF'], graph.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
    mesh.materials.append(material)
    armature = bpy.data.armatures.new('DragoniteOriginal27JointSkin')
    rig = bpy.data.objects.new('DragoniteSourceRig27', armature)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for name, transform in world.items():
        bone = armature.edit_bones.new(name)
        bone.matrix = A @ transform
        bone.length = 1.
    for name, parent in parents.items():
        if parent is not None:
            armature.edit_bones[name].parent = armature.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    weights_xml = skin.find('c:vertex_weights', NS)
    weight_inputs = {node.get('semantic'): node for node in weights_xml.findall('c:input', NS)}
    values = array(weight_inputs['WEIGHT'].get('source'))
    counts = numbers(weights_xml.find('c:vcount', NS), int)
    encoded = numbers(weights_xml.find('c:v', NS), int)
    weight_width = max(int(node.get('offset')) for node in weight_inputs.values()) + 1
    joint_offset, weight_offset = (int(weight_inputs[key].get('offset')) for key in ('JOINT', 'WEIGHT'))
    groups = [actor.vertex_groups.new(name=name) for name in weighted_names]
    owners, cursor = [], 0
    for index, count in enumerate(counts):
        if count != 1:
            raise ValueError('Actual source rigid skin contract changed')
        row = encoded[cursor:cursor + weight_width]
        cursor += weight_width
        weight = values[row[weight_offset]][0]
        if abs(weight - 1.) > 1e-6:
            raise ValueError('Preserve actual full source skin weights')
        groups[row[joint_offset]].add([index], weight, 'REPLACE')
        owners.append(weighted_names[row[joint_offset]])
    if len(counts) != 785 or cursor != len(encoded):
        raise ValueError('Complete source skin stream required')
    modifier = actor.modifiers.new('OriginalWiiUSkin', 'ARMATURE')
    modifier.object = rig
    actor.parent = rig
    bpy.context.view_layer.update()
    evaluated = actor.evaluated_get(bpy.context.evaluated_depsgraph_get())
    rest_error = max((vertex.co - point).length for vertex, point in zip(evaluated.data.vertices, positions))
    if rest_error > .0001:
        raise ValueError('Original source rig reconstruction changes the source rest surface')
    rig['source_game'] = 'Super Smash Bros. for Wii U (stage model)'
    rig['source_DAE_sha256'] = DAE_SHA
    rig['native_fit_pending'] = True
    bpy.context.scene['source_units_policy'] = 'Preserve authored numeric units; asset meter=.0254/name=centimeter is inconsistent; native scale is a separate fit choice'
    output.mkdir(parents=True)
    candidate = output / 'dragonite-source-rig.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate), relative_remap=False)
    report = dict(pass_all=True, candidate=str(candidate), candidate_sha256=sha(candidate),
        original_files=original_hashes, source_vertices=785, source_faces=1554,
        original_source_joint_count=27, weighted_source_joint_count=24,
        original_source_joint_parents=parents, original_source_joint_scene_world={name: [list(row) for row in transform] for name, transform in world.items()},
        weighted_source_owner_per_vertex=owners,
        actual_source_face_owner_counts=dict(Counter(len({owners[v] for v in face}) for face in faces)),
        source_inverse_bind_residual=residual, source_rest_vertex_error=rest_error,
        accepted_OBJ_triangle_positions_match_1e4=True,
        scene_Yup_to_Blender_Zup=[list(row) for row in A], source_bind_shape=[list(row) for row in bind_shape],
        source_units_preserved_without_inferred_meter_scaling=True,
        original_diffuse_sha256=TEXTURE_SHA, original_diffuse_dimensions=[512, 512],
        original_UVs_normals_and_rigid_weights_preserved=True,
        views=render_views(output, [actor]), native_fit=False, installed=False, gameplay_acceptance=False)
    if any(sha(path) != digest for path, digest in original_hashes.items()):
        raise ValueError('Original supplied source member changed')
    (output / 'source-rig.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(pass_all=True, source_faces=1554, source_joints=27, weighted_owners=24,
                          original_OBJ_match=True, native_fit=False, installed=False)))


if __name__ == '__main__':
    main()
