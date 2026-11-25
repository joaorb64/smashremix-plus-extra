"""One-time Keyboard Flip choreography, baked to the existing Boris FK skeleton.

Write a fresh candidate from the accepted source. Builds only read the saved
Action; they never rerun this authoring script. No new bones or runtime scale.
The keyboard is a rigid hand.R prop: arm poses alone swing it, and the pelvis
roll carries the whole body through the somersault.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.boris.source_snapshot import snapshot, compare
from scripts.boris.create_melee_actions import sample, pose_blend, apply, solve_chain, orient_hand
from scripts.boris.up_special import USP_MARKERS
from scripts.humanoid.export_animation import export_action
from scripts.humanoid.neutral_special import action_schedule
from scripts.humanoid.profile import load_profile

ACTION_NAME = 'BORIS_USP'
DURATION = 38
MARKERS = {'TURN': 4, 'LAUNCH': 8, 'HIT_ON': 10, 'HIT_OFF': 21}
# Forward roll is a positive world-X rotation: forward is -Y. Consecutive
# keys stay under 180 degrees apart so baked slerp keeps the roll direction.
ROLL_KEYS = ((12, math.radians(120)), (14, math.radians(190)),
             (16, math.radians(260)), (18, math.radians(320)), (20, math.radians(360)))


def legs_to_feet(rig, feet, lift=0.0):
    for limb in ('L', 'R'):
        foot = rig.pose.bones['foot.' + limb]
        rotation = foot.matrix.to_quaternion()
        target = feet[limb].copy()
        target.z += lift
        solve_chain(rig, 'thigh.' + limb, 'shin.' + limb, 'foot.' + limb, target, (0, -1, .1))
        foot.matrix = Matrix.LocRotScale(foot.head, rotation, (1, 1, 1))
        foot.location = (0, 0, 0)
        foot.scale = (1, 1, 1)
    bpy.context.view_layer.update()


def windup_pose(rig, idle, feet):
    """Crouch with the keyboard low at Boris's right side, keys forward."""
    apply(rig, idle)
    rig.pose.bones['pelvis'].location.y -= .16
    bpy.context.view_layer.update()
    legs_to_feet(rig, feet)
    rig.pose.bones['spine'].rotation_euler.x += .12
    solve_chain(rig, 'upper_arm.R', 'forearm.R', 'hand.R', (-.42, .12, 1.02), (-1, .05, -.45))
    orient_hand(rig, 'R', fingers=(0, -.5, -.87), palm=(-.8, -.5, .33))
    solve_chain(rig, 'upper_arm.L', 'forearm.L', 'hand.L', (.30, -.28, 1.12), (1, .05, -.45))
    orient_hand(rig, 'L', fingers=(0, -.9, -.3), palm=(.9, -.3, .2))
    return {b.name: b.matrix_basis.copy() for b in rig.pose.bones}


def launch_pose(rig, idle, feet):
    """Extend upward: the keyboard rises overhead as the leap begins."""
    apply(rig, idle)
    rig.pose.bones['spine'].rotation_euler.x -= .08
    bpy.context.view_layer.update()
    solve_chain(rig, 'upper_arm.R', 'forearm.R', 'hand.R', (-.10, -.02, 2.02), (-1, .05, -.45))
    orient_hand(rig, 'R', fingers=(0, -.35, .94), palm=(-.9, -.2, -.38))
    solve_chain(rig, 'upper_arm.L', 'forearm.L', 'hand.L', (.28, -.16, 1.75), (1, .05, -.45))
    orient_hand(rig, 'L', fingers=(0, -.5, .87), palm=(.8, -.5, -.35))
    return {b.name: b.matrix_basis.copy() for b in rig.pose.bones}


def strike_pose(rig, idle, feet, tuck=0.0):
    """Keyboard overhead-forward; ``tuck`` pulls the knees up for the roll."""
    apply(rig, idle)
    rig.pose.bones['spine'].rotation_euler.x += .18
    bpy.context.view_layer.update()
    if tuck:
        rig.pose.bones['pelvis'].location.y -= .10 * tuck
        bpy.context.view_layer.update()
        legs_to_feet(rig, feet, lift=.38 * tuck)
    solve_chain(rig, 'upper_arm.R', 'forearm.R', 'hand.R', (-.06, -.42, 2.02), (-1, .05, -.45))
    orient_hand(rig, 'R', fingers=(0, -.8, .6), palm=(-.88, -.32, -.34))
    solve_chain(rig, 'upper_arm.L', 'forearm.L', 'hand.L', (.24, -.30, 1.80), (1, .05, -.45))
    orient_hand(rig, 'L', fingers=(0, -.7, .7), palm=(.75, -.55, -.37))
    return {b.name: b.matrix_basis.copy() for b in rig.pose.bones}


def follow_pose(rig, idle, feet):
    """The swing completes in front; the keyboard starts to come down."""
    apply(rig, idle)
    rig.pose.bones['spine'].rotation_euler.x += .06
    bpy.context.view_layer.update()
    solve_chain(rig, 'upper_arm.R', 'forearm.R', 'hand.R', (-.14, -.48, 1.72), (-1, .05, -.45))
    orient_hand(rig, 'R', fingers=(0, -.95, .3), palm=(-.85, -.4, -.35))
    solve_chain(rig, 'upper_arm.L', 'forearm.L', 'hand.L', (.30, -.20, 1.35), (1, .05, -.45))
    orient_hand(rig, 'L', fingers=(0, -.85, .5), palm=(.7, -.6, -.4))
    return {b.name: b.matrix_basis.copy() for b in rig.pose.bones}


