"""Independent decoder and runtime-pose simulator for emitted Gengar FigaTrees."""

from __future__ import annotations

import struct

from scripts.gengar_runtime_layout import DESCRIPTOR_OFFSET, JOINT_COUNT
from scripts.gengar_transform_contract import (
    matrix4, multiply4, unpack_rotation, unpack_scale, unpack_translation,
)


def descriptor_pose(character: bytes):
    pose, parents = [], []
    depths = []
    for joint in range(JOINT_COUNT):
        offset = DESCRIPTOR_OFFSET + joint * 44
        depth = struct.unpack_from(">I", character, offset)[0] & 0xFFF
        depths.append(depth)
        parent = None if depth == 0 else next(i for i in range(joint - 1, -1, -1)
                                              if depths[i] == depth - 1)
        parents.append(parent)
        pose.append(struct.unpack_from(">9f", character, offset + 8))
    return pose, parents


def decode_tracks(data: bytes):
    """Decode the absolute keyed tracks produced by the repository exporter."""
    offsets = [(struct.unpack_from(">I", data, j * 4)[0] & 0xFFFF) * 4
               if struct.unpack_from(">I", data, j * 4)[0] else None
               for j in range(JOINT_COUNT)]
    tracks = {}
    for joint, start in enumerate(offsets):
        if start is None:
            continue
        end = min((o for o in offsets if o is not None and o > start), default=len(data))
        cursor, samples = start, []
        while cursor + 2 <= end:
            word = struct.unpack_from(">H", data, cursor)[0]; cursor += 2
            opcode, flags, toggle = word >> 11, (word >> 1) & 0x3FF, word & 1
            if opcode == 0:
                break
            if opcode in (12, 13):
                cursor += 2
                continue
            duration = 0
            if toggle:
                duration = struct.unpack_from(">h", data, cursor)[0]; cursor += 2
            count = flags.bit_count()
            if opcode not in (2, 3, 6, 7, 8, 9, 10):
                raise ValueError(f"unsupported FigaTree opcode {opcode} at joint {joint}")
            values = struct.unpack_from(">" + "h" * count, data, cursor); cursor += count * 2
            if opcode == 10 or not samples:
                samples.append(tuple(values))
            else:
                samples.extend([tuple(values)] * max(1, duration))
        tracks[joint] = samples
    return tracks


def simulate(data: bytes, character: bytes, frame: int):
    """Return local values plus local/world matrices for one integer frame."""
    descriptors, parents = descriptor_pose(character)
    tracks = decode_tracks(data)
    local_values, local_matrices, world_matrices = [], [], []
    for joint, descriptor in enumerate(descriptors):
        values = list(descriptor)
        if joint in tracks:
            sample = tracks[joint][min(frame, len(tracks[joint]) - 1)]
            if joint == 0 and len(sample) == 9:
                values = [unpack_translation(v) for v in sample[:3]] + \
                         [unpack_rotation(v) for v in sample[3:6]] + \
                         [unpack_scale(v) for v in sample[6:9]]
            else:
                values[3:6] = [unpack_rotation(v) for v in sample[:3]]
                if len(sample) >= 6:
                    values[0:3] = [unpack_translation(v) for v in sample[3:6]]
                if len(sample) == 9:
                    values[6:9] = [unpack_scale(v) for v in sample[6:9]]
        local_values.append(tuple(values))
        local = matrix4(values[:3], values[3:6], values[6:9])
        local_matrices.append(local)
        parent = parents[joint]
        world_matrices.append(local if parent is None else multiply4(world_matrices[parent], local))
    return {"values": local_values, "local": local_matrices, "world": world_matrices,
            "parents": parents}
