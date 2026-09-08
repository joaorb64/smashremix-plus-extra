#!/usr/bin/env python3
"""Mirror the matched Gengar main/model pair into GoldenEditor's Captain slot.

GoldenEditor exposes only the original roster.  This command operates on a
disposable, freshly-built ROM, rewrites Gengar's model dependencies to the
Captain model file ID, and preserves the source files' table/resource offsets.
The target character model is deliberately stored raw because GoldenEditor
cannot consume a VPK-compressed replacement in Captain's original raw slot.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from SSB import FinishROM, N64, ReplaceData, SSBtbl  # noqa: E402
from scripts.gengar_model_contract import (  # noqa: E402
    CONTRACT, canonical_sha256, contract_definition_sha256,
)


DEFAULT_INPUT = ROOT / "ssb64asm_extra.z64"
DEFAULT_OUTPUT = ROOT / "artifacts/goldeditor/gengar-model-v1-editor.z64"
DISPOSABLE_ROOT = (ROOT / "artifacts/goldeditor").resolve()
PACKAGE_MAIN = ROOT / "extra_characters/Gengar/main.bin"
PACKAGE_CHARACTER = ROOT / "extra_characters/Gengar/character.bin"
FILE_ASM = ROOT / "src/File.asm"
CAPTAIN_MAIN = 0x00EC
CAPTAIN_CHARACTER = 0x014C


def sha256(data: bytes | bytearray) -> str:
    return hashlib.sha256(data).hexdigest()


def file_id(name: str) -> int:
    match = re.search(
        rf"^\s*constant\s+{re.escape(name)}\(0x([0-9A-Fa-f]+)\)",
        FILE_ASM.read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    if match is None:
        raise RuntimeError(f"{name} is missing from {FILE_ASM}")
    return int(match.group(1), 16)


def replace_dependency(index: bytes | bytearray, source: int, target: int) -> tuple[bytes, int]:
    if len(index) % 2:
        raise RuntimeError("main resource list has an odd byte count")
    result = bytearray(index)
    replacements = 0
    for offset in range(0, len(result), 2):
        if int.from_bytes(result[offset:offset + 2], "big") == source:
            result[offset:offset + 2] = target.to_bytes(2, "big")
            replacements += 1
    if replacements == 0:
        raise RuntimeError("Gengar main resource list never references its character model")
    return bytes(result), replacements


def prepare(input_rom: Path, output_rom: Path) -> dict:
    if input_rom.resolve() == output_rom.resolve():
        raise RuntimeError("GoldenEditor mirror output must be disposable, not the input ROM")
    if not output_rom.resolve().is_relative_to(DISPOSABLE_ROOT):
        raise RuntimeError(
            f"GoldenEditor mirror output must stay under {DISPOSABLE_ROOT}, not {output_rom}"
        )
    n64 = N64(input_rom.read_bytes())
    entries = SSBtbl.fromROM(n64)
    source_main_id = file_id("GENGAR_MAIN")
    source_character_id = file_id("GENGAR_CHARACTER")
    if max(source_main_id, source_character_id, CAPTAIN_MAIN, CAPTAIN_CHARACTER) >= len(entries):
        raise RuntimeError("fresh ROM file table does not contain the declared Gengar pair")

    source_main = entries[source_main_id]
    source_character = entries[source_character_id]
    expected_main = bytes(source_main.extract("data"))
    expected_character = bytes(source_character.extract("data"))
    package_main = PACKAGE_MAIN.read_bytes()
    package_character = PACKAGE_CHARACTER.read_bytes()
    character_pin = CONTRACT["outputs"]["character"]
    if (character_pin["bytes"] is not None
            and character_pin["bytes"] != len(package_character)):
        raise RuntimeError("staged character size differs from the Model ABI manifest")
    if (character_pin["sha256"] is not None
            and character_pin["sha256"] != sha256(package_character)):
        raise RuntimeError("staged character hash differs from the Model ABI manifest")
    if expected_main != package_main or expected_character != package_character:
        mismatches = []
        if expected_main != package_main:
            mismatches.append(
                f"main ROM={len(expected_main)}:{sha256(expected_main)} "
                f"package={len(package_main)}:{sha256(package_main)}"
            )
        if expected_character != package_character:
            mismatches.append(
                f"character ROM={len(expected_character)}:{sha256(expected_character)} "
                f"package={len(package_character)}:{sha256(package_character)}"
            )
        raise RuntimeError(
            "input ROM does not contain the currently staged matched Gengar pair; "
            "run the fresh scoped build first (" + "; ".join(mismatches) + ")"
        )
    rewritten_index, replacements = replace_dependency(
        source_main.idx, source_character_id, CAPTAIN_CHARACTER)

    target_main = entries[CAPTAIN_MAIN]
    target_main_compressed = bytes(target_main.data).startswith(b"vpk0")
    source_main_compressed = bytes(source_main.data).startswith(b"vpk0")
    if target_main_compressed != source_main_compressed:
        raise RuntimeError(
            "Gengar main storage state differs from Captain's original-slot contract"
        )
    target_main.data = bytes(source_main.data)
    target_main.idx = rewritten_index
    target_main.tbl = source_main.tbl
    target_main.res = source_main.res

    target_character = entries[CAPTAIN_CHARACTER]
    if bytes(target_character.data).startswith(b"vpk0"):
        raise RuntimeError("Captain character slot is not raw in the selected input ROM")
    target_character.data = expected_character
    target_character.idx = bytes(source_character.idx)
    target_character.tbl = source_character.tbl
    target_character.res = source_character.res

    ReplaceData(n64, "filetable.bin", entries.tobytes())
    FinishROM(n64, pad=True)
    output_rom.parent.mkdir(parents=True, exist_ok=True)
    output_rom.write_bytes(n64.rom)

    verified = SSBtbl.fromROM(N64(output_rom.read_bytes()))
    main = verified[CAPTAIN_MAIN]
    character = verified[CAPTAIN_CHARACTER]
    if bytes(main.extract("data")) != expected_main:
        raise RuntimeError("mirrored Captain main differs from Gengar main")
    if bytes(main.idx) != rewritten_index:
        raise RuntimeError("mirrored Captain main dependency list differs after write")
    if source_character_id.to_bytes(2, "big") in bytes(main.idx):
        raise RuntimeError("mirrored Captain main still references the Gengar model file ID")
    if bytes(main.data).startswith(b"vpk0") != source_main_compressed:
        raise RuntimeError("mirrored Captain main storage state changed after write")
    if bytes(character.extract("data")) != expected_character:
        raise RuntimeError("mirrored Captain character differs from Gengar character")
    if bytes(character.data).startswith(b"vpk0"):
        raise RuntimeError("GoldenEditor target character was unexpectedly compressed")
    if (main.tbl, main.res) != (source_main.tbl, source_main.res):
        raise RuntimeError("mirrored main offsets differ from the source contract")
    if (character.tbl, character.res) != (source_character.tbl, source_character.res):
        raise RuntimeError("mirrored character offsets differ from the source contract")

    return {
        "abi": CONTRACT["abi"],
        "contract_sha256": canonical_sha256(CONTRACT),
        "contract_definition_sha256": contract_definition_sha256(CONTRACT),
        "input_rom": str(input_rom.resolve()),
        "output_rom": str(output_rom.resolve()),
        "output_rom_sha256": sha256(output_rom.read_bytes()),
        "source_main_id": source_main_id,
        "source_character_id": source_character_id,
        "target_main_id": CAPTAIN_MAIN,
        "target_character_id": CAPTAIN_CHARACTER,
        "dependency_replacements": replacements,
        "main_bytes": len(expected_main),
        "main_sha256": sha256(expected_main),
        "main_storage": "vpk0" if source_main_compressed else "raw",
        "character_bytes": len(expected_character),
        "character_sha256": sha256(expected_character),
        "character_storage": "raw",
        "main_table_offset": main.tbl,
        "main_resource_offset": main.res,
        "character_table_offset": character.tbl,
        "character_resource_offset": character.res,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-rom", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-rom", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    output_rom = args.output_rom.resolve()
    report = args.report.resolve() if args.report else None
    if report is not None:
        if not report.is_relative_to(DISPOSABLE_ROOT):
            raise RuntimeError(
                f"GoldenEditor report must stay under {DISPOSABLE_ROOT}, not {report}"
            )
        if report == output_rom:
            raise RuntimeError("GoldenEditor report must not overwrite the disposable ROM")
    result = prepare(args.input_rom.resolve(), output_rom)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    print(rendered, end="")
    if report is not None:
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(rendered, encoding="utf-8")


if __name__ == "__main__":
    main()
