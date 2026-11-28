"""Recover the exact MechAlpha skin beside the preserved five-gun source study.

Keeps a complete original39-joint/1650-face reference. The editable visible
copy retains the selected1614 source faces and912 existing cannon faces,
original blended skin, and four added mount/spin bones. No native ownership
simplification, donor fitting, animations, projectiles or package installation.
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
DAE_SHA = '3c547336d11fc39597addc7b12097d5ddc937e917d1184ba79860939c217ff0f'
OBJ_SHA = 'fc2dab8d81b169ea5b6201194eab1663c8665cdc7745fe87c19b69278cad66d4'
STUDY_SHA = '3900ce35377b83c12baa4f96b48171bb7fa26685b821455b9fb289957263bf64'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def numbers(node, kind=float):
    return [kind(value) for value in node.text.split()]


def matrix(node):
    values = numbers(node)
    return Matrix([values[i:i + 4] for i in range(0, 16, 4)])


def mesh_fingerprint(obj):
    return digest(dict(vertices=[list(v.co) for v in obj.data.vertices],
        polygons=[(list(p.vertices), p.material_index, p.use_smooth) for p in obj.data.polygons],
        UVs={layer.name: [list(v.uv) for v in layer.data] for layer in obj.data.uv_layers},
        materials=[material.name for material in obj.data.materials],
        world=[list(row) for row in obj.matrix_world],
        custom_normals=[list(normal.vector) for normal in obj.data.corner_normals],
        auto_smooth=obj.data.has_custom_normals))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', type=Path, required=True)
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source, study, output = (p.resolve() for p in (args.source_dir, args.study_dir, args.output_dir))
    dae, obj, blend = source / 'MechRex.dae', source / 'MechRex.obj', study / 'mech-rex-five-gun-study.blend'
    if (sha(dae), sha(obj), sha(blend)) != (DAE_SHA, OBJ_SHA, STUDY_SHA) or output.exists():
        raise ValueError('Exact selected original/five-gun study and fresh output required')
    originals = {str(p): sha(p) for p in source.iterdir() if p.is_file()}
    document = ET.parse(dae).getroot()
    if document.findtext('c:asset/c:up_axis', namespaces=NS) != 'Z_UP':
        raise ValueError('Preserve actual source scene axes')
    nodes = {node.get('id'): node for node in document.iter() if node.get('id')}

    def array(reference):
        node = nodes[reference.lstrip('#')]
        stride = int(node.find('c:technique_common/c:accessor', NS).get('stride', '1'))
        values = numbers(node.find('c:float_array', NS))
        return [values[i:i + stride] for i in range(0, len(values), stride)]

    skin = document.find('c:library_controllers/c:controller/c:skin', NS)
    bind_shape = matrix(skin.find('c:bind_shape_matrix', NS))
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
    joint_names = nodes[joint_source.lstrip('#')].find('c:Name_array', NS).text.split()
    if len(world) != 39 or set(world) != set(joint_names):
        raise ValueError('Complete actual39-joint source reference required')
    inverse_source = skin.find('c:joints/c:input[@semantic="INV_BIND_MATRIX"]', NS).get('source')
    inverse_binds = array(inverse_source)
    residual = 0.
    for name, values in zip(joint_names, inverse_binds):
        identity = world[name] @ Matrix([values[i:i + 4] for i in range(0, 16, 4)])
        residual = max(residual, max(abs(identity[r][c] - float(r == c)) for r in range(4) for c in range(4)))
    if residual > .00001:
        raise ValueError('Original actual source scene and inverse binds disagree')
    mesh_xml = document.find('c:library_geometries/c:geometry/c:mesh', NS)
    vertices_xml = mesh_xml.find('c:vertices', NS)
    raw = array(vertices_xml.find('c:input[@semantic="POSITION"]', NS).get('source'))
    positions = [bind_shape @ Vector(value[:3]) for value in raw]
    faces = []
    for material_index, triangles in enumerate(mesh_xml.findall('c:triangles', NS)):
        inputs = {node.get('semantic'): node for node in triangles.findall('c:input', NS)}
        width = max(int(node.get('offset')) for node in inputs.values()) + 1
        vo, no, uo = (int(inputs[key].get('offset')) for key in ('VERTEX', 'NORMAL', 'TEXCOORD'))
        normals, uv = array(inputs['NORMAL'].get('source')), array(inputs['TEXCOORD'].get('source'))
        indices = numbers(triangles.find('c:p', NS), int)
        for start in range(0, len(indices), 3 * width):
            corners = list(range(start, start + 3 * width, width))
            faces.append(dict(vertices=[indices[i + vo] for i in corners], material=material_index,
                normals=[normals[indices[i + no]][:3] for i in corners],
                uv=[uv[indices[i + uo]][:2] for i in corners]))
    if len(positions) != 886 or len(faces) != 1650:
        raise ValueError('Exact original886 vertices/1650 faces required')
    weights_xml = skin.find('c:vertex_weights', NS)
    weight_inputs = {node.get('semantic'): node for node in weights_xml.findall('c:input', NS)}
    source_weights = array(weight_inputs['WEIGHT'].get('source'))
    counts = numbers(weights_xml.find('c:vcount', NS), int)
    encoded = numbers(weights_xml.find('c:v', NS), int)
    width = max(int(node.get('offset')) for node in weight_inputs.values()) + 1
    jo, wo = (int(weight_inputs[key].get('offset')) for key in ('JOINT', 'WEIGHT'))
    weights, cursor = [], 0
    for count in counts:
        row = []
        for i in range(count):
            values = encoded[cursor:cursor + width]
            cursor += width
            row.append((joint_names[values[jo]], source_weights[values[wo]][0]))
        if abs(sum(weight for name, weight in row) - 1.) > .000003:
            raise ValueError('Original blended source weights do not sum to one')
        weights.append(row)
    if len(weights) != 886 or cursor != len(encoded):
        raise ValueError('Complete original blended source skin required')

    edges = [set() for point in positions]
    for face in faces:
        for vertex in face['vertices']:
            edges[vertex].update(face['vertices'])
    remaining, components, omitted = set(range(886)), [], set()
    while remaining:
        queue = [remaining.pop()]
        part = set(queue)
        while queue:
            for vertex in edges[queue.pop()]:
                if vertex in remaining:
                    remaining.remove(vertex)
                    part.add(vertex)
                    queue.append(vertex)
        part_faces = [i for i, face in enumerate(faces) if face['vertices'][0] in part]
        points = [positions[i] for i in part]
        lower = [min(p[k] for p in points) for k in range(3)]
        upper = [max(p[k] for p in points) for k in range(3)]
        excluded = lower[0] > .55 or upper[1] < -1.08
        components.append(dict(vertices=sorted(part), faces=part_faces, lower=lower, upper=upper, excluded_copy_only=excluded))
        if excluded:
            omitted.update(part)
    selected = [i for i, face in enumerate(faces) if not set(face['vertices']) & omitted]
    retained_vertices = sorted({v for i in selected for v in faces[i]['vertices']})
    if len(omitted) != 26 or len(selected) != 1614 or len(retained_vertices) != 860:
        raise ValueError('Only original pickup star and two baked bullets may leave the visible copy')
    bpy.ops.wm.open_mainfile(filepath=str(blend), load_ui=False)
    old_body = bpy.data.objects['Supplied MechRex body and original three guns']
    original_meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    fingerprints = {o.name: mesh_fingerprint(o) for o in original_meshes}
    if sum(len(o.data.loop_triangles) if len(o.data.loop_triangles) else sum(len(p.vertices) - 2 for p in o.data.polygons) for o in original_meshes) != 2526:
        raise ValueError('Actual accepted five-gun source2526-face layout required')
    # Preserve the actual accepted OBJ-import copy, including its original UV
    # quantization/normals/materials. Recover weights by the measured retained
    # source vertex order; never silently change this visible mesh to DAE UVs.
    if len(old_body.data.vertices) != len(retained_vertices):
        raise ValueError('Exact retained860 vertex order required for original skin recovery')
    source_order_error = max(((old_body.matrix_world @ vertex.co) - positions[index]).length
                             for vertex, index in zip(old_body.data.vertices, retained_vertices))
    if source_order_error > .000002:
        raise ValueError('Actual retained vertex ordering differs from original source: ' + str(source_order_error))
    material_names = [material.name for material in old_body.data.materials]
    if material_names != ['00001000-e9b3-1293-c58b-a218484907ea', 'Material.003']:
        raise ValueError('Original accepted source material slots changed: ' + repr(material_names))
    armature = bpy.data.armatures.new('TrexOriginal39JointContract')
    reference_rig = bpy.data.objects.new('TrexOriginalSourceRig39', armature)
    bpy.context.scene.collection.objects.link(reference_rig)
    bpy.context.view_layer.objects.active = reference_rig
    reference_rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for name, transform in world.items():
        bone = armature.edit_bones.new(name)
        bone.matrix, bone.length = transform, .05
    for name, parent in parents.items():
        if parent:
            armature.edit_bones[name].parent = armature.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')

    def body_object(name, vertex_ids, face_ids, rig):
        remap = {old: new for new, old in enumerate(vertex_ids)}
        mesh = bpy.data.meshes.new(name + 'Mesh')
        mesh.from_pydata([positions[i] for i in vertex_ids], [],
                         [[remap[v] for v in faces[i]['vertices']] for i in face_ids])
        mesh.update()
        normal_matrix = bind_shape.to_3x3().inverted().transposed()
        mesh.normals_split_custom_set([normal_matrix @ Vector(n) for i in face_ids for n in faces[i]['normals']])
        for material in old_body.data.materials:
            mesh.materials.append(material)
        uv = mesh.uv_layers.new(name='OriginalDiffuseUV')
        for polygon, index in zip(mesh.polygons, face_ids):
            polygon.material_index = faces[index]['material']
            for loop, coord in zip(polygon.loop_indices, faces[index]['uv']):
                uv.data[loop].uv = coord
        actor = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(actor)
        groups = {bone: actor.vertex_groups.new(name=bone) for bone in joint_names}
        for new, old in enumerate(vertex_ids):
            for bone, weight in weights[old]:
                groups[bone].add([new], weight, 'REPLACE')
        actor.modifiers.new('OriginalBlendedMechAlphaSkin', 'ARMATURE').object = rig
        actor.parent = rig
        return actor

    reference = body_object('TrexCompleteOriginalReference1650', list(range(886)), list(range(1650)), reference_rig)
    reference.hide_render = True
    reference.hide_set(True)
    reference_rig.hide_render = True
    reference_rig.hide_set(True)
    author_rig = reference_rig.copy()
    author_rig.data = reference_rig.data.copy()
    author_rig.name = 'TrexAuthoringRig43'
    bpy.context.scene.collection.objects.link(author_rig)
    author_rig.hide_render = False
    author_rig.hide_set(False)
    bpy.context.view_layer.objects.active = author_rig
    author_rig.select_set(True)
    extra, muzzle_rows = {}, {}
    bpy.ops.object.mode_set(mode='EDIT')
    for label, short in (('Left', 'L'), ('Right', 'R')):
        bracket = bpy.data.objects[label + ' shoulder bracket'].matrix_world.translation
        receiver = bpy.data.objects[label + ' gun receiver'].matrix_world.translation
        barrel = bpy.data.objects[label + ' barrel 1']
        axis = (barrel.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
        mount_name, spin_name = 'TrexRotary' + short + '_Mount', 'TrexRotary' + short + '_Spin'
        mount = author_rig.data.edit_bones.new(mount_name)
        mount.matrix = Matrix.Translation(bracket)
        mount.length = .06
        mount.parent = author_rig.data.edit_bones['Bone_9']
        spin = author_rig.data.edit_bones.new(spin_name)
        spin.matrix = Matrix.LocRotScale(receiver, Vector((0, 1, 0)).rotation_difference(axis), (1, 1, 1))
        spin.length = .10
        spin.parent = mount
        extra[label] = dict(mount_bone=mount_name, spin_bone=spin_name,
            actual_bracket_pivot=list(bracket), actual_receiver_spin_pivot=list(receiver), barrel_forward_axis=list(axis))
    bpy.ops.object.mode_set(mode='OBJECT')
    body = old_body.copy()
    body.data = old_body.data.copy()
    body.name = 'TrexRetainedSourceBody1614'
    bpy.context.scene.collection.objects.link(body)
    world_matrix = old_body.matrix_world.copy()
    body.parent = author_rig
    body.matrix_world = world_matrix
    groups = {bone: body.vertex_groups.new(name=bone) for bone in joint_names}
    for vertex, original_index in enumerate(retained_vertices):
        for bone, weight in weights[original_index]:
            groups[bone].add([vertex], weight, 'REPLACE')
    body.modifiers.new('OriginalBlendedMechAlphaSkin', 'ARMATURE').object = author_rig
    if mesh_fingerprint(body) != fingerprints[old_body.name]:
        raise ValueError('Visible original source geometry/UV/normals/materials/world changed')
    old_body.hide_render = True
    old_body.hide_set(True)
    for label in extra:
        row = extra[label]
        cannon_meshes = [o for o in original_meshes if o.name.startswith(label + ' ')]
        for mesh in cannon_meshes:
            spin = any(mesh.name.startswith(label + ' ' + token) for token in ('barrel ', 'bore ', 'front collar', 'middle collar'))
            bone = row['spin_bone'] if spin else row['mount_bone']
            group = mesh.vertex_groups.new(name=bone)
            group.add(list(range(len(mesh.data.vertices))), 1., 'REPLACE')
            mesh.modifiers.new('OwnCannonMountOrSpinSkin', 'ARMATURE').object = author_rig
        bores = [o for o in cannon_meshes if o.name.startswith(label + ' bore ')]
        axis = Vector(row['barrel_forward_axis'])
        points = [o.matrix_world @ vertex.co for o in bores for vertex in o.data.vertices]
        front = max(point.dot(axis) for point in points)
        face = [point for point in points if abs(point.dot(axis) - front) < .000001]
        muzzle = sum(face, Vector()) / len(face)
        muzzle_rows[label + ' rotary'] = dict(source_bone=row['spin_bone'], world=list(muzzle),
            bone_local=list(author_rig.data.bones[row['spin_bone']].matrix_local.inverted() @ muzzle),
            forward_axis=list(axis), original_existing_bore_vertices_measured=len(face))
    for component in components:
        if component['excluded_copy_only']:
            continue
        lo, hi, count = component['lower'], component['upper'], len(component['faces'])
        label = 'forehead' if count == 10 and hi[2] > 1.2 and max(abs(lo[0]), abs(hi[0])) < .05 else \
                'left flank' if count == 20 and hi[0] < -.15 and hi[1] < -.4 else \
                'right flank' if count == 20 and lo[0] > .15 and hi[1] < -.4 else None
        if label is None:
            continue
        plane = [positions[i] for i in component['vertices'] if abs(positions[i].y - lo[1]) < .00002]
        muzzle = sum(plane, Vector()) / len(plane)
        totals = Counter()
        for i in component['vertices']:
            for bone, weight in weights[i]:
                totals[bone] += weight
        bone = totals.most_common(1)[0][0]
        muzzle_rows[label] = dict(source_bone=bone, world=list(muzzle),
            bone_local=list(author_rig.data.bones[bone].matrix_local.inverted() @ muzzle),
            component_original_faces=component['faces'], component_source_bounds=dict(min=lo, max=hi),
            component_weight_owner_totals=dict(totals), forward_axis=[0, -1, 0])
    if len(muzzle_rows) != 5:
        raise ValueError('All three original guns and both actual rotary muzzles must be measured')
    bpy.context.view_layer.update()
    maximum = 0.
    visible = [body] + [o for o in original_meshes if o != old_body]
    for actor in visible:
        evaluated = actor.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        try:
            maximum = max(maximum, max((a.co - b.co).length for a, b in zip(mesh.vertices, actor.data.vertices)))
        finally:
            evaluated.to_mesh_clear()
    if maximum > .00002 or len(author_rig.data.bones) != 43 or \
            any(mesh_fingerprint(bpy.data.objects[name]) != value for name, value in fingerprints.items()):
        raise ValueError('Added source skin changes the accepted body/cannons at rest')
    # Replace only the earlier inspection lighting in this new scene; source
    # meshes/materials and the immutable accepted study stay unchanged.
    for item in list(bpy.context.scene.objects):
        if item.type in {'CAMERA', 'LIGHT'} and item.name.startswith(('InspectionCamera', 'InspectionLight')):
            bpy.data.objects.remove(item, do_unlink=True)
    output.mkdir(parents=True)
    views = render_views(output, visible)
    candidate = output / 'trex-armed-source-rig.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate), relative_remap=False)
    saved_visible = {actor.name: mesh_fingerprint(actor) for actor in visible}
    original_reference_bones = {bone.name: dict(parent=bone.parent.name if bone.parent else None,
        matrix=[list(row) for row in bone.matrix_local]) for bone in reference_rig.data.bones}
    bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
    if any(mesh_fingerprint(bpy.data.objects[name]) != value for name, value in saved_visible.items()):
        raise ValueError('Saved source-rig visible geometry/UV/material/normal readback changed')
    reference_rig = bpy.data.objects['TrexOriginalSourceRig39']
    if original_reference_bones != {bone.name: dict(parent=bone.parent.name if bone.parent else None,
            matrix=[list(row) for row in bone.matrix_local]) for bone in reference_rig.data.bones}:
        raise ValueError('Saved complete39 original source rig changed')
    author_rig = bpy.data.objects['TrexAuthoringRig43']
    report = dict(pass_all=True, candidate=str(candidate), candidate_sha256=sha(candidate),
        original_files=originals, fivegun_scene_sha256=STUDY_SHA,
        original39_source_joint_parents=parents, saved_visible_mesh_and_original39_rig_readback_exact=True,
        original39_source_joint_world={name: [list(row) for row in transform] for name, transform in world.items()},
        complete_original_reference_faces=1650, complete_original_reference_vertices=886,
        visible_original_faces=1614, visible_original_vertices=860,
        unchanged_added_cannon_faces=912, total_visible_faces=2526,
        full_original_source_weights=weights, retained_source_vertex_indices=retained_vertices,
        original_source_weight_counts=dict(Counter(counts)), exact_original_blended_skin_preserved=True,
        retained_weighted_owner_count=len({name for i in retained_vertices for name, weight in weights[i] if weight > 1e-6}),
        original_source_inverse_bind_residual=residual, actual_evaluated_rest_vertex_error=maximum,
        actual_retained_source_vertex_order_error=source_order_error,
        visible_original_geometry_UV_materials_exact_accepted_fivegun_copy=True,
        visible_original_UV_authority='accepted OBJ-import five-gun copy, unchanged',
        complete_original_reference_UV_authority='original DAE complete1650-face reference',
        added_source_cannon_bones=extra, actual_five_muzzles=muzzle_rows,
        preserved_existing_fivegun_mesh_fingerprints=fingerprints,
        native_fit=False, native_skin_ownership_and_cache_budget_pending=True,
        native_weapon_animation_and_projectiles_pending=True, installed=False, gameplay_acceptance=False,
        views=views)
    if sha(blend) != STUDY_SHA or any(sha(path) != value for path, value in originals.items()):
        raise ValueError('Original source or selected five-gun study changed')
    (output / 'source-rig.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(pass_all=True, original_source_joints=39, editable_source_joints=43,
        visible_faces=2526, original_weighted_source_owners=report['retained_weighted_owner_count'],
        actual_measured_muzzles=5, native_fit=False)))


if __name__ == '__main__':
    main()
