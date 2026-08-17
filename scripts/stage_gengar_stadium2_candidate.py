"""Validate and stage a matched GoldenEditor Stadium 2 Gengar resource pair."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GENGAR = ROOT / "extra_characters/Gengar"
sys.path.insert(0, str(ROOT / "smashremix/scripts"))

from SSB import N64, SSBtbl  # noqa: E402

CAPTAIN_MAIN = 0x00EC
CAPTAIN_CHARACTER = 0x014C
SENTINEL = 0x3FFFC


def chain_count(data: bytes, head: int) -> int:
    seen: set[int] = set()
    cursor = head
    while cursor != SENTINEL:
        if cursor in seen or cursor + 2 > len(data):
            raise RuntimeError(f"invalid relocation chain at 0x{cursor:X}")
        seen.add(cursor)
        cursor = int.from_bytes(data[cursor:cursor + 2], "big") * 4
    return len(seen)


def dependency_lines(raw: bytes) -> list[str]:
    return [
        "${CHARACTER}" if int.from_bytes(raw[i:i + 2], "big") == CAPTAIN_CHARACTER
        else f"{int.from_bytes(raw[i:i + 2], 'big'):04X} Captain donor resource"
        for i in range(0, len(raw), 2)
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("rom", type=Path)
    args = parser.parse_args()
    entries = SSBtbl.fromROM(N64(args.rom.read_bytes()))
    main_entry = entries[CAPTAIN_MAIN]
    character_entry = entries[CAPTAIN_CHARACTER]
    main_data = main_entry.extract("data")
    character_data = character_entry.extract("data")

    main_reqs = dependency_lines(main_entry.idx)
    character_reqs = dependency_lines(character_entry.idx)
    main_res_count = chain_count(main_data, main_entry.res)
    character_res_count = chain_count(character_data, character_entry.res)
    main_tbl_count = chain_count(main_data, main_entry.tbl)
    character_tbl_count = chain_count(character_data, character_entry.tbl)
    if len(main_reqs) != main_res_count or len(character_reqs) != character_res_count:
        raise RuntimeError("dependency-list length does not match relocation chain")

    # Git history is the rollback baseline.  Stage only the active matched set
    # so stale duplicate binaries cannot be mistaken for package inputs.
    (GENGAR / "main.bin").write_bytes(main_data)
    (GENGAR / "character.bin").write_bytes(character_data)
    (GENGAR / "main_reqlist.txt").write_text(
        "\n".join([*main_reqs, "END OF REQ LIST"]) + "\n", encoding="utf-8"
    )
    (GENGAR / "character_reqlist.txt").write_text(
        "\n".join([*character_reqs, "END OF REQ LIST"]) + "\n", encoding="utf-8"
    )
    print(
        f"main {len(main_data)} bytes offsets {main_entry.tbl:04X}/{main_entry.res:04X} "
        f"chains {main_tbl_count}/{main_res_count}"
    )
    print(
        f"character {len(character_data)} bytes offsets "
        f"{character_entry.tbl:04X}/{character_entry.res:04X} "
        f"chains {character_tbl_count}/{character_res_count}"
    )


if __name__ == "__main__":
    main()
