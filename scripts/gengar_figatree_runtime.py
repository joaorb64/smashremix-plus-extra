"""Independent decoder and runtime-pose simulator for emitted Gengar FigaTrees."""

from __future__ import annotations

import struct
from functools import lru_cache

from scripts.gengar_runtime_layout import DESCRIPTOR_OFFSET, JOINT_COUNT
from scripts.gengar_transform_contract import (
    matrix4, multiply4, unpack_rotation, unpack_scale, unpack_translation,
)


# The model has 32 authored joints, but Mewtwo's special-action flags can add
# the auxiliary projectile DObj at index 0x20. The engine walks the live DObj
# tree, reading one animation pointer per node without a table-length check.
# Keep a slot for that node even when the current action does not use it.
ANIMATION_POINTER_COUNT = JOINT_COUNT + 1


def serialize_tracks(tracks: dict[int, bytes], auxiliary_track: bytes | None = None,
                     *, motion_flags: int = 0,
                     structural_tracks: dict[int, bytes] | None = None) -> bytes:
    """Build a relocatable table covering the model and its auxiliary DObj."""
    if 0 not in tracks:
        raise ValueError("FigaTree relocation chain requires a root track at slot zero")
    if any(not isinstance(joint, int) or not 0 <= joint < JOINT_COUNT for joint in tracks):
        raise ValueError("FigaTree tracks must address authored model joints")
    from scripts.gengar_action_contract import runtime_order
    order = list(runtime_order(motion_flags))
    if auxiliary_track is not None and 36 not in order:
        order.append(36)
    by_joint = {joint + 4: track for joint, track in tracks.items()}
    by_joint.update(structural_tracks or {})
    if 1 in order and 1 not in by_joint:
        raise ValueError("TransN action requires an explicit structural root-motion track")
    if auxiliary_track is not None:
        by_joint[36] = auxiliary_track
    runtime_tracks = {slot: by_joint[joint] for slot, joint in enumerate(order) if joint in by_joint}
    output = bytearray(max(ANIMATION_POINTER_COUNT, len(order)) * 4)
    populated = sorted(runtime_tracks)
    for index, joint in enumerate(populated):
        track = runtime_tracks[joint]
        if not track or len(track) % 4:
            raise ValueError("FigaTree tracks must be nonempty and word aligned")
        if len(output) // 4 > 0xFFFF:
            raise ValueError("FigaTree pointer exceeds its 16-bit word offset")
        successor = populated[index + 1] if index + 1 < len(populated) else 0xFFFF
        struct.pack_into(">I", output, joint * 4,
                         (successor << 16) | (len(output) // 4))
        output += track
    return bytes(output)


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


@lru_cache(maxsize=128)
def _decode_tracks(data: bytes, motion_flags: int, character: bytes):
    """Use the independent game-equivalent interpreter, including cubic/WAIT.

    Native files contain partial channels, sparse curves and rates. Treating
    their endpoints as held samples made old offline poses disagree with the
    actual game. Return the exporter's packed rotation/translation/scale tuple
    API, filling unkeyed axes from this character's descriptor bind values.
    """
    from scripts.gengar_action_contract import FT, model_slots, directory
    from scripts.gengar_transform_contract import pack_rotation, pack_translation, pack_scale
    descriptors, _ = descriptor_pose(character)
    pointers, links = directory(data)
    slots = model_slots(motion_flags)
    offsets = [pointers[slots[j]] for j in range(JOINT_COUNT)]
    tracks = {}
    for joint, start in enumerate(offsets):
        if start is None:
            continue
        names = ("tx", "ty", "tz", "rx", "ry", "rz", "sx", "sy", "sz")
        playback = FT.play(data, links, start, dict(zip(names, descriptors[joint])))
        channels = set(playback["keys"])
        size = 9 if channels.intersection((7, 8, 9)) else 6 if channels.intersection((4, 5, 6)) else 3
        samples = playback["samples"]
        rows = []
        for frame in range(playback["frames"] + 1):
            row = tuple(pack_rotation(samples[name][frame]) for name in ("rx", "ry", "rz"))
            if size >= 6:
                row += tuple(pack_translation(samples[name][frame]) for name in ("tx", "ty", "tz"))
            if size == 9:
                row += tuple(pack_scale(samples[name][frame]) for name in ("sx", "sy", "sz"))
            rows.append(row)
        tracks[joint] = tuple(rows)
    return tracks


def decode_tracks(data: bytes, motion_flags: int = 0, character: bytes | None = None):
    if character is None:
        from scripts.gengar_runtime_layout import CHARACTER
        character = CHARACTER.read_bytes()
    return _decode_tracks(data, motion_flags, character)


def simulate(data: bytes, character: bytes, frame: int, motion_flags: int = 0):
    """Return local values plus local/world matrices for one integer frame."""
    descriptors, parents = descriptor_pose(character)
    tracks = decode_tracks(data, motion_flags, character)
    local_values, local_matrices, world_matrices = [], [], []
    for joint, descriptor in enumerate(descriptors):
        values = list(descriptor)
        if joint in tracks:
            sample = tracks[joint][min(frame, len(tracks[joint]) - 1)]
            # FigaTree flags always order rotation, translation, then scale,
            # including the model root. A root-only exception had interpreted
            # its Y=380 translation as a ~170 degree rotation in offline poses.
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
