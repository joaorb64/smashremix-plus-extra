"""Complete unbound ordinary90/30 resources and actual END hold, not Wait."""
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
F, M = Q.F, Q.M
PREFIX = F.BASE/'native-arrival-ordinary-resource-prefix-context-v2/native-arrival-resource-prefix.json'
PREFIX_SHA = '996037548ef43b389c57aabdfaaacac82ebd7568705560934a84491900efff02'
HOLD_QUARTERS = 4
END_CODE = ((0x800EC160, 0x800ECCA4, 'be9fb58675d80be3940d4af2610881cba8e251b7a2703cfeca50b0bd42107357'),
            (0x8000BFE8, 0x8000E008, '2e17ea835653f4a60ef3ab8cd1df01b0a62da4edad5488e3e86e3794296988f0'))


def prior_prefix():
    p = F.read(PREFIX)
    F.need(F.sha(PREFIX) == PREFIX_SHA and p['completed'] and p['pass_prefix_only'] and
           (len(p['cases']), p['pose_rows'], p['ordinary_updates'], p['role_observations']) == (4, 276, 272, 6900) and
           p['maximum_scalar_error'] == 0. and p['helper_sha256'] == F.sha(Q.__file__) and
           p['contract_sha256'] == F.sha(F.__file__) and
           F.sha(PREFIX.with_name('resource-poses.jsonl')) == p['pose_archive_sha256'],
           'Actual same-helper own276 prefix evidence, not a borrowed/full/Wait pass')
    return p


class Case(Q.Case):
    def resource_state(self, c):
        nodes = []
        for i in range(25):
            n = M.NODES+i*0x100
            nodes.append(dict(game=i+4, head=c.read(n+0x6C), cursor=c.read(n+0x70),
                              wait_word=c.read(n+0x74), speed_word=c.read(n+0x78),
                              frame_word=c.read(n+0x7C), local_words=[c.read(n+o) for o in M.TRS]))
        aobjs = [[c.read(M.AOBJS+(i*10+t)*0x24+off) for off in range(0, 0x24, 4)]
                 for i in range(25) for t in range(10)]
        return dict(nodes=nodes, all250_AObj_words=aobjs, GObj_frame_word=c.read(M.O+0x78),
                    declared_headless_GObj_anim_callback=c.read(M.O+0x80), status=c.read(M.FP+0x24),
                    motion_flags=c.read(M.FP+0x198), motion_cursor=c.read(M.FP+0x86C))

    def pose(self, c, slot, quarter, top):
        duration = F.SLOTS[slot]['duration']
        end = duration*4
        rows, maximum = [], 0.
        self.assertEqual([c.read(M.TOP+o) for o in M.TRS], top)
        self.assertEqual(c.read(M.TOP+0x74), 0xFF7FFFFF)
        self.assertEqual([c.read(M.FP+0x8E8+g*4) for g in (1, 2, 3, 29)], [0]*4)
        self.assertEqual(c.read(M.FP+0x198), 1)
        self.assertEqual(c.read(M.FP+0x24), 0xA)
        self.assertEqual(c.read(M.FP+0x86C), 0, 'Unbound commandNONE only; retained Idle6C not executed')
        self.assertEqual(c.read(M.O+0x80), 0,
                         'Inherited bounded headless GObj has no anim callback; no Wait/lifecycle substitute')
        for i in range(25):
            node = c.read(M.FP+0x8E8+(i+4)*4)
            self.assertEqual(node, M.NODES+i*0x100)
            expected = F.unpack_pose(self.decoded[slot][i].sample(min(quarter/4, duration)))
            actual = [c.float_at(node+o) for o in M.TRS]
            error = max(abs(a-b) for a, b in zip(actual, expected))
            maximum = max(maximum, error)
            self.assertEqual(c.read(node+0x78), 0x3E800000)
            if quarter < end:
                self.assertEqual(c.float_at(node+0x7C), quarter/4)
                self.assertNotEqual(c.read(node+0x74), 0xFF7FFFFF,
                                    'Every finite program remains active until its declared END')
            else:
                self.assertEqual(c.read(node+0x7C), 0,
                                 'Actual typed16 END residual frame0, no source-duration clock fiction')
                self.assertEqual(c.read(node+0x74), 0xFF7FFFFF,
                                 'gcPlayDObjAnimJoint converts END to actual inactive NULL sentinel')
                cursor = c.read(node+0x70)
                pointers = self.programs[slot]
                limit = pointers[i+1] if i+1 < len(pointers) else self.packet_bytes[slot]
                self.assertTrue(M.SCRIPT+pointers[i] <= cursor < M.SCRIPT+limit)
                self.assertEqual(c.read(cursor, 2), 0, 'Actual finite END opcode, not a NULL script fallback')
            rows.append(dict(game=i+4, actual=actual, expected=list(expected), maximum_scalar_error=error,
                             cursor=c.read(node+0x70), wait_word=c.read(node+0x74),
                             frame_word=c.read(node+0x7C), AObj_head=c.read(node+0x6C)))
        self.assertLessEqual(maximum, 1e-4, 'Unchanged own ordinary scalar bound at every quarter/hold')
        if quarter >= end:
            self.assertEqual(c.read(M.O+0x78), 0, 'Actual headless resource END clock holds0')
        return dict(slot=slot, quarter=quarter, tick=quarter/4,
                    source_reference_tick=min(quarter/4, duration), roles=rows,
                    maximum_scalar_error=maximum, actual_GObj_clock=c.float_at(M.O+0x78),
                    actual_status_context=0xA, actual_ordinary_flags=1,
                    actual_finite_END_or_posthold=quarter >= end, posthold=quarter > end)


