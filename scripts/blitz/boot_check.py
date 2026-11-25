"""Audit compiled Blitz boot prerequisites without opening an emulator.

This verifies file integrity and the compiled boot DMA contract. Passing cannot
establish that the ROM boots in Project64 or on hardware. The companion RDB is
an explicit compatibility profile; it is never installed automatically.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from SSB import N64
from scripts.gen_rdb import TEMPLATE

# SHA256 of 0x40..0xFFF from the locally owned, unmodified SSB USA bootcode.
# No original bootcode bytes are distributed by this checker.
BOOTCODE_SHA256 = "bf3620d30817007091ebe9bddd1b88c23b8a0052170b3309cde5b6b4238e45e7"
DMA_SOURCE = 0x02C00000
DMA_DESTINATION = 0x80400000
RAM_END = 0x80800000


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _digest(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(0x100000), b""):
            result.update(chunk)
    return result.hexdigest()


def _symbols(path: Path) -> dict[str, int]:
    required = {"Boot.load_", "custom_heap_address", "custom_heap"}
    result = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        fields = line.split()
        if len(fields) != 2 or fields[1] not in required:
            continue
        _require(fields[1] not in result, "Duplicate boot symbol: " + fields[1])
        result[fields[1]] = int(fields[0], 16)
    _require(required <= result.keys(), "Missing compiled boot/custom_heap symbols")
    return result


def _jump(address: int, *, link: bool = False) -> int:
    _require(address & 3 == 0, "Unaligned boot jump target")
    return (0x0C000000 if link else 0x08000000) | ((address >> 2) & 0x03FFFFFF)


def audit(rom_path: Path, symbols_path: Path) -> dict:
    rom_path, symbols_path = Path(rom_path).resolve(), Path(symbols_path).resolve()
    size = rom_path.stat().st_size
    _require(size >= 0x101000, "Truncated ROM: CIC checksum region is incomplete")
    with rom_path.open("rb") as stream:
        prefix = stream.read(0x101000)
        _require(prefix[:4] == bytes.fromhex("80371240"),
                 "Expected big-endian .z64 magic 80371240; byte-swapped ROM rejected")
        entry, = struct.unpack_from(">I", prefix, 8)
        _require(entry == 0x80100400, "Unexpected SSB USA entry point")
        _require(prefix[0x3E] == 0x45, "Expected USA country code 45")
        bootcode_hash = hashlib.sha256(prefix[0x40:0x1000]).hexdigest()
        _require(bootcode_hash == BOOTCODE_SHA256, "SSB USA bootcode differs from owned baseline")
        header_crc = struct.unpack_from(">2I", prefix, 0x10)
        calculated_crc = N64(prefix).calccrc("6103")
        _require(header_crc == calculated_crc,
                 "CIC-6103 header CRC mismatch: stored %08X/%08X, calculated %08X/%08X"
                 % (*header_crc, *calculated_crc))

        labels = _symbols(symbols_path)
        heap = labels["custom_heap"]
        heap_pointer = labels["custom_heap_address"]
        _require(DMA_DESTINATION < heap < RAM_END and heap & 3 == 0,
                 "custom_heap is outside aligned Expansion Pak RAM")
        _require(heap_pointer == heap - 4, "custom_heap pointer label is not adjacent to heap")
        length = (((heap - DMA_DESTINATION) >> 16) + 1) << 16
        _require(DMA_DESTINATION + length <= RAM_END, "Boot DMA exceeds Expansion Pak RAM")
        _require(DMA_SOURCE + length <= size, "Truncated ROM: complete boot DMA source is absent")
        _require(DMA_DESTINATION <= labels["Boot.load_"] < heap_pointer,
                 "Boot.load_ is outside loaded program data")
        loader = struct.unpack_from(">8I", prefix, 0x1038)
        expected = (
            _jump(0x80002CA0, link=True), 0x24060100,
            0x3C0402C0, 0x3C058040,
            _jump(0x80002CA0, link=True), 0x3C060000 | (length >> 16),
            _jump(labels["Boot.load_"]), 0,
        )
        _require(loader == expected, "Compiled Boot.load_ DMA instructions do not match symbols/heap")
        _require(struct.unpack_from(">2I", prefix, 0x1234) == (_jump(0x80000438), 0),
                 "Boot entry hook does not jump back to the DMA loader")
        pointer_offset = DMA_SOURCE + heap_pointer - DMA_DESTINATION
        stream.seek(pointer_offset)
        stored_heap, = struct.unpack(">I", stream.read(4))
        _require(stored_heap == heap, "Compiled custom_heap pointer disagrees with symbols")

    return dict(
        schema="blitz-offline-boot-v1", rom=str(rom_path), rom_bytes=size,
        rom_sha256=_digest(rom_path), symbols=str(symbols_path),
        symbols_sha256=_digest(symbols_path), crc1=f"{header_crc[0]:08X}",
        crc2=f"{header_crc[1]:08X}", country="45", cic="6103",
        entry_point=f"0x{entry:08X}", bootcode_sha256=bootcode_hash,
        boot_dma=dict(source=f"0x{DMA_SOURCE:08X}", destination=f"0x{DMA_DESTINATION:08X}",
                      length=length, custom_heap=f"0x{heap:08X}",
                      boot_load=f"0x{labels['Boot.load_']:08X}"),
        offline_boot_checks_passed=True, live_boot_observed=False,
        limitation="File integrity and compiled boot prerequisites only; no emulator was used",
    )


def write_profile(report: dict, output_dir: Path) -> Path:
    _require(report.get("offline_boot_checks_passed") is True,
             "Refusing a profile for an unqualified boot report")
    _require(report.get("country") == "45", "RDB template is scoped to USA country45")
    for name in ("crc1", "crc2"):
        value = report[name]
        _require(isinstance(value, str) and len(value) == 8 and
                 all(c in "0123456789ABCDEF" for c in value), "Invalid profile CRC")
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "Project64.rdb"
    version = (ROOT / "version.txt").read_text(encoding="utf-8").strip()
    path.write_text(TEMPLATE.format(report["crc1"], report["crc2"], version) + "\n",
                    encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--symbols", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    result = audit(args.rom, args.symbols)
    profile = write_profile(result, args.output_dir)
    result["project64_profile"] = str(profile.resolve())
    result["project64_profile_sha256"] = _digest(profile)
    (args.output_dir / "boot.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
