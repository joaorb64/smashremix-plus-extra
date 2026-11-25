"""Validate and generate Boris's shared ground/air up-special contract.

The authored Action markers are measured from the first sample at 60 Hz, just
like the exported FigaTree. The keyboard hitboxes are derived from the exported
hand-local prop bounds. This module deliberately has no Blender dependency.
"""
from __future__ import annotations

import json
import math
import re
import struct
from pathlib import Path

from scripts.humanoid.neutral_special import action_schedule


USP_SLOTS = ("USP_GROUND", "USP_AIR")
USP_MARKERS = ("TURN", "LAUNCH", "HIT_ON", "HIT_OFF")
HAND_JOINT = 12
HAND_ENGINE_ID = 16
HIT_FIELDS = (("damage", 0, 255), ("angle", 0, 1023), ("knockback_scale", 0, 1023),
              ("knockback_base", 0, 511), ("fixed_knockback", 0, 1023),
              ("count", 1, 8), ("margin", 0, 1023), ("sfx", 0, 0xFFFF), ("sfx_level", 0, 3))


def _float32(value, name):
    try:
        native = struct.unpack(">f", struct.pack(">f", value))[0]
    except (OverflowError, struct.error) as error:
        raise ValueError(f"Up special {name} exceeds native float32") from error
    if not math.isfinite(native):
        raise ValueError(f"Up special {name} exceeds native float32")
    return native


def _format_float(value):
    return f"{value:.1f}" if value % 1 == 0 else format(value, ".9g")


def load_up_special(path) -> dict:
    config = json.loads(Path(path).read_text(encoding="utf-8"))
    if config.get("schema_version") != 1:
        raise ValueError("Up special requires schema_version 1")
    prop = config.get("prop")
    if (not isinstance(prop, dict) or not isinstance(prop.get("prop_id"), str) or not prop["prop_id"]
            or not isinstance(prop.get("mesh"), str) or not prop["mesh"]):
        raise ValueError("Up special requires a special-prop identity and mesh name")
    if not isinstance(config.get("credit"), str) or not config["credit"].strip():
        raise ValueError("Up special requires a provenance credit")
    if not re.fullmatch(r"[0-9a-f]{64}", config.get("source_zip_sha256", "")):
        raise ValueError("Up special requires the source archive SHA-256")
    hit = config.get("hit")
    if not isinstance(hit, dict):
        raise ValueError("Up special requires hit parameters")
    for name, low, high in HIT_FIELDS:
        if type(hit.get(name)) is not int or not low <= hit[name] <= high:
            raise ValueError(f"Up special has an invalid hit {name}")
    velocity = config.get("launch_velocity")
    if (not isinstance(velocity, dict) or
            any(type(velocity.get(axis)) not in (int, float) or not math.isfinite(velocity[axis])
                for axis in ("x", "y")) or velocity["x"] < 0 or velocity["y"] <= 0):
        raise ValueError("Up special requires a nonnegative x and positive y launch velocity")
    _float32(velocity["x"], "launch x")
    _float32(velocity["y"], "launch y")
    drift = config.get("fall_drift")
    if type(drift) not in (int, float) or not math.isfinite(drift) or drift <= 0:
        raise ValueError("Up special requires a finite positive fall drift multiplier")
    _float32(drift, "fall drift")
    for name in ("landing_lag_ticks", "landing_animation_frames"):
        if type(config.get(name)) is not int or not 1 <= config[name] <= 255:
            raise ValueError(f"Up special has an invalid {name}")
    return config


