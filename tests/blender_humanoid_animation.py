"""Run with Blender --background --factory-startup --python this_file.

Exercises real Blender evaluation, coordinate conversion, initial-state
isolation, and rejection of edits outside the rigid skeleton contract.
"""

from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.humanoid.animation import decode_tracks
from scripts.humanoid.export_animation import export_action
from scripts.humanoid.profile import load_profile
from scripts.humanoid.rig import create_rig


def rejected(callback, text):
    try:
        callback()
    except ValueError as error:
        assert text in str(error), str(error)
    else:
        raise AssertionError(f"Expected rejection containing {text!r}")


def main():
    profile = load_profile()
    rig = create_rig(profile)
    scene = bpy.context.scene
    scene.render.fps = 60
    scene.render.fps_base = 1
    animated = [rig.pose.bones[name] for name in ("upper_arm.L", "forearm.L", "pelvis")]
    for frame in (1, 11):
        for bone in animated:
            bone.rotation_euler = (0, 0, 0)
            bone.location = (0, 0, 0)
            bone.keyframe_insert("rotation_euler", frame=frame)
            bone.keyframe_insert("location", frame=frame)
    rig.pose.bones["upper_arm.L"].rotation_euler = (.3, .4, .5)
    rig.pose.bones["forearm.L"].rotation_euler = (0, 0, 1.2)
    rig.pose.bones["pelvis"].location = (.02, .01, -.05)
    for bone in animated:
        bone.keyframe_insert("rotation_euler", frame=6)
        bone.keyframe_insert("location", frame=6)
    action = rig.animation_data.action
    action.name = "Test"
    expected, report = export_action(profile, rig, action, loop=True)
    assert report["duration_ticks"] == 10 and report["pointer_count"] == 26
    decoded = decode_tracks(expected, 26)
    assert decoded[4].sample(5) != decoded[4].sample(0)
    assert decoded[1].sample(5)[3:6] != decoded[1].sample(0)[3:6]
    assert all(decoded[index].sample(10) == decoded[index].sample(0) for index in decoded)

    # Cropping and independent output timing evaluate the exact source pose,
    # including fractional source frames, instead of stretching packed samples.
    cropped, cropped_report = export_action(profile, rig, action, start=1, end=6, duration_ticks=2)
    cropped_tracks = decode_tracks(cropped, 26)
    midpoint, _ = export_action(profile, rig, action, start=3.5, end=4.5, duration_ticks=1)
    midpoint_tracks = decode_tracks(midpoint, 26)
    endpoint, _ = export_action(profile, rig, action, start=5, end=6)
    endpoint_tracks = decode_tracks(endpoint, 26)
    assert cropped_report['duration_ticks'] == 2 and cropped_report['samples'] == 3
    assert cropped_report['source_duration_ticks'] == 5 and cropped_report['retimed']
    for index, track in cropped_tracks.items():
        assert track.initial == decoded[index].initial
        assert track.sample(1) == midpoint_tracks[index].initial
        assert track.final == endpoint_tracks[index].final
        assert track.sample(200) == track.final, 'One-shot terminal pose must be held'
    for kwargs, message in (
            ({'start': 1, 'end': 1}, 'after source start'),
            ({'start': 6, 'end': 1}, 'after source start'),
            ({'start': 0, 'end': 11}, 'inside the authored Action'),
            ({'start': 1, 'end': 12}, 'inside the authored Action'),
            ({'start': float('nan')}, 'finite frame'),
            ({'end': True}, 'finite frame'),
            ({'start': 1, 'end': 2.5}, 'integer number')):
        rejected(lambda: export_action(profile, rig, action, **kwargs), message)
    for value in (0, -1, True, 1.5, 65536):
        rejected(lambda: export_action(profile, rig, action, duration_ticks=value), 'integer from 1')

    # Pose left behind by a different Action must not contaminate this Action.
    rig.animation_data.action = None
    rig.pose.bones["forearm.R"].rotation_euler = (1.4, .3, -.6)
    rig.pose.bones["forearm.R"].scale = (2, 2, 2)
    saved_basis = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    saved_frame = (scene.frame_current, scene.frame_subframe)
    actual, _ = export_action(profile, rig, action, loop=True)
    assert actual == expected, "Unkeyed saved pose leaked into export"
    assert rig.animation_data.action is None
    assert (scene.frame_current, scene.frame_subframe) == saved_frame
    assert all(max(abs(b.matrix_basis[r][c] - saved_basis[b.name][r][c])
                   for r in range(4) for c in range(4)) < 1e-6 for b in rig.pose.bones)
    # Export must not leave a newly created animation-data container behind.
    action.use_fake_user = True
    rig.animation_data_clear()
    isolated, _ = export_action(profile, rig, action, loop=True)
    assert isolated == expected and rig.animation_data is None
    rig.animation_data_create()

    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    rig.pose.bones["upper_arm.L"].rotation_euler = (.7, .2, .1)
    rig.pose.bones["upper_arm.L"].keyframe_insert("rotation_euler", frame=6)
    changed, _ = export_action(profile, rig, action, loop=True)
    assert changed != expected, "Editing an Action did not change exported animation"

    # A one-shot ends at its actual final pose; looping is a separate decision.
    oneshot, _ = export_action(profile, rig, action, loop=False)
    assert not decode_tracks(oneshot, 26)[4].loop
    try:
        rig.data.pose_position = "REST"
        rejected(lambda: export_action(profile, rig, action), "Pose Position")
    finally:
        rig.data.pose_position = "POSE"
    # These nodes carry the donor's body origin and item/effect attachments.
    # Their local transforms must stay fixed even when their parents animate.
    for index in profile["authoring"]["immutable_joints"]:
        bone = rig.pose.bones[profile["joints"][index]["name"]]
        bone.rotation_euler = (.1, 0, 0)
        bone.keyframe_insert("rotation_euler", frame=6)
        rejected(lambda: export_action(profile, rig, action), "immutable compatibility")
        bone.rotation_euler = (0, 0, 0)
        bone.keyframe_insert("rotation_euler", frame=6)
    rig.pose.bones["forearm.L"].location = (.1, 0, 0)
    rig.pose.bones["forearm.L"].keyframe_insert("location", frame=6)
    rejected(lambda: export_action(profile, rig, action), "fixed limb length")
    rig.pose.bones["forearm.L"].location = (0, 0, 0)
    rig.pose.bones["forearm.L"].keyframe_insert("location", frame=6)
    rig.pose.bones["forearm.L"].scale = (1, 1.1, 1)
    rig.pose.bones["forearm.L"].keyframe_insert("scale", frame=6)
    saved_action, saved_slot = rig.animation_data.action, rig.animation_data.action_slot
    saved_basis = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    saved_frame = (scene.frame_current, scene.frame_subframe)
    rejected(lambda: export_action(profile, rig, action), "scaling/stretching")
    assert rig.animation_data.action == saved_action and rig.animation_data.action_slot == saved_slot
    assert (scene.frame_current, scene.frame_subframe) == saved_frame
    assert all(max(abs(b.matrix_basis[r][c] - saved_basis[b.name][r][c])
                   for r in range(4) for c in range(4)) < 1e-6 for b in rig.pose.bones)
    print("Blender animation contract passed: evaluated multi-axis motion, pelvis translation, loops, one-shot, pose isolation, editable Action, immutable attachments, unsupported-input rejection")


if __name__ == "__main__":
    main()
