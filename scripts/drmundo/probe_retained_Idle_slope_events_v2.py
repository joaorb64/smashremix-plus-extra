"""Actual retained Idle BC/END consumer only; not native Wait/entry admission."""
import argparse
import json
import os
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.drmundo import probe_arrival_resources_v1 as Q
from scripts.drmundo.probe_arrival_resources_complete_v1 import Case
F, M = Q.F, Q.M
EVENT_BASE = 0x81230000
OFFSET = 0x6C
SPAN = bytes.fromhex('BC00000300000000')
RAW_SHA = '38a29fd8db206e674c68c1ce1cf122703d185b6d6b67a10d264926d4d2534fda'
COMPLETE = F.BASE/'native-arrival-ordinary-resources-complete-v1/native-arrival-resources-complete.json'
COMPLETE_SHA = '7e5951dec7353e411b48cf986dab5594ab60966da50c0255cc6a56331cad89e7'
REVIEW = COMPLETE.with_name('root-complete-ordinary-resources-review-v1.json')
REVIEW_SHA = '244de8067372a32ea79ae2888da2e83d6f6f222f1486b400ec6d12cdd3bc4d7b'


def authority(case):
    proof, review = F.read(COMPLETE), F.read(REVIEW)
    F.need(F.sha(COMPLETE) == COMPLETE_SHA and proof['completed'] and
           proof['pass_complete_resources_END_hold_only'] and proof['pose_rows'] == 980 and
           proof['ordinary_updates'] == 976 and proof['role_observations'] == 24500 and
           F.sha(REVIEW) == REVIEW_SHA and review['actual_result_sha256'] == COMPLETE_SHA,
           'Actual own complete ordinary resources, not a borrowed Wait/lifecycle positive')
    motion = case.rom.word(case.struct+4)
    entry = case.table[motion]
    raw = bytes(entry.extract('data'))
    internal, external = F.MF.chain(raw, entry.tbl), F.MF.chain(raw, entry.res)
    F.need(motion == 0xEB and len(raw) == 7600 and F.hashlib.sha256(raw).hexdigest() == RAW_SHA and
           raw[OFFSET:OFFSET+8] == SPAN and
           not any(OFFSET <= field < OFFSET+8 for field in list(internal)+list(external)),
           'Exact captured retained8 bytes, no ignored pointer/relocation in this reachable stream')
    wanted = {0x800E0174: 0x00021742, 0x800E0178: 0x00187940,
              0x800E017C: 0x31B9FF1F, 0x800E0180: 0x01F9C025,
              0x800E0184: 0xA2380190, 0x800E0190: 0xAE0D0004}
    F.need(all(case.rom.word(pc) == word for pc, word in wanted.items()),
           'Native slope3-bit extract/store and actual script advance words')
    return dict(File=motion, bytes=len(raw), raw_sha256=RAW_SHA, internal_head=entry.tbl,
                external_head=entry.res, internal_fields=len(internal), external_fields=len(external),
                reachable_offset=OFFSET, reachable_bytes=SPAN.hex(), reachable_opcode_sequence=[47, 0],
                native_slope_store_PC=0x800E0184, native_slope_mask=0xE0000000,
                reachable_pointer_or_external_fields=[], raw_other_commands_not_mapped_or_accepted=True)


