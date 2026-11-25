"""Derive Boris's run events from the exported Action's actual timeline."""
from __future__ import annotations

import math


RUN_MARKERS = ("RUN_STEP_LEFT", "RUN_STEP_RIGHT")


def build_locomotion_data(markers, animation_report):
    """Return generated assembly and cadence data, including crop/retime."""
    start, end = animation_report["source_start"], animation_report["source_end"]
    duration = animation_report["duration_ticks"]
    if (type(start) not in (int, float) or type(end) not in (int, float)
            or not math.isfinite(start) or not math.isfinite(end) or end <= start
            or type(duration) is not int or not 1 <= duration <= 65535
            or animation_report["loop"] is not True):
        raise ValueError("Run events require a looping animation with a finite positive timeline")
    found = {}
    for name, frame in markers:
        if name not in RUN_MARKERS:
            continue
        if name in found:
            raise ValueError(f"Run marker {name} is duplicated")
        if type(frame) not in (int, float) or not math.isfinite(frame):
            raise ValueError(f"Run marker {name} must be a finite source frame")
        tick = (frame - start) * duration / (end - start)
        if not math.isfinite(tick):
            raise ValueError(f"Run marker {name} must map to a finite game tick")
        rounded = round(tick)
        if abs(tick - rounded) > 1e-5 or not 0 <= rounded < duration:
            raise ValueError(f"Run marker {name} must map to an integer tick before the loop endpoint")
        found[name] = rounded
    if set(found) != set(RUN_MARKERS):
        raise ValueError("Run Action requires RUN_STEP_LEFT and RUN_STEP_RIGHT markers")
    if found["RUN_STEP_LEFT"] >= found["RUN_STEP_RIGHT"]:
        raise ValueError("Run markers must satisfy left < right")
    timing = {**found, "RUN_DURATION": duration}
    lines = ["// Generated from boris.blend. Do not edit.", "scope BorisLocomotionData: {"]
    lines.extend(f"    constant {name}({value})" for name, value in timing.items())
    lines.extend(("}", ""))
    return "\n".join(lines).encode("ascii"), timing
