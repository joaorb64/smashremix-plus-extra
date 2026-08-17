"""Restore the last Project64-verified Gengar visual pair from the local ROM backup."""

from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
GENGAR = ROOT / "extra_characters" / "Gengar"
sys.path.insert(0, str(ROOT / "smashremix" / "scripts"))

from SSB import N64, SSBtbl  # noqa: E402


ROM = ROOT / "smashremix" / "roms" / "original.z64"
ASSET_BACKUP = ROOT / "artifacts" / "gengar-research" / "authoring" / "assets"
MAIN_ID = 0x154F
CHARACTER_ID = 0x1550


def req_lines(raw: bytes, character_id: int = 0x014C) -> list[str]:
    lines = []
    for offset in range(0, len(raw), 2):
        file_id = int.from_bytes(raw[offset : offset + 2], "big")
        if file_id == character_id:
            lines.append("${CHARACTER}")
        else:
            lines.append(f"{file_id:04X} verified visual dependency")
    return lines


def main() -> None:
    entries = SSBtbl.fromROM(N64(ROM.read_bytes()))
    main_entry = entries[0x00EC]
    character_entry = entries[0x014C]
    # These are the pre-injection, relocatable binaries preserved from the
    # final working GoldenEditor pass. Extracting files 154F/1550 from the ROM
    # would return their already-relocated runtime form.
    main_data = (ASSET_BACKUP / "main_visual_blockout_backup.bin").read_bytes()
    character_data = (ASSET_BACKUP / "character_visual_blockout_backup.bin").read_bytes()

    (GENGAR / "main.bin").write_bytes(main_data)
    (GENGAR / "character.bin").write_bytes(character_data)
    main_reqs = req_lines(main_entry.idx)
    while len(main_reqs) > 73:
        main_reqs.remove("${CHARACTER}")
    (GENGAR / "main_reqlist.txt").write_text(
        "\n".join([*main_reqs, "END OF REQ LIST"]) + "\n",
        encoding="utf-8",
    )
    (GENGAR / "character_reqlist.txt").write_text(
        "012B Captain character resource\n" * 4 + "END OF REQ LIST\n",
        encoding="utf-8",
    )
    print(f"restored verified Gengar visual: {len(main_data)}/{len(character_data)} bytes")


if __name__ == "__main__":
    main()