def main():
    F.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Root existing shared helper/lease only')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--readiness', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args()
    ready = F.read(a.readiness)
    F.frozen(ready)
    baseline, author, audit, profile = F.authority()
    F.need(ready['actual_retained_Idle_event_consumer'] is None and not a.output_dir.exists() and
           a.output_dir.resolve().is_relative_to(F.BASE), 'Fresh bounded retained-consumer proof')
    a.output_dir.mkdir(parents=True)
    output = a.output_dir/'retained-Idle-event-consumer.json'
    result = dict(schema='drmundo-actual-retained-Idle-slope-END-consumer-v2', completed=False, cases=[],
                  actual_native_event_calls=0, actual_parser_invocations=0,
                  AV_status_model_or_effect_callbacks=[], actual_Wait_or_entry_lifecycle=None,
                  audible_live_or_config_mute_acceptance=False, source_world_physics_File_GPU_or_installation=False)
    case = cpu = None
    started = time.perf_counter()

    def save():
        F.write(output, result)

    try:
        case = Case()
        case.fault = None
        result['ordinary_mapping'] = Q.prepare(case)
        result['retained_stream'] = authority(case)
        # The original fixture supplied tuning for unbound START/END only.
        # Read the real native Wait status constant; this does not execute Wait.
        wait_status_word = case.rom.word(0x8013E218)
        F.need(wait_status_word == 0x2405000A, 'Actual native Wait selects Idle action0A')
        idle_binding = case.binding('IDLE')  # verifies actual Main/status/index/File/flags
        case.tuning = {**case.tuning, 'IDLE': dict(action=wait_status_word & 0xFFFF)}
        result['fixture_Idle_status_metadata'] = dict(action=wait_status_word & 0xFFFF,
            native_status_word_PC=0x8013E218, native_status_word=wait_status_word,
            actual_compiled_binding={k: v for k, v in idle_binding.items() if k != 'binary'},
            native_Wait_executed=False, original_missing_tuning_failure_preserved=True)
        for facing in (-1, 1):
            for old_slope in (0, 3, 7):
                for root_x in (0., .3125):
                    result['active_case'] = dict(facing=facing, prior_slope=old_slope, prior_root_rx=root_x,
                                               phase='declared body construction/load, not native Wait')
                    save()
                    cpu = M.ordinary(case, 'IDLE', facing)
                    case.observe(cpu)
                    case.load(cpu)  # Existing explicit body-resource service; no retained event/Wait credit.
                    case.assertEqual(cpu.read(M.O+0x78), 0)
                    case.assertEqual(cpu.float_at(M.FP+0x868), cpu.float_at(M.TOP+0x78),
                                     'Native SetStatus start-frame0 script_wait=speed contract, no invented timer')
                    case.assertEqual([cpu.read(M.FP+o) for o in (0x88C, 0x8AC, 0x8CC)], [0, 0, 0])
                    cpu.map(EVENT_BASE+OFFSET, SPAN)  # Exact reachable original resource slice, no dummy file.
                    cpu.write(M.FP+0x86C, EVENT_BASE+OFFSET)
                    cpu.write(M.FP+0x190, (old_slope<<29)|0x05000000)
                    case.assertEqual(cpu.read(M.FP+0x190, 1)&8, 0, 'Mute must remain off in these controls')
                    cpu.float_at(M.TOP+0x30, root_x)
                    before = case.resource_state(cpu)
                    top = [cpu.read(M.TOP+off) for off in M.TRS]
                    flag_word = cpu.read(M.FP+0x190)
                    events, fetches, reads, rejected = [], [], [], []
                    original_read = cpu.read
                    last_instruction = None

                    def observe(address, size=4, *, instruction=False):
                        nonlocal last_instruction
                        value = original_read(address, size, instruction=instruction)
                        if instruction:
                            if address != last_instruction:
                                fetches.append((address, value))
                                if address == 0x800DF0F0:
                                    ms = cpu.r[6]
                                    events.append(dict(actor=cpu.r[4], FP=cpu.r[5], motion_script=ms,
                                                       opcode=cpu.r[7], cursor=original_read(ms+4),
                                                       caller=cpu.r[31]-8))
                            last_instruction = address
                        elif EVENT_BASE+OFFSET <= address < EVENT_BASE+OFFSET+8:
                            reads.append(dict(address=address, size=size, value=value))
                        return value

                    def reject(target):
                        def denied(c):
                            rejected.append(dict(target=target, caller=c.r[31]-8, arguments=c.r[4:8]))
                            result['AV_status_model_or_effect_callbacks'].append(rejected[-1])
                            raise ValueError('Retained BC/END consumer invoked forbidden callback '+hex(target))
                        return denied

                    # No imported fixture AV/allocator/status result service is accepted here.
                    for target in set(cpu.traps)|{0x800E6F24, 0x800E8C70, 0x800EABDC, 0x800269C0}:
                        cpu.traps[target] = reject(target)
                    case.assertFalse(any(pc in cpu.traps for pc in (0x800E02A8, 0x800DF0F0, 0x800E0164)))
                    cpu.read = observe
                    result['active_case']['phase'] = 'actual retained BC/END native consumer'
                    try:
                        cpu.run(0x800E02A8, a0=M.O, limit=120000)
                        result['actual_parser_invocations'] += 1
                        case.assertEqual([(e['actor'], e['FP'], e['motion_script'], e['opcode'], e['cursor']) for e in events],
                                         [(M.O, M.FP, M.FP+0x868, 47, EVENT_BASE+OFFSET),
                                          (M.O, M.FP, M.FP+0x868, 0, EVENT_BASE+OFFSET+4)])
                        case.assertEqual(cpu.read(M.FP+0x190), (flag_word&0x1FFFFFFF)|(3<<29))
                        case.assertEqual(cpu.read(M.TOP+0x30), 0, 'Actual BC resets root RX; no host result store')
                        case.assertEqual([cpu.read(M.TOP+off) for off in M.TRS[1:]], top[1:])
                        after = case.resource_state(cpu)
                        case.assertEqual(after['motion_cursor'], 0)
                        for key in before:
                            if key != 'motion_cursor':
                                case.assertEqual(after[key], before[key], 'Only retained event cursor/contour/root RX may change')
                        scripts = [cpu.read(M.FP+0x868+i*4) for i in range(32)]
                        cpu.run(0x800E02A8, a0=M.O, limit=120000)
                        result['actual_parser_invocations'] += 1
                        case.assertEqual(len(events), 2)
                        case.assertEqual(case.resource_state(cpu), after)
                        case.assertEqual([cpu.read(M.FP+0x868+i*4) for i in range(32)], scripts)
                        case.assertEqual(rejected, [])
                    finally:
                        cpu.read = original_read
                    result['actual_native_event_calls'] += len(events)
                    result['cases'].append(dict(facing=facing, prior_slope=old_slope, prior_root_rx=root_x,
                        actual_slope_after=3, actual_root_rx_after_word=cpu.read(M.TOP+0x30),
                        actual_events=events, actual_resource_reads=reads, native_instruction_fetches=fetches,
                        rejected_callbacks=rejected, all250_AObj_body_and_heads_unchanged=True,
                        repeat_after_END_produces_no_event=True, muted_flag_off=True))
                    save()
        F.need((len(result['cases']), result['actual_native_event_calls'], result['actual_parser_invocations']) == (12, 24, 24),
               'Complete both-facing/slope/root controls and native post-END no-op')
        F.need(F.S.baseline265() == baseline, 'Current265/source59/native58 exact')
        F.frozen(ready)
        result.update(completed=True, pass_retained_event_consumer_only=True, actual_source_complete980_sha256=COMPLETE_SHA,
                      helper_sha256=F.sha(__file__), actual_readiness_sha256=F.sha(a.readiness), seconds=time.perf_counter()-started)
        save()
    except BaseException as error:
        result['exception'] = traceback.format_exc()
        if case is not None:
            result['native_fault_before_restore'] = case.fault
        if cpu is not None:
            result['actual_PC'] = cpu.pc
            result['registers'] = cpu.r
        try:
            save()
        except BaseException:
            error.add_note('Secondary retained-event diagnostic failure: '+traceback.format_exc())
        raise


if __name__ == '__main__':
    main()
