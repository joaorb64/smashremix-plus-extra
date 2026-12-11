"""Extract and validate the native Falcon skeleton used by Humanoid.

Only this module knows the native structures' field offsets.  Asset consumers
use the generated profile, never independent copies of donor offsets.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "extra_characters" / "Boris"
PROFILE_PATH = PACKAGE / "profile.json"
SENTINEL = 0x3FFFC
MAIN_ID, MODEL_ID = 0xEC, 0x14C
DESCRIPTOR_STRIDE = 44
ATTR_SIZE = 0x348
# FTAttributes.walk{slow,middle,fast}_anim_length, all f32 game ticks.
# Cargo-walk lengths follow these fields and are intentionally unchanged.
WALK_LENGTH_OFFSETS = (0x04, 0x08, 0x0C)
COMMON_START = 4
# Offsets within the engine's FTAttributes structure, not donor file offsets.
ATTR = dict(setup_parts=0x29C, animlock=0x2A0, effect_joint_ids=0x2A4,
            hiddenparts=0x2D0, commonparts=0x2D4, modelparts=0x328,
            textureparts=0x330, item_heavy=0x334, item_light=0x33C,
            skeleton=0x344)
NAMES = ("root", "pelvis", "spine", "shoulder.L", "upper_arm.L", "forearm.L",
         "hand.L", "neck", "head", "shoulder.R", "upper_arm.R", "forearm.R",
         "hand.R", "item_light", "accessory", "hip.L", "thigh.L", "shin.L",
         "ankle.L", "foot.L", "hip.R", "thigh.R", "shin.R", "ankle.R",
         "foot.R", "item_heavy")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def set_walk_animation_length(main: bytes, profile: dict, duration_ticks: int) -> bytes:
    """Bind all three native walk rates to the exported WALK cycle length."""
    if type(duration_ticks) is not int or duration_ticks <= 0:
        raise ValueError("Walk duration must be a positive integer number of game ticks")
    try:
        encoded = struct.pack(">f", duration_ticks)
    except (OverflowError, struct.error) as error:
        raise ValueError("Walk duration cannot be represented by native f32 lengths") from error
    if struct.unpack(">f", encoded)[0] != duration_ticks:
        raise ValueError("Walk duration must be exactly representable by native f32 lengths")
    attributes = profile["engine"]["attribute_offset"]
    if (type(attributes) is not int or attributes < 0
            or profile["engine"]["attribute_size"] != ATTR_SIZE
            or attributes + ATTR_SIZE > len(main)):
        raise ValueError("Profile FTAttributes range is outside the generated main resource")
    data = bytearray(main)
    for offset in WALK_LENGTH_OFFSETS:
        data[attributes + offset:attributes + offset + 4] = encoded
    return bytes(data)


def u32(data: bytes, offset: int) -> int:
    return struct.unpack_from(">I", data, offset)[0]


def target(data: bytes, field: int) -> int:
    """Target byte offset from the low half of a native relocation word."""
    return (u32(data, field) & 0xFFFF) * 4


def chain(data: bytes, head: int) -> list[int]:
    fields, seen = [], set()
    while head != SENTINEL:
        if head in seen or head % 4 or not 0 <= head <= len(data) - 4:
            raise ValueError(f"Invalid relocation chain at {head:#x}")
        seen.add(head)
        fields.append(head)
        head = (u32(data, head) >> 16) * 4
    return fields


def load_profile(path: Path = PROFILE_PATH) -> dict:
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if value.get("schema") != "humanoid-skeleton-v1":
        raise ValueError("Unsupported humanoid skeleton profile")
    joints = value["joints"]
    if [j["index"] for j in joints] != list(range(len(joints))):
        raise ValueError("Profile joint order is invalid")
    if len({j["name"] for j in joints}) != len(joints):
        raise ValueError("Profile joint names must be unique")
    for j in joints:
        parent = j["parent"]
        if parent is not None and not 0 <= parent < j["index"]:
            raise ValueError(f"Invalid parent on {j['name']}")
        if j["engine_id"] != j["index"] + value["engine"]["common_start"]:
            raise ValueError(f"Invalid engine joint ID on {j['name']}")
        for values in j["bind_local"].values():
            if len(values) != 3 or not all(math.isfinite(v) for v in values):
                raise ValueError(f"Invalid rest transform on {j['name']}")
    authoring = value.get("authoring", {})
    for field in ("translation_joints", "immutable_joints"):
        indices = authoring.get(field)
        if (not isinstance(indices, list)
                or any(type(index) is not int or not 0 <= index < len(joints)
                       for index in indices)
                or len(indices) != len(set(indices))):
            raise ValueError(f"authoring.{field} must contain unique, valid integer joint indices")
    if set(authoring["translation_joints"]) & set(authoring["immutable_joints"]):
        raise ValueError("Authoring translation and immutable joints must be disjoint")
    return value


def read_donor(rom: Path) -> tuple[dict, bytes, bytes]:
    sys.path.insert(0, str(ROOT))
    from SSB import N64, SSBtbl
    table = SSBtbl.fromROM(N64(Path(rom).read_bytes()))
    entries = {"main": table[MAIN_ID], "character": table[MODEL_ID]}
    data = {name: entry.extract("data") for name, entry in entries.items()}
    resources = {}
    for name, entry in entries.items():
        dependencies = [int.from_bytes(entry.idx[i:i + 2], "big")
                        for i in range(0, len(entry.idx), 2)]
        resource_head = SENTINEL if entry.res is None else entry.res
        external = chain(data[name], resource_head)
        if len(external) != len(dependencies):
            raise ValueError(f"{name}: dependency and relocation counts disagree")
        resources[name] = {"file_id": MAIN_ID if name == "main" else MODEL_ID,
                           "bytes": len(data[name]), "sha256": sha256(data[name]),
                           "table_head": entry.tbl, "resource_head": resource_head,
                           "dependencies": dependencies,
                           "external_fields": dict(zip(external, dependencies))}
        chain(data[name], entry.tbl)
    return resources, data["main"], data["character"]


def derive_profile(resources: dict, main: bytes, model: bytes) -> dict:
    # Native main resources end with FTAttributes. Check a fixed format field
    # before resolving any structural pointers from it.
    attrs = len(main) - ATTR_SIZE
    if u32(main, attrs + 0xE4) != 0x00640064:
        raise ValueError("Donor FTAttributes layout differs from the supported format")
    ptr = lambda name: target(main, attrs + ATTR[name])
    common = ptr("commonparts")
    high, low = target(main, common), target(main, common + 16)
    setup = list(struct.unpack_from(">2I", main, ptr("setup_parts")))
    locks = list(struct.unpack_from(">2I", main, ptr("animlock")))
    joints, levels, displays, low_differences = [], [], [], []
    for i, name in enumerate(NAMES):
        off = high + i * DESCRIPTOR_STRIDE
        kind = u32(model, off)
        depth = kind & 0xFFF
        parent = None if depth == 0 else next(
            (j for j in range(i - 1, -1, -1) if levels[j] == depth - 1), None)
        if depth and parent is None:
            raise ValueError(f"Descriptor {i} has no parent")
        levels.append(depth)
        values = struct.unpack_from(">9f", model, off + 8)
        if u32(model, low + i * DESCRIPTOR_STRIDE) != kind:
            raise ValueError("High/low skeleton topologies differ")
        low_values = struct.unpack_from(">9f", model, low + i * DESCRIPTOR_STRIDE + 8)
        if values != low_values:
            low_differences.append({"joint": i, "native_bind": list(low_values)})
        joints.append({"index": i, "name": name, "parent": parent,
                       "engine_id": COMMON_START + i, "kind_depth": kind,
                       "bind_local": {"translation": list(values[:3]),
                                      "rotation_radians": list(values[3:6]),
                                      "scale": list(values[6:])},
                       "animation_locked": bool(locks[i // 32] & (1 << (31 - i % 32))),
                       "setup": bool(setup[i // 32] & (1 << (31 - i % 32)))})
        for detail, head in (("high", high), ("low", low)):
            field = head + i * DESCRIPTOR_STRIDE + 4
            dl = target(model, field)
            if dl:
                displays.append({"joint": i, "detail": detail,
                                 "field": field, "target": dl})
    if u32(model, high + len(joints) * DESCRIPTOR_STRIDE) != 18:
        raise ValueError("Donor joint count differs from the supported skeleton")
    external = resources["main"]["external_fields"]
    for field in (common, common + 16):
        if external.get(field) != MODEL_ID:
            raise ValueError("Main/model descriptor dependency mismatch")
    container = ptr("modelparts")
    part_tables = [(i, target(main, container + 4 * i)) for i in range(len(joints))
                   if u32(main, container + 4 * i)]
    bounds = sorted({container, *(p for _, p in part_tables)})
    variants = []
    for joint, start in part_tables:
        end = next(bound for bound in bounds if bound > start)
        if (end - start) % 40:
            raise ValueError("Model variant table does not contain high/low pairs")
        for field in range(start, end, 20):
            if external.get(field) != MODEL_ID:
                raise ValueError("Model variant points outside the donor model")
            variants.append({"joint": joint, "variant": (field - start) // 40,
                             "detail": "high" if (field - start) % 40 == 0 else "low",
                             "field": field, "target": target(main, field),
                             "material_field": field + 4,
                             "costume_animation_field": field + 8,
                             "animation_field": field + 12})
    skeleton = ptr("skeleton")
    skeleton_table = target(main, skeleton + 4)
    skeleton_displays = [{"joint": i, "field": skeleton_table + i * 8,
                          "target": target(main, skeleton_table + i * 8)}
                         for i in range(len(joints)) if u32(main, skeleton_table + i * 8)]
    hidden = [dict(zip(("root_engine_id", "parent_engine_id", "initialize_matrix", "joint_kind"),
                      struct.unpack_from(">4I", main, ptr("hiddenparts") + i * 16)))
              for i in range(4)]
    # Blender X right, Y back, Z up -> runtime X right, Y up, Z forward.
    # One runtime unit is 0.003 Blender units (roughly human scale).
    return {
        "schema": "humanoid-skeleton-v1", "status": "candidate",
        "donor": {name: {k: v for k, v in resource.items() if k != "external_fields"}
                  for name, resource in resources.items()},
        "authoring_to_runtime": [[1 / 0.003, 0.0, 0.0], [0.0, 0.0, 1 / 0.003], [0.0, -1 / 0.003, 0.0]],
        "authoring": {"translation_joints": [1], "scale_allowed": False,
                      "body_root_joint": 1,
                      "immutable_joints": [0, 13, 14, 25],
                      "compatibility_joints": [0, 3, 9, 13, 14, 15, 18, 20, 23, 25],
                      "note": "Pose the anatomical FK bones; translate pelvis. Hidden compatibility bones retain donor rest transforms. Gameplay movement remains engine-owned."},
        "engine": {"common_start": COMMON_START, "descriptor_joint_count": len(joints),
                   "attribute_offset": attrs, "attribute_size": ATTR_SIZE,
                   "setup_words": setup, "animation_lock_words": locks,
                   "hidden_parts": hidden, "topn_owned_by_gameplay": True,
                   "custom_action_flags": 1,
                   "animation_note": "Custom actions release native animation locks and include no hidden-joint flags. Slots follow descriptor order. Gameplay TopN is absent; author body movement on pelvis."},
        "descriptor": {"stride_bytes": DESCRIPTOR_STRIDE, "high_offset": high, "low_offset": low,
                       "terminator_kind": 18, "native_low_bind_differences": low_differences,
                       "export_bind_policy": "Write profile joints.bind_local into both detail levels."},
        "joints": joints,
        "visuals": {"descriptor_displays": displays, "model_variants": variants,
                    "electric_skeleton_displays": skeleton_displays,
                    "common_parts_offset": common, "model_parts_offset": container,
                    "texture_parts_offset": ptr("textureparts")},
        "attachments": {"item_light": u32(main, attrs + ATTR["item_light"]),
                        "item_heavy": u32(main, attrs + ATTR["item_heavy"]),
                        "effects": list(struct.unpack_from(">5I", main, attrs + ATTR["effect_joint_ids"]))},
        "sources": ["https://github.com/VetriTheRetri/ssb-decomp-re/blob/main/src/ft/fttypes.h",
                    "https://github.com/VetriTheRetri/ssb-decomp-re/blob/main/src/ft/ftmanager.c",
                    "https://github.com/VetriTheRetri/ssb-decomp-re/blob/main/src/ft/ftparam.c",
                    "https://github.com/VetriTheRetri/ssb-decomp-re/blob/main/src/relocData/236_CaptainMain.c"],
    }


def initialize(rom: Path, package: Path = PACKAGE) -> dict:
    if package.exists() and any(package.iterdir()):
        raise FileExistsError(
            "Native initialization requires an empty output directory; it must not overwrite authored assets.")
    resources, main, model = read_donor(rom)
    profile = derive_profile(resources, main, model)
    package.mkdir(parents=True, exist_ok=True)
    for name, data in (("main", main), ("character", model)):
        (package / f"{name}.bin").write_bytes(data)
        lines = ["${CHARACTER}" if file_id == MODEL_ID else f"{file_id:04X} native donor resource"
                 for file_id in resources[name]["dependencies"]]
        (package / f"{name}_reqlist.txt").write_text("\n".join([*lines, "END OF REQ LIST"]) + "\n", encoding="utf-8")
    (package / "profile.json").write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")
    config = ['# Generated native donor baseline; model export may update offsets.', 'offsets:']
    for name in ("main", "character"):
        config.append(f'  {name}: ["{resources[name]["table_head"]:04X}", "{resources[name]["resource_head"]:04X}"]')
    config += ['definitions:', '  base_character: CAPTAIN', 'name: "Boris"', 'num_costumes: 6',
               'files: ["0x0", "0x15E", "0x14D", "0x0"]', 'shield_pose: "0x14E"',
               'results:', '  name: "Boris"', '  name_scale: 0.8', '  name_x: 32', '  wins_x: 174']
    (package / "config.yaml").write_text("\n".join(config) + "\n", encoding="utf-8")
    (package / "main.asm").write_text(
        "// Native Falcon gameplay and animation baseline; no overrides.\n", encoding="utf-8")
    return profile


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("initialize", "verify"))
    parser.add_argument("--rom", type=Path, default=ROOT / "smashremix/roms/original.z64")
    parser.add_argument("--package", type=Path, default=PACKAGE,
                        help="Empty output directory for initialize; profile directory for verify")
    args = parser.parse_args()
    if args.command == "initialize":
        result = initialize(args.rom, args.package)
    else:
        result = load_profile(args.package / "profile.json")
        resources, native_main, native_model = read_donor(args.rom)
        derived = derive_profile(resources, native_main, native_model)
        if result != derived:
            raise SystemExit("Profile differs from the verified native donor")
    print(f"Boris: {len(result['joints'])} joints; native donor profile {args.command} passed")


if __name__ == "__main__":
    main()