def roll_pelvis(rig, pose, angle):
    """Rotate the root through the forward roll; every limb rides along."""
    apply(rig, pose)
    bone = rig.pose.bones['pelvis']
    rest = bone.bone.matrix_local
    world = (Matrix.Translation(bone.head.copy()) @ Matrix.Rotation(angle, 4, 'X')
             @ rest.to_quaternion().to_matrix().to_4x4())
    bone.matrix = world
    bpy.context.view_layer.update()
    return {b.name: b.matrix_basis.copy() for b in rig.pose.bones}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--evidence-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    current = Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve() == current:
        raise FileExistsError('Write a new candidate; do not overwrite authored source')
    if bpy.data.actions.get(ACTION_NAME):
        raise ValueError('Action already exists: ' + ACTION_NAME)
    before = snapshot()
    source_hash = hashlib.sha256(current.read_bytes()).hexdigest()
    args.evidence_dir.mkdir(parents=True, exist_ok=True)
    profile = load_profile()
    rig = bpy.data.objects['HumanoidRig']
    scene = bpy.context.scene
    saved_action = rig.animation_data.action
    saved_slot = rig.animation_data.action_slot
    saved_frame = (scene.frame_current, scene.frame_subframe)
    saved_basis = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    try:
        idle = sample(rig, bpy.data.actions['USER_IDLE'], 0)
        feet = {side: rig.pose.bones['foot.' + side].head.copy() for side in ('L', 'R')}
        air = sample(rig, bpy.data.actions['BORIS_JUMP'], 40)
        keys = {0: idle, 4: windup_pose(rig, idle, feet), 8: launch_pose(rig, idle, feet),
                21: follow_pose(rig, idle, feet)}
        keys[26] = pose_blend(keys[21], air, .45)
        keys[30] = pose_blend(keys[21], air, .8)
        keys[38] = air
        keys[10] = strike_pose(rig, idle, feet)
        for frame, angle in ROLL_KEYS:
            keys[frame] = roll_pelvis(rig, strike_pose(rig, idle, feet, tuck=.9), angle)
        ordered = sorted(keys)
        action = bpy.data.actions.new(ACTION_NAME)
        action.use_fake_user = True
        action['authoring_note'] = ('GoldenEye keyboard flip Up B: windup, overhead strike, one forward '
                                    'roll, helpless-fall finish. Edit the Action and pose markers; '
                                    'builds never regenerate motion.')
        rig.animation_data.action = action
        previous = {}
        for frame in range(DURATION + 1):
            scene.frame_set(frame)
            left = max(k for k in ordered if k <= frame)
            right = min(k for k in ordered if k >= frame)
            t = 0 if left == right else min(1., max(0., (frame - left) / (right - left)))
            t = t * t * (3. - 2. * t)
            apply(rig, pose_blend(keys[left], keys[right], t))
            for joint in profile['joints']:
                bone = rig.pose.bones[joint['name']]
                if joint['index'] in profile['authoring']['immutable_joints']:
                    continue
                angles = (bone.matrix_basis.to_euler('XYZ', previous[bone.name])
                          if bone.name in previous else bone.matrix_basis.to_euler('XYZ'))
                bone.rotation_euler = angles
                previous[bone.name] = angles.copy()
                bone.keyframe_insert('rotation_euler', frame=frame, group=bone.name)
                if joint['index'] in profile['authoring']['translation_joints']:
                    bone.keyframe_insert('location', frame=frame, group=bone.name)
        for name, frame in MARKERS.items():
            action.pose_markers.new(name).frame = frame
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for key in curve.keyframe_points:
                            key.interpolation = 'LINEAR'
        binary, report = export_action(profile, rig, action, loop=False)
        schedule = action_schedule([(m.name, m.frame) for m in action.pose_markers], report, USP_MARKERS)
        expected = {**MARKERS, 'DURATION': DURATION}
        if schedule != expected:
            raise ValueError(f'Up-special schedule {schedule} differs from authored {expected}')
    finally:
        rig.animation_data.action = saved_action
        if saved_action:
            rig.animation_data.action_slot = saved_slot
        scene.frame_set(saved_frame[0], subframe=saved_frame[1])
        for name, matrix in saved_basis.items():
            rig.pose.bones[name].matrix_basis = matrix
        bpy.context.view_layer.update()
    compare(before, snapshot())
    if hashlib.sha256(current.read_bytes()).hexdigest() != source_hash:
        raise RuntimeError('Source changed during authoring')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    (args.evidence_dir / 'USP.bin').write_bytes(binary)
    (args.evidence_dir / 'authoring-report.json').write_text(json.dumps(
        {'source_sha256': source_hash, 'action': ACTION_NAME, 'export': report,
         'schedule': schedule, 'markers': MARKERS, 'duration': DURATION}, indent=2) + '\n',
        encoding='utf-8')
    print(json.dumps({'action': ACTION_NAME, 'schedule': schedule, 'candidate': str(args.output)}))


if __name__ == '__main__':
    main()
