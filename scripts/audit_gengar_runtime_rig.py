"""Read-only audit of the active Gengar model/rig contract.

This intentionally reads package inputs and the deterministic GoldenEditor OBJ;
it never writes binaries or generated game data.  The report is suitable for
diffing before any later rig-authoring experiment.
"""

from __future__ import annotations

import argparse
import hashlib
import struct
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GENGAR = ROOT / "extra_characters/Gengar"
OBJ = GENGAR / "Gengar_Stadium2_Assets/goldeneditor_ready/gengar_stadium2.obj"
SENTINEL = 0x3FFFC
ATTRIBUTE_OFFSET = 0x488


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def chain(data: bytes, head: int) -> list[int]:
    result: list[int] = []
    seen: set[int] = set()
    cursor = head
    while cursor != SENTINEL:
        if cursor in seen or cursor % 4 or cursor + 4 > len(data):
            raise ValueError(f"invalid relocation entry 0x{cursor:X}")
        seen.add(cursor)
        result.append(cursor)
        cursor = int.from_bytes(data[cursor : cursor + 2], "big") * 4
    return result


def obj_contract(path: Path):
    parents: dict[int, int | None] = {}
    triangles: defaultdict[int, int] = defaultdict(int)
    vertices: defaultdict[int, int] = defaultdict(int)
    current: int | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#joint "):
            parents.setdefault(int(line.split()[1]), None)
        elif line.startswith("#connection "):
            _, parent, child = line.split()
            parents[int(child)] = int(parent)
        elif line.startswith("g Room"):
            current = int(line.removeprefix("g Room"), 16)
        elif current is not None and line.startswith("v "):
            vertices[current] += 1
        elif current is not None and line.startswith("f "):
            triangles[current] += 1
    return parents, vertices, triangles


def stored_part(data: bytes, relative: int) -> tuple[int, int]:
    stored = struct.unpack_from(">I", data, ATTRIBUTE_OFFSET + relative)[0]
    return stored, stored - 4


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="fail if the audited contract drifts")
    args = parser.parse_args()

    main_bin = GENGAR / "main.bin"
    character_bin = GENGAR / "character.bin"
    main_data = main_bin.read_bytes()
    character_data = character_bin.read_bytes()
    parents, vertices, triangles = obj_contract(OBJ)

    print("Active matched-set evidence")
    for path in (
        main_bin,
        character_bin,
        GENGAR / "main_reqlist.txt",
        GENGAR / "character_reqlist.txt",
        GENGAR / "config.yaml",
        GENGAR / "animations/CSS.bin",
    ):
        print(f"  {path.relative_to(ROOT)} {len(path.read_bytes())} bytes SHA-256 {sha256(path)}")
    print(f"  main relocation counts table/resource: {len(chain(main_data, 0x164))}/{len(chain(main_data, 0))}")
    print(f"  character relocation counts table/resource: {len(chain(character_data, 0x5474))}/{len(chain(character_data, 0xD874))}")

    print("\nOBJ hierarchy and import geometry")
    for index in sorted(parents):
        parent = "root" if parents[index] is None else str(parents[index])
        print(f"  part {index:02d} parent {parent:>4} vertices {vertices[index]:4d} triangles {triangles[index]:3d}")

    print("\nHurtboxes (stored joint IDs include the engine's +4 bias)")
    for index in range(11):
        offset = ATTRIBUTE_OFFSET + 0x104 + index * 36
        joint, damage, grabbable, *values = struct.unpack_from(">iii6f", main_data, offset)
        print(
            f"  {index:02d} @0x{offset:03X} stored {joint:2d} part {joint - 4:2d} "
            f"damage {damage} grabbable {grabbable} offset {tuple(values[:3])} size {tuple(values[3:])}"
        )

    print("\nOther biased joint references")
    references = {
        0x2A4: "damage/effect cycle 0",
        0x2A8: "damage/effect cycle 1",
        0x2AC: "damage/effect cycle 2",
        0x2B0: "damage/effect cycle 3",
        0x2B4: "damage/effect cycle 4",
        0x2FC: "slope leg root A",
        0x304: "slope leg root B",
        0x30C: "slope shoulder root A",
        0x314: "slope shoulder root B",
        0x334: "heavy-item joint",
        0x33C: "light-item joint",
    }
    for relative, label in references.items():
        stored, part = stored_part(main_data, relative)
        print(f"  +0x{relative:03X} {label}: stored {stored} -> part {part}")

    special = []
    for part in range(26):
        raw = main_data[0x14C + part * 4 : 0x150 + part * 4]
        if raw != b"\0\0\0\0":
            special.append(part)
    print(f"\nSpecial/variant model-part slots: {special}")
    print("Skeleton descriptor: main+0x47C; hierarchy table pointer field: main+0x480")

    if args.check:
        expected_parents = {
            0: None, 1: 0, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5,
            7: 2, 8: 7, 9: 2, 10: 9, 11: 10, 12: 11, 13: 12,
            14: 1, 15: 1, 16: 15, 17: 16, 18: 17, 19: 18,
            20: 1, 21: 20, 22: 21, 23: 22, 24: 23, 25: 0,
        }
        assert parents == expected_parents
        assert triangles[0] == 630 and all(triangles[i] == 1 for i in range(1, 14))
        assert special == [6, 12]
        assert stored_part(main_data, 0x334)[1] == 25
        assert stored_part(main_data, 0x33C)[1] == 13
        assert sha256(main_bin) == "1e017db4fcfc5261cdcb3b2ab4fcdb04b301d10407412410f413f89f96577085"
        assert sha256(character_bin) == "2d5065e8367c3ea39530f20aeee6804cc0c00af5908ac3df70b16660605e1cc3"
        print("\nCHECK PASSED")


if __name__ == "__main__":
    main()
