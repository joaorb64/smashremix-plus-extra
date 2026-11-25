"""Check Boris run/jump integration in a fresh ROM and matching bass symbols.

Run explicitly after scripts/build-boris.ps1:
  python tests/test_boris_locomotion_runtime.py --rom ROM --symbols symbols.log

Discovery skips these artifact-dependent checks. Native motion resources,
callbacks and compiled physics attributes provide the comparison baseline;
package binaries must match the ROM exactly. This is offline verification,
not a claim about visible animation, foot sliding or live gameplay.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from SSB import N64, SSBtbl
from scripts.humanoid.animation import decode_tracks
from test_boris_nsp_runtime import ATTR, GOBJ, Mips, PLAYER, STACK, float_word, word_float
from test_boris_walk_runtime import action_record, parameters
from test_humanoid_runtime import Rom, symbols

CONFIG = None
PACKAGE = ROOT / "extra_characters/Boris"
SLOTS = {
    0x10: "RUN", 0x14: "JUMP_SQUAT", 0x15: "JUMP_SQUAT",
    0x16: "JUMP", 0x17: "JUMP_BACK", 0x18: "JUMP_AERIAL",
    0x19: "JUMP_AERIAL_BACK", 0x1A: "FALL", 0x1B: "FALL",
    0x1F: "LANDING", 0x20: "LANDING",
}
MOVEMENT_ATTRIBUTES = {
    "walk_speed_multi": 0x20, "traction": 0x24,
    "dash_speed": 0x28, "run_speed": 0x30,
    "dash_deceleration": 0x2C, "jumpsquat_frames": 0x34,
    "jump_vel_x": 0x38, "jump_height_multi": 0x3C,
    "base_jump_height": 0x40, "aerial_jump_vel_x": 0x44,
    "aerial_jump_height": 0x48, "aerial_acceleration": 0x4C,
    "aerial_speed_max_x": 0x50, "aerial_friction": 0x54,
    "gravity": 0x58, "max_fall_speed": 0x5C,
    "fast_fall_speed": 0x60, "num_jumps": 0x64,
    "weight": 0x68, "dash_run_frames": 0x70,
}
BORIS_MOVEMENT = {
    "walk_speed_multi": 0.28, "run_speed": 45.0, "dash_speed": 48.0,
    "jump_vel_x": 0.26, "jump_height_multi": 0.9, "base_jump_height": 22.0,
    "aerial_jump_vel_x": 0.28, "aerial_jump_height": 0.85,
    "aerial_acceleration": 0.03, "aerial_speed_max_x": 25.0,
    "gravity": 3.6, "max_fall_speed": 60.0, "fast_fall_speed": 90.0,
}


def f32(value):
    return word_float(float_word(value))


def sqrt_boundary(cpu):
    # The libultra sqrtf service is the sole arithmetic call boundary;
    # the game's analog-stick force/circle/clamp logic executes from ROM.
    cpu.f[0] = float_word(math.sqrt(word_float(cpu.f[12])))


class LocomotionRom(Rom):
    @staticmethod
    def offset(address):
        # Common locomotion entry/input procedures live in ovl3, whose load
        # base differs from the earlier native fighter-engine code.
        if 0x8013E000 <= address < 0x80144000:
            return address - 0x800855C0
        return Rom.offset(address)


class LocomotionCpu(Mips):
    def ordinary(self, pc):
        instruction = self.read(pc, instruction=True)
        if instruction >> 26 == 0 and instruction & 63 == 25:  # multu
            self.lo = (self.r[instruction >> 21 & 31]
                       * self.r[instruction >> 16 & 31]) & 0xFFFFFFFF
        elif instruction >> 26 == 0 and instruction & 63 == 18:  # mflo
            self.r[instruction >> 11 & 31] = self.lo
        else:
            return super().ordinary(pc)
        self.r[0] = 0


def native_track_timing(data, start):
    """Read native FigaTree timing, including cubic interpolation payloads.

    Event lengths follow ftAnimParseDObjFigatree / AObjEvent16Kind in
    ssb-decomp-re. Immediate variants update interpolation without blocking;
    only 1/2/4/7/9/14 advance the stream. This intentionally does not claim
    to reconstruct native cubic poses.
    """
    cursor, elapsed = start, 0

    def word():
        nonlocal cursor
        if cursor + 2 > len(data):
            raise ValueError("Truncated native FigaTree")
        result = struct.unpack_from(">H", data, cursor)[0]
        cursor += 2
        return result

    for _ in range(10000):
        command = word()
        opcode, flags, has_payload = command >> 11, command >> 1 & 0x3FF, command & 1
        if opcode in (0, 13):
            if opcode == 13:
                origin = cursor
                displacement = word()
                displacement -= 65536 if displacement >= 32768 else 0
                if not start <= origin + displacement < origin or displacement % 2:
                    raise ValueError("Invalid native loop target")
            return elapsed, opcode == 13
        if opcode == 12:  # Relative spline pointer, no timeline advance.
            word()
            continue
        duration = word() if has_payload else 0
        if opcode in (1, 2, 4, 7, 9, 14):
            elapsed += duration
        if opcode in (2, 3, 6, 7, 8, 9, 10):
            cursor += flags.bit_count() * 2
        elif opcode in (4, 5):
            cursor += flags.bit_count() * 4
        elif opcode not in (1, 11, 14):
            raise ValueError(f"Unsupported native FigaTree opcode {opcode}")
    raise ValueError("Native FigaTree exceeded the command budget")


def native_duration(data):
    index, seen, timings = 0, set(), set()
    while index != 65535:
        if index in seen or index * 4 + 4 > len(data):
            raise ValueError("Invalid native FigaTree relocation chain")
        seen.add(index)
        pointer = struct.unpack_from(">I", data, index * 4)[0]
        timings.add(native_track_timing(data, (pointer & 0xFFFF) * 4))
        index = pointer >> 16
    if len(timings) != 1:
        raise ValueError("Native tracks disagree about duration or looping")
    return timings.pop()[0]


@unittest.skipUnless(CONFIG, "Run explicitly with a fresh Boris ROM and matching bass symbols")
class CompiledLocomotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom = LocomotionRom(CONFIG.rom)
        cls.native = LocomotionRom(CONFIG.native_rom)
        cls.labels = symbols(CONFIG.symbols)
        cls.own_struct = cls.labels["Character.BORIS_character_struct"]
        cls.own_id = cls.rom.fighter_id(cls.own_struct)
        cls.native_struct = struct.unpack_from(">I", cls.native.data, 0x92610 + 7 * 4)[0]
        cls.table = SSBtbl.fromROM(N64(cls.rom.data))
        cls.native_table = SSBtbl.fromROM(N64(cls.native.data))
        cls.profile = json.loads((PACKAGE / "profile.json").read_text())
        cls.assets = {slot: (PACKAGE / f"animations/{slot}.bin").read_bytes()
                      for slot in set(SLOTS.values())}
        cls.tracks = {slot: decode_tracks(data, len(cls.profile["joints"]))
                      for slot, data in cls.assets.items()}
        cls.main = cls.table[cls.rom.word(cls.own_struct)].extract("data")
        cls.attr = cls.rom.word(cls.own_struct + 0x60)
        cls.native_main = cls.native_table[cls.native.word(cls.native_struct)].extract("data")
        cls.native_attr = cls.native.word(cls.native_struct + 0x60)

    def test_all_locomotion_actions_resolve_exact_assets_and_unlock_every_joint(self):
        resource_ids = {}
        for action, slot in SLOTS.items():
            with self.subTest(action=hex(action), slot=slot):
                animation, _, flags = parameters(self.rom, self.own_struct, action)
                self.assertEqual(self.table[animation].extract("data"), self.assets[slot])
                self.assertEqual(flags, 1,
                                 "Backward states must also release native hidden-joint flags")
                tracks = self.tracks[slot]
                self.assertEqual(set(tracks), set(range(len(self.profile["joints"]))))
                self.assertTrue(all(None not in track.initial for track in tracks.values()))
                self.assertEqual({track.loop for track in tracks.values()}, {slot == "RUN"})
                if slot in resource_ids:
                    self.assertEqual(animation, resource_ids[slot])
                resource_ids[slot] = animation
        self.assertEqual(len(set(resource_ids.values())), len(resource_ids))

    def test_native_callbacks_and_jump_movesets_remain_owned_by_the_engine(self):
        native_motion = self.native_table[self.native.word(self.native_struct + 4)].extract("data")
        motion = self.table[self.rom.word(self.own_struct + 4)].extract("data")
        self.assertEqual(motion, native_motion)
        for action in SLOTS:
            with self.subTest(action=hex(action)):
                # Entire FTStatusDesc includes main, input, physics and map
                # callbacks; a pose marker must never own landing or apex.
                self.assertEqual(action_record(self.rom, action), action_record(self.native, action))
                if action != 0x10:
                    self.assertEqual(parameters(self.rom, self.own_struct, action)[1],
                                     parameters(self.native, self.native_struct, action)[1])
        for action in (0x1A, 0x1B):
            self.assertEqual(struct.unpack_from(">I", action_record(self.rom, action), 4)[0], 0,
                             "Fall must not transition merely because its clip has ended")

    def test_grounded_movement_preset_and_preserved_native_attributes(self):
        for name, offset in MOVEMENT_ATTRIBUTES.items():
            with self.subTest(attribute=name):
                if name in BORIS_MOVEMENT:
                    self.assertEqual(self.main[self.attr + offset:self.attr + offset + 4],
                                     struct.pack(">f", BORIS_MOVEMENT[name]))
                    continue
                self.assertEqual(self.main[self.attr + offset:self.attr + offset + 4],
                                 self.native_main[self.native_attr + offset:self.native_attr + offset + 4])
        self.assertEqual(BORIS_MOVEMENT["run_speed"] / 60, 0.75)
        self.assertEqual(BORIS_MOVEMENT["dash_speed"] / 64, 0.75)
        self.assertEqual(struct.unpack_from(">f", self.main, self.attr + 0x34)[0], 4)
        self.assertEqual(struct.unpack_from(">f", self.main, self.attr + 0x70)[0], 16)

    def test_fall_ends_in_a_held_airborne_pose_and_run_closes_without_root_drift(self):
        for track in self.tracks["FALL"].values():
            self.assertEqual(track.duration, 16)
            self.assertFalse(track.loop)
            self.assertEqual(track.sample(16), track.sample(600))
        for track in self.tracks["RUN"].values():
            self.assertEqual(track.duration, 46)
            self.assertTrue(track.loop)
            self.assertEqual(track.initial, track.final)
            self.assertEqual(track.sample(0), track.sample(4600))
        for slot, tracks in self.tracks.items():
            # Slot zero is the model-local root, distinct from player physics.
            # Authoring may animate pelvis height but cannot advance the world.
            root = tracks[0]
            with self.subTest(slot=slot):
                for tick in range(root.duration + 1):
                    self.assertEqual(root.sample(tick)[3:6], root.initial[3:6])

    def test_ground_aerial_and_landing_durations_match_native_animation_resources(self):
        for action in (0x16, 0x17, 0x18, 0x19, 0x1F, 0x20):
            slot = SLOTS[action]
            with self.subTest(slot=slot):
                native_id = parameters(self.native, self.native_struct, action)[0]
                duration = native_duration(self.native_table[native_id].extract("data"))
                self.assertEqual({track.duration for track in self.tracks[slot].values()}, {duration})
        squat = struct.unpack_from(">f", self.native_main, self.native_attr + 0x34)[0]
        self.assertEqual({track.duration for track in self.tracks["JUMP_SQUAT"].values()}, {squat})

    def fixture(self):
        cpu = LocomotionCpu(self.rom)
        cpu.map(GOBJ, bytes(0x8000))
        cpu.write(GOBJ + 0x84, PLAYER)
        cpu.write(PLAYER + 8, self.own_id)
        cpu.write(PLAYER + 0x9C8, ATTR)
        cpu.write(PLAYER + 0x44, 1)
        cpu.map(ATTR, self.main[self.attr:self.attr + 0x348])
        return cpu

    def launch(self, *, stick=0, facing=1, short=False, aerial=False, stick_jump=None):
        cpu = self.fixture()
        cpu.write(PLAYER + 0x44, facing)
        cpu.write(PLAYER + 0x1C2, stick, 1)
        cpu.write(PLAYER + 0x148, 1, 1)
        # KneeBend records source 2 for a button jump; source 1 is stick.
        cpu.write(PLAYER + 0xB20, 2 if stick_jump is None else 1)
        cpu.write(PLAYER + 0xB24, int(short))
        if stick_jump is not None:
            cpu.float_at(PLAYER + 0xB18, stick_jump)
        cpu.traps[0x800DEEC8] = lambda state: None  # Kinetic-state bookkeeping.
        cpu.traps[0x800E6F24] = lambda state: None  # Animation/status setup.
        cpu.traps[0x80033510] = sqrt_boundary
        cpu.r[5] = 2
        cpu.run(0x8013FD74 if aerial else 0x8013F880, a0=GOBJ, limit=600)
        self.assertEqual(cpu.r[29], STACK)
        return cpu

    def test_button_force_and_ground_jump_execute_native_short_full_and_stick_launches(self):
        # The vertical button force is NOT simply 80: native sqrt/circle
        # normalization caps a neutral full hop at 77 and a short hop at 45.
        for stick, full_force, short_force in ((0, 77, 45), (80, 63, 36), (-80, 63, 36)):
            for short, force in ((False, full_force), (True, short_force)):
                for facing in (1, -1):
                    with self.subTest(stick=stick, short=short, facing=facing):
                        cpu = self.launch(stick=stick, short=short, facing=facing)
                        self.assertAlmostEqual(cpu.float_at(PLAYER + 0x48), f32(stick * f32(0.26)), places=5)
                        self.assertAlmostEqual(cpu.float_at(PLAYER + 0x4C),
                                               f32(f32(force * f32(0.9)) + 22), places=5)
                        self.assertEqual(cpu.read(PLAYER + 0x148, 1), 1)
        for force in (0, 53, 65, 80):
            with self.subTest(stick_jump_force=force):
                cpu = self.launch(stick_jump=force)
                self.assertAlmostEqual(cpu.float_at(PLAYER + 0x4C),
                                       f32(f32(max(53, force) * f32(0.9)) + 22), places=5)

    def test_aerial_jump_uses_fixed_eighty_force_and_counts_one_additional_jump(self):
        for stick in (-80, 0, 80):
            for facing in (1, -1):
                with self.subTest(stick=stick, facing=facing):
                    cpu = self.launch(stick=stick, facing=facing, aerial=True)
                    self.assertAlmostEqual(cpu.float_at(PLAYER + 0x48), f32(stick * f32(0.28)), places=5)
                    self.assertAlmostEqual(cpu.float_at(PLAYER + 0x4C),
                                           f32(f32(f32(80 * f32(0.9)) + 22) * f32(0.85)), places=5)
                    self.assertEqual(cpu.read(PLAYER + 0x148, 1), 2)

    def test_native_air_physics_apply_new_gravity_terminal_speed_and_drift(self):
        # Execute the whole common drift callback, including its native
        # gravity, speed clamp, input acceleration and friction callees.
        for action in (0x16, 0x17, 0x18, 0x19, 0x1A, 0x1B):
            self.assertEqual(struct.unpack_from(">I", action_record(self.rom, action), 12)[0],
                             0x800D9160)
        for stick in (-80, 0, 80):
            cpu = self.fixture()
            cpu.write(PLAYER + 0x1C2, stick, 1)
            cpu.float_at(PLAYER + 0x4C, 20)
            for tick in range(1, 101):
                cpu.run(0x800D9160, a0=GOBJ, limit=400)
                if tick == 1:
                    self.assertAlmostEqual(cpu.float_at(PLAYER + 0x4C), 16.4, places=4)
                    self.assertAlmostEqual(cpu.float_at(PLAYER + 0x48),
                                           math.copysign(2.2, stick) if stick else 0, places=4)
            self.assertEqual(cpu.float_at(PLAYER + 0x4C), -60)
            # Native friction follows the cap, so sustained stick yields
            # 24.8 rather than exactly 25 at the end of the callback.
            self.assertAlmostEqual(cpu.float_at(PLAYER + 0x48),
                                   math.copysign(24.8, stick) if stick else 0, places=4)
            cpu.write(PLAYER + 0x1C2, 0, 1)
            before = cpu.float_at(PLAYER + 0x48)
            cpu.run(0x800D9160, a0=GOBJ, limit=400)
            self.assertAlmostEqual(cpu.float_at(PLAYER + 0x48),
                                   before - math.copysign(0.2, before) if before else 0, places=4)
            self.assertEqual(cpu.r[29], STACK)
        cpu = self.fixture()
        cpu.write(PLAYER + 0x18C, 0x80000)  # Established native fast-fall bit.
        cpu.float_at(PLAYER + 0x4C, -1)
        cpu.run(0x800D9160, a0=GOBJ, limit=400)
        self.assertEqual(cpu.float_at(PLAYER + 0x4C), -90)

    def test_fast_fall_input_still_requires_descent_and_a_fresh_down_tap(self):
        for velocity, stick_y, tap_age, expected in ((1, -80, 0, False),
                                                    (-1, -80, 0, True),
                                                    (-1, -52, 0, False),
                                                    (-1, -80, 4, False)):
            with self.subTest(velocity=velocity, stick_y=stick_y, tap_age=tap_age):
                cpu = self.fixture()
                cpu.float_at(PLAYER + 0x4C, velocity)
                cpu.write(PLAYER + 0x1C3, stick_y, 1)
                cpu.write(PLAYER + 0x269, tap_age, 1)
                # Fast-fall feedback lookup is outside movement physics.
                cpu.traps[0x800E9814] = lambda state: state.r.__setitem__(2, 0)
                cpu.run(0x800D9160, a0=GOBJ, limit=500)
                self.assertEqual(bool(cpu.read(PLAYER + 0x18C) & 0x80000), expected)
                self.assertAlmostEqual(cpu.float_at(PLAYER + 0x4C),
                                       -90 if expected else velocity - 3.6, places=4)

    def test_button_force_converter_keeps_native_machine_code(self):
        self.assertEqual(self.rom.block(0x8013F6A0, 0x1E0),
                         self.native.block(0x8013F6A0, 0x1E0))

    def test_native_jump_entries_keep_direction_selection_and_one_tick_playback(self):
        for entry, boundary, actions in ((0x8013F880, 0x8013F8E0, (0x16, 0x17)),
                                         (0x8013FD74, 0x8013FDCC, (0x18, 0x19))):
            for stick, action in ((60, actions[0]), (-60, actions[1])):
                for facing in (1, -1):
                    with self.subTest(entry=hex(entry), stick=stick, facing=facing):
                        cpu = self.fixture()
                        cpu.write(PLAYER + 0x44, facing)
                        cpu.write(PLAYER + 0x1C2, stick * facing, 1)
                        changes = []
                        cpu.traps[0x800DEEC8] = lambda state: None  # Set air kinetics.
                        cpu.traps[0x800E6F24] = lambda state: changes.append(tuple(state.r[5:8]))
                        cpu.run(entry, a0=GOBJ, stop_at=boundary, limit=100)
                        self.assertEqual(changes, [(action, 0, float_word(1))])
        for entry, boundary, action in ((0x8013EEE8, 0x8013EF0C, 0x10),
                                         (0x8013F3A0, 0x8013F3C4, 0x14),
                                         (0x8013F3A0, 0x8013F3C4, 0x15)):
            with self.subTest(entry=hex(entry), action=hex(action)):
                cpu = self.fixture()
                cpu.r[5] = action
                changes = []
                cpu.traps[0x800E6F24] = lambda state: changes.append(tuple(state.r[5:8]))
                cpu.run(entry, a0=GOBJ, stop_at=boundary, limit=60)
                self.assertEqual(changes, [(action, 0, float_word(1))])

    def test_landing_contact_selects_native_recovery_rates(self):
        # Run the real landing selector through its call to the native
        # landing initializer. The selected rate determines 11/22-tick
        # recovery from the 11-tick asset; source LAND never triggers this.
        native_duration_ticks = native_duration(self.native_table[
            parameters(self.native, self.native_struct, 0x1F)[0]].extract("data"))
        terminal_speed = struct.unpack_from(">f", self.main, self.attr + 0x60)[0]
        for flags, velocity, action, rate in ((0, -terminal_speed, 0x1F, 1.0),
                                              (0x80000, 0, 0x1F, 1.0),
                                              (0x80000, -terminal_speed, 0x20, 0.5)):
            with self.subTest(flags=hex(flags), velocity=velocity):
                cpu = self.fixture()
                cpu.write(PLAYER + 0x18C, flags)
                cpu.float_at(PLAYER + 0x4C, velocity)
                changes = []
                cpu.traps[0x80142D44] = lambda state: changes.append(tuple(state.r[5:8]))
                cpu.run(0x80142D9C, a0=GOBJ, limit=100)
                self.assertEqual(changes, [(action, 1, float_word(rate))])
                duration = next(iter(self.tracks["LANDING"].values())).duration
                self.assertEqual(duration / rate, native_duration_ticks / rate)
                self.assertEqual(cpu.r[29], STACK)

    def test_run_moveset_footsteps_follow_contact_poses_and_animation_loop(self):
        _, script, _ = parameters(self.rom, self.own_struct, 0x10)
        self.assertEqual(script, self.labels["BorisLocomotion.run_moveset"])
        self.assertEqual(self.rom.word(script), 0xBC000003)
        native_motion = self.native_table[self.native.word(self.native_struct + 4)].extract("data")
        native_command = parameters(self.native, self.native_struct, 0x10)[1]
        native_sfx = struct.unpack_from(">I", native_motion, native_command + 8)[0]
        native_dust = native_motion[native_command + 12:native_command + 28]
        duration = next(iter(self.tracks["RUN"].values())).duration
        cursor, frame, loops = script + 4, 0, 0
        sounds, effects = [], []
        # Interpret only the presentation commands this run script is allowed
        # to use. PAUSE follows the root animation's actual reset, not a
        # second hardcoded frame count that could drift from the asset.
        for _ in range(100):
            command = self.rom.word(cursor)
            if command >> 16 == 0x0400:  # Relative WAIT.
                frame += command & 0xFFFF
                cursor += 4
            elif command >> 24 == 0x38:  # Footstep SFX.
                self.assertEqual(command, native_sfx)
                sounds.append(frame)
                cursor += 4
            elif command >> 24 == 0x98:  # Ground-relative dust event.
                self.assertEqual(self.rom.block(cursor, 16), native_dust)
                effects.append(frame)
                cursor += 16
            elif command == 0x94000000:  # Pause until the root track loops.
                loops += 1
                self.assertLess(frame, loops * duration)
                frame = loops * duration
                cursor += 4
            elif command == 0x90000000:
                cursor = self.rom.word(cursor + 4)
                self.assertEqual(cursor, self.labels["BorisLocomotion.run_cycle"])
                self.assertEqual(cursor, script + 4)
                if loops == 3:
                    break
            else:
                self.fail(f"Unexpected run event {command:#x} at {cursor:#x}")
        else:
            self.fail("Run moveset exceeded the bounded event budget")
        self.assertEqual(sounds, [0, 23, 46, 69, 92, 115])
        self.assertEqual(effects, sounds)
        self.assertEqual(frame, 3 * duration)

    def test_dash_brake_and_turn_keep_native_callbacks_with_boris_animation_resources(self):
        slots = {0x0F: "DASH", 0x11: "RUN_BRAKE", 0x12: "TURN", 0x13: "TURN_RUN"}
        for action in (0x0F, 0x11, 0x12, 0x13):
            with self.subTest(action=hex(action)):
                actual = parameters(self.rom, self.own_struct, action)
                expected = parameters(self.native, self.native_struct, action)
                self.assertEqual(actual[2], 1)
                self.assertEqual(self.table[actual[0]].extract("data"),
                                 (PACKAGE / f"animations/{slots[action]}.bin").read_bytes())
                self.assertNotEqual(self.table[actual[0]].extract("data"),
                                    self.native_table[expected[0]].extract("data"))
                self.assertEqual(action_record(self.rom, action), action_record(self.native, action))

    def test_input_delay_keeps_native_source_and_compiled_zero_delay_input(self):
        self.assertEqual((ROOT / "src/InputDelay.asm").read_bytes(),
                         (ROOT / "smashremix/src/InputDelay.asm").read_bytes())
        entry = self.labels["InputDelay.apply_input_delay_"]
        call, delay_slot = struct.unpack_from(">II", self.rom.data, 0x4BF8)
        self.assertEqual(call >> 26, 3)
        self.assertEqual((0x80003FFC & 0xF0000000) | ((call & 0x3FFFFFF) << 2), entry)
        self.assertEqual(delay_slot, 0)
        self.assertEqual(self.rom.block(self.labels["InputDelay.delay_table"], 16), bytes(16))
        for port in range(4):
            with self.subTest(port=port):
                cpu = Mips(self.rom)
                cpu.r[5] = port
                for register in (8, 9, 10, 11, 12, 15, 24, 25):
                    cpu.r[register] = 0x12340000 + register
                before = list(cpu.r)
                cpu.run(entry, limit=40)
                for register in (8, 9, 10, 11, 12, 15, 24, 25, 29):
                    self.assertEqual(cpu.r[register], before[register])
                self.assertEqual(cpu.writes, [])
                self.assertEqual(cpu.calls, [])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--symbols", type=Path, required=True)
    parser.add_argument("--native-rom", type=Path, default=ROOT / "smashremix/roms/original.z64")
    CONFIG = parser.parse_args()
    CompiledLocomotionTests.__unittest_skip__ = False
    print(f"Compiled-ROM locomotion checks: {CONFIG.rom}")
    print(f"ROM SHA256: {hashlib.sha256(CONFIG.rom.read_bytes()).hexdigest()}")
    unittest.main(argv=[__file__], verbosity=2)
