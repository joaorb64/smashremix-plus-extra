"""The supported Boris action slots and their export contract."""
from __future__ import annotations

import json
import math
from pathlib import Path

from scripts.boris.melee import MELEE_SLOTS
from scripts.boris.firing import GUN_SLOTS
from scripts.boris.lifecycle import SLOTS as LIFECYCLE_SLOTS


ANIMATION_SLOTS = {"IDLE": True, "TAUNT": False, "WALK": True,
                   "RUN": True, "DASH": False, "RUN_BRAKE": False,
                   "TURN": False, "TURN_RUN": False,
                   "JUMP_SQUAT": False, "JUMP": False,
                   "JUMP_BACK": False, "JUMP_AERIAL": False, "JUMP_AERIAL_BACK": False,
                   "FALL": False, "LANDING": False,
                   "NSP_GROUND": False, "NSP_AIR": False,
                   "DSP_GROUND": False, "DSP_AIR": False,
                   "USP_GROUND": False, "USP_AIR": False,
                   "KNIFE_GROUND": False, "KNIFE_AIR": False,
                   **{slot: slot == "RAPID_LOOP" for slot in MELEE_SLOTS},
                   **{slot: False for slot in GUN_SLOTS}, **LIFECYCLE_SLOTS}
OUTPUTS = ("main.bin", "main_reqlist.txt", "character.bin", *(f"animations/{slot}.bin" for slot in ANIMATION_SLOTS),
           "nsp_data.asm", "dsp_data.asm", "usp_data.asm", "knife_data.asm", "locomotion_data.asm",
           "weapons_data.asm", "melee_data.asm", "BorisLedgeData.asm", "bullet.bin", "bullet_reqlist.txt",
           "taunt_data.asm", "lifecycle_data.asm", "sounds/i_am_invincible.aifc")
TIMING_FIELDS = {"start", "end", "duration_ticks"}
EVENT_SLOTS = {"NSP_GROUND", "NSP_AIR", "DSP_GROUND", "DSP_AIR", "USP_GROUND", "USP_AIR", "KNIFE_GROUND", "KNIFE_AIR"}
EVENT_SLOTS.update(GUN_SLOTS)
EVENT_SLOTS.update(LIFECYCLE_SLOTS)


def load_bindings(path: Path) -> dict:
    bindings = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(bindings, dict) or set(bindings) != set(ANIMATION_SLOTS):
        raise ValueError("Boris requires exactly " + ", ".join(ANIMATION_SLOTS) + " source bindings")
    for slot, loop in ANIMATION_SLOTS.items():
        binding = bindings[slot]
        if (not isinstance(binding, dict) or not {"action", "loop"} <= set(binding)
                or set(binding) - {"action", "loop"} - TIMING_FIELDS):
            raise ValueError(f"{slot} requires action and loop, with optional start, end and duration_ticks")
        if not isinstance(binding["action"], str) or not binding["action"].strip():
            raise ValueError(f"{slot} must name a Blender Action")
        if type(binding["loop"]) is not bool or binding["loop"] != loop:
            raise ValueError(f"{slot} must {'loop' if loop else 'be a one-shot'}")
        if ("start" in binding) != ("end" in binding):
            raise ValueError(f"{slot} source ranges require both start and end")
        for field in ("start", "end"):
            if field in binding and (type(binding[field]) not in (int, float)
                                     or not math.isfinite(binding[field])):
                raise ValueError(f"{slot} {field} must be a finite source frame")
        if "start" in binding and binding["end"] <= binding["start"]:
            raise ValueError(f"{slot} source end must be after source start")
        if "duration_ticks" in binding and (type(binding["duration_ticks"]) is not int
                                             or not 1 <= binding["duration_ticks"] <= 65535):
            raise ValueError(f"{slot} duration_ticks must be an integer from 1 to 65535")
        # Event schedules currently use source FPS. Keep those timelines intact
        # until marker conversion explicitly supports independent resampling.
        if slot in EVENT_SLOTS and TIMING_FIELDS & set(binding):
            raise ValueError(f"{slot} event timeline cannot be cropped or retimed")
    return {slot: bindings[slot] for slot in ANIMATION_SLOTS}
