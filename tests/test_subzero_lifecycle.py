"""Captured exact ice-cast lifecycle counterexamples; no tuning/assets changed.

Actual native SetAir/SetGround, hitbox reset and frame0 empty event parser run.
Animation resource/status loading and the final Wait/Fall loader are explicit
boundaries. Native status writes the new action before invoking proc_status;
the owned cleanup token must handle that real ordering rather than guess it.
"""
import os
import unittest
from tests import test_subzero_ice as ice
from tests.blitz_mips import STACK

O,FP,TOP,ATTR=ice.GOBJ,ice.PLAYER,ice.FT_TOP,ice.FT_ATTR


@unittest.skipUnless(ice.ROM and ice.SYMBOLS,'Set matching SUBZERO_ICE_ROM and SUBZERO_ICE_SYMBOLS')
class SubZeroLifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):ice.IceCompiledTests.setUpClass.__func__(cls)

    def label(self,name):return self.labels['SubZeroIce.'+name]

    def fixture(self):
        c=ice.IceCompiledTests.fixture(self);c.statuses=[];c.finishes=[];c.shots=[]
        def status(cpu):
            actor=cpu.r[4];fp=cpu.read(actor+0x84);new=cpu.r[5];frame=cpu.r[6];old=cpu.read(fp+0xA0C)
            cpu.write(fp+0x24,new) # real ftMainSetStatus ordering, before old proc_status
            cpu.write(actor+0x78,frame)
            if old:cpu.run(old,a0=actor)
            cpu.write(fp+0xA0C,0);cpu.run(0x800E8518,a0=actor)
            if new in (0xE4,0xE5):
                cpu.write(fp+0x86C,self.label('empty_moveset'));cpu.float_at(fp+0x868,1.)
                cpu.run(0x800E02A8,a0=actor) # actual native parser consumes own END, no donor effect
                self.assertEqual(cpu.read(fp+0x86C),0)
            c.statuses.append(new)
        def finish(cpu):
            actor=cpu.r[4];fp=cpu.read(actor+0x84);c.finishes.append(cpu.read(fp+0x24))
            cpu.r[5]=0x1D if cpu.read(fp+0x14C) else 0xE;cpu.r[6]=0;status(cpu)
        c.traps[0x800E6F24]=status;c.traps[0x800DEE54]=finish
        c.traps[self.label('fire_')]=lambda cpu:c.shots.append((cpu.read(FP+8),cpu.read(FP+0x24),cpu.read(FP+0x17C)))
        return c

    def tick(self,c,frame):c.float_at(O+0x78,frame);c.run(self.label('main_'),a0=O)

    def interrupt(self,c,status=0x34):c.r[5]=status;c.r[6]=0;c.run(0x800E6F24,a0=O)

    def test_valid_initial_zero_then_terminal_zero_and_late_completion(self):
        c=self.fixture();c.run(self.label('initial_ground_'),a0=O);self.tick(c,0)
        self.assertEqual(c.finishes,[]);self.assertEqual(c.read(FP+0x24),0xE4)
        for frame in (1,15,16,16,20):self.tick(c,frame)
        self.assertEqual(c.shots,[(self.own_id,0xE4,1)])
        self.tick(c,0);self.assertEqual(len(c.finishes),1)
        self.tick(c,44);self.assertEqual(len(c.finishes),1);self.assertEqual(c.read(FP+0x24),0xE)

    def test_late_cast_after_native_interruption_never_finishes_or_fires(self):
        for frame in (16,44):
            with self.subTest(frame=frame):
                c=self.fixture();c.run(self.label('initial_air_'),a0=O);self.interrupt(c)
                c.write(FP+0x17C,0);self.tick(c,frame)
                self.assertEqual(c.shots,[]);self.assertEqual(c.finishes,[]);self.assertEqual(c.read(FP+0x24),0x34)

    def test_foreign_actor_main_cleanup_and_initializer_do_not_mutate_it(self):
        for callback in ('main_','cleanup_','initial_ground_','initial_air_'):
            with self.subTest(callback=callback):
                c=self.fixture();c.write(FP+8,0);c.write(FP+0x17C,0x12345678);c.float_at(O+0x78,44)
                c.run(self.label(callback),a0=O)
                self.assertEqual(c.read(FP+0x17C),0x12345678,callback);self.assertEqual(c.shots,[]);self.assertEqual(c.statuses,[])

    def test_late_cleanup_without_owned_callback_token_preserves_new_motion_flag(self):
        c=self.fixture();c.run(self.label('initial_ground_'),a0=O);self.interrupt(c)
        c.write(FP+0x17C,0x12345678);c.run(self.label('cleanup_'),a0=O)
        self.assertEqual(c.read(FP+0x17C),0x12345678);self.assertEqual(c.read(FP+0xA0C),0)

    def test_late_kinetic_callback_never_runs_native_setair_on_new_status(self):
        c=self.fixture();c.run(self.label('initial_ground_'),a0=O);self.interrupt(c)
        c.write(FP+0x14C,0);c.write(FP+0x148,0,1);c.float_at(TOP+0x24,7.)
        c.run(self.label('depart_'),a0=O)
        self.assertEqual(c.read(FP+0x14C),0);self.assertEqual(c.read(FP+0x148,1),0);self.assertEqual(c.float_at(TOP+0x24),7.)

    def test_actual_native_setair_ground_preserve_frame_release_and_neighbor_bytes(self):
        c=self.fixture();c.run(self.label('initial_ground_'),a0=O);c.write(FP+0x17C,1);c.float_at(O+0x78,19.)
        for offset,value in [(0x149,0xA5),(0x14A,0x5A),(0x14B,0xD3)]:c.write(FP+offset,value,1)
        c.run(self.label('depart_'),a0=O)
        self.assertEqual((c.read(FP+0x14C),c.read(FP+0x148,1)),(1,1));self.assertEqual(c.read(FP+0x17C),1)
        c.run(self.label('land_'),a0=O)
        self.assertEqual((c.read(FP+0x14C),c.read(FP+0x148,1)),(0,0));self.assertEqual(c.read(FP+0x17C),1)
        self.assertEqual(c.float_at(O+0x78),19.);self.assertEqual(c.read(FP+0x24),0xE4)
        self.assertEqual([c.read(FP+o,1)for o in (0x149,0x14A,0x14B)],[0xA5,0x5A,0xD3]);self.assertEqual(c.r[29],STACK)

    def test_native_transition_owned_cleanup_runs_after_new_status_is_written(self):
        c=self.fixture();c.run(self.label('initial_ground_'),a0=O);c.write(FP+0x17C,1)
        self.interrupt(c);self.assertEqual(c.read(FP+0x17C),0);self.assertEqual(c.read(FP+0xA0C),0);self.assertEqual(c.read(FP+0x24),0x34)

    def test_same_kind_new_cast_rejects_old_cleanup_and_consumes_ownership_once(self):
        c=self.fixture();c.run(self.label('initial_ground_'),a0=O);self.tick(c,16);self.assertEqual(len(c.shots),1)
        c.run(self.label('initial_air_'),a0=O);self.assertEqual(c.read(FP+0x17C),0)
        c.run(self.label('cleanup_'),a0=O);self.tick(c,0);self.assertEqual(c.finishes,[])
        self.tick(c,16);self.assertEqual(len(c.shots),2)
        c.run(self.label('cleanup_'),a0=O);self.tick(c,17);self.assertEqual(len(c.shots),2)
        self.interrupt(c);self.assertEqual(c.read(FP+0x184),0)
        c.write(FP+0x17C,0x12345678);c.run(self.label('cleanup_'),a0=O);self.assertEqual(c.read(FP+0x17C),0x12345678)


if __name__=='__main__':unittest.main(verbosity=2)
