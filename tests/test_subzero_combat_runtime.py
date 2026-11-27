"""Captured physical combat, optional charge and actual landing HIT guard.

Native parser/Size/stale/charge/common updates/landing/SetGround/HIT reset run.
Resource loading, terrain query, animation clock and AV IO are boundaries.
"""
import math
from pathlib import Path
import re
import unittest
from tests import test_subzero_attacks_runtime as attacks
from tests import test_subzero_special_runtime as special
from tests import test_subzero_ice as ice
from tests.blitz_mips import signed,word_float,float_word
from scripts.subzero.combat_data import COMBAT,AERIALS

O,FP,TOP=special.O,special.FP,special.TOP
SCRIPT,DATA=special.SCRIPT,0x81010000
ACTIONS={0xCA:'FSMASH_HIGH',0xCB:'FSMASH_HIGH',0xCC:'FSMASH',0xCD:'FSMASH_LOW',0xCE:'FSMASH_LOW',0xCF:'USMASH',0xD0:'DSMASH',
    **dict(zip(range(0xD1,0xD6),AERIALS)),**dict(zip(range(0xD6,0xDB),('LANDING_'+s for s in AERIALS)))}


@unittest.skipUnless(ice.ROM and ice.SYMBOLS,'Set matching SUBZERO_ICE_ROM and SUBZERO_ICE_SYMBOLS')
class SubZeroCombatCompiledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        special.SubZeroSpecialCompiledTests.setUpClass.__func__(cls)
        if not cls.manifest.get('own_combat'):raise unittest.SkipTest('Historical capture predates combat group')
    fixture=special.SubZeroSpecialCompiledTests.fixture
    script=special.SubZeroSpecialCompiledTests.script
    record=special.SubZeroSpecialCompiledTests.record
    label=special.SubZeroSpecialCompiledTests.label
    begin=attacks.SubZeroAttackCompiledTests.begin

    def events(self,slot):
        pc=self.labels['SubZeroCombatData.'+slot.lower()];tick=0;events=[]
        for unused in range(48):
            word=self.rom.word(pc);op=word>>26
            if not op:return events
            if op==1:tick+=word&0x3ffffff;pc+=4
            elif op in (6,22):events.append(dict(op=op,tick=tick,pc=pc,value=word&0x3ffffff));pc+=4
            elif op==3:
                words=[self.rom.word(pc+i*4)for i in range(5)];events.append(dict(op=3,tick=tick,pc=pc,id=(word>>23)&7,group=(word>>20)&7,joint=(word>>13)&127,damage=(word>>5)&255,element=word&15,
                    center=tuple(signed(v,16)for v in (words[1]&65535,words[2]>>16,words[2]&65535)),radius=(words[1]>>16)/2,angle=(words[3]>>22)&1023,sound=(words[4]>>17)&15));pc+=20
            else:raise AssertionError('Unexpected combat opcode '+str(op))
        raise AssertionError('Nonfinite combat moveset')

    def charge_services(self,c,enabled=0):
        address=self.labels['ChargeSmashAttacks.charged_smash_fighter_array'];c.map(address,bytes(32));c.write(self.labels['Toggles.entry_charged_smashes']+4,enabled)
        c.traps[0x8000BB04]=lambda cpu:cpu.write(TOP+0x78,cpu.r[5]) # animation clock service only
        c.traps[0x800269C0]=lambda cpu:None;c.traps[0x800FF278]=lambda cpu:None # charge audio/dust IO
        return address

    def test_seventeen_common_parameters_and_finite_physical_contact_events(self):
        ids={n:int(v,16)for n,v in re.findall(r'constant SUBZERO_ANIM_([A-Z0-9_]+)\(0x([0-9A-Fa-f]+)\)',(Path(ice.ROM).parent/'File.asm').read_text())}
        for action,slot in ACTIONS.items():
            address=self.labels['Character.SUBZERO_param_array']+(self.rom.word(self.record(action))>>22)*12
            self.assertEqual((self.rom.word(address),self.rom.word(address+4),self.rom.word(address+8)),(ids[slot],self.labels['SubZeroCombatData.'+slot.lower()],1))
        for slot,row in COMBAT.items():
            events=self.events(slot);self.assertEqual([e['tick']for e in events if e['op']==6],[0,*[off for on,off in row['windows']]])
            hits=[e for e in events if e['op']==3];expected=[]
            for window,(on,off)in enumerate(row['windows']):
                limbs=(row['limbs'][window],)if slot=='DSMASH'else row['limbs']
                for index,limb in enumerate(limbs):
                    box=self.manifest['combat_geometry'][limb];expected.append((on,index,0,box['engine_joint'],row['damage'],0,tuple(box['center']),box['radius'],row['angle'],0 if limb.startswith('hand')else 1))
            self.assertEqual([(h['tick'],h['id'],h['group'],h['joint'],h['damage'],h['element'],h['center'],h['radius'],h['angle'],h['sound'])for h in hits],expected)

    def test_actual_parser_windows_groups_both_facings_size_once_and_no_ice(self):
        for slot,row in COMBAT.items():
            for facing in (-1,1):
                for factor in (.7,1.,1.3):
                    c=self.fixture();self.charge_services(c);c.write(FP+0x44,facing&0xffffffff);c.float_at(self.labels['Size.multiplier_table'],factor);self.begin(c,next(a for a,s in ACTIONS.items()if s==slot))
                    for tick in range(1,row['duration']+1):
                        c.run(0x800E02A8,a0=O);active=next((n for n,(on,off)in enumerate(row['windows'])if on<=tick<off),None);limbs=()if active is None else(row['limbs'][active],)if slot=='DSMASH'else row['limbs']
                        for index in range(4):
                            col=FP+0x294+index*0xC4;self.assertEqual(bool(c.read(col)),index<len(limbs),(slot,tick,facing,factor,index))
                            if index<len(limbs):
                                box=self.manifest['combat_geometry'][limbs[index]];damage=row['damage']if factor==1 else round(row['damage']*word_float(0x3F330000 if factor<1 else 0x3FA60000))
                                self.assertEqual((c.read(col+4),c.read(col+8),c.read(col+12),c.read(col+16)),(0,box['engine_joint'],damage,0));self.assertEqual(c.float_at(col+0x24),math.trunc(2*box['radius']*factor)/2)
                    self.assertFalse(any(c.read(self.labels['Freeze.entries']+i,1)for i in range(8*0x3C)))

    def test_actual_optional_charge_freezes_gather_releases_finitely_and_scales_once(self):
        ptr=self.rom.word(self.labels['ChargeSmashAttacks.frame_table']+self.own_id*4);self.assertEqual(self.rom.block(ptr,4),bytes((9,7,8,0)))
        for action,frame,slot in ((0xCC,9,'FSMASH'),(0xCF,7,'USMASH'),(0xD0,8,'DSMASH')):
            c=self.fixture();charge=self.charge_services(c,1);c.write(FP+0x24,action);c.write(FP+0x1BC,0x8000,2);c.write(FP+0x78,TOP+0x1C);c.float_at(TOP+0x78,1.)
            for tick in range(60):
                c.write(FP+0x1C,frame-1+tick);c.run(self.labels['ChargeSmashAttacks.smash_attack_logic'],a0=O);self.assertEqual(c.read(charge),tick+1);self.assertEqual(c.float_at(TOP+0x78),1. if tick==59 else 0.)
            self.assertEqual(c.read(charge+4),0);c.float_at(self.labels['Size.multiplier_table'],1.3);hit=next(e for e in self.events(slot)if e['op']==3);c.write(SCRIPT+4,hit['pc']);c.r[4:8]=[O,FP,SCRIPT,3];c.run(0x800DF0F0)
            self.assertEqual(c.read(FP+0x2A0),round(round(COMBAT[slot]['damage']*1.4)*word_float(0x3FA60000)))

    def landing_status_boundary(self,c):
        for address,word in ((0x800E6F9C,0xAE2B0024),(0x800E6FB0,0x8FB000A0),(0x800E6FB4,0x320E0001),(0x800E6FC0,0x8E2F018C),(0x800E6FC4,0x000FC7C2),(0x800E6FD0,0x0C03A146),(0x800E6FD4,0x8FA40090)):self.assertEqual(self.rom.word(address),word)
        def status(cpu):
            actor,action,frame=cpu.r[4:7];fp=cpu.read(actor+0x84);saved=cpu.r.copy(),cpu.f.copy(),cpu.hi,cpu.lo,cpu.condition,cpu.pc
            cpu.write(fp+0x24,action);flags=cpu.read(cpu.r[29]+0x10);scratch=cpu.r[29]-0x200;cpu.r[29]=scratch;cpu.r[17]=fp;cpu.write(scratch+0x90,actor);cpu.write(scratch+0xA0,flags)
            cpu.run(0x800E6FB0,stop_at=0x800E6FDC);cpu.r[:]=saved[0];cpu.f[:]=saved[1];cpu.hi,cpu.lo,cpu.condition,cpu.pc=saved[2:]
            # Remaining status/resource loading boundary. Do not manufacture a
            # clear or parse a synthetic inherited moveset after the real guard.
            cpu.write(actor+0x78,frame);cpu.write(fp+0xA0C,0);c.statuses.append(action)
        c.traps[0x800E6F24]=status

    def test_actual_landing_autocancel_jump_byte_and_real_preserve_HIT_guard(self):
        for preserve,active,cleared in ((0,True,True),(1,True,False),(0,False,False)):
            c=self.fixture();self.landing_status_boundary(c)
            for n in range(4):c.write(FP+0x294+n*0xC4,1)
            c.write(FP+0x18C,0x80000000 if active else 0);c.r[5:8]=[0xD6,0,float_word(1.)];c.write(c.r[29]+0x10,preserve);c.run(0x800E6F24,a0=O)
            self.assertEqual([c.read(FP+0x294+n*0xC4)for n in range(4)],[0 if cleared else 1]*4);self.assertEqual(bool(c.read(FP+0x18C)&0x80000000),active and not cleared)
        for index,slot in enumerate(AERIALS):
            for landed in (False,True):
                for tick in (0,COMBAT[slot]['lag_on'],COMBAT[slot]['lag_off']-1,COMBAT[slot]['lag_off']):
                    c=self.fixture();action=0xD1+index;motion=self.rom.word(self.record(action))>>22;params=self.labels['Character.SUBZERO_param_array'];c.map(DATA,bytes(0x1000));c.write(FP+0x9C4,DATA);c.write(DATA+0x64,params);c.write(FP+0x28,motion);c.write(FP+0x14C,1);c.write(FP+0x148,2,1);c.write(FP+0x160,255)
                    for offset,value in ((0x149,0xA5),(0x14A,0x5A),(0x14B,0xD3)):c.write(FP+offset,value,1)
                    self.begin(c,action)
                    for unused in range(tick):c.run(0x800E02A8,a0=O)
                    lag=100 if COMBAT[slot]['lag_on']<=tick<COMBAT[slot]['lag_off']else 0;self.assertEqual(c.read(FP+0x180),lag)
                    for n in range(4):c.write(FP+0x294+n*0xC4,1)
                    c.write(FP+0x18C,c.read(FP+0x18C)|0x80000000);c.float_at(FP+0x4C,-30);c.traps[0x800DE6B0]=lambda cpu,value=landed:cpu.r.__setitem__(2,int(value))
                    for name in ('entry_improved_ai','entry_z_cancel_opts','entry_punish_on_failed_z_cancel','entry_flash_on_z_cancel'):
                        address=self.labels['Toggles.'+name];c.map(address,self.rom.block(address,8));c.write(address+4,0)
                    for name in ('VsStats.z_cancel_miss_tracker','VsStats.z_cancel_success_tracker'):
                        address=self.labels[name];c.map(address,self.rom.block(address,16))
                    self.landing_status_boundary(c);c.run(0x80150A08,a0=O)
                    if landed:
                        self.assertEqual(c.statuses[-1],action+5)if lag else self.assertIn(c.statuses[-1],(0x1F,0x20));self.assertEqual((c.read(FP+0x14C),c.read(FP+0x148,1)),(0,0));self.assertTrue(all(c.read(FP+0x294+n*0xC4)==0 for n in range(4)))
                    else:self.assertEqual(c.statuses,[]);self.assertEqual((c.read(FP+0x14C),c.read(FP+0x148,1)),(1,2));self.assertTrue(all(c.read(FP+0x294+n*0xC4)==1 for n in range(4)))
                    self.assertEqual(tuple(c.read(FP+i,1)for i in (0x149,0x14A,0x14B)),(0xA5,0x5A,0xD3))

    def test_actual_common_animation_ends_and_no_donor_down_air_bounce(self):
        for action in (0xCC,0xCF,0xD0,*range(0xD1,0xDB)):
            c=self.fixture();self.charge_services(c);c.write(FP+0x24,action);ends=[];c.traps[0x8013E1C8]=lambda cpu:ends.append('wait');c.traps[0x8013F9E0]=lambda cpu:ends.append('fall');entry=self.rom.word(self.record(action)+4)
            c.float_at(O+0x78,1.);c.run(entry,a0=O);self.assertEqual(ends,[]);c.float_at(O+0x78,0.);c.run(entry,a0=O);self.assertEqual(ends,['fall'if 0xD1<=action<=0xD5 else'wait'])
        c=self.fixture();c.write(FP+0x24,0xD5);c.write(FP+0x14C,1);c.write(FP+0x148,2,1);c.float_at(FP+0x4C,-12.);c.write(FP+0x294,1);c.run(0x801508E0,a0=O);self.assertEqual((c.read(FP+0x148,1),c.float_at(FP+0x4C),c.read(FP+0x294)),(2,-12.,1))

    def test_real_interrupt_reset_and_late_special_callbacks_preserve_new_state(self):
        for slot,row in COMBAT.items():
            if not row['windows']:continue
            c=self.fixture();self.begin(c,next(a for a,s in ACTIONS.items()if s==slot))
            for unused in range(row['windows'][0][0]):c.run(0x800E02A8,a0=O)
            self.assertTrue(c.read(FP+0x294));c.write(FP+0x24,0x28);c.run(0x800E8518,a0=O);self.assertTrue(all(c.read(FP+0x294+n*0xC4)==0 for n in range(4)));before=bytes(c.read(FP+i,1)for i in range(0xC00))
            for name in ('SubZeroIce.main_','SubZeroIce.cleanup_','SubZeroSpecials.main_','SubZeroSpecials.cleanup_'):c.run(self.labels[name],a0=O);self.assertEqual(bytes(c.read(FP+i,1)for i in range(0xC00)),before)


if __name__=='__main__':unittest.main()
