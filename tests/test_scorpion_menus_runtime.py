"""Six explicit fresh-ROM menu checks; ordinary discovery records native skips."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.scorpion import menu_native_checks as native


@unittest.skipUnless(native.CONFIG,'Requires explicit captured171-file menu ROM/input set')
class ScorpionMenusRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):native.MenuNativeChecks.setUpClass()
    def check(self,index):
        name=native.TESTS[index];getattr(native.MenuNativeChecks(name),name)()
    def test_six_rows_alias_and_other_nine_exact(self):self.check(0)
    def test_actual_owned_idle275_loop(self):self.check(1)
    def test_actual_three_finite120_terminal_holds(self):self.check(2)
    def test_actual_lose36_two_loops(self):self.check(3)
    def test_both_facings_ordinary_native_body_loads(self):self.check(4)
    def test_real_NULL_and_positive_callback_branch(self):self.check(5)


if __name__=='__main__':native.main()
