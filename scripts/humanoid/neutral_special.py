"""Validate and generate Boris's shared ground/air neutral-special contract.

The authored Action markers are measured from the first sample at 60 Hz, just
like the exported FigaTree. This module deliberately has no Blender dependency.
"""
from __future__ import annotations

import math
import struct

from .profile import SENTINEL, chain, target


MARKERS = ("GUN_SHOW", "SHOT_1", "SHOT_2", "SHOT_3", "GUN_HIDE")
NEUTRAL_SLOTS = ("NSP_GROUND", "NSP_AIR")
SWITCH_MARKERS = ("SWITCH_WEAPON", "GUN_HIDE")
SWITCH_SLOTS = ("DSP_GROUND", "DSP_AIR")
HAND_JOINT = 12
HAND_ENGINE_ID = 16
HAND_STRUCT_OFFSET = 0x0928  # FTStruct.joints[16], base 0x8E8.


def append_bullet_dependency(profile, main):
    """Make the bullet resident when the native loader loads Boris's main.

    FTData's special-file slots only look up already-loaded resources. A real
    external relocation is therefore required in the main dependency graph.
    Append one otherwise-unused pointer field; preserve all native structures,
    external targets and the internal relocation chain. The resource at slot 6
    owns WPAttributes at offset zero, which is a valid external pointer target.
    """
    contract = profile["donor"]["main"]
    if len(main) != contract["bytes"] or len(main) % 4:
        raise ValueError("Bullet residency must extend one unextended native main resource")
    external = chain(main, contract["resource_head"])
    internal = chain(main, contract["table_head"])
    if not external or len(external) != len(contract["dependencies"]):
        raise ValueError("Main dependency chain differs from the native profile")
    field = len(main)
    if field + 4 >= SENTINEL:
        raise ValueError("Main dependency exceeds native relocation address space")
    data = bytearray(main)
    struct.pack_into(">H", data, external[-1], field // 4)
    data.extend(struct.pack(">HH", SENTINEL // 4, 0))
    if (chain(data, contract["resource_head"]) != external + [field] or
            chain(data, contract["table_head"]) != internal or
            any(target(data, original) != target(main, original) for original in external)):
        raise ValueError("Adding bullet residency changed native relocation targets")
    model_id = profile["donor"]["character"]["file_id"]
    requests = ["${CHARACTER}" if file_id == model_id else f"{file_id:04X} native donor resource"
                for file_id in contract["dependencies"]]
    requests.extend(("${FILE_6}", "END OF REQ LIST"))
    report = {"field": field, "token": "${FILE_6}", "target_offset": 0,
              "dependency_index": len(external), "dependency_count": len(external) + 1}
    return bytes(data), ("\n".join(requests) + "\n").encode("ascii"), report


def validate_muzzle(values):
    try:
        values = tuple(values)
    except TypeError as error:
        raise ValueError("RC-P90 muzzle must contain three finite native hand-local coordinates") from error
    if (len(values) != 3 or any(type(value) not in (int, float) or
                              not math.isfinite(value) for value in values)):
        raise ValueError("RC-P90 muzzle must contain three finite native hand-local coordinates")
    try:
        native = struct.unpack(">3f", struct.pack(">3f", *values))
    except (OverflowError, struct.error) as error:
        raise ValueError("RC-P90 muzzle exceeds native float32 coordinates") from error
    if not all(math.isfinite(value) for value in native):
        raise ValueError("RC-P90 muzzle exceeds native float32 coordinates")
    return native


def action_schedule(markers, animation_report, required_markers=MARKERS):
    """Convert (marker_name, source_frame) pairs to the exported tick timeline."""
    duration = animation_report["duration_ticks"]
    start, fps = animation_report["source_start"], animation_report["source_fps"]
    if (type(duration) is not int or not 1 <= duration <= 65535 or
            not math.isfinite(start) or not math.isfinite(fps) or fps <= 0):
        raise ValueError("Neutral-special timeline must have a finite positive integer duration")
    if animation_report["loop"]:
        raise ValueError("Neutral-special Actions must be nonlooping")
    found = {}
    for name, frame in markers:
        if name not in required_markers:
            continue
        if name in found:
            raise ValueError(f"Neutral-special marker {name} is duplicated")
        if type(frame) not in (int, float) or not math.isfinite(frame):
            raise ValueError(f"Neutral-special marker {name} must be a finite source frame")
        tick = (frame - start) * 60 / fps
        if not math.isfinite(tick):
            raise ValueError(f"Neutral-special marker {name} must map to a finite game tick")
        rounded = round(tick)
        # Keep the initial sample and terminal EOF sample free of events so
        # entry/exit and an in-flight ground/air swap cannot race a marker.
        if abs(tick - rounded) > 1e-5 or not 0 < rounded < duration:
            raise ValueError(f"Neutral-special marker {name} must map to an integer tick strictly inside the Action")
        found[name] = rounded
    missing = set(required_markers) - set(found)
    if missing:
        raise ValueError(f"Neutral-special Action is missing markers: {', '.join(sorted(missing))}")
    ordered = [found[name] for name in required_markers]
    if any(left >= right for left, right in zip(ordered, ordered[1:])):
        raise ValueError("Special markers must be ordered " + " < ".join(required_markers))
    return {**{name: found[name] for name in required_markers}, "DURATION": duration}


def build_switch_data(schedules):
    if set(schedules) != set(SWITCH_SLOTS):
        raise ValueError("Both ground and air switch schedules are required")
    schedule = schedules[SWITCH_SLOTS[0]]
    if schedule != schedules[SWITCH_SLOTS[1]]:
        raise ValueError("Ground and air switch markers and duration must match")
    lines = ["// Generated from boris.blend. Do not edit.", "scope BorisDSPData: {",
             f"    constant SWITCH_FRAME({schedule['SWITCH_WEAPON']})",
             f"    constant HIDE_FRAME({schedule['GUN_HIDE']})",
             f"    constant DURATION({schedule['DURATION']})", "}", ""]
    return "\n".join(lines).encode("ascii"), {"schedule": schedule}


def build_neutral_data(profile, attachment, schedules):
    """Return generated assembly bytes and the runtime metadata it describes."""
    hand = profile["joints"][HAND_JOINT]
    if (hand["name"] != "hand.R" or hand["engine_id"] != HAND_ENGINE_ID or
            attachment["joint"] != HAND_JOINT):
        raise ValueError("RC-P90 must use the profile's native hand.R descriptor/engine IDs")
    if set(schedules) != set(NEUTRAL_SLOTS):
        raise ValueError("Both ground and air neutral-special schedules are required")
    schedule = schedules[NEUTRAL_SLOTS[0]]
    if schedule != schedules[NEUTRAL_SLOTS[1]]:
        raise ValueError("Ground and air neutral-special markers and duration must match")
    offset = attachment["display_offset"]
    if type(offset) is not int or offset % 8 or not 0 <= offset < 0x3FFFC:
        raise ValueError("RC-P90 display offset is not an aligned native resource address")
    flash_offset = attachment.get("flash_display_offset")
    if type(flash_offset) is not int or flash_offset % 8 or not 0 <= flash_offset < 0x3FFFC:
        raise ValueError("RC-P90 requires an authored muzzle flash with an aligned native display offset")
    if flash_offset == offset:
        raise ValueError("RC-P90 gun-only and muzzle-flash displays must be separate")
    muzzle = validate_muzzle(attachment["muzzle_local"])
    lines = ["// Generated from boris.blend by the matched asset export. Do not edit.",
             "scope BorisNSPData: {",
             f"    constant HAND_ENGINE_ID({HAND_ENGINE_ID})",
             f"    constant HAND_STRUCT_OFFSET(0x{HAND_STRUCT_OFFSET:04X})",
             f"    constant GUN_DISPLAY_OFFSET(0x{offset:08X})",
             f"    constant GUN_FLASH_DISPLAY_OFFSET(0x{flash_offset:08X})"]
    lines.extend(f"    constant {name}_FRAME({schedule[name]})" for name in MARKERS)
    lines.extend([f"    constant DURATION({schedule['DURATION']})", "    align(4)",
                  "    muzzle_offset:",
                  "    float32 " + ", ".join(format(value, ".9g") if value % 1 else f"{value:.1f}"
                                               for value in muzzle), "}", ""])
    report = {"hand_joint": HAND_JOINT, "hand_engine_id": HAND_ENGINE_ID,
              "hand_struct_offset": HAND_STRUCT_OFFSET, "gun_display_offset": offset,
              "gun_flash_display_offset": flash_offset,
              "muzzle_local": list(muzzle), "schedule": schedule}
    return "\n".join(lines).encode("ascii"), report
