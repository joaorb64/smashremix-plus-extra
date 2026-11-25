"""Export the dedicated throwing-knife release/rearm timeline from Actions."""
from __future__ import annotations

from .neutral_special import HAND_JOINT

KNIFE_SLOTS = ("KNIFE_GROUND", "KNIFE_AIR")
KNIFE_MARKERS = ("KNIFE_RELEASE", "KNIFE_REARM")


def build_knife_data(attachment, schedules, weapon):
    """Keep animation, throw events and the selected weapon on one contract."""
    if set(schedules) != set(KNIFE_SLOTS):
        raise ValueError("Both ground and air knife schedules are required")
    schedule = schedules[KNIFE_SLOTS[0]]
    if schedule != schedules[KNIFE_SLOTS[1]]:
        raise ValueError("Ground and air knife markers and duration must match")
    if (set(schedule) != {*KNIFE_MARKERS, "DURATION"} or
            any(type(value) is not int for value in schedule.values()) or
            not 0 < schedule["KNIFE_RELEASE"] < schedule["KNIFE_REARM"] < schedule["DURATION"] <= 65535):
        raise ValueError("Knife release and rearm must be ordered integer ticks inside the Action")
    if (weapon["key"] != "throwing_knife" or weapon["projectile"]["kind"] != "knife" or
            len(weapon["angles_degrees"]) != 1 or weapon["flash_mesh"] is not None or
            weapon["flash_duration"] != 0):
        raise ValueError("The throwing Action requires one knife per activation and no muzzle flash")
    if attachment["joint"] != HAND_JOINT:
        raise ValueError("The throwing knife must be attached to hand.R")
    offset = attachment["normal_display_offset"]
    if type(offset) is not int or offset % 8 or not 0 <= offset < 0x3FFFC:
        raise ValueError("The knife requires an aligned native hand display")
    lines = ["// Generated from boris.blend. Do not edit.", "scope BorisKnifeData: {",
             f"    constant WEAPON_ID({weapon['id']})",
             f"    constant HAND_DISPLAY_OFFSET(0x{offset:08X})",
             f"    constant RELEASE_FRAME({schedule['KNIFE_RELEASE']})",
             f"    constant REARM_FRAME({schedule['KNIFE_REARM']})",
             f"    constant DURATION({schedule['DURATION']})", "}", ""]
    return "\n".join(lines).encode("ascii"), {
        "weapon_id": weapon["id"], "hand_joint": HAND_JOINT,
        "hand_display_offset": offset, "schedule": schedule}
