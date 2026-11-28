"""Own966f read-only menu15 inventory and six ordinary screen-player witnesses.

Actual screen setter/Sonic hook, selected current741 body, native animation/
event player and NULL/optional callback dispatcher execute. Durations/terminal
behavior are observed, never copied from a different character. Hidden9/A and
gameplay E0/E1 are inventoried separately and NOT played by this first probe.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import sys
import traceback
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests'), str(ROOT / 'scripts/ssb64_model')]
from scripts.subzero import native_air_fixture as A
from tests.blitz_mips import word_float
import model_files as MF
import figatree as FT

ROM = '966fe5a6ca7ee19f29dd2925fac180d7361c2ce3abe2175edf694f21d80ec284'
SYMBOLS = '99f60c3a5bd72e6d10c3c06079b0ecb0629f362c5f186223ed029c653db45066'
FIXTURE = '44ed0a649f6660028a9c91409608af51a91f8898450228c4300c17f1d67072c2'
MANIFEST = 'c86a6704f1ee6843f7ae7f5a6f7686ea04571a20fc826cd9d70d7e62558d1fce'
HEADER = 'a0908616f9caf1af22cd8fa437fdd79e6c9e9f107aea33237f8723a5ebce7024'
PRIMARY = 'd068ca054fbb2a30dfe70d44055fda0d6a4c9266d95c28303edf87c08aeba1ed'
PRIMARY_DEFS = '14637cd13e624d153f3d2809a51c11d5a228d12aa3595cb3dec1456ac5319fd6'
BASE = ROOT / 'artifacts/subzero/presentation-next-20261127'
CODE_DATA = (
    (0x80390584, 0x803905F4, 'ab1d9c9250ee6cb4a8594ad86baeabf7d6600fced6a4b8e3a11c2cba4e555342'),
    (0x80390BE8, 0x80390C18, '0ab11b0132bf6ceb36be8e3ead63190401accd6e8d0fdd342b7b717365a564f4'),
    (0x80391E50, 0x80391E88, '90786bbf05ebb195cc1813b73bf9cdbd31c37c3f4f319045e977f41c0a19dec3'))
CALLBACK = 0x81770000
O, FP, TOP = A.O, A.FP, A.TOP


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


class MenuRom(A.FullAirRom):
    @staticmethod
    def offset(address):
        if 0x80390000 <= address < 0x80400000:
            if any(lo <= address < hi for lo, hi, unused in CODE_DATA):
                return address - 0x80288A20
            raise ValueError('Unmapped menu overlay code/data/BSS: ' + hex(address))
        return A.FullAirRom.offset(address)


class Case(A.AirNativeFixture, unittest.TestCase):
    def binding(self, slot, action=None):
        if not slot.startswith('MENU_'):
            return super().binding(slot, action)
        index = int(slot[5:])
        self.assertIn(index, range(6))
        self.assertIn(action, (None, 0x10000 + index))
        row = self.menu_rows[index]
        entry = self.table[row['file']]
        binary = bytes(entry.extract('data'))
        self.assertEqual((entry.tbl, FT.first_pointer_head(binary)), (0, 0))
        # Base load accepts a motion-relative pointer; this exact subtraction
        # retains the actual native overlay command address, not copied events.
        command = row['event'] if row['event'] == 0x80000000 else row['event'] - A.MOTION
        return dict(slot=slot, action=0x10000 + index, index=index,
            file=row['file'], command=command, flags=row['flags'], binary=binary)

    def load(self, c, slot, action=None, start=0., rate=1.):
        if not slot.startswith('MENU_'):
            return super().load(c, slot, action, start, rate)
        index = int(slot[5:])
        descriptor = 0x80390BE8 + index * 8
        status, callback = self.rom.word(descriptor), self.rom.word(descriptor + 4)
        self.assertEqual((status, callback), (0x10000 + index, 0))
        self.assertEqual(c.read(FP + 0x20), 3)  # primary FTPlayerKindDemo enum
        super().load(c, slot, action, start, rate)
        # The full earlier/later SetStatus bookkeeping is a fixture boundary.
        # Read the actual generic demo descriptor; do not invent an Idle Main.
        c.write(FP + 0x9D4, callback)
        c.menu_loads.append(dict(slot=index, status=status, file=self.menu_rows[index]['file'],
            proc_update=callback, source_descriptor=descriptor))

    def menu_actor(self):
        # Necessary actor construction, not another22-route air load bank.
        c = self.actor('IDLE')
        c.write(FP + 0x20, 3)
        c.menu_loads, c.menu_services, c.menu_status_requests = [], [], []

        def status(cpu):
            index = cpu.r[5] - 0x10000
            self.assertIn(index, range(6))
            self.assertEqual(cpu.r[4], O)
            start, rate = word_float(cpu.r[6]), word_float(cpu.r[7])
            preserve = cpu.read(cpu.r[29] + 0x10)
            self.assertEqual((start, rate, preserve), (0., 1., 0))
            c.menu_status_requests.append(dict(status=cpu.r[5], start=start, rate=rate, preserve=preserve))
            self.load(cpu, 'MENU_' + str(index), cpu.r[5], start, rate)

        def color(cpu):
            self.assertEqual((cpu.r[4], cpu.r[31]), (O, 0x803905A4))
            c.menu_services.append(dict(kind='color_animation_output_boundary', clock=cpu.float_at(O + 0x78)))

        def sound(cpu):
            caller = self.labels['Sonic.classic_fgm_patch_1_._end']
            self.assertEqual((cpu.pc, cpu.r[31]), (0x800269C0, caller + 8))
            self.assertEqual(cpu.r[17], FP)
            self.assertEqual(cpu.read(O + 0x84), FP)
            self.assertEqual(cpu.read(FP + 8), self.own_id)
            index = cpu.read(FP + 0x24) - 0x10000
            self.assertIn(index, range(6))
            cursor = cpu.read(FP + 0x86C)
            self.assertGreaterEqual(cursor - 4, 0x80391E50)
            self.assertLess(cursor - 4, 0x80391E88)
            raw = cpu.read(cursor - 4)
            self.assertEqual(raw & 0xFFFF0000, 0x38000000)
            self.assertEqual(cpu.r[4], raw & 0xFFFF)
            # Actual Sonic hook bypasses substitution for own Sub-Zero and
            # jumps unconditionally to the native dispatcher end; V0 is unused.
            self.assertEqual([self.rom.word(caller + offset) for offset in (0, 4, 8, 12)],
                [0x0C009A70, 0, 0x08037E1F, 0])
            c.menu_services.append(dict(kind='opcode38_unused_result_sound_IO', slot=index,
                clock=cpu.float_at(O + 0x78), FGM=cpu.r[4], raw_event=raw,
                raw_event_address=cursor - 4, caller_RA=cpu.r[31], audible_playback_not_claimed=True))
            cpu.r[2] = 0

        c.traps[0x800E6F24] = status
        c.traps[0x800E11C8] = color
        c.traps[0x800269C0] = sound
        return c


def configure(case, capture):
    header_path = BASE / 'menu-reference-source-v1/own966f-static-header-v1.json'
    primary = BASE / 'menu-reference-source-v1/scsubsysfighter.c'
    if sha(A.__file__) != FIXTURE or sha(header_path) != HEADER or sha(primary) != PRIMARY or sha(BASE / 'menu-reference-source-v1/ftdef.h') != PRIMARY_DEFS:
        raise ValueError('Exact own qualified fixture/header and primary source required')
    build = read(capture / 'build.json')
    if sha(build['captured_rom']) != ROM or sha(build['symbols']) != SYMBOLS or build.get('unique_checks') != 104:
        raise ValueError('Only actual own104-qualified966f capture may supply this reference')
    A.configure_air(type(case), capture)
    case.rom = MenuRom(build['captured_rom'])
    A.verify_new_resident_text(case)
    case.assertEqual(sha(case.package / 'export-manifest.json'), MANIFEST)
    case.assertEqual((len(case.manifest['files']) + 1, len(case.manifest['animations'])), (84, 53))
    header = read(header_path)
    for lo, hi, expected in CODE_DATA:
        case.assertEqual(hashlib.sha256(case.rom.block(lo, hi - lo)).hexdigest(), expected)
    for address in (0x80390580, 0x803905F4, 0x80390BE4, 0x80390C18, 0x80391E4C, 0x80391E88,
                    0x803929D0, 0x803929D8, 0x803929DC, 0x803929E0):
        with case.assertRaises(ValueError):
            MenuRom.offset(address)
    for address, word in ((0x80390594, 0x0C03820C), (0x8039059C, 0x0C038472),
                          (0x803905A8, 0x8DE209D4), (0x803905AC, 0x50400004),
                          (0x803905B4, 0x0040F809), (0x803905B8, 0x8FA40020),
                          (0x803905D4, 0xAFA00010), (0x803905D8, 0x24060000)):
        case.assertEqual(case.rom.word(address), word)
    hook = case.labels['Sonic.handle_select_anim_']
    case.assertEqual([case.rom.word(0x803905DC), case.rom.word(0x803905E0)],
        [0x08000000 | ((hook >> 2) & 0x3FFFFFF), 0])
    selected = re.findall(r'^\s*select_pose:\s*(\d+)\s*$', (case.package / 'config.yaml').read_text(encoding='utf-8'), re.M)
    case.assertEqual(selected, ['4'])
    menu, count_pointer = case.rom.word(case.struct + 0x68), case.rom.word(case.struct + 0x70)
    case.assertEqual((menu, count_pointer, case.rom.word(count_pointer)), (header['actual_menu_table'], header['count_pointer'], 15))
    case.menu_rows = [dict(slot=i, file=case.rom.word(menu + i * 12), event=case.rom.word(menu + i * 12 + 4), flags=case.rom.word(menu + i * 12 + 8)) for i in range(15)]
    case.assertEqual(case.menu_rows, header['menu_rows'])
    case.assertEqual(case.menu_rows[3] | {'slot': 4}, case.menu_rows[4])
    case.assertEqual([row['flags'] for row in case.menu_rows[:6]], [0] * 6)
    case.assertEqual([case.menu_rows[i]['flags'] for i in (9, 10)], [0x40000000] * 2)
    return header, hook


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease only')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Preserve every first native menu attempt')
    current = ROOT / 'extra_characters/SubZero'
    current_manifest = read(current / 'export-manifest.json')
    current_before = {n: sha(current / n) for n in {*current_manifest['files'], 'export-manifest.json'}}
    rows, error, active, cpu = [], None, None, None
    result = dict(pass_all=False, helper_sha256=sha(__file__), native_fixture_sha256=FIXTURE,
        rom_sha256=ROM, symbols_sha256=SYMBOLS, rows=rows, source_saved=False,
        production_changed=False, MIPS_menu_playback_completed=False, current_input_hashes_before=current_before)
    try:
        case = Case()
        header, hook = configure(case, args.capture.resolve())
        fighter = MF.load(case.package / 'main.bin', case.package / 'character.bin',
            main_int_head=case.profile['donor']['main']['table_head'], main_ext_head=case.profile['donor']['main']['resource_head'], char_int_head=case.profile['donor']['character']['table_head'])
        result.update(actual_menu_count=15, actual_menu_rows=case.menu_rows, actual_selected_slot=4,
            actual_aliased3_and4=True, actual_existing_Sonic_hook=hook, separate_static_E0_E1=header['opening_E0_E1_static_parameters_only'],
            actual_hidden_menu9A_rows=[case.menu_rows[i] for i in (9, 10)],
            actual_root9A_E0_E1_playback_NOT_executed=True,
            primary_demo_roles={'0': 'Null', '1': 'Win1/selected1', '2': 'Win2/selected2',
                '3': 'Win3/selected3', '4': 'Win4/selected4', '5': 'Lose',
                '9': 'FigureDropped', '10': 'FigureStand'},
            primary_role_enum_sha256=PRIMARY_DEFS)
        events = {row['slot']: row['words'] for row in header['actual_commands']}
        for index in range(6):
            active = dict(slot=index, phase='static_native_header')
            native = case.menu_rows[index]
            entry = case.table[native['file']]
            binary = bytes(entry.extract('data'))
            decoded = FT.load(fighter, binary, entry.tbl, native['flags'])
            frames = decoded['frames']
            case.assertGreater(frames, 1)
            case.assertLessEqual(frames, 360)
            case.assertEqual(FT.joint_order(fighter, native['flags']), list(range(4, 29)))
            if index == 0:
                case.assertEqual(native['event'], 0x80000000)
            else:
                case.assertEqual([case.rom.word(native['event'] + i * 4) for i in range(len(events[index]))], events[index])
            declared = []
            event_clock = 0
            for word in events.get(index, []):
                if word >> 24 == 8:
                    event_clock = word & 0xFFFF
                elif word >> 24 == 0x38:
                    declared.append((float(event_clock), word & 0xFFFF))
            active['phase'] = 'real_screen_setter_and_Sonic_hook'
            cpu = case.menu_actor()
            cpu.r[5] = 0x10000 + index
            cpu.run(0x803905CC, a0=O, limit=300000)
            case.assertEqual(cpu.read(FP + 0x24), 0x10000 + index)
            case.assertEqual(cpu.menu_status_requests, [dict(status=0x10000 + index, start=0., rate=1., preserve=0)])
            initial = [cpu.float_at(A.NODES + i * 0x100 + off) for i in range(25) for off in A.TRS]
            clocks = [dict(update=0, native_clock=cpu.float_at(O + 0x78), status=cpu.read(FP + 0x24), proc_update=cpu.read(FP + 0x9D4), maximum_body_delta_from_initial=0.)]
            def pose_digest():
                return hashlib.sha256(b''.join(struct.pack('>I', cpu.read(A.NODES + i * 0x100 + off)) for i in range(25) for off in A.TRS)).hexdigest()
            prefix_hashes = [pose_digest()]
            first_zero = None
            active['phase'] = 'real_screen_full25_player_and_NULL_dispatch'
            # Slot4 is the complete File/event/flags alias of fully played3.
            # Its actual initializer+3 updates prove selection dispatch without
            # repeating an identical whole-resource clock bank.
            update_count = 3 if index == 4 else frames + 2
            for update in range(1, update_count + 1):
                active['update'] = update
                cpu.run(0x80390584, a0=O, limit=300000)
                clock = cpu.float_at(O + 0x78)
                pose = [cpu.float_at(A.NODES + i * 0x100 + off) for i in range(25) for off in A.TRS]
                case.assertTrue(math.isfinite(clock) and all(math.isfinite(value) for value in pose))
                case.assertEqual((cpu.read(FP + 0x24), cpu.read(FP + 0x9D4)), (0x10000 + index, 0))
                for joint in case.clouds:
                    case.assertEqual(cpu.read(A.NODES + joint * 0x100 + 0x50), case.selected_displays[joint])
                    case.assertEqual(cpu.read(A.NODES + joint * 0x100 + 0x54, 1) & 6, 0)
                if clock == 0. and first_zero is None:
                    first_zero = update
                if update <= 3:
                    prefix_hashes.append(pose_digest())
                clocks.append(dict(update=update, native_clock=clock, status=cpu.read(FP + 0x24), proc_update=0,
                    maximum_body_delta_from_initial=max(abs(a - b) for a, b in zip(initial, pose)),
                    first_body_AObj_wait=cpu.read(A.BODY_AOBJS + 8)))
            actual_audio = [(row['clock'], row['FGM']) for row in cpu.menu_services if row['kind'] == 'opcode38_unused_result_sound_IO']
            for request in actual_audio:
                case.assertIn(request, declared)
            alias = None
            if index == 4:
                complete = next(row for row in rows if row['slot'] == 3)
                case.assertEqual(case.menu_rows[3] | {'slot': 4}, native)
                case.assertEqual(hashlib.sha256(binary).hexdigest(), complete['actual_resource_sha256'])
                case.assertEqual(prefix_hashes, complete['first_four_actual_native_body_word_hashes'])
                case.assertEqual((frames, decoded['loop']), (complete['actual_parser_frames'], complete['actual_parser_loop']))
                alias = dict(full_clock_subject_slot=3, complete_file_event_flags_alias=True,
                    actual_initializer_and_three_screen_updates=True, actual_four_prefix_body_word_hashes_equal=True,
                    identical_resource_terminal_bank_NOT_repeated=True)
            rows.append(dict(slot=index, native_file=native['file'], actual_resource_sha256=hashlib.sha256(binary).hexdigest(),
                native_flags=native['flags'], actual_body_order=list(range(4, 29)),
                actual_parser_frames=frames, actual_parser_loop=decoded['loop'], parser_note=decoded['note'],
                actual_screen_updates=clocks, first_native_clock_zero_update=first_zero,
                actual_generic_proc_update_is_NULL=True, no_gameplay_Idle_transition_claimed=True,
                full_resource_clock_trace=index != 4, alias_bridge=alias,
                first_four_actual_native_body_word_hashes=prefix_hashes,
                actual_loads=cpu.menu_loads, actual_services=cpu.menu_services,
                declared_FGM_not_seen_in_bounded_trace=[dict(clock=t, FGM=f) for t, f in declared if (t, f) not in actual_audio]))
            print(json.dumps(dict(completed_menu_slot=index, actual_update_rows=len(clocks), parser_frames=frames)), flush=True)
        active = dict(phase='optional_callback_positive_control')
        cpu = case.menu_actor()
        cpu.r[5] = 0x10000
        cpu.run(0x803905CC, a0=O, limit=300000)
        calls = []

        def callback(c):
            case.assertEqual(c.r[4], O)
            calls.append(dict(argument=c.r[4], native_clock=c.float_at(O + 0x78)))

        cpu.write(FP + 0x9D4, CALLBACK)
        cpu.traps[CALLBACK] = callback
        cpu.run(0x80390584, a0=O, limit=300000)
        case.assertEqual(len(calls), 1)
        case.assertEqual([row['slot'] for row in rows if row['full_resource_clock_trace']], [0, 1, 2, 3, 5])
        case.assertTrue(rows[4]['alias_bridge']['complete_file_event_flags_alias'])
        result.update(optional_callback_positive_control=calls, MIPS_menu_playback_completed=True,
            actual_complete_unique_resource_clock_banks=5, actual_slot4_alias_initializer_plus3_updates=True)
        active = None
    except Exception as exc:
        error = dict(type=type(exc).__name__, message=str(exc), traceback=traceback.format_exc(), active_case=active,
            actual_PC=None if cpu is None else hex(cpu.pc), outer_RA_after_possible_loader_restore=None if cpu is None else hex(cpu.r[31]))
    finally:
        after = {n: sha(current / n) for n in current_before}
        result.update(pass_all=error is None and len(rows) == 6, error=error,
            actual_completed_menu_slots=[row['slot'] for row in rows], current_input_hashes_after=after,
            current_all_RAW_unchanged=after == current_before,
            explicit_boundaries=['exact own104/84/966f capture and qualified full25 selected741 actor construction',
                'earlier/later SetStatus bookkeeping and generic callback assignment from captured descriptors; actual NEW store/selector/body load/player and screen/Sonic setter execute',
                'actual native event parser and NULL/optional callback dispatcher execute; color output and exact unused-result opcode38 sound-device IO are boundaries',
                'no menu screen scheduler/GPU/audible device or source/packed visual acceptance claimed',
                'hidden menu9/A and gameplay E0/E1 only inventoried; their different programs/flags/visibility require a later separate proof'])
        if after != current_before:
            result['pass_all'] = False
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(pass_all=result['pass_all'], completed_slots=result['actual_completed_menu_slots'], error=error)), flush=True)
    raise SystemExit(0 if result['pass_all'] else 1)


if __name__ == '__main__':
    main()
