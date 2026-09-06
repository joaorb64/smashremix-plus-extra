#!/usr/bin/env python3
"""Bake a Blender action from GengarRuntimeRig into a Smash 64 FigaTree."""

from __future__ import annotations

import math
import struct
import sys
from pathlib import Path

import bpy


ANGLE_SCALE = 2048.0 / math.pi
GAME_DURATION = 200
JOINTS = {
    1: "j01_body",
    3: "j03_arm_r_socket",
    11: "j11_arm_l_socket",
}


def command(opcode: int, flags: int, toggle: int = 0) -> bytes:
    return struct.pack(">H", (opcode << 11) | (flags << 1) | toggle)


def values(items: tuple[int, ...]) -> bytes:
    return struct.pack(">" + "h" * len(items), *items)


def rotation_units(pose_bone) -> tuple[int, int, int]:
    if pose_bone.rotation_mode == "QUATERNION":
        angles = pose_bone.rotation_quaternion.to_euler("XYZ")
    elif pose_bone.rotation_mode == "AXIS_ANGLE":
        angles = pose_bone.matrix_basis.to_euler("XYZ")
    else:
        angles = pose_bone.rotation_euler
    return tuple(round(float(angle) * ANGLE_SCALE) for angle in angles)


def keyed_track(samples: list[tuple[int, int, int]], extra=()) -> bytes:
    flags = {0: 0x007, 3: 0x077, 6: 0x3F7}[len(extra)]
    payload = bytearray(command(10, flags) + values(samples[0] + tuple(extra)))
    for sample in samples[1:]:
        payload += command(2, flags, 1) + struct.pack(">H", 1)
        payload += values(sample + tuple(extra))
    # Opcode 13 branches relative to its signed argument field. Point it back
    # to byte zero of this track; a copied donor offset only loops the tail.
    loop_offset = -(len(payload) + 2)
    if loop_offset < -32768:
        raise RuntimeError(f"track is too large for a FigaTree loop: {len(payload)} bytes")
    payload += command(13, 0) + struct.pack(">h", loop_offset) + b"\0\0"
    while len(payload) % 4:
        payload.append(0)
    return bytes(payload)


def main() -> None:
    args = sys.argv[sys.argv.index("--") + 1 :]
    if len(args) != 2:
        raise SystemExit("expected ACTION_NAME OUTPUT_BIN")
    action_name, output_name = args
    rig = bpy.data.objects["GengarRuntimeRig"]
    action = bpy.data.actions[action_name]
    rig.animation_data_create()
    rig.animation_data.action = action

    start, end = (round(value) for value in action.frame_range)
    scene = bpy.context.scene
    samples: dict[int, list[tuple[int, int, int]]] = {joint: [] for joint in JOINTS}
    # Smash evaluates at 60 Hz while this action is authored at 30 fps. Bake
    # two game samples per Blender frame, then hold the closing pose through
    # Mewtwo/Gengar's stock 200-frame idle-cycle boundary.
    for game_frame in range(GAME_DURATION + 1):
        blender_frame = min(float(end), float(start) + game_frame / 2.0)
        whole_frame = math.floor(blender_frame)
        scene.frame_set(whole_frame, subframe=blender_frame - whole_frame)
        for joint, bone_name in JOINTS.items():
            samples[joint].append(rotation_units(rig.pose.bones[bone_name]))

    # Joint 0 establishes model height and scale. Joint 1's fixed translation
    # is Gengar's validated gameplay root placement; Blender animates its rotation.
    tracks = {
        0: keyed_track([(0, 0, 0)] * (GAME_DURATION + 1), (0, 1520, 0, 4096, 4096, 4096)),
        1: keyed_track(samples[1], (58, -372, 151)),
        3: keyed_track(samples[3]),
        11: keyed_track(samples[11]),
    }

    table_size = 32 * 4
    output = bytearray(table_size)
    cursor = table_size
    populated = sorted(tracks)
    for index, joint in enumerate(populated):
        successor = populated[index + 1] if index + 1 < len(populated) else 0xFFFF
        struct.pack_into(">I", output, joint * 4, (successor << 16) | (cursor // 4))
        output += tracks[joint]
        cursor += len(tracks[joint])

    destination = Path(output_name).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(output)
    print(f"exported {action_name} frames {start}-{end} as a {GAME_DURATION}-frame game cycle "
          f"to {destination} ({len(output)} bytes)")


if __name__ == "__main__":
    main()
