"""Root-only read-only current129 entry inventory; never a native playback proof.

Unlike historical V8 this reads only the actual qualified aa8d capture. It
records real resources, parser order, callbacks and typed initial/terminal
channels before a separately reviewed first-body native witness is prepared.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests'), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
from scripts.subzero import native_air_fixture as A
from scripts.subzero.entrance_data_v1 import (
    PACKAGE, CAPTURE, QUALIFICATION, OLD_V8, OLD_V8_SHA, baseline_guard, read, sha)


class Context(A.AirNativeFixture, unittest.TestCase):
    pass


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease only')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    if args.output.exists() or not args.output.resolve().is_relative_to((ROOT / 'artifacts/subzero').resolve()):
        raise ValueError('Fresh ignored receipt; preserve every predecessor')
    result = dict(schema='subzero-qualified129-entry-static-context-v1', pass_static=False,
                  native_playback_executed=False, source_saved=False,
                  own_entry_qualified=False, original_V8_negative_sha256=OLD_V8_SHA,
                  rows=[], qualified129_sha256=QUALIFICATION, helper_sha256=sha(__file__))
    before = baseline_guard()
    try:
        A.configure_air(Context, CAPTURE)
        case = Context()
        build = read(CAPTURE / 'build.json')
        result.update(capture=str(CAPTURE), rom_sha256=sha(build['captured_rom']),
                      symbols_sha256=sha(build['symbols']), fighter_id=case.own_id)
        pair = [case.rom.word(case.labels['Character.entry_action.table'] + case.own_id * 8 + i) for i in (0, 4)]
        initializer = case.rom.word(case.labels['Character.entry_script.table'] + case.own_id * 4)
        case.assertEqual(pair, [0xE0, 0xE1])
        case.assertEqual(initializer, 0x8013DD14)
        result.update(actual_entry_action_pair=pair, actual_entry_script=initializer)
        fighter = MF.load(case.package / 'main.bin', case.package / 'character.bin',
            main_int_head=case.profile['donor']['main']['table_head'],
            main_ext_head=case.profile['donor']['main']['resource_head'],
            char_int_head=case.profile['donor']['character']['table_head'])
        for action, duration in ((0xE0, 90), (0xE1, 90), (0xE2, 30), (0xE3, 30)):
            record = [case.rom.word(case.labels['Character.SUBZERO_action_array'] + (action - 0xDC) * 20 + off) for off in range(0, 20, 4)]
            index = record[0] >> 22
            array = case.rom.word(case.struct + 0x64)
            params = [case.rom.word(array + index * 12 + off) for off in (0, 4, 8)]
            entry = case.table[params[0]]
            binary = bytes(entry.extract('data'))
            decoded = FT.load(fighter, binary, entry.tbl, params[2])
            order = FT.joint_order(fighter, params[2])
            case.assertEqual(params[2], 0x40000008)
            case.assertEqual(order, [1, *range(4, 29)])
            case.assertEqual((decoded['entries'], decoded['frames'], decoded['loop'], decoded['note']), (26, duration + 1, False, None))
            typed = {name: {channel: [values[0], values[-1]] for channel, values in channels.items()}
                     for name, channels in decoded['values'].items()}
            result['rows'].append(dict(action=action, actual_record=record,
                actual_file= params[0], actual_command=params[1], actual_flags=params[2],
                raw_resource_sha256=hashlib.sha256(binary).hexdigest(), raw_resource_bytes=len(binary),
                resource_internal_head=entry.tbl, actual_pointer_order=order,
                actual_frames=decoded['frames'], actual_loop=decoded['loop'],
                independent_typed_initial_terminal_channels=typed,
                command_lookahead_hex=case.motion[params[1]:params[1]+32].hex(),
                lookahead_is_not_complete_event_decode=True))
        result.update(pass_static=True, original_V8_error=read(OLD_V8)['error'],
            next_native_gate='Actual current-capture initializer -> inspect each loader/player stage and all26 script/NULL mappings before asserting typed body parity; preserve the .03 diagnostic bound and record first mismatching joint/channel. Then both facing90+30 chains/physics/Main/Wait/hidden cleanup. No forced pose or historical capture substitution.',
            source_reference_only=True)
    except BaseException as exc:
        result['error'] = dict(type=type(exc).__name__, message=str(exc), traceback=traceback.format_exc())
        raise
    finally:
        result['all95_current_RAW_exact'] = before == baseline_guard()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(dict(pass_static=result['pass_static'], resources=len(result['rows']), native_playback=False)), flush=True)


if __name__ == '__main__':
    main()
