"""Reversible blade-only roll of the actual reviewed V5 original hurley.

Shaft/grip geometry, every Action and all animation bytes remain exact. The
four optional contact images are source studies, before fresh strict524 review.
"""
import argparse
import copy
import json
import math
import os
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.cu_chulainn import inspect_weapon_source as inspect
from scripts.cu_chulainn.author_hurley_source_v3 import old_assets_only, only_new_prop, original_material_flags
from scripts.cu_chulainn.hurley_data import STUDY, HURLEY_MESH, INSPECTION_SHA256
from scripts.cu_chulainn.hurley_prop import append_native
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.export_model import collect_triangles
from scripts.render_action_preview import use_native_unlit_surfaces

V5_SOURCE = 'b52d10080c7268728df4e69267fdd378f78175afcc8737c158112e02635547d3'
V5_AUTHOR = '561488f14643b665966b6d735f0c00732ba134f30c6d21990078268e7c48a28d'
V5_MODEL = '6b6fe119e3bdc571426d8e09e0b2670c39b212269da63480a06d461e5729750d'
ATTEMPT_OUTPUT = None


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8', newline='\n')


def main():
    global ATTEMPT_OUTPUT
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prior', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--render-contact', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    prior_dir, output = args.prior.resolve(), args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    ATTEMPT_OUTPUT = output
    prior = read(prior_dir / 'authoring.json')
    source = Path(prior['candidate'])
    audit = read(prior_dir / 'audit-v1/source-native-hurley-audit.json')
    if (inspect.sha(source) != V5_SOURCE or inspect.sha(prior_dir / 'authoring.json') != V5_AUTHOR
            or inspect.sha(prior_dir / 'character-with-hurley.bin') != V5_MODEL
            or not prior['pass_all'] or not audit['pass_all']
            or audit['source_sha256'] != V5_SOURCE or audit['authoring_sha256'] != V5_AUTHOR
            or (audit['quarter_rows'], audit['hurt_rows_count'], audit['join_rows']) != (524, 5764, 8)):
        raise ValueError('Exact actually authored/strict524 V5 source and native prop required')
    package = inspect.PACKAGE
    if len(prior['baseline35_RAW']) != 35 or any(inspect.sha(package / n) != h for n, h in prior['baseline35_RAW'].items()):
        raise ValueError('All35 selected canonical inputs must remain RAW exact')
    inspection_path = prior_dir.parent / 'source-inspection-v1/source-inspection.json'
    if inspect.sha(inspection_path) != INSPECTION_SHA256:
        raise ValueError('Actual original own Idle anatomy required')
    inspection = read(inspection_path)
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    rig, scene = bpy.data.objects['HumanoidRig'], bpy.context.scene
    prop = bpy.data.objects[HURLEY_MESH]
    mesh = prop.data
    actions = {a.name: inspect.digest(inspect.action_record(a)) for a in bpy.data.actions}
    if len(actions) != 27 or actions != {**prior['old23_actions'], **prior['new4_actions']}:
        raise ValueError('All27 V5 Action records must be preserved')
    before = inspect.assets()
    if inspect.digest(old_assets_only(before)) != prior['old_source_assets_sha256']:
        raise ValueError('Actual original actor/rig/props/materials changed')
    flags = original_material_flags()
    scene_props = {k: inspect.plain(scene[k]) for k in scene.keys()}
    original_frame = (scene.frame_current, scene.frame_subframe)
    original_action = rig.animation_data.action.name if rig.animation_data.action else None
    original_basis = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    original_points = [v.co.copy() for v in mesh.vertices]
    head_faces = list(prop['cu_hurley_head_faces'])
    if (len(mesh.vertices), len(mesh.polygons), head_faces, [m.name for m in mesh.materials]) != (44, 76, prior['actual_prop']['head_faces'], ['Bronze', 'Leather']):
        raise ValueError('Exact original closed76-face hurley topology/materials required')
    head = sorted({i for f in head_faces for i in mesh.polygons[f].vertices})
    remaining = [f for f in mesh.polygons if f.index not in head_faces]
    shaft_faces = [f for f in remaining if mesh.materials[f.material_index].name == 'Bronze']
    grip_faces = [f for f in remaining if mesh.materials[f.material_index].name == 'Leather']
    shaft = {i for f in shaft_faces for i in f.vertices}
    grip = {i for f in grip_faces for i in f.vertices}
    if (len(head), len(shaft), len(grip), len(shaft_faces), len(grip_faces)) != (16, 14, 14, 24, 24) or set(head) & (shaft | grip) or shaft & grip or set(head) | shaft | grip != set(range(44)):
        raise ValueError('Declared blade vertices must be disjoint from all shaft/grip vertices')
    adjacency = {i: set() for i in shaft}
    for face in shaft_faces:
        for a, b in zip(face.vertices, (*face.vertices[1:], face.vertices[0])):
            adjacency[a].add(b)
            adjacency[b].add(a)
    caps = sorted(i for i, neighbors in adjacency.items() if len(neighbors) == 6)
    if len(caps) != 2 or any(len(v) != 5 for k, v in adjacency.items() if k not in caps):
        raise ValueError('Actual six-sided shaft cap-center topology required')
    origin = original_points[caps[0]].copy()
    axis = (original_points[caps[1]] - origin).normalized()
    angle = math.pi / 2
    rotation = Quaternion(axis, angle)
    revised = [p.copy() for p in original_points]
    for i in head:
        revised[i] = origin + rotation @ (original_points[i] - origin)
        mesh.vertices[i].co = revised[i]
    mesh.update()
    edges = {tuple(sorted((a, b))) for f in head_faces for a, b in zip(mesh.polygons[f].vertices, (*mesh.polygons[f].vertices[1:], mesh.polygons[f].vertices[0]))}
    edge_error = max(abs((revised[a] - revised[b]).length - (original_points[a] - original_points[b]).length) for a, b in edges)
    axis_error = max(abs((revised[i] - origin).dot(axis) - (original_points[i] - origin).dot(axis)) for i in head)
    if edge_error > 2e-6 or axis_error > 2e-6 or any(mesh.vertices[i].co != original_points[i] for i in shaft | grip):
        raise ValueError('Only a rigid head roll about the measured shaft axis is allowed')

    def restore_context():
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis = original_basis[bone.name]
        if original_action is not None:
            action = bpy.data.actions[original_action]
            rig.animation_data.action = action
            if not action.is_action_legacy:
                rig.animation_data.action_slot = action.slots[0]
        scene.frame_set(original_frame[0], subframe=original_frame[1])
        bpy.context.view_layer.update()

    def preserved():
        restore_context()
        actual = inspect.assets()
        for row in actual['meshes']:
            if row['name'] == HURLEY_MESH:
                if any(row['vertices'][i] != list(revised[i]) for i in head):
                    return False
                row['vertices'] = [list(p) for p in original_points]
        return (inspect.digest(actual) == inspect.digest(before)
                and {a.name: inspect.digest(inspect.action_record(a)) for a in bpy.data.actions} == actions
                and original_material_flags() == flags
                and {k: inspect.plain(scene[k]) for k in scene.keys()} == scene_props)

    profile = load_profile(package / 'profile.json')
    native_hashes = {}
    for slot, row in read(package / 'animation_sources.json').items():
        data, _ = export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
        if data != (package / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('An original12 native clip changed: ' + slot)
    (output / 'animations').mkdir()
    for slot, row in STUDY.items():
        data, _ = export_action(profile, rig, bpy.data.actions[row['action']], loop=False)
        if data != (prior_dir / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('An actual V5 new native clip changed: ' + slot)
        path = output / 'animations' / (slot + '.bin')
        path.write_bytes(data)
        native_hashes[slot] = inspect.sha(path)
    with only_new_prop():
        flat = collect_triangles(profile, rig)
    triangles = [[(q, t['color']) for q in t['vertices']] for t in flat]
    if len(triangles) != 76:
        raise ValueError('All76 actual prop faces required')
    model, model_report = append_native(profile, (package / 'character.bin').read_bytes(), triangles, prior['native_prop_model']['reuses_actual_old_hand_empty_display'])
    (output / 'character-with-hurley.bin').write_bytes(model)
    if not preserved():
        raise ValueError('Anything except the declared16 head vertex positions changed')
    destination = output / 'cu-hurley-source.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(destination), relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(destination), load_ui=False)
    rig, scene = bpy.data.objects['HumanoidRig'], bpy.context.scene
    prop = bpy.data.objects[HURLEY_MESH]
    if not preserved():
        raise ValueError('Saved source changed Actions/assets/context or the declared roll')
    for slot, row in STUDY.items():
        data, _ = export_action(profile, rig, bpy.data.actions[row['action']], loop=False)
        if data != (output / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('Saved source reexport differs: ' + slot)
    restore_context()
    proof = copy.deepcopy(prior)
    proof.update(schema='cu-original-hurley-blade-roll-v1', candidate=str(destination), candidate_sha256=inspect.sha(destination),
                 native_prop_model=model_report, helper_sha256=inspect.sha(__file__),
                 all_first_attempt4_new_native_and_prop_model_bytes_exact=False,
                 geometry_source_native_2_and_visual_review_pending=True, geometry_and_visual_acceptance=False,
                 blade_roll=dict(prior_source_sha256=V5_SOURCE, prior_authoring_sha256=V5_AUTHOR, prior_model_sha256=V5_MODEL,
                    prior_strict524_sha256=inspect.sha(prior_dir / 'audit-v1/source-native-hurley-audit.json'),
                    degrees=90, axis_from_actual_shaft_cap_centers=caps, axis_source_rest=list(axis), origin_source_rest=list(origin),
                    head_faces=head_faces, changed_vertex_ids=head, unchanged_shaft_grip_vertex_ids=sorted(shaft | grip),
                    all76_faces_weights_UVs_materials_colors_exact=True, all27_Action_records_exact=True,
                    all4_V5_native_BINs_RAW_exact=True, all12_original_native_BINs_RAW_exact=True,
                    native4_sha256=native_hashes, maximum_head_edge_length_error_m=edge_error, maximum_axial_coordinate_error_m=axis_error,
                    source_change='Only the16 existing blade vertex positions; source-rest rigid roll, no grip/shaft/hand/acting change'))
    proof['boundaries'] = prior['boundaries'] + ['V6 changes only16 original blade vertex positions and rebuilds the same76-face prop display; the V5 prop/model-byte equality claim does not apply', 'Fresh strict524, full source/packed movies and native integration remain pending; all27 Actions and4+12 clips remain exact']
    write(output / 'authoring.json', proof)
    if args.render_contact:
        render_contact(output, proof, inspection, original_points, revised, head)
    if inspect.sha(source) != V5_SOURCE or any(inspect.sha(package / n) != h for n, h in prior['baseline35_RAW'].items()):
        raise ValueError('Read-only prior/current35 preservation failed')
    print(json.dumps(dict(pass_all=True, installed=False, candidate_sha256=proof['candidate_sha256'], model_bytes=len(model), changed_vertices=16, unchanged_Actions=27)))


def render_contact(output, proof, inspection, original_points, revised, head):
    """Four fitted old/new front/profile images; no strict-audit acceptance."""
    rig, scene = bpy.data.objects['HumanoidRig'], bpy.context.scene
    prop = bpy.data.objects[HURLEY_MESH]
    meshes = [bpy.data.objects[n] for n in (*inspect.ACTOR_MESHES, HURLEY_MESH)]
    idle = {n: Matrix(m) for n, m in inspection['source_Idle_samples']['0']['basis'].items()}
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = idle[bone.name]
    action = bpy.data.actions[STUDY['HURLEY_MID']['action']]
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    scene.frame_set(9)
    for obj in list(scene.objects):
        if obj.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(obj, do_unlink=True)
        elif obj.type == 'MESH':
            obj.hide_render = obj not in meshes or obj.name == 'CuChulainnVisualSpear'
    prop.hide_render = False
    use_native_unlit_surfaces(meshes)
    scene.render.engine = 'CYCLES'
    scene.cycles.device, scene.cycles.samples = 'CPU', 4
    scene.cycles.use_denoising = scene.cycles.use_adaptive_sampling = False
    scene.render.threads_mode, scene.render.threads = 'FIXED', 2
    scene.render.resolution_x = scene.render.resolution_y = 512
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'Standard'
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.025, .035, .055, 1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .6
    visible = [o for o in meshes if not o.hide_render]
    points = []
    for positions in (original_points, revised):
        for i in head:
            prop.data.vertices[i].co = positions[i]
        prop.data.update()
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        points.extend(e.matrix_world @ Vector(q) for obj in visible for e in (obj.evaluated_get(graph),) for q in e.bound_box)
    low = Vector(tuple(min(p[i] for p in points) for i in range(3)))
    high = Vector(tuple(max(p[i] for p in points) for i in range(3)))
    center, records = (low + high) / 2, []
    for view, direction in (('front', Vector((0, -6, .1)).normalized()), ('side', Vector((6, 0, .1)).normalized())):
        rotation = (-direction).to_track_quat('-Z', 'Y')
        right, up = rotation @ Vector((1, 0, 0)), rotation @ Vector((0, 1, 0))
        xs, ys = [(p - center).dot(right) for p in points], [(p - center).dot(up) for p in points]
        scale = max(max(xs) - min(xs), max(ys) - min(ys)) * 1.2
        bpy.ops.object.camera_add(location=center + direction * max(6, scale * 3))
        camera = bpy.context.object
        camera.data.type, camera.data.ortho_scale = 'ORTHO', scale
        camera.rotation_euler, scene.camera = rotation.to_euler(), camera
        for label, positions in (('prior-v5', original_points), ('rolled-v6', revised)):
            for i in head:
                prop.data.vertices[i].co = positions[i]
            prop.data.update()
            bpy.context.view_layer.update()
            graph = bpy.context.evaluated_depsgraph_get()
            evaluated = prop.evaluated_get(graph)
            evaluated_mesh = evaluated.to_mesh()
            try:
                area = sum(abs((evaluated.matrix_world @ evaluated_mesh.vertices[f.vertices[1]].co - evaluated.matrix_world @ evaluated_mesh.vertices[f.vertices[0]].co).cross(evaluated.matrix_world @ evaluated_mesh.vertices[f.vertices[2]].co - evaluated.matrix_world @ evaluated_mesh.vertices[f.vertices[0]].co).dot(direction)) / 2 for f in evaluated_mesh.polygons if f.index in proof['actual_prop']['head_faces']) / 2
            finally:
                evaluated.to_mesh_clear()
            path = output / (label + '-mid9-' + view + '.png')
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            records.append(dict(view=view, label=label, slot='HURLEY_MID', tick=9, image=path.name, image_sha256=inspect.sha(path), half_absolute_projected_head_surface_area_m2=area, camera=dict(center=list(center), direction=list(direction), scale=scale)))
    write(output / 'blade-contact-preview.json', dict(pass_all=True, frame_count=4, records=records, source_sha256=proof['candidate_sha256'], authoring_sha256=inspect.sha(output / 'authoring.json'), source_saved_after_preview=False, strict524_or_native_gameplay_acceptance=False, boundary='Read-only fitted source comparison at actual accepted HURLEY_MID contact tick9; all preview changes remain unsaved'))


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        try:
            if ATTEMPT_OUTPUT is not None:
                (ATTEMPT_OUTPUT / 'exception.txt').write_text(traceback.format_exc(), encoding='utf-8', newline='\n')
        except BaseException:
            pass
        raise