def main():
    F.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Root existing shared helper/lease only')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--readiness', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args()
    ready = F.read(a.readiness)
    F.frozen(ready)
    prefix = prior_prefix()
    baseline, author, audit, profile = F.authority()
    F.need(ready['actual_complete_resource_END_hold'] is None and not a.output_dir.exists() and
           a.output_dir.resolve().is_relative_to(F.BASE), 'Fresh resource-only complete scope')
    a.output_dir.mkdir(parents=True)
    output = a.output_dir/'native-arrival-resources-complete.json'
    archive = a.output_dir/'resource-poses.jsonl'
    result = dict(schema='drmundo-source61-complete-unbound-ordinary-resource-END-hold-v1', completed=False,
                  cases=[], pose_rows=0, source_quarter_rows=0, posthold_rows=0, ordinary_updates=0,
                  actual_END_rows=0, markers=[], cold_seconds=[], ordinary_update_seconds=[],
                  source_full_visual=None, actual_Wait_reset=None,
                  native_world_hurt_Size_physics_File_GPU_or_entry_lifecycle=None)
    case = cpu = None
    started = time.perf_counter()

    def save():
        F.write(output, result)

    try:
        case = Case()
        case.fault = None
        result['mapping_contract'] = Q.prepare(case)
        for start, end, expected in END_CODE:
            F.need(F.hashlib.sha256(case.rom.block(start, end-start)).hexdigest() == expected,
                   'Actual own captured native typed parser/playback code closure')
        F.need(case.rom.word(0x800ECBD4) == 0x8D020080 and
               case.rom.word(0x80130170) == 0xFEAAAAAA,
               'Primary-backed native END callback field and actual END literal')
        case.programs, case.packet_bytes = {}, {}
        for slot, config in F.SLOTS.items():
            packet = (F.SOURCE/'animations'/(slot+'.bin')).read_bytes()
            case.programs[slot], unused = F.packet(packet, config['duration'])
            case.packet_bytes[slot] = len(packet)
            for facing in (-1, 1):
                result['active_case'] = dict(slot=slot, facing=facing, phase='cold actual ordinary load')
                save()
                clock = time.perf_counter()
                cpu = M.ordinary(case, slot, facing)
                case.observe(cpu)
                case.load(cpu)
                result['cold_seconds'].append(time.perf_counter()-clock)
                top = [cpu.read(M.TOP+o) for o in M.TRS]
                actual_end_state = None
                duration = config['duration']
                record = dict(slot=slot, facing=facing, poses=0, load=case.last_load,
                              declared_headless_GObj_anim_callback=cpu.read(M.O+0x80))
                result['cases'].append(record)
                with archive.open('a', encoding='utf-8', newline='\n') as stream:
                    for q in range(duration*4+HOLD_QUARTERS+1):
                        result['active_case'].update(quarter=q, phase='ordinary sequential resource/END/hold')
                        if q:
                            clock = time.perf_counter()
                            cpu.run(0x800E07D4, a0=M.O, limit=120000)
                            result['ordinary_update_seconds'].append(time.perf_counter()-clock)
                            result['ordinary_updates'] += 1
                        row = case.pose(cpu, slot, q, top)
                        row['facing'] = facing
                        result['pose_rows'] += 1
                        record['poses'] += 1
                        result['posthold_rows' if q > duration*4 else 'source_quarter_rows'] += 1
                        if q == duration*4:
                            actual_end_state = case.resource_state(cpu)
                            record['actual_END_state'] = actual_end_state
                            result['actual_END_rows'] += 1
                        elif q > duration*4:
                            case.assertEqual(case.resource_state(cpu), actual_end_state,
                                             'All250 AObj/head/cursor/TRS/clock words hold natively; no restoration')
                        for name, tick in author['markers'][slot].items():
                            if q == tick*4:
                                result['markers'].append(dict(slot=slot, facing=facing, marker=name, tick=tick,
                                                              maximum_scalar_error=row['maximum_scalar_error']))
                        stream.write(json.dumps(row, allow_nan=False, separators=(',', ':'))+'\n')
                        result['maximum_scalar_error'] = max(result.get('maximum_scalar_error', 0.), row['maximum_scalar_error'])
                        if q % 16 == 0:
                            save()
                save()
        F.need((len(result['cases']), result['pose_rows'], result['source_quarter_rows'], result['posthold_rows'],
                result['ordinary_updates'], result['actual_END_rows'], len(result['markers'])) ==
               (4, 980, 964, 16, 976, 4, 18), 'Complete fresh same-helper resource/gesture/END/hold counts')
        F.need(F.S.baseline265() == baseline, 'All current265/source59/native58 remain exact')
        F.frozen(ready)
        result.update(completed=True, pass_complete_resources_END_hold_only=True, role_observations=24500,
                      actual_prefix_sha256=PREFIX_SHA, actual_source61_author_sha256=F.AUTHOR_SHA,
                      actual_source61_strict482_sha256=F.AUDIT_SHA, helper_sha256=F.sha(__file__),
                      original_prefix_helper_sha256=F.sha(Q.__file__), actual_readiness_sha256=F.sha(a.readiness),
                      pose_archive_sha256=F.sha(archive), seconds=time.perf_counter()-started,
                      no_pose_cache_AObj_or_head_restoration_between_updates=True,
                      headless_NULL_anim_callback_is_not_owned_live_END_callback_acceptance=True,
                      retained_Idle_command6C_FileEB_not_executed_or_claimed_audibly_quiet=True)
        save()
    except BaseException as error:
        result['exception'] = traceback.format_exc()
        if case is not None:
            result['pre_restore_native_fault_context'] = case.fault
        if cpu is not None:
            result['last_native_PC'] = hex(cpu.pc)
        try:
            save()
        except BaseException:
            error.add_note('Secondary complete-resource diagnostic failure: '+traceback.format_exc())
        raise


if __name__ == '__main__':
    main()
