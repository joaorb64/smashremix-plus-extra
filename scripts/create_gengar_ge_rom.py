"""Create a disposable GoldenEditor ROM with a donor in Captain's model slot."""

from __future__ import annotations

import argparse
import copy
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "smashremix" / "scripts"))

from SSB import NALE, NALEnum, N64, ReplaceData, SSBtbl, fetch  # noqa: E402

CAPTAIN_MAIN = 0x00EC
CAPTAIN_CHARACTER = 0x014C
DEDEDE_MAIN = 0x0FFD
DEDEDE_CHARACTER = 0x0FFE


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--built-rom", type=Path, default=ROOT / "ssb64asm_extra.z64")
    parser.add_argument("--donor-rom", type=Path, default=ROOT / "smashremix" / "roms" / "original.z64")
    parser.add_argument("--output", type=Path, default=ROOT / "build" / "gengar_ge_donor_slot.z64")
    parser.add_argument("--donor-id", type=lambda value: int(value, 0), default=DEDEDE_CHARACTER)
    parser.add_argument("--donor-main-id", type=lambda value: int(value, 0), default=DEDEDE_MAIN)
    parser.add_argument(
        "--package-gengar",
        action="store_true",
        help="Find the built entries whose extracted bytes match the active Gengar package.",
    )
    parser.add_argument(
        "--alias-only",
        action="store_true",
        help="Point Captain's table entries at the donor data without duplicating files. "
        "This preserves the ROM size for GoldenEditor.",
    )
    parser.add_argument(
        "--goldeditor-layout",
        action="store_true",
        help="Rebuild the table at its original ROM offset so GoldenEditor's "
        "hard-coded SSB table reader can open the disposable ROM.",
    )
    args = parser.parse_args()

    rom = N64(args.built_rom.read_bytes())
    entries = SSBtbl.fromROM(rom)
    donor_entries = SSBtbl.fromROM(N64(args.donor_rom.read_bytes()))
    if args.package_gengar:
        wanted = {
            hashlib.sha256((ROOT / "extra_characters/Gengar/main.bin").read_bytes()).digest(): "main",
            hashlib.sha256((ROOT / "extra_characters/Gengar/character.bin").read_bytes()).digest(): "character",
        }
        found: dict[str, int] = {}
        for index, entry in enumerate(entries):
            digest = hashlib.sha256(entry.extract("data")).digest()
            if digest in wanted:
                found[wanted[digest]] = index
        if set(found) != {"main", "character"}:
            raise RuntimeError(f"could not uniquely locate built Gengar resources: {found}")
        args.donor_main_id = found["main"]
        args.donor_id = found["character"]
        donor_entries = entries
        print(
            f"Located built Gengar resources at "
            f"{args.donor_main_id:#06x}/{args.donor_id:#06x}"
        )
    if args.alias_only:
        if args.built_rom.resolve() != args.donor_rom.resolve():
            raise RuntimeError("--alias-only requires --built-rom and --donor-rom to be the same ROM")
        table_offset = fetch(rom, NALE[0][1][0])
        for target, donor in (
            (CAPTAIN_MAIN, args.donor_main_id),
            (CAPTAIN_CHARACTER, args.donor_id),
        ):
            target_offset = table_offset + target * 12
            donor_offset = table_offset + donor * 12
            rom.rom[target_offset : target_offset + 12] = rom.rom[donor_offset : donor_offset + 12]
        crc = rom.calccrc("6103", True)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(rom.rom)
        print(f"Wrote {args.output} aliasing donor {args.donor_main_id:#x}/{args.donor_id:#x}")
        print(f"CRC {crc[0]:08X} {crc[1]:08X}")
        return

    main_entry = copy.deepcopy(donor_entries[args.donor_main_id])
    character_entry = copy.deepcopy(donor_entries[args.donor_id])
    # A character main resource contains many self-dependencies. Once it is
    # mirrored into Captain's slot, those references must name Captain's new
    # character entry; leaving the appended Gengar ID here makes GoldEditor
    # reject the model while resolving special-image parts.
    donor_ref = args.donor_id.to_bytes(2, "big")
    captain_ref = CAPTAIN_CHARACTER.to_bytes(2, "big")
    rewritten_self_refs = main_entry.idx.count(donor_ref)
    main_entry.idx = main_entry.idx.replace(donor_ref, captain_ref)
    print(f"Rewrote {rewritten_self_refs} character self-dependencies for Captain's slot")
    list.__setitem__(entries, CAPTAIN_MAIN, main_entry)
    list.__setitem__(entries, CAPTAIN_CHARACTER, character_entry)

    table_data = entries.tobytes()
    table_offset = fetch(rom, NALE[0][1][0])
    if fetch(rom, NALEnum[0]) != len(entries):
        raise RuntimeError("Unexpected file-table entry-count change")
    alignment = (len(table_data) + table_offset) & 15
    if alignment:
        pad = bytes.fromhex("B655239530EC2B8DB655239530EC2B8D")
        table_data += pad[alignment:]
    if args.goldeditor_layout:
        table_end = table_offset + len(table_data)
        if table_end > len(rom.rom):
            raise RuntimeError("Rebuilt file table does not fit in the source ROM")
        rom.rom[table_offset:table_end] = table_data
    else:
        ReplaceData(rom, "filetable.bin", table_data)
    crc = rom.calccrc("6103", True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(rom.rom)
    print(f"Wrote {args.output} with donor {args.donor_main_id:#x}/{args.donor_id:#x}")
    print(f"CRC {crc[0]:08X} {crc[1]:08X}")


if __name__ == "__main__":
    main()
