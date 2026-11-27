"""Six explicit fresh-ROM entrance gates; ordinary discovery records skips."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.scorpion import entrance_native_checks as native


@unittest.skipUnless(native.CONFIG,'Requires explicit fresh181-file entrance ROM/input set')
class ScorpionEntranceRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):native.NativeEntryChecks.setUpClass()
    def check(self,index):getattr(native.NativeEntryChecks(native.TESTS[index]),native.TESTS[index])()
    def test_compiled_four_rows_two_files_and_native_callbacks(self):self.check(0)
    def test_actual_right90_30_Idle_body_anchor_cleanup(self):self.check(1)
    def test_actual_left90_30_Idle_body_anchor_cleanup(self):self.check(2)
    def test_compiled_begin_five_reciprocal_ownership_controls(self):self.check(3)
    def test_NEWstatus_damage_KO_respawn_cleanup_and_reentry(self):self.check(4)
    def test_native_Size_both_facings_root_and_once_scale(self):self.check(5)


if __name__=='__main__':native.main()
