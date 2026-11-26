"""Captured common native parser, Size, stale and finite jab branches."""
import argparse
import json
import math
from pathlib import Path
import re
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from tests import test_drmundo_recovery_runtime as native
from tests.blitz_mips import signed,word_float
from scripts.drmundo.attack_data import ATTACKS

CONFIG=None
O,FP,HAND,TOP,ATTR,BATTLE=native.O,native.FP,native.HAND,native.TOP,native.ATTR,native.BATTLE
NORMALS={0xBE:'JAB_1',0xBF:'JAB_2',0xC1:'FTILT_HIGH',0xC2:'FTILT_HIGH',0xC3:'FTILT',0xC4:'FTILT_LOW',0xC5:'FTILT_LOW',0xC7:'UTILT',0xC9:'DTILT'}


@unittest.skipUnless(CONFIG,'Requires matching captured --rom and --symbols')
class MundoAttackCompiledTests(unittest.TestCase):
    setUpClass=classmethod(native.MundoRecoveryCompiledTests.setUpClass.__func__)
    fixture=native.MundoRecoveryCompiledTests.fixture
    script=native.MundoRecoveryCompiledTests.script
    record=native.MundoRecoveryCompiledTests.record
    label=native.MundoRecoveryCompiledTests.label

    def events(self,slot):
        pc=self.labels['DrMundoAttacksData.'+slot.lower()];tick=0;result=[]
        for unused in range(24):
            word=self.rom.word(pc);op=word>>26
            if op==0:return result
            if op==1:tick+=word&0x3ffffff;pc+=4
            elif op in (6,22):result.append(dict(op=op,tick=tick,pc=pc,value=word&0x3ffffff));pc+=4
            elif op==3:
                words=[self.rom.word(pc+i*4)for i in range(5)]
                result.append(dict(op=3,tick=tick,pc=pc,id=(word>>23)&7,group=(word>>20)&7,joint=(word>>13)&127,damage=(word>>5)&255,element=word&15,
                    center=tuple(signed(v,16)for v in (words[1]&65535,words[2]>>16,words[2]&65535)),radius=(words[1]>>16)/2,sound=(words[4]>>17)&15,angle=(words[3]>>22)&1023));pc+=20
            else:raise AssertionError('Unexpected owned A opcode '+str(op))
        raise AssertionError('Nonfinite owned A script')

    def begin(self,c,action):
        c.write(FP+0x24,action);c.run(0x800E8518,a0=O);c.write(FP+0x86C,self.script(action));c.float_at(FP+0x868,1.);c.run(0x800E02A8,a0=O)

    def test_actual_all_nine_common_parameters_and_finite_physical_events(self):
        self.assertTrue(self.manifest['own_attacks']);ids={n:int(v,16)for n,v in re.findall(r'constant DRMUNDO_ANIM_([A-Z0-9_]+)\(0x([0-9A-Fa-f]+)\)',(CONFIG.rom.parent/'File.asm').read_text())}
        for action,slot in NORMALS.items():
            address=self.labels['Character.DRMUNDO_param_array']+(self.rom.word(self.record(action))>>22)*12
            self.assertEqual((self.rom.word(address),self.rom.word(address+4),self.rom.word(address+8)),(ids[slot],self.labels['DrMundoAttacksData.'+slot.lower()],1))
        for slot,row in ATTACKS.items():
            events=self.events(slot);hits=[e for e in events if e['op']==3];self.assertEqual([e['tick']for e in events if e['op']==6],[0,row['off']]);self.assertEqual(len(hits),1)
            hit=hits[0];box=self.manifest['attack_geometry'][row['contact']]
            self.assertEqual((hit['tick'],hit['id'],hit['group'],hit['joint'],hit['damage'],hit['element'],hit['center'],hit['radius'],hit['angle'],hit['sound']),
                (row['on'],0,0,box['engine_joint'],row['damage'],0,tuple(box['center']),box['radius'],row['angle'],row['sound']))

    def test_actual_parser_windows_full_facing_and_size_once_without_healing(self):
        for slot,row in ATTACKS.items():
            for facing in (-1,1):
                for factor in (.7,1.,1.3):
                    c=self.fixture();c.write(FP+0x44,facing&0xffffffff);c.write(FP+0x2C,123);c.float_at(self.labels['Size.multiplier_table'],factor);self.begin(c,next(a for a,s in NORMALS.items()if s==slot))
                    for tick in range(1,row['duration']+2):
                        c.run(0x800E02A8,a0=O);self.assertEqual(bool(c.read(FP+0x294)),row['on']<=tick<row['off'],(slot,facing,factor,tick))
                        if row['on']<=tick<row['off']:
                            size_word=0x3F330000 if factor<1 else 0x3FA60000;damage=row['damage']if factor==1 else round(row['damage']*word_float(size_word));box=self.manifest['attack_geometry'][row['contact']]
                            self.assertEqual((c.read(FP+0x2A0),c.read(FP+0x29C)),(damage,box['engine_joint']));self.assertEqual(c.float_at(FP+0x2B8),math.trunc(2*box['radius']*factor)/2)
                    self.assertEqual((c.read(FP+0x2C),c.heals),(123,[]))

    def test_actual_two_jab_combo_branch_and_disabled_third_rapid(self):
        for table,expected in [('jab_3',0x8014F0B4),('rapid_jab',0x8014F65C)]:self.assertEqual(self.rom.word(self.labels['Character.'+table+'.table']+self.own_id*4),expected)
        flags=[e for e in self.events('JAB_1')if e['op']==22 and e['value']];self.assertEqual([(e['tick'],e['value'])for e in flags],[(14,1)]);self.assertFalse(any(e['op']==22 and e['value']for e in self.events('JAB_2')))
        c=self.fixture();self.begin(c,0xBE);c.write(FP+0xB18,1);c.float_at(O+0x78,13.)
        c.run(0x8014E7B0,a0=O);self.assertEqual(c.statuses,[])
        for tick in range(1,15):c.run(0x800E02A8,a0=O)
        self.assertEqual(c.read(FP+0x180),1);c.run(0x8014E7B0,a0=O,stop_at=0x8014EAD8);self.assertEqual(c.pc,0x8014EAD8)
        c=self.fixture();self.begin(c,0xBF);c.write(FP+0x180,1);c.write(FP+0x1B4,0x8000,2);c.write(FP+0x1BE,0x8000,2)
        for entry in (0x8014EFE0,0x8014F4EC):c.run(entry,a0=O);self.assertEqual(c.r[2],0);self.assertEqual(c.statuses,[])

    def test_actual_interruption_reset_removes_contact_and_real_staling_stays_native(self):
        for action,slot in NORMALS.items():
            c=self.fixture();self.begin(c,action)
            for tick in range(1,ATTACKS[slot]['on']+1):c.run(0x800E02A8,a0=O)
            self.assertTrue(c.read(FP+0x294));c.write(FP+0x24,0x34);c.run(0x800E8518,a0=O);self.assertEqual(c.read(FP+0x294),0)
        c=self.fixture();c.write(BATTLE+0x90,1,2);c.write(BATTLE+0x92,8,2);c.r[4:8]=[0,11,1,9];c.run(0x800EA54C);self.assertEqual(c.r[2],9);self.assertNotIn(0x800EA54C,c.traps)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--rom',type=Path,required=True);ap.add_argument('--symbols',type=Path,required=True);CONFIG,rest=ap.parse_known_args();native.CONFIG=CONFIG
    MundoAttackCompiledTests.__unittest_skip__=False;unittest.main(argv=[sys.argv[0],*rest])
