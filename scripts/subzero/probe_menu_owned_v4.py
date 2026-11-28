"""UNEXECUTED prospective five-resource menu player on own qualified6874.

Actual saved07b native buffers and flag1 run through the real selector, loader,
25-body player, screen setter/Sonic hook and NULL dispatcher. These are local
prospective resources, not newly compiled File entries. Fresh95 File and body
qualification remains required after integration; no native UI/GPU claim.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import numpy as np
from scripts.subzero import native_air_fixture as A
from scripts.subzero import probe_menu_reference as P
from scripts.subzero.menu_data import MENU, reference_guard
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.subzero.native_specials import local

BASE = ROOT / 'artifacts/subzero/presentation-next-20261127'
ROM = '6874c45f14439c993f31564793461757fd21fa438ac8bbd758f4e33956026bf3'
SYMBOLS = '4659dbd0b027ecef226e4cb91a26a039a398920b5924ab20aedc8360ae5dd228'
QUALIFICATION = 'f073dfa57d010442a9f9d431220f70d19a1c40272ff202aa78c043d24256ff00'
SOURCE = '07b89a5285c080117075699eab6b1afdbc4a2b8fe631dffa78d27318b2fc668e'
AUTHOR = 'd2d727e36876342d60c6dde5781e08ce1a2f9be4fd1a16631288be70c30ab6a5'
AUDIT = '70b4a766a5ab6de9e88efc9de87b0471b47e7baaf4e9ce80c510f240943c3657'
REFERENCE = '508403eb0a0a4cb0318a0001a188e331828e9cd608efdda909ede255c2356c2c'
QUIET = 0x81760000  # four-byte local source END command, not a compiled symbol
O, FP, TOP = A.O, A.FP, A.TOP


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


class Case(P.Case):
    def binding(self, slot, action=None):
        if not slot.startswith('MENU_'):
            return super().binding(slot, action)
        index = int(slot[5:])
        self.assertIn(index, range(6))
        self.assertIn(action, (None, 0x10000 + index))
        name = self.source_slot[index]
        binary = self.owned_binary[name]
        self.binding_rows.append(dict(slot=index, source_slot=name, prospective_flags=1,
            actual_original_native_file=self.menu_rows[index]['file'],
            prospective_native_sha256=hashlib.sha256(binary).hexdigest(),
            actual_installed_new_File_claimed=False))
        return dict(slot=slot, action=0x10000 + index, index=index,
            file=None, command=QUIET - A.MOTION, flags=1, binary=binary,
            actual_compiled_resource_only=False, declared_local_source_buffer=True)

    def body_tracks(self, slot):
        if slot.startswith('MENU_'):
            return self.owned_tracks[self.source_slot[int(slot[5:])]]
        return super().body_tracks(slot)

    def load(self, c, slot, action=None, start=0., rate=1.):
        if not slot.startswith('MENU_'):
            return super().load(c, slot, action, start, rate)
        index = int(slot[5:])
        descriptor = 0x80390BE8 + index * 8
        status, callback = self.rom.word(descriptor), self.rom.word(descriptor + 4)
        self.assertEqual((status, callback, c.read(FP + 0x20)), (0x10000 + index, 0, 3))
        c.map(QUIET, bytes(4))
        A.AirNativeFixture.load(self, c, slot, action, start, rate)
        c.write(FP + 0x9D4, callback)  # same declared SetStatus bookkeeping as reference
        self.assertEqual(c.read(FP + 0x198), 1)
        c.menu_loads.append(dict(slot=index, status=status, proc_update=callback,
            source_descriptor=descriptor, local_source_command=QUIET,
            prospective_flags=1, new_compiled_File_claimed=False))

    def verify_owned_pose(self, c, index, tick):
        slot = 'MENU_' + str(index)
        self.verify_pose(c, slot, tick)
        tracks = self.body_tracks(slot)
        world, expected = {}, {}
        top = np.asarray(local(tuple(c.float_at(TOP + off) for off in A.TRS)))
        for joint in self.profile['joints'][:25]:
            i, parent = joint['index'], joint['parent']
            matrix = np.asarray(local(unpack_pose(tracks[i].sample(tick))))
            world[i] = matrix if parent is None else world[parent] @ matrix
            if i in self.clouds:
                composed = top @ world[i]
                expected[i] = self.clouds[i] @ composed[:3, :3].T + composed[:3, 3]
        actual = self.world(c)
        delta = max(float(np.linalg.norm(actual[i] - expected[i], axis=1).max()) for i in expected)
        self.assertLessEqual(delta, .03, 'Native CPU matrix arithmetic only; unchanged source TOTAL2 is separate')
        self.assertEqual((c.read(FP + 0x24), c.read(FP + 0x9D4), c.read(FP + 0x198)), (0x10000 + index, 0, 1))
        for engine_root in (1, 2, 3):
            self.assertEqual(c.read(FP + 0x8E8 + engine_root * 4), 0)
        return dict(resource_tick=tick, actual741_FK_error_native=delta,
            actual_TopN_yaw=c.float_at(TOP + 0x34), actual_flag1=c.read(FP + 0x198),
            actual_selected741_displays_and_texture_flags_unchanged=True)


def prepare(case, capture, study):
    build = read(capture / 'build.json')
    if sha(build['captured_rom']) != ROM or sha(build['symbols']) != SYMBOLS or sha(capture / 'taunt-qualification.json') != QUALIFICATION:
        raise ValueError('Only own actually113-qualified6874 supplies this prospective player')
    if sha(A.__file__) != 'ddb24d5dccb2230f325512c72416560738ebb94ce46c4f268b5b824aca120508' or sha(P.__file__) != '1b3e25abe104a79a49ab80d095e8337a920124c4b7af602fca694bd228b935eb':
        raise ValueError('Exact executed own full25 and native-menu methods required')
    author_path, audit_path = study / 'authoring.json', study / 'audit-v1/source-native-menu-audit.json'
    if sha(study / 'subzero-menu.blend') != SOURCE or sha(author_path) != AUTHOR or sha(audit_path) != AUDIT:
        raise ValueError('Exact saved source/strict2689 menu evidence required')
    author, audit = read(author_path), read(audit_path)
    if not audit['pass_all'] or audit['violations'] or audit['maxima']['motion'] > 2 or audit['maxima']['evaluated'] > 2 or not author['all54_old_source_Actions_native_reexports_and87_RAW_exact']:
        raise ValueError('Do not replace unchanged Sub-Zero BOTH2/source preservation with CPU bounds')
    A.configure_air(type(case), capture)
    case.rom = P.MenuRom(build['captured_rom'])
    A.verify_new_resident_text(case)
    for lo, hi, expected in P.CODE_DATA:
        case.assertEqual(hashlib.sha256(case.rom.block(lo, hi - lo)).hexdigest(), expected)
    for denied in (0x80390580, 0x803905F4, 0x80390BE4, 0x80390C18, 0x80391E4C, 0x80391E88, 0x803929D0, 0x803929E0):
        with case.assertRaises(ValueError):
            P.MenuRom.offset(denied)
    if sha(BASE / 'menu-reference-source-v1/scsubsysfighter.c') != P.PRIMARY or sha(BASE / 'menu-reference-source-v1/ftdef.h') != P.PRIMARY_DEFS:
        raise ValueError('Actual primary screen lifecycle/role definitions differ')
    hook = case.labels['Sonic.handle_select_anim_']
    case.assertEqual([case.rom.word(0x803905DC), case.rom.word(0x803905E0)], [0x08000000 | ((hook >> 2) & 0x3FFFFFF), 0])
    reference_path = BASE / 'native-menu-reference-v1.json'
    if sha(reference_path) != REFERENCE:
        raise ValueError('Exact measured own lifecycle required')
    reference = read(reference_path)
    reference_guard(reference)
    table, count = case.rom.word(case.struct + 0x68), case.rom.word(case.struct + 0x70)
    case.assertEqual(case.rom.word(count), 15)
    case.menu_rows = [dict(slot=i, file=case.rom.word(table + i * 12), event=case.rom.word(table + i * 12 + 4), flags=case.rom.word(table + i * 12 + 8)) for i in range(15)]
    case.assertEqual(case.menu_rows, reference['actual_menu_rows'])
    case.assertEqual({name: sha(case.package / name) for name in author['baseline87_files']}, author['baseline87_files'])
    case.source_slot = {index: slot for slot, spec in MENU.items() for index in spec['slots']}
    case.owned_binary, case.owned_tracks = {}, {}
    for slot, entry in author['actions'].items():
        binary = (study / 'animations' / (slot + '.bin')).read_bytes()
        case.assertEqual(hashlib.sha256(binary).hexdigest(), entry['sha256'])
        case.owned_binary[slot] = binary
        case.owned_tracks[slot] = decode_tracks(binary, 26)
    return author, reference_path


def current_inputs():
    package = ROOT / 'extra_characters/SubZero'
    manifest = read(package / 'export-manifest.json')
    if manifest.get('own_source_head_UI'):
        from scripts.subzero.head_ui_contract import outer_guard
    else:
        from scripts.subzero.taunt_stage import outer_guard
    outer_guard(package)
    return {name: sha(package / name) for name in {*manifest['files'], 'export-manifest.json'}}


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease only')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Preserve every prospective native attempt')
    before = current_inputs()
    rows, error, active = [], None, None
    report = dict(pass_all=False, source_sha256=SOURCE, helper_sha256=sha(__file__), rows=rows,
        actual_installed_new_File_claimed=False, full_source_TOTAL2_bound_unchanged=True,
        existing113_capture_used_as_engine_only=True, actual_screen_scheduler_GPU_or_audio_claimed=False)
    def persist_progress():
        # A real persisted observation journal, not resumable CPU state.
        report['completed_menu_slots'] = [row['slot'] for row in rows if row.get('complete')]
        report['actual_serialized_body_observations'] = sum(len(row['clocks']) for row in rows)
        report['actual_serialized_passed_body_clock_rows'] = sum(clock.get('body_and_clock_assertions_passed') is True for row in rows for clock in row['clocks'])
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')

    persist_progress()
    try:
        case = Case()
        author, reference = prepare(case, args.capture.resolve(), args.study_dir.resolve())
        for index in range(6):
            slot = case.source_slot[index]
            spec = MENU[slot]
            active = dict(slot=index, source_slot=slot, update=0)
            cpu = case.menu_actor()
            cpu.r[5] = 0x10000 + index
            cpu.run(0x803905CC, a0=O, limit=300000)
            clocks = []
            bank = dict(slot=index, source_slot=slot, clocks=clocks, complete=False)
            rows.append(bank)
            persist_progress()
            prefix = []
            maximum_updates = 3 if index == 4 else spec['duration'] + 3
            for update in range(maximum_updates + 1):
                active['update'] = update
                if update:
                    cpu.run(0x80390584, a0=O, limit=300000)
                expected_tick = update if update <= spec['duration'] else (update - spec['duration'] if spec['loop'] else spec['duration'])
                row = case.verify_owned_pose(cpu, index, expected_tick)
                clock = cpu.float_at(O + 0x78)
                case.assertTrue(math.isfinite(clock))
                expected_clock = update % spec['duration'] if spec['loop'] else (update if update < spec['duration'] else 0)
                row.update(update=update, native_clock=clock, native_clock_word=cpu.read(O + 0x78),
                    expected_native_clock=float(expected_clock), actual_generic_proc_update_NULL=True,
                    logical_source_loop_EOF_duplicate=spec['loop'] and update==spec['duration'],
                    source_label_is_not_a_distinct_native_clock_or_geometric_pose=True,
                    body_pose_assertions_passed=True, body_and_clock_assertions_passed=False)
                clocks.append(row)
                persist_progress()  # failing row/context remains observed, NOT passed
                case.assertEqual(clock, float(expected_clock))
                row['body_and_clock_assertions_passed'] = True
                persist_progress()
                if update <= 3:
                    prefix.append(hashlib.sha256(b''.join(cpu.read(A.NODES + i * 0x100 + off).to_bytes(4, 'big') for i in range(25) for off in A.TRS)).hexdigest())
            case.assertFalse(any(service['kind'] == 'opcode38_unused_result_sound_IO' for service in cpu.menu_services))
            bridge = None
            if index == 4:
                alias_bank = next(row for row in rows if row['slot'] == 3)
                case.assertEqual(prefix, alias_bank['first_four_native_body_word_hashes'])
                case.assertEqual(case.menu_rows[3] | {'slot': 4}, case.menu_rows[4])
                bridge = dict(native_initializer_plus3_updates=True, identical_owned_source_resource_flags_and_END=True)
            bank.update(first_four_native_body_word_hashes=prefix,
                full_resource_clock_bank=index != 4, alias_bridge=bridge, complete=True,
                actual_prospective_native_loads=cpu.menu_loads, actual_services=cpu.menu_services,
                actual_original_native_row=case.menu_rows[index], new_flags=1)
            persist_progress()
            print(json.dumps(dict(slot=index, actual_body_clock_rows=len(clocks))), flush=True)
        actual_ticks = {(row['source_slot'], clock['resource_tick']) for row in rows if row['full_resource_clock_bank'] for clock in row['clocks']}
        case.assertEqual(actual_ticks, {(slot, tick) for slot, spec in MENU.items() for tick in range(spec['duration'] + 1)})
        report.update(pass_all=True, original_reference=dict(sha256=REFERENCE, text=reference.read_bytes().decode('utf-8')),
            all_five_actual_owned_body_clock_banks=True, actual_source_resource_sample_labels=len(actual_ticks),
            alias3_4_native_initializer_plus3_updates=True, finite_NULL_final_body_hold_proved=True,
            actual_body_clock_rows=sum(len(row['clocks']) for row in rows), actual_native_741_mesh=True,
            source_RAW_label_count=676, single_cycle_timed_sample_count_omitting_two_loop_EOF_labels=674,
            source_label_count_is_not_distinct_geometric_poses_or_native_clock_values=True,
            actual_distinct_source_slot_native_clock_values=len({(bank['source_slot'], clock['native_clock']) for bank in rows if bank['full_resource_clock_bank'] for clock in bank['clocks']}),
            finite_terminal_source120_is_held_body_at_native_clock0=True,
            loop_clock_modulo_duration_and_signed_zero_boundary=True,
            all_five_quiet_END_commands_execute=True, original15_table_unchanged=True,
            new_compiled_binding_and_File_acceptance_pending=True,
            boundaries=['captured6874 qualified full25 actor plus actual source07b native buffers at declared local-script boundary',
                'earlier/later SetStatus bookkeeping/callback assignment boundary identical to native-menu reference; native store/selector/loader/player execute',
                'real screen setter/Sonic hook and NULL callback dispatcher execute; color output/cache/GC/audio devices keep inherited explicit boundaries',
                'no new compiled menu File/native menu screen scheduler/GPU/audible acceptance; fresh95 qualification remains required'])
    except BaseException as exc:
        error = dict(type=type(exc).__name__, message=str(exc), active_case=active, traceback=traceback.format_exc())
        report.update(pass_all=False, error=error)
    finally:
        after = current_inputs()
        report.update(current_inputs_before=before, current_inputs_after=after, all_current_RAW_unchanged=before == after)
        persist_progress()
        if before != after:
            report['pass_all'] = False
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(pass_all=report['pass_all'], error=error)), flush=True)
    raise SystemExit(0 if report['pass_all'] else 1)


if __name__ == '__main__':
    main()
