"""Execute Slapper scripts, native routes and ledge physics in a matching ROM.

Offline only. Run after build-boris.ps1 with --rom ROM --symbols symbols.log.
The real native motion interpreter creates and clears real FTAttackColl records;
audio and stale-damage history are explicit service boundaries.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from SSB import N64, SSBtbl
from scripts.boris.melee import load_melee, COVERED_ACTIONS, SMASH_ACTIONS, EMPTY_ACTIONS
from scripts.boris.ledge_motion import native_curves
from scripts.humanoid.animation import decode_tracks
from test_boris_ledge_motion import sample, AnimationCpu
from test_boris_nsp_runtime import GOBJ, PLAYER, HAND, ATTR, STACK, float_word, word_float
from test_boris_walk_runtime import action_record, parameters
from test_humanoid_runtime import Rom, symbols

CONFIG = None
PACKAGE = ROOT / "extra_characters/Boris"
TOP, LEFT_HAND, TRANS, OUT = GOBJ + 0x6000, GOBJ + 0x5000, GOBJ + 0x6100, GOBJ + 0x6500
MS, HIT = PLAYER + 0x868, PLAYER + 0x294


class MeleeRom(Rom):
    @staticmethod
    def offset(address):
        if 0x80000400 <= address < 0x80084800:
            return address - 0x80000000 + 0xC00
        if 0x8013E000 <= address < 0x80190000:
            return address - 0x800855C0
        return Rom.offset(address)


class MeleeCpu(AnimationCpu):
    def ordinary(self, pc):
        ins = self.read(pc, instruction=True)
        if ins >> 26 == 0 and ins & 63 == 25:
            self.lo = self.r[ins >> 21 & 31] * self.r[ins >> 16 & 31] & 0xFFFFFFFF
        elif ins >> 26 == 0 and ins & 63 == 18:
            self.r[ins >> 11 & 31] = self.lo
        else:
            return super().ordinary(pc)
        self.r[0] = 0


@unittest.skipUnless(CONFIG, "Requires a fresh Boris ROM and matching symbols")
class CompiledMeleeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom = MeleeRom(CONFIG.rom)
        cls.native = MeleeRom(CONFIG.native_rom)
        cls.labels = symbols(CONFIG.symbols)
        cls.own_struct = cls.labels["Character.BORIS_character_struct"]
        cls.own_id = cls.rom.fighter_id(cls.own_struct)
        cls.native_struct = struct.unpack_from(">I", cls.native.data, 0x92610 + 7 * 4)[0]
        cls.table = SSBtbl.fromROM(N64(cls.rom.data))
        cls.config = load_melee(PACKAGE / "melee.json")
        cls.moves = {move["slot"]: move for move in cls.config["moves"]}
        cls.profile = json.loads((PACKAGE / "profile.json").read_text())
        cls.constants = {name: int(value, 0) for name, value in re.findall(
            r"constant\s+(\w+)\((0x[0-9A-Fa-f]+|\d+)\)",
            (PACKAGE / "melee_data.asm").read_text())}
        cls.curves, _ = native_curves(CONFIG.native_rom)
        cls.main = cls.table[cls.rom.word(cls.own_struct)].extract("data")
        cls.attr = cls.rom.word(cls.own_struct + 0x60)

    def fixture(self, rom=None):
        cpu = MeleeCpu(rom or self.rom)
        cpu.map(GOBJ, bytes(0x8000))
        cpu.write(GOBJ + 0x84, PLAYER)
        cpu.write(GOBJ + 0x74, TOP)
        cpu.write(PLAYER + 4, GOBJ)
        cpu.write(PLAYER + 8, self.own_id)
        cpu.write(PLAYER + 0x8E8, TOP)
        cpu.write(PLAYER + 0x8EC, 0)
        cpu.write(PLAYER + 0x910, LEFT_HAND)
        cpu.write(PLAYER + 0x928, HAND)
        cpu.write(PLAYER + 0x9C8, ATTR)
        cpu.map(ATTR, self.main[self.attr:self.attr + 0x348])
        cpu.write(PLAYER + 0x44, 1)
        cpu.float_at(TOP + 0x34, 1.)
        for offset in (0x40, 0x44, 0x48, 0x78):
            cpu.float_at(TOP + offset, 1.)
        cpu.write(PLAYER + 0xADC, 5)
        # Native hitbox-clear is extended by Remix with four per-port option
        # arrays. Seed those real data records so the compiled extension runs.
        for name in ("Command.hitbox_direction_.apply_direction_.hitbox_dir_table",
                     "Command.set_hitbox_fgm_.apply_fgm_.hitbox_fgm_table",
                     "Command.set_hitbox_hitlag_mul.player_table",
                     "Command.set_hitbox_di_mul.player_table"):
            address = self.rom.word(self.labels[name])
            cpu.map(address, self.rom.block(address, 16))
        # Landing selector is exercised with human-player, ordinary Z-cancel
        # settings; AI match enumeration belongs outside this fixture.
        toggle = self.labels["Toggles.entry_improved_ai"]
        cpu.map(toggle, self.rom.block(toggle, 16))
        cpu.write(toggle + 4, 0)
        address = self.labels["VsStats.stat_trackers"]
        cpu.map(address, bytes(0x100))
        cpu.traps[0x800269C0] = lambda state: None  # Audio service only.
        cpu.traps[0x800EA54C] = lambda state: state.r.__setitem__(2, state.r[5])
        return cpu

    def params(self, action):
        if action < 0xDC:
            return parameters(self.rom, self.own_struct, action)
        record = self.rom.block(self.labels["Character.BORIS_action_array"] + (action - 0xDC) * 20, 20)
        index = struct.unpack_from(">H", record)[0] >> 6
        return struct.unpack(">III", self.rom.block(self.rom.word(self.own_struct + 0x64) + index * 12, 12))

    def schedule(self, slot):
        return {name: self.constants[f"{slot}_{name}"]
                for name in (*self.moves[slot]["markers"], "DURATION")}

    def init_script(self, cpu, slot):
        cpu.write(MS + 4, self.labels[f"BorisMeleeData.{slot}_moveset"])
        cpu.float_at(MS, 1.)  # Native SetStatus: anim_speed - frame_begin.
        cpu.write(PLAYER + 0x24, self.moves[slot]["actions"][0])

    def tick(self, cpu, frame, speed=1):
        cpu.float_at(TOP + 0x78, speed)
        cpu.float_at(GOBJ + 0x78, frame)
        cpu.run(0x800E02A8, a0=GOBJ)
        self.assertEqual(cpu.read(PLAYER + 0xADC), 5)
        self.assertEqual(cpu.r[29], STACK)

    def test_every_melee_record_uses_exact_exported_asset_and_own_script(self):
        for slot, move in self.moves.items():
            asset = (PACKAGE / f"animations/{slot}.bin").read_bytes()
            tracks = decode_tracks(asset, len(self.profile["joints"]))
            for action in move["actions"]:
                with self.subTest(slot=slot, action=hex(action)):
                    animation, script, flags = self.params(action)
                    self.assertEqual(self.table[animation].extract("data"), asset)
                    self.assertEqual(script, self.labels[f"BorisMeleeData.{slot}_moveset"])
                    self.assertEqual(flags, 1)
                    self.assertEqual({t.loop for t in tracks.values()}, {move["loop"]})
                    self.assertEqual({t.duration for t in tracks.values()}, {self.schedule(slot)["DURATION"]})
                    self.assertTrue(all(None not in t.initial for t in tracks.values()))
        for action in EMPTY_ACTIONS:
            self.assertEqual(self.params(action), parameters(self.native, self.native_struct, action))
        table = self.rom.block(self.labels["BorisMeleeData.ACTION_SIZE_TABLE"], 256)
        for action, size in enumerate(table):
            self.assertEqual(size, (4 if action in SMASH_ACTIONS else 2) if action in COVERED_ACTIONS else 0)

    def test_native_motion_interpreter_executes_every_hit_and_clear_at_authored_ticks(self):
        for slot, move in self.moves.items():
            cpu = self.fixture()
            self.init_script(cpu, slot)
            schedule = self.schedule(slot)
            cycles = 3 if move["loop"] else 1
            for total in range(schedule["DURATION"] * cycles):
                frame = total % schedule["DURATION"]
                with self.subTest(slot=slot, frame=total):
                    self.tick(cpu, frame)
                    active = [h for h in move["hits"] if schedule[h["on"]] <= frame < schedule[h["off"]]]
                    self.assertEqual(bool(cpu.read(HIT)), bool(active))
                    self.assertEqual([cpu.read(HIT + i * 0xC4) for i in (1, 2, 3)], [0, 0, 0])
                    if active:
                        hit = active[0]
                        joint = 10 if hit["hand"] == "left" else 16
                        self.assertEqual(cpu.read(HIT + 8), joint)
                        self.assertEqual(cpu.read(HIT + 0x14), LEFT_HAND if joint == 10 else HAND)
                        self.assertEqual(cpu.read(HIT + 12), hit["damage"])
                        self.assertEqual(cpu.read(HIT + 16), 0)  # normal element, no kick/fire effects
                        self.assertEqual(cpu.float_at(HIT + 0x24), hit["radius"])
                        self.assertEqual([cpu.float_at(HIT + 0x18 + i * 4) for i in range(3)], hit["offset"])
                        self.assertEqual(cpu.read(HIT + 0x28), hit["angle"])
                        self.assertEqual(cpu.read(HIT + 0x2C), hit["kbg"])
                        self.assertEqual(cpu.read(HIT + 0x30), hit["fkb"])
                        self.assertEqual(cpu.read(HIT + 0x34), hit["bkb"])
                    if "landing_rate" in move:
                        expected = move["landing_rate"] if schedule["LANDING_ON"] <= frame < schedule["LANDING_OFF"] else 0
                        self.assertEqual(cpu.read(PLAYER + 0x180), expected)

    def test_native_scheduler_handles_repeated_and_skipped_frames_without_stale_hitboxes(self):
        for slot in ("JAB1", "DSMASH", "NAIR", "DAIR", "RAPID_LOOP"):
            move, schedule = self.moves[slot], self.schedule(slot)
            cpu = self.fixture()
            self.init_script(cpu, slot)
            self.tick(cpu, 0)
            last = 0
            for frame in sorted({0, 1, 4, 11, 15, schedule["DURATION"] - 1}):
                if frame >= schedule["DURATION"]:
                    continue
                self.tick(cpu, frame, frame - last)
                active = any(schedule[h["on"]] <= frame < schedule[h["off"]] for h in move["hits"])
                self.assertEqual(bool(cpu.read(HIT)), active, f"{slot} frame {frame}")
                before = cpu.read(MS + 4)
                self.tick(cpu, frame, 0)
                self.assertEqual(cpu.read(MS + 4), before)
                last = frame

    def test_jab_continuation_and_rapid_release_use_actual_boris_dispatch(self):
        for slot, entry, destination, flag_offset, flag in (
                ("JAB2", "jab2_main_", 0x8014EBB4, 0xB18, 1),
                ("JAB3", "jab3_main_", 0x8014F0F4, 0x18C, 1 << 20)):
            for ready, buffered in ((0, 0), (0, flag), (1, 0), (1, flag)):
                cpu = self.fixture()
                cpu.write(PLAYER + 0x180, ready)
                cpu.write(PLAYER + flag_offset, buffered)
                calls = []
                for address in (destination, 0x800D94C4):
                    cpu.traps[address] = lambda state, address=address: calls.append(address)
                cpu.run(self.labels[f"BorisMelee.{entry}"], a0=GOBJ)
                self.assertEqual(calls, [destination if ready and buffered else 0x800D94C4])
        for buffered, expected_end in ((0, True), (1, False)):
            cpu = self.fixture()
            cpu.float_at(GOBJ + 0x78, 14)
            cpu.write(PLAYER + 0x180, 1)
            cpu.write(PLAYER + 0xB18, 1)  # Already completed first animation cycle.
            cpu.write(PLAYER + 0xB1C, buffered)
            calls = []
            cpu.traps[0x8014F45C] = lambda state: calls.append("end")
            cpu.traps[0x80146064] = lambda state: state.r.__setitem__(2, 0)
            cpu.run(0x8014F2A8, a0=GOBJ)
            self.assertEqual(calls, ["end"] if expected_end else [])
            self.assertEqual(cpu.read(PLAYER + 0x180), 0)

    def test_composed_hook_preserves_locomotion_and_installs_only_required_melee_overrides(self):
        hook = self.labels["BorisMelee.on_action_changed_"]
        table = self.labels["Character.on_action_changed.table"]
        self.assertEqual(self.rom.word(table + self.own_id * 4), hook)
        self.assertNotEqual(self.rom.word(table + 7 * 4), hook)
        for action in (0xA, 0x13, 0xBF, 0xC0, 0x5C, 0x5D, 0x5E, 0x5F, 0xE4, 0x35):
            cpu = self.fixture()
            cpu.write(PLAYER + 0x9D4, 0x12345678)
            cpu.write(PLAYER + 0x9E0, 0x23456789)
            cpu.r[5] = action
            cpu.run(hook, a0=PLAYER)
            main = self.labels["BorisMelee.jab2_main_"] if action == 0xBF else 0x12345678
            physics = (self.labels["BorisLocomotion.turn_run_physics_"] if action == 0x13 else
                       self.labels["BorisMelee.ledge_physics_"] if 0x5C <= action <= 0x5F else
                       0x800D8BB4 if action == 0xC0 else 0x23456789)
            self.assertEqual(cpu.read(PLAYER + 0x9D4), main)
            self.assertEqual(cpu.read(PLAYER + 0x9E0), physics)
            self.assertEqual(cpu.read(PLAYER + 0xADC), 5)

    def test_native_jab_and_rapid_entries_resolve_boris_action_tables(self):
        for entry, expected in ((0x8014EBB4, 0xDC), (0x8014F0F4, 0xDD),
                                (0x8014F3C0, 0xDE), (0x8014F45C, 0xDF)):
            cpu = self.fixture()
            changes = []
            cpu.traps[0x80146064] = lambda state: state.r.__setitem__(2, 0)
            cpu.traps[0x800E6F24] = lambda state: changes.append(tuple(state.r[5:8]))
            cpu.traps[0x800E0830] = lambda state: None
            cpu.run(entry, a0=GOBJ)
            self.assertEqual(changes, [(expected, 0, float_word(1))])
            self.assertEqual(cpu.read(PLAYER + 0xADC), 5)

    def test_native_aerial_landing_selector_preserves_specific_generic_and_autocancel_routes(self):
        for slot in ("NAIR", "FAIR", "BAIR", "UAIR", "DAIR"):
            move = self.moves[slot]
            action = move["actions"][0]
            index = struct.unpack_from(">H", action_record(self.rom, action))[0] >> 6
            for landing_enabled, recent_z, velocity in ((True, 99, -40), (False, 99, -40),
                                                        (True, 1, -40), (False, 99, 0)):
                cpu = self.fixture()
                cpu.write(PLAYER + 0x9C4, self.own_struct)
                cpu.write(PLAYER + 0x24, action)
                cpu.write(PLAYER + 0x28, index)
                cpu.write(PLAYER + 0x180, move["landing_rate"] if landing_enabled else 0)
                cpu.write(PLAYER + 0x160, recent_z)
                cpu.float_at(PLAYER + 0x4C, velocity)
                cpu.traps[0x800DE6B0] = lambda state: state.r.__setitem__(2, 1)
                calls = []
                for address in (0x80150E80, 0x80142E10, 0x80142D9C, 0x8013E1C8):
                    cpu.traps[address] = lambda state, address=address: calls.append((address, state.r[5]))
                cpu.run(0x80150A08, a0=GOBJ)
                expected = (0x80150E80 if slot in ("FAIR", "BAIR") else 0x80142E10
                            ) if landing_enabled and recent_z > 10 else (
                                0x8013E1C8 if velocity > -20 else 0x80142D9C)
                self.assertEqual([call[0] for call in calls], [expected])
                if expected == 0x80142E10:
                    self.assertAlmostEqual(struct.unpack(">f", struct.pack(">I", calls[0][1]))[0],
                                           move["landing_rate"] / 100, places=6)

    def test_compiled_ledge_sampler_matches_native_transn_at_fractional_and_boundary_frames(self):
        for action, slot in ((0x5C, "LEDGE_QUICK1"), (0x5D, "LEDGE_QUICK2"),
                             (0x5E, "LEDGE_SLOW1"), (0x5F, "LEDGE_SLOW2")):
            rows = self.curves[slot]["rows"]
            for frame in [x / 4 for x in range(int(rows[-1][1] * 4) + 1)]:
                cpu = self.fixture()
                cpu.r[4], cpu.r[5], cpu.f[12] = action, OUT, float_word(frame)
                cpu.run(self.labels["BorisMelee.sample_ledge_"])
                for axis, expected in enumerate(sample(rows, frame)):
                    self.assertAlmostEqual(cpu.float_at(OUT + axis * 4), expected, delta=.0003)
                self.assertEqual(cpu.r[29], STACK)

    def test_ledge_wrapper_preserves_exact_joint_pointer_and_native_ground_displacement(self):
        for action, slot in ((0x5D, "LEDGE_QUICK2"), (0x5F, "LEDGE_SLOW2")):
            rows = self.curves[slot]["rows"]
            for facing in (-1, 1):
                cpu = self.fixture()
                cpu.write(PLAYER + 0x24, action)
                cpu.write(PLAYER + 0x44, facing)
                cpu.write(PLAYER + 0x8EC, 0x81234560)
                cpu.traps[0x800D87D0] = lambda state: None
                previous = [0, 0, 0]
                for frame in (0, 1, 3.5, 3.5, 9, 19, rows[-1][1]):
                    expected = sample(rows, frame)
                    cpu.float_at(GOBJ + 0x78, frame)
                    cpu.run(self.labels["BorisMelee.ledge_physics_"], a0=GOBJ)
                    self.assertEqual(cpu.read(PLAYER + 0x8EC), 0x81234560)
                    self.assertAlmostEqual(cpu.float_at(PLAYER + 0x60),
                                           (expected[2] - previous[2]) * facing, delta=.0004)
                    self.assertEqual(cpu.float_at(PLAYER + 0x68), 0)
                    for axis in range(3):
                        self.assertAlmostEqual(cpu.float_at(PLAYER + 0x19C + axis * 4), expected[axis], delta=.0003)
                    self.assertEqual(cpu.read(PLAYER + 0xADC), 5)
                    self.assertEqual(cpu.r[29], STACK)
                    previous = expected

    def test_ledge_phase1_and_air_phase2_preserve_native_stage_queries_and_physics(self):
        for action, slot in ((0x5C, "LEDGE_QUICK1"), (0x5D, "LEDGE_QUICK2"),
                             (0x5E, "LEDGE_SLOW1"), (0x5F, "LEDGE_SLOW2")):
            rows = self.curves[slot]["rows"]
            for facing in (-1, 1):
                for floor_found in (False, True):
                    own, native = self.fixture(), self.fixture()
                    for cpu in (own, native):
                        # Remix's platform-disappearance fix checks this real
                        # stage-clipping structure before native edge queries.
                        cpu.map(0x80131304, struct.pack(">I", GOBJ + 0x7000))
                        cpu.map(0x8013136C, struct.pack(">I", GOBJ + 0x7100))
                        cpu.write(GOBJ + 0x7000, GOBJ + 0x7200)
                        cpu.write(GOBJ + 0x7200 + 0x84, 0)
                        cpu.write(PLAYER + 0x24, action)
                        cpu.write(PLAYER + 0x44, facing)
                        cpu.write(PLAYER + 0x14C, 1)  # Aerial ledge phase2 branch.
                        cpu.float_at(TOP + 0x40, .85)
                        cpu.float_at(TOP + 0x44, 1.1)
                        cpu.float_at(TOP + 0x48, .85)
                        cpu.float_at(TOP + 0x1C, 90)
                        cpu.float_at(TOP + 0x20, 200)
                        cpu.stage_queries = []

                        def edge(state):
                            state.stage_queries.append("edge")
                            for axis, value in enumerate((100 + state.float_at(GOBJ + 0x78) * 2, 200, 0)):
                                state.float_at(state.r[5] + axis * 4, value)

                        def speed(state):
                            state.stage_queries.append("speed")
                            for axis, value in enumerate((2, 0, 0)):
                                state.float_at(state.r[5] + axis * 4, value)

                        def floor(state):
                            state.stage_queries.append("floor")
                            state.float_at(state.r[6], 200 - state.float_at(state.r[5] + 4))
                            state.r[2] = int(floor_found)

                        cpu.traps[0x800F4408] = edge
                        cpu.traps[0x800F4428] = edge
                        cpu.traps[0x800FA7B8] = speed
                        cpu.traps[0x800F3DD8] = floor
                        # Standard libultra trig is a math-library boundary;
                        # native fighter displacement still executes in MIPS.
                        cpu.traps[0x80035CD0] = lambda state: state.f.__setitem__(
                            0, float_word(math.cos(word_float(state.f[12]))))
                        cpu.traps[0x800303F0] = lambda state: state.f.__setitem__(
                            0, float_word(math.sin(word_float(state.f[12]))))
                    native.write(PLAYER + 0x8EC, TRANS)
                    own.write(PLAYER + 0x8EC, 0x81234560)
                    previous = sample(rows, 0)
                    for frame in (0, 1, 3.5, 3.5, 6, rows[-1][1]):
                        expected = sample(rows, frame)
                        for cpu in (own, native):
                            cpu.float_at(GOBJ + 0x78, frame)
                            for axis in range(3):
                                cpu.float_at(PLAYER + 0x19C + axis * 4, previous[axis])
                        for axis in range(3):
                            native.float_at(TRANS + 0x1C + axis * 4, expected[axis])
                        native.run(0x801452B4 if action & 1 else 0x80144B54, a0=GOBJ)
                        own.run(self.labels["BorisMelee.ledge_physics_"], a0=GOBJ)
                        for base, offsets in ((PLAYER, (0x48, 0x4C, 0x50)), (TOP, (0x1C, 0x20, 0x24))):
                            for offset in offsets:
                                self.assertAlmostEqual(own.float_at(base + offset), native.float_at(base + offset),
                                                       delta=.0004, msg=f"{slot} facing{facing} floor{floor_found} frame{frame}")
                        self.assertEqual(own.stage_queries, native.stage_queries)
                        self.assertEqual(own.read(PLAYER + 0x8EC), 0x81234560)
                        self.assertEqual(own.r[29], STACK)
                        previous = expected


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--symbols", type=Path, required=True)
    parser.add_argument("--native-rom", type=Path, default=ROOT / "smashremix/roms/original.z64")
    CONFIG = parser.parse_args()
    CompiledMeleeTests.__unittest_skip__ = False
    print(f"Compiled-ROM melee checks: {CONFIG.rom}")
    print(f"ROM SHA256: {hashlib.sha256(CONFIG.rom.read_bytes()).hexdigest()}")
    unittest.main(argv=[__file__], verbosity=2)
