"""Direct native Wait request plus declared own-resource reset, not full status/entry."""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.drmundo import probe_retained_Idle_slope_events_v2 as E
from scripts.drmundo.probe_arrival_resources_complete_v1 import Case
Q, F, M = E.Q, E.F, E.M
WAIT = 0x8013E1C8
ENTRIES = dict(Wait=WAIT, HammerCheck=0x800F3794, PlayerTagWait=0x800E7F7C,
               native_loader=0x800E766C, native_body_and_events=0x800E0830,
               native_event_handler=0x800DF0F0)
PRIMARY_WAIT = ROOT/'artifacts/scorpion/motions-20261127/native-reference/ftcommonwait.c'


def request_contract(actor, action, frame, speed, preserve, caller):
    F.need(all(type(v) is int for v in (actor,action,frame,speed,preserve,caller)) and
           (actor, action, frame, speed, preserve, caller) ==
           (M.O, 0xA, 0, 0x3F800000, 0, 0x8013E224),
           'Only actual captured direct Wait frame0/speed1/no-preserve request is admitted')


def prerequisite(ready):
    F.need(ready['actual_retained_Idle_consumer_sha256'] is not None and
           ready['actual_retained_Idle_consumer_root_sha256'] is not None and
           isinstance(ready['actual_retained_Idle_consumer_path'], str) and
           isinstance(ready['actual_retained_Idle_consumer_root_path'], str),
           'Held for actual same-source retained BC/END consumer and scoped root review')
    p, rp = ROOT/ready['actual_retained_Idle_consumer_path'], ROOT/ready['actual_retained_Idle_consumer_root_path']
    record, review = F.read(p), F.read(rp)
    F.need(F.sha(p) == ready['actual_retained_Idle_consumer_sha256'] and
           F.sha(rp) == ready['actual_retained_Idle_consumer_root_sha256'] and
           record['schema'] == 'drmundo-actual-retained-Idle-slope-END-consumer-v2' and
           record['fixture_Idle_status_metadata']['action'] == 0xA and
           record['fixture_Idle_status_metadata']['native_status_word'] == 0x2405000A and
           not record['fixture_Idle_status_metadata']['native_Wait_executed'] and
           record['completed'] and record['pass_retained_event_consumer_only'] and
           len(record['cases']) == 12 and record['actual_native_event_calls'] == 24 and
           record['actual_parser_invocations'] == 24 and
           record['actual_Wait_or_entry_lifecycle'] is None and
           all(review[k] == v for k, v in ready['required_retained_consumer_root_fields'].items()) and
           review['actual_result_sha256'] == ready['actual_retained_Idle_consumer_sha256'],
           'Exact preceding event scope, no inherited or natural-Wait acceptance')


def code_guard(rom):
    expected = {0x8013E1C8:0x27BDFFD8, 0x8013E1DC:0x0C03CDE5,
                0x8013E20C:0x0C037BA6, 0x8013E218:0x2405000A,
                0x8013E21C:0x24060000, 0x8013E220:0x3C073F80,
                0x8013E224:0x0C039BC9, 0x8013E228:0xAFA00010,
                0x8013E238:0x37190080, 0x8013E23C:0x0C039FDF,
                0x800F3798:0x8C43084C, 0x800F37A0:0x10600008,
                0x800F37C4:0x03E00008, 0x800F37C8:0,
                0x800E7F80:0x03E00008, 0x800E7F84:0xAC450174,
                0x800E6F9C:0xAE2B0024, 0x800E0838:0x0C0381F5,
                0x800E0840:0x0C0380AA}
    F.need(all(rom.word(pc) == word for pc, word in expected.items()),
           'Captured Wait/Hammer/Tag/status-store/body-event instruction identity')
    return {hex(pc):hex(word) for pc, word in expected.items()}


