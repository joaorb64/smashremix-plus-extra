"""Check the compiled back throw's shared motion, native release and attachment.

Run explicitly with matching --rom and --symbols after a scoped build. These
bounded offline checks do not run an emulator or establish live presentation.
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path
import re
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from skellington_mips import CompiledRom, Mips, float_word, word_float
from test_skellington_humanoid_runtime import symbols
from SSB import N64, SSBtbl

CONFIG = None
GOBJ, PLAYER, HAND = 0x81000000, 0x81001000, 0x81003200
TOP, ATTR, VICTIM = 0x81003400, 0x81003800, 0x81006000


@unittest.skipUnless(CONFIG, 'Requires a freshly built ROM and matching symbols')
class SkellingtonBackThrowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom = CompiledRom(CONFIG.rom)
        cls.labels = symbols(CONFIG.symbols)
        cls.own = cls.labels['Character.SKELLINGTON_character_struct']
        cls.own_id = cls.rom.fighter_id(cls.own)
        captured=CONFIG.rom.parent/'inputs/model_data.asm'
        source = (captured if captured.is_file()else ROOT/'extra_characters/Skellington/model_data.asm').read_text()
        cls.hand_offset = int(re.search(r'constant HAND_STRUCT_OFFSET\((0x[0-9A-Fa-f]+|\d+)\)', source)[1], 0)

    def fixture(self, action, facing=1):
        cpu = Mips(self.rom)
        cpu.map(GOBJ, bytes(0x10000))
        cpu.write(GOBJ+0x84, PLAYER)
        cpu.write(GOBJ+0x74, TOP)
        cpu.write(PLAYER+4, GOBJ)
        cpu.write(PLAYER+8, self.own_id)
        cpu.write(PLAYER+0x24, action)
        cpu.write(PLAYER+0x44, facing)
        cpu.write(PLAYER+0x9C8, ATTR)
        cpu.write(PLAYER+self.hand_offset, HAND)
        cpu.float_at(GOBJ+0x78, 12)
        return cpu

    def parameters(self, action):
        record = self.rom.data[0xA45D8+action*20:0xA45D8+(action+1)*20]
        index = struct.unpack_from('>H', record)[0] >> 6
        callbacks = struct.unpack_from('>4I', record, 4)
        parameters = struct.unpack('>3I', self.rom.block(self.rom.word(self.own+0x64)+index*12, 12))
        return parameters, callbacks

    def test_back_throw_reuses_forward_motion_with_native_callbacks(self):
        forward, forward_callbacks = self.parameters(0xA9)
        backward, backward_callbacks = self.parameters(0xAA)
        self.assertEqual(backward[0], forward[0])
        self.assertEqual((forward[2], backward[2]), (1, 1))
        self.assertEqual(backward[1], self.labels['SkellingtonMovesData.THROW_B_moveset'])
        self.assertEqual(forward_callbacks, (0x8014A0C0, 0, 0x800D8CCC, 0x80149B78))
        self.assertEqual(backward_callbacks, forward_callbacks)

    def test_back_throw_shares_damage_and_releases_backward_at_the_same_tick(self):
        forward = self.labels['SkellingtonMovesData.THROW_F_moveset']
        backward = self.labels['SkellingtonMovesData.THROW_B_moveset']
        f = struct.unpack('>5I', self.rom.block(forward, 20))
        b = struct.unpack('>5I', self.rom.block(backward, 20))
        self.assertEqual(f, (0x30000000, f[1], 0x0400001A, 0x5C000001, 0))
        self.assertEqual(b, (0x30000000, f[1], f[2], 0x5C000002, 0))
        self.assertEqual(struct.unpack('>7I', self.rom.block(f[1], 28)), (0x34, 10, 45, 70, 0, 55, 0))

    def test_captured_victim_pose_table_matches_for_forward_and_back(self):
        table = SSBtbl.fromROM(N64(self.rom.data))
        main = bytes(table[self.rom.word(self.own)].extract('data'))
        attributes = self.rom.word(self.own+0x60)
        pointer = struct.unpack_from('>I', main, attributes+0x338)[0]
        start = (pointer&0xFFFF)*4
        for native_kind in range(12):
            f1, f2, b1, b2 = struct.unpack_from('>4i', main, start+native_kind*16)
            self.assertEqual((f1, f2), (b1, b2), native_kind)

    def test_real_native_update_releases_once_in_both_directions_and_facings(self):
        for action, flag, direction, script_id in ((0xA9, 1, -1, 0), (0xAA, 2, 1, 1)):
            for facing in (-1, 1):
                with self.subTest(action=action, facing=facing):
                    cpu = self.fixture(action, facing)
                    cpu.write(PLAYER+0x840, VICTIM)
                    cpu.write(PLAYER+0x184, flag)
                    releases = []
                    cpu.traps[0x8014AB64] = lambda state: self.assertEqual(state.r[4], VICTIM)
                    cpu.traps[0x8014AFD0] = lambda state: releases.append(tuple(state.r[4:8]))
                    cpu.run(0x8014A0C0, a0=GOBJ)
                    self.assertEqual(releases, [(VICTIM, (facing*direction)&0xFFFFFFFF, script_id, 1)])
                    self.assertEqual(cpu.read(PLAYER+0x840), 0)
                    self.assertEqual(cpu.read(PLAYER+0x184), 0)
                    self.assertEqual(cpu.read(PLAYER+0x44), facing&0xFFFFFFFF)
                    cpu.run(0x8014A0C0, a0=GOBJ)
                    self.assertEqual(len(releases), 1)

    def test_real_native_victim_velocity_matches_selected_throw_in_both_facings(self):
        victim_player, victim_attr, match_info = 0x81007000, 0x81008000, 0x81009000
        knockback = 40.
        for action, slot, direction in ((0xA9, 'F', 1), (0xAA, 'B', -1)):
            script = self.labels[f'SkellingtonMovesData.THROW_{slot}_moveset']
            hit_data = self.rom.word(script+4)
            flag = self.rom.word(script+12) & 0x03FFFFFF
            angle = self.rom.word(hit_data+8)
            expected_x = math.cos(math.radians(angle))*knockback
            expected_y = math.sin(math.radians(angle))*knockback
            for facing in (-1, 1):
                with self.subTest(action=action, facing=facing):
                    cpu = self.fixture(action, facing)
                    cpu.write(PLAYER+0x840, VICTIM)
                    cpu.write(PLAYER+0x848, hit_data)
                    cpu.write(PLAYER+0x184, flag)
                    cpu.write(VICTIM+0x84, victim_player)
                    cpu.write(victim_player+0x844, GOBJ)
                    cpu.write(victim_player+0x9C8, victim_attr)
                    cpu.write(victim_player+0x5B8, 1)  # Normal hit status.
                    cpu.float_at(victim_attr+0x68, 100.)
                    cpu.write(PLAYER+0x12, 9, 1)
                    cpu.write(victim_player+0x12, 9, 1)
                    cpu.write(victim_player+0xD, 1, 1)
                    # Explicit normal-match settings for the compiled native hooks.
                    cpu.map(0x8018CF80, bytes(4))  # Native thrown script ID.
                    cpu.map(0x800A50E8, match_info.to_bytes(4, 'big'))
                    cpu.map(self.labels['Toggles.entry_rage']+4, bytes(4))
                    cpu.map(self.labels['Toggles.entry_announcer_mode']+4, (2).to_bytes(4, 'big'))
                    cpu.map(self.labels['Knockback.state_table'], bytes(16))
                    cpu.map(self.labels['Size.multiplier_table'], struct.pack('>4f', 1., 1., 1., 1.))

                    # Isolate positioning, stale damage, magnitude and math services;
                    # execute the release and damage-direction instructions unchanged.
                    cpu.traps[0x8014AB64] = lambda state: self.assertEqual(state.r[4], VICTIM)
                    cpu.traps[0x8014ADB0] = lambda state: None
                    cpu.traps[0x800DEEC8] = lambda state: state.write(state.r[4]+0x14C, 1)
                    cpu.traps[0x800E9D78] = lambda state: state.f.__setitem__(0, float_word(knockback))
                    cpu.traps[0x800EA54C] = lambda state: state.r.__setitem__(2, state.r[5])
                    cpu.traps[0x800E8AAC] = lambda state: state.r.__setitem__(2, 1)
                    cpu.traps[0x80035CD0] = lambda state: state.f.__setitem__(0, float_word(math.cos(word_float(state.f[12]))))
                    cpu.traps[0x800303F0] = lambda state: state.f.__setitem__(0, float_word(math.sin(word_float(state.f[12]))))
                    # Native 0x8014AFD0 calls 0x80140EE4. Stop at the air-path
                    # join after X (+0x54) and Y (+0x58) have actually been stored.
                    cpu.run(0x8014A0C0, a0=GOBJ, stop_at=0x80141214)
                    velocity_x = cpu.float_at(victim_player+0x54)
                    velocity_y = cpu.float_at(victim_player+0x58)
                    self.assertGreater(velocity_x*facing*direction, 0.)
                    self.assertGreater(velocity_y, 0.)
                    self.assertAlmostEqual(velocity_x, expected_x*facing*direction, places=4)
                    self.assertAlmostEqual(velocity_y, expected_y, places=4)

    def test_wrapping_hand_attachment_is_local_to_own_forward_and_back_throws(self):
        for owner, action in ((self.own_id, 0xA9), (self.own_id, 0xAA),
                              (self.own_id, 0xA7), (7, 0xA9), (7, 0xAA)):
            with self.subTest(owner=owner, action=action):
                cpu = self.fixture(action)
                cpu.write(PLAYER+8, owner)
                cpu.write(VICTIM+0x84, VICTIM+0x200)
                cpu.write(VICTIM+0x74, VICTIM+0x400)
                cpu.write(VICTIM+0x200+0x844, GOBJ)
                cpu.write(VICTIM+0x400+0x10, VICTIM+0x500)
                cpu.write(ATTR+0x334, 29)
                cpu.write(PLAYER+0x8E8+29*4, TOP+0x100)
                cpu.run(0x8014A5F0, a0=VICTIM, stop_at=0x800C9A38)
                expected = HAND if owner == self.own_id and action in (0xA9, 0xAA) else TOP+0x100
                self.assertEqual(cpu.r[5], expected)
                self.assertEqual(cpu.read(PLAYER+0x8E8+29*4), TOP+0x100)
                self.assertEqual(cpu.read(ATTR+0x334), 29)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom', type=Path, required=True)
    parser.add_argument('--symbols', type=Path, required=True)
    CONFIG = parser.parse_args()
    SkellingtonBackThrowTests.__unittest_skip__ = False
    unittest.main(argv=[__file__], verbosity=2)
