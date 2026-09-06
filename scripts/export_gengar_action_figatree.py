#!/usr/bin/env python3
"""Export any GengarRuntimeRig Blender action as a Smash 64 FigaTree."""

from __future__ import annotations

import argparse
import math
import re
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.gengar_runtime_layout import (  # noqa: E402
    CHARACTER, DEFAULT_BODY_TRANSLATION, DESCRIPTOR_OFFSET as CHARACTER_DESCRIPTOR,
    JOINT_COUNT, MODEL_ROOT_TRANSFORM, RIG_NAME,
)

ANGLE_UNITS_PER_RADIAN = 512.0
EPSILON = 1e-5


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("action")
    parser.add_argument("output", type=Path)
    parser.add_argument("--loop", action="store_true")
    parser.add_argument("--game-fps", type=float, default=60.0)
    parser.add_argument("--game-duration", type=int,
                        help="override natural duration; extra frames hold the final pose")
    parser.add_argument("--body-translation", nargs=3, type=float,
                        default=DEFAULT_BODY_TRANSLATION, metavar=("X", "Y", "Z"))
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


def rotation_units(matrix) -> tuple[int, int, int]:
    # FigaTree rotations use the engine's native 512 units per radian.
    angles = matrix.to_euler("XYZ")
    return tuple(round(float(angle) * ANGLE_UNITS_PER_RADIAN) for angle in angles)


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
    body_offset = tuple(args.body_translation[index] - bind_local[1].translation[index]
                        for index in range(3))
    rotations = {joint: [] for joint in joint_bones}
    translations = {joint: [] for joint in joint_bones}
    has_rotation = {joint: False for joint in joint_bones}
    has_translation = {joint: False for joint in joint_bones}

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
        for joint in sorted(joint_bones):
            bone = joint_bones[joint]
            basis = bind_local[joint].inverted_safe() @ desired_local[joint]
            rotation = rotation_units(basis)
            rotations[joint].append(rotation)
            has_rotation[joint] |= any(value != 0 for value in rotation)
            translation = tuple(round(float(desired_local[joint].translation[index]) +
                                      (body_offset[index] if joint == 1 else 0.0))
                                for index in range(3))
            translations[joint].append(translation)
            # Detect authored translation channels from the pose basis. Parent
            # motion can introduce tiny decomposition noise into child local
            # matrices even when the child has no location keys.
            has_translation[joint] |= any(abs(float(value)) > EPSILON for value in bone.location)

    tracks = {0: keyed_track([MODEL_ROOT_TRANSFORM] * (game_duration + 1), args.loop)}
    exported = []
    for joint in range(1, JOINT_COUNT):
        if not has_rotation[joint] and not has_translation[joint]:
            continue
        samples = rotations[joint]
        if has_translation[joint]:
            samples = [rotation + translation for rotation, translation
                       in zip(rotations[joint], translations[joint])]
        tracks[joint] = keyed_track(samples, args.loop)
        exported.append((joint, joint_bones[joint].name, has_translation[joint]))

    output = bytearray(JOINT_COUNT * 4)
    cursor = len(output)
    populated = sorted(tracks)
    for index, joint in enumerate(populated):
        successor = populated[index + 1] if index + 1 < len(populated) else 0xFFFF
        struct.pack_into(">I", output, joint * 4, (successor << 16) | (cursor // 4))
        output += tracks[joint]
        cursor += len(tracks[joint])

    destination = args.output.resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(output)
    print(f"action={args.action} source={source_start:g}-{source_end:g} @ {source_fps:g} fps")
    print(f"game_duration={game_duration} @ {args.game_fps:g} fps loop={args.loop}")
    print("tracks=" + ", ".join(
        f"{joint}:{name}{'+translation' if translated else ''}"
        for joint, name, translated in exported))
    print(f"wrote {destination} ({len(output)} bytes)")


if __name__ == "__main__":
    main()
