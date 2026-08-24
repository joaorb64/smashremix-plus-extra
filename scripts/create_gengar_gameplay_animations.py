#!/usr/bin/env python3
"""Create the complete Gengar-owned gameplay animation bank.

The native Mewtwo files provide timing-safe FigaTree streams. Translation keys
are absolute local transforms, so each is shifted by the difference between
Mewtwo's native bind translation and Gengar's retargeted bind translation.
Rotations, interpolation commands, stream layout, and timing remain intact.
"""

from __future__ import annotations

import hashlib
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from SSB import N64, SSBtbl  # noqa: E402

ROM = ROOT / "smashremix/roms/original.z64"
OUTPUT = ROOT / "extra_characters/Gengar/animations"
CHARACTER = ROOT / "extra_characters/Gengar/character.bin"
MODEL_FILE_ID = 0xB7C
DESCRIPTOR = 0x42D0
SOURCES = {
    "IDLE": 0xB7E,
    "RUN": 0xB84,
    "JUMP_F": 0xB88,
    "JUMP_B": 0xB89,
    "JUMP_AERIAL_F": 0xB8A,
    "JUMP_AERIAL_B": 0xB8B,
    "USPG_BEGIN": 0xC0B,
    "USPG_END": 0xC0C,
    "USPA_BEGIN": 0xC0D,
    "USPA_END": 0xC0E,
    "DSPG": 0xC0F,
    "DSPA": 0xC10,
    "NSPG_BEGIN": 0xC11,
    "NSPG_CHARGE": 0xC12,
    "NSPG_SHOOT": 0xC13,
    "NSPA_BEGIN": 0xC14,
    "NSPA_CHARGE": 0xC15,
    "NSPA_SHOOT": 0xC16,
}
MOTION_FACTORS = {
    "IDLE": 0.04,
    "RUN": 0.12,
    "JUMP_F": 0.08,
    "JUMP_B": 0.08,
    "JUMP_AERIAL_F": 0.10,
    "JUMP_AERIAL_B": 0.10,
}
GENGAR_ROOT_FACING = 0
GENGAR_IDLE_ROOT_ROTATION = {0: 0, 1: GENGAR_ROOT_FACING, 2: 0}
# Small action-specific absolute pose adjustments in FigaTree angle units
# (~200 units/radian). These layer Gengar silhouettes over the bounded donor
# timing while keeping every joint within the validated compact range.
POSE_OFFSETS = {
    "IDLE": {3: {2: -10}, 11: {2: 10}, 19: {0: -6}, 25: {0: 6}},
    "RUN": {3: {2: -18}, 11: {2: 18}, 19: {0: -16}, 25: {0: 16}},
    "JUMP_F": {15: {0: 12}, 19: {0: -24}, 25: {0: 24}},
    "JUMP_B": {15: {0: -12}, 19: {0: -24}, 25: {0: 24}},
    "JUMP_AERIAL_F": {15: {0: 18}, 19: {0: -30}, 25: {0: 30}},
    "JUMP_AERIAL_B": {15: {0: -18}, 19: {0: -30}, 25: {0: 30}},
    "NSPG_BEGIN": {3: {2: -28}, 11: {2: 28}},
    "NSPG_CHARGE": {3: {2: -36}, 11: {2: 36}},
    "NSPG_SHOOT": {3: {2: -44}, 11: {2: 44}},
    "NSPA_BEGIN": {3: {2: -28}, 11: {2: 28}},
    "NSPA_CHARGE": {3: {2: -36}, 11: {2: 36}},
    "NSPA_SHOOT": {3: {2: -44}, 11: {2: 44}},
    "DSPG": {3: {0: 22}, 11: {0: -22}, 19: {0: -26}, 25: {0: 26}},
    "DSPA": {3: {0: 22}, 11: {0: -22}, 19: {0: -26}, 25: {0: 26}},
    "USPG_BEGIN": {3: {2: 38}, 11: {2: -38}},
    "USPG_END": {3: {2: -12}, 11: {2: 12}},
    "USPA_BEGIN": {3: {2: 38}, 11: {2: -38}},
    "USPA_END": {3: {2: -12}, 11: {2: 12}},
}


