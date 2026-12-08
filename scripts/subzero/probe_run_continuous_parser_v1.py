"""Matched RUN native reset/parser/player on a supplied ordinary25 graph.

One genuine reset/load per facing, followed by continuous native playback.
DObj/AObj banks and File selection are explicit fixture inputs. This is not
native actor construction, GC allocation, motion-event, physics or GPU proof.
"""
import argparse
import math
import os
from pathlib import Path
import struct
import sys
import traceback
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.rodman import kit_compiled_fixture as K
from scripts.rodman.kit_native_fixture import (
    KitRom, KitMips, O, FP, TOP, ATTR, NODES, AOBJS, PARTS,
    SCRIPT, ARRAY, COMMON, DESC, TRS, body_pose, fault_context)
from scripts.subzero.compiled_run_articulated_private_v2 import CapturedRun97
from scripts.subzero import run_articulated_private_contract_v1 as C

ALLOCATION_SHA = 'a2682fc1e0cc6ec290e9db9308d40fea28686abefbb3a270363675f6fd92d8a7'
GUARD = bytes.fromhex('A65CF019')*8
ENTRY_NAMES = {0x800E0830:'tree_player', 0x800E07D4:'root_player',
               0x800E766C:'native_reset_fragment', 0x800ECCA4:'tree_figatree'}
WATCHED = {O:0xF000, NODES:25*0x100, AOBJS:25*10*0x24,
           PARTS:25*0x80, ARRAY:26*4, COMMON:32, DESC:26*44}


class RunRom(KitRom):
    @staticmethod
    def offset(address):
        if 0x800D5E80 <= address < 0x800D5E84:
            return address-0x80084620
        return KitRom.offset(address)


class RunCpu(KitMips):
    def __init__(self, rom, script_size):
        self.guard_rows = {}
        self.watched = dict(WATCHED)
        self.watched[SCRIPT] = script_size
        self.entry_counts = {name:0 for name in ENTRY_NAMES.values()}
        self.previous_fetch = None
        super().__init__(rom)

    def map(self, address, data):
        if address in self.watched:
            if len(data) != self.watched[address]:
                raise ValueError('Unexpected declared fixture-bank extent')
            super().map(address-32, GUARD)
            super().map(address+len(data), GUARD)
            self.guard_rows[address] = len(data)
        super().map(address, data)

    def read(self, address, size=4, *, instruction=False):
        if instruction:
            if address != self.previous_fetch and address in ENTRY_NAMES:
                self.entry_counts[ENTRY_NAMES[address]] += 1
            self.previous_fetch = address
        return super().read(address, size, instruction=instruction)

    def run(self, *args, **kwargs):
        self.previous_fetch = None
        return super().run(*args, **kwargs)


def raw(cpu, address, length):
    match = cpu.region(address, length)
    if match is None:
        raise ValueError('Unmapped declared fixture region')
    data, off = match
    return bytes(data[off:off+length])


def check_guards(cpu):
    for at, size in cpu.guard_rows.items():
        if raw(cpu, at-32, 32) != GUARD or raw(cpu, at+size, 32) != GUARD:
            raise ValueError('Native player overwrote a supplied-bank guard')


