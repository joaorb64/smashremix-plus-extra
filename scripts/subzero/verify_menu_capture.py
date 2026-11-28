"""UNEXECUTED three fresh95 menu checks, outside unit discovery.

Actual captured File/table/END addresses replace every prototype parameter and
resource. Native methods are reused, not the old6874 setup. The normal builder
runs the preserved UI3/72draw/NULL2, Freeze, old kit, heap and boot on THIS same
capture separately. No native screen scheduler, audio or GPU acceptance.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from scripts.subzero import native_air_fixture as A
from scripts.subzero import probe_menu_reference as P
from scripts.subzero import probe_menu_owned_v4 as Q
from scripts.subzero.menu_contract import outer_guard, sha, read, SOURCE
from scripts.subzero.menu_data import MENU
from scripts.subzero.menu_file_contract import verify_current_menu_files
from scripts.blitz_humanoid.animation import decode_tracks
from tests.blitz_mips import word_float

O, FP, TOP = A.O, A.FP, A.TOP
CONFIG = None


class FreshMenuCase(Q.Case):
    def binding(self, slot, action=None):
        # This reads the actual fresh menu row and actual File table. It never
        # calls Q.binding's local source buffer/temporary QUIET implementation.
        row = P.Case.binding(self, slot, action)
        if slot.startswith('MENU_'):
            self.assertIsNotNone(row['file'])
            self.assertEqual((row['flags'], A.MOTION + row['command']),
                (1, self.labels['SubZeroMenuData.quiet']))
        return row

    def load(self, c, slot, action=None, start=0., rate=1.):
        P.Case.load(self, c, slot, action, start, rate)
        if slot.startswith('MENU_'):
            index = int(slot[5:])
            self.assertEqual(c.read(FP + 0x198), 1)
            self.assertEqual(c.read(self.labels['SubZeroMenuData.quiet']), 0)
            c.menu_loads[-1].update(actual_fresh_File=True,
                actual_compiled_command=self.labels['SubZeroMenuData.quiet'],
                actual_source_sha256=SOURCE, temporary_prototype_resource_used=False)

    def menu_actor(self, facing=1):
        # Necessary cold actor construction, not a repeated air route bank.
        c = self.actor('IDLE', facing)
        c.write(FP + 0x20, 3)
        c.menu_loads, c.menu_services, c.menu_status_requests = [], [], []

        def status(cpu):
            index = cpu.r[5] - 0x10000
            self.assertIn(index, range(6))
            self.assertEqual(cpu.r[4], O)
            start, rate = word_float(cpu.r[6]), word_float(cpu.r[7])
            preserve = cpu.read(cpu.r[29] + 0x10)
            self.assertEqual((start, rate, preserve), (0., 1., 0))
            cpu.menu_status_requests.append(dict(status=cpu.r[5], start=start,
                rate=rate, preserve=preserve))
            self.load(cpu, 'MENU_' + str(index), cpu.r[5], start, rate)

        def color(cpu):
            self.assertEqual((cpu.r[4], cpu.r[31]), (O, 0x803905A4))
            cpu.menu_services.append(dict(kind='color_output_device_boundary',
                clock=cpu.float_at(O + 0x78)))

        def unexpected_sound(cpu):
            raise AssertionError('Quiet compiled END must not reach sound IO: ' +
                str((hex(cpu.r[31]), cpu.r[4])))

        c.traps[0x800E6F24] = status
        c.traps[0x800E11C8] = color
        c.traps[0x800269C0] = unexpected_sound
        return c


def verify_readonly(case):
    A.verify_new_resident_text(case)
    hook = case.labels['Sonic.handle_select_anim_']
    for lo, hi, expected in P.CODE_DATA:
        raw = bytearray(case.rom.block(lo, hi - lo))
        if lo == 0x80390584:
            # One relocated J target is permitted only after matching the
            # actual fresh label. All other text/data bytes remain exact.
            case.assertEqual(case.rom.word(0x803905DC), 0x08000000 | ((hook >> 2) & 0x3FFFFFF))
            case.assertEqual(case.rom.word(0x803905E0), 0)
            # The prior verified template is read from its embedded immutable
            # reference header, not an old ROM or a shared build fallback.
            reference = case.menu_view['records']['native_reference']
            expected_word = reference['actual_existing_Sonic_hook']
            struct.pack_into('>I', raw, 0x803905DC - lo, 0x08000000 | ((expected_word >> 2) & 0x3FFFFFF))
        case.assertEqual(hashlib.sha256(raw).hexdigest(), expected)
    for denied in (0x80390580, 0x803905F4, 0x80390BE4, 0x80390C18,
            0x80391E4C, 0x80391E88, 0x803929D0, 0x803929E0):
        with case.assertRaises(ValueError):
            P.MenuRom.offset(denied)
    for address, word in ((0x803905A8, 0x8DE209D4), (0x803905AC, 0x50400004),
            (0x803905B4, 0x0040F809), (0x803905B8, 0x8FA40020)):
        case.assertEqual(case.rom.word(address), word)


class SubZeroMenuCompiledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.capture = CONFIG.capture.resolve()
        cls.build = read(cls.capture / 'build.json')
        cls.package = cls.capture / 'source-inputs'
        cls.view = outer_guard(cls.package)
        cls.before = {name: sha(cls.package / name) for name in
            set(cls.view['current95_manifest']['files']) | {'export-manifest.json'}}
        canonical = ROOT / 'extra_characters/SubZero'
        outer_guard(canonical)
        if len(cls.before) != 95 or any(sha(canonical / name) != value for name, value in cls.before.items()):
            raise ValueError('Same actual captured/current95 RAW subject required')
        cls.canonical_before = dict(cls.before)
        cls.case = FreshMenuCase()
        A.configure_air(type(cls.case), cls.capture)
        case = cls.case
        case.rom = P.MenuRom(cls.build['captured_rom'])
        case.menu_view = cls.view
        verify_readonly(case)
        cls.file_proof = verify_current_menu_files(cls.capture, case.rom, case.labels, case.table)
        case.menu_rows = cls.file_proof['actual_menu_rows']
        case.source_slot = {index: slot for slot, spec in MENU.items() for index in spec['slots']}
        case.owned_binary = {slot: bytes(case.table[case.menu_rows[spec['slots'][0]]['file']].extract('data'))
            for slot, spec in MENU.items()}
        case.owned_tracks = {slot: decode_tracks(binary, 26) for slot, binary in case.owned_binary.items()}
        cls.states, cls.results = {}, {}

    def test_01_actual62_Files15_parameters_six_quiet_owned_rows_alias_and_protected9(self):
        case = self.case
        self.assertEqual((self.file_proof['actual_resource_count'], self.file_proof['actual_animation_count']), (62, 59))
        self.assertTrue(self.file_proof['actual_six_owned_menu_rows'])
        self.assertTrue(self.file_proof['unchanged_nine_menu_rows'])
        self.assertTrue(self.file_proof['old54_File_bytes_exact'])
        own = case.struct
        actual = {}
        for name, file_id in (('main.bin', case.rom.word(own)), ('character.bin', case.rom.word(own + 0xC))):
            binary = bytes(case.table[file_id].extract('data'))
            self.assertEqual(binary, (self.capture / 'package' / name).read_bytes())
            actual[name] = dict(actual_File=file_id, sha256=hashlib.sha256(binary).hexdigest())
        cls_result = dict(actual_File_parameters=self.file_proof,
            actual_same_capture_processed_Main_model=actual,
            same_capture_UI_CSS_LUT_72draw_NULL2_required_separately=True,
            no_prototype_File_ID_or_buffer_accepted=True)
        self.results['actual_bindings'] = cls_result

    def test_02_actual12_initializers695_fullbank_body_clocks_and_other_facing6_initials(self):
        case = self.case
        banks, initials = [], []
        self.results['initializers'] = initials
        self.results['body_banks'] = banks
        for facing in (1, -1):
            for index in range(6):
                slot, spec = case.source_slot[index], MENU[case.source_slot[index]]
                c = case.menu_actor(facing)
                c.r[5] = 0x10000 + index
                c.run(0x803905CC, a0=O, limit=300000)
                row = case.verify_owned_pose(c, index, 0)
                self.assertAlmostEqual(row['actual_TopN_yaw'], facing * math.pi / 2, places=5)
                initials.append(dict(initial_facing=facing, slot=index, **row))
                self.assertTrue(all(load['actual_fresh_File'] and not load['temporary_prototype_resource_used'] for load in c.menu_loads))
                if facing == -1:
                    continue
                clocks, prefix = [], []
                bank = dict(slot=index, source_slot=slot, clocks=clocks, complete=False)
                banks.append(bank)
                maximum_updates = 3 if index == 4 else spec['duration'] + 3
                for update in range(maximum_updates + 1):
                    if update:
                        c.run(0x80390584, a0=O, limit=300000)
                    tick = update if update <= spec['duration'] else (update - spec['duration'] if spec['loop'] else spec['duration'])
                    row = case.verify_owned_pose(c, index, tick)
                    expected_clock = update % spec['duration'] if spec['loop'] else (update if update < spec['duration'] else 0)
                    observation = dict(update=update, native_clock=c.float_at(O + 0x78),
                        expected_native_clock=float(expected_clock), body_and_clock_assertions_passed=False,
                        logical_source_EOF_duplicate=spec['loop'] and update==spec['duration'], **row)
                    clocks.append(observation)
                    self.assertEqual(c.float_at(O + 0x78), float(expected_clock))
                    observation['body_and_clock_assertions_passed'] = True
                    if update <= 3:
                        prefix.append(hashlib.sha256(b''.join(c.read(A.NODES + joint * 0x100 + offset).to_bytes(4, 'big')
                            for joint in range(25) for offset in A.TRS)).hexdigest())
                if index == 4:
                    self.assertEqual(prefix, banks[3]['first_four_body_word_hashes'])
                    self.assertEqual(case.menu_rows[3] | {'slot': 4}, case.menu_rows[4])
                bank.update(first_four_body_word_hashes=prefix, full_resource_clock_bank=index != 4,
                    actual_fresh_loads=c.menu_loads, actual_services=c.menu_services, complete=True)
                self.states[index] = c
        ticks = {(bank['source_slot'], row['resource_tick']) for bank in banks if bank['full_resource_clock_bank'] for row in bank['clocks']}
        self.assertEqual(ticks, {(slot, tick) for slot, spec in MENU.items() for tick in range(spec['duration'] + 1)})
        self.assertEqual((len(initials), sum(len(bank['clocks']) for bank in banks), len(ticks)), (12, 695, 676))
        self.results['actual_body_clock_rows'] = 695
        self.results['actual_source_resource_sample_labels'] = 676
        self.results['single_cycle_timed_samples_omitting_two_loop_EOF_labels'] = 674
        self.results['sample_labels_are_not_distinct_geometric_poses_or_native_clock_values'] = True
        self.results['actual_12_initializers_plus_full695_and_supplemental6_initial_observations'] = True

    def test_03_real_NULL_held_terminal_positive_callback_reentry_and_readonly_boundaries(self):
        case = self.case
        self.assertEqual(set(self.states), set(range(6)), 'Prior actual complete banks required')
        nulls = []
        for index in (1, 2, 3):
            c = self.states[index]
            before = bytes(c.read(FP + offset, 1) for offset in range(0xC00))
            c.run(0x80390584, a0=O, limit=300000)
            row = case.verify_owned_pose(c, index, 120)
            self.assertEqual((c.read(FP + 0x9D4), c.float_at(O + 0x78)), (0, 0.))
            nulls.append(dict(slot=index, real_screen_update_NULL_held_terminal=True,
                prior_FP_sha256=hashlib.sha256(before).hexdigest(), **row))
        c = self.states[1]
        calls = []
        def callback(cpu):
            self.assertEqual(cpu.r[4], O)
            calls.append(dict(argument=cpu.r[4], native_clock=cpu.float_at(O + 0x78)))
        c.write(FP + 0x9D4, P.CALLBACK)
        c.traps[P.CALLBACK] = callback
        c.run(0x80390584, a0=O, limit=300000)
        self.assertEqual(len(calls), 1)
        # This positive control deliberately sets proc_update non-NULL; check
        # body TRS directly rather than calling the helper's NULL assertion.
        case.verify_pose(c, 'MENU_1', 120)
        c.r[5] = 0x10004
        c.run(0x803905CC, a0=O, limit=300000)
        reentry = case.verify_owned_pose(c, 4, 0)
        self.assertEqual(c.read(FP + 0x9D4), 0)
        c.run(0x80390584, a0=O, limit=300000)
        case.verify_owned_pose(c, 4, 1)
        self.assertEqual(len(calls), 1)
        verify_readonly(case)
        self.results['NULL_positive_reentry'] = dict(actual_NULL_held_controls=nulls,
            optional_callback_positive_control=calls, callback_is_explicit_fixture_control_not_new_menu_callback=True,
            actual_reentry_selected4_new_File_and_NULL_descriptor=reentry,
            real_reentry_initializer_is_one_supplemental_control_not_part_of_bank12=True,
            no_automatic_gameplay_Idle_transition_claimed=True,
            no_screen_scheduler_or_GPU_acceptance=True)

    @classmethod
    def tearDownClass(cls):
        for package in (cls.package, ROOT / 'extra_characters/SubZero'):
            if any(sha(package / name) != expected for name, expected in cls.before.items()):
                raise AssertionError('Actual immutable fresh95/current95 input changed')


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease only')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    global CONFIG
    CONFIG = parser.parse_args()
    if CONFIG.output.exists():
        raise FileExistsError('Preserve every fresh menu counterexample')
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(SubZeroMenuCompiledTests))
    passed = result.wasSuccessful() and result.testsRun == 3 and not result.skipped
    report = dict(pass_all=passed, checks=result.testsRun, skips=len(result.skipped), failures=len(result.failures), errors=len(result.errors),
        helper_sha256=sha(__file__), actual_capture=str(CONFIG.capture.resolve()),
        results=getattr(SubZeroMenuCompiledTests, 'results', {}),
        prototype_resources_or_parameters_accepted=False, source_TOTAL2_and_motion2_bounds_unchanged=True,
        same_capture_UI72_NULL2_Freeze_heap_boot_and_prior120_required=True,
        actual_menu_screen_GPU_or_live_play_acceptance=False)
    CONFIG.output.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    raise SystemExit(0 if passed else 1)


if __name__ == '__main__':
    main()