def track_bounds(data: bytearray, joint: int) -> tuple[int, int] | None:
    pointers = []
    # The files in this bank use Mewtwo's complete 32-entry figatree table.
    for index in range(32):
        word = struct.unpack_from(">I", data, index * 4)[0]
        pointers.append((word & 0xFFFF) * 4 if word else None)
    start = pointers[joint]
    if start is None:
        return None
    end = min((value for value in pointers if value is not None and value > start), default=len(data))
    return start, end


def transform_track(data: bytearray, joint: int, deltas: dict[int, int]) -> int:
    """Add per-channel offsets to absolute values, preserving tangents/layout."""
    bounds = track_bounds(data, joint)
    if bounds is None:
        return 0
    position, end = bounds
    patched = 0
    while position < end:
        command = struct.unpack_from(">H", data, position)[0]
        opcode, flags, toggle = command >> 11, (command >> 1) & 0x3FF, command & 1
        position += 2
        if opcode == 0:
            break
        if opcode in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 14) and toggle:
            position += 2
        # FigaTree payloads follow the channel flags from low to high
        # (RotX ... ScaleZ), matching the verified rigid-idle correction.
        active = [index for index in range(10) if flags & (1 << index)]
        if opcode in (2, 3, 6, 7, 8, 9, 10):
            for component in deltas.keys() & set(active):
                field = position + active.index(component) * 2
                value = struct.unpack_from(">h", data, field)[0]
                value = max(-32768, min(32767, value + deltas[component]))
                struct.pack_into(">h", data, field, value)
                patched += 1
            position += len(active) * 2
        elif opcode in (4, 5):
            for component in deltas.keys() & set(active):
                field = position + active.index(component) * 4
                value, tangent = struct.unpack_from(">hh", data, field)
                value = max(-32768, min(32767, value + deltas[component]))
                struct.pack_into(">hh", data, field, value, tangent)
                patched += 1
            position += len(active) * 4
        elif opcode in (12, 13):
            position += 2
    if position > end:
        raise RuntimeError(f"joint-{joint} animation track escaped its pointer range")
    return patched


def damp_rotation_excursions(data: bytearray, joint: int, factor: float,
                             overrides: dict[int, int] | None = None) -> int:
    """Scale rotation motion around the track's initial absolute pose."""
    limits = track_bounds(data, joint)
    if limits is None:
        return 0
    position, end = limits
    baseline: dict[int, int] = dict(overrides or {})
    patched = 0
    while position < end:
        command = struct.unpack_from(">H", data, position)[0]
        opcode, flags, toggle = command >> 11, (command >> 1) & 0x3FF, command & 1
        position += 2
        if opcode == 0:
            break
        if opcode in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 14) and toggle:
            position += 2
        active = [index for index in range(10) if flags & (1 << index)]
        if opcode in (2, 3, 6, 7, 8, 9, 10):
            for component in {0, 1, 2} & set(active):
                field = position + active.index(component) * 2
                value = struct.unpack_from(">h", data, field)[0]
                if overrides and component in overrides:
                    struct.pack_into(">h", data, field, overrides[component])
                    patched += 1
                elif component not in baseline:
                    baseline[component] = value
                elif opcode != 10:
                    value = round(baseline[component] + (value - baseline[component]) * factor)
                    struct.pack_into(">h", data, field, value)
                    patched += 1
            position += len(active) * 2
        elif opcode in (4, 5):
            for component in {0, 1, 2} & set(active):
                field = position + active.index(component) * 4
                value, tangent = struct.unpack_from(">hh", data, field)
                if overrides and component in overrides:
                    struct.pack_into(">hh", data, field, overrides[component], 0)
                    patched += 1
                elif component not in baseline:
                    baseline[component] = value
                else:
                    value = round(baseline[component] + (value - baseline[component]) * factor)
                    tangent = round(tangent * factor)
                    struct.pack_into(">hh", data, field, value, tangent)
                    patched += 1
            position += len(active) * 4
        elif opcode in (12, 13):
            position += 2
    if position > end:
        raise RuntimeError(f"joint-{joint} animation track escaped its pointer range")
    return patched


