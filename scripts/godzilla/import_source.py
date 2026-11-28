"""Recover the supplied DS Godzilla mesh, UVs and complete source skin.

Blender 5 has no Collada importer. Read the selected file directly, preserving
its Z-up scene, original 32-joint bind matrices and per-vertex weights. This is
source preparation; it neither substitutes a mesh nor claims a native fighter.
Run through the existing heavy_resource.py lease.
"""
import argparse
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
DAE_SHA = '8e42dd6db213df294277944054cf264b0f4e0fd68b8418a31831793fff46ae8a'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def numbers(node, kind=float):
    return [kind(v) for v in node.text.split()]


def matrix(node):
    values = numbers(node)
    return Matrix([values[i:i + 4] for i in range(0, 16, 4)])


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use the existing shared heavy-resource lease')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source = args.source_dir.resolve()
    dae, texture = source / 'Godzilla.dae', source / 'godzilla_64.png'
    if sha(dae) != DAE_SHA:
        raise ValueError('Use the exact supplied DS Godzilla source')
    texture_sha = sha(texture)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    document = ET.parse(dae).getroot()
    if document.findtext('c:asset/c:up_axis', namespaces=NS) != 'Z_UP':
        raise ValueError('Preserve the actual source axes')
    nodes = {n.get('id'): n for n in document.iter() if n.get('id')}

    def array(reference):
        node = nodes[reference.lstrip('#')]
        accessor = node.find('c:technique_common/c:accessor', NS)
        values = numbers(node.find('c:float_array', NS))
        stride = int(accessor.get('stride', '1'))
        return [values[i:i + stride] for i in range(0, len(values), stride)]

    mesh_xml = document.find('c:library_geometries/c:geometry/c:mesh', NS)
    triangles = mesh_xml.find('c:triangles', NS)
    inputs = {n.get('semantic'): n for n in triangles.findall('c:input', NS)}
    vertices_xml = nodes[inputs['VERTEX'].get('source').lstrip('#')]
    positions = array(vertices_xml.find('c:input[@semantic="POSITION"]', NS).get('source'))
    uvs = array(inputs['TEXCOORD'].get('source'))
    normals = array(inputs['NORMAL'].get('source'))
    width = max(int(n.get('offset')) for n in inputs.values()) + 1
    indices = numbers(triangles.find('c:p', NS), int)
    corners = [indices[i:i + width] for i in range(0, len(indices), width)]
    vertex_offset, uv_offset = (int(inputs[k].get('offset')) for k in ('VERTEX', 'TEXCOORD'))
    normal_offset = int(inputs['NORMAL'].get('offset'))
    faces = [[r[vertex_offset] for r in corners[i:i + 3]] for i in range(0, len(corners), 3)]
    if len(positions) != 1094 or len(faces) != 600:
        raise ValueError('Exact selected geometry required')
    skin = document.find('c:library_controllers/c:controller/c:skin', NS)
    joint_source = skin.find('c:joints/c:input[@semantic="JOINT"]', NS).get('source')
    joint_names = nodes[joint_source.lstrip('#')].find('c:Name_array', NS).text.split()
    if len(joint_names) != 32:
        raise ValueError('Preserve all 32 original source joints')
    bind_shape = matrix(skin.find('c:bind_shape_matrix', NS))
    if max(abs(bind_shape[r][c] - float(r == c)) for r in range(4) for c in range(4)) > 1e-8:
        raise ValueError('Unexpected source bind-shape transform')
    world, parents = {}, {}

    def visit(node, parent_matrix, parent_joint=None):
        transform = node.find('c:matrix', NS)
        current = parent_matrix @ (matrix(transform) if transform is not None else Matrix.Identity(4))
        name = node.get('sid') or node.get('name')
        if name in joint_names:
            world[name], parents[name] = current, parent_joint
            parent_joint = name
        for child in node.findall('c:node', NS):
            visit(child, current, parent_joint)

    for node in document.findall('c:library_visual_scenes/c:visual_scene/c:node', NS):
        visit(node, Matrix.Identity(4))
    if set(world) != set(joint_names):
        raise ValueError('Every source deform joint needs its real scene transform')
    inverse_source = skin.find('c:joints/c:input[@semantic="INV_BIND_MATRIX"]', NS).get('source')
    inverse_binds = array(inverse_source)
    residual = 0.0
    for name, values in zip(joint_names, inverse_binds):
        identity = world[name] @ Matrix([values[i:i + 4] for i in range(0, 16, 4)])
        residual = max(residual, max(abs(identity[r][c] - float(r == c)) for r in range(4) for c in range(4)))
    if residual > 4e-5:
        raise ValueError('Source scene and inverse-bind matrices disagree')

    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh = bpy.data.meshes.new('GodzillaOriginalDSGeometry')
    mesh.from_pydata(positions, [], faces)
    mesh.update()
    mesh.normals_split_custom_set([normals[c[normal_offset]][:3] for c in corners])
    actor = bpy.data.objects.new('GodzillaOriginalDS', mesh)
    bpy.context.scene.collection.objects.link(actor)
    layer = mesh.uv_layers.new(name='OriginalDiffuseUV')
    for loop, corner in zip(mesh.loops, corners):
        layer.data[loop.index].uv = uvs[corner[uv_offset]][:2]
    material = bpy.data.materials.new('GodzillaOriginalDiffuse')
    material.use_nodes = True
    graph = material.node_tree
    graph.nodes.clear()
    image = bpy.data.images.load(str(texture), check_existing=True)
    image.pack()
    tex = graph.nodes.new('ShaderNodeTexImage')
    tex.image, tex.interpolation = image, 'Closest'
    shader = graph.nodes.new('ShaderNodeBsdfPrincipled')
    shader.inputs['Roughness'].default_value = 1
    graph.links.new(tex.outputs['Color'], shader.inputs['Base Color'])
    graph.links.new(tex.outputs['Alpha'], shader.inputs['Alpha'])
    final = graph.nodes.new('ShaderNodeOutputMaterial')
    graph.links.new(shader.outputs['BSDF'], final.inputs['Surface'])
    mesh.materials.append(material)
    armature = bpy.data.armatures.new('GodzillaOriginal32JointSkin')
    rig = bpy.data.objects.new('GodzillaSourceRig', armature)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for name in joint_names:
        bone = armature.edit_bones.new(name)
        bone.matrix = world[name]
        bone.length = 3.0
    for name, parent in parents.items():
        if parent is not None:
            armature.edit_bones[name].parent = armature.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    weights_xml = skin.find('c:vertex_weights', NS)
    weight_inputs = {n.get('semantic'): n for n in weights_xml.findall('c:input', NS)}
    values = array(weight_inputs['WEIGHT'].get('source'))
    counts = numbers(weights_xml.find('c:vcount', NS), int)
    encoded = numbers(weights_xml.find('c:v', NS), int)
    weight_width = max(int(n.get('offset')) for n in weight_inputs.values()) + 1
    joint_offset, weight_offset = (int(weight_inputs[k].get('offset')) for k in ('JOINT', 'WEIGHT'))
    groups = [actor.vertex_groups.new(name=n) for n in joint_names]
    cursor = 0
    for index, count in enumerate(counts):
        total = 0.0
        for _ in range(count):
            row = encoded[cursor:cursor + weight_width]
            cursor += weight_width
            weight = values[row[weight_offset]][0]
            groups[row[joint_offset]].add([index], weight, 'REPLACE')
            total += weight
        if abs(total - 1) > 1e-6:
            raise ValueError('Actual source skin weights must sum to one')
    if cursor != len(encoded) or len(counts) != len(positions):
        raise ValueError('Complete source skin stream required')
    modifier = actor.modifiers.new('OriginalDSSkin', 'ARMATURE')
    modifier.object = rig
    actor.parent = rig
    bpy.context.view_layer.update()
    evaluated = actor.evaluated_get(bpy.context.evaluated_depsgraph_get())
    rest_error = max((v.co - Vector(p)).length for v, p in zip(evaluated.data.vertices, positions))
    if rest_error > 0.0001:
        raise ValueError('Reconstructed source bind changes the supplied geometry')
    rig['source_game'] = 'Godzilla Unleashed: Double Smash (DS)'
    rig['source_sha256'] = DAE_SHA
    rig['native_rig_pending'] = True
    bpy.context.preferences.filepaths.save_version = 0
    scene_path = output / 'godzilla-source-rig.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(scene_path), relative_remap=False)
    views = render_views(output, [actor])
    if sha(dae) != DAE_SHA or sha(texture) != texture_sha:
        raise ValueError('Original supplied source was modified')
    result = dict(pass_all=True, source_sha256=DAE_SHA, texture_sha256=texture_sha,
                  vertices=len(positions), triangles=len(faces), source_joints=joint_names,
                  parents=parents, inverse_bind_residual=residual, source_rest_vertex_error=rest_error,
                  scene=str(scene_path), scene_sha256=sha(scene_path), views=views,
                  source_axes='Z_UP', native_fit=False, native_fighter=False,
                  source_modified=False, helper_sha256=sha(__file__))
    (output / 'source-rig.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: result[k] for k in ('pass_all', 'triangles', 'source_rest_vertex_error', 'scene')}))


if __name__ == '__main__':
    main()
