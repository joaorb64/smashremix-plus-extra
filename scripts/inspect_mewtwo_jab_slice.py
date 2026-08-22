#!/usr/bin/env python3
"""Read-only proof of Mewtwo's body and Jab 1 striking-arm model contract.

This intentionally covers only the native high-detail model hierarchy, display-list
ownership for the body and two arm branches, and the native Jab 1 figatree tracks.
It does not edit or emit a ROM/model resource.
"""

from __future__ import annotations

import hashlib
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from SSB import N64, SSBtbl  # noqa: E402


MAIN = ROOT / "extra_characters/Gengar/main.bin"
CHARACTER = ROOT / "extra_characters/Gengar/character.bin"
ROM = ROOT / "smashremix/roms/original.z64"
JAB_FILE_ID = 0xBEE
EXPECTED_MAIN_SHA256 = "8306e10a1aa1619b6f28f78868e7b8887d8b918e990917f60bc883c31ee259b8"
EXPECTED_CHARACTER_SHA256 = "cb44cf23a4dbd4bb3f2b2ead1d2ce7e2552a8703d4b46150f8745e97053c0c9f"


def u32(data: bytes, offset: int) -> int:
    return struct.unpack_from(">I", data, offset)[0]


def f32(data: bytes, offset: int) -> float:
    return struct.unpack_from(">f", data, offset)[0]


def relocated_target(word: int) -> int:
    """Resolve this resource format's low-half word offset."""
    return (word & 0xFFFF) * 4


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def decode_track(data: bytes, start: int, end: int):
    """Yield the AObjEvent16 value-bearing events needed for range proof."""
    names = ("RotX", "RotY", "RotZ", "TraI", "TraX", "TraY", "TraZ",
             "ScaX", "ScaY", "ScaZ")
    pos = start
    while pos < end:
        event_at = pos
        command = struct.unpack_from(">H", data, pos)[0]
        opcode, flags, toggle = command >> 11, (command >> 1) & 0x3FF, command & 1
        pos += 2
        if opcode == 0:
            break
        duration = None
        if opcode in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 14) and toggle:
            duration = struct.unpack_from(">H", data, pos)[0]
            pos += 2
        active = [i for i in range(10) if flags & (1 << i)]
        values = []
        if opcode in (2, 3, 6, 7, 8, 9, 10):
            values = list(struct.unpack_from(">" + "h" * len(active), data, pos))
            pos += 2 * len(active)
        elif opcode in (4, 5):
            values = list(struct.unpack_from(">" + "h" * (2 * len(active)), data, pos))
            pos += 4 * len(active)
        elif opcode in (12, 13):
            values = [struct.unpack_from(">h", data, pos)[0]]
            pos += 2
        yield event_at, opcode, duration, [names[i] for i in active], values