def bind_translation(data: bytes, joint: int) -> tuple[float, float, float]:
    return struct.unpack_from(">3f", data, DESCRIPTOR + joint * 44 + 8)


def validate_pointer_chain(data: bytes) -> None:
    populated = [joint for joint in range(32) if struct.unpack_from(">I", data, joint * 4)[0]]
    offsets = []
    for index, joint in enumerate(populated):
        word = struct.unpack_from(">I", data, joint * 4)[0]
        link = word >> 16
        if index + 1 < len(populated):
            successor = populated[index + 1]
            if link != successor:
                raise RuntimeError(f"joint {joint} links to {link}, expected {successor}")
        elif link < 32:
            raise RuntimeError(f"last joint {joint} has non-terminal link {link}")
        offset = (word & 0xFFFF) * 4
        if offset < 128 or offset >= len(data) or offset % 4:
            raise RuntimeError(f"joint {joint} has invalid track offset 0x{offset:X}")
        offsets.append(offset)
    if offsets != sorted(offsets) or len(offsets) != len(set(offsets)):
        raise RuntimeError("FigaTree track offsets are not strictly increasing")


def retarget(data: bytearray, native_model: bytes, gengar_model: bytes,
             motion_factor: float, pose_offsets: dict[int, dict[int, int]],
             root_rotation: dict[int, int] | None = None) -> tuple[int, int, int]:
    patched = 0
    # Joint 1 is the fighter body/root channel and uses animation-space motion,
    # not descriptor-local child translation units. Retarget only child joints.
    for joint in range(2, 31):
        old = bind_translation(native_model, joint)
        new = bind_translation(gengar_model, joint)
        delta = tuple(round(new[i] - old[i]) for i in range(3))
        patched += transform_track(data, joint, {4: delta[0], 5: delta[1], 6: delta[2]})
    # The Stadium mesh conversion already turns its authored forward axis into
    # Smash space. A second half-turn here presented the newly unified body
    # island backwards on CSS and in gameplay.
    rotations = damp_rotation_excursions(
        data, 1, motion_factor, root_rotation or {1: GENGAR_ROOT_FACING})
    # Both arm sockets descend through Mewtwo's joint-2 chest spacer, while
    # Gengar's continuous torso is rendered by joint 1. Letting the donor
    # chest rotate invisibly moves both arms away from their fixed body seams.
    # Keep this structural spacer at bind rotation; arm-root tracks remain
    # available for actual shoulder animation around the geometric sockets.
    rotations += damp_rotation_excursions(data, 2, motion_factor, {0: 0, 1: 0, 2: 0})
    rotations += sum(damp_rotation_excursions(data, joint, motion_factor) for joint in range(3, 31))
    authored = sum(transform_track(data, joint, offsets) for joint, offsets in pose_offsets.items())
    return patched, rotations, authored


def main() -> None:
    table = SSBtbl.fromROM(N64(ROM.read_bytes()))
    native_model = table[MODEL_FILE_ID].extract("data")
    gengar_model = CHARACTER.read_bytes()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, file_id in SOURCES.items():
        data = bytearray(table[file_id].extract("data"))
        factor = MOTION_FACTORS.get(name, 0.10)
        translations, rotations, authored = retarget(
            data, native_model, gengar_model, factor, POSE_OFFSETS.get(name, {}),
            GENGAR_IDLE_ROOT_ROTATION if name == "IDLE" else None)
        path = OUTPUT / f"{name}.bin"
        validate_pointer_chain(data)
        path.write_bytes(data)
        print(f"{name:<15} source=0x{file_id:X} bytes={len(data):5} "
              f"retargeted-translations={translations:3} "
              f"damped-rotations={rotations:4} "
              f"motion-factor={factor:.2f} "
              f"authored-values={authored:3} "
              f"sha256={hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