def idle_pose(case, cpu, tracks, tick, top):
    case.assertEqual([cpu.read(M.TOP+o) for o in M.TRS], top)
    case.assertEqual(cpu.read(M.TOP+0x74), 0xFF7FFFFF)
    case.assertEqual(cpu.read(M.FP+0x24), 0xA)
    case.assertEqual(cpu.read(M.FP+0x198), 1)
    case.assertEqual(cpu.read(M.FP+0x86C), 0)
    case.assertEqual([cpu.read(M.FP+0x8E8+g*4) for g in (1,2,3,29)], [0]*4)
    rows = []
    for i in range(25):
        node = cpu.read(M.FP+0x8E8+(i+4)*4)
        expected = list(F.unpack_pose(tracks[i].sample(tick)))
        actual = [cpu.float_at(node+o) for o in M.TRS]
        error = max(abs(a-b) for a,b in zip(actual, expected))
        case.assertEqual(node, M.NODES+i*0x100)
        case.assertLessEqual(error, 1e-4)
        case.assertEqual(cpu.float_at(node+0x7C), tick)
        case.assertEqual(cpu.read(node+0x78), 0x3F800000)
        case.assertTrue(M.SCRIPT <= cpu.read(node+0x70) < M.SCRIPT+2084,
                        'Current Idle cursor must remain within its actual complete resource')
        rows.append(dict(game=i+4, node=node, actual=actual, expected=expected,
                         maximum_scalar_error=error, frame_word=cpu.read(node+0x7C),
                         cursor=cpu.read(node+0x70), wait_word=cpu.read(node+0x74)))
    return dict(tick=tick, roles=rows, actual_GObj_clock_word=cpu.read(M.O+0x78),
                all25_source_Idle_channels_pass_original1e_minus4=True)


