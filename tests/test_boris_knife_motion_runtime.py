"""Execute Boris's dedicated throwing motion from a matching ROM/symbol pair.

Move dispatch, event timing, real native weapon construction, model restoration,
and native status cleanup execute as MIPS. Animation/status dispatch, joint world
transform and graphics submission are explicit boundaries; this is offline
verification, not live gameplay or rendered animation QA.
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import re
import struct
import unittest

import test_boris_nsp_runtime as nsp
import test_boris_weapon_visuals_runtime as visuals
from test_boris_nsp_runtime import (
    BULLET, BULLET_DOBJ, BULLET_GOBJ, GOBJ, HAND, MODEL, NATIVE_DETAIL,
    NATIVE_SET_PART, PACKAGE, PLAYER, ROOT, STACK, decode_tracks, float_word,
)

CONFIG = None
NATIVE_DISPLAY = 0x800F293C


@unittest.skipUnless(CONFIG, "Run explicitly with a fresh Boris ROM and matching bass symbols")
class CompiledKnifeMotionTests(unittest.TestCase):
    label = nsp.CompiledNSPTests.label
    fixture = visuals.CompiledWeaponVisualTests.fixture
    projectile_fixture = nsp.CompiledNSPTests.projectile_fixture
    constructor_fixture = nsp.CompiledNSPTests.constructor_fixture
    main_dependency_closure = nsp.CompiledNSPTests.main_dependency_closure
    status_boundaries = nsp.CompiledNSPTests.status_boundaries

    @classmethod
    def setUpClass(cls):
        nsp.CONFIG = CONFIG
        nsp.CompiledNSPTests.setUpClass.__func__(cls)
        cls.knife = {name: int(value, 0) for name, value in re.findall(
            r"constant\s+(\w+)\((0x[0-9A-Fa-f]+|\d+)\)",
            (PACKAGE / "knife_data.asm").read_text())}
        cls.weapon_id = cls.knife["WEAPON_ID"]
        cls.record = cls.weapon_records[cls.weapon_id]
        cls.melee = {name: int(value, 0) for name, value in re.findall(
            r"constant\s+(\w+)\((0x[0-9A-Fa-f]+|\d+)\)",
            (PACKAGE / "melee_data.asm").read_text())}
        cls.usp = {name: int(value, 0) for name, value in re.findall(
            r"constant\s+(\w+)\((0x[0-9A-Fa-f]+|\d+)\)",
            (PACKAGE / "usp_data.asm").read_text())}

    def motion_fixture(self, *, air=False, facing=1, exhausted=False):
        cpu = self.constructor_fixture()
        cpu.changes = self.status_boundaries(cpu)
        cpu.write(PLAYER + 0xADC, self.weapon_id)
        cpu.write(PLAYER + 0x14C, int(air))
        cpu.write(PLAYER + 0x44, facing)
        cpu.write(GOBJ + 0x2C, self.labels["BorisWeaponVisuals.display_"])
        if exhausted:
            cpu.write(0x8018CFF0, 0)
        cpu.transforms, cpu.sounds = [], []

        def transform(state):
            self.assertEqual(state.r[4], HAND)
            authored = tuple(state.float_at(state.r[5] + 4 * i) for i in range(3))
            self.assertEqual(authored, self.record["muzzle"])
            cpu.transforms.append((state.float_at(GOBJ + 0x78), authored))
            for i, value in enumerate((123.0, 456.0, 789.0)):
                state.float_at(state.r[5] + i * 4, value)

        def sound(state):
            cpu.sounds.append(state.r[4])
            state.r[2] = 0  # A sound return must not masquerade as spawn failure.

        cpu.traps[0x800EDF24] = transform
        cpu.traps[0x800269C0] = sound
        cpu.run(self.label("initial_air_" if air else "initial_ground_"), a0=GOBJ)
        return cpu

    def tick(self, cpu, frame, *, repeat=2):
        cpu.float_at(GOBJ + 0x78, frame)
        for _ in range(repeat):
            if cpu.read(PLAYER + 0x24) in (0xE8, 0xE9):
                cpu.run(self.label("knife_main_"), a0=GOBJ)

    def draw(self, cpu, expected_offset, *, gobj=GOBJ, left_offset=None):
        player = cpu.read(gobj + 0x84)
        hand = cpu.read(player + 0x928)
        left_hand = cpu.read(player + 0x910)
        expected_left = (cpu.read(left_hand + 0x50) if left_offset is None else MODEL + left_offset)
        before = bytes(cpu.region(gobj, 0x8000)[0])
        saved = [0xA1234000 + i for i in range(8)]
        cpu.r[16:24] = saved
        seen = []

        def native(state):
            self.assertEqual(state.r[4], gobj)
            seen.append((state.read(left_hand + 0x50), state.read(hand + 0x50)))
            for index in (*range(2, 16), 24, 25):
                state.r[index] = 0xBAD00000 + index

        cpu.traps[NATIVE_DISPLAY] = native
        cpu.run(self.labels["BorisWeaponVisuals.display_"], a0=gobj)
        self.assertEqual(seen, [(expected_left, MODEL + expected_offset)])
        self.assertEqual(cpu.r[16:24], saved)
        self.assertEqual(cpu.r[29], STACK)
        self.assertEqual(bytes(cpu.region(gobj, 0x8000)[0]), before,
                         "Display changed native hand/body or move state")

    def draw_after_throw(self, cpu):
        """Each exit chooses its own hands, keyboard or selected weapon."""
        action = cpu.read(PLAYER + 0x24)
        size = visuals.ACTION_SIZES.get(action, 0)
        if action in (0xEB, 0xEE):
            self.draw(cpu, self.usp['KEYBOARD_DISPLAY'])
        elif size:
            self.draw(cpu, self.melee[f"RIGHT_{size}X_DISPLAY"],
                      left_offset=self.melee[f"LEFT_{size}X_DISPLAY"])
        else:
            self.draw(cpu, self.weapon_records[cpu.read(PLAYER + 0xADC)]["gun"])

    def test_entry_dispatches_only_selected_knife_to_its_dedicated_actions(self):
        self.assertEqual(self.record["config"]["kind"], "knife")
        for selected in range(len(self.weapon_records)):
            for air in (False, True):
                with self.subTest(selected=selected, air=air):
                    cpu = self.fixture(form=2)
                    changes = self.status_boundaries(cpu)
                    cpu.write(PLAYER + 0xADC, selected)
                    cpu.run(self.label("initial_air_" if air else "initial_ground_"), a0=GOBJ)
                    expected = self.weapon_records[selected]['actions'][int(air)]
                    self.assertEqual(changes, [(expected, 0, float_word(1), 0)])
                    self.assertEqual(cpu.read(PLAYER + 0xADC), selected)
                    self.assertEqual([cpu.read(PLAYER + offset) for offset in
                                      (0x17C, 0x180, 0x184, 0x188)], [0] * 4)
                    self.assertEqual(cpu.read(PLAYER + 0x995, 1), 2)
                    self.assertEqual(cpu.read(HAND + 0x50), 0x81800200)
                    self.assertEqual(cpu.read(PLAYER + 0xA0C), self.label("cleanup_"))

    def test_action_resources_are_exact_nonlooping_authored_throws_with_empty_moveset(self):
        durations = set()
        for action, slot, collision, physics in (
            (0xE8, "KNIFE_GROUND", "knife_ground_collision_", 0x800D8BB4),
            (0xE9, "KNIFE_AIR", "knife_air_collision_", 0x800D90E0),
        ):
            record = self.rom.block(self.labels["Character.BORIS_action_array"] +
                                    (action - 0xDC) * 20, 20)
            self.assertEqual(struct.unpack_from(">4I", record, 4),
                             (self.label("knife_main_"), 0, physics, self.label(collision)))
            index = struct.unpack_from(">H", record)[0] >> 6
            animation, moveset, flags = struct.unpack(">III", self.rom.block(
                self.rom.word(self.own_struct + 0x64) + index * 12, 12))
            expected = (PACKAGE / f"animations/{slot}.bin").read_bytes()
            self.assertEqual(bytes(self.table[animation].extract("data")), expected)
            tracks = decode_tracks(expected, len(self.profile["joints"]))
            self.assertEqual(set(tracks), set(range(len(self.profile["joints"]))))
            self.assertTrue(all(not track.loop for track in tracks.values()))
            durations.update(track.duration for track in tracks.values())
            self.assertEqual((moveset, flags), (self.label("moveset"), 1))
            self.assertEqual(self.rom.word(moveset), 0)
            native_action = 0x8012AD7C + (action - 0xDC) * 20
            self.assertEqual(self.rom.block(native_action, 20), self.native.block(native_action, 20))
        self.assertEqual(durations, {self.knife["DURATION"]})
        self.assertEqual(list(struct.iter_unpack(">II", self.rom.block(
            self.label("knife_event_table"), 16))), [
                (self.knife["RELEASE_FRAME"], self.label("knife_release_")),
                (self.knife["REARM_FRAME"], self.label("knife_rearm_"))])

    def test_actual_constructor_releases_once_at_marker_and_rearms_without_flash(self):
        for air in (False, True):
            for facing in (-1, 1):
                with self.subTest(air=air, facing=facing):
                    cpu = self.motion_fixture(air=air, facing=facing)
                    cpu.r[17] = 0xDEAD0040
                    original_hand = cpu.read(HAND + 0x50)
                    for frame in (1, 11.75, 12, 12, 17, 22, 27.75, 28, 33):
                        self.tick(cpu, frame)
                        released = 12 <= frame < 28
                        self.assertEqual(cpu.read(PLAYER + 0x184), int(released))
                        self.assertEqual(cpu.read(PLAYER + 0x180), 0)
                        self.assertEqual(cpu.read(PLAYER + 0x188), 0)
                        self.assertEqual(cpu.read(HAND + 0x50), original_hand)
                        self.assertEqual(cpu.read(PLAYER + 0x995, 1), 0)
                        self.assertEqual(cpu.r[17], 0xDEAD0040)
                        self.draw(cpu, self.knife["HAND_DISPLAY_OFFSET"] if released else self.record["gun"])
                        cpu.r[17] = 0xDEAD0040
                    self.assertEqual(cpu.render_calls, ["direct"])
                    self.assertEqual(len(cpu.transforms), 1)
                    self.assertEqual(cpu.transforms[0][0], 12)
                    self.assertEqual(cpu.sounds, [0x12])
                    self.assertEqual(cpu.read(BULLET + 8), GOBJ)
                    self.assertEqual(cpu.read(BULLET + 0x104), self.record["authored"]["damage"])
                    self.assertEqual(cpu.read(BULLET + 0x268), self.record["lifetime"])
                    self.assertEqual(cpu.float_at(BULLET + 0x20), facing * self.record["speed"])
                    self.assertEqual(cpu.float_at(BULLET_DOBJ + 0x38), 0)
                    self.assertEqual(cpu.read(PLAYER + 0x17C), 2)
                    self.tick(cpu, 34)
                    self.assertEqual(cpu.read(PLAYER + 0x24), 0xE if air else 0xA)
                    self.assertEqual(cpu.read(PLAYER + 0xA0C), 0)
                    self.assertEqual(cpu.r[29], STACK)

    def test_skipped_markers_catch_up_once_and_new_activation_can_throw_again(self):
        for frames in ([1, 12, 28, 33], [1, 29], [33], [34]):
            with self.subTest(frames=frames):
                cpu = self.motion_fixture()
                for frame in frames:
                    self.tick(cpu, frame)
                self.assertEqual(cpu.render_calls, ["direct"])
                self.assertEqual(cpu.sounds, [0x12])
                self.assertEqual(cpu.read(PLAYER + 0x184), 0)
                self.tick(cpu, 34)
                self.assertEqual(cpu.read(PLAYER + 0xA0C), 0)
                # Return the fixture's one weapon slot to the native free list.
                cpu.write(0x8018CFF0, BULLET)
                cpu.write(BULLET, 0)
                cpu.run(self.label("initial_ground_"), a0=GOBJ)
                self.tick(cpu, 12)
                self.assertEqual(cpu.render_calls, ["direct", "direct"])
                self.assertEqual(cpu.sounds, [0x12, 0x12])
                self.assertEqual(cpu.read(PLAYER + 0x184), 1)

    def test_native_pool_exhaustion_consumes_release_but_retains_held_knife(self):
        for air in (False, True):
            cpu = self.motion_fixture(air=air, exhausted=True)
            before = bytes(cpu.region(BULLET, 0x400)[0][BULLET - GOBJ:BULLET - GOBJ + 0x400])
            self.tick(cpu, 12)
            self.assertEqual(cpu.read(PLAYER + 0x17C), 1)
            self.assertEqual(cpu.read(PLAYER + 0x184), 0)
            self.draw(cpu, self.record["gun"])
            cpu.write(0x8018CFF0, BULLET)  # A later free slot does not retry this press.
            for frame in (12, 17, 22, 28, 33):
                self.tick(cpu, frame)
                self.draw(cpu, self.record["gun"])
            self.assertEqual(cpu.render_calls, [])
            self.assertEqual(cpu.sounds, [0x12])
            self.assertEqual(len(cpu.transforms), 1)
            self.assertEqual(bytes(cpu.region(BULLET, 0x400)[0][BULLET - GOBJ:BULLET - GOBJ + 0x400]), before)
            self.assertEqual(cpu.read(PLAYER + 0x188), 0)

    def test_fire_returns_actual_spawn_result_despite_effect_return_registers(self):
        for selected, record in enumerate(self.weapon_records):
            for exhausted in (False, True):
                with self.subTest(selected=selected, exhausted=exhausted):
                    cpu = self.motion_fixture(exhausted=exhausted)
                    cpu.write(PLAYER + 0xADC, selected)
                    cpu.traps[0x800EDF24] = lambda state: None
                    cpu.traps[0x800269C0] = lambda state: state.r.__setitem__(2, 0xBAD00000)
                    cpu.r[5], cpu.r[17] = 0, 0xDEAD0040
                    cpu.run(self.label("fire_"), a0=GOBJ)
                    self.assertEqual(cpu.r[2], 0 if exhausted else BULLET_GOBJ)
                    self.assertEqual(cpu.r[17], 0xDEAD0040)
                    cpu.r[5] = record["shot_count"]
                    cpu.run(self.label("fire_"), a0=GOBJ)
                    self.assertEqual(cpu.r[2], 0)

    def test_ground_air_collision_transitions_preserve_release_phase_and_frame(self):
        for frame in (1, 11.75, 12, 17, 27.75, 28, 33):
            for air in (False, True):
                with self.subTest(frame=frame, air=air):
                    cpu = self.motion_fixture(air=air)
                    self.tick(cpu, frame)
                    cursor, released = cpu.read(PLAYER + 0x17C), cpu.read(PLAYER + 0x184)
                    count = len(cpu.transforms)
                    seen = []

                    def collide(state):
                        seen.append(state.r[5])
                        state.run(state.r[5], a0=state.r[4])

                    cpu.traps[0x800DDDDC] = collide
                    cpu.traps[0x800DE6E4] = collide
                    for becomes_air in (not air, air):
                        source = "knife_ground_collision_" if becomes_air else "knife_air_collision_"
                        target = "knife_air_transition_" if becomes_air else "knife_ground_transition_"
                        cpu.run(self.label(source), a0=GOBJ)
                        self.assertEqual(seen[-1], self.label(target))
                        self.assertEqual(cpu.read(PLAYER + 0x24), 0xE9 if becomes_air else 0xE8)
                        self.assertEqual(cpu.read(PLAYER + 0x14C), int(becomes_air))
                        self.assertEqual(cpu.float_at(GOBJ + 0x78), frame)
                        self.assertEqual(cpu.read(PLAYER + 0x17C), cursor)
                        self.assertEqual(cpu.read(PLAYER + 0x184), released)
                        self.assertEqual(cpu.read(PLAYER + 0xA0C), self.label("cleanup_"))
                        self.tick(cpu, frame)
                        self.assertEqual(len(cpu.transforms), count)
                    self.tick(cpu, 33)
                    self.assertEqual(len(cpu.transforms), 1)
                    self.assertEqual(cpu.read(PLAYER + 0x184), 0)
                    self.assertEqual(cpu.r[29], STACK)

    def test_native_status_cleanup_clears_throw_without_hiding_hand_or_touching_projectile(self):
        for flags in (0, 0x20):
            for frame in (11.75, 12, 17, 28):
                for next_action in (0x25, 0x50, 0, 0xD0):
                    with self.subTest(flags=flags, frame=frame, next_action=next_action):
                        cpu = self.motion_fixture()
                        self.tick(cpu, frame)
                        before_hand = cpu.read(HAND + 0x50)
                        before_bullet = [cpu.read(BULLET + offset) for offset in range(0, 0x300, 4)]
                        # Execute actual ftMainSetStatus model-reset and callback
                        # blocks, independently of status_boundaries().
                        cpu.r[16], cpu.r[17] = flags, PLAYER
                        cpu.write(STACK + 0x90, GOBJ)
                        cpu.run(0x800E7040, stop_at=0x800E7068)
                        cpu.run(0x800E74B4, stop_at=0x800E74CC)
                        cpu.write(PLAYER + 0x24, next_action)
                        self.assertEqual(cpu.read(HAND + 0x50), before_hand)
                        self.assertEqual(cpu.read(PLAYER + 0x995, 1), 0)
                        self.assertEqual(cpu.read(PLAYER + 0xA0C), 0)
                        self.assertEqual([cpu.read(PLAYER + offset) for offset in
                                          (0x17C, 0x180, 0x184, 0x188)], [0] * 4)
                        self.assertEqual([cpu.read(BULLET + offset) for offset in range(0, 0x300, 4)], before_bullet)
                        self.draw_after_throw(cpu)

    def test_released_draw_keeps_bare_hand_visible_and_restores_all_native_forms_and_lods(self):
        for form in (-1, 0, 1, 2):
            for detail in (1, 2):
                for action in (0xE8, 0xE9):
                    with self.subTest(form=form, detail=detail, action=action):
                        cpu = self.fixture(form=max(form, 0), detail=detail)
                        if form == -1:
                            cpu.r[5], cpu.r[6] = 16, 0xFFFFFFFF
                            cpu.run(NATIVE_SET_PART, a0=GOBJ)
                            self.assertEqual(cpu.read(HAND + 0x50), 0)
                        cpu.write(PLAYER + 0xADC, self.weapon_id)
                        cpu.write(PLAYER + 0x24, action)
                        cpu.write(PLAYER + 0x184, 1)
                        self.draw(cpu, self.knife["HAND_DISPLAY_OFFSET"])
                        self.draw(cpu, self.knife["HAND_DISPLAY_OFFSET"])
                        cpu.r[5] = 3 - detail
                        cpu.run(NATIVE_DETAIL, a0=GOBJ)
                        self.draw(cpu, self.knife["HAND_DISPLAY_OFFSET"])
                        cpu.run(self.label("knife_rearm_"), a0=GOBJ)
                        self.draw(cpu, self.record["gun"])

    def test_unrelated_action_or_weapon_cannot_use_stale_release_state(self):
        for selected in range(len(self.weapon_records)):
            for action in (0xA, 0xE, 0x25, 0x50, 0xD0, 0xE4, 0xE5, 0xE6, 0xE7, 0xEB, 0xEE, 0xE8, 0xE9):
                if selected == self.weapon_id and action in (0xE8, 0xE9):
                    continue
                with self.subTest(selected=selected, action=action):
                    cpu = self.fixture()
                    cpu.write(PLAYER + 0xADC, selected)
                    cpu.write(PLAYER + 0x24, action)
                    cpu.write(PLAYER + 0x184, 1)
                    self.draw_after_throw(cpu)

    def test_animation_end_before_release_cleans_up_without_phantom_throw(self):
        for frame in (0, -1):
            cpu = self.motion_fixture()
            self.tick(cpu, frame)
            self.assertEqual(cpu.read(PLAYER + 0x24), 0xA)
            self.assertEqual(cpu.read(PLAYER + 0xA0C), 0)
            self.assertEqual(cpu.transforms, [])
            self.assertEqual(cpu.sounds, [])
            self.assertEqual(cpu.render_calls, [])

    def test_two_borises_keep_independent_release_visibility(self):
        cpu = self.fixture()
        other_gobj = GOBJ + 0x10000
        other_player, other_hand = other_gobj + 0x1000, other_gobj + 0x3000
        cpu.map(other_gobj, bytes(0x8000))
        cpu.write(other_gobj + 0x84, other_player)
        cpu.write(other_player + 0x928, other_hand)
        cpu.write(other_hand + 0x50, 0x81800210)
        cpu.write(other_player + 0x910, other_gobj + 0x3400)
        cpu.write(other_gobj + 0x3400 + 0x50, 0x81900210)
        for player in (PLAYER, other_player):
            cpu.write(player + 0xADC, self.weapon_id)
            cpu.write(player + 0x24, 0xE8)
        for first_released, second_released in ((1, 0), (0, 1), (1, 1)):
            cpu.write(PLAYER + 0x184, first_released)
            cpu.write(other_player + 0x184, second_released)
            for gobj, released in ((GOBJ, first_released), (other_gobj, second_released)):
                self.draw(cpu, self.knife["HAND_DISPLAY_OFFSET"] if released else self.record["gun"],
                          gobj=gobj)
            self.assertEqual(cpu.read(PLAYER + 0x184), first_released)
            self.assertEqual(cpu.read(other_player + 0x184), second_released)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--symbols", type=Path, required=True)
    parser.add_argument("--native-rom", type=Path, default=ROOT / "smashremix/roms/original.z64")
    CONFIG = parser.parse_args()
    CompiledKnifeMotionTests.__unittest_skip__ = False
    print(f"Compiled-ROM knife-motion checks: {CONFIG.rom}")
    print(f"ROM SHA256: {hashlib.sha256(CONFIG.rom.read_bytes()).hexdigest()}")
    unittest.main(argv=[__file__], verbosity=2)
