"""Slapper attack contract and native motion-script export, without Blender.

JSON timing is a one-time authoring hint. Saved Action markers and the exported
animation report own runtime timing, including the rapid-jab loop boundary.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path


MELEE_SLOTS = (
    "JAB1", "JAB2", "JAB3", "RAPID_START", "RAPID_LOOP", "RAPID_END",
    "DASH_ATTACK", "FTILT_HIGH", "FTILT_MIDHIGH", "FTILT", "FTILT_MIDLOW", "FTILT_LOW",
    "UTILT", "DTILT", "FSMASH_HIGH", "FSMASH", "FSMASH_LOW", "USMASH", "DSMASH",
    "NAIR", "FAIR", "BAIR", "UAIR", "DAIR", "LANDING_FAIR", "LANDING_BAIR",
    "MELEE_LANDING", "GETUP_FRONT", "GETUP_BACK", "LEDGE_QUICK1", "LEDGE_QUICK2",
    "LEDGE_SLOW1", "LEDGE_SLOW2",
)
EMPTY_ACTIONS = {0xCB, 0xCD, 0xD6, 0xD9, 0xDA}
COVERED_ACTIONS = {0x4F, 0x50, *range(0x5C, 0x60), *range(0xBE, 0xC6),
                   0xC7, 0xC9, *range(0xCA, 0xE0)}
SMASH_ACTIONS = set(range(0xCA, 0xD1))
HANDS = {"left": (6, 10, 0x910), "right": (12, 16, 0x928)}
# These are stable presentation classes, retained by the native display ABI.
# The actual linear mesh scales belong to hand_scales, not these legacy IDs.
HAND_SCALE_KEYS = {2: "normal", 4: "smash"}


def hand_scale(config, size_class):
    return config["hand_scales"][HAND_SCALE_KEYS[size_class]]


def load_melee(path: Path) -> dict:
    config = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_melee(config)
    return config


def validate_melee(config):
    if config.get("schema_version") != 1 or not isinstance(config.get("moves"), list):
        raise ValueError("Slapper requires schema_version 1 and moves")
    scales = config.get("hand_scales")
    if not isinstance(scales, dict) or set(scales) != {"normal", "smash"}:
        raise ValueError("Slapper hand_scales requires normal and smash values")
    if any(type(scale) not in (int, float) or not math.isfinite(scale) or scale <= 0
           for scale in scales.values()):
        raise ValueError("Slapper hand scales must be finite positive numbers")
    if scales["smash"] <= scales["normal"]:
        raise ValueError("Slapper smash hand scale must exceed normal hand scale")
    if set(config.get("unchanged_empty_actions", [])) != EMPTY_ACTIONS:
        raise ValueError("Preserve native empty angled-smash and landing slots")
    if [move.get("slot") for move in config["moves"]] != list(MELEE_SLOTS):
        raise ValueError("Slapper moves must cover every supported slot in contract order")
    actions = set()
    for move in config["moves"]:
        slot = move["slot"]
        if not isinstance(move.get("action"), str) or not move["action"]:
            raise ValueError(f"{slot} requires an authored Action")
        if move.get("loop") is not (slot == "RAPID_LOOP"):
            raise ValueError(f"{slot} has an invalid looping policy")
        if move.get("flags") != 1 or move.get("native_flags") not in (0, 0x40000000):
            raise ValueError(f"{slot} must unlock the full rig without native hidden joints")
        for action in move["actions"]:
            if type(action) is not int or action in actions or action not in COVERED_ACTIONS - EMPTY_ACTIONS:
                raise ValueError(f"{slot} contains an invalid/duplicate action")
            if move.get("size") != (4 if action in SMASH_ACTIONS else 2):
                raise ValueError(f"{slot} must use its normal/smash presentation class")
            actions.add(action)
        if not isinstance(move.get("markers"), dict) or not isinstance(move.get("hits"), list):
            raise ValueError(f"{slot} requires marker hints and hitboxes")
        for hit in move["hits"]:
            if hit.get("hand") not in HANDS:
                raise ValueError(f"{slot} hitboxes require a hand joint")
            for name in ("on", "off"):
                if not re.fullmatch(r"HIT_[1-4]_(ON|OFF)", hit.get(name, "")):
                    raise ValueError(f"{slot} requires named hit window markers")
            for name, low, high in (("damage", 0, 255), ("angle", 0, 1023),
                                     ("kbg", 0, 1023), ("bkb", 0, 511),
                                     ("fkb", 0, 1023), ("radius", 1, 16383)):
                if type(hit.get(name)) is not int or not low <= hit[name] <= high:
                    raise ValueError(f"{slot} invalid native hitbox {name}")
            if (len(hit.get("offset", [])) != 3 or
                    any(type(v) is not int or not -32768 <= v <= 32767 for v in hit["offset"])):
                raise ValueError(f"{slot} hitbox offsets must fit signed native coordinates")
        expected = required_markers(move)
        if set(move["markers"]) != expected:
            raise ValueError(f"{slot} requires exactly {sorted(expected)} marker hints")
    if actions != COVERED_ACTIONS - EMPTY_ACTIONS:
        raise ValueError("Slapper action coverage is incomplete")


def required_markers(move):
    names = {hit[key] for hit in move["hits"] for key in ("on", "off")}
    slot, family = move["slot"], move["family"]
    if slot in {"JAB1", "JAB2", "JAB3"}:
        names.add("CHAIN_OPEN")
    if slot == "RAPID_LOOP":
        names.add("LOOP_CHECK")
    if "landing_rate" in move:
        names.update(("LANDING_ON", "LANDING_OFF"))
    if family in {"getup", "ledge"}:
        names.add("INTANGIBLE_END")
    return names


def action_schedule(move, markers, animation_report):
    start, end = animation_report["source_start"], animation_report["source_end"]
    duration = animation_report["duration_ticks"]
    if (type(duration) is not int or not 1 <= duration <= 65535 or
            any(type(v) not in (int, float) or not math.isfinite(v) for v in (start, end)) or
            end <= start or animation_report["loop"] is not move["loop"]):
        raise ValueError("Melee requires a finite exported timeline with the configured looping policy")
    required, found = required_markers(move), {}
    for name, frame in markers:
        if name not in required:
            continue
        if name in found:
            raise ValueError(f"Duplicate melee marker {name}")
        if type(frame) not in (int, float) or not math.isfinite(frame):
            raise ValueError(f"Melee marker {name} must be finite")
        tick = (frame - start) * duration / (end - start)
        rounded = round(tick)
        if abs(tick - rounded) > 1e-5 or not 0 <= rounded < duration:
            raise ValueError(f"Melee marker {name} must map to an integer tick before the endpoint")
        found[name] = rounded
    if set(found) != required:
        raise ValueError(f"Missing melee markers: {sorted(required - set(found))}")
    previous_end = -1
    for hit in move["hits"]:
        on, off = found[hit["on"]], found[hit["off"]]
        if not previous_end <= on < off:
            raise ValueError("Hit windows must be ordered, nonoverlapping, inclusive-on/exclusive-off")
        previous_end = off
    for event in ("CHAIN_OPEN", "LOOP_CHECK"):
        if event in found and found[event] < previous_end:
            raise ValueError(f"{event} must follow all hitbox clears")
    if "LANDING_ON" in found:
        if not found["LANDING_ON"] < found["LANDING_OFF"]:
            raise ValueError("Landing enable must precede autocancel")
        if any(found[hit["on"]] < found["LANDING_ON"] or
               found[hit["off"]] > found["LANDING_OFF"] for hit in move["hits"]):
            raise ValueError("Landing window must cover every aerial hit")
    return {**found, "DURATION": duration}


def build_melee_data(config, schedules, model_report):
    validate_melee(config)
    if set(schedules) != set(MELEE_SLOTS):
        raise ValueError("Every Slapper animation requires its exported schedule")
    lines = ["// Generated together with Boris's model and Action tracks. Do not edit.",
             "scope BorisMeleeData {", "    constant LEFT_HAND_STRUCT_OFFSET(0x0910)",
             "    constant RIGHT_HAND_STRUCT_OFFSET(0x0928)"]
    variants = model_report.get("hand_variants", {})
    for size in (2, 4):
        expected_scale = hand_scale(config, size)
        for hand, suffix in (("left", "l"), ("right", "r")):
            variant = variants.get(f"slapper_{size}x_{suffix}", {})
            offset = variant.get("display_offset")
            scale = variant.get("scale")
            if (variant.get("joint") != HANDS[hand][0] or variant.get("size_class") != size or
                    type(scale) not in (int, float) or not math.isfinite(scale) or
                    not math.isclose(scale, expected_scale, rel_tol=0., abs_tol=1e-6) or
                    type(offset) is not int or offset % 8 or not 0 <= offset < 0x3FFFC):
                raise ValueError(f"Slapper requires class {size} {hand} hand-only display at configured scale {expected_scale}")
            lines.append(f"    constant {hand.upper()}_{size}X_DISPLAY(0x{offset:08X})")
    table = [0] * 256
    for action in COVERED_ACTIONS:
        table[action] = 4 if action in SMASH_ACTIONS else 2
    lines.extend(("    align(4)", "    ACTION_SIZE_TABLE:"))
    for index in range(0, 256, 16):
        lines.append("    db " + ", ".join(str(value) for value in table[index:index + 16]))
    report = {"action_sizes": {str(a): table[a] for a in sorted(COVERED_ACTIONS)},
              "hand_scales": dict(config["hand_scales"]), "moves": {}}
    for move in config["moves"]:
        slot, schedule = move["slot"], schedules[move["slot"]]
        # Revalidate schedules independently of caller and authoring hints.
        schedule = action_schedule(move, [(k, v) for k, v in schedule.items() if k != "DURATION"],
                                   dict(source_start=0, source_end=schedule["DURATION"],
                                        duration_ticks=schedule["DURATION"], loop=move["loop"]))
        for name, value in schedule.items():
            lines.append(f"    constant {slot}_{name}({value})")
        lines.extend(("    align(4)", f"    {slot}_moveset:", "    Moveset.END_HITBOXES()"))
        if move["family"] in {"getup", "ledge", "ledge_start"}:
            lines.append("    Moveset.HURTBOXES(3)")
        if "air" not in move["family"]:
            lines.append("    Moveset.SLOPE_CONTOUR(3)")
        events = []
        for hit in move["hits"]:
            joint = HANDS[hit["hand"]][1]
            x, y, z = hit["offset"]
            command = (f"Moveset.HITBOX({joint}, 0, 0, {x}, {y}, {z}, {hit['radius']}, "
                       f"1, 1, {hit['damage']}, 0, 0, 1, {hit['bkb']}, {hit['fkb']}, "
                       f"{hit['kbg']}, {hit['angle']}, 0, {2 if move['size'] == 4 else 1})")
            events.append((schedule[hit["on"]], 2, "Moveset.SFX(0x002B)"))
            events.append((schedule[hit["on"]], 3, command))
            events.append((schedule[hit["off"]], 0, "Moveset.END_HITBOXES()"))
        for marker, command in (("CHAIN_OPEN", "Moveset.SET_FLAG(1)"),
                                 ("LOOP_CHECK", "Moveset.SET_FLAG(1)"),
                                 ("LANDING_ON", f"dw 0x58000000 | {move.get('landing_rate', 0)}"),
                                 ("LANDING_OFF", "dw 0x58000000"),
                                 ("INTANGIBLE_END", "Moveset.HURTBOXES(1)")):
            if marker in schedule:
                events.append((schedule[marker], 1, command))
        frame = 0
        for tick, _, command in sorted(events):
            if tick != frame:
                lines.append(f"    Moveset.WAIT({tick - frame})")
            lines.append("    " + command)
            frame = tick
        if move["loop"]:
            lines.extend(("    dw 0x94000000 // Wait for the real animation-loop boundary.",
                          f"    Moveset.GO_TO({slot}_moveset)"))
        else:
            lines.append("    Moveset.END()")
        report["moves"][slot] = {"schedule": schedule, "actions": move["actions"],
                                 "size": move["size"], "scale": hand_scale(config, move["size"]),
                                 "hits": move["hits"],
                                 "native_flags": move["native_flags"], "flags": move["flags"]}
    lines.extend(("}", ""))
    return "\n".join(lines).encode("ascii"), report
