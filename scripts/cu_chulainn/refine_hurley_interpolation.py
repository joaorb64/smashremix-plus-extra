"""Repair new weapon Actions' fractional interpolation, retaining integer poses.

Use the measured source/native disagreement to identify affected joints. Native
local XYZ interpolation runs in a different rest frame from authored bone-basis
XYZ interpolation. Insert equivalent unquantized source quarter keys; preserve
all four BINs, old23 Actions, selected assets and the installed35-file fighter.
This source-only candidate still requires the unchanged strict/visual checks.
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
from mathutils import Matrix, Euler

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.cu_chulainn import inspect_weapon_source as inspect
from scripts.cu_chulainn.author_hurley_source_v3 import old_assets_only
from scripts.cu_chulainn.hurley_data import STUDY
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.export_animation import export_action, _curves


def read(path):
    return json.loads(Path(path).read_text())


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use the existing coordinator resource lease')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prior', type=Path, required=True)
    parser.add_argument('--measurement', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    prior_dir, measurement_path, output = args.prior.resolve(), args.measurement.resolve(), args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    prior, measured = read(prior_dir / 'authoring.json'), read(measurement_path)
    if not prior['pass_all'] or not measured['measurement_completed'] or measured['quarter_rows'] != 524:
        raise ValueError('Complete actual prior source and fractional diagnosis required')
    if measured['source_sha256'] != prior['candidate_sha256'] or measured['authoring_sha256'] != inspect.sha(prior_dir / 'authoring.json'):
        raise ValueError('Measurement must identify this exact source')
    bpy.ops.wm.open_mainfile(filepath=prior['candidate'], load_ui=False)
    rig, scene = bpy.data.objects['HumanoidRig'], bpy.context.scene
    package = ROOT / 'extra_characters/CuChulainn'
    profile = load_profile(package / 'profile.json')
    joints = profile['joints']
    C = Matrix(profile['authoring_to_runtime']).to_4x4()
    Ci, bind = C.inverted(), runtime_world_matrices(profile)
    rest = [rig.data.bones[j['name']].matrix_local.copy() for j in joints]
    rest_i = [m.inverted() for m in rest]
    by_name = {j['name']: j['index'] for j in joints}
    assets = inspect.digest(old_assets_only(inspect.assets()))
    if assets != prior['old_source_assets_sha256']:
        raise ValueError('Original selected actor assets changed')
    old_actions = {n: inspect.digest(inspect.action_record(bpy.data.actions[n])) for n in prior['old23_actions']}
    if old_actions != prior['old23_actions']:
        raise ValueError('Preserve every original23 Action')
    original_frame = (scene.frame_current, scene.frame_subframe)
    original_action_name = rig.animation_data.action.name if rig.animation_data.action else None
    original_basis = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    inspection_path = ROOT / 'artifacts/cu_chulainn/next-kit-scout-20261128/source-inspection-v1/source-inspection.json'
    if inspect.sha(inspection_path) != prior['source_inspection_sha256']:
        raise ValueError('Use the exact original source Idle basis')
    idle_basis = {n: Matrix(m) for n, m in read(inspection_path)['source_Idle_samples']['0']['basis'].items()}

    def sample(action, tick):
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis = idle_basis[bone.name]
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        scene.frame_set(math.floor(tick), subframe=tick % 1)
        bpy.context.view_layer.update()
        result = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
        rig.animation_data.action = None
        return result

    def native_world(index):
        return C @ rig.pose.bones[joints[index]['name']].matrix @ rest_i[index] @ Ci @ bind[index]

    observations, maximum_integer = [], 0.0
    for slot, row in STUDY.items():
        action = bpy.data.actions[row['action']]
        changed = sorted({r['bone'] for r in measured['all_local_rotation_failures'] if r['slot'] == slot})
        if any(by_name[n] in profile['authoring']['immutable_joints'] for n in changed):
            raise ValueError('Never change immutable compatibility joints')
        integers = {t: sample(action, t) for t in range(row['duration'] + 1)}
        native_angles = {n: [] for n in changed}
        for tick in range(row['duration'] + 1):
            sample(action, tick)
            for name in changed:
                index = by_name[name]
                local = native_world(joints[index]['parent']).inverted() @ native_world(index)
                previous = native_angles[name][-1] if native_angles[name] else None
                angles = local.to_euler('XYZ') if previous is None else local.to_euler('XYZ', previous)
                native_angles[name].append(angles.copy())
        keys = []
        for quarter in range(1, row['duration'] * 4):
            if quarter % 4 == 0:
                continue
            tick = quarter / 4
            left, fraction = math.floor(tick), tick % 1
            sample(action, tick)
            values = {}
            for name in changed:
                index = by_name[name]
                angles = [(1 - fraction) * x + fraction * y for x, y in zip(native_angles[name][left], native_angles[name][left + 1])]
                local = Matrix.LocRotScale(joints[index]['bind_local']['translation'], Euler(angles, 'XYZ').to_quaternion(), joints[index]['bind_local']['scale'])
                desired_world = native_world(joints[index]['parent']) @ local
                bone = rig.pose.bones[name]
                bone.matrix = Ci @ desired_world @ bind[index].inverted() @ C @ rest[index]
                bone.location, bone.scale = (0, 0, 0), (1, 1, 1)
                bpy.context.view_layer.update()
                values[name] = list(bone.matrix_basis.to_euler('XYZ', integers[left][name].to_euler('XYZ')))
            keys.append((tick, values))
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        curves = {(c.data_path, c.array_index): c for c in _curves(action)}
        for tick, values in keys:
            for name, angles in values.items():
                for axis, angle in enumerate(angles):
                    key = curves[(f'pose.bones["{name}"].rotation_euler', axis)].keyframe_points.insert(tick, angle, options={'FAST'})
                    key.interpolation = 'LINEAR'
        for curve in curves.values():
            curve.update()
        action.update_tag()
        for tick, expected in integers.items():
            actual = sample(action, tick)
            error = max(abs(actual[n][r][c] - m[r][c]) for n, m in expected.items() for r in range(4) for c in range(4))
            maximum_integer = max(maximum_integer, error)
            if error > 2e-5:
                raise ValueError('An original integer source pose changed')
        data, _ = export_action(profile, rig, action, loop=False)
        if data != (prior_dir / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('An original native clip changed: ' + slot)
        target = output / 'animations' / (slot + '.bin')
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(data)
        observations.append(dict(slot=slot, changed_bones=changed, fractional_keys=len(keys)))

    def preserved():
        return (inspect.digest(old_assets_only(inspect.assets())) == assets and
                {n: inspect.digest(inspect.action_record(bpy.data.actions[n])) for n in old_actions} == old_actions)

    def restore_source_context():
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis = original_basis[bone.name]
        if original_action_name is not None:
            action = bpy.data.actions[original_action_name]
            rig.animation_data.action = action
            if not action.is_action_legacy:
                rig.animation_data.action_slot = action.slots[0]
        bpy.context.scene.frame_set(original_frame[0], subframe=original_frame[1])
        bpy.context.view_layer.update()

    restore_source_context()
    if not preserved():
        raise ValueError('Original actor assets or old Actions changed')
    candidate = output / 'cu-hurley-source.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate), relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
    rig = bpy.data.objects['HumanoidRig']
    restore_source_context()
    if not preserved() or any(inspect.sha(package / n) != h for n, h in prior['baseline35_RAW'].items()):
        raise ValueError('Readback or original35 package preservation failed')
    for slot, row in STUDY.items():
        data, _ = export_action(profile, rig, bpy.data.actions[row['action']], loop=False)
        if data != (output / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('Saved refined source reexport changed')
    proof = copy.deepcopy(prior)
    proof.update(candidate=str(candidate), candidate_sha256=inspect.sha(candidate),
                 new4_actions={r['action']: inspect.digest(inspect.action_record(bpy.data.actions[r['action']])) for r in STUDY.values()},
                 interpolation_refinement=dict(prior_source_sha256=prior['candidate_sha256'],
                     prior_authoring_sha256=inspect.sha(prior_dir / 'authoring.json'), measurement_sha256=inspect.sha(measurement_path),
                     helper_sha256=inspect.sha(__file__), original_integer_pose_maximum_error=maximum_integer,
                     all4_native_BINs_RAW_exact=True, old23_Actions_and_assets_preserved=True, observations=observations),
                 geometry_and_visual_acceptance=False)
    (output / 'authoring.json').write_text(json.dumps(proof, indent=2) + '\n')
    print(json.dumps(dict(pass_all=True, installed=False, candidate_sha256=proof['candidate_sha256'], integer_error=maximum_integer)))


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        try:
            destination = Path(sys.argv[sys.argv.index('--output') + 1])
            destination.mkdir(parents=True, exist_ok=True)
            (destination / 'exception.txt').write_text(traceback.format_exc())
        except BaseException:
            pass
        raise