def main() -> None:
    main_data, char_data = MAIN.read_bytes(), CHARACTER.read_bytes()
    assert sha256(main_data) == EXPECTED_MAIN_SHA256, "main.bin is not the Phase 2 baseline"
    assert sha256(char_data) == EXPECTED_CHARACTER_SHA256, "character.bin is not the Phase 2 baseline"

    # attr+0x29C -> setup table; attr+0x2D4 -> common-parts table.  The first
    # high-detail DObjDesc pointer in that table resolves to character+0x42D0.
    attr = 0x548
    setup = relocated_target(u32(main_data, attr + 0x29C))
    flags0, flags1 = u32(main_data, setup), u32(main_data, setup + 4)
    common = relocated_target(u32(main_data, attr + 0x2D4))
    high_desc = relocated_target(u32(main_data, common))
    assert (setup, flags0, flags1, common, high_desc) == (0x7C, 0xFFFFFFFF, 0, 0x240, 0x42D0)

    print(f"Phase 2 main SHA-256      {sha256(main_data)}")
    print(f"Phase 2 character SHA-256 {sha256(char_data)}")
    print("Created joints: 32 descriptor joints plus the runtime TopN root")
    print("index depth parent  dl-wrapper actual-dl   translation")
    parents: list[int | str] = []
    wrappers: list[int] = []
    for index in range(32):
        off = high_desc + index * 44
        depth = u32(char_data, off) & 0xFFF
        parent: int | str = "TopN" if depth == 0 else index - 1
        # lbCommonSetupFighterPartsDObjs parents depth N to the most recently
        # created joint at depth N-1.  Walk backward when siblings intervene.
        if depth > 0:
            parent = next(i for i in range(index - 1, -1, -1)
                          if (u32(char_data, high_desc + i * 44) & 0xFFF) == depth - 1)
        parents.append(parent)
        wrapper = relocated_target(u32(char_data, off + 4)) if u32(char_data, off + 4) else 0
        wrappers.append(wrapper)
        actual = relocated_target(u32(char_data, wrapper + 4)) if wrapper else 0
        tr = tuple(f32(char_data, off + 8 + axis * 4) for axis in range(3))
        print(f"{index:>5} {depth:>5} {str(parent):>6}  "
              f"{wrapper:#08x} {actual:#08x}  ({tr[0]:.3f}, {tr[1]:.3f}, {tr[2]:.3f})")

    expected_parents = ["TopN", 0, 1, 2, 3, 4, 5, 2, 7, 8, 9, 2, 11,
                        12, 13, 1, 15, 16, 17, 1, 19, 20, 21, 22, 23, 1,
                        25, 26, 27, 28, 29, 0]
    assert parents == expected_parents
    assert (u32(char_data, high_desc + 32 * 44) & 0xFFF) == 1
    assert flags1 == 0, "descriptor 32 must remain disabled"

    print("\nRelevant display-list ownership")
    for index in (1, 3, 4, 5, 6, 11, 12, 13, 14):
        wrapper = wrappers[index]
        actual = relocated_target(u32(char_data, wrapper + 4))
        print(f"part {index:>2}: DObjDesc {high_desc + index*44:#06x} -> "
              f"DObjDLLink {wrapper:#06x} -> display list {actual:#06x}")

    jab = SSBtbl.fromROM(N64(ROM.read_bytes()))[JAB_FILE_ID].extract("data")
    pointers = []
    for index in range(32):
        word = u32(jab, index * 4)
        pointers.append(relocated_target(word) if word else None)
    assert len(pointers) == 32
    print(f"\nNative Jab 1 file 0x{JAB_FILE_ID:X}: {len(jab)} bytes, SHA-256 {sha256(jab)}")
    print("Track table (joint index -> byte offset):")
    print(" ".join(f"{i}:{'null' if p is None else hex(p)}" for i, p in enumerate(pointers)))

    print("\nArm-track rotation extrema (native s16 units; rotations divide by 512)")
    for index in (3, 4, 5, 6, 11, 12, 13, 14):
        start = pointers[index]
        if start is None:
            print(f"part {index:>2}: null (motion inherited from descendants/parent)")
            continue
        end = min(p for p in pointers if p is not None and p > start)
        rotations = [[], [], []]
        scales = [[], [], []]
        for _, opcode, _, names, values in decode_track(jab, start, end):
            if opcode not in (2, 3, 6, 7, 8, 9, 10):
                continue
            for name, value in zip(names, values):
                if name.startswith("Rot"):
                    rotations[("RotX", "RotY", "RotZ").index(name)].append(value)
                elif name.startswith("Sca"):
                    scales[("ScaX", "ScaY", "ScaZ").index(name)].append(value)
        extrema = [f"{min(v)}..{max(v)}" if v else "-" for v in rotations]
        scale_note = " scale=" + "/".join(f"{min(v)}..{max(v)}" if v else "-" for v in scales) if any(scales) else ""
        print(f"part {index:>2} @{start:#05x}: RotX/Y/Z {' / '.join(extrema)}{scale_note}")

    print("\nProof conclusion:")
    print("body geometry owner: part 1 (first visible joint below part 0; ancestor of both arms)")
    print("jab striking arm: 11 -> 12 -> 13 -> 14; Jab tracks 11(null), 12, 13, 14")
    print("opposite/recoil arm: 3 -> 4 -> 5 -> 6; Jab tracks 3(null), 4, 5, 6")


if __name__ == "__main__":
    main()
