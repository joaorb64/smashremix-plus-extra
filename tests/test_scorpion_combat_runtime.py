"""Captured power/air routes, real parser/limbs, optional charge and landing.

Actual native parser, Size, joint transform, attack-record propagation,
charge decisions, landing selection, SetGround and hit reset execute. Resource
and status loading, terrain query, animation-clock setter and sound/dust IO are
explicit service boundaries. No preview pose solver or emulator is used.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import unittest
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import test_scorpion_attacks_runtime as attacks
import test_scorpion_special_runtime as special
from scripts.scorpion.combat_data import COMBAT,AERIALS
from scripts.scorpion.audit_combat import active_limbs
from scripts.scorpion.audit_specials import matrix,worlds,transform,joint_cloud
from scripts.blitz_humanoid.animation import decode_tracks

CONFIG=None
O,FP,TOP=special.O,special.FP,special.TOP
PARTS,DATA,VICTIM=0x8100D000,0x8100B000,0x8100E000
ACTIONS={**{n:'FSMASH'for n in range(0xCA,0xCF)},0xCF:'USMASH',0xD0:'DSMASH',
    **dict(zip(range(0xD1,0xD6),AERIALS)),**dict(zip(range(0xD6,0xDB),('LANDING_'+s for s in AERIALS)))}


@unittest.skipUnless(CONFIG,'Requires captured28-clip Scorpion power/air inputs')
class ScorpionCombatRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        attacks.CONFIG=CONFIG;attacks.ScorpionAttackRuntimeTests.setUpClass.__func__(cls)
        if not cls.manifest.get('own_mk_power_and_air'):raise ValueError('Requires actual matched power/air group')
        cls.combat=json.loads((cls.package/'combat-source.json').read_text());cls.boxes=cls.combat['packed_combat_audit']['physical_bounds']

    def label(self,name,scope='ScorpionCombatData'):return special.ScorpionSpecialRuntimeTests.label(self,name,scope)

    def fixture(self,action=0xCC,*,facing=1,size=1.):
        return attacks.ScorpionAttackRuntimeTests.fixture(self,action,facing=facing,size=size)

    def script(self,c,slot):c.float_at(FP+0x868,1);c.write(FP+0x86C,self.label(slot.lower()))

    def actor_size(self,c,size):return special.ScorpionSpecialRuntimeTests.actor_size(self,c,size)

    def step(self,c,frame):c.float_at(O+0x78,frame);c.run(0x800E02A8,a0=O)

    def map_charge(self,c,enabled=1):
        charge=self.labels['ChargeSmashAttacks.charged_smash_fighter_array'];c.map(charge,bytes(32))
        toggle=self.labels['Toggles.entry_charged_smashes'];c.map(toggle,self.rom.block(toggle,8));c.write(toggle+4,enabled)
        c.traps[0x8000BB04]=lambda cpu:cpu.write(TOP+0x78,cpu.r[5]) # native animation clock service only
        c.traps[0x800269C0]=lambda cpu:None # optional charge audio IO
        c.traps[0x800FF278]=lambda cpu:None # optional charge dust IO
        return charge

    def landing_status_services(self,c):
        changes=special.ScorpionSpecialRuntimeTests.status_services(self,c);loader=c.traps[0x800E6F24]
        # The common loader boundary elsewhere models status/resource/cleanup
        # only. Here retain the actual native preserve-HIT / attack-active
        # decision and its real clear call, at their original SetStatus order.
        for address,word in ((0x800E6F9C,0xAE2B0024),(0x800E6FB0,0x8FB000A0),(0x800E6FB4,0x320E0001),
            (0x800E6FC0,0x8E2F018C),(0x800E6FC4,0x000FC7C2),(0x800E6FD0,0x0C03A146),(0x800E6FD4,0x8FA40090)):
            self.assertEqual(self.rom.word(address),word)
        self.assertNotIn(0x800E8518,c.traps)
        def status(cpu):
            registers=cpu.r.copy();floats=cpu.f.copy();state=(cpu.hi,cpu.lo,cpu.condition,cpu.pc)
            cpu.write(FP+0x24,cpu.r[5]) # native NEWstatus store precedes this guard
            flags=cpu.read(cpu.r[29]+0x10);scratch=cpu.r[29]-0x200
            cpu.r[29]=scratch;cpu.r[17]=FP;cpu.write(scratch+0x90,O);cpu.write(scratch+0xA0,flags)
            cpu.run(0x800E6FB0,stop_at=0x800E6FDC)
            cpu.r[:]=registers;cpu.f[:]=floats;cpu.hi,cpu.lo,cpu.condition,cpu.pc=state
            loader(cpu) # remaining resource/status/cleanup service boundary
        c.traps[0x800E6F24]=status
        return changes

    def test_seventeen_native_routes_charge_table_and_finite_packed_assets(self):
        params=self.labels['Character.SCORPION_param_array']
        for action,slot in ACTIONS.items():
            index=self.rom.word(0x80128DD8+action*20)>>22;parameter=params+index*12
            self.assertEqual(self.rom.word(parameter),self.files['SCORPION_ANIM_'+slot])
            self.assertEqual(self.rom.word(parameter+4),self.label(slot.lower()))
            self.assertEqual(self.rom.word(parameter+8),1)
        pointer=self.rom.word(self.labels['ChargeSmashAttacks.frame_table']+self.own_id*4)
        self.assertEqual(self.rom.block(pointer,4),bytes((10,8,8,0)))
        for slot,row in COMBAT.items():
            tracks=decode_tracks((self.package/'animations'/f'{slot}.bin').read_bytes(),26)
            self.assertTrue(all(t.duration==row['duration']and not t.loop for t in tracks.values()))

    def test_real_parser_all_frames_facing_size_windows_angles_and_every_active_limb_vertex(self):
        for slot,row in COMBAT.items():
            tracks=decode_tracks((self.package/'animations'/f'{slot}.bin').read_bytes(),26)
            action=next(a for a,s in ACTIONS.items()if s==slot)
            for facing in (-1,1):
                for size in (.5,1.,2.):
                    with self.subTest(slot=slot,facing=facing,size=size):
                        c=self.fixture(action,facing=facing,size=size);actual=self.actor_size(c,size);self.map_charge(c,0);self.script(c,slot)
                        for frame in range(row['duration']+1):
                            self.step(c,frame);limbs=active_limbs(slot,frame)
                            lag=100 if slot in AERIALS and row['lag_on']<=frame<row['lag_off']else 0
                            self.assertEqual(c.read(FP+0x180),lag)
                            for index in range(4):
                                hit=FP+0x294+index*0xC4;active=index<len(limbs);self.assertEqual(bool(c.read(hit)),active,(slot,frame,index))
                                if not active:continue
                                limb=limbs[index];box=self.boxes[limb];joint=box['joint_index'];points=joint_cloud(self.model,self.profile,joint)
                                dobj=c.read(FP+0x8E8+box['engine_joint']*4)
                                self.assertEqual((c.read(hit+4),c.read(hit+0x14),c.read(hit+0x10)),(0,dobj,0))
                                self.assertEqual(c.float_at(hit+0x24),box['radius_native']*size)
                                if size==1:self.assertEqual(c.read(hit+0xC),row['damage'])
                                phase=next(i for i,(on,off)in enumerate(row['windows'])if on<=frame<off)
                                self.assertEqual(c.read(hit+0x28),row.get('phase_angles',(row['angle'],)*len(row['windows']))[phase])
                                w=matrix((0,facing*math.pi/2,0,700,300,20,*actual))@worlds(tracks,frame,self.profile)[joint]
                                c.write(dobj+4,O);c.write(dobj+0x84,PARTS);c.write(PARTS+5,1,1)
                                for r in range(4):
                                    for column in range(4):c.float_at(PARTS+0x50+(column*4+r)*4,float(w[r,column]))
                                for axis in range(3):c.write(hit+0x44+axis*4,c.read(hit+0x18+axis*4))
                                c.r[5]=hit+0x44;c.run(0x800EDF24,a0=dobj);center=np.array([c.float_at(hit+0x44+i*4)for i in range(3)])
                                self.assertLessEqual(float(np.linalg.norm(transform(points,w)-center,axis=1).max()),c.float_at(hit+0x24))

    def test_actual_native_same_group_records_and_separate_sweep_phase_reset(self):
        for slot in ('NAIR','DSMASH'):
            c=self.fixture(next(a for a,s in ACTIONS.items()if s==slot));self.map_charge(c,0);self.script(c,slot)
            on=COMBAT[slot]['windows'][0][0]
            for frame in range(on+1):self.step(c,frame)
            c.r[4:8]=[FP,0,VICTIM,0];c.write(c.r[29]+0x10,0);c.write(c.r[29]+0x14,0);c.run(0x800E26BC)
            count=2 if slot=='NAIR'else 1
            for index in range(count):
                record=FP+0x294+index*0xC4+0x5C
                self.assertEqual(c.read(record),VICTIM);self.assertTrue(c.read(record+4)&0x80000000)
            if slot=='NAIR':
                # A second invocation for the same victim updates that same
                # native shared record; it does not allocate a second hit.
                c.r[4:8]=[FP,0,VICTIM,0];c.run(0x800E26BC)
                for index in range(2):self.assertEqual([c.read(FP+0x294+index*0xC4+0x5C+i*8)for i in range(4)],[VICTIM,0,0,0])
            else:
                for frame in range(on+1,25):self.step(c,frame)
                self.assertTrue(c.read(FP+0x294));self.assertEqual(c.read(FP+0x294+0x28),135)
                self.assertEqual([c.read(FP+0x294+0x5C+i*8)for i in range(4)],[0]*4)

    def test_actual_native_sixty_tick_charge_early_release_disable_and_damage_once(self):
        for action,slot,ready in ((0xCC,'FSMASH',10),(0xCF,'USMASH',8),(0xD0,'DSMASH',8)):
            for hold in (0,7,60):
                with self.subTest(action=action,hold=hold):
                    c=self.fixture(action);charge=self.map_charge(c,1);c.write(FP+0x1BC,0x8000,2);c.float_at(TOP+0x78,1.)
                    for tick in range(hold):
                        c.write(FP+0x1C,ready-1+tick);c.run(self.labels['ChargeSmashAttacks.smash_attack_logic'],a0=O)
                        self.assertEqual(c.read(charge),tick+1);self.assertEqual(c.float_at(TOP+0x78),1. if tick==59 else 0.)
                    c.write(FP+0x1BC,0,2);c.write(FP+0x1C,ready-1+hold);c.run(self.labels['ChargeSmashAttacks.smash_attack_logic'],a0=O)
                    self.assertEqual(c.read(charge),hold);self.assertEqual(c.read(charge+4),0);self.assertEqual(c.float_at(TOP+0x78),1.)
                    self.assertEqual(c.read(FP+0x276,2),0);self.script(c,slot)
                    for frame in range(COMBAT[slot]['windows'][0][0]+1):self.step(c,frame)
                    self.assertEqual(c.read(FP+0x294+0xC),round(COMBAT[slot]['damage']*(1+hold*.4/60)))
            c=self.fixture(action);charge=self.map_charge(c,0);c.write(FP+0x1BC,0x8000,2);c.write(FP+0x1C,ready-1);c.float_at(TOP+0x78,1)
            c.run(self.labels['ChargeSmashAttacks.smash_attack_logic'],a0=O);self.assertEqual(c.read(charge),0);self.assertEqual(c.float_at(TOP+0x78),1.)

    def test_native_aerial_landing_autocancel_actual_own_files_setground_and_jump_neighbors(self):
        params=self.labels['Character.SCORPION_param_array']
        # Positive controls execute the same native guard block, including its
        # real taken/likely branches. Preserve-HIT must keep active attacks;
        # an inactive-bit negative control must skip the reset call entirely.
        for preserve,active,cleared in ((0,True,True),(1,True,False),(0,False,False)):
            c=self.fixture(0xD1)
            for n in range(4):c.write(FP+0x294+n*0xC4,1)
            c.write(FP+0x18C,0x80000000 if active else 0)
            self.landing_status_services(c);c.r[5]=0xD6;c.r[6]=0;c.r[7]=special.float_word(1.);c.write(c.r[29]+0x10,preserve)
            c.run(0x800E6F24,a0=O)
            self.assertEqual([c.read(FP+0x294+n*0xC4)for n in range(4)],[0 if cleared else 1]*4)
            self.assertEqual(bool(c.read(FP+0x18C)&0x80000000),active and not cleared)
        for index,slot in enumerate(AERIALS):
            for landed in (False,True):
                for frame in (0,COMBAT[slot]['lag_on'],COMBAT[slot]['lag_off']-1,COMBAT[slot]['lag_off']):
                    with self.subTest(slot=slot,landed=landed,frame=frame):
                        action=0xD1+index;c=self.fixture(action);motion=self.rom.word(0x80128DD8+action*20)>>22
                        c.write(FP+0x9C4,DATA);c.write(DATA+0x64,params);c.write(FP+0x28,motion);c.write(FP+0x14C,1);c.write(FP+0x148,2,1);c.write(FP+0x160,255)
                        self.assertEqual(self.rom.word(params+(motion+5)*12),self.files['SCORPION_ANIM_LANDING_'+slot])
                        for offset,value in ((0x149,0xA5),(0x14A,0x5A),(0x14B,0xD3)):c.write(FP+offset,value,1)
                        self.map_charge(c,0);self.script(c,slot)
                        for tick in range(frame+1):self.step(c,tick)
                        lag=100 if COMBAT[slot]['lag_on']<=frame<COMBAT[slot]['lag_off']else 0;self.assertEqual(c.read(FP+0x180),lag)
                        for n in range(4):c.write(FP+0x294+n*0xC4,1)
                        c.write(FP+0x18C,c.read(FP+0x18C)|0x80000000) # coherent native attack-active stress seed
                        c.float_at(FP+0x4C,-30);c.traps[0x800DE6B0]=lambda cpu,value=landed:cpu.r.__setitem__(2,int(value))
                        for toggle in ('entry_improved_ai','entry_z_cancel_opts','entry_punish_on_failed_z_cancel','entry_flash_on_z_cancel'):
                            address=self.labels['Toggles.'+toggle];c.map(address,self.rom.block(address,8));c.write(address+4,0)
                        for name in ('VsStats.z_cancel_miss_tracker','VsStats.z_cancel_success_tracker'):
                            address=self.labels[name];c.map(address,self.rom.block(address,16))
                        changes=self.landing_status_services(c);c.run(0x80150A08,a0=O)
                        if landed:
                            self.assertEqual(changes[-1][0],'status');status=changes[-1][1]
                            if lag:self.assertEqual(status,action+5)
                            else:self.assertIn(status,(0x1F,0x20))
                            self.assertEqual((c.read(FP+0x14C),c.read(FP+0x148,1)),(0,0))
                            self.assertTrue(all(c.read(FP+0x294+n*0xC4)==0 for n in range(4)))
                            self.assertFalse(c.read(FP+0x18C)&0x80000000)
                        else:
                            self.assertEqual(changes,[]);self.assertEqual((c.read(FP+0x14C),c.read(FP+0x148,1)),(1,2))
                            self.assertTrue(all(c.read(FP+0x294+n*0xC4)==1 for n in range(4)))
                        self.assertEqual(tuple(c.read(FP+o,1)for o in (0x149,0x14A,0x14B)),(0xA5,0x5A,0xD3))

    def test_existing_common_animation_ends_are_finite_and_no_link_downair_bounce(self):
        for action in (0xCC,0xCF,0xD0,*range(0xD1,0xDB)):
            c=self.fixture(action);self.map_charge(c,0);ends=[]
            c.traps[0x8013E1C8]=lambda cpu:ends.append('wait')
            c.traps[0x8013F9E0]=lambda cpu:ends.append('fall')
            entry=self.rom.word(0x80128DD8+action*20+4)
            c.float_at(O+0x78,1);c.run(entry,a0=O);self.assertEqual(ends,[])
            c.float_at(O+0x78,0);c.run(entry,a0=O);self.assertEqual(ends,['fall'if action in range(0xD1,0xD6)else 'wait'])
        c=self.fixture(0xD5);c.write(FP+0x14C,1);c.write(FP+0x148,2,1);c.float_at(FP+0x4C,-12.);c.write(FP+0x294,1)
        c.run(0x801508E0,a0=O);self.assertEqual((c.read(FP+0x148,1),c.float_at(FP+0x4C),c.read(FP+0x294)),(2,-12.,1))

    def test_interrupt_native_reset_and_late_owned_special_callbacks_cannot_mutate_new_state(self):
        for slot,row in COMBAT.items():
            if not row['windows']:continue
            c=self.fixture(next(a for a,s in ACTIONS.items()if s==slot));self.map_charge(c,0);self.script(c,slot)
            for frame in range(row['windows'][0][0]+1):self.step(c,frame)
            self.assertNotEqual(c.read(FP+0x294),0);special.ScorpionSpecialRuntimeTests.status_services(self,c)
            c.r[5]=0x28;c.r[6]=0;c.r[7]=special.float_word(1.);c.write(c.r[29]+0x10,0);c.run(0x800E6F24,a0=O);c.run(0x800E8518,a0=O)
            self.assertTrue(all(c.read(FP+0x294+n*0xC4)==0 for n in range(4)))
            before=bytes(c.read(FP+i,1)for i in range(0xC00))
            for scope,name in (('ScorpionSpear','main_'),('ScorpionSpecial','usp_main_'),('ScorpionSpecial','dsp_main_'),('ScorpionAttacks','inactive_main_')):
                c.run(self.label(name,scope),a0=O);self.assertEqual(before,bytes(c.read(FP+i,1)for i in range(0xC00)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);CONFIG=p.parse_args();ScorpionCombatRuntimeTests.__unittest_skip__=False
    result=unittest.main(argv=[__file__],verbosity=2,exit=False).result
    report=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),successful=result.wasSuccessful(),fixture_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (CONFIG.capture/'combat-runtime-summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report));raise SystemExit(0 if result.wasSuccessful()and not result.skipped else 1)
