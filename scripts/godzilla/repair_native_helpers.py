"""Repair only unowned native helper precision in a fresh axis-fit scene/profile.

Original native stored local TRS is authoritative for hidden/item helpers5/14/27.
The old V2 scene/profile and failed attempts stay immutable. Float32 Blender
representation is measured separately; it is never substituted for native TRS.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

import bpy
import numpy as np
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
import jointanim as JA
import legs
from scripts.godzilla.export_native_source import reference
from scripts.giants.render_supplied_source import render_views

PROTECTED = (5, 14, 27)
EXPECTED_FIT_SHA = 'f2f9dff3713412b07154746393e84e9ff3bf69e9c870377d6f50f7883175e6ef'
EXPECTED_SCENE_SHA = '722cecbfe775c0cbc8bbacd58e0ba88eef1ca2b7ed8f09cb9de5bcee5bfb214e'
GUARD = 2e-5
TRS_ORDER = ('tx', 'ty', 'tz', 'rx', 'ry', 'rz', 'sx', 'sy', 'sz')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def matrix_error(a, b):
    return float(np.max(np.abs(np.asarray(a, float) - np.asarray(b, float))))


def measured_scene(rig, conversion, rows):
    worlds = [conversion @ np.asarray(rig.data.bones[row['name']].matrix_local, float) for row in rows]
    result = {}
    for index in PROTECTED:
        row = rows[index]
        actual = worlds[index] if row['parent'] is None else np.linalg.inv(worlds[row['parent']]) @ worlds[index]
        result[str(index)] = dict(blender_realized_local_native=actual.tolist(),
            authoritative_native_local=rows[index]['bind_local_native'],
            maximum_native_matrix_difference=matrix_error(actual, rows[index]['bind_local_native']),
            native_profile_values_are_not_derived_from_Blender_world=True)
    return result


def main():
    require(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--donor-dir', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    donor, fit_dir, output = (path.resolve() for path in (args.donor_dir, args.fit_dir, args.output_dir))
    fit_path = fit_dir / 'native-fit-study.json'
    before = json.loads(fit_path.read_text(encoding='utf-8'))
    require(not output.exists() and sha(fit_path) == EXPECTED_FIT_SHA and
            sha(before['candidate']) == before['candidate_sha256'] == EXPECTED_SCENE_SHA,
            'Exact immutable accepted axisV2 and a fresh V3 directory required')
    descriptor_path = donor / 'manifest.json'
    descriptor = json.loads(descriptor_path.read_text(encoding='utf-8'))
    files = descriptor['fighter_files']
    source_paths = [fit_path, Path(before['candidate']), descriptor_path, donor / files['main'], donor / files['char']]
    original_sha = {str(path): sha(path) for path in source_paths}
    native = MF.load(donor / files['main'], donor / files['char'], files['main_int_head'],
                     files['main_ext_head'], files['char_int_head'])
    native_joints = native.details['hi']['joints']
    require(len(native_joints) == len(before['joints']) == 28, 'Actual native28 matched fit required')
    profile = copy.deepcopy(before)
    rows = profile['joints']
    helper_proof = {}
    for index in PROTECTED:
        joint, row = native_joints[index], rows[index]
        children = [other.index for other in native_joints if other.parent == index]
        owners = [name for name, owner in before['source_owner_to_native_body_joint'].items() if owner == index]
        require(not children and not owners and all(index not in face for face in before['actual_face_owners']),
                'Precision-only helper repair requires no children or source surface owners: ' + str(index))
        require(row['index'] == index and row['parent'] == joint.parent, 'Preserve exact actual native hierarchy')
        values = JA.rest_values(joint)
        local = JA.matrix(values)
        world = local if joint.parent is None else np.asarray(rows[joint.parent]['bind_world_native']) @ local
        raw = struct.pack('>9f', *(values[key] for key in TRS_ORDER))
        offset = native.details['hi']['dobjdesc'] + MF.DOBJDESC_SIZE * index + 8
        require(raw == native.char[offset:offset + 36], 'Direct stored TRS must equal actual native36bytes')
        helper_proof[str(index)] = dict(parent=joint.parent, children=children, source_owners=owners,
            source_owned_faces=0, native_descriptor_TRS_offset=offset, native_stored_TRS_hex=raw.hex(),
            actual_native_values=values, old_V2_local_native=row['bind_local_native'],
            old_V2_native_guard_error=matrix_error(JA.matrix(row['bind_local_values']), local),
            changed_world_native_delta=matrix_error(world, row['bind_world_native']))
        row.update(bind_local_values=values, bind_local_native=local.tolist(), bind_world_native=world.tolist(),
                   protected_native_TRS_authority='original matched donor DObjDesc stored36bytes',
                   protected_native_TRS_hex=raw.hex())
        require(matrix_error(JA.matrix(row['bind_local_values']), JA.matrix(JA.rest_values(joint))) <= GUARD,
                'Unchanged strict native helper guard failed')
    for index in range(28):
        if index not in PROTECTED:
            require(rows[index] == before['joints'][index], 'A nonhelper native bind changed')
    fitted = copy.deepcopy(native)
    for joint, row in zip(fitted.details['hi']['joints'], rows):
        values = row['bind_local_values']
        joint.t[:] = [values[k] for k in TRS_ORDER[:3]]
        joint.r[:] = [values[k] for k in TRS_ORDER[3:6]]
        joint.s[:] = [values[k] for k in TRS_ORDER[6:]]
        joint.world[:] = row['bind_world_native']
    require(legs.expected(fitted) == before['actual_native_legs_expected'], 'Actual axis/slope endpoint contract changed')
    bpy.ops.wm.open_mainfile(filepath=before['candidate'], load_ui=False)
    original, original_rig = bpy.data.objects['GodzillaOriginalDS'], bpy.data.objects['GodzillaSourceRig']
    actor, rig = bpy.data.objects['GodzillaNativeFitDS600'], bpy.data.objects['GodzillaNativeRig28']
    source_before, own_before = reference(original, original_rig), reference(actor, rig)
    require(len(own_before['vertices']) == 1094 and len(own_before['faces']) == 600,
            'Original own600 source surface required')
    conversion = np.asarray(before['authoring_to_runtime'], float)
    inverse = np.linalg.inv(conversion)
    bpy.ops.object.select_all(action='DESELECT')
    rig.hide_set(False)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for index in PROTECTED:
        row = rows[index]
        world = Matrix((inverse @ np.asarray(row['bind_world_native'])).tolist())
        bone = rig.data.edit_bones[row['name']]
        bone.matrix = Matrix.LocRotScale(world.translation, world.to_quaternion(), (1., 1., 1.))
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()
    for index in PROTECTED:
        rig.data.bones[rows[index]['name']]['godzilla_original_native_local_TRS'] = json.dumps(rows[index]['bind_local_values'], sort_keys=True)
        rig.data.bones[rows[index]['name']]['godzilla_original_native_TRS_hex'] = rows[index]['protected_native_TRS_hex']
    own_after = reference(actor, rig)
    require(reference(original, original_rig) == source_before, 'Complete original32 source reference changed')
    require(all(own_after[key] == own_before[key] for key in ('vertices', 'faces', 'uv', 'weights', 'materials')),
            'Original600 faces/1094verts/UV/materials/source owners changed')
    for index in range(28):
        if index not in PROTECTED:
            name = rows[index]['name']
            require(own_after['bones'][name] == own_before['bones'][name],
                    'Unowned helper precision repair changed a nonhelper Blender bone: ' + name)
    evaluated = actor.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        neutral_error = max((a.co - b.co).length for a, b in zip(mesh.vertices, actor.data.vertices))
    finally:
        evaluated.to_mesh_clear()
    require(neutral_error <= .0002, 'Preserved source neutral skin changed beyond original accepted fit limit')
    realized_before_save = measured_scene(rig, conversion, rows)
    profile.update(helper_precision_revision=3, previous_axis_V2_profile_sha256=EXPECTED_FIT_SHA,
        previous_axis_V2_scene_sha256=EXPECTED_SCENE_SHA, protected_helper_precision=helper_proof,
        protected_helper_native_guard=GUARD, protected_helpers_native_local_TRS_exact=True,
        protected_helper_worlds_recomputed_only=list(PROTECTED), protected_helpers_have_no_children_or_owned_surfaces=True,
        nonhelper25_native_profile_rows_exact=True, nonhelper25_Blender_bones_exact=True,
        all_neutral_joint_world_pivots_exact=False, all_nonhelper_neutral_world_pivots_exact=True,
        complete_original32_reference_exact=True, own600_surface_UV_weights_materials_exact=True,
        source_neutral_rest_vertex_error=neutral_error, native_animations_exported=False, native_fighter=False, installed=False,
        Blender_helper_float32_before_save=realized_before_save,
        Blender_helper_float32_is_not_authoritative_for_native_stored_TRS=True)
    # Retain schemaV2 for the unchanged downstream reader. The explicit revision
    # distinguishes this precision repair from the preserved failed input V2.
    profile['candidate'] = str(output / 'godzilla-native28-axis-helper-precision-v3.blend')
    profile.pop('candidate_sha256', None)
    profile.pop('views', None)
    rig['godzilla_native_fit_contract'] = json.dumps(profile, sort_keys=True)
    output.mkdir(parents=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=profile['candidate'], relative_remap=False)
    profile['candidate_sha256'] = sha(profile['candidate'])
    # Read back exact source/body and nonhelper bones; separately expose the
    # unavoidable float32 helper-world representation difference without calling
    # it native-exact or changing the strict native2e-5 guard.
    bpy.ops.wm.open_mainfile(filepath=profile['candidate'], load_ui=False)
    original, original_rig = bpy.data.objects['GodzillaOriginalDS'], bpy.data.objects['GodzillaSourceRig']
    actor, rig = bpy.data.objects['GodzillaNativeFitDS600'], bpy.data.objects['GodzillaNativeRig28']
    require(reference(original, original_rig) == source_before and reference(actor, rig) == own_after,
            'Saved scene readback changed source/body/binds')
    realized_after_save = measured_scene(rig, conversion, rows)
    for index in PROTECTED:
        actual = json.loads(rig.data.bones[rows[index]['name']]['godzilla_original_native_local_TRS'])
        require(actual == rows[index]['bind_local_values'], 'Saved exact native helper TRS property changed')
    profile.update(Blender_helper_float32_after_save=realized_after_save,
        maximum_Blender_helper_float32_native_matrix_difference=max(row['maximum_native_matrix_difference'] for row in realized_after_save.values()),
        saved_scene_exact_source_body_nonhelper_readback=True,
        views=render_views(output, [actor]), fitted_neutral_visual_acceptance_pending=True)
    require(all(sha(path) == digest for path, digest in original_sha.items()), 'Preserved V2/source donor changed')
    (output / 'native-fit-study.json').write_text(json.dumps(profile, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(pass_all=True, source_faces=600, source_vertices=1094, source_bones=32,
        native_body_joints=28, native_helper_local_TRS_exact=True, unchanged_native_guard=GUARD,
        maximum_Blender_helper_float32_native_matrix_difference=profile['maximum_Blender_helper_float32_native_matrix_difference'],
        nonhelper_native_and_Blender_binds_exact=True, installed=False)), flush=True)


if __name__ == '__main__':
    main()
