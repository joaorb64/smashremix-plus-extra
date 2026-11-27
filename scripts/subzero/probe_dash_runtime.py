"""Execute actual qualified own ROM hidden TransN/cubic/physics before new installation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest
ROOT = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from tests import test_subzero_dash_runtime as tests


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use the existing shared heavy lease')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True); parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True); args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Preserve prior counterexamples')
    tests.ice.ROM = str(args.capture.resolve()/'ssb64asm_extra.z64'); tests.ice.SYMBOLS = str(args.capture.resolve()/'logfile.log')
    tests.PROTOTYPE = args.study_dir.resolve(); tests.SubZeroDashCompiledTests.__unittest_skip__ = False
    names = ['test_actual_hidden_selector_reuse_detach_eject_and_lock_clear', 'test_actual_cubic_carrier_and_native_physics_once_both_facings_sizes']
    result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(tests.SubZeroDashCompiledTests(n) for n in names))
    report = dict(tests_run=result.testsRun, errors=len(result.errors), failures=len(result.failures), skips=len(result.skipped), pass_all=result.wasSuccessful() and not result.skipped,
                  fixture_sha256=hashlib.sha256(Path(tests.__file__).read_bytes()).hexdigest(), native_root_trace=getattr(tests.SubZeroDashCompiledTests,'native_root_trace',[]),
                  boundary='Original captured own ROM engine selector/cubic/physics only; new C0 source/resource binding still needs a fresh build')
    args.output.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    raise SystemExit(0 if report['pass_all'] else 1)


if __name__ == '__main__':
    main()
