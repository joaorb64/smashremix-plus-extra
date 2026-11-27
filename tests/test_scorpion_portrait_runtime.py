"""Explicit captured-ROM wrapper; discovery never fabricates a fresh UI pass."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.scorpion import portrait_native_checks as native


@unittest.skipUnless(native.CONFIG,'Requires explicit fresh174-file portrait capture')
class ScorpionPortraitRuntimeTests(native.PortraitNativeChecks):pass


if __name__=='__main__':native.main()
