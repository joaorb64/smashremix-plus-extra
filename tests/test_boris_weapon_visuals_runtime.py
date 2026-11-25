"""Check Boris's persistent weapon draw callback in a matching compiled ROM.

The actual initializer, selected-weapon wrapper, native model-form functions
and grounded reset path execute as bounded MIPS. Native graphics submission is
an explicit boundary: these checks verify display ownership, not rendered pixels.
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
    GOBJ, HAND, MODEL, NATIVE_DETAIL, NATIVE_RESET_PARTS, NATIVE_SET_PART,
    MODEL_PARTS, PARTS, PLAYER, ROOT, STACK,
)

CONFIG = None
NATIVE_DISPLAY = 0x800F293C
LEFT_HAND, LEFT_PARTS, LEFT_FORMS = GOBJ + 0x3400, GOBJ + 0x3600, GOBJ + 0x5400
NON_SMASH_ACTIONS = (*range(0x4F, 0x51), *range(0x5C, 0x60), *range(0xBE, 0xC6),
                     0xC7, 0xC9, *range(0xD1, 0xE0))
SMASH_ACTIONS = tuple(range(0xCA, 0xD1))
ACTION_SIZES = {**dict.fromkeys(NON_SMASH_ACTIONS, 2), **dict.fromkeys(SMASH_ACTIONS, 4)}


@unittest.skipUnless(CONFIG, "Run explicitly with a fresh Boris ROM and matching bass symbols")
class CompiledWeaponVisualTests(unittest.TestCase):
    label = nsp.CompiledNSPTests.label
    status_boundaries = nsp.CompiledNSPTests.status_boundaries

    @classmethod
    def setUpClass(cls):
        nsp.CONFIG = CONFIG
        nsp.CompiledNSPTests.setUpClass.__func__(cls)
        cls.melee_data = {name: int(value, 0) for name, value in re.findall(
            r"constant\s+(\w+)\((0x[0-9A-Fa-f]+|\d+)\)",
            (nsp.PACKAGE / "melee_data.asm").read_text())}
        cls.knife_data = {name: int(value, 0) for name, value in re.findall(
            r"constant\s+(\w+)\((0x[0-9A-Fa-f]+|\d+)\)",
            (nsp.PACKAGE / "knife_data.asm").read_text())}
        cls.taunt_data = {name: int(value, 0) for name, value in re.findall(
            r"constant\s+(\w+)\((0x[0-9A-Fa-f]+|\d+)\)",
            (nsp.PACKAGE / "taunt_data.asm").read_text())}
        cls.usp_data = {name: int(value, 0) for name, value in re.findall(
            r"constant\s+(\w+)\((0x[0-9A-Fa-f]+|\d+)\)",
            (nsp.PACKAGE / "usp_data.asm").read_text())}

    def fixture(self, *, form=0, detail=1, left_form=None):
        cpu = nsp.CompiledNSPTests.fixture(self, form=form, detail=detail)
        if left_form is None:
            left_form = (form + 1) % 3
        cpu.write(PLAYER + 0x910, LEFT_HAND)
        cpu.write(LEFT_HAND + 0x84, LEFT_PARTS)
        cpu.write(MODEL_PARTS + (10 - 4) * 4, LEFT_FORMS)
        for index in range(3):
            for lod in range(2):
                pointer = LEFT_FORMS + (index * 2 + lod) * 20
                cpu.write(pointer, 0x81900000 + index * 0x100 + lod * 0x10)
                cpu.write(pointer + 16, 0, 1)
        cpu.write(PLAYER + 0x988, left_form, 1)
        cpu.write(PLAYER + 0x989, left_form, 1)
        cpu.write(LEFT_HAND + 0x50, 0x81900000 + left_form * 0x100 + (detail - 1) * 0x10)
        return cpu

    @property
    def display(self):
        return self.labels["BorisWeaponVisuals.display_"]

    def install(self, cpu, player=PLAYER):
        cpu.r[3] = player
        cpu.run(self.label("initial_script_"), stop_at=0x800D7F0C)

    def draw(self, cpu, *, gobj=GOBJ, flash=False, bare=False):
        player = cpu.read(gobj + 0x84)
        hand = cpu.read(player + 0x928)
        left_hand = cpu.read(player + 0x910)
        selected = cpu.read(player + 0xADC)
        native_displays = (cpu.read(left_hand + 0x50), cpu.read(hand + 0x50))
        size = ACTION_SIZES.get(cpu.read(player + 0x24), 0)
        if cpu.read(player + 0x24) in (0xEB, 0xEE):
            expected = (native_displays[0], MODEL + self.usp_data['KEYBOARD_DISPLAY'])
        elif cpu.read(player + 0x24) in (5,0xBD,0xE0,0xE1,*range(0xA6,0xAB),*range(0x10000,0x1000F)):
            expected = tuple(MODEL + self.taunt_data[f"{side}_HAND_DISPLAY"]
                             for side in ("LEFT", "RIGHT"))
        elif size:
            expected = tuple(MODEL + self.melee_data[f"{side}_{size}X_DISPLAY"]
                             for side in ("LEFT", "RIGHT"))
        else:
            right = (self.knife_data["HAND_DISPLAY_OFFSET"] if bare else
                     self.weapon_records[selected]["flash" if flash else "gun"])
            expected = (native_displays[0], MODEL + right)
        before = bytes(cpu.region(gobj, 0x8000)[0])
        cpu.r[16:24] = [0xA0000100 + i for i in range(8)]
        callee_saved = cpu.r[16:24]
        seen = []

        def native(state):
            self.assertEqual(state.r[4], gobj)
            seen.append((state.read(left_hand + 0x50), state.read(hand + 0x50)))
            # Native graphics is free to clobber caller-saved registers. The
            # wrapper must retain its restoration addresses across this call.
            for index in (*range(2, 16), 24, 25):
                state.r[index] = 0xBAD00000 + index

        cpu.traps[NATIVE_DISPLAY] = native
        cpu.run(cpu.read(gobj + 0x2C), a0=gobj)
        self.assertEqual(seen, [expected])
        self.assertEqual((cpu.read(left_hand + 0x50), cpu.read(hand + 0x50)), native_displays)
        self.assertEqual(cpu.r[16:24], callee_saved)
        self.assertEqual(cpu.r[29], STACK)
        self.assertEqual(bytes(cpu.region(gobj, 0x8000)[0]), before,
                         "Drawing changed fighter/model state outside its temporary display override")

    def test_initializer_installs_once_and_preserves_custom_render_callbacks(self):
        for callback in (NATIVE_DISPLAY, self.display, 0x81712340, 0):
            with self.subTest(callback=hex(callback)):
                cpu = self.fixture(form=2, detail=2)
                cpu.write(GOBJ + 0x2C, callback)
                cpu.write(PLAYER + 0xADC, 1)
                original_hand = cpu.read(HAND + 0x50)
                self.install(cpu)
                expected = self.display if callback == NATIVE_DISPLAY else callback
                self.assertEqual(cpu.read(GOBJ + 0x2C), expected)
                self.assertEqual(cpu.read(PLAYER + 0xADC), 0)
                self.assertEqual(cpu.read(HAND + 0x50), original_hand)
                self.assertEqual(cpu.read(PLAYER + 0x995, 1), 2)
                self.install(cpu)
                self.assertEqual(cpu.read(GOBJ + 0x2C), expected)

    def test_native_fighter_creation_registers_display_before_character_initializer(self):
        cpu = self.fixture()
        create_desc = GOBJ + 0x7000
        cpu.write(create_desc + 0x3C, NATIVE_DISPLAY)
        cpu.r[2], cpu.r[22] = GOBJ, create_desc
        registrations = []

        def register(state):
            registrations.append(tuple(state.r[4:8]))
            state.write(state.r[4] + 0x2C, state.r[5])

        cpu.traps[0x80009DF4] = register  # gcAddGObjDisplay registration boundary
        cpu.run(0x800D7F78, stop_at=0x800D7F98)
        self.assertEqual(registrations, [(GOBJ, NATIVE_DISPLAY, 9, 0x80000000)])
        self.assertEqual(cpu.read(GOBJ + 0x2C), NATIVE_DISPLAY)
        self.assertEqual(self.rom.word(0x800D86AC), 0x0C035E7C,
                         "MakeFighter no longer calls ftManagerInitFighter after display registration")
        self.install(cpu)
        self.assertEqual(cpu.read(GOBJ + 0x2C), self.display)

    def test_action_owned_weapon_or_keyboard_draw_ignores_unrelated_motion_flags(self):
        actions = (0xA, 0xB, 0xC, 0xD, 0x10, 0x14, 0x16, 0x18, 0x1A,
                   0x1F, 0x20, 0x25, 0x2E, 0x51, 0x60, 0xC6, 0xC8,
                   0xE0, 0xE6, 0xE7, 0xEB, 0xEE, 0x100, 0xFFFFFFFF)
        for selected in range(len(self.weapon_records)):
            cpu = self.fixture()
            self.install(cpu)
            cpu.write(PLAYER + 0xADC, selected)
            cpu.write(PLAYER + 0x17C, 0xCAFEBABE)
            cpu.write(PLAYER + 0x180, 1)
            cpu.write(PLAYER + 0x184, 0xDEADBEEF)
            cpu.float_at(PLAYER + 0x188, 1000)
            for action in actions:
                with self.subTest(selected=selected, action=hex(action)):
                    cpu.write(PLAYER + 0x24, action)
                    self.draw(cpu)

    def test_throws_entry_and_menu_poses_use_bare_hands_and_restore_selected_weapon(self):
        for selected in range(len(self.weapon_records)):
            cpu=self.fixture();self.install(cpu);cpu.write(PLAYER+0xADC,selected)
            for action in (5,0xE0,0xE1,*range(0xA6,0xAB),*range(0x10000,0x1000F)):
                cpu.write(PLAYER+0x24,action);self.draw(cpu)
                self.assertEqual(cpu.read(PLAYER+0xADC),selected)
                cpu.write(PLAYER+0x24,0xA);self.draw(cpu)

    def test_flash_requires_current_neutral_b_action_and_unexpired_active_shot(self):
        for selected in range(len(self.weapon_records)):
            for action in (0xE4, 0xE5):
                for active, expiry, frame, expected_flash in (
                    (0, 15, 12, False), (1, 0, 12, False),
                    (1, 15, 12, True), (1, 15, 14.75, True),
                    (1, 15, 15, False), (1, 15, 20, False),
                ):
                    with self.subTest(selected=selected, action=action, frame=frame, active=active):
                        cpu = self.fixture()
                        self.install(cpu)
                        cpu.write(PLAYER + 0xADC, selected)
                        cpu.write(PLAYER + 0x24, action)
                        cpu.write(PLAYER + 0x180, active)
                        cpu.float_at(PLAYER + 0x188, expiry)
                        cpu.float_at(GOBJ + 0x78, frame)
                        self.draw(cpu, flash=expected_flash)
                        self.draw(cpu, flash=expected_flash)  # repeated render/hitlag sample

    def test_every_gun_status_draws_its_flash_and_restores_selection_on_exit(self):
        for selected,record in enumerate(self.weapon_records[:-1]):
            for action in record['actions']:
                with self.subTest(weapon=record['name'],action=action):
                    cpu = self.fixture()
                    self.install(cpu)
                    cpu.write(PLAYER+0xADC,selected)
                    cpu.write(PLAYER+0x24,action)
                    cpu.write(PLAYER+0x180,1)
                    cpu.float_at(GOBJ+0x78,record['authored']['firing']['shots'][0])
                    cpu.float_at(PLAYER+0x188,cpu.float_at(GOBJ+0x78)+record['flash_duration'])
                    self.draw(cpu,flash=True)
                    self.draw(cpu,flash=True)
                    cpu.write(PLAYER+0x24,0xA)
                    self.draw(cpu)
                    self.assertEqual(cpu.read(PLAYER+0xADC),selected)

    def test_compiled_action_sizes_cover_only_the_complete_melee_suite(self):
        table = self.rom.block(self.labels["BorisMeleeData.ACTION_SIZE_TABLE"], 256)
        self.assertEqual(list(table), [ACTION_SIZES.get(action, 0) for action in range(256)])
        self.assertEqual(self.melee_data["LEFT_HAND_STRUCT_OFFSET"], 0x910)
        offsets = [self.melee_data[f"{side}_{size}X_DISPLAY"]
                   for side in ("LEFT", "RIGHT") for size in (2, 4)]
        self.assertEqual(len(set(offsets)), 4)
        self.assertTrue(all(0 <= offset < len(self.model) for offset in offsets))

    def test_every_melee_action_owns_both_hands_for_startup_active_and_recovery(self):
        for selected in range(len(self.weapon_records)):
            cpu = self.fixture()
            self.install(cpu)
            cpu.write(PLAYER + 0xADC, selected)
            # Deliberately stale special flags must never request gun, muzzle
            # flash, or empty knife hand during any ordinary A action.
            cpu.write(PLAYER + 0x180, 1)
            cpu.float_at(PLAYER + 0x188, 10000)
            for action, size in ACTION_SIZES.items():
                cpu.write(PLAYER + 0x24, action)
                for frame in (0, 1, 7, 7, 40, 500, 2):
                    with self.subTest(selected=selected, action=hex(action), size=size, frame=frame):
                        cpu.float_at(GOBJ + 0x78, frame)
                        self.draw(cpu)
                        self.assertEqual(cpu.read(PLAYER + 0xADC), selected)

    def test_action_changes_restore_weapon_immediately_without_a_cleanup_tick(self):
        # Damage, grabs, guard, normal landing, death/respawn, Up B, and
        # Tag Team-style reinitialization cannot retain a prior draw's hand.
        exits = (0x25, 0xA6, 0xAB, 0x98, 0x99, 0x1F, 0x20, 0x0, 0x7, 0xA, 0xEB)
        for selected in range(len(self.weapon_records)):
            cpu = self.fixture()
            self.install(cpu)
            cpu.write(PLAYER + 0xADC, selected)
            for melee in (0xBD, 0xBE, 0xCA, 0xD0, 0xD5, 0xDB, 0xDE, 0x5F):
                for exit_action in exits:
                    with self.subTest(selected=selected, melee=hex(melee), exit=hex(exit_action)):
                        cpu.write(PLAYER + 0x24, melee)
                        self.draw(cpu)
                        cpu.write(PLAYER + 0x24, exit_action)
                        self.draw(cpu)
                        self.assertEqual(cpu.read(PLAYER + 0xADC), selected)
            cpu.write(PLAYER + 0x24, 0xD0)
            self.draw(cpu)
            cpu.run(NATIVE_RESET_PARTS, a0=GOBJ)
            self.install(cpu)
            cpu.write(PLAYER + 0x24, 0xA)
            self.draw(cpu)
            self.assertEqual(cpu.read(PLAYER + 0xADC), 0)

    def test_taunt_uses_normal_bare_hands_for_every_weapon_and_timeline_sample(self):
        self.assertEqual(self.taunt_data["RIGHT_HAND_DISPLAY"], self.knife_data["HAND_DISPLAY_OFFSET"])
        self.assertNotIn(self.taunt_data["LEFT_HAND_DISPLAY"],
                         [self.melee_data[f"LEFT_{size}X_DISPLAY"] for size in (2, 4)])
        for selected in range(len(self.weapon_records)):
            for facing in (-1, 1):
                cpu = self.fixture()
                self.install(cpu)
                cpu.write(PLAYER + 0xADC, selected)
                cpu.write(PLAYER + 0x44, facing)
                cpu.write(PLAYER + 0x24, 0xBD)
                cpu.write(PLAYER + 0x180, 1)
                cpu.write(PLAYER + 0x184, 1)
                cpu.float_at(PLAYER + 0x188, 10000)
                frames = (0, 1, *(self.taunt_data[name] for name in
                                 ("FISTS_UP", "VOICE_START", "VOICE_PEAK", "VOICE_END",
                                  "FISTS_DOWN", "TAUNT_DURATION")), 500, 0)
                for frame in frames:
                    with self.subTest(selected=selected, facing=facing, frame=frame):
                        cpu.float_at(GOBJ + 0x78, frame)
                        self.draw(cpu)
                        self.draw(cpu)
                        self.assertEqual(cpu.read(PLAYER + 0xADC), selected)

    def test_knife_release_window_is_replaced_by_melee_and_restored_on_return(self):
        cpu = self.fixture()
        self.install(cpu)
        cpu.write(PLAYER + 0xADC, self.knife_data["WEAPON_ID"])
        # KNIFE_RELEASED reuses neutral-special PREVIOUS_FORM at 0x184.
        for action in (0xE8, 0xE9):
            cpu.write(PLAYER + 0x24, action)
            cpu.write(PLAYER + 0x184, 1)
            self.draw(cpu, bare=True)
            for melee in (0xBE, 0xCA, 0xD1, 0xDB):
                cpu.write(PLAYER + 0x24, melee)
                self.draw(cpu)
            cpu.write(PLAYER + 0x24, action)
            self.draw(cpu, bare=True)
            cpu.write(PLAYER + 0x184, 0)
            self.draw(cpu)

    def test_melee_preserves_both_native_hand_forms_lod_visibility_and_item_state(self):
        cpu = self.fixture(form=2, left_form=1)
        self.install(cpu)
        # Native display owns effects and held items. The wrapper must neither
        # toggle these fields nor destroy native per-hand form selections.
        cpu.write(PLAYER + 0x84C, 0x81888888)
        cpu.write(PLAYER + 0x18C, 0xA5A5A5A5)
        for left in (0, 1, 2, -1):
            cpu.r[5:7] = [10, left & 0xFFFFFFFF]
            cpu.run(NATIVE_SET_PART, a0=GOBJ)
            for right in (0, 1, 2, -1):
                cpu.r[5:7] = [16, right & 0xFFFFFFFF]
                cpu.run(NATIVE_SET_PART, a0=GOBJ)
                for detail in (1, 2):
                    cpu.r[5] = detail
                    cpu.run(NATIVE_DETAIL, a0=GOBJ)
                    for action in (0xBD, 0xBE, 0xCA, 0xD0, 0xDB, 0xA):
                        with self.subTest(left=left, right=right, detail=detail, action=hex(action)):
                            cpu.write(PLAYER + 0x24, action)
                            self.draw(cpu)
                            self.assertEqual(cpu.read(PLAYER + 0x989, 1), left & 0xFF)
                            self.assertEqual(cpu.read(PLAYER + 0x995, 1), right & 0xFF)
        cpu.run(NATIVE_RESET_PARTS, a0=GOBJ)
        self.assertEqual(cpu.read(PLAYER + 0x989, 1), 1)
        self.assertEqual(cpu.read(PLAYER + 0x995, 1), 2)
        self.draw(cpu)

    def test_native_hand_forms_hidden_hand_reset_and_lod_are_restored_after_every_draw(self):
        for selected in range(len(self.weapon_records)):
            for initial_form in range(3):
                cpu = self.fixture(form=initial_form)
                self.install(cpu)
                cpu.write(PLAYER + 0xADC, selected)
                cpu.write(PLAYER + 0x24, 0xA)
                for form in (0, 1, 2, -1):
                    cpu.r[5:7] = [16, form & 0xFFFFFFFF]
                    cpu.run(NATIVE_SET_PART, a0=GOBJ)
                    for detail in (1, 2):
                        cpu.r[5] = detail
                        cpu.run(NATIVE_DETAIL, a0=GOBJ)
                        with self.subTest(selected=selected, form=form, detail=detail):
                            self.draw(cpu)
                            self.assertEqual(cpu.read(PLAYER + 0x995, 1), form & 0xFF)
                cpu.run(NATIVE_RESET_PARTS, a0=GOBJ)
                self.draw(cpu)
                self.assertEqual(cpu.read(PLAYER + 0x995, 1), initial_form)

    def test_forced_native_status_reset_clears_flash_but_keeps_selected_gun_visible(self):
        for selected in range(len(self.weapon_records)):
            for flags in (0, 0x20):
                cpu = self.fixture(form=1)
                self.install(cpu)
                cpu.write(PLAYER + 0xADC, selected)
                cpu.write(PLAYER + 0x24, 0xE4)
                cpu.run(self.label("show_gun_"), a0=GOBJ)
                cpu.run(self.label("muzzle_flash_"), a0=GOBJ)
                self.draw(cpu, flash=True)
                cpu.write(PLAYER + 0xA0C, self.label("cleanup_"))
                cpu.r[16], cpu.r[17] = flags, PLAYER
                cpu.write(STACK + 0x90, GOBJ)
                cpu.run(0x800E7040, stop_at=0x800E7068)
                cpu.run(0x800E74B4, stop_at=0x800E74CC)
                cpu.write(PLAYER + 0x24, 0x25)
                self.assertEqual(cpu.read(PLAYER + 0x188), 0)
                self.assertEqual(cpu.read(PLAYER + 0xA0C), 0)
                self.assertEqual(cpu.read(PLAYER + 0xADC), selected)
                self.draw(cpu)

    def test_switch_jump_native_landing_and_idle_keep_every_gun_selected_and_visible(self):
        for selected in range(len(self.weapon_records)):
            cpu = self.fixture()
            self.install(cpu)
            cpu.write(PLAYER + 0xADC, (selected - 1) % len(self.weapon_records))
            self.status_boundaries(cpu)
            cpu.traps[0x800269C0] = lambda state: None
            cpu.map(self.labels["AirDodge.air_dash_player_port_array"], bytes((1, 1, 1, 1)))
            cpu.run(self.labels["BorisDSP.initial_ground_"], a0=GOBJ)
            cpu.float_at(GOBJ + 0x78, 6)
            cpu.run(self.labels["BorisDSP.main_"], a0=GOBJ)
            self.assertEqual(cpu.read(PLAYER + 0xADC), selected)
            self.draw(cpu)
            cpu.run(NATIVE_RESET_PARTS, a0=GOBJ)
            cpu.run(self.label("cleanup_"), a0=GOBJ)
            cpu.write(PLAYER + 0x24, 0x16)  # ordinary forward jump action
            self.draw(cpu)
            cpu.run(0x800DE368, a0=GOBJ)  # actual native grounded-script reset
            cpu.write(PLAYER + 0x24, 0x1F)
            self.draw(cpu)
            cpu.r[5] = 2
            cpu.run(NATIVE_DETAIL, a0=GOBJ)
            cpu.write(PLAYER + 0x24, 0xA)
            self.draw(cpu)
            self.assertEqual(cpu.read(PLAYER + 0xADC), selected)

    def test_two_fighters_render_and_switch_independently_in_shared_memory(self):
        cpu = self.fixture()
        delta = 0x10000
        # Relocate the fixture's pointer-containing data cluster for a second
        # complete fighter. Model resource and immutable weapon records are shared.
        second = bytearray(cpu.region(GOBJ, 0x8000)[0])
        for offset in range(0, len(second), 4):
            value = struct.unpack_from(">I", second, offset)[0]
            if GOBJ <= value < GOBJ + len(second):
                struct.pack_into(">I", second, offset, value + delta)
        cpu.map(GOBJ + delta, second)
        self.install(cpu)
        self.install(cpu, PLAYER + delta)
        self.status_boundaries(cpu)
        cpu.traps[0x800269C0] = lambda state: None
        count = len(self.weapon_records)
        sequence = [(GOBJ + delta, (0, selected)) for selected in range(1, count)]
        sequence += [(GOBJ, (selected, count - 1)) for selected in range(1, count)]
        sequence += [(GOBJ + delta, (count - 1, 0)), (GOBJ, (0, 0))]
        for gobj, expected in sequence:
            cpu.run(self.labels["BorisDSP.initial_ground_"], a0=gobj)
            cpu.float_at(gobj + 0x78, 6)
            cpu.run(self.labels["BorisDSP.main_"], a0=gobj)
            cpu.run(self.labels["BorisDSP.main_"], a0=gobj)
            self.assertEqual((cpu.read(PLAYER + 0xADC), cpu.read(PLAYER + delta + 0xADC)), expected)
            self.draw(cpu, gobj=GOBJ + delta)
            self.draw(cpu)

    def test_two_fighters_choose_different_hand_sizes_and_exit_independently(self):
        cpu = self.fixture(form=2, left_form=1)
        delta = 0x10000
        second = bytearray(cpu.region(GOBJ, 0x8000)[0])
        for offset in range(0, len(second), 4):
            value = struct.unpack_from(">I", second, offset)[0]
            if GOBJ <= value < GOBJ + len(second):
                struct.pack_into(">I", second, offset, value + delta)
        cpu.map(GOBJ + delta, second)
        self.install(cpu)
        self.install(cpu, PLAYER + delta)
        cpu.write(PLAYER + 0xADC, 1)
        cpu.write(PLAYER + delta + 0xADC, len(self.weapon_records) - 1)
        for first, second in ((0xBE, 0xCA), (0xCA, 0xD1), (0xA, 0xD0),
                              (0xDF, 0x25), (0xD0, 0xDB), (0x1F, 0x20),
                              (0xBD, 0xA), (0xCA, 0xBD), (0xBD, 0xBD), (0xA, 0x25)):
            with self.subTest(first=hex(first), second=hex(second)):
                cpu.write(PLAYER + 0x24, first)
                cpu.write(PLAYER + delta + 0x24, second)
                self.draw(cpu)
                self.draw(cpu, gobj=GOBJ + delta)
                self.draw(cpu)
                self.assertEqual(cpu.read(PLAYER + 0xADC), 1)
                self.assertEqual(cpu.read(PLAYER + delta + 0xADC), len(self.weapon_records) - 1)

    def test_real_native_traversal_emits_only_both_selected_hand_displays_at_both_details(self):
        main = bytes(self.table[self.rom.word(self.own_struct)].extract("data"))
        variants = [entry for entry in self.profile["visuals"]["model_variants"]
                    if entry["joint"] in (6, 12)]
        self.assertEqual(len(variants), 12)
        self.assertTrue(all(main[entry["field"] + 16] == 0 for entry in variants),
                        "Both native hand descriptors must accept direct Gfx displays")
        for size, action in ((1, 0xBD), (2, 0xBE), (4, 0xCA)):
            for left_form in (0, 1, 2, -1):
                for right_form in (0, 1, 2, -1):
                    for detail in (1, 2):
                        with self.subTest(size=size, left=left_form, right=right_form, detail=detail):
                            cpu = self.fixture(detail=detail)
                            self.install(cpu)
                            for engine_id, form in ((10, left_form), (16, right_form)):
                                cpu.r[5:7] = [engine_id, form & 0xFFFFFFFF]
                                cpu.run(NATIVE_SET_PART, a0=GOBJ)
                            cpu.write(PLAYER + 0x24, action)
                            originals = tuple(cpu.read(hand + 0x50) for hand in (LEFT_HAND, HAND))
                            for hand, parts in ((LEFT_HAND, LEFT_PARTS), (HAND, PARTS)):
                                cpu.write(hand + 4, GOBJ)
                                cpu.write(parts + 0xC, 0, 1)
                            gfx = 0x81500000
                            cpu.map(gfx, bytes(0x200))
                            cpu.map(0x800465B0, struct.pack(">I", gfx))
                            cpu.map(0x800D62D0, bytes(12))
                            cpu.map(0x801312F0, bytes((255, 0, 0, 0)))
                            cpu.traps[0x80010D70] = lambda state: state.r.__setitem__(2, 0)
                            cpu.traps[0x80012D90] = lambda state: None

                            def native(state):
                                state.run(0x800F1E60, a0=LEFT_HAND)
                                state.run(0x800F1E60, a0=HAND)

                            cpu.traps[NATIVE_DISPLAY] = native
                            cpu.run(cpu.read(GOBJ + 0x2C), a0=GOBJ)
                            length = cpu.read(0x800465B0) - gfx
                            commands = struct.iter_unpack(">II", bytes(cpu.region(gfx, length)[0][:length]))
                            calls = [operand for opcode, operand in commands if opcode == 0xDE000000]
                            expected = ([MODEL + self.taunt_data[f"{side}_HAND_DISPLAY"]
                                         for side in ("LEFT", "RIGHT")] if action == 0xBD else
                                        [MODEL + self.melee_data[f"{side}_{size}X_DISPLAY"]
                                         for side in ("LEFT", "RIGHT")])
                            self.assertEqual(calls, expected)
                            self.assertEqual(tuple(cpu.read(hand + 0x50) for hand in (LEFT_HAND, HAND)),
                                             originals)
                            self.assertEqual(cpu.r[29], STACK)

    def test_real_native_hand_traversal_emits_selected_gfx_and_restores_original_display(self):
        main = bytes(self.table[self.rom.word(self.own_struct)].extract("data"))
        hand_variants = [entry for entry in self.profile["visuals"]["model_variants"]
                         if entry["joint"] == 12]
        self.assertEqual(len(hand_variants), 6)
        for selected in range(len(self.weapon_records)):
            for flash in (False, True):
                for variant in hand_variants:
                    with self.subTest(selected=selected, flash=flash, variant=variant["variant"],
                                      detail=variant["detail"]):
                        # FTModelPart.flags in the actual compiled resource
                        # chooses direct Gfx versus a two-display descriptor.
                        flags = main[variant["field"] + 16]
                        self.assertEqual(flags, 0)
                        cpu = self.fixture(form=variant["variant"],
                                           detail=1 if variant["detail"] == "high" else 2)
                        self.install(cpu)
                        cpu.write(PLAYER + 0xADC, selected)
                        cpu.write(PLAYER + 0x24, 0xE4 if flash else 0xA)
                        cpu.write(PLAYER + 0x180, int(flash))
                        cpu.float_at(PLAYER + 0x188, 15 if flash else 0)
                        cpu.float_at(GOBJ + 0x78, 12)
                        cpu.write(HAND + 4, GOBJ)  # DObj.parent_gobj
                        cpu.write(PARTS + 0xC, flags, 1)
                        original = cpu.read(HAND + 0x50)
                        gfx = 0x81500000
                        cpu.map(gfx, bytes(0x100))
                        cpu.map(0x800465B0, struct.pack(">I", gfx))  # gSYTaskmanDLHeads[0]
                        cpu.map(0x800D62D0, bytes(12))  # native matrix traversal state
                        cpu.map(0x801312F0, bytes((255, 0, 0, 0)))  # opaque fighter fog state
                        # Matrix construction and material setup are service
                        # boundaries. The whole native DrawDefault hand-node
                        # traversal, direct/descriptor decision, fog commands,
                        # gSPDisplayList emission and return execute from ROM.
                        cpu.traps[0x80010D70] = lambda state: state.r.__setitem__(2, 0)
                        cpu.traps[0x80012D90] = lambda state: None
                        cpu.traps[NATIVE_DISPLAY] = lambda state: state.run(0x800F1E60, a0=HAND)
                        cpu.run(cpu.read(GOBJ + 0x2C), a0=GOBJ)
                        length = cpu.read(0x800465B0) - gfx
                        commands = list(struct.iter_unpack(">II", bytes(cpu.region(gfx, length)[0][:length])))
                        calls = [operand for opcode, operand in commands if opcode == 0xDE000000]
                        expected = MODEL + self.weapon_records[selected]["flash" if flash else "gun"]
                        self.assertEqual(calls, [expected])
                        self.assertNotIn(original, calls)
                        self.assertEqual(cpu.read(HAND + 0x50), original)
                        self.assertEqual(cpu.r[29], STACK)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--symbols", type=Path, required=True)
    parser.add_argument("--native-rom", type=Path, default=ROOT / "smashremix/roms/original.z64")
    CONFIG = parser.parse_args()
    CompiledWeaponVisualTests.__unittest_skip__ = False
    print(f"Compiled-ROM persistent weapon display checks: {CONFIG.rom}")
    print(f"ROM SHA256: {hashlib.sha256(CONFIG.rom.read_bytes()).hexdigest()}")
    unittest.main(argv=[__file__], verbosity=2)
