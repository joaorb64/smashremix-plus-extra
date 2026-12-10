"""Bounded real-Demo native16 movement consumer for the exact saved source70.

Smoke first proves the fresh resource context, one CUB interval and an actual
JumpBack palette borrow (two roles, five rows each). Full mode
then observes five finite Actions, both facings, every quarter and8 END suffix
ticks, with one status/resource load per role and no per-tick reset. Initial
SetStatus/Command executes; subsequent updates are animation/transform only.
This is not Man movement, registered callbacks, a complete scene, GPU or play.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from scripts.skellington.movement_source70_compiled_v1 import CapturedMovement107, AUTHOR_SHA
from scripts.skellington import movement_native_demo_v3 as N
from scripts.skellington import movement_source70_preview_context_v2 as SOURCE
from scripts.skellington import movement_rotation_cubic_v1 as CODEC
from scripts.skellington_humanoid.animation import unpack_pose
from scripts.godzilla.motion_samples import sample16
import model_files as MF
import figatree as FT

SCHEMA = 'skellington-source70-real-Demo-native16-quarter-consumer-v2'
SPEED_SHA = '47f1d798902c317cbc8106b930711b6100397ce74679084c92e9d2a80b29deea'
SENTINELS = ((0x80008F28,0xC424DD64), (0x8003DD64,0xFF7FFFFF),
             (0x800091C8,0xC426DD70), (0x8003DD70,0xFF7FFFFF),
             (0x8000BD44,0xC424DDD0), (0x8000BD50,0xE4840074),
             (0x8003DDD0,0xFEFFFFFF), (0x8003DD68,0xFF7FFFFF))
BITS = (0,1,2,4,5,6,7,8,9)
SCOPE = 'Man_scheduler_physics_map_full_scene8Mi_four_players_RSP_GPU_or_manual_accepted'


def encode(value):
    return (json.dumps(value,indent=2,allow_nan=False)+'\n').encode()


def helper_readset():
    result = {}
    for module in list(sys.modules.values()):
        name = getattr(module,'__file__',None)
        if name:
            path = Path(name).resolve()
            if path.suffix == '.py' and path.is_relative_to(ROOT) and not path.is_relative_to(ROOT/'.venv'):
                result[str(path)] = SOURCE.sha(path)
    result[str(Path(__file__).resolve())] = SOURCE.sha(Path(__file__))
    return result


def domain(mode):
    return [(f,s,i,i/4) for f in ((-1,) if mode == 'smoke' else (-1,1))
            for s in (('USP_GROUND','JUMP_BACK') if mode == 'smoke' else SOURCE.SLOTS)
            for i in range(5 if mode == 'smoke' else 4*(SOURCE.DURATIONS[s]+8)+1)]


def samples(view,slot,mode):
    raw = view.bindings[slot]['binary']
    tracks = CODEC.decode_mixed(slot,raw)
    count = 5 if mode == 'smoke' else 4*(SOURCE.DURATIONS[slot]+8)+1
    all_values = []
    for j,script in enumerate(CODEC.slices(raw)):
        info = {}
        values,end = sample16(script,0,count,info=info,step=.25)
        # A short smoke ends before the finite EOF; its complete grammar/duration
        # is authenticated independently by the strict typed decoder above.
        if (len(values) != count or info.get('looped',False)
                or (mode != 'smoke' and end != 4*SOURCE.DURATIONS[slot])
                or any(set(row) != set(BITS) for row in values)):
            raise ValueError('Independent native-stream explicit26/9/finite sample domain differs')
        rows = [[row[bit] for bit in BITS] for row in values]
        if any(max(abs(a-b) for a,b in zip(row,unpack_pose(tracks[j].sample(i/4)))) > 1e-6
               for i,row in enumerate(rows)):
            raise ValueError('Strict typed and independent generic fractional readers disagree')
        all_values.append(rows)
    return [[all_values[j][i] for j in range(26)] for i in range(count)]


def material_palette_lifetimes(context,event_start):
    """Account for native palette AObjs without treating them as body tracks.

    objman gcAddAObjForMObj/gcRemoveAObjFromMObj use the same native allocator
    as DObj tracks. Actual ROM spans are guarded by the V3 observer. Track22 is
    nGCAnimTrackPaletteID in the pinned primary objdef.h; no general material
    allowance or larger body pool is inferred from this one concrete case.
    """
    q = context.q
    members = {}
    for joint,node in enumerate([context.top]+context.body):
        pointer = q.read(node+0x80)
        while pointer:
            if pointer in members or len(members) >= len(q.malloc_rows):
                raise ValueError('Actual owned MObj traversal is cyclic or unbounded')
            owners = [r for r in q.malloc_rows if r['name'] == 'malloc'
                      and r['result'] <= pointer and pointer+0xA8 <= r['result']+r['args'][0]]
            if not owners:
                raise ValueError('Actual MObj lacks native allocated sizeof extent')
            members[pointer] = joint-1 if joint else None
            pointer = q.read(pointer)
    observed = q.events[event_start:]
    material = [r for r in observed if r['name'] in ('AObj_add_MObj','AObj_remove_MObj')]
    pairs,empty_resets,opened = [],[],None
    for row in material:
        mobj = row['args'][0]
        if mobj not in members:
            raise ValueError('Palette AObj belongs outside this actual actor MObj tree')
        if row['name'] == 'AObj_add_MObj':
            if (opened is not None or row['args'][1] != 22
                    or row['material_head_before'] != 0
                    or row['material_head_after'] != row['result']
                    or row['material_track_after'] != 22
                    or row['AObj_active_before'] != 225 or row['AObj_active_after'] != 226):
                raise ValueError('Native material borrow is not one palette-only temporary AObj')
            opened = row
        else:
            if row['material_head_before'] == 0:
                if (row['material_head_after'] != 0
                        or row['material_wait_after'] != q.read(0x8003DD68)
                        or row['AObj_active_before'] != 225+int(opened is not None)
                        or row['AObj_active_after'] != row['AObj_active_before']
                        or row['native_free_head_after'] != row['native_free_head_before']):
                    raise ValueError('Empty native material reset changed the real object/free pool')
                empty_resets.append(row)
                continue
            if (opened is None or mobj != opened['args'][0]
                    or row['material_head_before'] != opened['result']
                    or row['material_head_after'] != 0
                    or row['material_wait_after'] != q.read(0x8003DD68)
                    or row['native_free_head_after'] != opened['result']
                    or row['AObj_active_before'] != 226 or row['AObj_active_after'] != 225):
                raise ValueError('Native palette borrow did not return exactly once to its real free pool')
            pairs.append(dict(MObj=mobj,source_joint=members[mobj],track=22,
                              AObj=opened['result'],native_add=opened,native_remove=row))
            opened = None
    if opened is not None:
        raise ValueError('Native palette borrow remains live after status initialization')
    gets = [r for r in observed if r['name'] == 'AObj_get' and r['return_pc'] == 0x80008F58]
    returns = [r for r in observed if r['name'] == 'AObj_return' and r['return_pc'] == 0x80008FDC]
    if ([r['result'] for r in gets] != [r['AObj'] for r in pairs]
            or [r['args'][0] for r in returns] != [r['AObj'] for r in pairs]
            or len({r['AObj'] for r in pairs}) > 1):
        raise ValueError('Observed MObj/native allocator get-return cardinality or single-object reuse differs')
    body = context.topology_and_aobjs()
    linked = {a['address'] for row in body for a in row['AObjs']}
    if len(linked) != 225 or any(r['AObj'] in linked for r in pairs):
        raise ValueError('Returned palette object aliases a live ordinary-body track')
    return pairs,empty_resets


def require_smoke(path,view,helpers):
    raw = json.loads(path.read_bytes())
    if (raw['schema'] != SCHEMA or raw['mode'] != 'smoke' or raw['passed'] is not True
            or raw['source_author_sha256'] != AUTHOR_SHA
            or raw['rom_sha256'] != view.build['rom_sha256']
            or raw['symbols_sha256'] != view.build['symbols_sha256']
            or raw['input_helper_RAW'] != helpers or raw['finally_all_readsets_unchanged'] is not True
            or raw[SCOPE] is not False
            or [(r['facing'],r['slot'],r['sample_index'],r['logical_tick']) for r in raw['rows']] != domain('smoke')
            or len(raw['contexts']) != 1 or len(raw['resources']) != 2
            or not raw['resources'][1]['native_material_palette_borrows']
            or any(not math.isfinite(r['actual25_TRS_error']) or r['actual25_TRS_error'] > 1e-4 for r in raw['rows'])):
        raise ValueError('Exact passed same-closure smoke/native context is required before full mode')
    return SOURCE.sha(path)


def main():
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--capture',type=Path,required=True)
    p.add_argument('--source-study',type=Path,required=True)
    p.add_argument('--mode',choices=('smoke','full'),required=True)
    p.add_argument('--smoke',type=Path)
    p.add_argument('--output',type=Path,required=True)
    args = p.parse_args()
    output,capture = SOURCE.safe(args.output),SOURCE.safe(args.capture)
    if (os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1' or output.exists()
            or output.is_relative_to(capture) or not output.is_relative_to(capture.parent)
            or (args.mode == 'full') != (args.smoke is not None)):
        raise ValueError('Existing sole lease/fresh sibling report/explicit smoke gate required')
    report = dict(schema=SCHEMA,mode=args.mode,passed=False,rows=[],contexts=[],resources=[],**{SCOPE:False})
    protected,view,context,error,helpers = {},None,None,None,None
    try:
        view = CapturedMovement107(capture,args.source_study)
        helpers = helper_readset()
        protected = dict(helpers)
        protected.update(view.readset)
        for relative,digest in N.PRIMARY.items():
            path = ROOT/relative
            if SOURCE.sha(path) != digest:
                raise ValueError('Pinned primary native ABI differs: '+relative)
            protected[str(path)] = digest
        prior = None
        if args.mode == 'full':
            prior = require_smoke(SOURCE.safe(args.smoke),view,helpers)
            protected[str(SOURCE.safe(args.smoke))] = prior
        me,ce = (view.table[view.definitions[n]] for n in ('SKELLINGTON_MAIN','SKELLINGTON_CHARACTER'))
        fighter = MF.load(view.processed/'main.bin',view.processed/'character.bin',
            main_int_head=me.tbl,main_ext_head=me.res,char_int_head=ce.tbl)
        if FT.joint_order(fighter,1) != list(range(4,29)) or view.profile['engine']['common_start'] != 4:
            raise ValueError('Matching Main flags1 is not ordinary25 source0..24/game4..28')
        roles = ('USP_GROUND','JUMP_BACK') if args.mode == 'smoke' else SOURCE.SLOTS
        expected = {s:samples(view,s,args.mode) for s in roles}
        report.update(source_author_sha256=AUTHOR_SHA,source107_RAW=view.source['RAW'],
            rom_sha256=view.build['rom_sha256'],symbols_sha256=view.build['symbols_sha256'],
            build_sha256=SOURCE.sha(capture/'build.json'),fighter_id=view.fighter_id,
            input_helper_RAW=helpers,smoke_receipt_sha256=prior,resource_reader=view.summary(),
            native_local_TRS_bound=1e-4,native_clock_bound=1e-5,
            engine_context='Fresh null publishers;native786C full dependency load before ctor;native7710 cache publication then strict3 resident-publisher/extent checks',
            boundaries=['ROM DMA','VPK','libc bzero','unused particle registration',
                        'recursive aligned File-size service only during genuine roster sizing'],
            subsequent_updates='Genuine800E07D4 animation/transform only;registered events/physics/map/scheduler not driven',
            no_Command_parser_trap_host_bank_repair_or_FP_pose_clock_writes=True)
        for facing in ((-1,) if args.mode == 'smoke' else (-1,1)):
            # Retain the partially initialized observer on a constructor/cache
            # refusal, without changing any native construction step.
            context = N.DemoContext.__new__(N.DemoContext)
            N.DemoContext.__init__(context,view,facing)
            q = context.q
            cache_owners = {}
            for role,row in context.full_kind_file_setup['published_files'].items():
                owners = [r for r in q.malloc_rows if r['name'] == 'malloc' and r['args'][0] > 0
                          and r['result'] <= row['base']
                          and row['base']+row['payload_bytes'] <= r['result']+r['args'][0]]
                if len(owners) != 1:
                    raise ValueError('Resident '+role+' lacks one actual native Task-allocation extent')
                cache_owners[role] = dict(pointer=owners[0]['result'],bytes=owners[0]['args'][0],
                    alignment=owners[0]['args'][1],caller_return=owners[0]['return_pc'])
            if hashlib.sha256(context.rom.block(0x8000BAA0,0xAC)).hexdigest() != SPEED_SHA:
                raise ValueError('Genuine once-only speed API/traversal text differs')
            for at,word in SENTINELS:
                if context.rom.word(at) != word or q.read(at) != word:
                    raise ValueError('Resident native NULL/CHANGED literal or its consumer differs')
            first_pool = None
            known_material_scratch = set()
            for slot in roles:
                binding = view.bindings[slot]
                before = dict(q.entry_counts)
                event_start = len(q.events)
                load = context.set_motion(binding)
                if any(q.float_at(n+0x78) != 1. for n in [context.top]+context.body):
                    raise ValueError('Real status did not initialize every native animation speed1')
                context.set_quarter_speed()
                pool_addresses = {r['result'] for r in q.events if r['name'] == 'AObj_get'}
                palette,empty_material_resets = material_palette_lifetimes(context,event_start)
                known_material_scratch.update(r['AObj'] for r in palette)
                if first_pool is None:
                    first_pool = set(pool_addresses)
                    if len(first_pool) != 25*len(BITS):
                        raise ValueError('Initial explicit25x9 body pool differs')
                extra = pool_addresses-first_pool
                if len(extra) > 1 or not extra <= known_material_scratch:
                    raise ValueError('Native pool growth is not the single proven returned material/palette object')
                if args.mode == 'smoke' and slot == 'JUMP_BACK' and not palette:
                    raise ValueError('Fresh smoke must actually exercise JumpBack material/palette borrowing')
                pool = len(pool_addresses)
                for index,wanted in enumerate(expected[slot]):
                    tick = index/4
                    if index:
                        context.advance()
                    actual = context.pose()
                    if any(not math.isfinite(v) for row in actual for v in row):
                        raise ValueError('Native local TRS is nonfinite')
                    difference = max(abs(a-b) for got,want in zip(actual,wanted[:25]) for a,b in zip(got,want))
                    aobjs = context.topology_and_aobjs()
                    if {r['result'] for r in q.events if r['name'] == 'AObj_get'} != pool_addresses:
                        raise ValueError('Continuous player unexpectedly grew its already-accounted native pool')
                    if any(sorted(a['track'] for a in r['AObjs']) != [b+1 for b in BITS] for r in aobjs):
                        raise ValueError('Actual native linked AObj track domain differs')
                    clock = q.float_at(context.actor+0x78)
                    ended = all(r['anim_wait_word'] == 0xFF7FFFFF for r in aobjs)
                    wanted_clock = tick if tick < SOURCE.DURATIONS[slot] else 0.
                    report['rows'].append(dict(facing=facing,slot=slot,sample_index=index,logical_tick=tick,
                        actual25_TRS_error=difference,native_GObj_clock=clock,native_all_NULL_wait=ended,
                        actual_linked_AObjs=sum(len(r['AObjs']) for r in aobjs),
                        native_global_AObj_active=q.read(N.AOBJ_ACTIVE),Task_cursor=q.read(N.HEAP_CURSOR)))
                    if (difference > 1e-4 or not math.isfinite(clock) or abs(clock-wanted_clock) > 1e-5
                            or ended is not (tick >= SOURCE.DURATIONS[slot])
                            or q.read(context.fp+0x24) != binding['action'] or q.read(context.fp+0x198) != 1):
                        raise ValueError('Native fractional body/clock/finite END/status/flags refusal')
                delta = {k:q.entry_counts[k]-before[k] for k in before}
                pointers = sorted(q.motion_pointer_reads.get(binding['file'],set()))
                if delta['File_force'] != 1 or delta['animation_player'] != len(expected[slot]) or pointers != list(range(25)):
                    raise ValueError('One real File/status load and continuous ordinary25 player path required')
                report['resources'].append(dict(facing=facing,slot=slot,**load,native_entry_counts=delta,
                    source_programs=26,executed_body_DObjs=25,compatibility_program26_executed=False,
                    native_pointer_array_indices=pointers,native_script_max_read_end=q.motion_script_read_max.get(binding['file']),
                    native_AObj_unique_allocations=pool,native_body_linked_AObjs=25*len(BITS),
                    native_material_palette_borrows=palette,
                    native_material_empty_resets=empty_material_resets,
                    native_material_scratch_addresses=sorted(extra),
                    final_actual_track_lists=context.topology_and_aobjs()))
            active = q.read(N.AOBJ_ACTIVE)
            context.destroy()
            report['contexts'].append(dict(facing=facing,actual_roster_count=context.files.fighter_count,
                actual_roster_sizes=context.roster_sizes,own_native_sizes=context.own_sizes,
                native_size_requests=context.size_requests,cache_publication=context.full_kind_file_setup,
                cache_owner_real_native_allocations=cache_owners,
                native_initialization=context.native_context_receipt,GC_setup_words=context.native_GC_setup_words,
                default_FTDesc=context.default_descriptor.hex(),submitted_FTDesc=context.submitted_descriptor.hex(),
                actual_GObj=context.actor,actual_FP=context.fp,native_FTData74=context.anim_size,
                constructor_FP9D0=context.constructor_fp_heap,real_animation_heap=context.anim,
                native_malloc_ledger=q.malloc_rows,final_Task_cursor=q.read(N.HEAP_CURSOR),
                native_AObj_active_before_destroy=active,native_AObj_active_after_destroy=q.read(N.AOBJ_ACTIVE),
                FP_pool_roundtrip_exact=True,relocated_Main_model_unchanged=True,
                DMA_reads=context.files.dma_reads,VPK_outputs=context.files.decompressions))
        if [(r['facing'],r['slot'],r['sample_index'],r['logical_tick']) for r in report['rows']] != domain(args.mode):
            raise ValueError('Actual ordered native role/facing/quarter coverage differs')
        report.update(passed=True,row_count=len(report['rows']),
            maximum_actual25_TRS_error=max(r['actual25_TRS_error'] for r in report['rows']),
            actual_Demo_ctor_status_animation_speed_AObj_and_destroy_executed=True,
            animation_allocation_scope='Actual native FTData+74/real malloc/FP+9D0 and File extent;no whole-scene8Mi claim')
    except BaseException as exc:
        error = exc
        report.update(exception_type=type(exc).__name__,exception=str(exc),
            traceback=''.join(traceback.format_exception(type(exc),exc,exc.__traceback__)))
        if hasattr(exc,'native_demo_fault'):
            report['first_fault'] = exc.native_demo_fault
        if context is not None and hasattr(context,'q'):
            q = context.q
            report.setdefault('first_fault',dict(pc=q.pc,ra=q.r[31],sp=q.r[29],
                registers=list(q.r),pending=q.pending,recent_events=q.events[-20:],calls=q.calls[-16:]))
            report['partial_native_malloc_ledger'] = q.malloc_rows
            report['partial_native_entry_counts'] = q.entry_counts
            report['partial_material_lifecycle_events'] = [r for r in q.events
                if r['name'] in ('AObj_add_MObj','AObj_remove_MObj')]
            if view is not None:
                try:
                    data = q.read(0x80116E10+4*view.fighter_id)
                    report['partial_native_publishers'] = [dict(role=role,File=q.read(data+id_field),
                        cell=q.read(data+cell_field),value=q.read(q.read(data+cell_field)))
                        for id_field,cell_field,role in ((0,0x28,'Main'),(4,0x2C,'motionbank'),(12,0x34,'model'))]
                except BaseException as observation_error:
                    report['partial_publication_observation_error'] = str(observation_error)
    finally:
        unchanged = bool(protected) and all(SOURCE.sha(Path(p)) == h for p,h in protected.items())
        if helpers is not None:
            unchanged = unchanged and helper_readset() == helpers
        if view is not None:
            try:
                view.unchanged()
            except BaseException:
                unchanged = False
        report['finally_all_readsets_unchanged'] = unchanged
        if not unchanged:
            report['passed'] = False
            if error is None:
                error = ValueError('Source/processed/helper/native readset changed')
        output.parent.mkdir(parents=True,exist_ok=True)
        with output.open('xb') as stream:
            stream.write(encode(report))
    if error is not None:
        raise error.with_traceback(error.__traceback__)
    print(json.dumps(dict(passed=True,mode=args.mode,rows=report['row_count'],max_TRS=report['maximum_actual25_TRS_error'])))


if __name__ == '__main__':
    main()
