"""Inventory the user's NFL Blitz N64 ROM and extract selected local assets.

The filesystem interpretation is validated against every directory entry,
payload boundary and stored length. Flag 4 payloads use LZO1X; flag 5 is raw.
Only files named by --extract are written. The original ROM is read-only.
Optional dependency: lzokay (install into artifacts/blitz/python).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
import zlib

ROOT = Path(__file__).resolve().parents[3]


def export_rgba16_wms(data: bytes, path: Path) -> bool:
    """Export the simple 64-byte-header RGBA5551 variant; leave CI textures raw."""
    if len(data) < 64:
        return False
    header = struct.unpack_from(">16I", data)
    width, height = header[2:4]
    if header[7] != 8 or len(data) != 64+width*height*2:
        return False
    rows = bytearray()
    for row in range(height):
        rows.append(0)
        for col in range(width):
            value = struct.unpack_from(">H", data, 64+(row*width+col)*2)[0]
            rows.extend((((value >> 11) & 31)*255//31, ((value >> 6) & 31)*255//31,
                         ((value >> 1) & 31)*255//31, 255 if value & 1 else 0))
    def chunk(tag, payload):
        return struct.pack(">I", len(payload))+tag+payload+struct.pack(">I", zlib.crc32(tag+payload))
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", width, height, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(rows))+chunk(b"IEND", b"")
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(png)
    return True


def find_directory(data: bytes) -> tuple[int, list[dict]]:
    # The filesystem header repeats its directory size in its first two words.
    # Validate the complete candidate rather than relying on a ROM-specific offset.
    name_anchor = data.find(b"10ffont.wms\0")
    if name_anchor < 16:
        raise ValueError("Blitz filesystem anchor was not found")
    base = name_anchor - 16
    size, first_payload, count, checksum = struct.unpack_from(">4I", data, base)
    if size != first_payload or size != 16 + count*48 or count > 10000:
        raise ValueError("Unexpected Blitz filesystem header")
    entries = []
    previous_end = size
    seen = set()
    for index in range(count):
        offset = base + 16 + index*48
        raw_name = data[offset:offset+16].split(b"\0")[0]
        name = raw_name.decode("ascii")
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", name) or name in seen:
            raise ValueError("Invalid or duplicate filesystem name")
        seen.add(name)
        unpacked, relative, flags, stored = struct.unpack_from(">4I", data, offset+32)
        if flags not in (4, 5) or not unpacked or not stored:
            raise ValueError(f"Unexpected filesystem fields: {name}")
        if relative < previous_end or base+relative+stored > len(data):
            raise ValueError(f"Overlapping or out-of-ROM payload: {name}")
        if flags == 5 and stored != unpacked:
            raise ValueError(f"Raw-file size mismatch: {name}")
        entries.append({"name": name, "unpacked_bytes": unpacked, "stored_bytes": stored,
                        "relative_offset": relative, "rom_offset": base+relative,
                        "flags": flags, "encoding": "lzo1x" if flags == 4 else "raw"})
        previous_end = relative+stored
    return base, entries


def animation_headers(data: bytes) -> list[dict]:
    # ANI offsets are relative to the block after the four-byte version tag.
    first_payload = struct.unpack_from(">I", data, 12)[0]
    if first_payload % 16 or first_payload+4 > len(data):
        raise ValueError("Unexpected ANI descriptor table")
    records = []
    for index in range(first_payload // 16):
        frames, joints, offset, flags = struct.unpack_from(">4I", data, 4+index*16)
        payload_bytes = frames*12 + (joints*16+(frames-1)*joints*4 if flags == 1 else frames*joints*16)
        if not (0 < frames < 10000 and joints == 15 and flags in (0, 1)):
            raise ValueError(f"Invalid ANI record {index}")
        start = offset+4
        end = start+payload_bytes
        if start < first_payload+4 or end > len(data):
            raise ValueError(f"ANI record escapes bank: {index}")
        if records and records[-1]["payload_end"] != start:
            raise ValueError("ANI payloads are not contiguous")
        records.append({"index": index, "frames": frames, "joints": joints,
                        "offset": start, "payload_end": end, "quaternion_delta_compressed": bool(flags),
                        "motion_name": None})
    if records[-1]["payload_end"] != len(data):
        raise ValueError("ANI bank has unexplained trailing data")
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/blitz/rom")
    parser.add_argument("--extract", nargs="*", default=[])
    args = parser.parse_args()
    data = args.rom.read_bytes()
    if data[:4] != bytes.fromhex("80371240"):
        raise ValueError("Expected big-endian .z64 ROM")
    if data[32:52].strip() != b"NFL BLITZ":
        raise ValueError("Expected the original NFL Blitz ROM")
    base, entries = find_directory(data)
    args.output.mkdir(parents=True, exist_ok=True)
    extracted = []
    by_name = {entry["name"].lower(): entry for entry in entries}
    for requested in args.extract:
        entry = by_name[requested.lower()]
        start, length = entry["rom_offset"], entry["stored_bytes"]
        payload = data[start:start+length]
        if entry["flags"] == 4:
            sys.path.insert(0, str(ROOT / "artifacts/blitz/python"))
            import lzokay
            payload = lzokay.decompress(payload, entry["unpacked_bytes"])
        if len(payload) != entry["unpacked_bytes"]:
            raise ValueError("Decompressed size differs from directory")
        target = args.output / "extracted" / entry["name"]
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(payload)
        extracted.append({"name": entry["name"], "bytes": len(payload),
                          "sha256": hashlib.sha256(payload).hexdigest()})
        if entry["name"].lower().endswith(".wms"):
            exported = export_rgba16_wms(payload, args.output / "textures" / (target.stem+".png"))
            extracted[-1]["rgba16_png_exported"] = exported
        if entry["name"].lower() == "genseq.ani":
            bank = animation_headers(payload)
            (args.output / "native-animation-index.json").write_text(json.dumps(bank, indent=2) + "\n")
            print(f"Validated native animation bank: {len(bank)} entries, 15 joints each")
    report = {"schema": "blitz-n64-rom-inventory-v1", "rom_bytes": len(data),
              "rom_sha256": hashlib.sha256(data).hexdigest(), "title": data[32:52].decode().strip(),
              "game_code": data[59:63].decode(), "filesystem_offset": base,
              "files": entries, "extracted": extracted,
              "flags": dict(collections.Counter(entry["flags"] for entry in entries)),
              "source_rom_modified": False,
              "limitations": ["Native ANI indices are unnamed until mapped to original N64 sequence IDs",
                              "No N64 model or native motion imported into the authoring scene yet"]}
    path = args.output / "rom-inventory.json"
    path.write_text(json.dumps(report, indent=2) + "\n")
    print(f"Validated {len(entries)} filesystem entries at 0x{base:X}; extracted {len(extracted)} files")
    print(path)


if __name__ == "__main__":
    main()
