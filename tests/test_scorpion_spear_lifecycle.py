"""Captured spear lifecycle regressions with real native kinetic operations.

Status/animation loading is an explicit boundary. Its NEW-status -> old
proc_status -> clear-callback order is asserted against the captured native
instructions. Native hitbox reset, empty event parser and SetAir/SetGround
execute, as do the original spear callbacks and their allocation/voice path.
No animation, weapon tuning or gameplay acceptance is inferred here.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import test_scorpion_spear_runtime as spear
from blitz_mips import STACK,float_word

CONFIG=None
O,FP,OT,W,WP=spear.O,spear.FP,spear.OT,spear.W,spear.WP
ATTR=0x81008000


@unittest.skipUnless(CONFIG,'Requires a captured Scorpion ROM/symbol/input set')
class ScorpionSpearLifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.capture=CONFIG.capture.resolve();build=json.loads((cls.capture/'build.json').read_text())
        spear.CONFIG=argparse.Namespace(rom=cls.capture/'ssb64asm_extra.z64',symbols=cls.capture/'symbols.log')
        spear.ScorpionSpearCompiledTests.setUpClass.__func__(cls)
        cls.package=cls.capture/'inputs'
        raw=json.loads((cls.capture/'source-inputs.json').read_text())
        if any(hashlib.sha256((cls.package/n).read_bytes()).hexdigest()!=h for n,h in raw.items()):raise AssertionError('Captured raw input differs')
        # These are actual native ftMainSetStatus instructions, not a guessed
        # callback order: sw NEWstatus,+24; lw proc_status; jalr; clear pointer.
        for address,word in ((0x800E6F9C,0xAE2B0024),(0x800E74B4,0x8E220A0C),
                             (0x800E74C0,0x0040F809),(0x800E74C8,0xAE200A0C),
                             (0x800DEED4,0xAC8E014C)):
            if cls.rom.word(address)!=word:raise AssertionError('Native lifecycle ABI changed')

    def label(self,name):return spear.ScorpionSpearCompiledTests.label(self,name)

    def snapshot(self,c):
        return dict(fp=bytes(c.read(FP+i,1) for i in range(0xC00)),
                    slots=bytes(c.read(self.label('active_by_port')+i,1) for i in range(32)),
                    top=bytes(c.read(OT+i,1) for i in range(0x80)))

    def fixture(self,port=0):
        c,events=spear.ScorpionSpearCompiledTests.fixture(self,port)
        profile=json.loads((self.package/'profile.json').read_text());offset=profile['engine']['attribute_offset']
        c.map(ATTR,(self.package/'main.bin').read_bytes()[offset:offset+profile['engine']['attribute_size']])
        c.write(FP+0x8E8,OT);c.write(FP+0x9C8,ATTR);c.float_at(OT+0x78,1.)
        c.write(FP+0xA0C,self.label('cleanup_'))
        for name,size in [('Command.hitbox_direction_.apply_direction_.p1_hitbox_dir',64),
            ('Command.set_hitbox_fgm_.apply_fgm_.p1_hitbox_fgm',32),
            ('Command.set_hitbox_hitlag_mul.p1_hitbox',32),('Command.set_hitbox_di_mul.p1_hitbox',32)]:
            address=self.labels[name];c.map(address,self.rom.block(address,size))
        c.statuses=[];c.finishes=[]
        def status(cpu):
            actor=cpu.r[4];fp=cpu.read(actor+0x84);new=cpu.r[5];frame=cpu.r[6];callback=cpu.read(fp+0xA0C)
            cpu.write(fp+0x24,new);cpu.write(actor+0x78,frame)
            if callback:cpu.run(callback,a0=actor)
            cpu.write(fp+0xA0C,0)
            cpu.run(0x800E8518,a0=actor)
            if new in (0xE4,0xE5):
                cpu.write(fp+0x86C,next(v for k,v in self.labels.items() if k.endswith('ScorpionMovesData.empty_moveset')))
                cpu.float_at(fp+0x868,1.);cpu.run(0x800E02A8,a0=actor)
                self.assertEqual(cpu.read(fp+0x86C),0)
            c.statuses.append((new,frame))
        def finish(cpu):
            c.finishes.append(cpu.read(FP+0x24));cpu.r[5]=0x1D if cpu.read(FP+0x14C) else 0xE;cpu.r[6]=0;status(cpu)
        c.traps[0x800E6F24]=status;c.traps[0x800DEE54]=finish
        return c,events

    def tick(self,c,frame):c.float_at(O+0x78,frame);c.run(self.label('main_'),a0=O)

    def interrupt(self,c):c.r[5]=0x28;c.r[6]=0;c.run(0x800E6F24,a0=O)

    def test_valid_initial_zero_positive_terminal_zero_and_late_completion(self):
        c,events=self.fixture();c.run(self.label('ground_initial_'),a0=O);self.tick(c,0)
        self.assertEqual(c.finishes,[]);self.assertEqual(c.read(FP+0x24),0xE4)
        for frame in (1,11,12,12,20):self.tick(c,frame)
        self.assertEqual(sum(e[0]=='spawn' for e in events),1)
        self.tick(c,0);self.assertEqual(len(c.finishes),1)
        self.tick(c,56);self.assertEqual(len(c.finishes),1)

    def test_late_main_after_new_hurt_never_fires_retracts_or_finishes(self):
        for frame,retract in ((12,0),(56,0),(12,1)):
            with self.subTest(frame=frame,retract=retract):
                c,events=self.fixture();c.run(self.label('air_initial_'),a0=O);self.interrupt(c)
                c.write(FP+0x17C,0);c.write(FP+0x180,retract);before=self.snapshot(c);statuses=len(c.statuses)
                self.tick(c,frame)
                self.assertEqual(self.snapshot(c),before);self.assertEqual(len(c.statuses),statuses)
                self.assertEqual(c.finishes,[]);self.assertFalse(any(e[0]=='spawn' for e in events))

    def test_foreign_initializers_main_cleanup_and_kinetics_preserve_actor(self):
        for name in ('ground_initial_','air_initial_','main_','cleanup_','depart_','land_'):
            with self.subTest(callback=name):
                c,events=self.fixture();c.write(FP+8,self.own_id+1);c.write(FP+0x17C,0x12345678);c.write(FP+0x184,0)
                c.float_at(O+0x78,56);before=self.snapshot(c);c.run(self.label(name),a0=O)
                self.assertEqual(self.snapshot(c),before);self.assertEqual(c.statuses,[]);self.assertEqual(events,[])

    def test_late_cleanup_without_registered_token_preserves_new_union_and_slot(self):
        c,_=self.fixture();c.run(self.label('ground_initial_'),a0=O);self.interrupt(c)
        c.write(FP+0x17C,0x12345678);c.write(FP+0x180,9);c.write(FP+0x184,7)
        c.write(FP+0xA0C,0x12345678);before=self.snapshot(c);c.run(self.label('cleanup_'),a0=O)
        self.assertEqual(self.snapshot(c),before)

    def test_late_departure_or_landing_never_runs_setair_ground_on_new_status(self):
        for name,air in (('depart_',0),('land_',1)):
            with self.subTest(callback=name):
                c,_=self.fixture();c.run(self.label('ground_initial_'),a0=O);self.interrupt(c)
                c.write(FP+0x14C,air);c.write(FP+0x148,0 if not air else 2,1);c.float_at(OT+0x24,7.)
                before=self.snapshot(c);c.run(self.label(name),a0=O);self.assertEqual(self.snapshot(c),before)

    def test_actual_setair_ground_keep_frame_release_and_adjacent_jump_bytes(self):
        c,_=self.fixture();c.run(self.label('ground_initial_'),a0=O);c.write(FP+0x17C,1);c.float_at(O+0x78,19.)
        for offset,value in ((0x149,0xA5),(0x14A,0x5A),(0x14B,0xD3)):c.write(FP+offset,value,1)
        c.run(self.label('depart_'),a0=O);self.assertEqual((c.read(FP+0x14C),c.read(FP+0x148,1)),(1,1))
        c.run(self.label('land_'),a0=O);self.assertEqual((c.read(FP+0x14C),c.read(FP+0x148,1)),(0,0))
        self.assertEqual(c.read(FP+0x17C),1);self.assertEqual(c.float_at(O+0x78),19.)
        self.assertEqual([c.read(FP+i,1) for i in (0x149,0x14A,0x14B)],[0xA5,0x5A,0xD3]);self.assertEqual(c.r[29],STACK)

    def test_registered_cleanup_cancels_old_handle_after_native_new_status(self):
        c,_=self.fixture();c.run(self.label('ground_initial_'),a0=O)
        c.write(self.label('active_by_port'),W);c.write(FP+0x17C,1);self.interrupt(c)
        self.assertEqual(c.read(FP+0x24),0x28);self.assertEqual(c.read(FP+0xA0C),0)
        self.assertEqual(c.read(self.label('active_by_port')),0)
        self.assertEqual(tuple(c.read(FP+i) for i in (0x17C,0x180,0x184)),(0,0,0))

    def test_synchronous_same_status_retract_retains_handle_voice_and_cleanup_once(self):
        c,events=self.fixture(2);c.run(self.label('ground_initial_'),a0=O)
        self.tick(c,12);self.assertEqual(sum(e[0]=='voice' for e in events),1)
        c.write(FP+0x180,1);self.tick(c,13)
        self.assertEqual(c.statuses[-1],(0xE4,float_word(28.)))
        self.assertEqual(c.read(self.label('active_by_port')+8),W)
        self.assertEqual((c.read(FP+0x17C),c.read(FP+0x180),c.read(FP+0x184)),(1,2,0))
        self.interrupt(c);self.assertEqual(c.read(self.label('active_by_port')+8),0)
        self.assertEqual(sum(e[0]=='spawn' for e in events),1);self.assertEqual(sum(e[0]=='voice' for e in events),1)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--label',default='lifecycle');CONFIG=p.parse_args()
    ScorpionSpearLifecycleTests.__unittest_skip__=False
    result=unittest.main(argv=[__file__],verbosity=2,exit=False).result
    report=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),successful=result.wasSuccessful(),
                fixture_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),rom_sha256=hashlib.sha256((CONFIG.capture/'ssb64asm_extra.z64').read_bytes()).hexdigest())
    (CONFIG.capture/('spear-'+CONFIG.label+'-summary.json')).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
    raise SystemExit(0 if result.wasSuccessful() and not result.skipped else 1)