def main():
    F.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Root existing resource helper/lease only')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--readiness', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args()
    ready = F.read(a.readiness)
    F.frozen(ready)
    prerequisite(ready)
    baseline, author, audit, profile = F.authority()
    F.need(ready['actual_direct_Wait_resource_reset'] is None and not a.output_dir.exists() and
           a.output_dir.resolve().is_relative_to(F.BASE), 'Fresh bounded resource-reset output')
    a.output_dir.mkdir(parents=True)
    output = a.output_dir/'direct-Wait-resource-reset.json'
    result = dict(schema='drmundo-direct-native-Wait-request-declared-resource-reset-v2', completed=False,
                  cases=[], actual_Wait_calls=0, native_resource_resets=0, Idle_pose_rows=0,
                  role_observations=0, actual_native_updates=0, rejected_callbacks=[],
                  complete_native_SetStatus_constructor_cache_world_or_actor_accepted=False,
                  natural_END_entry_ownership_audible_live_File_GPU_or_installation=False)
    case = cpu = None
    started = time.perf_counter()
    def save(): F.write(output, result)
    try:
        case = Case()
        result['ordinary_mapping'] = Q.prepare(case)
        result['retained_stream'] = E.authority(case)
        result['native_words'] = code_guard(case.rom)
        idle = case.binding('IDLE')
        binary = idle['binary']
        tracks = F.decode_tracks(binary, 26)
        case.assertEqual({t.duration for t in tracks.values()}, {96})
        case.assertTrue(all(t.loop for t in tracks.values()))
        case.assertEqual(len(binary), 2084)
        result['actual_Idle'] = dict(index=idle['index'], File=idle['file'], command=idle['command'], flags=idle['flags'],
                                    sha256=F.hashlib.sha256(binary).hexdigest(), bytes=len(binary), duration=96, loop=True)
        for slot in F.SLOTS:
            for facing in (-1,1):
                result['active_case'] = dict(source_slot=slot, facing=facing, phase='declared body resource construction/load')
                save()
                cpu = M.ordinary(case, slot, facing)
                case.fault = None
                case.observe(cpu)
                case.load(cpu)
                top = [cpu.read(M.TOP+o) for o in M.TRS]
                cpu.run(0x800E07D4, a0=M.O, limit=120000)
                case.pose(cpu, slot, 1, top)
                result['actual_native_updates'] += 1
                case.assertEqual(cpu.read(M.O+0x80), 0)
                case.assertEqual(cpu.read(M.FP+0x84C), 0)  # Declared no held item, real Hammer check still runs.
                case.assertEqual(cpu.read(M.FP+0x14C), 0)  # Ground-only direct-reset scope, no air conversion.
                case.assertEqual(cpu.read(M.FP+0xA0C), 0)  # No omitted owned cleanup callback.
                old_heap = cpu.read(M.FP+0x9D0)
                cpu.map(E.EVENT_BASE+E.OFFSET, E.SPAN)
                actual_requests, events, array_indices = [], [], set()
                counts = {name:0 for name in ENTRIES}
                original_read = cpu.read
                last_instruction = None
                def observe(address, size=4, *, instruction=False):
                    nonlocal last_instruction
                    value = original_read(address, size, instruction=instruction)
                    if instruction and address != last_instruction:
                        for name, pc in ENTRIES.items():
                            if address == pc: counts[name] += 1
                        if address == 0x800DF0F0:
                            ms = cpu.r[6]
                            events.append(dict(actor=cpu.r[4], FP=cpu.r[5], script=ms, opcode=cpu.r[7],
                                               cursor=original_read(ms+4)))
                    elif not instruction and M.ARRAY <= address < M.ARRAY+26*4:
                        array_indices.add((address-M.ARRAY)//4)
                    if instruction: last_instruction = address
                    return value
                def denied(target):
                    def reject(c):
                        result['rejected_callbacks'].append(dict(target=target, caller=c.r[31]-8, arguments=c.r[4:8]))
                        raise ValueError('Undeclared callback in direct Wait resource scope '+hex(target))
                    return reject
                def status_resource_service(c):
                    request = (c.r[4], c.r[5], c.r[6], c.r[7], c.read(c.r[29]+0x10), c.r[31]-8)
                    request_contract(*request)
                    case.assertEqual(c.read(M.FP+8), case.own_id)
                    case.assertEqual(c.read(M.FP+0x9C8), M.ATTR)
                    actual_requests.append(request)
                    # Explicit own resource-binding service. The full native
                    # SetStatus header/tail/allocations are NOT claimed executed.
                    c.map(M.SCRIPT, binary)
                    for i in range(26):
                        c.write(M.ARRAY+i*4, M.SCRIPT+(int.from_bytes(binary[i*4:i*4+4], 'big')&0xFFFF)*4)
                    saved = c.r.copy(), c.f.copy(), c.hi, c.lo, c.condition
                    try:
                        c.r[29] -= 0x100
                        c.r[17] = M.FP
                        c.write(c.r[29]+0x84, M.ATTR)
                        c.write(c.r[29]+0x90, M.O)
                        c.write(c.r[29]+0x98, 0)
                        c.float_at(c.r[29]+0x9C, 1.)
                        c.r[11] = 0xA
                        c.ordinary(0x800E6F9C)
                        c.run(0x800E766C, stop_at=0x800E780C, limit=120000)
                        case.assertEqual({c.read(M.AOBJS+(i*10+t)*0x24+5,1) for i in range(25) for t in range(10)}, {0})
                        c.write(M.FP+0x86C, E.EVENT_BASE+E.OFFSET)
                        c.float_at(M.FP+0x868, 1.)
                        c.run(0x800E0830, a0=M.O, limit=120000)
                    finally:
                        c.r[:], c.f[:], c.hi, c.lo, c.condition = saved
                    result['native_resource_resets'] += 1
                for target in set(cpu.traps)|{0x800F3938,0x800DEE98,0x800E8C70,0x800EABDC,0x800269C0}:
                    if target != 0x800EB648:
                        cpu.traps[target] = denied(target)
                cpu.traps[0x800E6F24] = status_resource_service
                case.assertFalse(any(pc in cpu.traps for pc in (*ENTRIES.values(), 0x800E02A8,0x800E07D4)))
                cpu.read = observe
                result['active_case']['phase'] = 'actual Wait/Hammer/Tag with explicit resource service'
                try:
                    cpu.run(WAIT, a0=M.O, limit=400000)
                    result['actual_Wait_calls'] += 1
                    case.assertEqual(len(actual_requests), 1)
                    case.assertEqual(array_indices, set(range(25)),
                                     'Actual Wait reload consumes25 body entries, never heavy compatibility26')
                    case.assertEqual([e['opcode'] for e in events], [47,0])
                    case.assertEqual([(e['actor'],e['FP'],e['script']) for e in events], [(M.O,M.FP,M.FP+0x868)]*2)
                    case.assertEqual([e['cursor'] for e in events], [E.EVENT_BASE+E.OFFSET,E.EVENT_BASE+E.OFFSET+4])
                    case.assertEqual(cpu.read(M.FP+0x174), 120)
                    case.assertEqual(cpu.read(M.FP+0x192,1)&0x80, 0x80)
                    case.assertEqual(cpu.read(M.FP+0x190)>>29, 3)
                    case.assertEqual(cpu.read(M.FP+0x190,1)&8, 0)
                    case.assertEqual(cpu.read(M.FP+0x9D0), old_heap)
                    case.assertEqual(cpu.read(M.FP+0xA0C), 0)
                    poses = [idle_pose(case,cpu,tracks,0,top)]
                    cpu.run(0x800E0830, a0=M.O, limit=120000)
                    result['actual_native_updates'] += 1
                    poses.append(idle_pose(case,cpu,tracks,1,top))
                    case.assertEqual([e['opcode'] for e in events], [47,0])
                    case.assertEqual(counts,dict(Wait=1,HammerCheck=1,PlayerTagWait=1,native_loader=1,
                                                native_body_and_events=2,native_event_handler=2))
                    result['Idle_pose_rows'] += 2
                    result['role_observations'] += 50
                    result['cases'].append(dict(source_slot=slot,facing=facing,source_quarter_before_direct_reset=1,
                        actual_requests=actual_requests,actual_events=events,native_entries=counts,Idle_poses=poses,
                        actual_native_array_indices=sorted(array_indices),
                        actual_after=case.resource_state(cpu),anim_heap_before_after=[old_heap,cpu.read(M.FP+0x9D0)],
                        all250_AObj_reset_by_actual_loader=True,explicit_SetStatus_resource_service=True,
                        omitted_native_graphics_cache_refresh_service_only=True,
                        full_native_SetStatus_header_tail_or_natural_END_not_executed=True))
                finally:
                    cpu.read = original_read
                save()
        F.need((len(result['cases']),result['actual_Wait_calls'],result['native_resource_resets'],result['Idle_pose_rows'],
                result['role_observations'],result['actual_native_updates']) == (4,4,4,8,200,8),
               'Four fresh direct Wait-request resets only, not natural END or actor acceptance')
        F.need(result['rejected_callbacks'] == [] and F.S.baseline265() == baseline, 'No undeclared callbacks/current265 mutation')
        F.frozen(ready)
        result.update(completed=True,pass_direct_Wait_request_resource_reset_only=True,
                      helper_sha256=F.sha(__file__),actual_readiness_sha256=F.sha(a.readiness),seconds=time.perf_counter()-started)
        save()
    except BaseException as error:
        result['exception'] = traceback.format_exc()
        if case is not None: result['fault_before_any_restore'] = case.fault
        if cpu is not None:
            result['actual_PC'] = cpu.pc
            result['actual_registers'] = cpu.r
        try: save()
        except BaseException: error.add_note('Secondary direct-Wait diagnostic failure: '+traceback.format_exc())
        raise


if __name__ == '__main__':
    main()
