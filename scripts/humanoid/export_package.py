"""Blender half of the export pipeline: evaluate once and stage all assets."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.humanoid.profile import load_profile, PROFILE_PATH, set_walk_animation_length, sha256
from scripts.humanoid.bindings import load_bindings
from scripts.humanoid.rig import RIG_NAME
from scripts.humanoid.export_model import export_model
from scripts.humanoid.export_animation import export_action
from scripts.humanoid.neutral_special import (NEUTRAL_SLOTS, action_schedule, build_neutral_data,
                                             append_bullet_dependency, SWITCH_SLOTS, SWITCH_MARKERS,
                                             build_switch_data)
from scripts.boris.projectile import build_projectile, attribute_offsets
from scripts.boris.weapons import load_weapons, build_weapon_data
from scripts.humanoid.knife_throw import KNIFE_SLOTS, KNIFE_MARKERS, build_knife_data
from scripts.humanoid.locomotion import build_locomotion_data
from scripts.boris.melee import load_melee, action_schedule as melee_schedule, build_melee_data
from scripts.boris.ledge_motion import validate_ledge_timelines
from scripts.boris.taunt import build_taunt_data, encode_voice, VOICE_FILE, ENCODED_VOICE_FILE
from scripts.boris.up_special import USP_SLOTS, USP_MARKERS, load_up_special, build_up_special_data
from scripts.boris.firing import GUN_SLOTS, action_schedule_for, validate_action_schedules
from scripts.boris.lifecycle import build_data as build_lifecycle_data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, default=PROFILE_PATH)
    parser.add_argument("--donor-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--action", help="Diagnostic override: use this Action for every slot")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    profile = load_profile(args.profile)
    rig = bpy.data.objects.get(RIG_NAME)
    bindings = load_bindings(args.profile.parent / "animation_sources.json")
    weapons_path = args.profile.parent / "weapons.json"
    weapons = load_weapons(weapons_path)
    melee_path = args.profile.parent / "melee.json"
    melee = load_melee(melee_path)
    melee_moves = {move["slot"]: move for move in melee["moves"]}
    up_special_path = args.profile.parent / "up_special.json"
    up_special = load_up_special(up_special_path)
    main_data, model_data, model_report = export_model(
        profile, rig, (args.donor_dir / "main.bin").read_bytes(),
        (args.donor_dir / "character.bin").read_bytes(), weapons, [up_special["prop"]])
    if len(model_data) > 256000:
        raise ValueError(f"Boris model exceeds the 256000-byte working budget: {len(model_data)}")
    model_report["resource_budget"] = dict(bytes=len(model_data), target=256000,
                                         hard_limit=0x3FFFC, headroom=0x3FFFC - len(model_data))
    files = {"main.bin": main_data, "character.bin": model_data}
    files[ENCODED_VOICE_FILE], voice_report = encode_voice(args.profile.parent / VOICE_FILE)
    files["BorisLedgeData.asm"] = (args.donor_dir / "BorisLedgeData.asm").read_bytes()
    ledge_report = json.loads((args.donor_dir / "ledge-report.json").read_text(encoding="utf-8"))
    animation_reports = {}
    schedules = {}
    firing_schedules = {}
    weapons_by_key = {weapon['key']:weapon for weapon in weapons}
    switch_schedules = {}
    knife_schedules = {}
    locomotion_report = {}
    melee_schedules = {}
    usp_schedules = {}
    taunt_report = {}
    for destination, binding in bindings.items():
        name = args.action or binding["action"]
        action = bpy.data.actions.get(name)
        if action is None:
            raise ValueError(f"No Action named {name!r} in the source Blender file")
        # A diagnostic Action override retains its full original timeline.
        timing = {} if args.action else {field: binding[field] for field in
                                        ("start", "end", "duration_ticks") if field in binding}
        data, animation_report = export_action(profile, rig, action, loop=binding["loop"], **timing)
        files[f"animations/{destination}.bin"] = data
        animation_reports[destination] = animation_report
        if destination == "TAUNT":
            files["taunt_data.asm"], taunt_report = build_taunt_data(
                [(marker.name, marker.frame) for marker in action.pose_markers],
                animation_report, model_report, voice_report)
        if destination in melee_moves:
            melee_schedules[destination] = melee_schedule(
                melee_moves[destination], [(marker.name, marker.frame) for marker in action.pose_markers],
                animation_report)
        if destination == "RUN":
            files["locomotion_data.asm"], locomotion_report["run"] = build_locomotion_data(
                [(marker.name, marker.frame) for marker in action.pose_markers], animation_report)
        if destination in NEUTRAL_SLOTS:
            schedules[destination] = action_schedule(
                [(marker.name, marker.frame) for marker in action.pose_markers], animation_report)
        if destination in GUN_SLOTS:
            firing_schedules[destination] = action_schedule_for(
                weapons_by_key[GUN_SLOTS[destination]],
                [(marker.name,marker.frame) for marker in action.pose_markers],animation_report)
        if destination in SWITCH_SLOTS:
            switch_schedules[destination] = action_schedule(
                [(marker.name, marker.frame) for marker in action.pose_markers], animation_report,
                SWITCH_MARKERS)
        if destination in KNIFE_SLOTS:
            knife_schedules[destination] = action_schedule(
                [(marker.name, marker.frame) for marker in action.pose_markers], animation_report,
                KNIFE_MARKERS)
        if destination in USP_SLOTS:
            usp_schedules[destination] = action_schedule(
                [(marker.name, marker.frame) for marker in action.pose_markers], animation_report,
                USP_MARKERS)
    validate_ledge_timelines(ledge_report, animation_reports)
    files["lifecycle_data.asm"], lifecycle_report = build_lifecycle_data(rig, bindings, animation_reports, profile)
    firing_report = validate_action_schedules(weapons,firing_schedules)
    attachment = model_report["attachments"].get("rcp90")
    if attachment is None:
        raise ValueError("Boris export requires the authored BorisRCP90 mesh")
    files["nsp_data.asm"], neutral_report = build_neutral_data(profile, attachment, schedules)
    files["dsp_data.asm"], switch_report = build_switch_data(switch_schedules)
    prop = model_report["special_props"].get(up_special["prop"]["prop_id"])
    if prop is None:
        raise ValueError("Boris export requires the authored BorisKeyboard special-prop mesh")
    files["usp_data.asm"], up_report = build_up_special_data(up_special, usp_schedules, prop)
    knife_attachment = model_report["attachments"].get("throwing_knife")
    knife_weapon = next((weapon for weapon in weapons if weapon["key"] == "throwing_knife"), None)
    if knife_attachment is None or knife_weapon is None:
        raise ValueError("Boris export requires the authored throwing knife")
    files["knife_data.asm"], knife_report = build_knife_data(knife_attachment, knife_schedules, knife_weapon)
    files["melee_data.asm"], melee_report = build_melee_data(melee, melee_schedules, model_report)
    files["weapons_data.asm"], weapons_report = build_weapon_data(
        weapons, model_report["attachments"], attribute_offsets(weapons))
    files["bullet.bin"] = build_projectile(weapons)
    files["bullet_reqlist.txt"] = b"END OF REQ LIST\n"
    walk_ticks = animation_reports["WALK"]["duration_ticks"]
    timed_main = set_walk_animation_length(main_data, profile, walk_ticks)
    files["main.bin"], files["main_reqlist.txt"], dependency_report = append_bullet_dependency(profile, timed_main)
    model_report["main_sha256"] = sha256(files["main.bin"])
    model_report["walk_length_ticks"] = walk_ticks
    model_report["bullet_dependency"] = dependency_report
    report = {
        "status": "export_passed_runtime_unverified",
        "blender_version": bpy.app.version_string,
        "source_blend_sha256": hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
        "profile_sha256": hashlib.sha256(args.profile.read_bytes()).hexdigest(),
        "weapons_sha256": hashlib.sha256(weapons_path.read_bytes()).hexdigest(),
        "melee_sha256": hashlib.sha256(melee_path.read_bytes()).hexdigest(),
        "up_special_sha256": hashlib.sha256(up_special_path.read_bytes()).hexdigest(),
        "model": {key: value for key, value in model_report.items() if key != "packed_triangles"},
        "animations": animation_reports,
        "neutral_special": neutral_report,
        "down_special": switch_report,
        "up_special": up_report,
        "firing": firing_report,
        "lifecycle": lifecycle_report,
        "knife_throw": knife_report,
        "locomotion": locomotion_report,
        "taunt": taunt_report,
        "melee": melee_report,
        "ledge_motion": ledge_report,
        "weapons": weapons_report,
        "files": {name: {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                  for name, data in files.items()},
    }
    for name, data in files.items():
        destination = args.output_dir / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
    (args.output_dir / "report.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
