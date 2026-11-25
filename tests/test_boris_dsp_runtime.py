"""Execute Boris Down B and selection lifecycle in a matching compiled ROM.

Run with --rom ROM --symbols matching-symbols.log. Discovery skips these
artifact-dependent checks. Native form-reset and fighter initialization dispatch
execute as MIPS; unrelated status/animation services have explicit boundaries.
This is offline verification, not emulator or live gameplay qualification.
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import re
import struct
import unittest

import test_boris_nsp_runtime as nsp
from test_boris_nsp_runtime import (
    GOBJ, HAND, MODEL, NATIVE_RESET_PARTS, PACKAGE, PLAYER, ROOT, STACK, float_word,
)

CONFIG = None


@unittest.skipUnless(CONFIG, "Run explicitly with a fresh Boris ROM and matching bass symbols")
class CompiledDSPTests(unittest.TestCase):
    label = nsp.CompiledNSPTests.label
    fixture = nsp.CompiledNSPTests.fixture
    status_boundaries = nsp.CompiledNSPTests.status_boundaries

    @classmethod
    def setUpClass(cls):
        nsp.CONFIG = CONFIG
        nsp.CompiledNSPTests.setUpClass.__func__(cls)
        cls.dsp_data = {name: int(value, 0) for name, value in re.findall(
            r"constant\s+(\w+)\((0x[0-9A-Fa-f]+|\d+)\)",
            (PACKAGE / "dsp_data.asm").read_text())}

    def dsp(self, name):
        return self.labels[f"BorisDSP.{name}"]

    def switch_fixture(self, *, selection=0, air=False, **kwargs):
        cpu = self.fixture(**kwargs)
        cpu.write(PLAYER + 0xADC, selection)
        cpu.sounds = []
        cpu.traps[0x800269C0] = lambda state: state.sounds.append(state.r[4])
        cpu.traps[0x801655C8] = lambda state: self.fail("Down B constructed a projectile")
        cpu.traps[self.label("muzzle_flash_")] = lambda state: self.fail("Down B showed a muzzle flash")
        cpu.changes = self.status_boundaries(cpu)
        cpu.write(PLAYER + 0x14C, int(air))
        cpu.run(self.dsp("initial_air_" if air else "initial_ground_"), a0=GOBJ)
        return cpu

    def update(self, cpu, frame):
        cpu.float_at(GOBJ + 0x78, frame)
        cpu.run(self.dsp("main_"), a0=GOBJ)

    def test_owned_dispatch_and_exact_nonlooping_animations_have_no_kick_events(self):
        durations = set()
        for action, slot, entry, collision, physics, dispatch, native_offset in (
            (0xE6, "DSP_GROUND", "initial_ground_", "ground_collision_", 0x800D8BB4,
             "ground_dsp", 0x103790),
            (0xE7, "DSP_AIR", "initial_air_", "air_collision_", 0x800D90E0,
             "air_dsp", 0x1035D4),
        ):
            with self.subTest(slot=slot):
                dispatch_address = self.labels[f"Character.{dispatch}.table"]
                self.assertEqual(self.rom.word(dispatch_address + self.own_id * 4), self.dsp(entry))
                native_entry = struct.unpack_from(">I", self.native.data, native_offset + 7 * 4)[0]
                self.assertEqual(self.rom.word(dispatch_address + 7 * 4), native_entry)
                native_action = 0x8012AD7C + (action - 0xDC) * 20
                self.assertEqual(self.rom.block(native_action, 20), self.native.block(native_action, 20))
                own_action = self.labels["Character.BORIS_action_array"] + (action - 0xDC) * 20
                record = self.rom.block(own_action, 20)
                self.assertEqual(struct.unpack_from(">4I", record, 4),
                                 (self.dsp("main_"), 0, physics, self.dsp(collision)))
                index = struct.unpack_from(">H", record)[0] >> 6
                self.assertLess(index, self.rom.word(self.own_struct + 0x6C))
                animation, script, flags = struct.unpack(">III", self.rom.block(
                    self.rom.word(self.own_struct + 0x64) + index * 12, 12))
                expected = (PACKAGE / f"animations/{slot}.bin").read_bytes()
                self.assertEqual(bytes(self.table[animation].extract("data")), expected)
                tracks = nsp.decode_tracks(expected, len(self.profile["joints"]))
                self.assertEqual(set(tracks), set(range(len(self.profile["joints"]))))
                self.assertTrue(all(not track.loop for track in tracks.values()))
                durations.update(track.duration for track in tracks.values())
                self.assertEqual((flags, script), (1, self.dsp("moveset")))
                self.assertEqual(self.rom.word(script), 0)
        self.assertEqual(durations, {self.dsp_data["DURATION"]})
        self.assertEqual((self.dsp_data["SWITCH_FRAME"], self.dsp_data["HIDE_FRAME"],
                          self.dsp_data["DURATION"]), (6, 14, 20))

    def test_switch_once_at_threshold_repeated_skipped_frames_and_wrap_both_kinetics(self):
        for selected in range(len(self.weapon_records)):
            for air in (False, True):
                for skipped in (False, True):
                    with self.subTest(selected=selected, air=air, skipped=skipped):
                        cpu = self.switch_fixture(selection=selected, air=air)
                        self.assertEqual(cpu.read(PLAYER + 0xADC), selected)
                        self.assertEqual(cpu.changes[-1][:3],
                                         (0xE7 if air else 0xE6, 0, float_word(1)))
                        for frame in (1, 5, 5.999):
                            self.update(cpu, frame)
                            self.assertEqual(cpu.read(PLAYER + 0xADC), selected)
                            self.assertEqual(cpu.sounds, [])
                        frame = 14 if skipped else 6
                        self.update(cpu, frame)
                        self.assertEqual(cpu.read(PLAYER + 0xADC), (selected + 1) % len(self.weapon_records))
                        self.assertEqual(cpu.sounds, [0x4C3])
                        for _ in range(3):
                            self.update(cpu, frame)
                        self.assertEqual(cpu.read(PLAYER + 0xADC), (selected + 1) % len(self.weapon_records))
                        self.assertEqual(len(cpu.sounds), 1)
                        if not skipped:
                            self.assertEqual(cpu.read(HAND + 0x50),
                                             MODEL + self.weapon_records[(selected + 1) % len(self.weapon_records)]["gun"])
                            self.assertEqual(cpu.read(PLAYER + 0x188), 0)
                        self.update(cpu, 14)
                        self.assertEqual(cpu.read(PLAYER + 0x180), 0)
                        self.assertEqual(cpu.read(HAND + 0x50), 0x81800000)
                        self.update(cpu, 20)
                        self.assertEqual(cpu.read(PLAYER + 0xADC), (selected + 1) % len(self.weapon_records))
                        self.assertEqual(cpu.read(PLAYER + 0xA0C), 0)
                        self.assertEqual(cpu.read(PLAYER + 0x24), 0xE if air else 0xA)
                        self.assertEqual(cpu.r[29], STACK)
                        self.assertNotIn(0x801655C8, [entry for entry, _ in cpu.calls])

    def test_interruption_before_and_after_commit_restores_every_hand_form_and_lod(self):
        for selected in range(len(self.weapon_records)):
            for frame in (5, 6, 13, 14):
                for form in range(3):
                    for detail in (1, 2):
                        with self.subTest(frame=frame, form=form, detail=detail):
                            cpu = self.switch_fixture(selection=selected, form=form, detail=detail)
                            normal = cpu.read(HAND + 0x50)
                            self.update(cpu, frame)
                            # Real native status reset and proc_status run, as for
                            # damage, death, item actions or forced action changes.
                            cpu.run(NATIVE_RESET_PARTS, a0=GOBJ)
                            cpu.run(cpu.read(PLAYER + 0xA0C), a0=GOBJ)
                            self.assertEqual(cpu.read(HAND + 0x50), normal)
                            self.assertEqual(cpu.read(PLAYER + 0xADC), (selected + int(frame >= 6)) % len(self.weapon_records))
                            self.assertEqual([cpu.read(PLAYER + offset)
                                              for offset in (0x17C, 0x180, 0x184, 0x188)], [0] * 4)

    def test_ground_air_transitions_preserve_phase_and_do_not_cycle_twice(self):
        for initial_selected in range(len(self.weapon_records)):
            for transition_frame in (5, 6.5, 13.5, 14):
                with self.subTest(frame=transition_frame):
                    cpu = self.switch_fixture(selection=initial_selected)
                    self.update(cpu, transition_frame)
                    cursor = cpu.read(PLAYER + 0x17C)
                    selection = cpu.read(PLAYER + 0xADC)
                    display = cpu.read(HAND + 0x50)
                    for transition, action, kinetic in (("air_transition_", 0xE7, 1),
                                                         ("ground_transition_", 0xE6, 0)):
                        cpu.run(self.dsp(transition), a0=GOBJ)
                        self.assertEqual(cpu.changes[-1][:3],
                                         (action, float_word(transition_frame), float_word(1)))
                        self.assertEqual(cpu.read(PLAYER + 0x14C), kinetic)
                        self.assertEqual(cpu.read(PLAYER + 0x17C), cursor)
                        self.assertEqual(cpu.read(PLAYER + 0xADC), selection)
                        self.assertEqual(cpu.read(HAND + 0x50), display)
                        self.assertEqual(cpu.read(PLAYER + 0x188), 0)
                        self.update(cpu, transition_frame)
                    self.update(cpu, 14)
                    self.assertEqual(cpu.read(PLAYER + 0xADC), (initial_selected + 1) % len(self.weapon_records))
                    self.assertEqual(len(cpu.sounds), 1)

    def test_collision_wrappers_route_to_owned_transition_callbacks(self):
        for wrapper, native, transition in (
            ("ground_collision_", 0x800DDDDC, "air_transition_"),
            ("air_collision_", 0x800DE6E4, "ground_transition_"),
        ):
            cpu = self.fixture()
            calls = []
            cpu.traps[native] = lambda state: calls.append(tuple(state.r[4:6]))
            cpu.run(self.dsp(wrapper), a0=GOBJ)
            self.assertEqual(calls, [(GOBJ, self.dsp(transition))])

    def test_two_fighters_cycle_independently_in_one_memory_space(self):
        cpu = self.fixture()
        other_gobj, other_player = GOBJ + 0x100, PLAYER + 0x1000
        cpu.write(other_gobj + 0x84, other_player)
        cpu.write(PLAYER + 0xADC, 0)
        cpu.write(other_player + 0xADC, 1)
        # Isolate the selection callback; native hand drawing is exercised
        # separately at every form/LOD, and must not affect state ownership.
        presentations = []
        cpu.traps[self.label("show_gun_")] = lambda state: presentations.append(state.r[4])
        cpu.traps[0x800269C0] = lambda state: None
        count = len(self.weapon_records)
        sequence = [(GOBJ, (index % count, 1)) for index in range(1, count + 1)]
        sequence += [(other_gobj, (0, index % count)) for index in range(2, count + 1)]
        for gobj, expected in sequence:
            cpu.run(self.dsp("switch_weapon_"), a0=gobj)
            self.assertEqual((cpu.read(PLAYER + 0xADC), cpu.read(other_player + 0xADC)), expected)
        self.assertEqual(presentations, [gobj for gobj, _ in sequence])

    def test_native_fresh_and_rebirth_initializer_dispatch_resets_only_owned_word(self):
        table = self.labels["Character.initial_script.table"]
        self.assertEqual(self.rom.word(table + self.own_id * 4), self.label("initial_script_"))
        # This is the native ftManagerInitFighter jump-table dispatch shared by
        # first creation and stock rebirth. Keep its original v1 ABI/continuation.
        for old_selection in (*range(len(self.weapon_records)), 0xDEADBEEF):
            cpu = self.fixture()
            air_dash = self.labels["AirDodge.air_dash_player_port_array"]
            cpu.map(air_dash, bytes((1, 1, 1, 1)))
            cpu.write(PLAYER + 0xAD8, 0x12345678)
            cpu.write(PLAYER + 0xADC, old_selection)
            cpu.write(PLAYER + 0xAE0, 0x89ABCDEF)
            cpu.r[3], cpu.r[12] = PLAYER, self.own_id * 4
            incoming = list(cpu.r)
            cpu.run(0x800D7DA8, stop_at=0x800D7F0C)
            self.assertEqual(cpu.read(PLAYER + 0xADC), 0)
            self.assertEqual(cpu.read(PLAYER + 0xAD8), 0x12345678)
            self.assertEqual(cpu.read(PLAYER + 0xAE0), 0x89ABCDEF)
            self.assertEqual(cpu.read(air_dash), 0x00010101,
                             "Boris initialization must preserve Remix's per-port air-dash reset")
            self.assertEqual(cpu.r[3], incoming[3])
            self.assertEqual(cpu.r[29], STACK)
        captain_initial = struct.unpack_from(">I", self.native.data, 0xAB294 + 7 * 4)[0]
        self.assertEqual(self.rom.word(table + 7 * 4), captain_initial)
        # Both actual native lifecycle callers still reach that same initializer.
        init_call = 0x0C000000 | ((0x800D79F0 >> 2) & 0x03FFFFFF)
        self.assertEqual(self.rom.word(0x800D86AC), init_call)  # ftManagerMakeFighter
        rebirth_offset = 0x8013D084 - 0x800855C0  # verified battle-overlay mapping
        self.assertEqual(struct.unpack_from(">I", self.rom.data, rebirth_offset)[0], init_call)

    def test_tag_team_replacement_explicitly_resets_selected_weapon_after_spawn(self):
        for selected in range(len(self.weapon_records)):
            spawn = self.labels["TagTeam.load_next_char_._spawn"]
            # Execute the compiled replacement-fighter creation boundary and its
            # explicit passive reset, stopping before unrelated HUD setup.
            cpu = self.fixture()
            cpu.write(PLAYER + 0xADC, selected)
            calls = []
            cpu.traps[0x800D7F3C] = lambda state: (calls.append("create"), state.r.__setitem__(2, GOBJ))
            cpu.traps[0x800E7F68] = lambda state: calls.append("unlock")
            block = self.rom.block(spawn, 64)
            reset = struct.pack(">I", (43 << 26) | (5 << 21) | 0xADC)  # sw r0,0xADC(a1)
            self.assertEqual(block.count(reset), 1)
            end = spawn + block.index(reset) + 4
            cpu.run(spawn, stop_at=end)
            self.assertEqual(calls, ["create", "unlock"])
            self.assertEqual(cpu.read(PLAYER + 0xADC), 0)

    def test_neutral_entry_cleanup_and_landing_do_not_reset_selection(self):
        for selected in range(len(self.weapon_records)):
            cpu = self.switch_fixture(selection=selected)
            cpu.run(self.label("cleanup_"), a0=GOBJ)
            for entry in ("initial_ground_", "initial_air_"):
                cpu.run(self.label(entry), a0=GOBJ)
                knife = self.weapon_records[selected]["config"]["kind"] == "knife"
                if not knife:
                    cpu.run(self.label("show_gun_"), a0=GOBJ)
                for transition in ("ground_transition_", "air_transition_"):
                    cpu.run(self.label(("knife_" if knife else "") + transition), a0=GOBJ)
                    self.assertEqual(cpu.read(PLAYER + 0xADC), selected)
                cpu.run(self.label("cleanup_"), a0=GOBJ)
                self.assertEqual(cpu.read(PLAYER + 0xADC), selected)

    def test_real_native_grounded_dispatch_preserves_selection_and_resets_air_dash(self):
        # Native mpCommonSetFighterLandingParams dispatch is also reached by
        # ledge/ground resets. The inherited Captain handler clears +ADC in a
        # branch delay slot; checking table inheritance alone missed that bug.
        cpu = self.fixture()
        other_player = PLAYER + 0x1000
        air_dash = self.labels["AirDodge.air_dash_player_port_array"]
        cpu.map(air_dash, bytes((1, 1, 1, 1)))
        for player, port in ((PLAYER, 0), (other_player, 1)):
            cpu.write(player + 8, self.own_id)
            cpu.write(player + 0xD, port, 1)
            cpu.write(player + 0xADC, port + 1)
        for player in (PLAYER, other_player, PLAYER):
            cpu.write(GOBJ + 0x84, player)
            cpu.run(0x800DE368, a0=GOBJ)
            self.assertEqual(cpu.read(PLAYER + 0xADC), 1)
            self.assertEqual(cpu.read(other_player + 0xADC), 2)
        self.assertEqual(cpu.read(air_dash), 0x00000101)
        # Captain retains his own punch-counter reset in the same native path.
        cpu.write(PLAYER + 8, 7)
        cpu.run(0x800DE368, a0=GOBJ)
        self.assertEqual(cpu.read(PLAYER + 0xADC), 0)

    def test_up_b_dispatch_is_owned_and_unused_catch_actions_remain_native(self):
        for dispatch, native_offset, entry in (("ground_usp", 0x103720, 'initial_ground_'),
                                                ("air_usp", 0x103568, 'initial_air_')):
            address = self.labels[f"Character.{dispatch}.table"]
            native_entry = struct.unpack_from(">I", self.native.data, native_offset + 7 * 4)[0]
            self.assertEqual(self.rom.word(address + self.own_id * 4), self.labels[f'BorisUSP.{entry}'])
            self.assertEqual(self.rom.word(address + 7 * 4), native_entry)
        for action in (0xEC, 0xED):
            own = self.labels["Character.BORIS_action_array"] + (action - 0xDC) * 20
            native = 0x8012AD7C + (action - 0xDC) * 20
            self.assertEqual(self.rom.block(own, 20), self.native.block(native, 20))
        for action in (0xEB, 0xEE):
            own = self.labels['Character.BORIS_action_array'] + (action-0xDC)*20
            native = 0x8012AD7C + (action-0xDC)*20
            expected = (self.native.word(native), self.labels['BorisUSP.main_'],
                        0x80160370, self.labels['BorisUSP.physics_'],self.labels['BorisUSP.collision_'])
            self.assertEqual(struct.unpack('>5I',self.rom.block(own,20)),expected)

    def test_owned_up_b_entries_preserve_selection_without_registering_a_catch(self):
        for selected in range(len(self.weapon_records)):
            for entry, action in ((self.labels['BorisUSP.initial_ground_'], 0xEB),
                                  (self.labels['BorisUSP.initial_air_'], 0xEE)):
                with self.subTest(entry=hex(entry), selected=selected):
                    cpu = self.fixture()
                    cpu.write(PLAYER + 8, self.own_id)
                    cpu.write(PLAYER + 0xADC, selected)
                    self.status_boundaries(cpu)
                    catches = []
                    # Execute the owned entry and catch any unintended use of
                    # Falcon's native grab registration service.
                    cpu.traps[0x800E80A4] = lambda state: catches.append(tuple(state.r[4:8]))
                    cpu.traps[0x800E0830] = lambda state: None
                    read_start, write_start = len(cpu.reads), len(cpu.writes)
                    cpu.run(entry, a0=GOBJ)
                    self.assertEqual(cpu.read(PLAYER + 0x24), action)
                    self.assertEqual(catches, [])
                    self.assertNotIn(PLAYER + 0xADC, cpu.reads[read_start:])
                    self.assertNotIn((PLAYER + 0xADC, 4), cpu.writes[write_start:])
                    self.assertEqual(cpu.read(PLAYER + 0xADC), selected)
                    self.assertEqual(cpu.r[29], STACK)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--symbols", type=Path, required=True)
    parser.add_argument("--native-rom", type=Path, default=ROOT / "smashremix/roms/original.z64")
    CONFIG = parser.parse_args()
    CompiledDSPTests.__unittest_skip__ = False
    print(f"Compiled-ROM Down B/lifecycle checks: {CONFIG.rom}")
    print(f"ROM SHA256: {hashlib.sha256(CONFIG.rom.read_bytes()).hexdigest()}")
    unittest.main(argv=[__file__], verbosity=2)
