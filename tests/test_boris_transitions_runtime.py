"""Verify authored Boris ground transitions against a matching compiled ROM.

Run explicitly with --rom ROM --symbols symbols.log after a complete build.
Discovery skips these artifact-dependent checks. Bounded MIPS execution covers
the real native transition predicates, facing flips and interruption boundaries;
decoded compiled assets cover the poses those transitions actually select.
This does not replace the user's live test of animation feel or foot contact.
"""

from __future__ import annotations

import argparse
import hashlib
import math
from pathlib import Path
import struct
import unittest

import test_boris_locomotion_runtime as locomotion
from scripts.humanoid.animation import decode_tracks, unpack_pose
from test_boris_nsp_runtime import ATTR, GOBJ, PLAYER, STACK, float_word, word_float
from test_boris_walk_runtime import action_record, parameters

ROOT, PACKAGE = locomotion.ROOT, locomotion.PACKAGE
CONFIG = None
TOP = GOBJ + 0x7000
TRANS = TOP + 0x100
SLOTS = {0x0F: "DASH", 0x11: "RUN_BRAKE", 0x12: "TURN", 0x13: "TURN_RUN"}


def rotation(values):
    """Native local Euler XYZ rotation: Rz * Ry * Rx."""
    x, y, z = values[:3]
    sx, sy, sz, cx, cy, cz = math.sin(x), math.sin(y), math.sin(z), math.cos(x), math.cos(y), math.cos(z)
    return ((cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx),
            (sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx),
            (-sy, cy * sx, cy * cx))


def turn_displacement_segments(data):
    """Decode Captain TurnRun's actual hidden TransN Z cubic track."""
    cursor = (struct.unpack_from(">I", data)[0] & 0xFFFF) * 4

    def word(signed=False):
        nonlocal cursor
        value = struct.unpack_from(">h" if signed else ">H", data, cursor)[0]
        cursor += 2
        return value

    # Initial Z=0, X=Y=0. This restricted fixture reader fails if the donor
    # layout changes instead of silently supplying a hand-copied curve.
    if [word() for _ in range(5)] != [0x4080, 0, 0x4860, 0, 0]:
        raise ValueError("Unexpected native TurnRun translation initialization")
    start, value, rate, segments = 0, 0.0, 0.0, []
    for _ in range(3):
        command, duration = word(), word()
        if command not in (0x2081, 0x3881) or not duration:
            raise ValueError("Unexpected native TurnRun cubic command")
        target = word(signed=True) / 4
        target_rate = word(signed=True) / 32 if command == 0x2081 else 0
        segments.append((start, start + duration, value, target, rate, target_rate))
        start, value, rate = start + duration, target, target_rate
    if word() != 0:
        raise ValueError("Native TurnRun displacement does not end after three cubics")
    return segments


def displacement(segments, frame):
    # Independent Hermite basis, evaluated in Python precision. The compiled
    # implementation deliberately follows the engine's separate f32 operation
    # order, so callers allow the small difference caused by roundoff.
    if frame <= 0 or frame >= segments[-1][1]:
        return 0.0
    for begin, end, base, target, rate, target_rate in segments:
        if begin <= frame < end:
            length = end - begin
            u = (frame - begin) / length
            return ((2 * u**3 - 3 * u**2 + 1) * base
                    + (-2 * u**3 + 3 * u**2) * target
                    + (u**3 - 2 * u**2 + u) * length * rate
                    + (u**3 - u**2) * length * target_rate)
    raise ValueError("Frame is outside the native displacement curve")


