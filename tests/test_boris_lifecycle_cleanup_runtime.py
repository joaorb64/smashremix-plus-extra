"""A grab/throw exit restores the native carry joint before another item state."""
import argparse,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import test_boris_lifecycle_runtime as lifecycle
from test_boris_nsp_runtime import PLAYER,GOBJ,STACK
CONFIG=None

@unittest.skipUnless(CONFIG,'Requires matching fresh ROM and symbols')
class CarryCleanupTests(unittest.TestCase):
    fixture=lifecycle.CompiledLifecycleTests.fixture
    @classmethod
    def setUpClass(cls):
        lifecycle.CONFIG=CONFIG;lifecycle.CompiledLifecycleTests.setUpClass.__func__(cls)
    def test_all_capture_exits_reset_and_capture_transitions_preserve_the_anchor(self):
        carry=GOBJ+0x7200;rest=self.profile['joints'][25]['bind_local']['translation']
        for old in (0xA,*range(0xA6,0xAB)):
            for new in (0xA,0x25,0x1F,0x7A,*range(0xA6,0xAB)):
                with self.subTest(previous=hex(old),new=hex(new)):
                    cpu=self.fixture();cpu.write(PLAYER+0x95C,carry)
                    for axis,value in enumerate((123.,345.,678.)):cpu.float_at(carry+0x1C+axis*4,value)
                    cpu.r[5]=new;cpu.r[6]=old
                    cpu.run(self.labels['BorisMelee.on_action_changed_'],a0=PLAYER)
                    expected=rest if 0xA6<=old<=0xAA and not 0xA6<=new<=0xAA else (123.,345.,678.)
                    for axis,value in enumerate(expected):self.assertAlmostEqual(cpu.float_at(carry+0x1C+axis*4),value,delta=.00002)
                    self.assertEqual(cpu.r[29],STACK)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--rom',type=Path,required=True);p.add_argument('--symbols',type=Path,required=True);p.add_argument('--export-report',type=Path,required=True);p.add_argument('--native-rom',type=Path,default=ROOT/'smashremix/roms/original.z64')
    CONFIG=p.parse_args();CarryCleanupTests.__unittest_skip__=False;unittest.main(argv=[__file__],verbosity=2)
