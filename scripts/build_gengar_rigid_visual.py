#!/usr/bin/env python3
"""Build the rigid Phase 3B Stadium-Gengar visual on Mewtwo's hierarchy."""

from __future__ import annotations

import argparse
import hashlib
import struct
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "extra_characters/Gengar"
MAIN = PACKAGE / "main.bin"
CHARACTER = PACKAGE / "character.bin"
OUTPUT = CHARACTER
SENTINEL = 0x3FFFC
MAIN_SHA256 = "8306e10a1aa1619b6f28f78868e7b8887d8b918e990917f60bc883c31ee259b8"
CHARACTER_SHA256 = "cb44cf23a4dbd4bb3f2b2ead1d2ce7e2552a8703d4b46150f8745e97053c0c9f"
DONOR_COMMIT = "29343c0"
DONOR_PATH = "extra_characters/Gengar/character.bin"
DONOR_SHA256 = "cd8da768fa24fe76d584dcf909f016eff080c5754bc8f2d7829d26a884513c2e"
DONOR_SIZE = 70832
DONOR_RELOCATION_HEADS = (0x5474, 0xD874)
DONOR_BODY_DL = 0x53F8
DONOR_BODY_DL_END = 0x64F8
MEWTWO_RELOCATION_HEAD = 0x0004
MEWTWO_DESCRIPTOR_HEADS = (0x42D0, 0x88C8)
MEWTWO_JOINT_COUNT = 32
EXPECTED_DEPTHS = (
    0, 1, 2, 3, 4, 5, 6, 3, 4, 5, 6, 3, 4, 5, 6, 2,
    3, 4, 5, 2, 3, 4, 5, 6, 7, 2, 3, 4, 5, 6, 7, 1,
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def u32(data: bytes | bytearray, offset: int) -> int:
    return struct.unpack_from(">I", data, offset)[0]


def target(word: int) -> int:
    return (word & 0xFFFF) * 4


def chain(data: bytes | bytearray, head: int) -> list[int]:
    result, seen = [], set()
    cursor = head
    while cursor != SENTINEL:
        if cursor in seen or cursor % 4 or cursor + 4 > len(data):
            raise RuntimeError(f"invalid relocation field 0x{cursor:X}")
        seen.add(cursor)
        result.append(cursor)
        cursor = int.from_bytes(data[cursor:cursor + 2], "big") * 4
    return result


def git_blob(commit: str, path: str) -> bytes:
    return subprocess.check_output(
        ["git", "show", f"{commit}:{path}"], cwd=ROOT
    )


def descriptor_contract(data: bytes) -> tuple[bytes, ...]:
    records = []
    for head in MEWTWO_DESCRIPTOR_HEADS:
        records.extend(
            data[head + index * 44:head + (index + 1) * 44]
            for index in range(MEWTWO_JOINT_COUNT)
        )
        depths = tuple(u32(data, head + index * 44) & 0xFFF for index in range(32))
        if depths != EXPECTED_DEPTHS:
            raise RuntimeError(f"Mewtwo hierarchy changed at 0x{head:X}")
    return tuple(records)


def mewtwo_model_links(data: bytes) -> tuple[set[int], tuple[int, int]]:
    display_starts: set[int] = set()
    part1_wrappers = []
    for head in MEWTWO_DESCRIPTOR_HEADS:
        for index in range(MEWTWO_JOINT_COUNT):
            wrapper = target(u32(data, head + index * 44 + 4))
            if not wrapper:
                continue
            display = target(u32(data, wrapper + 4))
            if not display or display + 8 > len(data):
                raise RuntimeError(f"invalid Mewtwo display link for part {index}")
            display_starts.add(display)
            if index == 1:
                part1_wrappers.append(wrapper)
    if len(part1_wrappers) != 2:
        raise RuntimeError("expected high/low Mewtwo part-1 wrappers")
    return display_starts, tuple(part1_wrappers)


def audit_donor(donor: bytes) -> tuple[list[int], list[int]]:
    if len(donor) != DONOR_SIZE or sha256(donor) != DONOR_SHA256:
        raise RuntimeError("proven Stadium donor hash/size mismatch")
    donor_chains = [chain(donor, head) for head in DONOR_RELOCATION_HEADS]
    combined = donor_chains[0] + donor_chains[1]
    if len(combined) != 616 or len(set(combined)) != 616:
        raise RuntimeError("unexpected Stadium relocation closure")
    for field in combined:
        pointer = target(u32(donor, field))
        if pointer >= len(donor):
            raise RuntimeError(f"donor pointer out of bounds at 0x{field:X}")

    pointer_fields = set(combined)
    cursor, commands, body_pointers = DONOR_BODY_DL, 0, []
    while True:
        if cursor + 8 > len(donor):
            raise RuntimeError("Stadium body display list escapes donor")
        opcode = donor[cursor]
        if opcode == 0xDE:
            raise RuntimeError("proven rigid body unexpectedly calls another display list")
        if opcode in (0x01, 0xFD):
            field = cursor + 4
            if field not in pointer_fields:
                raise RuntimeError(f"unrelocated body dependency at 0x{field:X}")
            body_pointers.append(field)
        commands += 1
        cursor += 8
        if opcode == 0xDF:
            break
        if commands > 4096:
            raise RuntimeError("unterminated Stadium body display list")
    if cursor != DONOR_BODY_DL_END or len(body_pointers) != 57:
        raise RuntimeError("Stadium body display/dependency closure changed")
    return combined, body_pointers


def build(baseline: bytes, donor: bytes) -> tuple[bytes, dict[str, object]]:
    descriptors = descriptor_contract(baseline)
    native_displays, part1_wrappers = mewtwo_model_links(baseline)
    donor_fields, body_pointer_fields = audit_donor(donor)
    baseline_fields = chain(baseline, MEWTWO_RELOCATION_HEAD)

    data = bytearray(baseline)
    base = len(data)
    if base % 8:
        raise RuntimeError("Phase 2 character baseline is unexpectedly unaligned")
    data.extend(donor)
    if len(data) >= SENTINEL:
        raise RuntimeError("rigid candidate exceeds relocatable resource bound")

    # Disable native visible payloads in place. Descriptors, wrappers, joints,
    # hidden-part tables, and attachment semantics remain structurally intact.
    for display in native_displays:
        data[display:display + 8] = bytes.fromhex("DF00000000000000")

    rigid_display = base + DONOR_BODY_DL
    for wrapper in part1_wrappers:
        field = wrapper + 4
        data[field + 2:field + 4] = (rigid_display // 4).to_bytes(2, "big")

    appended_fields = [base + field for field in donor_fields]
    data[baseline_fields[-1]:baseline_fields[-1] + 2] = (appended_fields[0] // 4).to_bytes(2, "big")
    for index, (source_field, field) in enumerate(zip(donor_fields, appended_fields)):
        next_field = appended_fields[index + 1] if index + 1 < len(appended_fields) else SENTINEL
        rebased_target = base + target(u32(donor, source_field))
        data[field:field + 4] = struct.pack(">HH", next_field // 4, rebased_target // 4)

    candidate = bytes(data)
    if descriptor_contract(candidate) != descriptors:
        raise RuntimeError("Mewtwo descriptor hierarchy changed")
    full_chain = chain(candidate, MEWTWO_RELOCATION_HEAD)
    if full_chain != baseline_fields + appended_fields:
        raise RuntimeError("relocation chains were not appended deterministically")
    for field in full_chain:
        if target(u32(candidate, field)) >= len(candidate):
            raise RuntimeError(f"candidate pointer out of bounds at 0x{field:X}")
    for display in native_displays:
        if candidate[display:display + 8] != bytes.fromhex("DF00000000000000"):
            raise RuntimeError(f"native Mewtwo display 0x{display:X} remains visible")
    for wrapper in part1_wrappers:
        if target(u32(candidate, wrapper + 4)) != rigid_display:
            raise RuntimeError("part 1 does not target rigid Stadium body")

    # Re-check the transplanted root and every body dependency after rebasing.
    cursor, commands = rigid_display, 0
    while True:
        opcode = candidate[cursor]
        if opcode == 0xDE:
            raise RuntimeError("transplanted body gained a display-list call")
        cursor += 8
        commands += 1
        if opcode == 0xDF:
            break
        if cursor > len(candidate) or commands > 4096:
            raise RuntimeError("transplanted body does not terminate in bounds")
    if cursor != base + DONOR_BODY_DL_END:
        raise RuntimeError("transplanted body termination changed")
    for source_field in body_pointer_fields:
        field = base + source_field
        pointer = target(u32(candidate, field))
        if not (base <= pointer < len(candidate)):
            raise RuntimeError(f"body dependency escaped copied closure at 0x{field:X}")

    info = {
        "base": base,
        "rigid_display": rigid_display,
        "hidden_displays": len(native_displays),
        "baseline_relocations": len(baseline_fields),
        "donor_relocations": len(donor_fields),
        "body_pointer_fields": len(body_pointer_fields),
        "candidate_sha256": sha256(candidate),
    }
    return candidate, info


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    main_data, baseline = MAIN.read_bytes(), CHARACTER.read_bytes()
    if sha256(main_data) != MAIN_SHA256 or sha256(baseline) != CHARACTER_SHA256:
        raise RuntimeError("input package is not the immutable Phase 2 baseline")
    donor = git_blob(DONOR_COMMIT, DONOR_PATH)
    candidate, info = build(baseline, donor)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(candidate)
    print(f"Phase 2 main SHA-256       {sha256(main_data)}")
    print(f"Phase 2 character SHA-256  {sha256(baseline)}")
    print(f"proven donor SHA-256       {sha256(donor)}")
    print(f"candidate bytes             0x{len(candidate):X}")
    print(f"candidate SHA-256           {info['candidate_sha256']}")
    print(f"donor copy base              0x{info['base']:X}")
    print(f"part-1 rigid display         0x{info['rigid_display']:X}")
    print(f"native displays disabled     {info['hidden_displays']}")
    print(f"relocations baseline/donor   {info['baseline_relocations']}/{info['donor_relocations']}")
    print(f"body dependency pointers     {info['body_pointer_fields']}")
    print("STATIC RIGID-VISUAL AUDIT PASSED")


if __name__ == "__main__":
    main()
