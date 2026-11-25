"""Read-only local NFL Blitz audio-bank inventory; never copy or upload ROMs.

Validates the actual PtrTablesV2/wave pairs, per-sample bounds, predictor books
and 9-byte VADPCM frame headers. It does not identify clips by ear, establish
sample rates, or assert that a named voice line is present or absent.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from extra_characters._NFLBlitz.tools.inspect_rom import find_directory


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inventory_bank(pointer_data, wave_data):
    if pointer_data[:16].rstrip(b"\0 ") != b"N64 PtrTablesV2" or wave_data[:16].rstrip(b"\0 ") != b"N64 WaveTables":
        raise ValueError("Unrecognized bank signatures")
    count, byte_table, word_table, sample_table = struct.unpack_from(">4I", pointer_data, 0x20)
    if not (0 < count < 10000 and 0x30 <= sample_table <= byte_table <= word_table <= len(pointer_data)):
        raise ValueError("Invalid pointer-bank table layout")
    if sample_table+count*4 != byte_table or word_table+count*4 != len(pointer_data):
        raise ValueError("Pointer-bank table size/count mismatch")
    if not count <= word_table-byte_table <= count+3:
        raise ValueError("Invalid byte-table padding")
    samples = []
    regions = []
    for index in range(count):
        record = struct.unpack_from(">I", pointer_data, sample_table+index*4)[0]
        if record < 0x30 or record+20 > sample_table:
            raise ValueError(f"Sample {index}: wave record escapes metadata")
        start, length, kind, flags, padding, loop, book = struct.unpack_from(">IIBBHII", pointer_data, record)
        if kind != 0 or flags != 0 or padding != 0:
            raise ValueError(f"Sample {index}: unsupported wave encoding/flags")
        if start < 16 or length <= 0 or start+length > len(wave_data) or length % 9:
            raise ValueError(f"Sample {index}: wave range or packet size is invalid")
        if book < record+20 or book+8 > sample_table:
            raise ValueError(f"Sample {index}: predictor book escapes metadata")
        order, predictors = struct.unpack_from(">II", pointer_data, book)
        coefficient_bytes = 8*order*predictors*2
        if order != 2 or predictors != 4 or book+8+coefficient_bytes > sample_table:
            raise ValueError(f"Sample {index}: unsupported or truncated predictor book")
        if loop and (loop < record+20 or loop+44 > sample_table):
            raise ValueError(f"Sample {index}: loop metadata escapes pointer bank")
        payload = wave_data[start:start+length]
        if any((header & 15) >= predictors or (header >> 4) > 12 for header in payload[::9]):
            raise ValueError(f"Sample {index}: invalid VADPCM predictor/scale")
        sample = dict(index=index, record_offset=record, wave_offset=start,
                      encoded_bytes=length, decoded_sample_capacity=length//9*16,
                      encoding="Nintendo VADPCM, 9-byte frames / 16 samples",
                      book_offset=book, book_order=order, book_predictors=predictors,
                      loop_metadata_offset=loop or None, sha256=digest(payload),
                      clip_name=None, sample_rate_hz=None, auditioned=False)
        samples.append(sample)
        regions.append((start, start+length))
    ordered = sorted(set(regions))
    if any(right[0] < left[1] for left, right in zip(ordered, ordered[1:])):
        raise ValueError("Overlapping distinct audio wave payloads")
    return dict(pointer_signature="N64 PtrTablesV2", wave_signature="N64 WaveTables",
                sample_count=count, unique_wave_ranges=len(ordered),
                pointer_bytes=len(pointer_data), wave_bytes=len(wave_data),
                pointer_sha256=digest(pointer_data), wave_sha256=digest(wave_data),
                samples=samples)


def inventory(rom):
    if rom[:4] != bytes.fromhex("80371240") or rom[32:52].strip() != b"NFL BLITZ":
        raise ValueError("Expected the supplied big-endian NFL BLITZ ROM")
    base, entries = find_directory(rom)
    by_name = {entry["name"].lower(): entry for entry in entries}

    def payload(name):
        entry = by_name[name]
        if entry["flags"] != 5 or entry["stored_bytes"] != entry["unpacked_bytes"]:
            raise ValueError("Audio inventory currently requires raw bank entries")
        return rom[entry["rom_offset"]:entry["rom_offset"]+entry["stored_bytes"]]

    banks = {}
    for name in ("soundfx", "alltunes"):
        banks[name] = inventory_bank(payload(name+".ptr"), payload(name+".wbk"))
        banks[name]["files"] = [by_name[name+suffix] for suffix in (".ptr", ".wbk")]
    sequences = [{**entry, "sha256": digest(payload(entry["name"].lower())),
                  "purpose": "Named sequence candidate; orchestration and sample mapping unverified"}
                 for entry in entries if entry["name"].lower().endswith(".bin")]
    return dict(schema="blitz-n64-audio-inventory-v1", rom_sha256=digest(rom),
                rom_bytes=len(rom), filesystem_offset=base, banks=banks,
                sequence_candidates=sequences,
                source_rom_modified=False, rom_or_audio_payloads_written=False,
                evidence="Validated local metadata/packet structure only; no playback or semantic clip mapping",
                unresolved=["Map sample indices to spoken name, effort, tackle, damage, KO, whistle and impact clips",
                            "Determine per-clip playback rates from original sound commands",
                            "Audition and select isolated clips before native integration",
                            "Custom announcer pronunciation of Blitz is not yet identified",
                            "Victory music requires sequence rendering or a chosen audio source"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT/"artifacts/blitz/rom/audio-inventory.json")
    args = parser.parse_args()
    report = inventory(args.rom.read_bytes())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(dict(report=str(args.output.resolve()),
                         sample_counts={name: bank["sample_count"] for name, bank in report["banks"].items()},
                         sequence_candidates=len(report["sequence_candidates"]),
                         source_rom_modified=False, audio_decoded=False), indent=2))


if __name__ == "__main__":
    main()
