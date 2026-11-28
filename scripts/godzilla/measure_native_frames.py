"""Measure saved V3 rigid native frames with scaled points and unit axes.

Read-only scene diagnostic: preserve V2/V3 source/profile/helper bytes and write
one separate measurement receipt. The V3 original126 value was a unit error,
not a Float32 observation. Native export still uses exact stored native TRS.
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

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
import jointanim as JA
from scripts.godzilla.export_native_source import reference

HELPERS = (5, 14, 27)
V3_PROFILE_SHA = '58cf86f343cdf0dd9c87217328e06b129997b198a32c1747f08ea0b8eb99b424'
V3_SCENE_SHA = '339ebbd0af2425db057273ef821dfb6d4ce594b9b68e60d509433772abfc6f15'
V2_PROFILE_SHA = 'f2f9dff3713412b07154746393e84e9ff3bf69e9c870377d6f50f7883175e6ef'
GUARD = 2e-5
ORDER = ('tx', 'ty', 'tz', 'rx', 'ry', 'rz', 'sx', 'sy', 'sz')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def error(a, b):
    return float(np.max(np.abs(np.asarray(a, float) - np.asarray(b, float))))


def main():
    require(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--donor-dir', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, required=True)
    parser.add_argument('--previous-fit-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    donor, fit_dir, previous, output = (p.resolve() for p in
        (args.donor_dir, args.fit_dir, args.previous_fit_dir, args.output))
    v3_path, v2_path = fit_dir / 'native-fit-study.json', previous / 'native-fit-study.json'
    v3, v2 = (json.loads(path.read_text(encoding='utf-8')) for path in (v3_path, v2_path))
    require(not output.exists() and sha(v3_path) == V3_PROFILE_SHA and sha(v2_path) == V2_PROFILE_SHA and
            sha(v3['candidate']) == V3_SCENE_SHA and sha(v2['candidate']) == v2['candidate_sha256'],
            'Actual preserved V2/V3 inputs and one fresh measurement output required')
    descriptor_path = donor / 'manifest.json'
    files = json.loads(descriptor_path.read_text(encoding='utf-8'))['fighter_files']
    preserved = {str(path): sha(path) for path in
        (v3_path, v2_path, Path(v3['candidate']), Path(v2['candidate']), descriptor_path,
         donor / files['main'], donor / files['char'])}
    native = MF.load(donor / files['main'], donor / files['char'], files['main_int_head'],
                     files['main_ext_head'], files['char_int_head'])
    conversion = np.asarray(v3['authoring_to_runtime'], float)
    scale = float(np.linalg.norm(conversion[:3, 0]))
    require(abs(scale - 4.) < 1e-12 and error(conversion[:3, :3].T @ conversion[:3, :3],
            np.eye(3) * scale * scale) < 1e-12 and np.linalg.det(conversion[:3, :3]) > 0,
            'Actual uniform4 point-unit conversion and positive rigid-axis orientation required')
    bpy.ops.wm.open_mainfile(filepath=v2['candidate'], load_ui=False)
    original_before = reference(bpy.data.objects['GodzillaOriginalDS'], bpy.data.objects['GodzillaSourceRig'])
    own_before = reference(bpy.data.objects['GodzillaNativeFitDS600'], bpy.data.objects['GodzillaNativeRig28'])
    bpy.ops.wm.open_mainfile(filepath=v3['candidate'], load_ui=False)
    rig = bpy.data.objects['GodzillaNativeRig28']
    original_after = reference(bpy.data.objects['GodzillaOriginalDS'], bpy.data.objects['GodzillaSourceRig'])
    own_after = reference(bpy.data.objects['GodzillaNativeFitDS600'], rig)
    require(original_before == original_after and
            all(own_before[k] == own_after[k] for k in ('vertices', 'faces', 'uv', 'weights', 'materials')),
            'Complete original32/source body600/UV/weights/materials changed')
    # Bone.matrix_local stores a rigid authoring-space frame: its axes have
    # unit length. Transform points by C, and axes by only C/scale. Multiplying
    # a whole bone frame by C without renormalizing axes gives a scaled frame,
    # whose parent inverse wrongly divides every child translation by4.
    right_units = np.diag([1. / scale, 1. / scale, 1. / scale, 1.])
    worlds, wrong_worlds = [], []
    for row in v3['joints']:
        bone = np.asarray(rig.data.bones[row['name']].matrix_local, float)
        wrong = conversion @ bone
        proper = wrong @ right_units
        require(error(proper[:3, :3].T @ proper[:3, :3], np.eye(3)) < 1e-6,
                'Proper native basis is not unit orthogonal: ' + row['name'])
        require(error(proper[:3, 3], wrong[:3, 3]) == 0., 'Point conversion must remain unchanged')
        worlds.append(proper)
        wrong_worlds.append(wrong)
    rows = []
    for index, (row, native_joint) in enumerate(zip(v3['joints'], native.details['hi']['joints'])):
        parent = row['parent']
        local = worlds[index] if parent is None else np.linalg.inv(worlds[parent]) @ worlds[index]
        wrong_local = wrong_worlds[index] if parent is None else np.linalg.inv(wrong_worlds[parent]) @ wrong_worlds[index]
        profile_local = np.asarray(row['bind_local_native'])
        record = dict(index=index, parent=parent, name=row['name'], protected_helper=index in HELPERS,
            proper_native_world=worlds[index].tolist(), proper_native_local=local.tolist(),
            native_world_basis_column_lengths=np.linalg.norm(worlds[index][:3, :3], axis=0).tolist(),
            original_wrong_native_world_basis_column_lengths=np.linalg.norm(wrong_worlds[index][:3, :3], axis=0).tolist(),
            proper_vs_profile_world_maximum=error(worlds[index], row['bind_world_native']),
            proper_vs_profile_local_maximum=error(local, profile_local),
            proper_vs_profile_local_translation=(local[:3, 3] - profile_local[:3, 3]).tolist(),
            original_wrong_measured_local=wrong_local.tolist())
        if index in HELPERS:
            native_values = JA.rest_values(native_joint)
            raw = struct.pack('>9f', *(native_values[key] for key in ORDER))
            offset = native.details['hi']['dobjdesc'] + MF.DOBJDESC_SIZE * index + 8
            require(row['bind_local_values'] == native_values and raw == native.char[offset:offset + 36] and
                    json.loads(rig.data.bones[row['name']]['godzilla_original_native_local_TRS']) == native_values,
                    'Actual native helper fields/property no longer exact')
            native_guard_error = error(JA.matrix(row['bind_local_values']), JA.matrix(native_values))
            require(native_guard_error <= GUARD, 'Original strict native helper guard changed or failed')
            require(error(wrong_local, v3['Blender_helper_float32_after_save'][str(index)]['blender_realized_local_native']) < 1e-12,
                    'Actual erroneous prior126 measurement must reproduce before correcting units')
            record.update(actual_native_local_TRS=native_values, actual_native36bytes_hex=raw.hex(),
                unchanged_native_profile_guard_error=native_guard_error,
                actual_Blender_helper_within_native_2e5_guard=error(local, profile_local) <= GUARD,
                corrected_measurement_is_not_authoritative_for_native_stored_TRS=True)
        else:
            require(row == v2['joints'][index] and
                    own_before['bones'][row['name']] == own_after['bones'][row['name']],
                    'One of the25 unmodified nonhelper binds changed')
            record.update(actual_nonhelper_V2_V3_profile_row_exact=True, actual_nonhelper_V2_V3_Blender_bone_exact=True)
        rows.append(record)
    require(len(rows) == 28 and sum(not row['protected_helper'] for row in rows) == 25,
            'All28 frames/all25 nonhelper sanity checks required')
    helpers = [row for row in rows if row['protected_helper']]
    report = dict(schema='godzilla-actual-saved-native-frame-unit-correction-v1', pass_all=True,
        read_only_scenes_and_profiles=True, helper_sha256=sha(__file__), input_sha256=preserved,
        source_original32_and_body600_1094_UV_weights_materials_exact=True,
        all25_nonhelper_V2_V3_profile_and_Blender_binds_exact=True, all28_native_unit_axes_checked=True,
        point_conversion=v3['authoring_to_runtime'], point_units_scale=scale,
        axis_conversion=(conversion[:3, :3] / scale).tolist(), homogeneous_frame_right_unit_correction=right_units.tolist(),
        original126_metric_invalid_due_to_nonunit_frame_basis=True,
        original126_metric_is_not_unavoidable_Float32=True,
        proper_native_translation_is4_times_previous_wrong_local_translation=True,
        unchanged_native_helper_guard=GUARD, actual_native_helper_stored_fields_guard_all_pass=True,
        maximum_correct_Blender_helper_native_matrix_difference=max(row['proper_vs_profile_local_maximum'] for row in helpers),
        all_Blender_helpers_within_native_guard=all(row['actual_Blender_helper_within_native_2e5_guard'] for row in helpers),
        Blender_representation_deltas_separate_from_exact_native_export_fields=True,
        all28_frame_measurements=rows, native_bank_retarget_not_run=True, installed=False)
    require(all(sha(path) == digest for path, digest in preserved.items()), 'Read-only measurement altered an input')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(pass_all=True, actual28_frames=28, actual25_nonhelpers_unchanged=True,
        actual_native_helper_guard_all_pass=True, unchanged_guard=GUARD,
        maximum_correct_Blender_helper_native_matrix_difference=report['maximum_correct_Blender_helper_native_matrix_difference'],
        all_Blender_helpers_within_native_guard=report['all_Blender_helpers_within_native_guard'],
        no_scene_or_profile_bytes_changed=True)), flush=True)


if __name__ == '__main__':
    main()
