"""Read-only source witness for the failed source70 V1 ground support target.

Runs inside Blender under the coordinator's existing lease. It evaluates the
same source sampling order, records both unclamped and solver-policy reach,
and never saves an Action, scene, packet, or package.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Quaternion, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.skellington import author_movement_source70_v1 as AUTHOR
from scripts.skellington import movement_jump_pose_v1 as POSE
from scripts.skellington import polish_airborne as AIR
from scripts.skellington.create_actions import Choreography, apply_pose, copy_pose, solve_chain
from scripts.skellington.import_animation_return import action_fingerprint


def need(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def encode(value):
    return (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()


def basis_error(a, b):
    return float(max(abs(a[n][r][c] - b[n][r][c])
                     for n in a for r in range(4) for c in range(4)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator single lease required')
    ready = json.loads(args.readiness.read_bytes())
    AUTHOR.frozen(ready)
    need(sha(__file__) == ready['witness_helper_sha256'], 'Witness helper changed')
    need(sha(AUTHOR.STAGE) == AUTHOR.STAGE_SHA and sha(AUTHOR.REVIEW) == AUTHOR.REVIEW_SHA,
         'Actual reviewed private105 required')
    stage = json.loads(AUTHOR.STAGE.read_bytes())
    before = AUTHOR.inventory(AUTHOR.PARENT)
    need(before == stage['private105_RAW'], 'Parent105 changed')
    out = args.output.absolute()
    need(out == ROOT / 'artifacts/skellington/ground-support-tick0-witness-20261209-v1'
         and not os.path.lexists(out), 'Fresh fixed witness output required')
    out.mkdir(parents=True)
    report = dict(schema='skellington-ground-support-tick0-attribution-v1',
                  diagnostic_completed=False, source_saved=False,
                  source_native_visual_or_install_accepted=False, cases=[])
    def save():
        (out / 'witness.json').write_bytes(encode(report))
    try:
        bindings = json.loads((AUTHOR.PARENT / 'animation_sources.json').read_bytes())
        bpy.ops.wm.open_mainfile(filepath=str(AUTHOR.PARENT / 'skellington.blend'), load_ui=False)
        rig = bpy.data.objects['HumanoidRig']
        original = {slot: bpy.data.actions[bindings[slot]['action']] for slot in POSE.NAMES}
        old = {a.name: action_fingerprint(a) for a in bpy.data.actions}
        need(len(old) == 65, 'Original65 required')
        # Match the exact V1 sampling order before its first support solve.
        for slot, action in original.items():
            AIR._sample(rig, action, 0)
            AIR._sample(rig, action, POSE.DURATIONS[slot])
        idle = AIR._sample(rig, bpy.data.actions[bindings['IDLE']['action']], 0)
        live_idle = copy_pose(rig)
        idle_pelvis = rig.pose.bones['pelvis'].matrix.copy()
        idle_feet = {s: rig.pose.bones['foot.' + s].head.copy() for s in 'LR'}
        report['Idle_sample'] = dict(action=rig.animation_data.action.name,
            frame=bpy.context.scene.frame_current, subframe=bpy.context.scene.frame_subframe,
            returned_vs_live_basis_error=basis_error(idle, live_idle),
            pelvis=[list(row) for row in idle_pelvis],
            feet={s: list(v) for s, v in idle_feet.items()})
        ground = {t: AIR._sample(rig, original['USP_GROUND'], t) for t in range(39)}
        rig.animation_data.action = None
        Choreography(rig)  # Same V1 reset-to-rest side effect before apply_pose.
        for label, pose in (('actual_USP_GROUND0', ground[0]), ('actual_IDLE0_control', idle)):
            for side in 'LR':
                rig.animation_data.action = None
                apply_pose(rig, pose)
                pelvis = rig.pose.bones['pelvis'].matrix.copy()
                delta = pelvis.to_3x3() @ idle_pelvis.to_3x3().inverted()
                heading = delta @ Vector((1, 0, 0))
                need(math.hypot(heading.x, heading.y) > 1e-6, 'Undefined horizontal heading')
                angle = math.atan2(heading.y, heading.x)
                yaw = Quaternion((0, 0, 1), angle)
                target = idle_pelvis.translation + yaw @ (idle_feet[side] - idle_pelvis.translation)
                target.x += pelvis.translation.x - idle_pelvis.translation.x
                target.y += pelvis.translation.y - idle_pelvis.translation.y
                target.z = idle_feet[side].z
                upper, lower, end = [rig.pose.bones[n + '.' + side] for n in ('thigh', 'shin', 'foot')]
                start, foot_before = upper.head.copy(), end.head.copy()
                a = float((lower.bone.head_local - upper.bone.head_local).length)
                b = float((end.bone.head_local - lower.bone.head_local).length)
                distance = float((target - start).length)
                policy_distance = min((a + b) * .985, max(abs(a - b) + .002, distance))
                row = dict(pose=label, side=side, yaw_radians=angle,
                    hip=list(start), foot_before=list(foot_before), target=list(target),
                    rest_lengths=[a, b], physical_reach=[abs(a-b), a+b],
                    actual_link_lengths=[float((lower.head-upper.head).length), float((end.head-lower.head).length)],
                    target_distance=distance, solver_policy_distance=policy_distance,
                    solver_policy_maximum=(a+b)*.985,
                    predicted_target_displacement=abs(distance-policy_distance),
                    original_foot_target_error=float((foot_before-target).length),
                    physically_reachable=bool(abs(a-b) <= distance <= a+b),
                    policy_clamped=bool(policy_distance != distance))
                report['cases'].append(row)
                save()
                solve_chain(rig, upper.name, lower.name, end.name, target, yaw @ Vector((0, -1, .04)))
                row.update(foot_after=list(end.head), residual_source_m=float((end.head-target).length))
                save()
        need(basis_error(idle, live_idle) == 0., 'Idle live sample mismatch established')
        need({a.name: action_fingerprint(a) for a in bpy.data.actions} == old, 'Source Actions changed')
        AUTHOR.frozen(ready)
        need(AUTHOR.inventory(AUTHOR.PARENT) == before, 'Parent105 changed')
        report.update(diagnostic_completed=True, parent105_unchanged=True,
                      original65_unchanged=True, readset_unchanged=True,
                      helper_sha256=sha(__file__))
        save()
        print(json.dumps(dict(diagnostic_completed=True, report_sha256=sha(out / 'witness.json'))))
    except BaseException:
        report['exception'] = traceback.format_exc()
        report['parent105_unchanged'] = AUTHOR.inventory(AUTHOR.PARENT) == before
        save()
        raise


if __name__ == '__main__':
    main()
