"""Four fresh-ROM taunt checks; ordinary discovery records explicit skips."""
import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.scorpion import taunt_native_checks as native


@unittest.skipUnless(native.CONFIG,'Requires an explicit fresh captured taunt ROM/input set')
class ScorpionTauntRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):native.TauntNativeChecks.setUpClass()

    def check(self,index):
        name=native.TESTS[index];case=native.TauntNativeChecks(name);getattr(case,name)()

    def test_current_native_binding_and_callbacks(self):self.check(0)
    def test_full_body_clock_natural_end_and_positive_voice(self):self.check(1)
    def test_actual_native_flag60_catch_guard_predicates(self):self.check(2)
    def test_actual_positive_voice_status_damage_and_recycle(self):self.check(3)


if __name__=='__main__':native.main()
