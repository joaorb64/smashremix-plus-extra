"""A warning must neither erase a passed case nor conceal a failed receipt."""
from pathlib import Path
import tempfile
import unittest

from scripts.unittest_success_log import parse_text, read_successful_cases

START = 'test_one (pkg.Case.test_one) ... '
SECOND = 'test_two (pkg.Case.test_two) ... ok\n'
WARNING = 'C:\\work\\helper.py:66: DeprecationWarning: old API\n  pixels = image.getdata()\n'
END = '\n----------------------------------------------------------------------\nRan 2 tests in 0.123s\n\nOK\n'
NORMAL = START + 'ok\n' + SECOND + END
INTERRUPTED = START + WARNING + 'ok\n' + SECOND + END


class SuccessfulTestLogTests(unittest.TestCase):
    def test_inline_and_warning_interrupted_cases_have_same_identity(self):
        ordinary = parse_text(NORMAL, 2)
        split = parse_text(INTERRUPTED, 2)
        self.assertEqual(ordinary['full_ids'], split['full_ids'])
        self.assertEqual(split['warnings'][0]['case_id'], 'Case.test_one')
        self.assertFalse(split['warnings'][0]['suite_setup'])

    def test_suite_warnings_are_explicit_and_do_not_own_test_successes(self):
        prefix = ('C:\\work\\model.py:136: ResourceWarning: unclosed file\n'
                  '  main = open(path).read()\n'
                  'ResourceWarning: Enable tracemalloc to get the object allocation traceback\n')
        parsed = parse_text(prefix + NORMAL, 2)
        self.assertTrue(parsed['warnings'][0]['suite_setup'])
        self.assertIsNone(parsed['warnings'][0]['case_id'])
        self.assertEqual(len(parsed['events']), 2)

    def test_warning_between_classes_is_not_a_missing_test(self):
        log = START + 'ok\n' + WARNING + SECOND + END
        self.assertEqual(parse_text(log, 2)['case_ids'], ['Case.test_one', 'Case.test_two'])

    def test_damaged_runs_cannot_supply_complete_successes(self):
        bad = {
            'missing_success': INTERRUPTED.replace('ok\n' + SECOND, SECOND, 1),
            'duplicate_start': NORMAL.replace(SECOND, START + 'ok\n'),
            'duplicate_normalized_id': NORMAL.replace('pkg.Case.test_two', 'other.Case.test_one').replace('test_two (', 'test_one ('),
            'orphan_success': 'ok\n' + NORMAL,
            'repeated_success': NORMAL.replace('ok\n', 'ok\nok\n', 1),
            'failure': NORMAL.replace('... ok', '... FAIL', 1),
            'error': NORMAL.replace('... ok', '... ERROR', 1),
            'skip': NORMAL.replace('... ok', "... skipped 'unavailable'", 1),
            'expected_failure': NORMAL.replace('... ok', '... expected failure', 1),
            'unexpected_success': NORMAL.replace('... ok', '... unexpected success', 1),
            'second_summary': NORMAL + 'Ran 2 tests in 0.123s\nOK\n',
            'second_OK': NORMAL + 'OK\n',
            'no_summary': NORMAL.replace('Ran 2 tests in 0.123s\n', ''),
            'no_OK': NORMAL.removesuffix('OK\n'),
            'wrong_count': NORMAL.replace('Ran 2 tests', 'Ran 3 tests'),
            'malformed_time': NORMAL.replace('0.123s', 'nans'),
            'summary_skips': NORMAL.replace('\nOK\n', '\nOK (skipped=1)\n'),
            'summary_failure': NORMAL.replace('\nOK\n', '\nFAILED (failures=1)\n'),
            'unknown_diagnostic': INTERRUPTED.replace('  pixels = image.getdata()', 'unknown output'),
            'traceback': INTERRUPTED.replace('  pixels = image.getdata()', 'Traceback (most recent call last)'),
            'indented_traceback': INTERRUPTED.replace('  pixels = image.getdata()', '  Traceback (most recent call last)'),
            'indented_error': INTERRUPTED.replace('  pixels = image.getdata()', '  ERROR: invalid fixture'),
            'indented_start': INTERRUPTED.replace('  pixels = image.getdata()', '  ' + SECOND.strip()),
            'stale_warning_continuation': WARNING + START + 'ok\n  unknown output\n' + SECOND + END,
            'mismatched_method': NORMAL.replace('pkg.Case.test_one', 'pkg.Case.test_wrong'),
            'post_summary_case': NORMAL + SECOND,
        }
        for name, log in bad.items():
            with self.subTest(name=name), self.assertRaises(ValueError):
                parse_text(log, 2)

    def test_declared_case_set_and_expected_count_are_required(self):
        with self.assertRaises(ValueError):
            parse_text(NORMAL, 3)
        with self.assertRaises(ValueError):
            parse_text(NORMAL, 2, ['Case.test_one', 'Case.test_missing'])

    def test_file_reader_accepts_UTF8_BOM_and_rejects_empty_suite(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'run.log'
            path.write_text(INTERRUPTED, encoding='utf-8-sig')
            self.assertEqual(read_successful_cases(path), ['pkg.Case.test_one', 'pkg.Case.test_two'])
            path.write_text('Ran 0 tests in 0.000s\nOK\n')
            with self.assertRaises(ValueError):
                read_successful_cases(path)

    def test_saved_actual_120_case_logs_parse_without_replaying_tests(self):
        capture = Path(__file__).resolve().parents[1] / 'artifacts/subzero/builds/20261128-054123-055594'
        if not capture.exists():
            self.skipTest('Saved actual execution logs remain local')
        cases = []
        for name, count in (('focused-tests.stderr.log', 95), ('motions-runtime.stderr.log', 6),
                            ('air-runtime.stderr.log', 8), ('taunt-runtime.stderr.log', 4),
                            ('head-UI-data.stderr.log', 4), ('head-UI-native-retry-v1/stderr.log', 3)):
            ids = read_successful_cases(capture / name)
            self.assertEqual(len(ids), count)
            cases.extend('.'.join(value.split('.')[-2:]) for value in ids)
        self.assertEqual(len(cases), 120)
        self.assertEqual(len(set(cases)), 120)


if __name__ == '__main__':
    unittest.main()