@unittest.skipUnless(CONFIG, "Run explicitly with a fresh Boris ROM and matching bass symbols")
class CompiledTransitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        locomotion.CONFIG = CONFIG
        locomotion.CompiledLocomotionTests.setUpClass.__func__(cls)
        for slot in (*SLOTS.values(), "IDLE"):
            cls.assets[slot] = (PACKAGE / f"animations/{slot}.bin").read_bytes()
            cls.tracks[slot] = decode_tracks(cls.assets[slot], len(cls.profile["joints"]))
        native_id = parameters(cls.native, cls.native_struct, 0x13)[0]
        cls.curve = turn_displacement_segments(cls.native_table[native_id].extract("data"))
        cls.run_speed = struct.unpack_from(">f", cls.main, cls.attr + 0x30)[0]
        cls.native_run_speed = struct.unpack_from(">f", cls.native_main, cls.native_attr + 0x30)[0]

    def fixture(self, *, facing=1, attributes=ATTR):
        cpu = locomotion.CompiledLocomotionTests.fixture(self)
        # Physics reads the player's actual attribute pointer. Use the compiled
        # attribute block, including Boris's current run tuning, at either the
        # normal or a relocated address rather than supplying native defaults.
        cpu.write(PLAYER + 0x9C8, attributes)
        cpu.map(attributes, self.main[self.attr:self.attr + 0x348])
        cpu.write(GOBJ + 0x74, TOP)
        cpu.write(PLAYER + 0x8E8, TOP)
        cpu.write(PLAYER + 0x8EC, TRANS)
        cpu.float_at(TOP + 0x78, 1)
        cpu.float_at(TOP + 0x48, 1)
        cpu.float_at(TOP + 0x34, facing * math.pi / 2)
        cpu.write(PLAYER + 0x44, facing)
        # Live match globals used by Remix's existing momentum-slide toggle.
        cpu.map(0x800A50E8, struct.pack(">I", TOP + 0x200))
        cpu.write(TOP + 0x200, 1, 1)  # Versus mode.
        cpu.map(self.labels["Toggles.entry_momentum_slide"] + 4, bytes(4))
        cpu.changes = []
        cpu.traps[0x800E6F24] = lambda state: state.changes.append(tuple(state.r[5:8]))
        return cpu

    def assert_join(self, source, tick, target, *, half_turn=False):
        pelvis = self.profile["authoring"]["body_root_joint"]
        for index, track in self.tracks[source].items():
            actual, expected = track.sample(tick), self.tracks[target][index].sample(0)
            with self.subTest(source=source, tick=tick, target=target, joint=index):
                if not half_turn or index != pelvis:
                    self.assertEqual(actual, expected)
                    continue
                # The native facing flag changes lr, not TopN yaw. The
                # authored pelvis therefore turns half a revolution and
                # holds it until the next status initializes the new facing.
                actual_values, expected_values = unpack_pose(actual), unpack_pose(expected)
                actual_rotation, expected_rotation = rotation(actual_values), rotation(expected_values)
                for row, sign in enumerate((-1, 1, -1)):
                    for col in range(3):
                        self.assertAlmostEqual(actual_rotation[row][col],
                                               sign * expected_rotation[row][col], delta=0.004)
                self.assertEqual(actual[3:6], (-expected[3], expected[4], -expected[5]))
                self.assertEqual(actual[6:], expected[6:])

    def test_every_ground_transition_uses_complete_boris_assets_and_native_duration(self):
        ids = set()
        for action, slot in SLOTS.items():
            with self.subTest(action=hex(action), slot=slot):
                animation, _, flags = parameters(self.rom, self.own_struct, action)
                native_animation = parameters(self.native, self.native_struct, action)[0]
                native_data = self.native_table[native_animation].extract("data")
                compiled = self.table[animation].extract("data")
                self.assertEqual(compiled, self.assets[slot])
                self.assertNotEqual(compiled, native_data)
                self.assertEqual(flags, 1)
                self.assertEqual(set(self.tracks[slot]), set(range(26)))
                self.assertEqual({track.duration for track in self.tracks[slot].values()},
                                 {locomotion.native_duration(native_data)})
                self.assertTrue(all(not track.loop and None not in track.initial
                                    for track in self.tracks[slot].values()))
                self.assertEqual(action_record(self.rom, action), action_record(self.native, action))
                ids.add(animation)
        self.assertEqual(len(ids), 4)

    def test_compiled_poses_join_the_actual_run_and_idle_entry_frames(self):
        for source, tick, target in (("DASH", 0, "IDLE"), ("DASH", 16, "RUN"),
                                     ("DASH", 29, "IDLE"), ("RUN_BRAKE", 0, "RUN"),
                                     ("RUN_BRAKE", 30, "IDLE"), ("TURN", 0, "IDLE"),
                                     ("TURN_RUN", 0, "RUN")):
            self.assert_join(source, tick, target)
        for source, tick, target in (("TURN", 4, "IDLE"), ("TURN", 12, "IDLE"),
                                     ("TURN_RUN", 19, "RUN"), ("TURN_RUN", 28, "RUN")):
            self.assert_join(source, tick, target, half_turn=True)

    def test_native_dash_run_predicate_enters_frame_zero_only_in_the_original_window(self):
        for facing in (1, -1):
            for frame in (15, 15.999, 16, 16.5, 16.999, 17, 18, 28):
                for held in (True, False):
                    with self.subTest(facing=facing, frame=frame, held=held):
                        cpu = self.fixture(facing=facing)
                        cpu.float_at(GOBJ + 0x78, frame)
                        cpu.write(PLAYER + 0x1C2, 60 * facing if held else 0, 1)
                        cpu.run(0x8013EF2C, a0=GOBJ, limit=350)
                        expected = held and 16 <= frame < 17
                        self.assertEqual(cpu.changes, [(0x10, 0, float_word(1))] if expected else [])
                        self.assertEqual(cpu.r[2], int(expected))
                        if expected:
                            self.assertEqual(cpu.float_at(PLAYER + 0x60), self.run_speed)
                        self.assertEqual(cpu.r[29], STACK)

    def test_native_completion_selects_idle_or_run_without_restarting_falcon_poses(self):
        for action, callback, target in ((0x0F, 0x8013EA40, 0x0A),
                                          (0x11, 0x800D94C4, 0x0A),
                                          (0x12, 0x8013E690, 0x0A),
                                          (0x13, 0x8013F170, 0x10)):
            for remaining in (1, 0):
                with self.subTest(action=hex(action), remaining=remaining):
                    cpu = self.fixture()
                    cpu.float_at(GOBJ + 0x78, remaining)
                    cpu.run(callback, a0=GOBJ, limit=500)
                    self.assertEqual(cpu.changes, [(target, 0, float_word(1))] if not remaining else [])
                    if not remaining:
                        animation = parameters(self.rom, self.own_struct, target)[0]
                        slot = "RUN" if target == 0x10 else "IDLE"
                        self.assertEqual(self.table[animation].extract("data"), self.assets[slot])

    def test_native_facing_event_is_consumed_once_without_rotating_topn_twice(self):
        for action, callback, tick in ((0x12, 0x8013E690, 4), (0x13, 0x8013F170, 19)):
            for facing in (1, -1):
                with self.subTest(action=hex(action), facing=facing):
                    cpu = self.fixture(facing=facing)
                    cpu.float_at(GOBJ + 0x78, tick - 1)
                    cpu.float_at(PLAYER + 0x60, 12)
                    yaw = cpu.read(TOP + 0x34)
                    cpu.run(callback, a0=GOBJ, limit=180)
                    self.assertEqual(cpu.read(PLAYER + 0x44), facing & 0xFFFFFFFF)
                    cpu.float_at(GOBJ + 0x78, tick)
                    cpu.write(PLAYER + 0x180, 1)
                    cpu.run(callback, a0=GOBJ, limit=180)
                    self.assertEqual(cpu.read(PLAYER + 0x44), (-facing) & 0xFFFFFFFF)
                    self.assertEqual(cpu.float_at(PLAYER + 0x60), -12)
                    self.assertEqual(cpu.read(PLAYER + 0x180), 0)
                    cpu.run(callback, a0=GOBJ, limit=180)
                    self.assertEqual(cpu.read(PLAYER + 0x44), (-facing) & 0xFFFFFFFF)
                    self.assertEqual(cpu.float_at(PLAYER + 0x60), -12)
                    self.assertEqual(cpu.read(TOP + 0x34), yaw)
                    self.assertEqual(cpu.changes, [])

    def test_native_movesets_deliver_facing_and_brake_flags_on_the_original_ticks(self):
        motion = self.table[self.rom.word(self.own_struct + 4)].extract("data")
        native_motion = self.native_table[self.native.word(self.native_struct + 4)].extract("data")
        self.assertEqual(motion, native_motion)
        for action, expected in ((0x12, [(4, 1)]), (0x13, [(19, 1), (19, 2)])):
            _, cursor, _ = parameters(self.rom, self.own_struct, action)
            self.assertEqual(cursor, parameters(self.native, self.native_struct, action)[1])
            frame, flags = 0, []
            for _ in range(40):
                command = struct.unpack_from(">I", motion, cursor)[0]
                cursor += 4
                if command == 0:
                    break
                if command >> 16 == 0x0800:
                    frame = command & 0xFFFF
                elif command >> 16 == 0x0400:
                    frame += command & 0xFFFF
                elif command in (0x58000001, 0x5C000001):
                    flags.append((frame, 1 if command == 0x58000001 else 2))
                elif command >> 24 == 0x98:
                    cursor += 12
                elif command >> 24 not in (0xBC, 0x38):
                    self.fail(f"Unexpected native pivot command {command:#x}")
            else:
                self.fail("Pivot script exceeded the bounded event budget")
            self.assertEqual(flags, expected)

    def test_native_turn_interrupts_keep_jump_priority_and_brake_windows(self):
        for flag in (0, 1):
            for jump_accepted in (False, True):
                with self.subTest(state="TurnRun", flag=flag, jump=jump_accepted):
                    cpu = self.fixture(facing=-1)
                    cpu.write(PLAYER + 0x184, flag)
                    cpu.float_at(PLAYER + 0x60, 100)
                    cpu.traps[0x8013F598] = lambda state: state.r.__setitem__(2, int(jump_accepted))
                    cpu.run(0x8013F1C0, a0=GOBJ, limit=250)
                    expected = bool(flag) and not jump_accepted
                    self.assertEqual(cpu.changes, [(0x11, 0, float_word(1))] if expected else [])
                    if expected:
                        self.assertEqual(cpu.float_at(PLAYER + 0x60), self.run_speed,
                                         "Native release-after-turn clamps skid momentum to run speed")
                    self.assertIn(0x8013F598, [entry for entry, _ in cpu.calls])
        for frame in (3, 4, 4.001, 5):
            for flag in (0, 1):
                with self.subTest(state="RunBrake", frame=frame, flag=flag):
                    cpu = self.fixture()
                    cpu.write(PLAYER + 0x180, flag)
                    cpu.write(PLAYER + 0x1C2, -60, 1)
                    cpu.float_at(GOBJ + 0x78, frame)
                    cpu.traps[0x8013F598] = lambda state: state.r.__setitem__(2, 0)
                    cpu.run(0x8013EFB0, a0=GOBJ, limit=200)
                    expected = bool(flag) and frame <= 4
                    self.assertEqual(cpu.changes, [(0x13, 0, float_word(1))] if expected else [])

    def test_native_dash_interrupt_chain_keeps_jump_before_the_run_transition(self):
        # Attack/item/guard handlers are explicit service boundaries. The
        # actual Dash dispatcher and final Run predicate execute unchanged.
        services = (0x80151098, 0x80149CE0, 0x801501E0, 0x801493A4,
                    0x80148D0C, 0x80149D80, 0x8014F69C, 0x80148D2C, 0x8014E764)
        for jump_accepted in (False, True):
            with self.subTest(jump=jump_accepted):
                cpu = self.fixture()
                cpu.float_at(GOBJ + 0x78, 16)
                cpu.write(PLAYER + 0x1C2, 60, 1)
                for service in services:
                    cpu.traps[service] = lambda state: state.r.__setitem__(2, 0)
                cpu.traps[0x8013F598] = lambda state: state.r.__setitem__(2, int(jump_accepted))
                cpu.run(0x8013EA90, a0=GOBJ, limit=350)
                self.assertEqual(cpu.changes, [] if jump_accepted else [(0x10, 0, float_word(1))])
                self.assertIn(0x8013F598, [entry for entry, _ in cpu.calls])

    def test_turn_curve_is_derived_from_native_cubic_resource(self):
        table = self.labels["BorisLocomotion.turn_run_curve"]
        for index, segment in enumerate(self.curve):
            begin, end, base, target, rate, target_rate = segment
            record = struct.unpack(">7f", self.rom.block(table + index * 28, 28))
            self.assertEqual(record, (begin, end, word_float(float_word(1 / (end - begin))),
                                      base, target, rate, target_rate))
        for frame in (-1, 0, 0.25, *range(1, 29), 6.999, 7.001, 20.999, 21.001, 28.5):
            with self.subTest(frame=frame):
                cpu = self.fixture()
                cpu.f[12] = float_word(frame)
                cpu.run(self.labels["BorisLocomotion.turn_run_position_"], limit=150)
                self.assertAlmostEqual(word_float(cpu.f[0]), displacement(self.curve, frame), delta=0.0003)

    def test_turn_physics_scales_native_hidden_joint_motion_by_configured_run_speed(self):
        entry = self.labels["BorisLocomotion.turn_run_physics_"]
        self.assertEqual(self.native_run_speed, 75)
        self.assertGreater(self.run_speed, 0)
        self.assertLess(self.run_speed, self.native_run_speed)
        ratio = self.run_speed / self.native_run_speed
        for facing in (1, -1):
            for scale in (0.5, 1, 1.75):
                for frames in (list(range(29)), [0, 1, 1, 6.5, 7, 18.5, 19, 19, 21.25, 28]):
                    with self.subTest(facing=facing, scale=scale, frames=len(frames)):
                        own, native = self.fixture(facing=facing), self.fixture(facing=facing)
                        self.assertEqual(own.read(PLAYER + 0x9C8), ATTR)
                        self.assertEqual(own.float_at(ATTR + 0x30), self.run_speed)
                        own.float_at(TOP + 0x48, scale)
                        native.float_at(TOP + 0x48, scale)
                        own.traps[0x800D87D0] = lambda state: None
                        native.traps[0x800D87D0] = lambda state: None
                        previous = 0.0
                        for frame in frames:
                            current = displacement(self.curve, frame)
                            current_facing = facing if frame < 19 else -facing
                            for cpu in (own, native):
                                cpu.write(PLAYER + 0x44, current_facing)
                                cpu.float_at(GOBJ + 0x78, frame)
                            # Execute the real native hidden-joint physics with
                            # sampled TransN values as its animation boundary.
                            native.float_at(TRANS + 0x24, current)
                            native.float_at(PLAYER + 0x1A4, previous)
                            native.run(0x800D8C14, a0=GOBJ, limit=300)
                            own.reads.clear()
                            own.run(entry, a0=GOBJ, limit=300)
                            self.assertAlmostEqual(own.float_at(PLAYER + 0x60),
                                                   native.float_at(PLAYER + 0x60) * ratio, delta=0.001)
                            if abs(native.float_at(PLAYER + 0x60)) > 1:
                                self.assertLess(abs(own.float_at(PLAYER + 0x60)),
                                                abs(native.float_at(PLAYER + 0x60)),
                                                "Pivot must not bypass Boris's reduced run speed")
                            self.assertEqual(own.float_at(PLAYER + 0x68), 0)
                            self.assertIn(PLAYER + 0x9C8, own.reads)
                            self.assertIn(ATTR + 0x30, own.reads)
                            self.assertNotIn(PLAYER + 0x8EC, own.reads)
                            self.assertNotIn(TRANS + 0x24, own.reads)
                            self.assertEqual(own.r[29], STACK)
                            previous = current
                        self.assertEqual([call for call, _ in own.calls].count(0x800D87D0), len(frames))

    def test_turn_physics_reads_live_run_speed_through_the_player_attribute_pointer(self):
        # Changing the speed between samples also checks that scratch state
        # retains raw displacement: scaling stored positions would create a
        # velocity spike when a character's active movement attributes change.
        entry = self.labels["BorisLocomotion.turn_run_physics_"]
        attributes = ATTR + 0x380
        samples = ((1, 30), (2, 0), (3, 75), (3, self.run_speed),
                   (6.5, 22.5), (7, 45), (18.5, 75), (19, 30), (21.25, 0), (28, 45))
        for facing in (1, -1):
            for scale in (0.5, 1.75):
                with self.subTest(facing=facing, scale=scale):
                    own = self.fixture(facing=facing, attributes=attributes)
                    native = self.fixture(facing=facing)
                    own.float_at(ATTR + 0x30, 150)  # A stale/default pointer must fail.
                    for cpu in (own, native):
                        cpu.float_at(TOP + 0x48, scale)
                        cpu.traps[0x800D87D0] = lambda state: None
                    previous = 0.0
                    for frame, speed in samples:
                        current = displacement(self.curve, frame)
                        current_facing = facing if frame < 19 else -facing
                        for cpu in (own, native):
                            cpu.write(PLAYER + 0x44, current_facing)
                            cpu.float_at(GOBJ + 0x78, frame)
                        own.float_at(attributes + 0x30, speed)
                        native.float_at(TRANS + 0x24, current)
                        native.float_at(PLAYER + 0x1A4, previous)
                        native.run(0x800D8C14, a0=GOBJ, limit=300)
                        own.reads.clear()
                        own.run(entry, a0=GOBJ, limit=300)
                        self.assertAlmostEqual(own.float_at(PLAYER + 0x60),
                                               native.float_at(PLAYER + 0x60) * speed / self.native_run_speed,
                                               delta=0.001)
                        self.assertEqual(own.float_at(PLAYER + 0x68), 0)
                        self.assertIn(PLAYER + 0x9C8, own.reads)
                        self.assertIn(attributes + 0x30, own.reads)
                        self.assertNotIn(ATTR + 0x30, own.reads)
                        self.assertNotIn(PLAYER + 0x8EC, own.reads)
                        self.assertNotIn(TRANS + 0x24, own.reads)
                        self.assertEqual(own.r[29], STACK)
                        previous = current
                    self.assertEqual([call for call, _ in own.calls].count(0x800D87D0), len(samples))

    def test_action_change_hook_installs_only_turn_physics_and_resets_its_sample(self):
        hook = self.labels["BorisMelee.on_action_changed_"]
        table = self.labels["Character.on_action_changed.table"]
        self.assertEqual(self.rom.word(table + self.own_id * 4), hook)
        self.assertNotEqual(self.rom.word(table + 7 * 4), hook)
        for action in (0x0A, 0x0F, 0x10, 0x11, 0x12, 0x13, 0x16, 0x25, 0xE4):
            with self.subTest(action=hex(action)):
                cpu = self.fixture()
                cpu.write(PLAYER + 0x9E0, 0x800D8C14)
                cpu.float_at(PLAYER + 0x17C, 123.5)
                cpu.r[5] = action
                cpu.run(hook, a0=PLAYER, limit=100)
                self.assertEqual(cpu.read(PLAYER + 0x9E0),
                                 self.labels["BorisLocomotion.turn_run_physics_"] if action == 0x13 else 0x800D8C14)
                self.assertEqual(cpu.float_at(PLAYER + 0x17C), 0 if action == 0x13 else 123.5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--symbols", type=Path, required=True)
    parser.add_argument("--native-rom", type=Path, default=ROOT / "smashremix/roms/original.z64")
    CONFIG = parser.parse_args()
    CompiledTransitionTests.__unittest_skip__ = False
    print(f"Compiled-ROM transition checks: {CONFIG.rom}")
    print(f"ROM SHA256: {hashlib.sha256(CONFIG.rom.read_bytes()).hexdigest()}")
    unittest.main(argv=[__file__], verbosity=2)
