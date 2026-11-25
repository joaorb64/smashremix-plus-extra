"""Validate the authored weapon registry and generate immutable native records."""
from __future__ import annotations

import json
import math
from pathlib import Path
import re
import struct

from scripts.humanoid.neutral_special import HAND_JOINT, validate_muzzle
from scripts.boris.firing import action_ids, declared_schedule

REGISTRY_PATH = Path(__file__).resolve().parents[2] / "extra_characters/Boris/weapons.json"
FIELDS = {"id", "key", "mesh", "flash_mesh", "damage", "speed", "lifetime",
          "flash_duration", "shot_sound", "angles_degrees"}


def projectile_config(weapon):
    """Resolve validated, immutable family data without mutating authored input."""
    config = weapon.get("projectile")
    if config is None:
        return dict(kind="bullet", radius=50, angle=361, knockback_scale=15,
                    knockback_base=10, appearance=dict(length=150, width=18,
                    core_color=[255, 249, 180, 255], edge_color=[230, 143, 20, 255]))
    required = {"kind", "radius", "angle", "knockback_scale", "knockback_base", "appearance"}
    if not isinstance(config, dict) or not required <= set(config) or set(config) - required - {"blast"}:
        raise ValueError("Projectile configuration fields differ from the contract")
    kind = config["kind"]
    if kind not in ("bullet", "laser", "rocket", "knife"):
        raise ValueError("Unsupported projectile kind")
    for name, upper in (("radius", 65535), ("angle", 1023), ("knockback_scale", 1023), ("knockback_base", 1023)):
        value = config[name]
        if type(value) is not int or not (1 if name == "radius" else 0) <= value <= upper:
            raise ValueError(f"Invalid packed projectile {name}")
    appearance = config["appearance"]
    if not isinstance(appearance, dict) or set(appearance) != {"length", "width", "core_color", "edge_color"}:
        raise ValueError("Projectile requires complete appearance geometry")
    for dimension in ("length", "width"):
        value = appearance[dimension]
        if type(value) is not int or not 2 <= value <= 32766 or value % 2:
            raise ValueError("Projectile dimensions must be positive even native integers")
    if appearance["width"] > appearance["length"]:
        raise ValueError("Projectile width must not exceed its length")
    if kind == "knife" and (appearance["length"] < 60 or appearance["width"] < 12):
        raise ValueError("Knife geometry needs length at least 60 and width at least 12 for its grip and blade")
    for name in ("core_color", "edge_color"):
        color = appearance[name]
        if (not isinstance(color, list) or len(color) != 4 or
                any(type(channel) is not int or not 0 <= channel <= 255 for channel in color) or color[3] != 255):
            raise ValueError("Projectile colors require four opaque byte channels")
    if kind == "rocket":
        blast = config.get("blast")
        if (not isinstance(blast, dict) or set(blast) != {"radius", "lifetime"} or
                type(blast["radius"]) is not int or type(blast["lifetime"]) is not int or
                blast != {"radius": 180, "lifetime": 4}):
            raise ValueError("Rocket native blast requires radius 180 and lifetime 4")
    elif "blast" in config:
        raise ValueError("Only rockets support blast configuration")
    return config


