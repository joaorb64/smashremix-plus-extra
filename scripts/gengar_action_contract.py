"""Resolve Gengar model joints through the action's actual engine part tree.

Descriptor indices, engine joint IDs and animation directory slots are distinct.
Use the existing engine-format reader rather than inferring slots from a fixed
model bone count. Keep this contract outside the flat animation import bank.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/ssb64_model"))
import model_files as MF
import figatree as FT

PACKAGE = ROOT / "extra_characters/Gengar"


@lru_cache(maxsize=1)
def fighter():
    return MF.load(PACKAGE / "main.bin", PACKAGE / "character.bin",
                   main_int_head=0x1C0, main_ext_head=0, char_int_head=4)


def runtime_order(flags: int) -> tuple[int, ...]:
    return tuple(FT.joint_order(fighter(), flags))


def model_slots(flags: int) -> dict[int, int]:
    return {joint - 4: slot for slot, joint in enumerate(runtime_order(flags)) if joint >= 4}


def directory(data: bytes | bytearray) -> tuple[list[int | None], dict[int, int]]:
    head = FT.first_pointer_head(data)
    pointers, relocated = FT.pointer_array(data, head)
    if not pointers or any(target < len(pointers) * 4 or target >= len(data)
                           for target in relocated.values()):
        raise ValueError("animation directory overlaps its events or leaves the resource")
    return pointers, relocated


def bindings(text: str, prefix: str) -> dict[str, set[int]]:
    result = {}
    for line in text.splitlines():
        if not re.search(r"Character\.(?:edit_action_parameters|add_new_action_params|edit_menu_action_parameters)\(", line):
            continue
        match = re.search(rf"File\.{prefix}([A-Z0-9_]+),[^\n]*,\s*(0x[0-9A-Fa-f]+|[0-9]+)\)", line)
        if match:
            result.setdefault(match[1], set()).add(int(match[2], 0))
    return result


def flags_for(name: str, data: bytes, *, native: bool = False) -> int:
    source = ROOT / "smashremix/src/Mewtwo/Mewtwo.asm" if native else PACKAGE / "main.asm"
    options = bindings(source.read_text(encoding="utf-8"), "MTWO_" if native else "GENGAR_ANIM_").get(name, set())
    if options:
        orders = {runtime_order(flag) for flag in options}
        if len(orders) != 1:
            raise ValueError(f"{name} is bound to incompatible part trees: {options}")
        return min(options)
    # Menu rows inherit their flags. Derive them from the real native directory
    # and bind translations using the established reader's candidate selection.
    flags, _ = FT.pick_flags(fighter(), data, [])
    return flags


def validate_directory(data: bytes, flags: int) -> None:
    pointers, relocated = directory(data)
    order = runtime_order(flags)
    if len(pointers) < len(order):
        raise ValueError(f"{len(pointers)} animation pointers for {len(order)} live parts")
    for slot in range(len(order)):
        word = struct.unpack_from(">I", data, slot * 4)[0]
        if word and slot * 4 not in relocated:
            raise ValueError(f"live part {order[slot]} consumes an unrelocated animation pointer")
