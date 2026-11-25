"""Verify the exact Gengar resources and attributes in a fresh scoped ROM.

This is compilation/injection evidence, not a substitute for live gameplay.
Resource IDs come from this build's File.asm and fighter ID from its assembly
log. Model/HUD and compiled attributes are compared to staged import payloads.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from SSB import N64, SSBtbl
import yaml
from scripts.gengar_lick import moveset as lick_moveset


def sha(data):
    return hashlib.sha256(data).hexdigest()


def compiled_runtime(rom: bytes, symbol_log: Path, ids: dict, fighter: int) -> dict:
    """Follow assembled pointers, rather than trusting the source declarations."""
    labels = {name: int(address, 16) for address, name in re.findall(
        r"^([0-9a-fA-F]{8})\s+(\S+)$", symbol_log.read_text(), re.M)}

    def address(name):
        if name not in labels:
            raise ValueError(f"fresh assembler symbols lack {name}")
        return labels[name]

    def at(ram, fmt):
        # main.asm explicitly maps injected code at ROM 0x2C00000 to this RAM.
        offset = ram - 0x80400000 + 0x2C00000
        if not 0x80400000 <= ram < 0x80800000 or offset + struct.calcsize(fmt) > len(rom):
            raise ValueError(f"assembled pointer outside injected code: {ram:#x}")
        return struct.unpack_from(fmt, rom, offset)

    jump = address("Gengar.Flight.jump_initial_")
    hook = struct.unpack_from(">2I", rom, 0xBA7B4)
    if hook != (0x08000000 | ((jump >> 2) & 0x03FFFFFF), 0):
        raise ValueError("ROM does not contain the assembled Gengar jump hook")
    lifts = at(address("Gengar.Flight.lift_actions"), ">5I")
    if lifts != tuple(range(0xF0, 0xF5)):
        raise ValueError(f"flight actions overlap donor specials or unexpected slots: {lifts}")
    velocities = at(address("Gengar.Flight.lift_velocities"), ">5f")
    if velocities != (64., 60., 52., 47., 40.):
        raise ValueError(f"assembled lift impulses differ: {velocities}")
    action_base, params_base = address("Character.GENGAR_action_array"), address("Character.GENGAR_param_array")
    actions = []
    for index, action in enumerate(lifts, 1):
        header, update, interrupt, physics, collision = at(action_base + (action - 0xDC) * 20, ">5I")
        if (update, interrupt, physics, collision) != (0x8013FB00, 0x8013FB2C, 0x800D91EC, 0x800DE978):
            raise ValueError(f"wrong assembled flight callbacks for {action:#x}")
        param_id = header >> 22
        animation, command, flags = at(params_base + param_id * 12, ">3I")
        if (animation, command, flags) != (ids[f"GENGAR_ANIM_FLIGHT_LIFT_{index}"], 0x80000000, 1):
            raise ValueError(f"flight {action:#x} has incorrect compiled animation/command/flags")
        actions.append(dict(action=f"0x{action:X}", parameter_id=param_id, animation_id=f"0x{animation:X}", flags=flags))
    lick = []
    # bass omits `insert` constants from its symbol log. Follow each actual
    # compiled parameter pointer and compare its bytes, rather than requiring
    # a nonexistent label record or trusting a source address.
    command_address = None
    command = lick_moveset()
    for action, stem, update, physics, collision, initial, table in (
            (0xE5, 'DSPG', 0x800D94C4, 0x800D8BB4, 'ground_collision_', 'ground_initial_', 'ground_dsp'),
            (0xE6, 'DSPA', 0x800D94E8, 0x800D90E0, 'air_collision_', 'air_initial_', 'air_dsp')):
        header, main, interrupt, motion, collide = at(action_base + (action - 0xDC) * 20, '>5I')
        if (main, interrupt, motion, collide) != (update, 0, physics, address('Gengar.Lick.' + collision)):
            raise ValueError(f'incorrect lick callbacks for {action:#x}')
        param_id = header >> 22
        animation, moveset, flags = at(params_base + param_id * 12, '>3I')
        if command_address is None: command_address = moveset
        if (animation, moveset, flags) != (ids['GENGAR_ANIM_' + stem], command_address, 0x10000001):
            raise ValueError(f'incorrect lick animation/attack pointer for {action:#x}')
        if bytes(at(moveset, f'>{len(command)}B')) != command:
            raise ValueError('compiled down B differs from the package-owned lick attack')
        initializer = at(address(f'Character.{table}.table') + fighter * 4, '>I')[0]
        if initializer != address('Gengar.Lick.' + initial):
            raise ValueError(f'{table} still uses an unrelated initializer')
        lick.append(dict(action=f'0x{action:X}', animation_id=f'0x{animation:X}', initializer=f'0x{initializer:X}'))
    if at(address('Character.ai_behaviour.table') + fighter * 4, '>I')[0] != address('Gengar.CPU_ATTACKS'):
        raise ValueError('Gengar still uses the donor CPU attack table')
    if at(address('Character.cpu_post_process.table') + fighter * 4, '>I')[0] != 0:
        raise ValueError('Disable-only CPU restrictions remain enabled')
    render = address("Gengar.Presentation.render_update_")
    dispatch = address("CharEnvColor.override_env_color_._fix_parts")
    # Load character ID, compare this build's fighter ID, skip the new jump for
    # every other fighter, then dispatch Gengar through the preserving wrapper.
    instructions = at(dispatch, ">6I")
    if instructions != (0x8FCA0008, 0x34190000 | fighter, 0x15590003, 0, 0x08000000 | ((render >> 2) & 0x03FFFFFF), 0):
        raise ValueError(f"unexpected compiled presentation dispatch: {instructions}")
    return dict(jump_hook_rom="0xBA7B4", jump_initializer=f"0x{jump:X}",
                lift_actions=actions, lift_velocities=list(velocities),
                presentation_render=f"0x{render:X}", presentation_dispatch=f"0x{dispatch:X}",
                lick_actions=lick, lick_moveset_sha256=sha(command),
                symbol_log_sha256=sha(symbol_log.read_bytes()))


def verify(rom_path: Path, file_asm: Path, assembly_log: Path,
           staging: Path, expected_sha256: str | None = None,
           symbol_log: Path | None = None) -> dict:
    rom = rom_path.read_bytes()
    digest = sha(rom)
    if expected_sha256 and digest != expected_sha256.lower():
        raise ValueError("ROM hash differs from the requested candidate")
    image = N64(rom)
    if image.crc() != image.calccrc('6103'):
        raise ValueError('ROM header checksum does not match its actual CIC6103 payload')
    symbols = file_asm.read_text(encoding="utf-8")
    log = assembly_log.read_text(encoding="utf-8", errors="replace")
    if "edit_action aborted" in log or "NOT ENOUGH ACTION SLOTS" in log:
        raise ValueError("assembler ignored an action edit; resolve warnings before packaging")
    fighter_ids = re.findall(r"^GENGAR ID:\s*(0x[0-9a-fA-F]+)", log, re.M)
    if not fighter_ids or not re.search(r"Added Character:\s*GENGAR\b", log):
        raise ValueError("assembly log does not identify a scoped Gengar build")
    ids = {name: int(value, 16) for name, value in re.findall(
        r"constant\s+(GENGAR_[A-Za-z0-9_]+)\(0x([0-9a-fA-F]+)\)", symbols)}
    if not {"GENGAR_MAIN", "GENGAR_CHARACTER"} <= set(ids):
        raise ValueError("current File.asm lacks the Gengar resource pair")
    entries = SSBtbl.fromROM(N64(rom))
    staged = {path.stem.upper(): path for path in staging.glob("*.bin")}
    records, unresolved = [], []
    for name, resource_id in sorted(ids.items()):
        if name.startswith("GENGAR_ANIM_"):
            path = staging / "animations" / (name.removeprefix("GENGAR_ANIM_") + ".bin")
        else:
            path = staged.get(name.removeprefix("GENGAR_").removeprefix("FILE_").upper())
        if path is None or not path.is_file():
            unresolved.append(name)
            continue
        actual, expected = bytes(entries[resource_id].extract("data")), path.read_bytes()
        records.append(dict(name=name, resource_id=f"0x{resource_id:X}",
                            staged_path=str(path), matched=actual == expected,
                            bytes=len(actual), sha256=sha(actual)))
    if unresolved:
        raise ValueError(f"Gengar resources have no staged import payload: {unresolved}")
    failed = [record["name"] for record in records if not record["matched"]]
    if failed:
        raise ValueError(f"built resources differ from staged imports: {failed}")
    main = bytes(entries[ids["GENGAR_MAIN"]].extract("data"))
    attr = main.rfind(bytes.fromhex("00640064")) - 228
    if attr < 0 or attr + 0x348 > len(main):
        raise ValueError("built main resource has no complete fighter attributes")
    config = yaml.safe_load((ROOT / "extra_characters/Gengar/config.yaml").read_text())
    fields = {"base_jump_height": 0x40, "aerial_jump_height": 0x48,
              "aerial_acceleration": 0x4C, "aerial_speed_max_x": 0x50,
              "gravity": 0x58, "max_fall_speed": 0x5C, "fast_fall_speed": 0x60}
    attributes = {name: struct.unpack_from(">f", main, attr + offset)[0]
                  for name, offset in fields.items()}
    attributes["num_jumps"] = struct.unpack_from(">i", main, attr + 0x64)[0]
    for name, value in attributes.items():
        expected = config.get("attributes", {}).get(name)
        if expected is not None and abs(value - expected) > 1e-5:
            raise ValueError(f"built {name}={value}, configured {expected}")
    runtime = compiled_runtime(rom, symbol_log, ids, int(fighter_ids[-1], 16)) if symbol_log else None
    return dict(schema="gengar-built-package-proof-v2", passed=True,
                evidence="offline ROM injection and compilation only", rom=str(rom_path.resolve()),
                rom_sha256=digest, fighter_id=fighter_ids[-1],
                crc6103=[f'{value:08X}' for value in image.crc()],
                file_asm_sha256=sha(file_asm.read_bytes()),
                assembly_log_sha256=sha(assembly_log.read_bytes()),
                resource_count=len(records), resources=records, attributes=attributes,
                compiled_runtime=runtime, live_gameplay_verified=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROOT / "ssb64asm_extra.z64")
    parser.add_argument("--file-asm", type=Path, default=ROOT / "src/File.asm")
    parser.add_argument("--assembly-log", type=Path, default=ROOT / "output.log")
    parser.add_argument("--staging", type=Path, default=ROOT / "build/extra_characters/Gengar")
    parser.add_argument("--expected-sha256")
    parser.add_argument("--symbol-log", type=Path, help="fresh bass logfile.log for flight and presentation proof")
    parser.add_argument("--json", type=Path, required=True)
    args = parser.parse_args()
    report = verify(args.rom, args.file_asm, args.assembly_log, args.staging, args.expected_sha256, args.symbol_log)
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(report, indent=2) + "\n")
    print(f"Verified {report['resource_count']} resources; fighter {report['fighter_id']}; "
          f"ROM {report['rom_sha256']}; jumps={report['attributes']['num_jumps']}")


if __name__ == "__main__":
    main()
