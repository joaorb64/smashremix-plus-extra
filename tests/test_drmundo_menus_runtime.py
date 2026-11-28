"""Prepared three actual-capture menu methods; no prospective stream fallback."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1] if HERE.parent.name == 'tests' else HERE.parents[3]
sys.path.insert(0, str(ROOT))
from scripts.drmundo import menu_compiled as M

CONFIG = None


@unittest.skipUnless(CONFIG, 'Requires this fresh matching menu --capture')
class MundoMenusCompiledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.proofs = M.configure(CONFIG)
        cls.table_rows = cls.player_rows = cls.dispatch_rows = None

    def test_01_actual217_File_payloads_all15_parameters_and_quiet_alias(self):
        type(self).table_rows = M.actual_tables(self.case)

    def test_02_actual12_initializers_full25_body_finite_holds_and_loop(self):
        type(self).player_rows = M.full_player(self.case)

    def test_03_actual_NULL_and_positive_dispatch_bounds_and_captured_RAW(self):
        for address in (0x80390580, 0x803905F4, 0x80390BE4, 0x80390C18, 0x80391E4C,
                0x80391E88, 0x803929D0, 0x803929D8, 0x803929DC, 0x803929E0):
            with self.assertRaises(ValueError):
                self.case.rom.word(address)
        type(self).dispatch_rows = M.positive_dispatch(self.case)


class Result(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.successful_ids = []
    def addSuccess(self, test):
        self.successful_ids.append(test.id())
        super().addSuccess(test)


if __name__ == '__main__':
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer lease required')
    parser = argparse.ArgumentParser()
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Fresh compiled menu receipt required')
    CONFIG = args.capture.resolve()
    # The class decorator is evaluated before CLI parsing; direct execution
    # explicitly enables this exact capture, with no discovery skip accepted.
    MundoMenusCompiledTests.__unittest_skip__ = False
    result = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(MundoMenusCompiledTests))
    passed = result.wasSuccessful() and result.testsRun == 3 and not result.skipped
    build = json.loads((CONFIG / 'build.json').read_text(encoding='utf-8-sig'))
    proof = dict(pass_all=passed, prototype_only=False, checks=result.testsRun,
        successful_ids=result.successful_ids, failures=len(result.failures), errors=len(result.errors), skips=len(result.skipped),
        tables=MundoMenusCompiledTests.table_rows if hasattr(MundoMenusCompiledTests, 'table_rows') else None,
        player=MundoMenusCompiledTests.player_rows if hasattr(MundoMenusCompiledTests, 'player_rows') else None,
        dispatch=MundoMenusCompiledTests.dispatch_rows if hasattr(MundoMenusCompiledTests, 'dispatch_rows') else None,
        rom_sha256=build['rom_sha256'], symbols_sha256=build['symbols_sha256'],
        fixture_sha256=hashlib.sha256(HERE.read_bytes()).hexdigest(),
        helper_sha256=hashlib.sha256(Path(M.__file__).read_bytes()).hexdigest(),
        actual_compiled_File_parameters_required=True, private_prospective_stream_fallback=False,
        resource_DObj_graphics_cache_service_boundaries=True, live_gameplay_verified=False)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(proof, indent=2) + '\n', encoding='utf-8', newline='\n')
    raise SystemExit(0 if passed else 1)
