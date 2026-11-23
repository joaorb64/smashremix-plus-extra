#!/usr/bin/env python3
"""Export any GengarRuntimeRig Blender action as a Smash 64 FigaTree."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Quaternion

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.gengar_runtime_layout import (  # noqa: E402
    ANIMATIONS, CHARACTER, DESCRIPTOR_OFFSET as CHARACTER_DESCRIPTOR,
    JOINT_COUNT, MODEL_ROOT_TRANSFORM, RIG_NAME, VISIBLE_CHILD_JOINTS,
)
from scripts.export_gengar_animations import ANIMATION_LOCK_JOINTS  # noqa: E402
from scripts.gengar_figatree_runtime import serialize_tracks, simulate  # noqa: E402
from scripts.gengar_transform_contract import (  # noqa: E402
    BODY_BASELINE_PACKED_TRANSLATION, pack_rotation, pack_scale, pack_translation,
    unpack_rotation, unpack_scale, unpack_translation,
)

EPSILON = 1e-5


def auxiliary_track(action: str) -> bytes | None:
    """Load declared projectile/hitbox motion outside the 32-bone model."""
    directory = ANIMATIONS.parent / "assets" / "special_attachments"
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    entry = manifest["actions"].get(action)
    if entry is None:
        return None
    data = (directory / entry["file"]).read_bytes()
    if hashlib.sha256(data).hexdigest() != entry["sha256"]:
        raise RuntimeError(f"Declared attachment track changed for {action}")
    return data


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("action")
    parser.add_argument("output", type=Path)
    parser.add_argument("--loop", action="store_true")
    parser.add_argument("--motion-flags", type=lambda value: int(value, 0), default=0)
    parser.add_argument("--root-motion-from", type=Path,
                        help="native FigaTree whose TransN track supplies gameplay movement")
    parser.add_argument("--hover-height", type=float, default=0.0,
                        help="visual body elevation in runtime units, separate from fighter movement")
    parser.add_argument("--game-fps", type=float, default=60.0)
    parser.add_argument("--game-duration", type=int,
                        help="override natural duration; extra frames hold the final pose")
    parser.add_argument("--body-baseline-packed", nargs=3, type=int,
                        default=BODY_BASELINE_PACKED_TRANSLATION, metavar=("X", "Y", "Z"))
    parser.add_argument("--plant-feet", action="store_true",
                        help="hold joints 21/27 at their first-frame runtime world transforms")
    parser.add_argument("--leg-articulation-scale", type=float, default=1.0,
                        help="scale bind-relative knee rotation while preserving planted feet")
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:])


def command(opcode: int, flags: int, toggle: int = 0) -> bytes:
    return struct.pack(">H", (opcode << 11) | (flags << 1) | toggle)


def packed_values(items: tuple[int, ...]) -> bytes:
    if any(not -32768 <= value <= 32767 for value in items):
        raise RuntimeError(f"FigaTree value exceeds signed 16-bit range: {items}")
    return struct.pack(">" + "h" * len(items), *items)


def descriptor_matrix(values) -> Matrix:
    tx, ty, tz, rx, ry, rz, sx, sy, sz = values
    return (Matrix.Translation((tx, ty, tz)) @
            Matrix.Rotation(rz, 4, "Z") @
            Matrix.Rotation(ry, 4, "Y") @
            Matrix.Rotation(rx, 4, "X") @
            Matrix.Diagonal((sx, sy, sz, 1.0)))


def runtime_bind(character: bytes):
    local, world, parents = {}, {}, {}
    for joint in range(JOINT_COUNT):
        offset = CHARACTER_DESCRIPTOR + joint * 44
        depth = struct.unpack_from(">I", character, offset)[0] & 0xFFF
        parent = None if depth == 0 else next(
            prior for prior in range(joint - 1, -1, -1)
            if (struct.unpack_from(">I", character, CHARACTER_DESCRIPTOR + prior * 44)[0] & 0xFFF)
            == depth - 1)
        parents[joint] = parent
        local[joint] = descriptor_matrix(struct.unpack_from(">9f", character, offset + 8))
        world[joint] = local[joint] if parent is None else world[parent] @ local[joint]
    return local, world, parents


def rotation_units(angles) -> tuple[int, int, int]:
    """Return the absolute runtime-local Euler rotation used by FigaTree."""
    # FigaTree rotations replace, rather than offset, descriptor rotations.
    # Therefore callers must pass the Euler decomposition of the desired local
    # matrix, not a delta from the descriptor bind matrix.
    return tuple(pack_rotation(float(angle)) for angle in angles)


def continuous_eulers(matrices, loop: bool):
    """Choose equivalent XYZ Euler branches with continuity and loop closure."""
    tau = 2.0 * math.pi

    def branches(matrix):
        base = matrix.to_euler("XYZ")
        return ((float(base.x), float(base.y), float(base.z)),
                (float(base.x) + math.pi, math.pi - float(base.y),
                 float(base.z) + math.pi))

    def near(candidate, reference):
        return tuple(value + tau * round((reference[i] - value) / tau)
                     for i, value in enumerate(candidate))

    best = None
    for seed in branches(matrices[0]):
        chosen = [seed]
        for matrix in matrices[1:]:
            options = [near(candidate, chosen[-1]) for candidate in branches(matrix)]
            chosen.append(min(options, key=lambda value: sum(
                (value[i] - chosen[-1][i]) ** 2 for i in range(3))))
        score = sum((chosen[-1][i] - chosen[0][i]) ** 2 for i in range(3)) if loop else 0.0
        score += sum(sum((chosen[n][i] - chosen[n-1][i]) ** 2 for i in range(3))
                     for n in range(1, len(chosen)))
        if best is None or score < best[0]:
            best = score, chosen

    eulers = [Euler(values, "XYZ") for values in best[1]]
    for frame, (target, angles) in enumerate(zip(matrices, eulers)):
        reconstructed = angles.to_matrix().to_quaternion()
        error = reconstructed.rotation_difference(
            target.to_3x3().normalized().to_quaternion()).angle
        if error > math.radians(0.01):
            raise RuntimeError(f"Euler reconstruction error at frame {frame}: "
                               f"{math.degrees(error):.6f} degrees")
    maximum_step = max((max(abs(float(current[i] - prior[i])) for i in range(3))
                        for prior, current in zip(eulers, eulers[1:])), default=0.0)
    if maximum_step > math.pi + 1e-6:
        raise RuntimeError(f"Euler discontinuity exceeds 180 degrees: {math.degrees(maximum_step):.3f}")
    if loop and eulers:
        loop_step = max(abs(float(eulers[-1][i] - eulers[0][i])) for i in range(3))
        if loop_step > math.pi + 1e-6:
            raise RuntimeError(f"loop Euler discontinuity exceeds 180 degrees: {math.degrees(loop_step):.3f}")
    return eulers


def authored_channels(action, bone_name: str) -> set[str]:
    prefix = f'pose.bones["{bone_name}"].'
    result = set()
    # Blender 4.4+ layered Actions moved curves into strip channel bags. Keep
    # legacy support so the exporter remains usable with older scene files.
    if hasattr(action, "fcurves"):
        curves = action.fcurves
    else:
        curves = (curve for layer in action.layers for strip in layer.strips
                  for bag in strip.channelbags for curve in bag.fcurves)
    for curve in curves:
        if not curve.data_path.startswith(prefix):
            continue
        prop = curve.data_path[len(prefix):]
        if prop == "location": result.add("translation")
        elif prop in ("rotation_euler", "rotation_quaternion", "rotation_axis_angle"):
            result.add("rotation")
        elif prop == "scale": result.add("scale")
    return result


def scaled_bind_relative_rotation(bind_local, desired_local, factor: float):
    """Scale a local rotation excursion around bind without changing T/S."""
    bind = bind_local.to_quaternion().normalized()
    desired = desired_local.to_quaternion().normalized()
    delta = bind.inverted() @ desired
    axis, angle = delta.to_axis_angle()
    rotation = bind @ Quaternion(axis, angle * factor)
    return Matrix.LocRotScale(desired_local.to_translation(), rotation,
                              desired_local.to_scale())


def solve_two_bone_leg(parent_world, hip_local, knee_local, foot_local,
                       foot_target_world, bind_foot_translation):
    """CCD-solve a rigid hip/knee chain, then preserve foot world rotation."""
    hip_local, knee_local, foot_local = (value.copy() for value in
                                         (hip_local, knee_local, foot_local))

    def chain():
        hip_world = parent_world @ hip_local
        knee_world = hip_world @ knee_local
        foot_world = knee_world @ foot_local
        return hip_world, knee_world, foot_world

    target = foot_target_world.translation
    for _ in range(64):
        hip_world, knee_world, foot_world = chain()
        for joint in ("knee", "hip"):
            pivot_world = knee_world if joint == "knee" else hip_world
            current = foot_world.translation - pivot_world.translation
            desired = target - pivot_world.translation
            if current.length_squared < EPSILON or desired.length_squared < EPSILON:
                continue
            delta = current.rotation_difference(desired)
            rotated_world = Matrix.LocRotScale(
                pivot_world.translation, delta @ pivot_world.to_quaternion(),
                pivot_world.to_scale())
            if joint == "knee":
                knee_local = hip_world.inverted_safe() @ rotated_world
            else:
                hip_local = parent_world.inverted_safe() @ rotated_world
            hip_world, knee_world, foot_world = chain()
        if (foot_world.translation - target).length <= 0.001:
            break

    hip_world, knee_world, foot_world = chain()
    # The legacy Blender idle is retargeted onto ABI-v1's different rigid leg
    # lengths. Its desired source-space target can therefore sit just outside
    # the exactly reachable sphere. Permit a small fitting residual here; the
    # exported packed-runtime matrices are validated against a one-runtime-unit
    # planted-foot gate before any file is written (under 0.4% of body height).
    if (foot_world.translation - target).length > 2.0:
        raise RuntimeError("planted foot target is unreachable by the rigid leg chain: "
                           f"error={(foot_world.translation - target).length:.5f}")

    # Rotation compensates for the solved leg, while translation remains the
    # immutable ankle-to-foot bind vector. No telescoping foot joint is used.
    solved_foot = knee_world.inverted_safe() @ foot_target_world
    foot_local = Matrix.LocRotScale(bind_foot_translation,
                                    solved_foot.to_quaternion(),
                                    solved_foot.to_scale())
    return hip_local, knee_local, foot_local


def keyed_track(samples: list[tuple[int, ...]], loop: bool) -> bytes:
    flags = {3: 0x007, 6: 0x077, 9: 0x3F7}[len(samples[0])]
    payload = bytearray(command(10, flags) + packed_values(samples[0]))
    for sample in samples[1:]:
        payload += command(2, flags, 1) + struct.pack(">H", 1)
        payload += packed_values(sample)
    if loop:
        loop_offset = -(len(payload) + 2)
        if loop_offset < -32768:
            raise RuntimeError(f"track is too large for a FigaTree loop: {len(payload)} bytes")
        payload += command(13, 0) + struct.pack(">h", loop_offset)
    payload += b"\0\0"
    while len(payload) % 4:
        payload.append(0)
    return bytes(payload)


def validate_planted_runtime(data: bytes, character: bytes, frame_count: int) -> dict[int, float]:
    """Require the encoded rigid feet to stay planted, not merely the float IK."""
    drift_by_joint = {}
    for joint in (21, 27):
        worlds = [simulate(data, character, frame)["world"][joint]
                  for frame in range(frame_count)]
        origins = [tuple(matrix[axis][3] for axis in range(3)) for matrix in worlds]
        drift = max(math.dist(origins[0], point) for point in origins)
        if drift > 1.0:
            raise RuntimeError(
                f"packed runtime foot joint {joint} drifts {drift:.6f} units (limit 1.0)")
        for matrix in worlds:
            for axis in range(3):
                initial = [worlds[0][row][axis] for row in range(3)]
                current = [matrix[row][axis] for row in range(3)]
                dot = sum(a * b for a, b in zip(initial, current))
                lengths = math.sqrt(
                    sum(value * value for value in initial)
                    * sum(value * value for value in current))
                angle = math.degrees(math.acos(max(-1.0, min(1.0, dot / lengths))))
                if angle > 0.1:
                    raise RuntimeError(
                        f"packed runtime foot joint {joint} rotates {angle:.6f} degrees "
                        "(limit 0.1)")
        drift_by_joint[joint] = drift
    return drift_by_joint


def main() -> None:
    args = parse_args()
    rig = bpy.data.objects.get(RIG_NAME)
    action = bpy.data.actions.get(args.action)
    if rig is None or action is None:
        raise RuntimeError(f"missing {RIG_NAME} or action {args.action!r}")

    joint_bones = {}
    for bone in rig.pose.bones:
        match = re.match(r"j(\d\d)_", bone.name)
        if match:
            joint_bones[int(match.group(1))] = bone
    if sorted(joint_bones) != list(range(JOINT_COUNT)):
        raise RuntimeError(f"runtime rig must contain joints 0-{JOINT_COUNT - 1}")

    # An Action contains only authored channels; pose properties that were
    # left behind by whichever Action was active when the .blend was saved are
    # not part of it.  Clear that ambient state so a one-joint diagnostic does
    # not accidentally export unrelated location tracks.
    for bone in joint_bones.values():
        bone.matrix_basis = Matrix.Identity(4)
    rig.animation_data_create()
    rig.animation_data.action = action
    scene = bpy.context.scene
    source_start, source_end = (float(value) for value in action.frame_range)
    source_fps = scene.render.fps / scene.render.fps_base
    natural_duration = round((source_end - source_start) * args.game_fps / source_fps)
    game_duration = args.game_duration if args.game_duration is not None else natural_duration
    if game_duration < natural_duration:
        raise RuntimeError(f"game duration {game_duration} truncates natural {natural_duration}-frame action")

    character = CHARACTER.read_bytes()
    bind_local, bind_world, parents = runtime_bind(character)
    rotation_matrices = {joint: [] for joint in joint_bones}
    translations = {joint: [] for joint in joint_bones}
    has_rotation = {joint: False for joint in joint_bones}
    has_translation = {joint: False for joint in joint_bones}
    has_scale = {joint: False for joint in joint_bones}
    scales = {joint: [] for joint in joint_bones}
    ownership = {joint: authored_channels(action, bone.name)
                 for joint, bone in joint_bones.items()}
    planted_world = {}

    for game_frame in range(game_duration + 1):
        source_frame = min(source_end, source_start + game_frame * source_fps / args.game_fps)
        whole = math.floor(source_frame)
        scene.frame_set(whole, subframe=source_frame - whole)
        desired_world = {}
        desired_local = {}
        for joint in sorted(joint_bones):
            bone = joint_bones[joint]
            deformation = bone.matrix @ bone.bone.matrix_local.inverted_safe()
            desired_world[joint] = deformation @ bind_world[joint]
            parent = parents[joint]
            desired_local[joint] = (desired_world[joint] if parent is None else
                                    desired_world[parent].inverted_safe() @ desired_world[joint])
        if args.plant_feet:
            # Keep the torso/pelvis motion, but allow both rigid leg segments
            # to rotate as a two-bone chain. The foot retains its bind
            # translation and a fixed world orientation; it is never slid or
            # telescoped away from the ankle to fake a planted result.
            for hip, knee, foot in ((19, 20, 21), (25, 26, 27)):
                if game_frame == 0:
                    planted_world[foot] = desired_world[foot].copy()
                desired_local[knee] = scaled_bind_relative_rotation(
                    bind_local[knee], desired_local[knee], args.leg_articulation_scale)
                parent = parents[hip]
                desired_local[hip], desired_local[knee], desired_local[foot] = solve_two_bone_leg(
                    desired_world[parent], desired_local[hip], desired_local[knee],
                    bind_local[foot], planted_world[foot], bind_local[foot].translation)
                desired_world[hip] = desired_world[parent] @ desired_local[hip]
                desired_world[knee] = desired_world[hip] @ desired_local[knee]
                desired_world[foot] = desired_world[knee] @ desired_local[foot]
        for joint in sorted(joint_bones):
            bone = joint_bones[joint]
            rotation_matrices[joint].append(desired_local[joint].copy())
            # Authored channels need a track even when a particular sample is
            # numerically equal to bind. Unanimated visible children remain
            # omitted so the runtime applies their descriptor bind transforms.
            has_rotation[joint] = ("rotation" in ownership[joint] or
                                   (args.plant_feet and joint in (20, 21, 26, 27)))
            desired_translation = tuple(float(v) for v in desired_local[joint].translation)
            if joint == 1:
                translation = tuple(args.body_baseline_packed[i] + pack_translation(
                    desired_translation[i] - float(bind_local[1].translation[i]) +
                    (args.hover_height if i == 1 else 0)) for i in range(3))
            else:
                # FigaTree translation channels replace descriptor translation.
                translation = tuple(pack_translation(v) for v in desired_translation)
            translations[joint].append(translation)
            # Detect authored translation channels from the pose basis. Parent
            # motion can introduce tiny decomposition noise into child local
            # matrices even when the child has no location keys.
            has_translation[joint] = ("translation" in ownership[joint] or
                                      (joint == 1 and args.hover_height != 0))
            has_scale[joint] = "scale" in ownership[joint]
            scales[joint].append(tuple(pack_scale(float(v)) for v in desired_local[joint].to_scale()))

    rotations = {}
    for joint, matrices in rotation_matrices.items():
        eulers = continuous_eulers(matrices, args.loop)
        rotations[joint] = [rotation_units(angles) for angles in eulers]

    if args.plant_feet:
        # Refine the IK in packed runtime space. Quantizing six upstream Euler
        # channels independently can otherwise move a long two-segment chain
        # by visible amounts even though the floating-point solve is exact.
        runtime_targets = {}

        def packed_local(joint, frame, rotation=None):
            rotation = rotations[joint][frame] if rotation is None else rotation
            location = (tuple(unpack_translation(v) for v in translations[joint][frame])
                        if has_translation[joint] else tuple(bind_local[joint].translation))
            scale = (tuple(unpack_scale(v) for v in scales[joint][frame])
                     if has_scale[joint] else tuple(bind_local[joint].to_scale()))
            return descriptor_matrix(location + tuple(unpack_rotation(v) for v in rotation) + scale)

        for frame in range(game_duration + 1):
            runtime_world = {}
            root = MODEL_ROOT_TRANSFORM
            runtime_world[0] = descriptor_matrix(
                tuple(unpack_translation(v) for v in root[:3]) +
                tuple(unpack_rotation(v) for v in root[3:6]) +
                tuple(unpack_scale(v) for v in root[6:9]))
            for joint in range(1, JOINT_COUNT):
                parent_world = runtime_world[parents[joint]]
                if joint in (19, 25):
                    knee, foot = (20, 21) if joint == 19 else (26, 27)

                    def chain(candidate_hip, candidate_knee):
                        hip_world = parent_world @ packed_local(joint, frame, candidate_hip)
                        knee_world = hip_world @ packed_local(knee, frame, candidate_knee)
                        foot_world = knee_world @ packed_local(foot, frame)
                        return hip_world, knee_world, foot_world

                    hip_rotation = list(rotations[joint][frame])
                    knee_rotation = list(rotations[knee][frame])
                    if frame == 0:
                        hip_world, knee_world, foot_world = chain(hip_rotation, knee_rotation)
                        runtime_targets[foot] = (foot_world.translation.copy(),
                                                 foot_world.to_quaternion().normalized())
                    else:
                        target_position = runtime_targets[foot][0]

                        def error():
                            return (chain(hip_rotation, knee_rotation)[2].translation -
                                    target_position).length_squared

                        # Discrete coordinate descent directly chooses the
                        # signed 16-bit angle values consumed by the game.
                        for step in (8, 4, 2, 1):
                            changed = True
                            while changed:
                                changed = False
                                baseline = error()
                                for values in (hip_rotation, knee_rotation):
                                    for axis in range(3):
                                        original = values[axis]
                                        best_value, best_error = original, baseline
                                        for candidate in (original - step, original + step):
                                            values[axis] = candidate
                                            candidate_error = error()
                                            if candidate_error < best_error:
                                                best_value, best_error = candidate, candidate_error
                                        values[axis] = best_value
                                        if best_error + 1e-12 < baseline:
                                            baseline, changed = best_error, True
                        rotations[joint][frame] = tuple(hip_rotation)
                        rotations[knee][frame] = tuple(knee_rotation)
                        hip_world, knee_world, foot_world = chain(hip_rotation, knee_rotation)

                    # Counter-rotate the rigid foot against the final packed
                    # parent chain. Its bind translation remains unchanged.
                    target_rotation = runtime_targets[foot][1]
                    desired_world = Matrix.LocRotScale(foot_world.translation,
                                                       target_rotation, foot_world.to_scale())
                    local_foot = knee_world.inverted_safe() @ desired_world
                    current = rotations[foot][frame]
                    angles = local_foot.to_euler("XYZ")
                    packed = [pack_rotation(float(value)) for value in angles]
                    period = round(math.tau * 512)
                    rotations[foot][frame] = tuple(value + period * round((current[i] - value) / period)
                                                    for i, value in enumerate(packed))
                    runtime_world[joint] = hip_world
                else:
                    runtime_world[joint] = parent_world @ packed_local(joint, frame)

    tracks = {0: keyed_track([MODEL_ROOT_TRANSFORM] * (game_duration + 1), args.loop)}
    exported = []
    for joint in range(1, JOINT_COUNT):
        if not has_rotation[joint] and not has_translation[joint] and not has_scale[joint]:
            continue
        samples = rotations[joint]
        if has_translation[joint]:
            samples = [rotation + translation for rotation, translation
                       in zip(rotations[joint], translations[joint])]
        if has_scale[joint]:
            if not has_translation[joint]:
                # The packed layout is positional, so scale tracks also carry
                # absolute translation.
                samples = [rotation + translation for rotation, translation
                           in zip(rotations[joint], translations[joint])]
            samples = [sample + scale for sample, scale in zip(samples, scales[joint])]
        tracks[joint] = keyed_track(samples, args.loop)
        exported.append((joint, joint_bones[joint].name, has_translation[joint]))

    # Bit 0 on authored special actions releases Mewtwo's cached limb roots.
    # Explicitly reset released roots and visible descendants not keyed by the
    # action, so a previous donor animation cannot leave them in another pose.
    reset_joints = sorted(set(ANIMATION_LOCK_JOINTS + VISIBLE_CHILD_JOINTS) - tracks.keys())
    for joint in reset_joints:
        neutral = rotation_units(bind_local[joint].to_euler("XYZ"))
        tracks[joint] = keyed_track([neutral] * (game_duration + 1), args.loop)

    structural = {}
    if args.root_motion_from:
        from scripts.gengar_action_contract import directory
        source_data = args.root_motion_from.read_bytes()
        pointers, _ = directory(source_data)
        start = pointers[0]
        if start is None:
            raise RuntimeError("source has no TransN track")
        end = min((offset for offset in pointers if offset is not None and offset > start),
                  default=len(source_data))
        structural[1] = source_data[start:end]
    output_bytes = serialize_tracks(tracks, auxiliary_track=auxiliary_track(args.action),
                                    motion_flags=args.motion_flags, structural_tracks=structural)
    planted_drift = (validate_planted_runtime(output_bytes, character, game_duration + 1)
                     if args.plant_feet else {})
    destination = args.output.resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(output_bytes)
    print(f"action={args.action} source={source_start:g}-{source_end:g} @ {source_fps:g} fps")
    print(f"game_duration={game_duration} @ {args.game_fps:g} fps loop={args.loop}")
    print("tracks=" + ", ".join(
        f"{joint}:{name}{'+translation' if translated else ''}"
        for joint, name, translated in exported))
    print("bind_reset_tracks=" + ",".join(map(str, reset_joints)))
    if planted_drift:
        print("packed_foot_drift=" + ", ".join(
            f"joint{joint}:{drift:.6f}" for joint, drift in planted_drift.items()))
    print(f"wrote {destination} ({len(output_bytes)} bytes)")


if __name__ == "__main__":
    main()
