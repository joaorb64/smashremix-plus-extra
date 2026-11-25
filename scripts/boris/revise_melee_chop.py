"""One-time downward-chop choreography revision for Boris's tall A-moves.

Live feedback: Boris is too tall, so his level strikes pass over short
fighters; only down tilt and down smash (0.72-0.79 contact band) connected.
This rewrites the accepted Slapper Actions into a fresh candidate: jabs, dash
attack, mid/low forward smash and forward air become downward karate chops,
and neutral air becomes a held extension whose weak late hitbox lingers while
Boris falls (the Wolf/Dr. Mario sex-kick pattern). Durations and marker frames
are preserved except the declared NAIR marker moves, which melee.json already
records. Builds only read the saved Actions; they never rerun this script.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.boris.create_melee_actions import (apply, orient_hand, pose_blend,
                                                sample, smooth, solve_chain, strike_pose)
from scripts.boris.melee import load_melee
from scripts.boris.source_snapshot import compare, snapshot
from scripts.humanoid.export_animation import export_action
from scripts.humanoid.profile import load_profile

# Contact heights in Blender units, lowered toward the proven 0.72-0.79
# down-move band while staying above it so these read as standing strikes.
CHOPS = {
    'JAB1': .95, 'JAB2': .95, 'JAB3': .95,
    'DASH_ATTACK': .90,
    'FSMASH': 1.00, 'FSMASH_LOW': .85,
    'FAIR': 1.00,
}
NAIR_HOLD = {'contact': 1.10, 'held': 1.02}
FINGERS = (0, -.55, -.75)  # down-forward karate-chop wrist
FOLLOW_DROP = .07
REVISION = 'downward-chop-2026-09-22'


def chop_pose(rig, base, feet, slot, size, phase='contact', side='R', index=0, height=None):
    """Original strike pose, then re-aim the striking hand below tall-fighter
    chest height: deeper forward lean, bent knees, downward chop wrist."""
    pose = strike_pose(rig, base, feet, slot, size,
                       'contact' if phase == 'follow' else phase, side, index)
    if phase not in ('contact', 'follow'):
        return pose
    target_height = height if height is not None else CHOPS[slot]
    aerial = slot in ('NAIR', 'FAIR', 'BAIR', 'UAIR', 'DAIR')
    if phase == 'follow' and height is None:
        target_height -= .04 if aerial else FOLLOW_DROP
    drop = 1.48 - target_height
    if drop <= 0:
        return pose
    rig.pose.bones['spine'].rotation_euler.x += drop * (.60 if aerial else .50)
    if not aerial:
        pelvis = rig.pose.bones['pelvis']
        # Local pelvis Y is world up. Bend further into the chop, soles kept.
        pelvis.location.y -= drop * .35
        bpy.context.view_layer.update()
        for limb in ('L', 'R'):
            foot = rig.pose.bones['foot.' + limb]
            rotation = foot.matrix.to_quaternion()
            target = feet[limb].copy()
            target.y += -.085 if limb == 'L' else .085
            solve_chain(rig, 'thigh.' + limb, 'shin.' + limb, 'foot.' + limb, target, (0, -1, .1))
            foot.matrix = Matrix.LocRotScale(foot.head, rotation, (1, 1, 1))
            foot.location = (0, 0, 0)
            foot.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    sign = -1 if side == 'R' else 1
    # A chop comes down in front of the body, closer than a level slap; the
    # follow-through continues downward instead of extending further out. The
    # tucked aerial base reaches less far than a grounded stance.
    reach = .48 if aerial else (.52 if size == 2 else .46)
    target = Vector((sign * .28, -reach, target_height))
    solve_chain(rig, 'upper_arm.' + side, 'forearm.' + side, 'hand.' + side,
                target, (-1 if side == 'R' else 1, .05, -.45))
    orient_hand(rig, side, FINGERS, (sign, 0, 0))
    hand = rig.pose.bones['hand.' + side]
    error = (hand.head - target).length
    print(f'{slot} {phase} {side}: target z={target_height:.2f} wrist z={hand.head.z:.3f} '
          f'shortfall={error:.3f}', flush=True)
    if error > .05:
        raise ValueError(f'{slot} {phase}: hand cannot reach {list(target)} (short {error:.3f})')
    return {b.name: b.matrix_basis.copy() for b in rig.pose.bones}


def rebake(rig, profile, scene, name, size, duration, markers, keys, loop, trajectory_names):
    """Replace one accepted Action with an identical-schedule chop bake."""
    old = bpy.data.actions.get(name)
    if old is None:
        raise ValueError('Missing accepted Action: ' + name)
    if old.get('boris_chop_revision'):
        raise ValueError('This revision is only applied once to the accepted source')
    rig.animation_data.action = None
    bpy.data.actions.remove(old)
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    action['boris_melee'] = True
    action['boris_hand_size'] = size
    action['boris_chop_revision'] = REVISION
    action['authoring_note'] = ('GoldenEye Slapper: downward karate-chop revision for short-fighter '
                                'reach; jab/dash/smash/fair strikes lowered, neutral air holds its '
                                'extension with a lingering weak hit. Edit Action and pose markers; '
                                'builds never regenerate motion.')
    rig.animation_data.action = action
    ordered = sorted(keys)
    previous = {}
    trajectory = []
    for frame in range(duration + 1):
        scene.frame_set(frame)
        left = max(k for k in ordered if k <= frame)
        right = min(k for k in ordered if k >= frame)
        t = 0 if left == right else smooth((frame - left) / (right - left))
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
        if frame in trajectory_names:
            trajectory.append({'frame': frame,
                               'wrists': {s: list(rig.pose.bones['hand.' + s].head) for s in ('L', 'R')}})
    for marker_name, frame in markers.items():
        action.pose_markers.new(marker_name).frame = frame
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = 'LINEAR'
    return action, trajectory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--evidence-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source = Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve() == source:
        raise FileExistsError('Write a fresh candidate, never overwrite the source')
    config = load_melee(ROOT / 'extra_characters/Boris/melee.json')
    moves = {move['slot']: move for move in config['moves']}
    targets = sorted(set(CHOPS) | {'NAIR'})
    before = snapshot()
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    args.evidence_dir.mkdir(parents=True, exist_ok=True)
    (args.evidence_dir / 'source-before.json').write_text(json.dumps(before, indent=2) + '\n')
    profile = load_profile()
    rig = bpy.data.objects['HumanoidRig']
    scene = bpy.context.scene
    saved_action = rig.animation_data.action
    saved_slot = rig.animation_data.action_slot
    saved_frame = (scene.frame_current, scene.frame_subframe)
    saved_basis = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    idle = sample(rig, bpy.data.actions['USER_IDLE'], 0)
    feet = {side: rig.pose.bones['foot.' + side].head.copy() for side in ('L', 'R')}
    air = sample(rig, bpy.data.actions['BORIS_JUMP'], 40)
    reports = {}
    try:
        for slot in targets:
            move = moves[slot]
            duration, markers, size = move['duration'], move['markers'], move['size']
            action_name = move['action']
            old = bpy.data.actions[action_name]
            old_markers = {m.name: m.frame for m in old.pose_markers}
            aerial = slot in ('NAIR', 'FAIR')
            base = air if aerial else idle
            guard = strike_pose(rig, base, feet, slot, size)
            if slot == 'NAIR':
                # Held sex-kick extension: the old two-slap alternation becomes
                # one long right-hand chop, matching the revised melee.json.
                if markers != {'HIT_1_ON': 5, 'HIT_1_OFF': 9, 'HIT_2_ON': 9,
                               'HIT_2_OFF': 34, 'LANDING_ON': 4, 'LANDING_OFF': 36}:
                    raise ValueError('melee.json NAIR markers do not match the held-hit revision')
                if old_markers == markers:
                    raise ValueError('NAIR Action markers already revised')
                keys = {0: base, duration: base,
                        2: strike_pose(rig, base, feet, slot, size, 'windup', 'R', 0),
                        5: chop_pose(rig, base, feet, slot, size, 'contact', 'R', 0, NAIR_HOLD['contact']),
                        34: chop_pose(rig, base, feet, slot, size, 'contact', 'R', 0, NAIR_HOLD['held']),
                        42: guard}
            else:
                if old_markers != markers:
                    raise ValueError(f'{slot} Action markers diverge from melee.json: {old_markers}')
                keys = {0: base, duration: base}
                hits = move['hits']
                for i, hit in enumerate(hits):
                    on, off = markers[hit['on']], markers[hit['off']]
                    side = 'R' if hit['hand'] == 'right' else 'L'
                    wind = max(1, on - (5 if size == 4 else 3))
                    wind = max(wind, (markers[hits[i - 1]['off']] if i else 0) + 1)
                    keys[wind] = strike_pose(rig, base, feet, slot, size, 'windup', side, i)
                    keys[on] = chop_pose(rig, base, feet, slot, size, 'contact', side, i)
                    keys[min(off, duration - 1)] = chop_pose(rig, base, feet, slot, size, 'follow', side, i)
                    keys[min(duration - 1, off + max(3, (duration - off) // 2))] = guard
            action, trajectory = rebake(rig, profile, scene, action_name, size, duration,
                                        markers, keys, move['loop'], set(markers.values()))
            binary, report = export_action(profile, rig, action, loop=move['loop'])
            reports[slot] = {'export': report, 'trajectory': trajectory,
                             'contact_height': NAIR_HOLD['contact'] if slot == 'NAIR' else CHOPS[slot]}
            (args.evidence_dir / (slot + '.bin')).write_bytes(binary)
            rig.animation_data.action = None
            before['actions'].pop(action_name)
    finally:
        rig.animation_data.action = saved_action
        if saved_action:
            rig.animation_data.action_slot = saved_slot
        scene.frame_set(saved_frame[0], subframe=saved_frame[1])
        for name, matrix in saved_basis.items():
            rig.pose.bones[name].matrix_basis = matrix
        bpy.context.view_layer.update()
    compare(before, snapshot())
    if hashlib.sha256(source.read_bytes()).hexdigest() != source_hash:
        raise RuntimeError('Source changed during authoring')
    (args.evidence_dir / 'preserved-baseline.json').write_text(json.dumps(before, indent=2) + '\n')
    bpy.context.preferences.filepaths.save_version = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    result = dict(source=str(source), source_sha256=source_hash, revision=REVISION,
                  candidate=str(args.output), actions=reports,
                  note='All other Actions, meshes, rig and weapons preserved by fingerprint.')
    (args.evidence_dir / 'revision.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({**result, 'actions': {k: v['contact_height'] for k, v in reports.items()}}))


if __name__ == '__main__':
    main()
