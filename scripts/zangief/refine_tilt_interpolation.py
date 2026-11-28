"""Preserve tilt integer poses while matching native-coordinate interpolation.

Blender source-basis XYZ interpolation and native-local XYZ interpolation do
not commute through a rotated rest rig. Add quarter-frame source keys to the
affected upper arms using unquantized native-local integer rotations. Original
integer keys, all five exported BINs and all twelve old Actions stay exact.
This is source motion refinement, not a changed audit tolerance or acceptance.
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
from scripts.zangief import inspect_tilt_source as inspect
from scripts.zangief.tilt_data import TILTS
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.export_animation import export_action


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer lease required')
    p = argparse.ArgumentParser(); p.add_argument('--prior', type=Path, required=True)
    p.add_argument('--measurement', type=Path, required=True); p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if a.output.exists():
        raise FileExistsError('Fresh source candidate required; preserve failed V1')
    a.output.mkdir(parents=True)
    prior = json.loads((a.prior/'authoring.json').read_text())
    measurement = json.loads(a.measurement.read_text())
    if not prior['pass_all'] or not measurement['measurement_completed'] or measurement['source_sha256'] != prior['candidate_sha256'] or not measurement['original_first_failure_reproduced']:
        raise ValueError('Exact completed V1 diagnosis required')
    bpy.ops.wm.open_mainfile(filepath=prior['candidate'], load_ui=False)
    rig = bpy.data.objects['HumanoidRig']; scene = bpy.context.scene
    profile = load_profile(inspect.PACKAGE/'profile.json'); joints = profile['joints']
    C = Matrix(profile['authoring_to_runtime']).to_4x4(); Ci = C.inverted()
    bind = runtime_world_matrices(profile)
    rest = [rig.data.bones[j['name']].matrix_local.copy() for j in joints]
    rest_i = [m.inverted() for m in rest]
    names = {j['name']: j['index'] for j in joints}
    baseline = prior['canonical33_RAW']; asset = inspect.digest(inspect.assets(rig))
    if asset != prior['all_old_source_assets_sha256']:
        raise ValueError('Selected source assets changed before refinement')
    old12 = {n: inspect.digest(inspect.action_record(bpy.data.actions[n])) for n in prior['preserved12_actions']}
    observations = []; maximum_integer = 0.
    affected = {}
    for failure in measurement['all_local_rotation_failures']:
        affected.setdefault(failure['slot'], set()).add(failure['bone'])
    if any(not n.startswith('upper_arm.') for nameset in affected.values() for n in nameset):
        raise ValueError('This narrow refinement covers measured upper-arm interpolation only')

    def world(i):
        return C@rig.pose.bones[joints[i]['name']].matrix@rest_i[i]@Ci@bind[i]

    for slot, row in TILTS.items():
        action = bpy.data.actions[row['action']]
        changed = tuple(sorted(affected.get(slot, set())))
        original_integer = {t: inspect.sample(rig, action, t) for t in range(row['duration']+1)}
        target_angles = {n: [] for n in changed}
        for tick in range(row['duration']+1):
            inspect.sample(rig, action, tick)
            for name in changed:
                i = names[name]; parent = joints[i]['parent']
                local = world(parent).inverted()@world(i)
                previous = target_angles[name][-1] if target_angles[name] else None
                angles = local.to_euler('XYZ') if previous is None else local.to_euler('XYZ', previous)
                target_angles[name].append(angles.copy())
        refinements = []
        for quarter in (range(1, row['duration']*4) if changed else ()):
            if quarter%4 == 0:
                continue
            tick = quarter/4; left = math.floor(tick); fraction = tick-left
            inspect.sample(rig, action, tick)
            values = {}
            for name in changed:
                i = names[name]; parent = joints[i]['parent']
                angles = [(1-fraction)*x+fraction*y for x, y in zip(target_angles[name][left], target_angles[name][left+1])]
                local = Matrix.LocRotScale(joints[i]['bind_local']['translation'], Euler(angles, 'XYZ').to_quaternion(), joints[i]['bind_local']['scale'])
                desired_world = world(parent)@local
                desired_pose = Ci@desired_world@bind[i].inverted()@C@rest[i]
                bone = rig.pose.bones[name]; bone.matrix = desired_pose
                bone.location = (0, 0, 0); bone.scale = (1, 1, 1)
                bpy.context.view_layer.update()
                reference = original_integer[left][name].to_euler('XYZ')
                values[name] = list(bone.matrix_basis.to_euler('XYZ', reference))
            refinements.append((tick, values))
        # Collect all target keys before modifying any curve, avoiding order
        # dependence in the unmodified parent/source evaluation above.
        rig.animation_data.action = action; rig.animation_data.action_slot = action.slots[0]
        curves = {(c.data_path, c.array_index): c for c in inspect.curves(action)}
        for tick, values in refinements:
            for name, angles in values.items():
                for axis, angle in enumerate(angles):
                    curve = curves[(f'pose.bones["{name}"].rotation_euler', axis)]
                    key = curve.keyframe_points.insert(tick, angle, options={'FAST'})
                    key.interpolation = 'LINEAR'
        for curve in curves.values():
            curve.update()
        action.update_tag()
        for tick, expected in original_integer.items():
            actual = inspect.sample(rig, action, tick)
            error = max(abs(actual[n][r][c]-m[r][c]) for n, m in expected.items() for r in range(4) for c in range(4))
            maximum_integer = max(maximum_integer, error)
            if error > 2e-5:
                raise ValueError('Fractional refinement changed an original integer pose')
        data, report = export_action(profile, rig, action, loop=False)
        if data != (a.prior/'animations'/(slot+'.bin')).read_bytes():
            raise ValueError('Fractional refinement changed actual original native clip: '+slot)
        target = a.output/'animations'/(slot+'.bin'); target.parent.mkdir(exist_ok=True); target.write_bytes(data)
        observations.append(dict(slot=slot, changed_bones=changed, inserted_fractional_pose_count=len(refinements),
                                 integer_pose_count=len(original_integer), native_sha256=report['sha256']))
    if inspect.digest(inspect.assets(rig)) != asset or {n: inspect.digest(inspect.action_record(bpy.data.actions[n])) for n in old12} != old12:
        raise ValueError('Fractional refinement changed original12 Actions or selected assets')
    candidate = a.output/'zangief-tilts.blend'; bpy.ops.wm.save_as_mainfile(filepath=str(candidate.resolve()))
    bpy.ops.wm.open_mainfile(filepath=str(candidate.resolve()), load_ui=False); rig = bpy.data.objects['HumanoidRig']
    if inspect.digest(inspect.assets(rig)) != asset or {n: inspect.digest(inspect.action_record(bpy.data.actions[n])) for n in old12} != old12:
        raise ValueError('Saved fractional refinement changed original12 Actions/assets')
    for slot, row in TILTS.items():
        data, _ = export_action(profile, rig, bpy.data.actions[row['action']], loop=False)
        if data != (a.output/'animations'/(slot+'.bin')).read_bytes():
            raise ValueError('Reloaded source/native fractional reexport differs')
    if any(inspect.sha(inspect.PACKAGE/n) != h for n, h in baseline.items()):
        raise ValueError('Study changed canonical33')
    proof = copy.deepcopy(prior)
    proof.update(candidate=str(candidate.resolve()), candidate_sha256=inspect.sha(candidate),
                 new5_actions={row['action']: inspect.digest(inspect.action_record(bpy.data.actions[row['action']])) for row in TILTS.values()},
                 interpolation_refinement=dict(prior_author_sha256=inspect.sha(a.prior/'authoring.json'),
                     prior_source_sha256=prior['candidate_sha256'], measurement_sha256=inspect.sha(a.measurement),
                     helper_sha256=inspect.sha(__file__), unquantized_native_coordinate_interpolation=True,
                     original_integer_pose_maximum_basis_error=maximum_integer, all5_native_BINs_RAW_exact=True,
                     old12_Actions_and_all_selected_assets_exact=True, observations=observations),
                 geometry649_quarters_visual_and_native_acceptance_pending=True)
    (a.output/'authoring.json').write_text(json.dumps(proof, indent=2)+'\n')
    print(json.dumps(dict(pass_all=True, installed=False, candidate_sha256=proof['candidate_sha256'],
                         original_integer_pose_error=maximum_integer, all5_native_BINs_RAW_exact=True)))


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        try:
            output = Path(sys.argv[sys.argv.index('--output')+1]); output.mkdir(parents=True, exist_ok=True)
            (output/'exception.txt').write_text(traceback.format_exc())
        except BaseException:
            pass
        raise
