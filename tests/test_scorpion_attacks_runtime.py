"""Captured original Scorpion A routes/parser/input/real limb coverage.

Uses actual native event processing, Size and joint transforms. Resource/status
loading, sound IO and native stat sound selection are explicit boundaries.
The preview solver is not used. Existing38 special/lifecycle tests stay separate.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys
import unittest
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import test_scorpion_special_runtime as special
from scripts.scorpion.attack_data import ATTACKS
from scripts.scorpion.audit_specials import matrix,worlds,transform,joint_cloud
from scripts.blitz_humanoid.animation import decode_tracks

CONFIG=None
O,FP,TOP=special.O,special.FP,special.TOP
PARTS=0x8100D000
ACTIONS={0xBE:'JAB_1',0xBF:'JAB_2',0xC1:'FTILT_HIGH',0xC2:'FTILT_HIGH',0xC3:'FTILT',0xC4:'FTILT_LOW',0xC5:'FTILT_LOW',0xC7:'UTILT',0xC9:'DTILT'}


@unittest.skipUnless(CONFIG,'Requires a captured15-clip Scorpion A ROM/input set')
class ScorpionAttackRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        special.CONFIG=CONFIG;special.ScorpionSpecialRuntimeTests.setUpClass.__func__(cls)
        if not cls.manifest.get('own_mk_normals'):raise ValueError('Requires the actual installed original A group')
        cls.attack=json.loads((cls.package/'attack-source.json').read_text());cls.boxes=cls.attack['packed_attack_audit']['physical_bounds']
        cls.files={name:int(value,16) for name,value in re.findall(r'constant\s+(SCORPION_ANIM_\w+)\((?:0x)?([0-9A-Fa-f]+)\)',(cls.capture/'File.asm').read_text())}
        cls.model=bytes(cls.table[cls.rom.word(cls.struct+0xC)].extract('data'))

    def label(self,name,scope='ScorpionAttacks'):return special.ScorpionSpecialRuntimeTests.label(self,name,scope)

    def fixture(self,action=0xBE,*,facing=1,size=1.):
        c=special.ScorpionSpecialRuntimeTests.fixture(self,action,facing=facing,size=size)
        for name,length in (('hitbox_direction_.apply_direction_.hitbox_dir_table',80),('set_hitbox_fgm_.apply_fgm_.hitbox_fgm_table',48),
            ('set_hitbox_hitlag_mul.player_table',48),('set_hitbox_di_mul.player_table',48)):
            address=self.labels['Command.'+name];c.map(address,self.rom.block(address,length))
        c.traps[0x800269C0]=lambda cpu:None
        c.traps[0x800EA54C]=lambda cpu:cpu.r.__setitem__(2,cpu.r[5])
        toggle=self.labels.get('PokemonAnnouncer.toggle_announcer_')
        if toggle:c.traps[toggle]=lambda cpu:cpu.r.__setitem__(2,1)
        return c

    def script(self,c,slot):
        c.float_at(FP+0x868,1);c.write(FP+0x86C,self.label(slot.lower(),'ScorpionAttacksData'))

    def actor_size(self,c,size):return special.ScorpionSpecialRuntimeTests.actor_size(self,c,size)

    def test_all_nine_common_routes_and_defensive_inactive_states_are_owned(self):
        params=self.labels['Character.SCORPION_param_array']
        for action,slot in ACTIONS.items():
            index=self.rom.word(0x80128DD8+action*20)>>22;parameter=params+index*12
            self.assertEqual(self.rom.word(parameter),self.files['SCORPION_ANIM_'+slot]);self.assertEqual(self.rom.word(parameter+4),self.label(slot.lower(),'ScorpionAttacksData'))
        for action in range(0xDC,0xE0):
            entry=self.labels['Character.SCORPION_action_array']+(action-0xDC)*20;index=self.rom.word(entry)>>22
            self.assertEqual(self.rom.word(params+index*12),self.files['SCORPION_ANIM_JAB_2'])
            self.assertEqual(self.rom.word(params+index*12+4),self.label('inactive','ScorpionAttacksData'))
            self.assertEqual([self.rom.word(entry+i) for i in (4,8,12,16)],[self.label('inactive_main_'),0,0x800D8C14,0x800DDF44])

    def test_real_parser_windows_joint_damage_and_every_visible_fist_boot_vertex(self):
        for slot,row in ATTACKS.items():
            action=next(a for a,s in ACTIONS.items() if s==slot);box=self.boxes[row['limb']];joint=box['joint_index'];points=joint_cloud(self.model,self.profile,joint)
            tracks=decode_tracks((self.package/'animations'/f'{slot}.bin').read_bytes(),26)
            for facing in (-1,1):
                for size in (.5,1.,2.):
                    with self.subTest(slot=slot,facing=facing,size=size):
                        c=self.fixture(action,facing=facing,size=size);actual=self.actor_size(c,size);self.script(c,slot)
                        for frame in range(row['duration']+1):
                            c.float_at(O+0x78,frame);c.run(0x800E02A8,a0=O);hit=FP+0x294;active=row['on']<=frame<row['off']
                            self.assertEqual(bool(c.read(hit)),active)
                            self.assertTrue(all(c.read(FP+0x294+i*0xC4)==0 for i in range(1,4)))
                            if active:
                                dobj=c.read(FP+0x8E8+box['engine_joint']*4);self.assertEqual(c.read(hit+0x14),dobj)
                                self.assertEqual(c.float_at(hit+0x24),box['radius_native']*size)
                                if size==1:self.assertEqual(c.read(hit+0xC),row['damage'])
                                w=matrix((0,facing*math.pi/2,0,700,300,20,*actual))@worlds(tracks,frame,self.profile)[joint]
                                c.write(dobj+4,O);c.write(dobj+0x84,PARTS);c.write(PARTS+5,1,1)
                                for r in range(4):
                                    for column in range(4):c.float_at(PARTS+0x50+(column*4+r)*4,float(w[r,column]))
                                for axis in range(3):c.write(hit+0x44+axis*4,c.read(hit+0x18+axis*4))
                                c.r[5]=hit+0x44;c.run(0x800EDF24,a0=dobj);center=np.array([c.float_at(hit+0x44+i*4) for i in range(3)])
                                self.assertLessEqual(float(np.linalg.norm(transform(points,w)-center,axis=1).max()),c.float_at(hit+0x24))

    def test_actual_native_first_jab_buffers_then_routes_second_after_saved_stance(self):
        c=self.fixture();self.script(c,'JAB_1');c.write(FP+0xB18,1)
        for frame in range(12):c.float_at(O+0x78,frame);c.run(0x800E02A8,a0=O)
        self.assertEqual(c.read(FP+0x180),0)
        changes=special.ScorpionSpecialRuntimeTests.status_services(self,c)
        c.run(0x8014E7B0,a0=O);self.assertEqual(changes,[])
        c.float_at(O+0x78,12);c.run(0x800E02A8,a0=O);self.assertEqual(c.read(FP+0x180),1)
        c.run(0x8014E7B0,a0=O,stop_at=0x8014EAD8);self.assertEqual(c.pc,0x8014EAD8)

    def test_native_third_and_rapid_input_paths_stay_disabled_even_when_mashing(self):
        self.assertEqual(self.rom.word(self.labels['Character.jab_3.table']+self.own_id*4),0x8014F0B4)
        self.assertEqual(self.rom.word(self.labels['Character.rapid_jab.table']+self.own_id*4),0x8014F65C)
        c=self.fixture(0xBF);c.write(FP+0x180,1);c.write(FP+0x1B4,0x8000,2);c.write(FP+0x1BE,0x8000,2)
        changes=special.ScorpionSpecialRuntimeTests.status_services(self,c)
        for entry in (0x8014EFE0,0x8014F4EC):c.run(entry,a0=O);self.assertEqual(c.r[2],0);self.assertEqual(changes,[])
        self.script(c,'JAB_2')
        for frame in range(27):c.float_at(O+0x78,frame);c.run(0x800E02A8,a0=O);self.assertEqual(c.read(FP+0x180),0)

    def test_disabled_donor_fallback_is_finite_and_late_or_foreign_callback_is_inert(self):
        for action in range(0xDC,0xE0):
            c=self.fixture(action);ends=[];c.traps[0x800DEE54]=lambda cpu:ends.append(cpu.read(FP+0x24))
            c.float_at(FP+0x868,1);c.write(FP+0x86C,self.label('inactive','ScorpionAttacksData'));c.run(0x800E02A8,a0=O)
            self.assertTrue(all(c.read(FP+0x294+i*0xC4)==0 for i in range(4)))
            c.run(self.label('inactive_main_'),a0=O);self.assertEqual(ends,[action])
            for mode in ('foreign','new_hurt'):
                if mode=='foreign':c.write(FP+8,self.own_id+1)
                else:c.write(FP+8,self.own_id);c.write(FP+0x24,0x28)
                before=bytes(c.read(FP+i,1) for i in range(0xC00));c.run(self.label('inactive_main_'),a0=O)
                self.assertEqual(before,bytes(c.read(FP+i,1) for i in range(0xC00)));self.assertEqual(ends,[action])

    def test_optional_native_charge_logic_does_not_freeze_jabs_or_tilts(self):
        for action in ACTIONS:
            c=self.fixture(action);charge=self.labels['ChargeSmashAttacks.charged_smash_fighter_array'];c.map(charge,self.rom.block(charge,32))
            toggle=self.labels['Toggles.entry_charged_smashes'];c.map(toggle,self.rom.block(toggle,8));c.write(toggle+4,1)
            before=bytes(c.read(charge+i,1) for i in range(32));c.write(FP+0x1BC,0x8000,2);c.float_at(TOP+0x78,1.)
            c.run(self.labels['ChargeSmashAttacks.smash_attack_logic'],a0=O)
            self.assertEqual(before,bytes(c.read(charge+i,1) for i in range(32)));self.assertEqual(c.float_at(TOP+0x78),1.)

    def test_native_interruption_clears_all_attacks_and_old_special_callbacks_stay_inert(self):
        for slot,row in ATTACKS.items():
            c=self.fixture(next(a for a,s in ACTIONS.items() if s==slot));self.script(c,slot)
            for frame in range(row['on']+1):c.float_at(O+0x78,frame);c.run(0x800E02A8,a0=O)
            self.assertNotEqual(c.read(FP+0x294),0)
            # The status loader is a declared boundary; the real native reset
            # and its Remix hitbox-side-table hooks still execute here.
            special.ScorpionSpecialRuntimeTests.status_services(self,c)
            c.r[5]=0x28;c.r[6]=0;c.r[7]=special.float_word(1.);c.write(c.r[29]+0x10,0);c.run(0x800E6F24,a0=O)
            c.run(0x800E8518,a0=O);self.assertEqual(c.read(FP+0x24),0x28)
            self.assertTrue(all(c.read(FP+0x294+i*0xC4)==0 for i in range(4)))
            before=bytes(c.read(FP+i,1) for i in range(0xC00))
            for scope,name in (('ScorpionSpear','main_'),('ScorpionSpecial','usp_main_'),('ScorpionSpecial','dsp_main_'),('ScorpionAttacks','inactive_main_')):
                c.run(self.label(name,scope),a0=O);self.assertEqual(before,bytes(c.read(FP+i,1) for i in range(0xC00)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);CONFIG=p.parse_args();ScorpionAttackRuntimeTests.__unittest_skip__=False
    result=unittest.main(argv=[__file__],verbosity=2,exit=False).result
    report=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),successful=result.wasSuccessful(),fixture_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (CONFIG.capture/'attack-runtime-summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report));raise SystemExit(0 if result.wasSuccessful() and not result.skipped else 1)