def graph_and_aobjs(cpu, profile):
    visited = []
    def visit(node):
        while node:
            if node in visited or len(visited) >= 25:
                raise ValueError('Actual supplied DObj graph is cyclic or exceeds25')
            visited.append(node)
            visit(cpu.read(node+0x10))
            node = cpu.read(node+8)
    visit(cpu.read(TOP+0x10))
    if visited != [NODES+i*0x100 for i in range(25)]:
        raise ValueError('Actual supplied traversal differs from source ordinary order')
    all_aobjs, rows = set(), []
    for i, joint in enumerate(profile['joints'][:25]):
        node, begin = NODES+i*0x100, AOBJS+i*10*0x24
        expected_parent = TOP if joint['parent'] is None else NODES+joint['parent']*0x100
        if (cpu.read(node+4) != O or cpu.read(node+0x14) != expected_parent
                or cpu.read(FP+0x8E8+(i+4)*4) != node):
            raise ValueError('Native traversal changed declared DObj ownership/parent')
        pointer, seen, tracks, active = cpu.read(node+0x6C), [], set(), 0
        while pointer:
            if (pointer in all_aobjs or pointer in seen or len(seen) >= 10
                    or not begin <= pointer < begin+10*0x24 or (pointer-begin)%0x24):
                raise ValueError('AObj pointer escapes/duplicates its declared ten-slot bank')
            track, kind = cpu.read(pointer+4,1), cpu.read(pointer+5,1)
            if not 1 <= track <= 10 or track in tracks:
                raise ValueError('AObj track identity is invalid or duplicated')
            seen.append(pointer)
            tracks.add(track)
            active += kind != 0
            pointer = cpu.read(pointer)
        all_aobjs.update(seen)
        rows.append(dict(source_joint=i,game_joint=i+4,linked=len(seen),active=active,
                         track_ids=sorted(tracks)))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--allocation', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    capture, allocation, output = (p.resolve() for p in (args.capture,args.allocation,args.output))
    if (os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1' or output.exists()
            or not output.is_relative_to(capture.parent) or output.is_relative_to(capture)
            or output == allocation):
        raise ValueError('Sole lease and fresh sibling report required')
    result = dict(schema='subzero-private97-continuous-ordinary25-RUN-parser-v1',passed=False,
        source_callbacks_physics_File_publication_GC_actor_8Mi_RSP_GPU_or_public_accepted=False,
        rows=[],contexts=[])
    failure, cpu, view = None, None, None
    protected = {}
    try:
        view = CapturedRun97(capture)
        if C.sha(allocation) != ALLOCATION_SHA:
            raise ValueError('Actual pinned request-only allocation receipt required')
        alloc = C.read(allocation)
        if (alloc['schema'] != 'subzero-private97-native-FT-size-allocation-requests-v1'
                or alloc['passed'] is not True or alloc['rom_sha256'] != view.build['rom_sha256']
                or alloc['symbols_sha256'] != view.build['symbols_sha256']
                or alloc['new_RUN_route']['file'] != view.run_binding['file']
                or alloc['new_RUN_route']['flags'] != 1):
            raise ValueError('Allocation subject or actual RUN binding differs')
        protected = {str(p):C.sha(p) for p in (Path(__file__),Path(K.__file__),
            Path(sys.modules[KitMips.__module__].__file__),Path(sys.modules[MF.__name__].__file__),
            Path(sys.modules[FT.__name__].__file__),view.rom_path,view.symbol_path,allocation)}
        rom, profile, binding = RunRom(view.rom_path), view.profile, view.run_binding
        binary = binding['binary']
        pointers, _ = FT.pointer_array(binary,FT.first_pointer_head(binary))
        tracks = decode_tracks(binary,26)
        if (len(pointers) != 26 or any(p is None for p in pointers[:25])
                or set(tracks) != set(range(26))
                or {(t.duration,t.loop) for t in tracks.values()} != {(20,True)}
                or binding['flags'] != 1 or C.digest(binary) != C.NEW_RUN
                or ((len(binary)+15)&~15) > alloc['motion_heap_bytes']):
            raise ValueError('Expected exact complete ordinary26-pointer looping20 RUN')
        main_entry = view.table[view.definitions['SUBZERO_MAIN']]
        model_entry = view.table[view.definitions['SUBZERO_CHARACTER']]
        fighter = MF.load(view.processed/'main.bin',view.processed/'character.bin',
            main_int_head=main_entry.tbl,main_ext_head=main_entry.res,char_int_head=model_entry.tbl)
        order = FT.joint_order(fighter,1)
        if order != list(range(4,29)) or profile['engine']['common_start'] != 4:
            raise ValueError('Actual Main ordinary-domain order differs from25 supplied nodes')
        children = {}
        for index, joint in enumerate(profile['joints'][:25]):
            if joint['index'] != index or (joint['parent'] is not None and not 0 <= joint['parent'] < index):
                raise ValueError('Source profile has a non-topological ordinary parent')
            children.setdefault(joint['parent'],[]).append(index)
        def source_dfs(i):
            return [i]+[k for child in children.get(i,[]) for k in source_dfs(child)]
        if children.get(None) != [0] or source_dfs(0) != list(range(25)):
            raise ValueError('Source parent walk differs from actual Main ordinary order')
        attrs = rom.word(view.struct+0x60)
        if attrs != profile['engine']['attribute_offset']:
            raise ValueError('Actual native attributes select another source layout')
        at = profile['descriptor']['high_offset']
        descriptor = view.model[at:at+25*44]
        player = SimpleNamespace(rom=rom,profile=profile,descriptor=descriptor)
        result.update(rom_sha256=view.build['rom_sha256'],symbols_sha256=view.build['symbols_sha256'],
            build_sha256=C.sha(capture/'build.json'),source97_manifest_sha256=view.build['source_manifest_sha256'],
            allocation_receipt_sha256=ALLOCATION_SHA,fighter_id=view.fighter_id,
            actual_RUN_File=binding['file'],flags=1,RUN_sha256=C.digest(binary),
            actual_Main_joint_order=order,packet_pointer_count=26,supplied_body_nodes=25,
            compatibility_pointer26_executed=False,local_TRS_bound=1e-4,
            declared_fixture='25 DObjs;250 preprovided AObj slots;File/resource selection supplied',
            event_boundary='actual descriptor command retained by reader;motion commands/callbacks not executed',
            graphics_boundary='800EB648 FTParts/GPU cache construction service only',
            input_helper_RAW=protected)
        for facing in (-1,1):
            cpu = RunCpu(rom,len(binary))
            cpu.map(O,bytes(0xF000))
            cpu.map(ATTR,view.main[attrs:attrs+profile['engine']['attribute_size']])
            for address,value in ((O,0x3E8),(O+0x84,FP),(O+0x74,TOP),(FP+4,O),
                    (FP+8,view.fighter_id),(FP+0x9C8,ATTR),(FP+0x44,facing&0xFFFFFFFF),
                    (FP+0x8E8,TOP),(FP+0x78,TOP+0x1C),(TOP+0x84,0x8100E000)):
                cpu.write(address,value)
            cache_calls = []
            cpu.traps[0x800EB648] = lambda state:cache_calls.append(dict(caller=state.r[31],a0=state.r[4]))
            K.load_actual_body(player,cpu,binding,0,facing)
            immutable = {SCRIPT:binary,DESC:descriptor+(0x12).to_bytes(4,'big')+bytes(40),
                         ARRAY:raw(cpu,ARRAY,26*4),COMMON:raw(cpu,COMMON,32)}
            for tick in range(41):
                if tick:
                    cpu.run(0x800E0830,a0=O,limit=160000)
                actual = body_pose(cpu)
                expected = [unpack_pose(tracks[i].sample(tick)) for i in range(25)]
                if any(not math.isfinite(v) for row in actual for v in row):
                    raise ValueError('Native parser produced nonfinite TRS')
                error = max(abs(a-b) for aa,bb in zip(actual,expected) for a,b in zip(aa,bb))
                clock = cpu.float_at(O+0x78)
                aobjs = graph_and_aobjs(cpu,profile)
                row = dict(facing=facing,tick=tick,native_clock=clock,actual25_TRS_error=error,
                    AObj_linked=sum(r['linked'] for r in aobjs),AObj_active=sum(r['active'] for r in aobjs))
                result['rows'].append(row)
                if error > 1e-4 or not math.isfinite(clock) or abs(clock-tick%20) > 1e-5:
                    raise ValueError('Actual continuous RUN pose/clock exceeds original bound')
                if cpu.read(FP+0x198) != 1 or cpu.read(FP+0x24) != binding['action']:
                    raise ValueError('Native playback changed actual RUN flags/status')
                check_guards(cpu)
                if any(raw(cpu,at,len(value)) != value for at,value in immutable.items()):
                    raise ValueError('Native parser changed script/descriptor/array resource bytes')
            if cpu.entry_counts['native_reset_fragment'] != 1 or cpu.entry_counts['tree_player'] != 41:
                raise ValueError('Expected one reset/load then40 continuous native tree advances')
            result['contexts'].append(dict(facing=facing,entry_counts=cpu.entry_counts,
                supplied_AObj_bank_accounting=graph_and_aobjs(cpu,profile),guards_intact=True,
                resource_bytes_unchanged=True,cache_service_calls=cache_calls,
                actual_GC_AObj_allocation_or_native_actor_construction=False))
        result.update(passed=True,rows82=len(result['rows']),
            max_actual25_TRS_error=max(r['actual25_TRS_error'] for r in result['rows']),
            native_reset_load_once_per_context=True,continuous_two_wraps_per_facing=True,
            AObj_accounting_scope='only supplied ten-slot linked banks;no native pool/capacity claim')
    except BaseException as exc:
        failure = exc
        result.update(exception_type=type(exc).__name__,exception=str(exc),
            traceback=''.join(traceback.format_exception(type(exc),exc,exc.__traceback__)))
        if cpu is not None:
            result['first_fault'] = getattr(cpu,'actual_fault_context',None) or fault_context(cpu,'continuous RUN')
    finally:
        result['finally_inputs_unchanged'] = bool(protected) and all(C.sha(Path(p)) == h for p,h in protected.items())
        if view is not None:
            result['finally_source97_processed_unchanged'] = (
                C.inventory(view.package) == view.build['source_inputs_sha256']
                and C.inventory(view.processed) == view.build['processed_inputs_sha256'])
        if (result['finally_inputs_unchanged'] is not True
                or result.get('finally_source97_processed_unchanged') is not True):
            result['passed'] = False
            if failure is None:
                failure = ValueError('An input/helper/captured package changed during the native probe')
        output.parent.mkdir(parents=True,exist_ok=True)
        with output.open('xb') as stream:
            stream.write(C.encode(result))
    if failure is not None:
        raise failure.with_traceback(failure.__traceback__)
    print(C.encode(dict(passed=True,rows82=result['rows82'],max_TRS=result['max_actual25_TRS_error'],
        actual_actor_GC_or_GPU=False)).decode())


if __name__ == '__main__':
    main()
