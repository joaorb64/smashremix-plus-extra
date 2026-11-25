"""Revise Boris's installed taunt: earlier voice, body turn.

One-time authoring operation on the accepted source: `VOICE_START` moves four
ticks early (32 to 28). The voice is the original 1.50 s cut (24065 samples,
90.24 ticks), ending at tick 118.24, so `VOICE_END` sits at 119 — the same
0.76-tick slack the original 32-to-123 window had (restored by
`restore_taunt_voice.py` after the re-cut 1.66 s ending was rejected). Boris
also yaws about his pelvis — the same
world-up convention as the authored TURN transitions — turning toward the
camera during the flex and returning before the endpoint joins, which stay
exactly `USER_IDLE`. Only `BORIS_TAUNT`'s pelvis transform channels and its
markers change; every other curve, Action and authored block must
fingerprint-match.
Open the current Boris source in Blender and write a fresh candidate; routine
builds export the installed authored source.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.boris.create_locomotion_transitions import smooth, yaw_pose
from scripts.boris.source_snapshot import snapshot, compare
from scripts.boris.import_taunt import END_FRAME, MARKERS as INSTALLED_MARKERS
from scripts.humanoid.export_animation import export_action, _curves
from scripts.humanoid.profile import load_profile

FINAL_MARKERS = {'FISTS_UP': 32, 'VOICE_START': 28, 'VOICE_PEAK': 73,
                 'VOICE_END': 119, 'FISTS_DOWN': 131}
# Negative yaw turns the default right-facing Boris toward the camera so the
# flex reads as a three-quarter view; left-facing mirrors it, as with any
# single signed animation.
TURN_RADIANS = math.radians(-75)
# Turn in once the fists are up, hold through the spoken line, return after it.
YAW_UP_START, YAW_UP_END = 36, 66
YAW_DOWN_START, YAW_DOWN_END = 126, 152
PELVIS_ROTATION = 'pose.bones["pelvis"].rotation_euler'
PELVIS_LOCATION = 'pose.bones["pelvis"].location'


def yaw_envelope(frame):
    if frame <= YAW_UP_START or frame >= YAW_DOWN_END:
        return 0.0
    if frame <= YAW_UP_END:
        return TURN_RADIANS * smooth((frame - YAW_UP_START) / (YAW_UP_END - YAW_UP_START))
    if frame <= YAW_DOWN_START:
        return TURN_RADIANS
    return TURN_RADIANS * smooth((YAW_DOWN_END - frame) / (YAW_DOWN_END - YAW_DOWN_START))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--evidence-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    current = Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve() == current:
        raise FileExistsError('Write a fresh candidate; preserve the installed source')
    action = bpy.data.actions.get('BORIS_TAUNT')
    original = bpy.data.actions.get('BORIS_TAUNT_ORIGINAL')
    if action is None or original is None:
        raise ValueError('Revision requires the installed BORIS_TAUNT and preserved original')
    if {m.name: m.frame for m in action.pose_markers} != INSTALLED_MARKERS:
        raise ValueError('BORIS_TAUNT markers differ from the installed import')
    scene = bpy.context.scene
    if scene.render.fps / scene.render.fps_base != 60:
        raise ValueError('Boris taunt requires the established 60 FPS scene')
    source_hash = hashlib.sha256(current.read_bytes()).hexdigest()
    before = snapshot()
    args.evidence_dir.mkdir(parents=True, exist_ok=True)
    (args.evidence_dir / 'source-before.json').write_text(json.dumps(before, indent=2) + '\n')
    profile = load_profile()
    rig = bpy.data.objects['HumanoidRig']
    saved_action, saved_slot = rig.animation_data.action, rig.animation_data.action_slot
    saved_frame = (scene.frame_current, scene.frame_subframe)
    saved_basis = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
    rest = rig.data.bones['pelvis'].matrix_local

    def sample(clip, frame):
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
        rig.animation_data.action = clip
        rig.animation_data.action_slot = clip.slots[0]
        whole = math.floor(frame)
        scene.frame_set(whole, subframe=frame - whole)
        bpy.context.view_layer.update()
        return {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}

    try:
        # Capture the installed pose per frame before touching any channel.
        installed = {frame: sample(action, frame) for frame in range(END_FRAME + 1)}
        # Remove the pelvis rotation and location channels; per-frame keys are
        # rewritten with the yaw applied. The yaw composition also rotates the
        # basis translation, and retimed keys sit at fractional frames, so
        # in-place key updates would leave the old curve segments live.
        removed = 0
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in [c for c in bag.fcurves
                                  if c.data_path in (PELVIS_ROTATION, PELVIS_LOCATION)]:
                        bag.fcurves.remove(curve)
                        removed += 1
        if removed != 6:
            raise ValueError(f'Expected six pelvis transform channels, found {removed}')
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        bone = rig.pose.bones['pelvis']
        previous = None
        for frame in range(END_FRAME + 1):
            turned = yaw_pose(installed[frame], rig, yaw_envelope(frame))
            basis = turned['pelvis']
            bone.matrix_basis = basis
            rotation = (basis.to_euler('XYZ', previous)
                        if previous is not None else basis.to_euler('XYZ'))
            previous = rotation.copy()
            bone.rotation_euler = rotation
            bone.keyframe_insert('rotation_euler', frame=frame, group='pelvis')
            bone.keyframe_insert('location', frame=frame, group='pelvis')
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for key in curve.keyframe_points:
                            key.interpolation = 'LINEAR'
        markers = {m.name: m for m in action.pose_markers}
        markers['VOICE_START'].frame = FINAL_MARKERS['VOICE_START']
        markers['VOICE_END'].frame = FINAL_MARKERS['VOICE_END']
        if {m.name: m.frame for m in action.pose_markers} != FINAL_MARKERS:
            raise ValueError('Revised markers do not match the final schedule')
        action['boris_taunt_timing'] = ('60 FPS; voice start 28, end 119; original 1.50 s cut '
                                        'at natural speed (ending at tick 118.24).')
        action['boris_taunt_turn'] = (f'Pelvis yaw {math.degrees(TURN_RADIANS):g} degrees: '
                                      f'up {YAW_UP_START}-{YAW_UP_END}, hold to {YAW_DOWN_START}, '
                                      f'down {YAW_DOWN_START}-{YAW_DOWN_END}; idle joins intact.')

        # Re-sample the saved curves: every frame must reproduce the intended
        # yaw composition exactly, and no other bone may drift.
        max_yaw_error = max_other_error = 0.0
        for frame in range(END_FRAME + 1):
            revised = sample(action, frame)
            expected = yaw_pose(installed[frame], rig, yaw_envelope(frame))
            yaw_error = max(abs(revised['pelvis'][r][c] - expected['pelvis'][r][c])
                            for r in range(4) for c in range(4))
            max_yaw_error = max(max_yaw_error, yaw_error)
            for name in revised:
                if name == 'pelvis':
                    continue
                other = max(abs(revised[name][r][c] - installed[frame][name][r][c])
                            for r in range(4) for c in range(4))
                max_other_error = max(max_other_error, other)
        if max_yaw_error > 1e-5 or max_other_error > 1e-6:
            raise ValueError(f'Revision drifted: yaw {max_yaw_error}, other {max_other_error}')
        binary, report = export_action(profile, rig, action, loop=False)
    finally:
        rig.animation_data.action = saved_action
        if saved_action is not None:
            rig.animation_data.action_slot = saved_slot
        scene.frame_set(saved_frame[0], subframe=saved_frame[1])
        for name, matrix in saved_basis.items():
            rig.pose.bones[name].matrix_basis = matrix
        bpy.context.view_layer.update()

    after = snapshot()
    revised = after['actions'].pop('BORIS_TAUNT')
    baseline = dict(before)
    baseline['actions'] = {k: v for k, v in before['actions'].items() if k != 'BORIS_TAUNT'}
    compare(baseline, after)
    if revised == before['actions']['BORIS_TAUNT']:
        raise ValueError('Revision did not change BORIS_TAUNT')
    if hashlib.sha256(current.read_bytes()).hexdigest() != source_hash:
        raise RuntimeError('Installed source changed during revision')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    result = {'source_before_sha256': source_hash,
              'candidate_sha256': hashlib.sha256(args.output.read_bytes()).hexdigest(),
              'markers': FINAL_MARKERS, 'turn_degrees': math.degrees(TURN_RADIANS),
              'yaw_envelope': {'up': [YAW_UP_START, YAW_UP_END],
                               'hold_end': YAW_DOWN_START,
                               'down': [YAW_DOWN_START, YAW_DOWN_END]},
              'max_yaw_composition_error': max_yaw_error,
              'max_other_bone_drift': max_other_error,
              'export': report}
    (args.evidence_dir / 'revision-report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