def validate_registry(document):
    if not isinstance(document, dict) or set(document) != {"weapons"}:
        raise ValueError("Weapon registry requires exactly a weapons list")
    weapons = document["weapons"]
    if not isinstance(weapons, list) or not 1 <= len(weapons) <= 256:
        raise ValueError("Weapon registry needs 1..256 entries")
    keys, names = set(), set()
    for index, weapon in enumerate(weapons):
        if not isinstance(weapon, dict) or not FIELDS <= set(weapon) or set(weapon) - FIELDS - {"projectile", "firing"}:
            raise ValueError("Weapon entry fields differ from the registry contract")
        if "projectile" in weapon and weapon["projectile"] is None:
            raise ValueError("Projectile configuration cannot be null")
        projectile_config(weapon)
        if type(weapon["id"]) is not int or weapon["id"] != index:
            raise ValueError("Stable weapon IDs must be contiguous in cycle order starting at zero")
        key = weapon["key"]
        if not isinstance(key, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", key) or key in keys:
            raise ValueError("Weapon keys must be unique assembly-safe identifiers")
        keys.add(key)
        for field in ("mesh", "flash_mesh"):
            name = weapon[field]
            if field == "flash_mesh" and name is None:
                continue
            if not isinstance(name, str) or not name.strip() or name in names:
                raise ValueError("Weapon and flash mesh names must be distinct and unique")
            names.add(name)
        for field, lower, upper in (("damage", 1, 255), ("lifetime", 1, 65535),
                                    ("flash_duration", 0, 65535), ("shot_sound", 0, 65535)):
            if type(weapon[field]) is not int or not lower <= weapon[field] <= upper:
                raise ValueError(f"Invalid weapon {field}")
        if (weapon["flash_mesh"] is None) != (weapon["flash_duration"] == 0):
            raise ValueError("A flash-free weapon requires null flash_mesh and zero flash_duration together")
        if projectile_config(weapon)["kind"] == "knife" and weapon["flash_mesh"] is not None:
            raise ValueError("Throwing knives have no muzzle flash")
        speed = weapon["speed"]
        if type(speed) not in (int, float) or not math.isfinite(speed) or not 0 < speed <= 32767:
            raise ValueError("Weapon speed must be a finite positive native velocity")
        angles = weapon["angles_degrees"]
        if (not isinstance(angles, list) or not 1 <= len(angles) <= 3 or
                any(type(a) not in (int, float) or not math.isfinite(a) or not -90 < a < 90 for a in angles)):
            raise ValueError("Weapon requires one to three finite forward-facing shot angles")
        if projectile_config(weapon)['kind'] == 'knife':
            if 'firing' in weapon:
                raise ValueError('Knife timing belongs to its dedicated throwing Actions')
        else:
            declared_schedule(weapon)
    if weapons[0]["key"] != "rcp90":
        raise ValueError("RC-P90 must remain the default stable ID zero")
    return weapons


def load_weapons(path=REGISTRY_PATH):
    return validate_registry(json.loads(Path(path).read_text(encoding="utf-8")))


def float_literal(value):
    value = struct.unpack(">f", struct.pack(">f", value))[0]
    return format(value, ".9g") if value % 1 else f"{value:.1f}"


def build_weapon_data(weapons, attachments, attribute_offsets):
    validate_registry({"weapons": weapons})
    keys = {weapon["key"] for weapon in weapons}
    if set(attachments) != keys or set(attribute_offsets) != keys:
        raise ValueError("Every registered weapon requires exactly one model/flash and projectile configuration")
    fields = {"GUN_DISPLAY": 0, "FLASH_DISPLAY": 4, "MUZZLE": 8, "PROJECTILE": 0x14,
              "SPEED": 0x18, "LIFETIME": 0x1C, "FLASH_DURATION": 0x20,
              "SHOT_SOUND": 0x24, "SHOT_VECTORS": 0x28, "SHOT_COUNT": 0x40,
              "LAUNCH_CALLBACK": 0x44, "ACTIONS": 0x48, "FIRING_DATA": 0x4C}
    lines = ["// Generated from weapons.json and boris.blend. Do not edit.",
             "scope BorisWeaponsData: {", f"    constant COUNT({len(weapons)})",
             "    constant RECORD_SIZE(0x50)"]
    lines.extend(f"    constant {key}(0x{value:02X})" for key, value in fields.items())
    lines.extend(["    OS.align(16)", "    weapons:"])
    report = []
    for weapon in weapons:
        key, attachment = weapon["key"], attachments[weapon["key"]]
        if attachment["joint"] != HAND_JOINT:
            raise ValueError("Weapon and flash must be owned by hand.R")
        offsets = [attachment.get(field) for field in ("display_offset", "flash_display_offset")]
        if weapon["flash_mesh"] is None:
            if offsets[1] is not None or attachment.get("flash_geometry_display_offset") is not None:
                raise ValueError("A flash-free weapon cannot contain flash geometry")
            offsets[1] = offsets[0]  # Safe table alias; no flash mesh or dummy triangle.
        if any(type(value) is not int or value % 8 or not 0 <= value < 0x3FFFC for value in offsets):
            raise ValueError("Weapon requires aligned gun and flash display offsets")
        if offsets[0] == offsets[1] and weapon["flash_mesh"] is not None:
            raise ValueError("Gun and flash displays must be separate")
        attr = attribute_offsets[key]
        if type(attr) is not int or attr % 4 or not 0 <= attr < 0x3FFFC:
            raise ValueError("Projectile attributes require an aligned resource offset")
        muzzle = validate_muzzle(attachment["muzzle_local"])
        vectors = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in weapon["angles_degrees"]]
        # Keep fixed offsets for all three authored shot slots. The runtime
        # checks SHOT_COUNT before accessing a vector or producing any effect.
        padded_vectors = vectors + [(0.0, 0.0)] * (3 - len(vectors))
        config = projectile_config(weapon)
        launch = f"BorisProjectiles.{config['kind']}_launch_" if config["kind"] in ("rocket", "knife") else "0"
        ground,air = action_ids(key)
        firing = f'firing_{key}' if config['kind'] != 'knife' else '0'
        lines.extend([f"    // {weapon['id']}: {key}",
                      f"    dw 0x{offsets[0]:08X}, 0x{offsets[1]:08X}",
                      "    float32 " + ", ".join(map(float_literal, muzzle)),
                      f"    dw projectile_{key}", f"    float32 {float_literal(weapon['speed'])}",
                      f"    dw {weapon['lifetime']}, {weapon['flash_duration']}, 0x{weapon['shot_sound']:04X}",
                      "    float32 " + ", ".join(float_literal(v) for pair in padded_vectors for v in pair),
                      f"    dw {len(vectors)}, {launch}",
                      f"    dh 0x{ground:04X}, 0x{air:04X}", f"    dw {firing}"])
        report.append({**weapon, **attachment, "attribute_offset": attr,
                       "shot_count": len(vectors), "shot_vectors": vectors,
                       "ground_action": ground, "air_action": air})
    for weapon in weapons:
        if projectile_config(weapon)['kind'] == 'knife':
            continue
        schedule = declared_schedule(weapon)
        lines.extend(['    OS.align(4)', f"    firing_{weapon['key']}:",
                      f"    dw {schedule['DURATION']}, {len(weapon['angles_degrees'])+2}",
                      f"    dw {schedule['GUN_SHOW']}, BorisNSP.show_gun_"])
        for ordinal in range(len(weapon['angles_degrees'])):
            lines.append(f"    dw {schedule[f'SHOT_{ordinal+1}']}, BorisNSP.fire_")
        lines.append(f"    dw {schedule['GUN_HIDE']}, BorisNSP.hide_gun_")
    for weapon in weapons:
        key = weapon["key"]
        kind = projectile_config(weapon)["kind"]
        main, stage, hit = "BorisNSP.projectile_main_", "BorisNSP.projectile_stage_", "BorisNSP.projectile_hit_"
        if kind == "laser":
            stage, hit = "BorisProjectiles.laser_stage_", "BorisProjectiles.laser_hit_"
        elif kind == "rocket":
            main, stage, hit = "BorisProjectiles.rocket_main_", "BorisProjectiles.rocket_stage_", "BorisProjectiles.rocket_detonate_"
        elif kind == "knife":
            main = "BorisProjectiles.knife_main_"
        reflect = "BorisProjectiles.knife_reflect_" if kind == "knife" else "0x80168A14"
        absorb = "BorisNSP.projectile_hit_" if kind == "laser" else "0"
        lines.extend(["    OS.align(16)", f"    projectile_{key}:",
                      "    dw 0, 1, Character.BORIS_file_6_ptr",
                      f"    dw 0x{attribute_offsets[key]:08X}, 0x1C000000",
                      f"    dw {main}, {stage}",
                      f"    dw {hit}, {hit}",
                      f"    dw {hit}, {hit}",
                      f"    dw {reflect}, {absorb}, 0, 0, 0"])
    lines.extend(["}", ""])
    return "\n".join(lines).encode("ascii"), report
