"""Extract a matched main/character donor pair from a locally owned Remix ROM."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from SSB import N64, SSBtbl  # noqa: E402


def number(value: str) -> int:
    return int(value, 0)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("package", type=Path)
    parser.add_argument("--main-id", type=number, required=True)
    parser.add_argument("--character-id", type=number, required=True)
    parser.add_argument(
        "--rom", type=Path, default=ROOT / "smashremix" / "roms" / "original.z64"
    )
    args = parser.parse_args()

    output = args.package.resolve()
    if ROOT not in output.parents or output.parent.name != "extra_characters":
        raise SystemExit("Package must be a direct child of extra_characters")

    entries = SSBtbl.fromROM(N64(args.rom.read_bytes()))
    main_entry = entries[args.main_id]
    character_entry = entries[args.character_id]
    output.mkdir(parents=True, exist_ok=True)
    (output / "main.bin").write_bytes(main_entry.extract("data"))
    (output / "character.bin").write_bytes(character_entry.extract("data"))

    dependencies = [
        int.from_bytes(main_entry.idx[offset : offset + 2], "big")
        for offset in range(0, len(main_entry.idx), 2)
    ]
    main_lines = [
        "${CHARACTER}" if file_id == args.character_id else f"{file_id:04X} donor resource"
        for file_id in dependencies
    ]
    (output / "main_reqlist.txt").write_text(
        "\n".join([*main_lines, "END OF REQ LIST"]) + "\n", encoding="utf-8"
    )
    (output / "character_reqlist.txt").write_text(
        "END OF REQ LIST\n", encoding="utf-8"
    )

    main_res = "3FFFC" if main_entry.res is None else f"{main_entry.res:04X}"
    character_res = "3FFFC" if character_entry.res is None else f"{character_entry.res:04X}"
    print(f"main: {len(main_entry.extract('data'))} bytes; offsets {main_entry.tbl:04X}/{main_res}")
    print(f"character: {len(character_entry.extract('data'))} bytes; offsets {character_entry.tbl:04X}/{character_res}")
    print(f"dependencies: {len(main_lines)}")


if __name__ == "__main__":
    main()
