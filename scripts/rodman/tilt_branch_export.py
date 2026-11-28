"""Rodman tilt-local equivalent-Euler branch convention, saved in new Actions.

Static copy of the existing validated exporter with one matrix.to_euler
compatibility-reference choice. No channel/native BIN value is substituted.
Actions without this property delegate to the unchanged original exporter.
"""
import hashlib
import json
import math
from pathlib import Path
import bpy
from mathutils import Euler, Matrix
from scripts.blitz_humanoid import export_animation as BASE
from scripts.blitz_humanoid.animation import decode_tracks, encode_track, pack_pose, serialize_tracks, unpack_pose
from scripts.blitz_humanoid.rig import local_matrix, runtime_world_matrices
from scripts.rodman.tilt_data import TILTS

ORIGINAL_EXPORT = BASE.export_action
validate_rig = BASE.validate_rig
BASE_SHA256 = "eca86997679177222040b94a2d27fd5ca235a4965602ecb5742288a2e152012a"
PROPERTY = "rodman_native_XYZ_branch_hints_v1"
SCHEMA = "rodman-native-local-XYZ-compatibility-references-v1"
REFERENCE_SOURCE = "2d1ae035cbe57ad545f64f1f97edd774df84f611163f98b7fe12def4f0dc32b0"
DOMAIN = ("upper_arm.R", "forearm.R")


def read_hints(action):
    value = json.loads(action[PROPERTY])
    if value.get("schema") != SCHEMA or value.get("source_reference_sha256") != REFERENCE_SOURCE:
        raise ValueError("Declared immutable V1 source branch reference required")
    slot = value.get("slot")
    if slot not in ("FTILT_HIGH", "UP_TILT") or action.name != TILTS[slot]["action"] or value.get("duration") != TILTS[slot]["duration"] or value.get("joint_domain") != list(DOMAIN):
        raise ValueError("Branch convention belongs only to new HIGH/UP right upper/forearm takes")
    vectors = value.get("integer_XYZ_compatibility", {})
    if set(vectors) != set(DOMAIN):
        raise ValueError("Exact declared branch-reference joint domain required")
    for rows in vectors.values():
        if len(rows) != value["duration"] + 1 or any(len(v) != 3 or any(type(x) not in (int,float) or not math.isfinite(x) for x in v) for v in rows):
            raise ValueError("Finite XYZ compatibility reference for every integer source pose required")
    return value


def export_action(profile, rig, action, *, loop=False, start=None, end=None, duration_ticks=None):
    if hashlib.sha256(Path(BASE.__file__).read_bytes()).hexdigest() != BASE_SHA256:
        raise ValueError("Underlying validated exporter changed")
    if PROPERTY not in action:
        return ORIGINAL_EXPORT(profile, rig, action, loop=loop, start=start, end=end, duration_ticks=duration_ticks)
    binary, report = _hinted_export_action(profile, rig, action, loop=loop, start=start, end=end, duration_ticks=duration_ticks)
    report["source_saved_XYZ_branch_convention"] = SCHEMA
    report["source_saved_XYZ_branch_references_sha256"] = hashlib.sha256(action[PROPERTY].encode()).hexdigest()
    report["evaluated_source_matrices_only_no_native_channel_override"] = True
    return binary, report


def _hinted_export_action(profile, rig, action, *, loop=False, start=None, end=None, duration_ticks=None):
    """Return (native bytes, compact parity report), without writing the .blend.

    N game intervals include N+1 sampled poses. Evaluated transforms are baked
    at 60 Hz. The engine linearly interpolates these samples at fractional ticks.
    An explicit duration resamples the selected source range over N intervals;
    it changes visual timing only, never native state speed or game physics.
    Gameplay position/facing (TopN) is outside this model-local armature.
    """
    hints = read_hints(action)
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
    if (source_start, source_end, duration, source_fps) != (0., float(hints["duration"]), hints["duration"], 60.) or loop or duration_ticks is not None:
        raise ValueError("Rodman branch hints require the saved finite full 60Hz source range")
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
                # Saved references choose an equivalent XYZ representation only.
                # Every exported value still comes from the evaluated source matrix.
                compatible = Euler(hints["integer_XYZ_compatibility"][name][tick], "XYZ") if name in hints["joint_domain"] else previous
                angles = local.to_euler("XYZ") if compatible is None else local.to_euler("XYZ", compatible)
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

