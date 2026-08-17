"""Create a disposable GoldenEditor ROM with a donor in Captain's model slot."""

from __future__ import annotations

import argparse
import copy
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
    args = parser.parse_args()

    rom = N64(args.built_rom.read_bytes())
    entries = SSBtbl.fromROM(rom)
    donor_entries = SSBtbl.fromROM(N64(args.donor_rom.read_bytes()))
    list.__setitem__(entries, CAPTAIN_MAIN, copy.deepcopy(donor_entries[args.donor_main_id]))
    list.__setitem__(entries, CAPTAIN_CHARACTER, copy.deepcopy(donor_entries[args.donor_id]))

    table_data = entries.tobytes()
    table_offset = fetch(rom, NALE[0][1][0])
    if fetch(rom, NALEnum[0]) != len(entries):
        raise RuntimeError("Unexpected file-table entry-count change")
    alignment = (len(table_data) + table_offset) & 15
    if alignment:
        pad = bytes.fromhex("B655239530EC2B8DB655239530EC2B8D")
        table_data += pad[alignment:]
    ReplaceData(rom, "filetable.bin", table_data)
    crc = rom.calccrc("6103", True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(rom.rom)
    print(f"Wrote {args.output} with donor {args.donor_main_id:#x}/{args.donor_id:#x}")
    print(f"CRC {crc[0]:08X} {crc[1]:08X}")


if __name__ == "__main__":
    main()
