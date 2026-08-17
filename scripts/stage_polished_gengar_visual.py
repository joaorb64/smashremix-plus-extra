"""Stage the polished Gengar character model with the verified CSS container."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GENGAR = ROOT / "extra_characters" / "Gengar"
BACKUP = ROOT / "artifacts" / "gengar-research" / "authoring" / "assets"
POLISHED = Path(r"C:\Users\jack\Tools\GoldEditor43\full\Temp\tempCharForSpecialReadPre.bin")


def relocation_count(data: bytes, head: int) -> int:
    seen: set[int] = set()
    cursor = head
    while cursor != 0x3FFFC:
        if cursor in seen or cursor + 2 > len(data):
            raise RuntimeError(f"invalid relocation chain at 0x{cursor:X}")
        seen.add(cursor)
        cursor = int.from_bytes(data[cursor : cursor + 2], "big") * 4
    return len(seen)


def main() -> None:
    character = POLISHED.read_bytes()
    main_data = (BACKUP / "main_visual_blockout_backup.bin").read_bytes()

    table_count = relocation_count(character, 0x15BC)
    resource_count = relocation_count(character, 0x7A34)
    if (table_count, resource_count) != (549, 4):
        raise RuntimeError(
            f"unexpected polished chains: table={table_count}, resources={resource_count}"
        )

    (GENGAR / "main.bin").write_bytes(main_data)
    (GENGAR / "character.bin").write_bytes(character)
    print(
        "staged polished Gengar visual: "
        f"{len(main_data)}/{len(character)} bytes, relocations={table_count}/{resource_count}"
    )


if __name__ == "__main__":
    main()
