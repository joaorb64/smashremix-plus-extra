"""Three matched ground resources on real Demo DObjs/GC AObjs/animation heap.

Readset-only successor: all imported repository Python sources outside the
locked .venv are protected, including SSB.py and smashremix_extra packages.

Integer first, then a separately gated quarter-speed replay. Each facing gets
one genuine fresh Demo; each role gets one genuine native SetStatus/File load.
The native animation/transform player advances continuously. Registered input,
motion events after initial SetStatus, physics/map/scheduler, RSP/GPU, complete
scene8Mi capacity, four players, public and manual acceptance remain open.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from scripts.subzero.compiled_ground_compact_private_v1 import CapturedGroundCompact104
from scripts.subzero import ground_compact_native_demo_v2 as N
from scripts.subzero import ground_compact_private_contract_v1 as Q
from scripts.subzero import rotation_cubic_v1 as R
from scripts.subzero import finite_rotation_cubic_v1 as F
from scripts.subzero import transition_six_rotation_cubic_v1 as S
from scripts.subzero import transition_canonical_tail_cubic_v1 as T
from scripts.godzilla.motion_samples import sample16
import model_files as MF
import figatree as FT

C = Q.C
SLOTS = ('DASH', 'RUN', 'RUN_BRAKE')
FALSE_SCOPE = 'registered_player_motion_events_after_SetStatus_physics_map_scheduler_full_scene8Mi_four_players_RSP_GPU_public_manual_accepted'
SPEED_SHA = '47f1d798902c317cbc8106b930711b6100397ce74679084c92e9d2a80b29deea'
# Native literal/load/store witnesses distinguish NULL from initial CHANGED.
SENTINEL_WORDS = ((0x80008F28, 0xC424DD64), (0x8003DD64, 0xFF7FFFFF),
                  (0x800091C8, 0xC426DD70), (0x8003DD70, 0xFF7FFFFF),
                  (0x8000BD44, 0xC424DDD0), (0x8000BD50, 0xE4840074),
                  (0x8003DDD0, 0xFEFFFFFF))


def helper_readset():
    # Include the actually imported local modules. Never manufacture a frozen
    # closure by assigning another module's globals or by editing old helpers.
    result = {}
    for module in list(sys.modules.values()):
        name = getattr(module, '__file__', None)
        if name:
            path = Path(name).resolve()
            if path.is_relative_to(ROOT) and not path.is_relative_to(ROOT/'.venv'):
                if path.suffix == '.py' and path.is_file():
                    result[str(path)] = C.sha(path)
    result[str(Path(__file__).resolve())] = C.sha(Path(__file__))
    return result


def typed_samples(view, slot, step):
    raw = view.bindings[slot]['binary']
    if C.digest(raw) != Q.MOTIONS[slot]['sha256']:
        raise ValueError('Exact saved/reviewed compiled typed packet required')
    scripts = R.slices(raw)
    old = R.slices(bytes.fromhex(view.view['profile']['predecessor_packet_hex'][slot]))
    changed = R.ARMS if slot == 'RUN' else S.CHANGED
    for joint, script in enumerate(scripts):
        if joint not in changed:
            if script != old[joint]:
                raise ValueError('Protected native body script differs from public102 authority')
        elif slot == 'RUN':
            R.read_arm(script)
        elif slot == 'DASH':
            F.read_arm(slot, script)
        else:
            endpoints, tail = T.linear_tail(old[joint])
            expected_step = R.header(10, R.ALL_FLAGS)+R.words(R.signed(endpoints[20], (9,)))
            if (len(script) != 624 or script[500:] != expected_step+tail
                    or int.from_bytes(script[:2], 'big') != 10 << 11 | R.ALL_FLAGS << 1):
                raise ValueError('Declared BRAKE zero-time STEP20/exact canonical LIN tail differs')
            ptr = 20
            for _ in range(20):
                rate = int.from_bytes(script[ptr:ptr+2], 'big')
                cub, duration = struct.unpack_from('>HH', script, ptr+8)
                if (rate != 6 << 11 | R.ROT_FLAGS << 1
                        or cub != 4 << 11 | R.ROT_FLAGS << 1 | 1 or duration != 1):
                    raise ValueError('BRAKE prefix is not the declared20 RATE/CUB one-tick intervals')
                ptr += 24
            if ptr != 500:
                raise ValueError('BRAKE source-prefix boundary differs')
    terminal = 40 if slot == 'RUN' else Q.MOTIONS[slot]['duration']+8
    count = round(terminal/step)+1
    all_values, expected_tracks = [], []
    for script in scripts:
        info = {}
        values, end = (FT.simulate16(script, 0, count, info=info) if step == 1.
                       else sample16(script, 0, count, info=info, step=step))
        wanted_end = round(Q.MOTIONS[slot]['duration']/step)
        if (end != wanted_end or info.get('looped', False) is not Q.MOTIONS[slot]['loop']
                or len(values) != count or any(set(row) != set(R.BITS) for row in values)):
            raise ValueError('Compiled typed native stream duration/loop/explicit-track domain differs')
        all_values.append([[row[bit] for bit in R.BITS] for row in values])
        expected_tracks.append(sorted(bit+1 for bit in R.BITS))
    samples = [[all_values[j][i] for j in range(26)] for i in range(count)]
    if slot == 'RUN':
        period = round(20/step)
        if samples[:period+1] != samples[period:]:
            raise ValueError('Two complete host native-stream periods differ')
    elif any(row != samples[-1] for row in samples[round(Q.MOTIONS[slot]['duration']/step):]):
        raise ValueError('Finite actual typed stream does not hold through8 suffix ticks')
    if slot == 'RUN_BRAKE':
        for joint, script in enumerate(old):
            values, _ = (FT.simulate16(script, 0, count) if step == 1.
                         else sample16(script, 0, count, step=step))
            for index in range(round(20/step), count):
                if samples[index][joint] != [values[index][bit] for bit in R.BITS]:
                    raise ValueError('All26 native scalar BRAKE20..30+suffix differs from canonical tail')
    return samples, expected_tracks


def row_domain(mode):
    step = 1. if mode == 'integer' else .25
    return [(facing, slot, index, index*step) for facing in (-1, 1) for slot in SLOTS
            for index in range(round((40 if slot == 'RUN' else Q.MOTIONS[slot]['duration']+8)/step)+1)]


def require_integer(path, view, helpers):
    prior = C.read(path)
    if (prior['schema'] != 'subzero-private104-real-Demo-ground3-consumer-v4'
            or prior['mode'] != 'integer' or prior['passed'] is not True
            or prior['rom_sha256'] != view.build['rom_sha256']
            or prior['symbols_sha256'] != view.build['symbols_sha256']
            or prior['source104_manifest_sha256'] != view.build['source_manifest_sha256']
            or prior['input_helper_RAW'] != helpers or prior['finally_all_readsets_unchanged'] is not True
            or prior[FALSE_SCOPE] is not False
            or prior['native_Demo_constructor_and_destroy_executed'] is not True
            or prior['actual_native_animation_heap_and_GC_AObj_allocation_executed'] is not True):
        raise ValueError('A fresh complete same-closure integer Demo consumer pass is mandatory')
    if [(r['facing'], r['slot'], r['sample_index'], r['logical_tick']) for r in prior['rows']] != row_domain('integer'):
        raise ValueError('Integer receipt exact236-row domain differs')
    if (len(prior['contexts']) != 2 or len(prior['resources']) != 6
            or any(not math.isfinite(r['actual25_TRS_error']) or r['actual25_TRS_error'] > 1e-4 for r in prior['rows'])):
        raise ValueError('Integer receipt lacks complete bounded body/resource/allocation witnesses')
    return C.sha(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--baseline-capture', type=Path, required=True)
    parser.add_argument('--mode', choices=('integer', 'quarter'), required=True)
    parser.add_argument('--integer', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    capture, output = args.capture.resolve(), args.output.resolve()
    if (os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1' or output.exists()
            or output.is_relative_to(capture) or not output.is_relative_to(capture.parent)
            or (args.mode == 'quarter') != (args.integer is not None)):
        raise ValueError('Existing sole lease/fresh sibling report/explicit prior gate required')
    report = dict(schema='subzero-private104-real-Demo-ground3-consumer-v4', passed=False,
                  mode=args.mode, rows=[], contexts=[], resources=[], code_readset_scope='all imported repository Python sources outside locked .venv', **{FALSE_SCOPE: False})
    protected, view, context, error, helpers = {}, None, None, None, None
    try:
        view = CapturedGroundCompact104(capture, args.baseline_capture)
        helpers = helper_readset()
        protected = dict(helpers)
        for name, digest in N.PRIMARY.items():
            path = ROOT/name
            if C.sha(path) != digest:
                raise ValueError('Pinned primary native ABI source differs: '+name)
            protected[str(path)] = digest
        for path in (capture/'build.json', capture/'File.asm', view.rom_path, view.symbol_path):
            protected[str(path)] = C.sha(path)
        protected.update(view.baseline_readset)
        prior = None
        if args.mode == 'quarter':
            prior = require_integer(args.integer.resolve(), view, helpers)
            protected[str(args.integer.resolve())] = prior
        me, ce = (view.table[view.definitions[name]] for name in ('SUBZERO_MAIN', 'SUBZERO_CHARACTER'))
        fighter = MF.load(view.processed/'main.bin', view.processed/'character.bin',
                          main_int_head=me.tbl, main_ext_head=me.res, char_int_head=ce.tbl)
        if FT.joint_order(fighter, 1) != list(range(4, 29)) or view.profile['engine']['common_start'] != 4:
            raise ValueError('Actual Main flags1 traversal is not source0..24/game4..28')
        step = 1. if args.mode == 'integer' else .25
        samples = {slot: typed_samples(view, slot, step) for slot in SLOTS}
        report.update(rom_sha256=view.build['rom_sha256'], symbols_sha256=view.build['symbols_sha256'],
            build_sha256=C.sha(capture/'build.json'), source104_manifest_sha256=view.build['source_manifest_sha256'],
            fighter_id=view.fighter_id, actual_File_count=view.table_count, integer_receipt_sha256=prior,
            input_helper_RAW=helpers, native_local_TRS_bound=1e-4, native_clock_bound=1e-5,
            declared_graph='Genuine native Demo TopN plus ordinary25 from matching Main;source program26 is unused',
            native_animation_heap_scope='Actual native FTData+74 request/native malloc/FP+9D0;File write ownership and whole relocated motion verified',
            AObj_scope='Real gcGetAObjSetNextAlloc/malloc0x24-align4/add/remove/free chains;no supplied AObj bank',
            primary_native_ABI_RAW=N.PRIMARY,
            boundaries=['ROM DMA', 'VPK', 'libc bzero', 'unused particle registration',
                        'recursive aligned File-size service only during genuine roster sizing'],
            motion_events='Native SetStatus initial setup executes;subsequent calls are800E07D4 animation/transform only')
        for facing in (-1, 1):
            context = N.DemoContext(view, facing)
            q = context.q
            if (args.mode == 'quarter'
                    and hashlib.sha256(context.rom.block(0x8000BAA0, 0xAC)).hexdigest() != SPEED_SHA):
                raise ValueError('Genuine speed API/traversal text differs from qualified primary ABI')
            for address, expected_word in SENTINEL_WORDS:
                if context.rom.word(address) != expected_word or q.read(address) != expected_word:
                    raise ValueError('Actual resident NULL/CHANGED animation literal or native consumer differs')
            first_pool_size = None
            for slot in SLOTS:
                binding = view.bindings[slot]
                pose_rows, track_ids = samples[slot]
                before = dict(q.entry_counts)
                load = context.set_motion(binding)
                if any(q.float_at(node+0x78) != 1. for node in [context.top]+context.body):
                    raise ValueError('Genuine new status did not initialize actual tree speed1')
                if args.mode == 'quarter':
                    context.set_quarter_speed()
                allocation_peak = len({r['result'] for r in q.events if r['name'] == 'AObj_get'})
                if first_pool_size is None:
                    first_pool_size = allocation_peak
                elif allocation_peak != first_pool_size:
                    raise ValueError('Same explicit track domain unexpectedly allocates additional AObj storage')
                for index, expected in enumerate(pose_rows):
                    tick = index*step
                    if index:
                        context.advance()
                    actual = context.pose()
                    if any(not math.isfinite(value) for row in actual for value in row):
                        raise ValueError('Native body produced nonfinite local TRS')
                    difference = max(abs(a-b) for got, want in zip(actual, expected[:25]) for a,b in zip(got, want))
                    aobjs = context.topology_and_aobjs()
                    if any(sorted(a['track'] for a in row['AObjs']) != track_ids[row['source_joint']] for row in aobjs):
                        raise ValueError('Real AObj linked tracks differ from compiled explicit native programs')
                    clock = q.float_at(context.actor+0x78)
                    duration = Q.MOTIONS[slot]['duration']
                    wanted_clock = tick % 20 if slot == 'RUN' else tick if tick < duration else 0.
                    ended = all(row['anim_wait_word'] == 0xFF7FFFFF for row in aobjs)
                    report['rows'].append(dict(facing=facing, slot=slot, sample_index=index, logical_tick=tick,
                        actual25_TRS_error=difference, native_GObj_clock=clock,
                        native_body_all_NULL_wait=ended, actual_body_AObjs=sum(len(row['AObjs']) for row in aobjs),
                        native_global_AObj_active=q.read(N.AOBJ_ACTIVE), actual_Task_cursor=q.read(N.HEAP_CURSOR)))
                    if (difference > 1e-4 or not math.isfinite(clock) or abs(clock-wanted_clock) > 1e-5
                            or q.read(context.fp+0x24) != binding['action'] or q.read(context.fp+0x198) != 1):
                        raise ValueError('Native continuous body/clock/status/flags violates its original bound')
                    if slot != 'RUN' and ended is not (tick >= duration):
                        raise ValueError('Native finite END/8suffix terminal-wait timing differs')
                delta = {name: q.entry_counts[name]-before[name] for name in before}
                pointers = sorted(q.motion_pointer_reads.get(binding['file'], set()))
                if (delta['File_force'] != 1 or delta['animation_player'] != len(pose_rows)
                        or pointers != list(range(25))):
                    raise ValueError('Expected one real File/status load and continuous actual player calls')
                report['resources'].append(dict(facing=facing, slot=slot, **load,
                    source_programs=26, executed_body_DObjs=25, compatibility_program26_executed=False,
                    native_entry_counts=delta, real_AObj_unique_allocations=allocation_peak,
                    actual_native_pointer_array_indices_read=pointers,
                    native16_script_max_read_end_offset=q.motion_script_read_max.get(binding['file']),
                    final_actual_track_lists=context.topology_and_aobjs(),
                    native_BRAKE_STEP20_and_canonical_tail_observed=slot == 'RUN_BRAKE',
                    native_RUN_two_complete_wraps_observed=slot == 'RUN'))
            active_before_destroy = q.read(N.AOBJ_ACTIVE)
            context.destroy()
            if q.read(N.AOBJ_ACTIVE) != 0:
                raise ValueError('Native Demo destructor did not return every live AObj to its actual pool')
            report['contexts'].append(dict(facing=facing,
                actual_derived_roster_count=context.files.fighter_count,
                all_actual_roster_sizing_rows=context.roster_sizes,
                actual_sizing_table_field_write_counts=sorted(q.sizing_writes.items()),
                own_native_sizing_row=context.own_sizes,
                native_size_service_requests=context.size_requests,
                native_initialization=context.native_context_receipt,
                genuine_GC_setup_words=context.native_GC_setup_words,
                default_FTDesc=context.default_descriptor.hex(), submitted_FTDesc=context.submitted_descriptor.hex(),
                actual_Demo_GObj=context.actor, actual_FP=context.fp,
                actual_FTData=context.ft_data, observed_native_FTData74_after_init=context.anim_size,
                actual_FP9D0_after_constructor=context.constructor_fp_heap,
                constructor_TopN_TRS_words=context.constructor_top_TRS,
                real_animation_heap=context.anim, real_animation_heap_bytes=context.anim_size,
                native_Task_malloc_ledger=q.malloc_rows, final_Task_cursor=q.read(N.HEAP_CURSOR),
                native_AObj_active_before_destroy=active_before_destroy, native_AObj_active_after_destroy=0,
                native_FP_pool_roundtrip_exact=True, entire_relocated_Main_model_unchanged=True,
                DMA_reads=context.files.dma_reads, VPK_outputs=context.files.decompressions))
        identities = [(r['facing'], r['slot'], r['sample_index'], r['logical_tick']) for r in report['rows']]
        if identities != row_domain(args.mode) or len(report['resources']) != 6:
            raise ValueError('Fresh native role/facing/sample coverage is incomplete or duplicated')
        report.update(passed=True, row_count=len(report['rows']),
            max_actual25_TRS_error=max(r['actual25_TRS_error'] for r in report['rows']),
            native_Demo_constructor_and_destroy_executed=True,
            actual_native_animation_heap_and_GC_AObj_allocation_executed=True,
            no_host_FP_status_timer_pose_or_native_heap_pointer_writes=True)
    except BaseException as exc:
        error = exc
        report.update(exception_type=type(exc).__name__, exception=str(exc),
                      traceback=''.join(traceback.format_exception(type(exc), exc, exc.__traceback__)))
        if hasattr(exc, 'native_demo_fault'):
            report['first_fault'] = exc.native_demo_fault
        if context is not None:
            q = context.q
            report.setdefault('first_fault', dict(pc=q.pc, ra=q.r[31], sp=q.r[29], registers=list(q.r),
                                         watched_pending=q.pending, recent_watched_events=q.events[-20:],
                                         last_service_calls=q.calls[-16:]))
    finally:
        report['finally_all_readsets_unchanged'] = bool(protected) and all(C.sha(Path(p)) == digest for p,digest in protected.items())
        if helpers is not None:
            report['finally_all_readsets_unchanged'] &= helper_readset() == helpers
        if view is not None:
            report['finally_all_readsets_unchanged'] &= (
                C.inventory(view.package) == view.build['source_inputs_sha256']
                and C.inventory(view.processed) == view.build['processed_inputs_sha256']
                and C.inventory(view.baseline_capture/'inputs') == view.baseline_RAW)
        if report['finally_all_readsets_unchanged'] is not True:
            report['passed'] = False
            if error is None:
                error = ValueError('Actual helper/capture/source/processed read set changed')
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('xb') as stream:
            stream.write(C.encode(report))
    if error is not None:
        raise error.with_traceback(error.__traceback__)
    print(json.dumps(dict(passed=True, mode=args.mode, rows=report['row_count'],
                         max_TRS=report['max_actual25_TRS_error'], GPU_or_public=False)))


if __name__ == '__main__':
    main()
