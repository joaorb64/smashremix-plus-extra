"""Read-only original-ROM root/physics preflight; not a33-clip build qualification."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import test_scorpion_dash_runtime as tests


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared lease')
    ap=argparse.ArgumentParser();ap.add_argument('--capture',type=Path,required=True);ap.add_argument('--prototype-study',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    if args.output.exists():raise FileExistsError('Retain prior counterexample receipts')
    tests.CONFIG=args;tests.ScorpionDashRuntimeTests.__unittest_skip__=False
    names=['test_actual_hidden_selector_create_reuse_detach_eject_and_anim_lock_clear','test_actual_cubic_parse_and_transn_physics_apply_original_carry_once_both_facings_sizes']
    result=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(tests.ScorpionDashRuntimeTests(n)for n in names))
    args.output.write_text(json.dumps(dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),successful=result.wasSuccessful(),
        native_root_trace=tests.ScorpionDashRuntimeTests.native_root_trace,native_fixture_sha256=hashlib.sha256(Path(tests.__file__).read_bytes()).hexdigest(),meaning='Actual original ROM native root selector/16bit cubic parser/physics preflight only; new C0 asset binding remains pending fresh ROM'),indent=2)+'\n')
    raise SystemExit(0 if result.wasSuccessful()and not result.skipped else 1)


if __name__=='__main__':main()
