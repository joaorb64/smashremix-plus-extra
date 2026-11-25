"""Check compiled smash windows and real native overlap against grounded Kirby.

Run with a matching --rom and --symbols pair. The ROM's motion parser,
hit-record registration and hurtbox collision execute in the bounded MIPS
runner. Audio allocation and random voice selection are explicit boundaries;
this suite never starts an emulator.
"""
from __future__ import annotations

import argparse
import hashlib
import math
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import test_skellington_runtime as runtime
from scripts.skellington_humanoid.animation import decode_tracks, unpack_pose
from scripts.skellington_humanoid.profile import load_profile, target

CONFIG = None
FOOT = 0x81004000
TOP_PARTS, STRIKE_PARTS = 0x81007000, 0x81007200
HURT, HURT_JOINT, HURT_PARTS = 0x81007400, 0x81007600, 0x81007800


@unittest.skipUnless(CONFIG, 'Requires a freshly built ROM and matching symbols')
class SkellingtonSmashTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Compose the existing fixture instead of inheriting its 27 tests.
        runtime.CONFIG = CONFIG
        runtime.SkellingtonCompiledTests.setUpClass()
        cls.engine = runtime.SkellingtonCompiledTests(
            methodName='test_six_special_dispatches_are_character_owned')
        cls.rom, cls.labels, cls.table = cls.engine.rom, cls.engine.labels, cls.engine.table
        cls.profile = load_profile()
        cls.joint_indices = {joint['name']:joint['index'] for joint in cls.profile['joints']}
        cls.main = bytes(cls.table[cls.rom.word(cls.engine.own_struct)].extract('data'))
        cls.attributes = cls.rom.word(cls.engine.own_struct+0x60)
        cls.own_size = struct.unpack_from('>f', cls.main, cls.attributes)[0]

        # Actual Kirby torso hurtbox and native joint6 bind, not an invented box.
        kirby = bytes(cls.table[0xE5].extract('data'))
        attributes = len(kirby)-0x348
        cls.kirby_size = struct.unpack_from('>f', kirby, attributes)[0]
        cls.hurt_desc = struct.unpack_from('>iii6f', kirby, attributes+0x104+36)
        assert cls.hurt_desc[:3] == (6,2,1)
        common = target(kirby, attributes+0x2D4)
        descriptors = target(kirby, common)
        model = bytes(cls.table[0x148].extract('data'))
        cls.kirby_bind_y = sum(struct.unpack_from('>9f',model,descriptors+i*44+8)[1]
                              for i in range(3))

    def animation(self, action):
        record = self.rom.data[0xA45D8+action*20:0xA45D8+(action+1)*20]
        index = struct.unpack_from('>H',record)[0] >> 6
        resource = self.rom.word(self.rom.word(self.engine.own_struct+0x64)+index*12)
        return decode_tracks(bytes(self.table[resource].extract('data')),26)

    def fixture(self, action, slot, facing):
        cpu = self.engine.fright_fixture(action, facing)
        cpu.map(runtime.ATTR, self.main[self.attributes:self.attributes+0x348])
        cpu.write(runtime.PLAYER+runtime.SCRIPT+4,
                  self.labels[f'SkellingtonMovesData.{slot}_moveset'])
        cpu.write(runtime.PLAYER+0x8E8+28*4, FOOT)
        cpu.write(runtime.PLAYER+0x8E8+16*4, runtime.HAND)
        cpu.map(0x801311A0, bytes(0x20))
        cpu.traps[self.labels['PokemonAnnouncer.toggle_announcer_']] = (
            lambda state:state.r.__setitem__(2,1))
        # Keep selection deterministic; the actual motion opcode still executes.
        for address in (0x80018994,0x80018A30):
            cpu.traps[address] = lambda state:state.r.__setitem__(2,0)
        cpu.traps[0x800269C0] = lambda state:state.r.__setitem__(2,0)
        return cpu

    def tick(self, cpu, frame):
        cpu.float_at(runtime.GOBJ+0x78,frame)
        cpu.run(0x800E02A8,a0=runtime.GOBJ)

    def world(self, tracks, frame, name):
        worlds = []
        for joint in self.profile['joints']:
            pose = unpack_pose(tracks[joint['index']].sample(frame))
            local = runtime.native_matrix(pose[3:6],pose[:3],pose[6:])
            worlds.append(local if joint['parent'] is None else
                          runtime.matrix_product(worlds[joint['parent']],local))
        return worlds[self.joint_indices[name]]

    def collision(self, cpu, tracks, frame, facing, bone, target_x):
        top = runtime.native_matrix(rotation=(0,facing*math.pi/2,0),scale=(self.own_size,)*3)
        joint = FOOT if bone == 'foot.R' else runtime.HAND
        runtime.cache_joint_matrix(cpu,runtime.TOP,TOP_PARTS,top)
        runtime.cache_joint_matrix(cpu,joint,STRIKE_PARTS,
                                  runtime.matrix_product(top,self.world(tracks,frame,bone)))
        cpu.write(HURT+8,HURT_JOINT)
        cpu.write(HURT_JOINT+0x84,HURT_PARTS)
        for offset in (5,6,7):
            cpu.write(HURT_PARTS+offset,1,1)
        for axis in range(3):
            cpu.float_at(HURT+0x14+axis*4,self.hurt_desc[3+axis])
            cpu.float_at(HURT+0x20+axis*4,self.hurt_desc[6+axis]/2)
            cpu.float_at(HURT_PARTS+0x90+axis*4,self.kirby_size)
        inverse = runtime.native_matrix(
            translation=(-target_x/self.kirby_size,-self.kirby_bind_y,0),
            scale=(1/self.kirby_size,)*3)
        for row in range(4):
            for col in range(4):
                cpu.float_at(HURT_PARTS+0x9C+(col*4+row)*4,inverse[row][col])
        hit = runtime.PLAYER+runtime.ATTACKS
        for axis in range(3):
            cpu.write(hit+0x44+axis*4,cpu.read(hit+0x18+axis*4))
        cpu.r[5] = hit+0x44
        cpu.run(0x800EDF24,a0=cpu.read(hit+0x14))
        cpu.write(hit,2)
        cpu.r[5] = HURT
        cpu.run(0x800EFBA4,a0=hit)
        overlapped = bool(cpu.r[2])
        cpu.write(hit,1)
        return overlapped

    def test_down_smash_has_one_continuous_hit_group_until_tick_28(self):
        for facing in (-1,1):
            cpu = self.fixture(0xD0,'DSMASH',facing)
            hit = runtime.PLAYER+runtime.ATTACKS
            for frame in range(31):
                self.tick(cpu,frame)
                self.assertEqual(cpu.read(hit),int(14 <= frame < 28),(facing,frame))
                if 14 <= frame < 28:
                    self.assertEqual((cpu.read(hit+4),cpu.read(hit+8),cpu.read(hit+0xC)),(0,28,15))
                    self.assertEqual(cpu.read(hit+0x14),FOOT)
                    self.assertEqual(cpu.read(hit+0x3C)&0x01800000,0x01800000)
                    if frame > 14:
                        self.assertEqual(cpu.read(hit+0x5C),runtime.VICTIM)
                        self.assertTrue(cpu.read(hit+0x60,1)&0x80)
                if frame == 14:
                    cpu.r[5:8] = [0,runtime.VICTIM,0]
                    cpu.write(cpu.r[29]+0x10,0)
                    cpu.write(cpu.r[29]+0x14,0)
                    cpu.run(0x800E26BC,a0=runtime.PLAYER)

    def test_down_smash_hits_fixed_front_and_rear_kirby_targets_in_both_facings(self):
        tracks = self.animation(0xD0)
        for facing in (-1,1):
            cpu = self.fixture(0xD0,'DSMASH',facing)
            contacts = {'front':[],'rear':[]}
            for frame in range(28):
                self.tick(cpu,frame)
                for side,window in (('front',range(14,18)),('rear',range(22,26))):
                    if frame in window:
                        x = facing*(230 if side == 'front' else -230)
                        if self.collision(cpu,tracks,frame,facing,'foot.R',x):
                            contacts[side].append(frame)
            self.assertTrue(contacts['front'],(facing,'front',contacts))
            self.assertTrue(contacts['rear'],(facing,'rear',contacts))

    def test_uppercut_picks_up_grounded_kirby_before_reaching_overhead(self):
        tracks = self.animation(0xCF)
        low = self.world(tracks,13,'hand.R')[1][3]/333.3333333333333
        high = self.world(tracks,17,'hand.R')[1][3]/333.3333333333333
        self.assertLess(low,1.2)
        self.assertGreater(high,1.7)
        self.assertGreater(high-low,.55)
        for facing in (-1,1):
            cpu = self.fixture(0xCF,'USMASH',facing)
            contacts = []
            for frame in range(16):
                self.tick(cpu,frame)
                if frame >= 13:
                    self.assertEqual(cpu.read(runtime.PLAYER+runtime.ATTACKS+8),16)
                    if self.collision(cpu,tracks,frame,facing,'hand.R',facing*170):
                        contacts.append(frame)
            self.assertTrue(contacts,(facing,low,high))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom',type=Path,required=True)
    parser.add_argument('--symbols',type=Path,required=True)
    CONFIG = parser.parse_args()
    SkellingtonSmashTests.__unittest_skip__ = False
    print('ROM SHA256: '+hashlib.sha256(CONFIG.rom.read_bytes()).hexdigest())
    unittest.main(argv=[__file__],verbosity=2)
