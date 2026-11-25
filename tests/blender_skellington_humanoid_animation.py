"""Run with Blender --background --factory-startup --python this_file.

Exercises real Blender evaluation, coordinate conversion, initial-state
isolation, and rejection of edits outside the rigid skeleton contract.
"""

from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.skellington_humanoid.animation import decode_tracks
from scripts.skellington_humanoid.export_animation import export_action
from scripts.skellington_humanoid.profile import load_profile
from scripts.skellington_humanoid.rig import create_rig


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

    # Pose left behind by a different Action must not contaminate this Action.
    rig.animation_data.action = None
    rig.pose.bones["forearm.R"].rotation_euler = (1.4, .3, -.6)
    rig.pose.bones["forearm.R"].scale = (2, 2, 2)
    actual, _ = export_action(profile, rig, action, loop=True)
    assert actual == expected, "Unkeyed saved pose leaked into export"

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
    rejected(lambda: export_action(profile, rig, action), "scaling/stretching")
    print("Blender animation contract passed: evaluated multi-axis motion, pelvis translation, loops, one-shot, pose isolation, editable Action, immutable attachments, unsupported-input rejection")


if __name__ == "__main__":
    main()
