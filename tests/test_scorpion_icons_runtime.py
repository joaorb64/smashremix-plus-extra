"""Explicit fresh captured stock/HUD checks; discovery cannot fabricate a pass."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.scorpion import icon_native_checks as native


@unittest.skipUnless(native.CONFIG,'Requires explicit fresh177-file icon capture')
class ScorpionIconsRuntimeTests(native.IconNativeChecks):pass


if __name__=='__main__':native.main()
