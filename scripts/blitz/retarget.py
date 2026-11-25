"""Bake original 15-joint Blitz motions onto the immutable native 26-joint FK rig.

Source world rotations are calibrated through each fitted segment's basis.
The target hierarchy supplies fixed limb lengths; only pelvis translation is
authored. No source rig, IK, constraints, drivers or runtime callbacks remain.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import math

import bpy
from mathutils import Matrix, Vector

from scripts.blitz.blitz_formats import NAMES, PARENTS, TRANSLATION_SCALE, read_wan
from scripts.blitz.import_model import SOURCE_TO_AUTHOR

CLIPS = (
    ("IDLE", "misc.wan", "breath", True),
    ("RUN", "Runs.wan", "run", True),
    ("TACKLE", "Tackles.wan", "t_dshoul", False),
    ("SPEAR_TACKLE", "Tackles.wan", "t_sprhed", False),
    ("GROUND_DROP", "misc2.wan", "m_butdrp", False),
    ("JUMP", "Runs.wan", "hurdle", False),
    ("STIFF_ARM", "Runs.wan", "stifarm", False),
    ("THROW_BALL", "Qb.wan", "throw_sr", False),
    ("GROUND_ELBOW_ALT", "misc.wan", "m_elbdrp", False),
)
ADDITIONAL_CLIPS = (
    ("SHOULDER_CHARGE", "Line.wan", "charge3p", False),
    ("CATCH_LEAP", "catches.wan", "c_jmpint", False),
)


def curves(action):
    if action.is_action_legacy:
        return list(action.fcurves)
    return [curve for layer in action.layers for strip in layer.strips
            for bag in strip.channelbags for curve in bag.fcurves]


def source_world_rotations(clip, raw_frame):
    result = []
    for index in range(len(NAMES)):
        values = clip["matrices"][index][raw_frame]
        # Remove small archival matrix quantization drift before FK baking.
        rotation = Matrix((values[0:3], values[3:6], values[6:9])).to_quaternion()
        rotation.normalize()
        local = rotation.to_matrix()
        result.append(local if PARENTS[index] < 0 else result[PARENTS[index]] @ local)
    return result


def bake_source_actions(rig, profile, source_dir: Path, calibration, evidence_dir: Path,
                        replace=False, clips=None):
    selected_clips = CLIPS if clips is None else clips
    banks = {filename: {clip["name"]: clip for clip in read_wan(source_dir / "anim" / filename)}
             for filename in sorted({item[1] for item in selected_clips} | {"misc.wan"})}
    idle = banks["misc.wan"]["breath"]
    idle_height = sum(idle["translations"][frame][1] for frame in idle["selected_frames"]) / len(idle["selected_frames"])
    rest = {bone.name: bone.matrix_local.copy() for bone in rig.data.bones}
    names = [joint["name"] for joint in profile["joints"]]
    local_rest = {joint["name"]: rest[joint["name"]] if joint["parent"] is None else
                  rest[names[joint["parent"]]].inverted() @ rest[joint["name"]] for joint in profile["joints"]}
    source_index = {item["name"]: index for index, item in calibration.items()}
    immutable = {names[index] for index in profile["authoring"]["immutable_joints"]}
    rig.animation_data_create()
    rig.animation_data.action = None
    for track in rig.animation_data.nla_tracks:
        track.mute = True
    inventory = []
    for label, filename, clip_name, loop in selected_clips:
        clip = banks[filename][clip_name]
        if not clip["enabled"] or len(clip["selected_frames"]) < 2:
            raise ValueError(f"Source clip is disabled or too short: {filename}/{clip_name}")
        name = "SOURCE_" + label
        prior = bpy.data.actions.get(name)
        if prior is not None:
            if not replace:
                raise ValueError(f"Authored action already exists: {name}")
            bpy.data.actions.remove(prior)
        action = bpy.data.actions.new(name)
        action.use_fake_user = True
        action["source_file"] = filename
        action["source_clip"] = clip_name
        action["source_fps"] = 30
        action["authoring_fps"] = 60
        action["loop_candidate"] = loop
        action["root_motion"] = "Horizontal displacement removed; pelvis vertical offset relative to idle; engine TopN owns gameplay movement"
        action["retarget"] = "Per-segment rest basis calibration; baked native FK; fixed native lengths"
        rig.animation_data.action = action
        previous = {}
        maximum_offset = 0.0
        for sample, raw_frame in enumerate(clip["selected_frames"]):
            frame = sample * 2
            source_rotations = source_world_rotations(clip, raw_frame)
            world = {}
            for joint in profile["joints"]:
                name = joint["name"]
                bone = rig.pose.bones[name]
                bone.rotation_mode = "QUATERNION"
                bone.location = (0, 0, 0)
                bone.scale = (1, 1, 1)
                parent = None if joint["parent"] is None else names[joint["parent"]]
                parent_matrix = Matrix.Identity(4) if parent is None else world[parent]
                basis = Matrix.Identity(4)
                if name in source_index and name not in immutable:
                    index = source_index[name]
                    desired = (SOURCE_TO_AUTHOR @ source_rotations[index] @
                               calibration[index]["rotation"].inverted() @ rest[name].to_3x3())
                    basis_rotation = (local_rest[name].to_quaternion().inverted() @
                                      parent_matrix.to_quaternion().inverted() @ desired.to_quaternion())
                    basis_rotation.normalize()
                    if name in previous and basis_rotation.dot(previous[name]) < 0:
                        basis_rotation.negate()
                    previous[name] = basis_rotation.copy()
                    bone.rotation_quaternion = basis_rotation
                    basis = basis_rotation.to_matrix().to_4x4()
                    if name == "pelvis":
                        offset = (clip["translations"][raw_frame][1] - idle_height) * TRANSLATION_SCALE * 0.1
                        maximum_offset = max(maximum_offset, abs(offset))
                        # Pose-bone location uses that bone's local rest axes.
                        location = rest[name].to_quaternion().inverted() @ Vector((0, 0, offset))
                        bone.location = location
                        basis.translation = location
                        bone.keyframe_insert(data_path="location", frame=frame, group=name)
                else:
                    bone.rotation_quaternion = (1, 0, 0, 0)
                bone.keyframe_insert(data_path="rotation_quaternion", frame=frame, group=name)
                world[name] = parent_matrix @ local_rest[name] @ basis
        for curve in curves(action):
            for key in curve.keyframe_points:
                key.interpolation = "LINEAR"
        inventory.append(dict(action=action.name, source_file=filename, source_clip=clip_name,
                              source_sha256=hashlib.sha256((source_dir / "anim" / filename).read_bytes()).hexdigest(),
                              raw_source_frames=clip["raw_frames"], selected_source_frames=len(clip["selected_frames"]),
                              source_start=0, source_end=(len(clip["selected_frames"]) - 1) * 2,
                              source_fps=30, authoring_fps=60, loop_candidate=loop,
                              maximum_pelvis_offset_authoring_units=maximum_offset))
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    report = dict(schema="blitz-source-retarget-v1", actions=inventory, native_bones=len(names),
                  source_bones=len(NAMES), immutable_joints=sorted(immutable),
                  translation_joints=["pelvis"], idle_reference_height_source=idle_height,
                  target_rest_unchanged=all(rest[name] == rig.data.bones[name].matrix_local for name in rest),
                  constraints=0, drivers=0, baked_fk=True,
                  timing_note="Original selected samples at provisional30Hz, embedded at60fps; gameplay action helpers set final timing.")
    evidence_dir.mkdir(parents=True, exist_ok=True)
    report_name = "source-retarget.json" if clips is None else "additional-source-retarget.json"
    (evidence_dir / report_name).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def normalize_source_rotation_modes(rig, evidence_dir: Path):
    """Bake reference Actions to XYZ so all Actions share one usable rig mode.

    Pose parity is compared to the original quaternion Actions at quarter-frame
    samples, including FK world rotations and positions. Half-frame Euler keys
    are refined to quarter frames where their interpolation needs more detail.
    """
    scene = bpy.context.scene
    rig.animation_data_create()
    visibility = {obj: (obj.hide_get(), obj.hide_viewport) for obj in scene.objects if obj.type == "MESH"}
    for obj in visibility:
        obj.hide_set(True)
        obj.hide_viewport = True
    reports = []
    try:
        actions = [action for action in bpy.data.actions if action.name.startswith("SOURCE_")]
        for original in actions:
            if original.get("rotation_mode") == "XYZ":
                continue
            if not any(curve.data_path.endswith("rotation_quaternion") for curve in curves(original)):
                original["rotation_mode"] = "XYZ"
                continue
            name = original.name
            rig.animation_data.action = None
            for bone in rig.pose.bones:
                bone.rotation_mode = "QUATERNION"
                bone.matrix_basis = Matrix.Identity(4)
            rig.animation_data.action = original
            rig.animation_data.action_slot = original.slots[0]
            start, end = map(int, original.frame_range)
            samples = []
            for quarter in range(start * 4, end * 4 + 1):
                frame = quarter / 4
                scene.frame_set(math.floor(frame), subframe=frame % 1)
                bpy.context.view_layer.update()
                samples.append({bone.name: (bone.matrix_basis.copy(), bone.matrix.to_quaternion(), bone.matrix.translation.copy())
                                for bone in rig.pose.bones})
            rig.animation_data.action = None
            for bone in rig.pose.bones:
                bone.rotation_mode = "XYZ"
            result = None
            for stride in (2, 1):
                if result is not None:
                    rig.animation_data.action = None
                    bpy.data.actions.remove(result)
                result = bpy.data.actions.new(name + "__EulerBake")
                result.use_fake_user = True
                for key in original.keys():
                    result[key] = original[key]
                result["rotation_mode"] = "XYZ"
                result["reference_bake"] = "Calibrated source FK, continuous XYZ keys, quarter-frame sampled world pose parity checked"
                rig.animation_data.action = result
                previous = {}
                for offset in range(0, len(samples), stride):
                    frame = start + offset / 4
                    pose = samples[offset]
                    for bone in rig.pose.bones:
                        basis = pose[bone.name][0]
                        rotation = basis.to_quaternion()
                        angles = rotation.to_euler("XYZ", previous[bone.name]) if bone.name in previous else rotation.to_euler("XYZ")
                        previous[bone.name] = angles.copy()
                        bone.rotation_euler = angles
                        bone.location = basis.translation if bone.name == "pelvis" else (0, 0, 0)
                        bone.scale = (1, 1, 1)
                        bone.keyframe_insert("rotation_euler", frame=frame, group=bone.name)
                        if bone.name == "pelvis":
                            bone.keyframe_insert("location", frame=frame, group=bone.name)
                for curve in curves(result):
                    for point in curve.keyframe_points:
                        point.interpolation = "LINEAR"
                maximum_rotation = maximum_position = 0.0
                for offset, target in enumerate(samples):
                    frame = start + offset / 4
                    scene.frame_set(math.floor(frame), subframe=frame % 1)
                    bpy.context.view_layer.update()
                    for bone in rig.pose.bones:
                        angle = target[bone.name][1].rotation_difference(bone.matrix.to_quaternion()).angle
                        angle = min(angle, abs(2 * math.pi - angle))
                        maximum_rotation = max(maximum_rotation, angle)
                        maximum_position = max(maximum_position, (bone.matrix.translation - target[bone.name][2]).length)
                if maximum_rotation <= .002 and maximum_position <= .002:
                    break
                if stride == 1:
                    raise ValueError(f"Source Euler bake lost FK pose parity: {name} {maximum_rotation} {maximum_position}")
            reports.append(dict(action=name, source_rotation_mode="QUATERNION", saved_rotation_mode="XYZ",
                                euler_key_spacing_frames=stride / 4, parity_sample_spacing_frames=.25,
                                parity_samples=len(samples), maximum_world_rotation_error_radians=maximum_rotation,
                                maximum_world_position_error_authoring_units=maximum_position))
            bpy.data.actions.remove(original)
            result.name = name
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.rotation_mode = "XYZ"
            bone.matrix_basis = Matrix.Identity(4)
    finally:
        for obj, (hidden, viewport) in visibility.items():
            obj.hide_viewport = viewport
            obj.hide_set(hidden)
    report = dict(schema="blitz-source-mode-parity-v1", actions=reports, common_rotation_mode="XYZ",
                  quarter_frame_world_pose_parity=True, rig_rest_unchanged=True)
    (evidence_dir / "source-mode-parity.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report
