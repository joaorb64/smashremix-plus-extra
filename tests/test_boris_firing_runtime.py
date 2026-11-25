"""Execute weapon-owned action routing, recovery and transitions from the ROM.

Run explicitly with a fresh --rom and matching --symbols. Native animation
loading and projectile construction are separate tested service boundaries;
this suite executes the real firing dispatcher and cleanup as bounded MIPS.
"""
import argparse
from pathlib import Path
import struct
import unittest

import test_boris_nsp_runtime as nsp
from test_boris_nsp_runtime import GOBJ,PLAYER,STACK,float_word
from scripts.boris.firing import slots,declared_schedule
from scripts.humanoid.animation import decode_tracks

CONFIG = None


@unittest.skipUnless(CONFIG,'Requires a fresh Boris ROM and matching symbols')
class CompiledFiringTests(unittest.TestCase):
    label = nsp.CompiledNSPTests.label
    fixture = nsp.CompiledNSPTests.fixture
    status_boundaries = nsp.CompiledNSPTests.status_boundaries

    @classmethod
    def setUpClass(cls):
        nsp.CONFIG = CONFIG
        nsp.CompiledNSPTests.setUpClass.__func__(cls)

    def firing_fixture(self,selected,air=False):
        cpu = self.fixture()
        changes = self.status_boundaries(cpu)
        cpu.write(PLAYER+0xADC,selected)
        cpu.write(PLAYER+0x14C,int(air))
        shots = []
        cpu.traps[self.label('fire_')] = lambda s: shots.append(s.r[5])
        cpu.run(self.label('initial_air_' if air else 'initial_ground_'),a0=GOBJ)
        return cpu,changes,shots

    def test_every_gun_action_uses_its_own_exact_phase_matched_resource(self):
        for record in self.weapon_records[:-1]:
            schedule = declared_schedule(record['authored'])
            pair = []
            for i,(action,slot) in enumerate(zip(record['actions'],slots(record['name']))):
                with self.subTest(weapon=record['name'],slot=slot):
                    address = self.labels['Character.BORIS_action_array']+(action-0xDC)*20
                    words = struct.unpack('>5I',self.rom.block(address,20))
                    self.assertEqual(words[1:],(self.label('main_'),0,
                        0x800D90E0 if i else 0x800D8BB4,
                        self.label('air_collision_' if i else 'ground_collision_')))
                    index = words[0] >> 22
                    self.assertLess(index,self.rom.word(self.own_struct+0x6C))
                    params = self.rom.word(self.own_struct+0x64)+index*12
                    animation,script,flags = struct.unpack('>3I',self.rom.block(params,12))
                    self.assertEqual((script,flags),(self.label('moveset'),1))
                    data = bytes(self.table[animation].extract('data'))
                    self.assertEqual(data,(nsp.PACKAGE/'animations'/f'{slot}.bin').read_bytes())
                    tracks = decode_tracks(data,len(self.profile['joints']))
                    self.assertEqual({t.duration for t in tracks.values()},{schedule['DURATION']})
                    self.assertTrue(all(not t.loop for t in tracks.values()))
                    pair.append(data)
            self.assertEqual(pair[0],pair[1])

    def test_all_guns_preserve_phase_cursor_and_flash_across_both_transitions(self):
        for selected,record in enumerate(self.weapon_records[:-1]):
            schedule = declared_schedule(record['authored'])
            for air in (False,True):
                for frame in (schedule['GUN_SHOW']-.25,schedule['SHOT_1'],
                              schedule['GUN_HIDE']+.5,schedule['DURATION']-1):
                    with self.subTest(weapon=record['name'],air=air,frame=frame):
                        cpu,changes,shots = self.firing_fixture(selected,air)
                        self.assertEqual(changes[0][:3],(record['actions'][int(air)],0,float_word(1)))
                        cpu.float_at(GOBJ+0x78,frame)
                        cpu.run(self.label('main_'),a0=GOBJ)
                        expected = list(shots)
                        cursor = cpu.read(PLAYER+0x17C)
                        # A live unexpired flash must retain its original
                        # expiry on status reset, never restart on landing.
                        cpu.float_at(PLAYER+0x188,frame+1)
                        for entry,index in (('air_transition_',1),('ground_transition_',0)):
                            cpu.run(self.label(entry),a0=GOBJ)
                            self.assertEqual(cpu.read(PLAYER+0x24),record['actions'][index])
                            self.assertEqual(cpu.float_at(GOBJ+0x78),frame)
                            self.assertEqual(cpu.read(PLAYER+0x17C),cursor)
                            self.assertEqual(cpu.float_at(PLAYER+0x188),frame+1)
                            cpu.run(self.label('main_'),a0=GOBJ)
                            self.assertEqual(shots,expected)
                            self.assertEqual(cpu.read(PLAYER+0xADC),selected)
                            self.assertEqual(cpu.r[29],STACK)

    def test_recovery_finishes_at_each_weapon_duration_and_early_eof_cancels(self):
        for selected,record in enumerate(self.weapon_records[:-1]):
            schedule = declared_schedule(record['authored'])
            for air in (False,True):
                with self.subTest(weapon=record['name'],air=air):
                    cpu,_,shots = self.firing_fixture(selected,air)
                    cpu.float_at(GOBJ+0x78,schedule['DURATION']-1)
                    cpu.run(self.label('main_'),a0=GOBJ)
                    self.assertEqual(shots,list(range(record['shot_count'])))
                    self.assertEqual(cpu.read(PLAYER+0x24),record['actions'][int(air)])
                    cpu.float_at(GOBJ+0x78,schedule['DURATION'])
                    cpu.run(self.label('main_'),a0=GOBJ)
                    self.assertEqual(cpu.read(PLAYER+0x24),0xE if air else 0xA)
                    self.assertEqual(cpu.read(PLAYER+0xADC),selected)
                    self.assertEqual([cpu.read(PLAYER+o) for o in (0x17C,0x180,0x184,0x188)],[0]*4)
                    cpu,_,shots = self.firing_fixture(selected,air)
                    cpu.float_at(GOBJ+0x78,0)
                    cpu.run(self.label('main_'),a0=GOBJ)
                    self.assertEqual(shots,[])
                    self.assertEqual(cpu.read(PLAYER+0xA0C),0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom',type=Path,required=True)
    parser.add_argument('--symbols',type=Path,required=True)
    parser.add_argument('--native-rom',type=Path,default=nsp.ROOT/'smashremix/roms/original.z64')
    CONFIG = parser.parse_args()
    CompiledFiringTests.__unittest_skip__ = False
    unittest.main(argv=[__file__],verbosity=2)
