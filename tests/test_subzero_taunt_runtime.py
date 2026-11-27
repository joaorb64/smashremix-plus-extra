"""Fresh own87 quiet-taunt binding/body, native input and registered cleanup."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.subzero.taunt_native_fixture import TauntNativeFixture, configure
from scripts.subzero import native_air_fixture as A
from scripts.subzero import probe_taunt_quiet as Q

CONFIG = None
O, FP = A.O, A.FP


@unittest.skipUnless(CONFIG, 'Requires one fresh own captured --capture')
class SubZeroTauntCompiledTests(TauntNativeFixture):
    @classmethod
    def setUpClass(cls):
        if CONFIG is None:
            raise unittest.SkipTest('Use explicit --capture for fresh compiled quiet TAUNT')
        configure(cls, CONFIG)
        A.verify_new_resident_text(cls())

    def test_01_actual_captured_File_BD_flags_callbacks_and_quiet_words(self):
        row = self.binding('TAUNT')
        self.assertTrue(row['actual_compiled_resource_only'])
        self.assertNotEqual(row['file'], 0x630)
        self.assertEqual(self.manifest['taunt_authoring']['natural_duration'], 60)
        self.assertEqual(self.manifest['taunt_authoring']['native_flag'], 60)
        for facing in (-1, 1):
            for factor in (.5, 2.):
                c = self.actor_taunt(facing, factor)
                self.enter(c)
                row = self.verify_taunt_body(c, 0)
                self.size_initial_rows.append(dict(initial_facing=facing, optional_Size_factor=factor,
                    actual_TopN_scale=[c.float_at(A.TOP + off) for off in (0x40, 0x44, 0x48)], actual_native_body_joints=25,
                    actual_initial_local741_FK_error_default_native=row['actual741_FK_error_native'],
                    no_full_optional_Size_clock_world_or_contact_bank_claim=True))

    def test_02_real_initializer_full61_body_natural_Idle_and_no_private_stream(self):
        for facing in (-1, 1):
            c = self.actor_taunt(facing)
            c.write(FP + 0x180, 0x7E)
            self.enter(c)
            for tick in range(61):
                if tick:
                    self.advance(c)
                row = self.verify_taunt_body(c, tick)
                self.assertEqual(c.read(FP + 0x44), facing & 0xFFFFFFFF)
                self.assertAlmostEqual(c.float_at(A.TOP + 0x34), facing * math.pi / 2, places=5)
                row['actual_TopN_yaw'] = c.float_at(A.TOP + 0x34)
                self.assertEqual(row['flag1'], int(tick >= 60))
                if tick:
                    action = c.read(FP + 0x24)
                    self.assertEqual(action, 0xBD)
                    c.run(self.rom.word(self.record(action) + 4), a0=O, limit=300000)
                row['status_after_actual_current_Main'] = c.read(FP + 0x24)
                row['initial_facing'] = facing
                self.taunt_rows.append(row)
            self.assertEqual((c.read(FP + 0x24), c.float_at(O + 0x78)), (0xA, 0.))
            self.natural_end_rows.append(dict(initial_facing=facing, actual_end_update=60, status=0xA, next_clock=0.))
            self.assertEqual((c.actual_taunt_reset_stores[0]['flag1_before'], c.actual_taunt_reset_stores[0]['flag1_after']), (0x7E, 0))

    def test_03_each_native_AFTER60_call_and_186_actual_predicates_plus_broken_shield(self):
        for facing in (-1, 1):
            c = self.actor_taunt(facing)
            self.enter(c)
            c.write(FP + 0x1B4, 0x8000, 2)
            c.write(FP + 0x1B8, 0x2000, 2)
            requests = []

            def catch(cpu):
                self.assertEqual(cpu.r[4], O)
                requests.append('catch')

            def guard(cpu):
                self.assertEqual((cpu.r[4], cpu.r[5]), (O, 0))
                requests.append('guard')

            c.traps[0x80149BA8], c.traps[0x80148BFC] = catch, guard
            for tick in range(62):
                if tick:
                    self.advance(c)
                flag = c.read(FP + 0x180)
                self.assertEqual((flag, c.read(FP + 0x34)), (int(tick >= 60), 55))
                for name, held, tap, expected in (('none', 0, 0, []), ('guard', 0x2000, 0, ['guard']), ('catch', 0x2000, 0x8000, ['catch'])):
                    requests.clear()
                    c.write(FP + 0x1BC, held, 2)
                    c.write(FP + 0x1BE, tap, 2)
                    c.run(self.rom.word(self.record(0xBD) + 8), a0=O, limit=100000)
                    self.assertEqual(requests, expected if flag else [])
                    self.assertEqual(c.read(FP + 0x24), 0xBD)
                    self.input_rows.append(dict(initial_facing=facing, native_player_update=tick,
                        input=name, flag1=flag, shield_health=55,
                        native_body_clock=c.float_at(O + 0x78), actual_requests=requests.copy(),
                        current_Main_intentionally_omitted_for_predicate_unit=True,
                        successful_catch_guard_status_constructors_are_boundary=True))
                if tick == 60:
                    c.write(FP + 0x34, 0)
                    c.write(FP + 0x1BC, 0x2000, 2)
                    c.write(FP + 0x1BE, 0, 2)
                    requests.clear()
                    c.run(self.rom.word(self.record(0xBD) + 8), a0=O, limit=100000)
                    self.assertEqual((requests, c.read(FP + 0x180)), ([], 1))
                    self.zero_health_rows.append(dict(initial_facing=facing, native_player_update=60, shield_health=0,
                        actual_requests=[], flag1=1, actual_native_broken_shield_rejection=True))
                    c.write(FP + 0x34, 55)

    def test_04_real_ICE_registered_cleanup_NULL_dispatch_and_reentry_reset(self):
        c = self.actor_taunt()
        c.run(self.labels['SubZeroIce.initial_ground_'], a0=O, limit=300000)
        c.float_at(O + 0x78, 1.)  # preceding ICE has no AFTER60 program
        c.run(self.labels['SubZeroIce.main_'], a0=O, limit=300000)
        self.assertEqual((c.read(FP + 0x180), c.read(FP + 0x184), c.read(FP + 0xA0C)),
            (1, 0x535A4943, self.labels['SubZeroIce.cleanup_']))
        self.enter(c)
        cleanup = c.quiet_requests[-1]['cleanup']
        self.assertEqual((cleanup['actual_registered_proc_status'], cleanup['proc_status_after'], cleanup['owned_token'], cleanup['motion_flag1']), (self.labels['SubZeroIce.cleanup_'], 0, 0, 0))
        self.reset_rows.append(dict(group='real_ICE_NEWstore_registered_cleanup_before_actual_TAUNT', **cleanup))
        cold = []
        for tick in range(4):
            if tick:
                self.advance(c)
            cold.append((c.read(FP + 0x86C), c.read(FP + 0x868), c.read(FP + 0x180)))
        # An explicit nonzero flag control, not a pretend parser clock60.
        # Case03 independently proves the real native event flag at60.
        c.write(FP + 0x180, 1)
        before = Q.fp_bytes(c)
        c.run(self.labels['SubZeroIce.main_'], a0=O, limit=300000)
        self.assertEqual(Q.fp_bytes(c), before)
        null = self.registered_cleanup(c)
        self.assertEqual(Q.fp_bytes(c), before)
        self.assertEqual(null['actual_registered_proc_status'], 0)
        self.reset_rows.append(dict(group='NULL_dispatch_preserves_full_FP_C00',
            nonzero_flag_is_explicit_control_not_animation_clock=True,
            unregistered_old_ICE_Main_is_explicit_adversarial_control_only=True,
            stale_ICE_Main_preserved_full_current_TAUNT_FP=True, **null))
        self.enter(c)
        again = []
        for tick in range(4):
            if tick:
                self.advance(c)
            again.append((c.read(FP + 0x86C), c.read(FP + 0x868), c.read(FP + 0x180)))
        self.assertEqual(again, cold)
        self.assertEqual((len(c.actual_taunt_reset_stores), c.actual_taunt_reset_stores[-1]['flag1_before'], c.actual_taunt_reset_stores[-1]['flag1_after']), (2, 1, 0))
        self.reset_rows.append(dict(group='real_TAUNT_reentry_resets_flag_and_exact_prefix', cold=cold, reentry=again))


class MarkedResult(unittest.TextTestResult):
    def addSuccess(self, test):
        super().addSuccess(test)
        self.case_marks.append(dict(id=test.id(), outcome='ok'))

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.case_marks.append(dict(id=test.id(), outcome='failure'))

    def addError(self, test, err):
        super().addError(test, err)
        self.case_marks.append(dict(id=test.id(), outcome='error'))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.case_marks.append(dict(id=test.id(), outcome='skip', reason=reason))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.case_marks = []


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease only')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args, rest = parser.parse_known_args()
    if args.output.exists():
        raise FileExistsError('Preserve every fresh compiled taunt attempt')
    global CONFIG
    CONFIG = args.capture.resolve()
    SubZeroTauntCompiledTests.__unittest_skip__ = False
    SubZeroTauntCompiledTests.__unittest_skip_why__ = ''
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(SubZeroTauntCompiledTests)
    result = unittest.TextTestRunner(verbosity=2, resultclass=MarkedResult).run(suite)
    cls = SubZeroTauntCompiledTests
    passed = result.wasSuccessful() and (result.testsRun, len(result.skipped)) == (4, 0)
    rows = {name: getattr(cls, name, []) for name in ('binding_rows', 'taunt_rows', 'input_rows', 'reset_rows', 'zero_health_rows', 'sound_rows', 'size_initial_rows', 'natural_end_rows')}
    if passed:
        passed = (len(rows['taunt_rows']), len(rows['input_rows']), len(rows['reset_rows']), len(rows['zero_health_rows']), len(rows['sound_rows']), len(rows['size_initial_rows']), len(rows['natural_end_rows'])) == (122, 372, 3, 2, 0, 4, 2)
    if passed:
        passed = ({(row['initial_facing'], row['resource_tick']) for row in rows['taunt_rows']} == {(facing, tick) for facing in (-1, 1) for tick in range(61)}
            and {(row['initial_facing'], row['native_player_update'], row['input']) for row in rows['input_rows']} == {(facing, tick, name) for facing in (-1, 1) for tick in range(62) for name in ('none', 'guard', 'catch')}
            and {(row['initial_facing'], row['optional_Size_factor']) for row in rows['size_initial_rows']} == {(facing, factor) for facing in (-1, 1) for factor in (.5, 2.)})
    report = dict(pass_all=passed, checks=result.testsRun, skips=len(result.skipped),
        failures=len(result.failures), errors=len(result.errors), case_marks=result.case_marks,
        actual_capture=getattr(cls, 'actual_new_captured_ROM', None), **rows,
        helper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        prototype_parameter_or_File_substitution=False, no_audible_or_live_scheduler_acceptance=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    raise SystemExit(0 if passed else 1)


if __name__ == '__main__':
    main()
