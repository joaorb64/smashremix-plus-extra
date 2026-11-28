"""Preserve the supplied source and study a Bowser-compatible28-joint rest fit.

This is an editable fit reference, not a fighter export. Its own bind positions
require complete native-motion retargeting before any ROM can use this model.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
from scripts.giants.render_supplied_source import render_views

SOURCE_SCENE = '846b1624545aedf2fe05a881d1806dda3b7a2958c477e13a49ed4178ed61a6b7'
OWNER = {
    'world_root': 0, 'Fbx_Root': 0, 'Godzilla2KRoot': 0, 'root': 1,
    'Bip01_Pelvis': 1, 'Bip01_Spine': 2, 'Bip01_Spine1': 2, 'Bip01_Neck': 2,
    'Bip01_Neck1': 3, 'Bip01_Head': 3, 'Bip01_Jaw': 4,
    'Bip01_L_Clavicle': 6, 'Bip01_L_UpperArm': 7,
    'Bip01_L_Forearm': 8, 'Bip01_L_Hand': 9,
    'Bip01_R_Clavicle': 10, 'Bip01_R_UpperArm': 11,
    'Bip01_R_Forearm': 12, 'Bip01_R_Hand': 13,
    'Bip01_Tail': 15, 'Bip01_Tail1': 15,
    'Bip01_Tail4': 16, 'Bip01_Tail7': 16, 'Bip01_Tail10': 16,
    'Bip01_L_Thigh': 18, 'Bip01_L_Calf': 19,
    'Bip01_L_Foot': 21, 'Bip01_L_Toe0': 21,
    'Bip01_R_Thigh': 23, 'Bip01_R_Calf': 24,
    'Bip01_R_Foot': 26, 'Bip01_R_Toe0': 26,
}
ANCHOR = {
    0: 'root', 1: 'Bip01_Pelvis', 2: 'Bip01_Spine1',
    3: 'Bip01_Neck1', 4: 'Bip01_Jaw',
    6: 'Bip01_L_Clavicle', 7: 'Bip01_L_UpperArm',
    8: 'Bip01_L_Forearm', 9: 'Bip01_L_Hand',
    10: 'Bip01_R_Clavicle', 11: 'Bip01_R_UpperArm',
    12: 'Bip01_R_Forearm', 13: 'Bip01_R_Hand',
    15: 'Bip01_Tail1', 16: 'Bip01_Tail7',
    17: 'Bip01_L_Thigh', 18: 'Bip01_L_Thigh',
    19: 'Bip01_L_Calf', 20: 'Bip01_L_Foot', 21: 'Bip01_L_Foot',
    22: 'Bip01_R_Thigh', 23: 'Bip01_R_Thigh',
    24: 'Bip01_R_Calf', 25: 'Bip01_R_Foot', 26: 'Bip01_R_Foot',
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rows(matrix):
    return [list(row) for row in matrix]


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-scene', type=Path, required=True)
    parser.add_argument('--donor-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source, donor, output = args.source_scene.resolve(), args.donor_dir.resolve(), args.output_dir.resolve()
    if output.exists() or sha(source) != SOURCE_SCENE:
        raise ValueError('Exact original32-joint source and fresh fit-study directory required')
    manifest = json.loads((donor / 'manifest.json').read_text())
    files = manifest['fighter_files']
    main_path, model_path = donor / files['main'], donor / files['char']
    donor_before = {str(p): sha(p) for p in (main_path, model_path, donor / 'manifest.json')}
    native = MF.load(main_path, model_path, main_int_head=files['main_int_head'],
                     main_ext_head=files['main_ext_head'], char_int_head=files['char_int_head'])
    joints = native.details['hi']['joints']
    if manifest['source']['name'] != 'GBOWSER' or len(joints) != 28 or MF.f32(native.main, native.attr) != 2.5:
        raise ValueError('Actual giant Bowser28 donor contract required')
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    original_rig = bpy.data.objects['GodzillaSourceRig']
    original = bpy.data.objects['GodzillaOriginalDS']
    if set(original_rig.data.bones.keys()) != set(OWNER):
        raise ValueError('Preserve the original complete32-joint source rig')
    original_bones = {b.name: dict(parent=b.parent.name if b.parent else None,
                                  matrix=rows(b.matrix_local)) for b in original_rig.data.bones}
    original_vertices = [tuple(v.co) for v in original.data.vertices]
    original_uv = [tuple(v.uv) for v in original.data.uv_layers.active.data]
    original_weights = [[(original.vertex_groups[g.group].name, g.weight) for g in v.groups]
                        for v in original.data.vertices]
    original_faces = [tuple(p.vertices) for p in original.data.polygons]
    if len(original_faces) != 600 or len(original_vertices) != 1094:
        raise ValueError('All selected source geometry must be represented')
    # Keep the complete original source as an untouched, hidden reference.
    original.hide_render = True
    original.hide_set(True)
    original_rig.hide_render = True
    original_rig.hide_set(True)
    conversion = Matrix(((4., 0., 0., 0.), (0., 0., 4., 0.),
                         (0., -4., 0., 0.), (0., 0., 0., 1.)))
    inverse = conversion.inverted()
    bind_world = []
    for joint in joints:
        world = Matrix(joint.world.tolist())
        if joint.index in ANCHOR:
            world.translation = conversion @ original_rig.data.bones[ANCHOR[joint.index]].head_local
        else:
            # Native helpers5/14/27 keep exact original local transforms below
            # their newly anchored own parent. No source face belongs to them.
            old_local = Matrix(joint.world.tolist()) if joint.parent is None else Matrix(joints[joint.parent].world.tolist()).inverted() @ Matrix(joint.world.tolist())
            world = old_local if joint.parent is None else bind_world[joint.parent] @ old_local
        bind_world.append(world)
    armature = bpy.data.armatures.new('GodzillaNativeBowser28Contract')
    rig = bpy.data.objects.new('GodzillaNativeRig28', armature)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for joint, world in zip(joints, bind_world):
        bone = armature.edit_bones.new('joint_' + str(joint.index).zfill(2))
        authoring = inverse @ world
        bone.matrix = Matrix.LocRotScale(authoring.translation, authoring.to_quaternion(), (1, 1, 1))
        bone.length = 3.
    for joint in joints:
        if joint.parent is not None:
            armature.edit_bones['joint_' + str(joint.index).zfill(2)].parent = armature.edit_bones['joint_' + str(joint.parent).zfill(2)]
    bpy.ops.object.mode_set(mode='OBJECT')
    actor = original.copy()
    actor.data = original.data.copy()
    actor.name = 'GodzillaNativeFitDS600'
    bpy.context.scene.collection.objects.link(actor)
    actor.parent = rig
    actor.hide_render = False
    actor.hide_set(False)
    for modifier in actor.modifiers:
        if modifier.type == 'ARMATURE':
            modifier.object = rig
    groups = {i: actor.vertex_groups.new(name='joint_' + str(i).zfill(2)) for i in range(28)}
    mapped = []
    for index, weights in enumerate(original_weights):
        active = [(name, weight) for name, weight in weights if weight > 1e-6]
        if len(active) != 1 or abs(active[0][1] - 1) > 1e-6:
            raise ValueError('The supplied DS source has one original full owner per vertex')
        owner = OWNER[active[0][0]]
        groups[owner].add([index], 1., 'REPLACE')
        mapped.append(owner)
    bpy.context.view_layer.update()
    evaluated = actor.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        rest_error = max((v.co - Vector(p)).length for v, p in zip(mesh.vertices, original_vertices))
    finally:
        evaluated.to_mesh_clear()
    if rest_error > .0002 or original_vertices != [tuple(v.co) for v in actor.data.vertices] or original_faces != [tuple(p.vertices) for p in actor.data.polygons] or original_uv != [tuple(v.uv) for v in actor.data.uv_layers.active.data]:
        raise ValueError('Native28 rest fit changed original source surface, faces or UVs')
    face_owners = [sorted({mapped[v] for v in polygon.vertices}) for polygon in actor.data.polygons]
    if original_bones != {b.name: dict(parent=b.parent.name if b.parent else None, matrix=rows(b.matrix_local)) for b in original_rig.data.bones}:
        raise ValueError('Original32 reference rig changed')
    profile = dict(schema='godzilla-bowser-native28-rest-fit-study-v1',
        native_base_ABI='YOSHI with complete Bowser-compatible motion bindings required',
        source_scene_sha256=SOURCE_SCENE, original_source_bones=original_bones,
        original_source_weights=original_weights, source_owner_to_native_body_joint=OWNER,
        authoring_to_runtime=rows(conversion), proposed_default_actor_size=2.5,
        native_file_ids=dict(main='0xA80', character='0xA81'),
        donor_metadata=files, donor_pair_sha256=donor_before,
        native_joint_attributes=manifest['joint_attrs'],
        joints=[dict(index=j.index, engine_id=j.index + 4, parent=j.parent,
                     name='joint_' + str(j.index).zfill(2),
                     source_anchor=ANCHOR.get(j.index), bind_world_native=rows(bind_world[j.index]),
                     bind_local_native=rows(bind_world[j.index] if j.parent is None else bind_world[j.parent].inverted() @ bind_world[j.index])) for j in joints],
        source_faces_preserved=600, source_vertices_preserved=1094,
        max_original_source_rest_vertex_error=rest_error, actual_face_owners=face_owners,
        three_owner_faces_require_explicit_cache_support=sum(len(o) == 3 for o in face_owners),
        complete_native_motion_retarget_required=True, raw_stock_absolute_TRS_may_not_be_used=True,
        fitted_attributes_hurtboxes_and_texture_forms_still_require_export=True,
        native_animations_exported=False, native_fighter=False, installed=False)
    rig['godzilla_native_fit_contract'] = json.dumps(profile)
    output.mkdir(parents=True)
    candidate = output / 'godzilla-native28-rest-study.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
    profile.update(candidate=str(candidate), candidate_sha256=sha(candidate), views=render_views(output, [actor]),
                   source_reference_and_original_donor_unchanged=True,
                   render_includes_runtime_size=False, fitted_neutral_visual_acceptance_pending=True)
    if sha(source) != SOURCE_SCENE or any(sha(Path(p)) != digest for p, digest in donor_before.items()):
        raise ValueError('Original saved source or native donor changed')
    (output / 'native-fit-study.json').write_text(json.dumps(profile, indent=2) + '\n')
    print(json.dumps(dict(pass_all=True, source_faces=600, native_body_joints=28,
                          original_source_joints=32, rest_vertex_error=rest_error,
                          three_owner_faces=profile['three_owner_faces_require_explicit_cache_support'],
                          native_fighter=False, candidate=str(candidate))))


if __name__ == '__main__':
    main()