def build_up_special_data(config, schedules, prop):
    """Return generated assembly bytes and the runtime metadata it describes."""
    if set(schedules) != set(USP_SLOTS):
        raise ValueError("Both ground and air up-special schedules are required")
    schedule = schedules[USP_SLOTS[0]]
    if schedule != schedules[USP_SLOTS[1]]:
        raise ValueError("Ground and air up-special markers and duration must match")
    offset = prop.get("display_offset")
    if (prop.get("joint") != HAND_JOINT or type(offset) is not int or offset % 8
            or not 0 <= offset < 0x3FFFC):
        raise ValueError("Keyboard requires an aligned hand.R display offset")
    bounds = prop.get("bounds")
    if (not isinstance(bounds, dict) or any(
            not isinstance(bounds.get(side), list) or len(bounds[side]) != 3 or
            any(type(v) not in (int, float) or not math.isfinite(v) for v in bounds[side])
            for side in ("min", "max")) or
            any(bounds["min"][k] > bounds["max"][k] for k in range(3))):
        raise ValueError("Keyboard requires finite ordered hand-local bounds")
    hit = config["hit"]
    extents = [bounds["max"][k] - bounds["min"][k] for k in range(3)]
    longest = max(range(3), key=lambda k: extents[k])
    others = [k for k in range(3) if k != longest]
    # Overlapping same-slot spheres along the keyboard's long axis: one swing
    # cannot stack damage because every hitbox shares hit records.
    spacing = extents[longest] / hit["count"]
    radius = max(round(max(extents[k] for k in others) / 2) + hit["margin"],
                 math.ceil(spacing / 2))
    centers = []
    for index in range(hit["count"]):
        center = [(bounds["min"][k] + bounds["max"][k]) / 2 for k in range(3)]
        center[longest] = bounds["min"][longest] + spacing * (index + 0.5)
        center = [round(v) for v in center]
        if any(not -32768 <= v <= 32767 for v in center) or not 1 <= radius <= 16383:
            raise ValueError("Keyboard hitboxes exceed native signed coordinates")
        centers.append(center)
    vx = _float32(config["launch_velocity"]["x"], "launch x")
    vy = _float32(config["launch_velocity"]["y"], "launch y")
    drift = _float32(config["fall_drift"], "fall drift")
    landing_speed = _float32(config["landing_animation_frames"] / config["landing_lag_ticks"],
                             "landing speed")
    lines = ["// Generated from boris.blend and up_special.json. Do not edit.",
             "scope BorisUSPData: {",
             f"    constant KEYBOARD_DISPLAY(0x{offset:08X})"]
    lines.extend(f"    constant {name}_FRAME({schedule[name]})" for name in USP_MARKERS)
    lines.extend((f"    constant DURATION({schedule['DURATION']})",
                  f"    constant LANDING_LAG_TICKS({config['landing_lag_ticks']})",
                  f"    constant LANDING_ANIMATION_FRAMES({config['landing_animation_frames']})",
                  "    align(4)",
                  "    launch_velocity:",
                  "    float32 " + ", ".join((_format_float(config["launch_velocity"]["x"]),
                                             _format_float(config["launch_velocity"]["y"]))),
                  "    fall_drift:",
                  "    float32 " + _format_float(config["fall_drift"]),
                  "    landing_speed:",
                  "    float32 " + _format_float(config["landing_animation_frames"]
                                                 / config["landing_lag_ticks"]),
                  "    align(4)",
                  "    moveset:",
                  "    Moveset.END_HITBOXES()",
                  f"    Moveset.WAIT({schedule['TURN']})",
                  "    Moveset.SET_FLAG(1)",
                  f"    Moveset.WAIT({schedule['HIT_ON'] - schedule['TURN']})",
                  f"    Moveset.SFX({hit['sfx']})"))
    for x, y, z in centers:
        lines.append(f"    Moveset.HITBOX({HAND_ENGINE_ID}, 0, 0, {x}, {y}, {z}, {radius}, "
                     f"1, 1, {hit['damage']}, 0, 0, 1, {hit['knockback_base']}, "
                     f"{hit['fixed_knockback']}, {hit['knockback_scale']}, {hit['angle']}, "
                     f"0, {hit['sfx_level']})")
    lines.extend((f"    Moveset.WAIT({schedule['HIT_OFF'] - schedule['HIT_ON']})",
                  "    Moveset.END_HITBOXES()", "    Moveset.END()", "}", ""))
    report = {"schedule": schedule, "prop_id": config["prop"]["prop_id"],
              "keyboard_display_offset": offset,
              "launch_velocity": [vx, vy], "fall_drift": drift,
              "landing_speed": landing_speed,
              "landing_lag_ticks": config["landing_lag_ticks"],
              "landing_animation_frames": config["landing_animation_frames"],
              "hitboxes": [{"offset": center, "radius": radius} for center in centers],
              "hit": dict(hit)}
    return "\n".join(lines).encode("ascii"), report
