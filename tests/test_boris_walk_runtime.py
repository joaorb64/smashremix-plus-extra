"""Check Boris walking against the assembled ROM and exported package.

Run after a fresh export/build:
  python tests/test_boris_walk_runtime.py --rom ROM --symbols logfile.log

Discovery skips these artifact-dependent checks. Explicit invocation requires
the compiled resources to match the current package, and fails on stale inputs.
This checks bindings and timing metadata, not visible gameplay or foot contact.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from SSB import N64, SSBtbl
from scripts.humanoid.animation import decode_tracks
from test_humanoid_runtime import Rom, symbols

CONFIG = None
PACKAGE = ROOT / "extra_characters/Boris"
SHARED_ACTION_ARRAY = 0xA45D8
WALK_ACTIONS = (0x0B, 0x0C, 0x0D)
IDLE, TAUNT = 0x0A, 0xBD
# Independent FTAttributes ABI map, deliberately not imported from the package
# processor. Only declared movement tuning may differ from the donor/export.
MOVEMENT_ATTRIBUTE_FORMATS = {
    "walk_speed_multi": (0x20, ">f"), "traction": (0x24, ">f"),
    "dash_speed": (0x28, ">f"), "dash_deceleration": (0x2C, ">f"),
    "run_speed": (0x30, ">f"), "jumpsquat_frames": (0x34, ">f"),
    "jump_vel_x": (0x38, ">f"), "jump_height_multi": (0x3C, ">f"),
    "base_jump_height": (0x40, ">f"), "aerial_jump_vel_x": (0x44, ">f"),
    "aerial_jump_height": (0x48, ">f"), "aerial_acceleration": (0x4C, ">f"),
    "aerial_speed_max_x": (0x50, ">f"), "aerial_friction": (0x54, ">f"),
    "gravity": (0x58, ">f"), "max_fall_speed": (0x5C, ">f"),
    "fast_fall_speed": (0x60, ">f"), "num_jumps": (0x64, ">i"),
    "weight": (0x68, ">f"), "dash_run_frames": (0x70, ">f"),
}
MOVEMENT_START, MOVEMENT_END = 0x20, 0x74


def configured_movement_bytes(package=PACKAGE):
    """Read every authored override and encode it using the independent ABI."""
    tuning = yaml.safe_load((package / "config.yaml").read_text()).get("attributes", {})
    if not isinstance(tuning, dict):
        raise ValueError("Boris movement overrides must be a mapping")
    unknown = set(tuning) - set(MOVEMENT_ATTRIBUTE_FORMATS)
    if unknown:
        raise ValueError(f"Undeclared movement override fields: {sorted(unknown)}")
    result = {}
    for field, value in tuning.items():
        _, format_code = MOVEMENT_ATTRIBUTE_FORMATS[field]
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(f"Movement override {field} must be finite and numeric")
        if format_code == ">i" and type(value) is not int:
            raise ValueError(f"Movement override {field} must be an integer")
        result[field] = struct.pack(format_code, value)
    return result


def action_record(rom, action):
    start = SHARED_ACTION_ARRAY + action * 0x14
    return rom.data[start:start + 0x14]


def parameters(rom, fighter_struct, action):
    # FTStatusDesc's high ten bits select a 12-byte FTMotionDesc. Reading
    # that index and FTData's actual pointer avoids relying on symbol IDs.
    index = struct.unpack_from(">H", action_record(rom, action))[0] >> 6
    if index == 0x3FF:
        raise ValueError(f"Action {action:#x} has no animation parameters")
    if index >= rom.word(fighter_struct + 0x6C):
        raise ValueError(f"Action {action:#x} exceeds the fighter parameter table")
    address = rom.word(fighter_struct + 0x64) + index * 12
    return struct.unpack(">III", rom.block(address, 12))


@unittest.skipUnless(CONFIG, "Run explicitly with a fresh Boris ROM and matching bass symbols")
class CompiledWalkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom = Rom(CONFIG.rom)
        cls.native = Rom(CONFIG.native_rom)
        cls.labels = symbols(CONFIG.symbols)
        cls.own_struct = cls.labels["Character.BORIS_character_struct"]
        cls.own_id = cls.rom.fighter_id(cls.own_struct)
        cls.native_struct = struct.unpack_from(">I", cls.native.data, 0x92610 + 7 * 4)[0]
        cls.table = SSBtbl.fromROM(N64(cls.rom.data))
        cls.native_table = SSBtbl.fromROM(N64(cls.native.data))
        cls.profile = json.loads((PACKAGE / "profile.json").read_text())
        cls.walk_data = (PACKAGE / "animations/WALK.bin").read_bytes()
        cls.walk_tracks = decode_tracks(cls.walk_data, len(cls.profile["joints"]))

    def test_all_walk_actions_use_exact_exported_loop_with_unlocked_joints(self):
        # Decode the resource itself, so timing follows the authored Action
        # when its duration changes instead of requiring a second edit here.
        self.assertEqual(set(self.walk_tracks), set(range(len(self.profile["joints"]))))
        durations = {track.duration for track in self.walk_tracks.values()}
        self.assertEqual(len(durations), 1)
        self.assertGreater(next(iter(durations)), 0)
        self.assertTrue(all(track.loop for track in self.walk_tracks.values()))
        self.assertTrue(all(track.initial == track.final for track in self.walk_tracks.values()))
        file_ids = set()
        for action in WALK_ACTIONS:
            with self.subTest(action=hex(action)):
                animation, _, flags = parameters(self.rom, self.own_struct, action)
                file_ids.add(animation)
                self.assertEqual(self.table[animation].extract("data"), self.walk_data)
                self.assertEqual(flags, 0x00000001)
                # Preserve native input, ground movement, and collision code.
                self.assertEqual(action_record(self.rom, action), action_record(self.native, action))
        self.assertEqual(len(file_ids), 1)

    def test_compiled_cycle_lengths_match_the_actual_walk_loop(self):
        main = self.table[self.rom.word(self.own_struct)].extract("data")
        attribute_offset = self.rom.word(self.own_struct + 0x60)
        self.assertLessEqual(attribute_offset + 0x348, len(main))
        cycles = struct.unpack_from(">fff", main, attribute_offset + 4)
        duration = next(iter(self.walk_tracks.values())).duration
        self.assertEqual(cycles, (float(duration),) * 3)
        # Validate the entire movement block against the native donor with
        # only the complete declared overrides applied. This includes the
        # undeclared jab-combo word between weight and dash-to-run timing.
        native_main = self.native_table[self.native.word(self.native_struct)].extract("data")
        native_attributes = self.native.word(self.native_struct + 0x60)
        expected = bytearray(native_main[native_attributes + MOVEMENT_START:
                                         native_attributes + MOVEMENT_END])
        for field, encoded in configured_movement_bytes().items():
            offset, _ = MOVEMENT_ATTRIBUTE_FORMATS[field]
            expected[offset - MOVEMENT_START:offset - MOVEMENT_START + 4] = encoded
            with self.subTest(attribute=field):
                self.assertEqual(main[attribute_offset + offset:attribute_offset + offset + 4], encoded)
        self.assertEqual(main[attribute_offset + MOVEMENT_START:attribute_offset + MOVEMENT_END],
                         bytes(expected), "Undeclared movement bytes changed from the native donor")

    def test_walk_scripts_retain_only_native_slope_contour_and_end(self):
        motion = self.table[self.rom.word(self.own_struct + 4)].extract("data")
        native_motion = self.native_table[self.native.word(self.native_struct + 4)].extract("data")
        for action in WALK_ACTIONS:
            with self.subTest(action=hex(action)):
                _, command, _ = parameters(self.rom, self.own_struct, action)
                _, native_command, _ = parameters(self.native, self.native_struct, action)
                self.assertEqual(command, native_command)
                script = motion[command:command + 8]
                self.assertEqual(script, native_motion[native_command:native_command + 8])
                # These two commands have no frame waits or footstep SFX to
                # retime when replacing the native 85/95/64-tick animations.
                self.assertEqual(struct.unpack(">II", script), (0xBC000003, 0))

    def test_idle_and_taunt_keep_separate_assets_with_their_own_scripts(self):
        walk_id = parameters(self.rom, self.own_struct, WALK_ACTIONS[0])[0]
        motion = self.table[self.rom.word(self.own_struct + 4)].extract("data")
        native_motion = self.native_table[self.native.word(self.native_struct + 4)].extract("data")
        for action, name, looping in ((IDLE, "IDLE", True), (TAUNT, "TAUNT", False)):
            with self.subTest(action=name):
                animation, command, flags = parameters(self.rom, self.own_struct, action)
                self.assertNotEqual(animation, walk_id)
                expected = (PACKAGE / f"animations/{name}.bin").read_bytes()
                self.assertEqual(self.table[animation].extract("data"), expected)
                self.assertEqual(flags, 0x00000001)
                if action == TAUNT:
                    self.assertEqual(command, self.labels["BorisTaunt.moveset"])
                else:
                    self.assertEqual(command, parameters(self.native, self.native_struct, action)[1])
                # The cloned primary moveset remains entirely native; this
                # covers each script, including its referenced continuations.
                self.assertEqual(motion, native_motion)
                tracks = decode_tracks(expected, len(self.profile["joints"]))
                self.assertTrue(all(track.loop == looping for track in tracks.values()))

    def test_taunt_moveset_plays_one_voice_then_opens_native_cancel(self):
        _, command, _ = parameters(self.rom, self.own_struct, TAUNT)
        script = self.labels["BorisTaunt.moveset"]
        self.assertEqual(command, script)
        taunt_data = {name: int(value, 0) for name, value in re.findall(
            r"constant (\w+)\((0x[0-9A-Fa-f]+|\d+)\)",
            (PACKAGE / "taunt_data.asm").read_text())}
        # The appender-owned sound constant ties the compiled VOICE_2 operand
        # to Boris's allocated FGM entry, never a numeric ID in the package.
        compiled = (ROOT / "build/extra_characters/Boris/main.asm").read_text()
        fgm = int(re.search(r"constant I_AM_INVINCIBLE\(0x([0-9A-Fa-f]+)\)",
                            compiled).group(1), 16)
        self.assertNotEqual(fgm, 0x0193)  # Falcon's native taunt voice
        expected = [
            0xBC000003,                              # native ground slope contouring
            0x08000000 | taunt_data["VOICE_START"],  # Moveset.AFTER
            0x48000000 | fgm,                        # Moveset.VOICE_2, once
            0x08000000 | taunt_data["VOICE_END"],    # Moveset.AFTER
            0x58000001,                              # Moveset.SET_FLAG(1): cancel window
            0x00000000,                              # Moveset.END
        ]
        actual = [self.rom.word(script + 4 * i) for i in range(len(expected))]
        self.assertEqual(actual, expected)
        # No inherited Falcon voice or model-form event may precede the marker,
        # and a single AFTER-triggered VOICE_2 cannot repeat when the animation
        # frame counter stalls or skips. The donor script itself must differ.
        native_command = parameters(self.native, self.native_struct, TAUNT)[1]
        native_motion = self.native_table[self.native.word(self.native_struct + 4)].extract("data")
        motion = self.table[self.rom.word(self.own_struct + 4)].extract("data")
        self.assertNotEqual(motion[command:command + 24],
                            native_motion[native_command:native_command + 24])
        # Without a cancel the nonlooping resource ends the action at the
        # generated duration, returning to idle through the native path.
        taunt = decode_tracks((PACKAGE / "animations/TAUNT.bin").read_bytes(),
                              len(self.profile["joints"]))
        self.assertEqual({track.duration for track in taunt.values()},
                         {taunt_data["TAUNT_DURATION"]})
        self.assertFalse(any(track.loop for track in taunt.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--symbols", type=Path, required=True)
    parser.add_argument("--native-rom", type=Path, default=ROOT / "smashremix/roms/original.z64")
    CONFIG = parser.parse_args()
    CompiledWalkTests.__unittest_skip__ = False
    print(f"Compiled-ROM walk checks: {CONFIG.rom}")
    print(f"ROM SHA256: {hashlib.sha256(CONFIG.rom.read_bytes()).hexdigest()}")
    unittest.main(argv=[__file__], verbosity=2)
