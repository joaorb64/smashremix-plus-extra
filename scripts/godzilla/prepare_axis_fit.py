"""Correct the own Native28 leg frames for the actual native slope contract.

All original source surfaces and neutral joint pivots stay in place. Only the
two thigh/hip frame pairs and calf frames rotate, so each actual knee/ankle
translation lies on its parent's positive X axis. Full rotation/translation
animation retargeting is required after this separate fit study.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
import jointanim as JA
import legs
from scripts.giants.render_supplied_source import render_views
from scripts.godzilla.export_native_source import reference


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def frame_along(old, direction):
    x = direction / np.linalg.norm(direction)
    y = old[:3, 1] - x * np.dot(x, old[:3, 1])
    if np.linalg.norm(y) < 1e-6:
        y = old[:3, 2] - x * np.dot(x, old[:3, 2])
    y /= np.linalg.norm(y)
    z = np.cross(x, y)
    result = old.copy()
    result[:3, :3] = np.stack((x, y, z), axis=1)
    return result


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--donor-dir', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    donor, original_fit, output = (p.resolve() for p in (args.donor_dir, args.fit_dir, args.output_dir))
    before_path = original_fit / 'native-fit-study.json'
    before = json.loads(before_path.read_text())
    if output.exists() or sha(before['candidate']) != before['candidate_sha256']:
        raise ValueError('Preserve the exact accepted V1 and use a fresh axis fit output')
    descriptor = json.loads((donor / 'manifest.json').read_text())
    files = descriptor['fighter_files']
    native = MF.load(donor / files['main'], donor / files['char'], files['main_int_head'],
                     files['main_ext_head'], files['char_int_head'])
    bpy.ops.wm.open_mainfile(filepath=before['candidate'], load_ui=False)
    original, original_rig = bpy.data.objects['GodzillaOriginalDS'], bpy.data.objects['GodzillaSourceRig']
    actor, rig = bpy.data.objects['GodzillaNativeFitDS600'], bpy.data.objects['GodzillaNativeRig28']
    source_before, own_before = reference(original, original_rig), reference(actor, rig)
    worlds = [np.array(row['bind_world_native'], float) for row in before['joints']]
    pivots = [world[:3, 3].copy() for world in worlds]
    for thigh, hip, knee, ankle in ((17, 18, 19, 20), (22, 23, 24, 25)):
        direction = pivots[knee] - pivots[hip]
        worlds[thigh] = frame_along(worlds[thigh], direction)
        worlds[hip] = frame_along(worlds[hip], direction)
        worlds[knee] = frame_along(worlds[knee], pivots[ankle] - pivots[knee])
    locals_, rows = [], []
    for joint, old_row, world in zip(native.details['hi']['joints'], before['joints'], worlds):
        local = world if joint.parent is None else np.linalg.inv(worlds[joint.parent]) @ world
        values = JA.decompose(local)
        if np.max(np.abs(JA.matrix(values) - local)) > 2e-5:
            raise ValueError('Own axis fit requires a shear or nonnative matrix')
        locals_.append(local)
        rows.append(dict(old_row, bind_world_native=world.tolist(), bind_local_native=local.tolist(),
                         bind_local_values={key: float(value) for key, value in values.items()}))
    for index in (5, 14, 27):
        if np.max(np.abs(locals_[index] - np.asarray(before['joints'][index]['bind_local_native']))) > 2e-5:
            raise ValueError('Original hidden/item helper local contract changed')
    fitted = copy.deepcopy(native)
    for joint, row in zip(fitted.details['hi']['joints'], rows):
        values = row['bind_local_values']
        joint.t[:] = [values[key] for key in ('tx', 'ty', 'tz')]
        joint.r[:] = [values[key] for key in ('rx', 'ry', 'rz')]
        joint.s[:] = [values[key] for key in ('sx', 'sy', 'sz')]
        joint.world[:] = row['bind_world_native']
    expected = legs.expected(fitted)
    if expected is None or (expected['r_id'], expected['l_id']) != (26, 21):
        raise ValueError('Actual native leg detector did not accept both intended own leg chains')
    checks = []
    for thigh, hip, knee, ankle in ((17, 18, 19, 20), (22, 23, 24, 25)):
        if np.linalg.norm(locals_[hip][:3, 3]) > 2e-5:
            raise ValueError('Native thigh/hip duplicate pivots must coincide')
        for index in (knee, ankle):
            t = locals_[index][:3, 3]
            off = float(np.hypot(t[1], t[2]))
            if t[0] <= 0 or off > 2e-5:
                raise ValueError('Actual own knee/ankle translation is not along required positive X')
            checks.append(dict(joint=index, translation=t.tolist(), off_axis_native=off))
    inverse = Matrix(before['authoring_to_runtime']).inverted()
    bpy.context.view_layer.objects.active = rig
    rig.hide_set(False)
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for index, world in enumerate(worlds):
        matrix = inverse @ Matrix(world.tolist())
        rig.data.edit_bones[f'joint_{index:02d}'].matrix = Matrix.LocRotScale(
            matrix.translation, matrix.to_quaternion(), (1., 1., 1.))
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()
    evaluated = actor.evaluated_get(bpy.context.evaluated_depsgraph_get())
    evaluated_mesh = evaluated.to_mesh()
    try:
        neutral_error = max((a.co - b.co).length for a, b in zip(evaluated_mesh.vertices, actor.data.vertices))
    finally:
        evaluated.to_mesh_clear()
    if neutral_error > .0002 or reference(original, original_rig) != source_before:
        raise ValueError('Axis correction changed neutral mesh or original32 source reference')
    own_after = reference(actor, rig)
    if any(own_before[key] != own_after[key] for key in ('vertices', 'faces', 'uv', 'weights', 'materials')):
        raise ValueError('Axis correction changed own source surface, UV, weights or materials')
    profile = dict(before)
    profile.update(schema='godzilla-bowser-native28-axis-fit-study-v2', joints=rows,
        previous_fit_sha256=sha(before_path), original32_reference_exact=True,
        exact_neutral_source_faces=600, exact_neutral_source_vertices=1094,
        neutral_rest_vertex_error=neutral_error, actual_native_leg_chain_checks=checks,
        actual_native_legs_expected=expected,
        revised_world_axes_only=[17, 18, 19, 22, 23, 24], all_neutral_joint_world_pivots_exact=True,
        complete_native_rotation_and_translation_retarget_required=True,
        prior_translation_only_retarget_must_not_be_used=True,
        native_animations_exported=False, native_fighter=False, installed=False)
    profile['native_joint_attributes'] = copy.deepcopy(before['native_joint_attributes'])
    profile['native_joint_attributes']['foot'] = dict(r=expected['r_id'], r_len=expected['r_len'],
                                                     l=expected['l_id'], l_len=expected['l_len'])
    output.mkdir(parents=True)
    candidate = output / 'godzilla-native28-axis-study.blend'
    rig['godzilla_native_fit_contract'] = json.dumps(profile)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate), relative_remap=False)
    profile.update(candidate=str(candidate), candidate_sha256=sha(candidate),
                   views=render_views(output, [actor]), fitted_neutral_visual_acceptance_pending=True)
    if sha(before['candidate']) != before['candidate_sha256']:
        raise ValueError('Preserved original V1 fit changed')
    (output / 'native-fit-study.json').write_text(json.dumps(profile, indent=2) + '\n')
    print(json.dumps(dict(pass_all=True, source_faces=600, native_body_joints=28,
        neutral_vertex_error=neutral_error, native_leg_chain_ids=[26, 21], installed=False)))


if __name__ == '__main__':
    main()
