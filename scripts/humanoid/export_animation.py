"""Export one Blender Action into the verified Humanoid FigaTree format.

Run with Blender --background humanoid.blend --python this_file -- --help.
The source .blend is never saved or modified by this command.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

import bpy
from mathutils import Euler, Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.humanoid.animation import (  # noqa: E402
    decode_tracks, encode_track, pack_pose, serialize_tracks, unpack_pose,
)
from scripts.humanoid.profile import PROFILE_PATH, load_profile  # noqa: E402
from scripts.humanoid.rig import (  # noqa: E402
    RIG_NAME, expected_bone_matrices, local_matrix, runtime_world_matrices,
)


def _curves(action):
    if action.is_action_legacy:
        return list(action.fcurves)
    return [curve for layer in action.layers for strip in layer.strips
            for bag in strip.channelbags for curve in bag.fcurves]


def validate_rig(profile, rig, action):
    if rig is None or rig.type != "ARMATURE":
        raise ValueError("The named object must be the Humanoid armature")
    if rig.data.pose_position != "POSE":
        raise ValueError("Set the armature to Pose Position before exporting animation; Rest Position disables Action evaluation")
    if any(abs(rig.matrix_world[row][col] - (row == col)) > 1e-6
           for row in range(4) for col in range(4)):
        raise ValueError("Apply armature object transforms; animate bones inside the rig")
    names = [joint["name"] for joint in profile["joints"]]
    if set(rig.data.bones.keys()) != set(names):
        raise ValueError("Armature bones differ from the skeleton profile")
    expected = expected_bone_matrices(profile)
    for joint in profile["joints"]:
        index, name = joint["index"], joint["name"]
        bone = rig.data.bones[name]
        parent_name = None if joint["parent"] is None else names[joint["parent"]]
        if (bone.parent.name if bone.parent else None) != parent_name:
            raise ValueError(f"{name}: hierarchy differs from the skeleton profile")
        target = expected[name] if isinstance(expected, dict) else expected[index]
        if max(abs(bone.matrix_local[r][c] - target[r][c]) for r in range(4) for c in range(4)) > 2e-5:
            raise ValueError(f"{name}: rest transform differs from the skeleton profile")
        if any(not constraint.mute for constraint in rig.pose.bones[name].constraints):
            raise ValueError(f"{name}: bake constraints to bone keyframes and remove them before export")
    if rig.constraints:
        raise ValueError("Armature object constraints are unsupported; bake them into the rig")
    data = rig.animation_data
    if data and (data.drivers or any(not track.mute for track in data.nla_tracks)):
        raise ValueError("Bake drivers/NLA into a single Action and remove or mute them before export")
    if rig.data.animation_data is not None:
        raise ValueError("Animation on armature data is unsupported; animate pose bones")
    if len(action.slots) != 1:
        raise ValueError("Export requires an Action with one armature slot")
    pattern = re.compile(r'^pose\.bones\["([^"\\]+)"\]\.(location|rotation_euler|rotation_quaternion|rotation_axis_angle|scale)$')
    curves = _curves(action)
    if not curves:
        raise ValueError("Action has no bone keyframes")
    for curve in curves:
        match = pattern.fullmatch(curve.data_path)
        if match is None or match[1] not in names:
            raise ValueError(f"Unsupported Action channel: {curve.data_path}")
        prop, mode = match[2], rig.pose.bones[match[1]].rotation_mode
        if (prop == "rotation_quaternion" and mode != "QUATERNION" or
                prop == "rotation_axis_angle" and mode != "AXIS_ANGLE" or
                prop == "rotation_euler" and mode in ("QUATERNION", "AXIS_ANGLE")):
            raise ValueError(f"{match[1]}: Action rotation channels disagree with the bone's rotation mode")


def export_action(profile, rig, action, *, loop=False, start=None, end=None, duration_ticks=None):
    """Return (native bytes, compact parity report), without writing the .blend.

    N game intervals include N+1 sampled poses. Evaluated transforms are baked
    at 60 Hz. The engine linearly interpolates these samples at fractional ticks.
    An explicit duration resamples the selected source range over N intervals;
    it changes visual timing only, never native state speed or game physics.
    Gameplay position/facing (TopN) is outside this model-local armature.
    """
    validate_rig(profile, rig, action)
    scene = bpy.context.scene
    source_fps = scene.render.fps / scene.render.fps_base
    if not math.isfinite(source_fps) or source_fps <= 0:
        raise ValueError("Source FPS must be finite and positive")
    for label, value in (("start", start), ("end", end)):
        if value is not None and (type(value) not in (int, float) or not math.isfinite(value)):
            raise ValueError(f"Source {label} must be a finite frame")
    source_start = float(action.frame_range[0] if start is None else start)
    source_end = float(action.frame_range[1] if end is None else end)
    if (not math.isfinite(source_start) or not math.isfinite(source_end)
            or source_end <= source_start):
        raise ValueError("Source end must be after source start")
    if source_start < action.frame_range[0] or source_end > action.frame_range[1]:
        raise ValueError("Source range must lie inside the authored Action")
    exact_duration = (source_end - source_start) * 60.0 / source_fps
    if not math.isfinite(exact_duration):
        raise ValueError("Action duration must be finite")
    if duration_ticks is None:
        duration = round(exact_duration)
        if duration < 1 or abs(duration - exact_duration) > 1e-5:
            raise ValueError("Action frame interval must map to a positive integer number of 60 Hz game ticks")
    else:
        if type(duration_ticks) is not int or not 1 <= duration_ticks <= 65535:
            raise ValueError("duration_ticks must be an integer from 1 to 65535")
        duration = duration_ticks
    joints = profile["joints"]
    bind_world = runtime_world_matrices(profile)
    to_runtime = Matrix(profile["authoring_to_runtime"]).to_4x4()
    to_authoring = to_runtime.inverted()
    rest_inverse = [rig.data.bones[joint["name"]].matrix_local.inverted() for joint in joints]
    translation_joints = set(profile["authoring"]["translation_joints"])
    immutable_joints = set(profile["authoring"]["immutable_joints"])
    had_animation_data = rig.animation_data is not None
    prior_action = rig.animation_data.action if rig.animation_data else None
    prior_slot = rig.animation_data.action_slot if rig.animation_data else None
    prior_frame, prior_subframe = scene.frame_current, scene.frame_subframe
    prior_basis = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
    samples = [[] for _ in joints]
    desired_locals = []
    previous_eulers = [None] * len(joints)
    try:
        rig.animation_data_create()
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        for tick in range(duration + 1):
            # Preserve legacy sampling exactly unless retiming was requested.
            frame = (source_start + (source_end - source_start) * tick / duration
                     if duration_ticks is not None else source_start + tick * source_fps / 60.0)
            whole = math.floor(frame)
            scene.frame_set(whole, subframe=frame - whole)
            depsgraph = bpy.context.evaluated_depsgraph_get()
            evaluated = rig.evaluated_get(depsgraph)
            world = []
            local_sample = []
            for joint in joints:
                index, name = joint["index"], joint["name"]
                pose = evaluated.pose.bones[name].matrix
                deform = pose @ rest_inverse[index]
                target_world = to_runtime @ deform @ to_authoring @ bind_world[index]
                world.append(target_world)
                parent = joint["parent"]
                local = target_world if parent is None else world[parent].inverted() @ target_world
                translation, quaternion, scale = local.decompose()
                bind = joint["bind_local"]
                if index in immutable_joints:
                    rest = local_matrix(bind)
                    if (max(abs(local[r][c] - rest[r][c]) for r in range(3) for c in range(3)) > 2e-5
                            or max(abs(local[r][3] - rest[r][3]) for r in range(3)) > 0.002):
                        raise ValueError(f"{name}, tick {tick}: immutable compatibility joint changed")
                if max(abs(scale[i] - bind["scale"][i]) for i in range(3)) > 2e-5:
                    raise ValueError(f"{name}, tick {tick}: bone scaling/stretching is unsupported")
                reconstructed = Matrix.LocRotScale(translation, quaternion, scale)
                if max(abs(reconstructed[r][c] - local[r][c]) for r in range(4) for c in range(4)) > 2e-4:
                    raise ValueError(f"{name}, tick {tick}: transform contains unsupported shear")
                if index not in translation_joints and max(
                        abs(translation[i] - bind["translation"][i]) for i in range(3)) > 0.002:
                    raise ValueError(f"{name}, tick {tick}: translation would change a fixed limb length; animate a body translation bone")
                previous = previous_eulers[index]
                angles = local.to_euler("XYZ") if previous is None else local.to_euler("XYZ", previous)
                if previous is not None and max(abs(a - b) for a, b in zip(angles, previous)) > math.pi + 1e-5:
                    raise ValueError(f"{name}, tick {tick}: Euler change exceeds 180 degrees in one game tick")
                previous_eulers[index] = angles.copy()
                samples[index].append(pack_pose((*angles, *translation, *scale)))
                local_sample.append(local)
            desired_locals.append(local_sample)
    finally:
        rig.animation_data.action = None
        rig.animation_data.action = prior_action
        if prior_action is not None and prior_slot is not None:
            rig.animation_data.action_slot = prior_slot
        scene.frame_set(prior_frame, subframe=prior_subframe)
        for name, matrix in prior_basis.items():
            rig.pose.bones[name].matrix_basis = matrix
        if not had_animation_data:
            rig.animation_data_clear()

    tracks = {}
    for joint, poses in zip(joints, samples):
        try:
            tracks[joint["index"]] = encode_track(poses, loop=loop)
        except ValueError as error:
            raise ValueError(f"{joint['name']}: {error}") from error
    binary = serialize_tracks(tracks, len(joints))
    decoded = decode_tracks(binary, len(joints))
    maximum_angle = maximum_position = 0.0
    for tick, targets in enumerate(desired_locals):
        for index, target in enumerate(targets):
            values = unpack_pose(decoded[index].sample(tick))
            decoded_rotation = Euler(values[:3], "XYZ").to_quaternion()
            error_angle = target.to_quaternion().rotation_difference(decoded_rotation).angle
            # Equivalent quaternions can produce a 2*pi angle.
            error_angle = min(error_angle, abs(2 * math.pi - error_angle))
            error_position = max(abs(target.translation[i] - values[i + 3]) for i in range(3))
            maximum_angle = max(maximum_angle, error_angle)
            maximum_position = max(maximum_position, error_position)
            if error_angle > 0.004 or error_position > 0.1251:
                raise ValueError(f"{joints[index]['name']}, tick {tick}: decoded pose exceeds format quantization bounds")
    report = {
        "action": action.name, "source_start": source_start, "source_end": source_end,
        "source_fps": source_fps, "game_fps": 60, "duration_ticks": duration,
        "source_duration_ticks": exact_duration, "retimed": duration_ticks is not None,
        "samples": duration + 1, "loop": loop, "pointer_count": len(joints),
        "bytes": len(binary), "sha256": hashlib.sha256(binary).hexdigest(),
        "maximum_local_rotation_error_radians": maximum_angle,
        "maximum_local_translation_error_runtime_units": maximum_position,
    }
    return binary, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, default=PROFILE_PATH)
    parser.add_argument("--rig", default=RIG_NAME)
    parser.add_argument("--action", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--loop", action="store_true")
    parser.add_argument("--start", type=float)
    parser.add_argument("--end", type=float)
    parser.add_argument("--duration-ticks", type=int)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    profile = load_profile(args.profile)
    rig, action = bpy.data.objects.get(args.rig), bpy.data.actions.get(args.action)
    if action is None:
        raise ValueError(f"Action {args.action!r} does not exist in this Blender file")
    binary, report = export_action(profile, rig, action, loop=args.loop, start=args.start, end=args.end,
                                  duration_ticks=args.duration_ticks)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(binary)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
