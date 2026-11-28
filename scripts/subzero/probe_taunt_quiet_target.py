"""Remaining five quiet-taunt predicate intents and NULL/reentry controls.

The preserved V3 already executed61 body rows,181 input observations and actual
ICE cleanup. This target uses a fresh real0..61 countdown, without body
requalification, and supplies the fighter constructor's omitted shield55 field.
No clock jump, new map, source change or homogeneous186-rerun claim is made.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.subzero import probe_taunt_quiet as Q

PROTOTYPE_SHA = 'c460544beb9c3679277212582fe76615f0612e84df96034ab15035a7725da53d'
PRIOR_SHA = 'fc00fad3aad6b7ffed8ebffdac41111b8bd53846f6cc8ed8a58f529461cc4651'
O, FP = Q.O, Q.FP


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease only')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--prior-result', type=Path, required=True)
    parser.add_argument('--prior-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Preserve target native counterexamples')
    if Q.sha(Q.__file__) != PROTOTYPE_SHA or args.prior_sha256 != PRIOR_SHA or Q.sha(args.prior_result) != PRIOR_SHA:
        raise ValueError('Exact preserved V3 prototype/result required')
    prior = Q.read(args.prior_result)
    if prior['pass_all'] or len(prior['body_rows']) != 61 or len(prior['input_rows']) != 181 or len(prior['reset_ownership_rows']) != 1 or prior['natural_end_update'] != 60 or prior['error']['active_case'] != dict(group='registered_prior_ICE_to_quiet_reset_and_186_predicates', tick=60):
        raise ValueError('Only the precise retained V3 boundary may be recovered')
    study, capture = args.study_dir.resolve(), args.capture.resolve()
    author, build = Q.read(study / 'authoring.json'), Q.read(capture / 'build.json')
    package = ROOT / 'extra_characters/SubZero'
    before = {name: Q.sha(package / name) for name in author['baseline84_files']}
    if len(before) != 84 or before != author['baseline84_files'] or Q.sha(author['candidate']) != Q.SOURCE or Q.sha(study / 'animations/TAUNT.bin') != Q.BINARY or Q.sha(study / 'audit-v1/source-native-taunt-audit.json') != Q.AUDIT or Q.sha(study / 'root-full-visual-review-v1.json') != Q.VISUAL or Q.sha(build['captured_rom']) != Q.ROM or Q.sha(build['symbols']) != Q.SYMBOLS or build['unique_checks'] != 104:
        raise ValueError('Immutable qualified104/84/own966f and accepted V2 required')
    result = dict(pass_all=False, schema='subzero-quiet-taunt-five-intents-target-v1',
        helper_sha256=Q.sha(__file__), prototype_helper_sha256=PROTOTYPE_SHA,
        retained_V3_result_sha256=args.prior_sha256, source_sha256=Q.SOURCE,
        rom_sha256=Q.ROM, symbols_sha256=Q.SYMBOLS, native_TAUNT_sha256=Q.BINARY,
        fresh_native_countdown_setup_rows=[], input_rows=[], zero_health_rows=[],
        reset_ownership_rows=[], body_requalification_claimed=False,
        homogeneous186_predicate_rerun_claimed=False, source_saved=False,
        actual_installed_new_binding_claimed=False, new_maps=False)
    case, c, active = None, None, None
    try:
        Q.A.configure_air(Q.Case, capture)
        case = Q.Case()
        Q.A.verify_new_resident_text(case)
        Q.Case.taunt = (study / 'animations/TAUNT.bin').read_bytes()
        Q.Case.taunt_tracks = Q.decode_tracks(Q.Case.taunt, 26)
        # Captured fighter initialization supplies55, not an animation field.
        # Primary ftmanager.c SHA092c5de5e77373822bd29f6ece8a84efedffb8705eb4310e9d3713b83fcac996.
        # Actual common guard and retained Stamina hook consume that field.
        witnesses = ((0x800D7A60, 0x24180037), (0x800D7A68, 0xAC780034),
            (0x800D7A6C, 0x240C0037), (0x800D7A70, 0xAC6C0034),
            (0x80148CDC, 0x8C590034), (0x80148CE0, 0x0814538C),
            (0x80514EA4, 0x53200005), (0x80514EA8, 0x00001025),
            (0x80514EC8, 0x0805233F))
        for address, word in witnesses:
            case.assertEqual(case.rom.word(address), word)
        result['constructor_and_actual_guard_words'] = [dict(address=a, word=w) for a, w in witnesses]
        active = dict(group='fresh_countdown_setup_and_five_remaining_intents', tick=0)
        c = case.actor_taunt()
        case.assertEqual(c.read(FP + 0x34), 0, 'The bounded actor omits fighter-construction shield health')
        c.write(FP + 0x34, 55)
        result['explicit_constructor_shield_health_seed'] = dict(field=FP + 0x34, before=0, after=55)
        case.enter(c)
        requests = []

        def catch(cpu):
            case.assertEqual(cpu.r[4], O)
            requests.append('catch')

        def guard(cpu):
            case.assertEqual((cpu.r[4], cpu.r[5]), (O, 0))
            requests.append('guard')

        c.traps[0x80149BA8], c.traps[0x80148BFC] = catch, guard
        c.write(FP + 0x1B4, 0x8000, 2)
        c.write(FP + 0x1B8, 0x2000, 2)
        callback = case.rom.word(case.record(0xBD) + 8)
        case.assertEqual(callback, 0x8014E6A0)
        cold_prefix = []
        for tick in range(62):
            active['tick'] = tick
            if tick:
                case.advance(c)
            row = dict(native_player_update=tick, native_body_clock=c.float_at(O + 0x78),
                flag1=c.read(FP + 0x180), event_cursor=c.read(FP + 0x86C),
                native_event_wait_word=c.read(FP + 0x868), shield_health=c.read(FP + 0x34))
            case.assertEqual((row['flag1'], row['shield_health']), (int(tick >= 60), 55))
            result['fresh_native_countdown_setup_rows'].append(row)
            if tick <= 3:
                cold_prefix.append((row['event_cursor'], row['native_event_wait_word'], row['flag1']))
            if tick < 60:
                continue
            intents = [('guard', 0x2000, 0, ['guard']), ('catch', 0x2000, 0x8000, ['catch'])]
            if tick == 61:
                intents.insert(0, ('none', 0, 0, []))
            for name, held, tap, expected in intents:
                requests.clear()
                c.write(FP + 0x1BC, held, 2)
                c.write(FP + 0x1BE, tap, 2)
                c.run(callback, a0=O, limit=100000)
                case.assertEqual(requests, expected, (tick, name, 'constructor shield55'))
                case.assertEqual(c.read(FP + 0x24), 0xBD)
                result['input_rows'].append(dict(native_player_update=tick,
                    native_body_clock=c.float_at(O + 0x78), flag1=1, input=name,
                    actual_requests=requests.copy(), shield_health=55,
                    successful_catch_guard_status_construction_is_boundary=True,
                    current_Main_intentionally_not_run_for_predicate_unit_control=True))
            if tick == 60:
                c.write(FP + 0x34, 0)
                c.write(FP + 0x1BC, 0x2000, 2)
                c.write(FP + 0x1BE, 0, 2)
                requests.clear()
                c.run(callback, a0=O, limit=100000)
                case.assertEqual((requests, c.read(FP + 0x180), c.read(FP + 0x24)), ([], 1, 0xBD))
                result['zero_health_rows'].append(dict(native_player_update=60,
                    shield_health=0, held_guard=True, flag1=1, actual_requests=[],
                    actual_native_and_Stamina_broken_shield_rejection=True))
                c.write(FP + 0x34, 55)
        active = dict(group='pending_NULL_dispatch_and_reentry_controls')
        before_null = Q.fp_bytes(c)
        null = case.registered_cleanup(c)
        case.assertEqual(Q.fp_bytes(c), before_null)
        case.assertEqual((null['actual_registered_proc_status'], c.read(FP + 0x180)), (0, 1))
        result['reset_ownership_rows'].append(dict(group='actual_NULL_proc_status_dispatch_preserves_current_taunt_flag1', full_FP_C00_unchanged=True, **null))
        case.enter(c)
        reentry = []
        for tick in range(4):
            if tick:
                case.advance(c)
            reentry.append((c.read(FP + 0x86C), c.read(FP + 0x868), c.read(FP + 0x180)))
        case.assertEqual(reentry, cold_prefix)
        case.assertEqual(len(c.actual_taunt_reset_stores), 2)
        result['reset_ownership_rows'].append(dict(group='real_native_reentry_flag_reset_and_cold_countdown_prefix',
            actual_0_through3_event_cursor_wait_and_flags=reentry, cold_entry_prefix_exact=True))
        case.assertEqual((len(result['input_rows']), len(result['zero_health_rows']), len(result['reset_ownership_rows'])), (5, 1, 2))
        case.assertEqual(case.sound_rows, [])
        result.update(pass_all=True, every_setup_player_call_executed=True,
            current_Main_intentionally_omitted_for_predicate_unit=True,
            actual_target_predicate_rows=5, actual_zero_health_negative_rows=1,
            actual_pending_reset_controls=2, no_source_TOTAL2_or_CPU_arithmetic_limit_change=True)
    except Exception as error:
        result['error'] = dict(type=type(error).__name__, message=str(error), traceback=traceback.format_exc(),
            active_case=active, PC=None if c is None else hex(c.pc))
    finally:
        after = {name: Q.sha(package / name) for name in before}
        result.update(current84_RAW_before=before, current84_RAW_after=after,
            all84_RAW_unchanged=before == after, prototype_helper_sha256_after=Q.sha(Q.__file__),
            actual_source_sha256_after=Q.sha(author['candidate']),
            native_TAUNT_sha256_after=Q.sha(study / 'animations/TAUNT.bin'))
        if before != after or Q.sha(Q.__file__) != PROTOTYPE_SHA or result['actual_source_sha256_after'] != Q.SOURCE or result['native_TAUNT_sha256_after'] != Q.BINARY:
            result['pass_all'] = False
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(pass_all=result['pass_all'], inputs=len(result['input_rows']), error=result.get('error'))), flush=True)
    raise SystemExit(0 if result['pass_all'] else 1)


if __name__ == '__main__':
    main()
