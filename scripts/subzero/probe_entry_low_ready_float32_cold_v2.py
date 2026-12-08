"""Four cold staged-resource Float32 contexts on an explicit TransN+25 graph.

Real reset/load/parser/player execute once/continuously. DObjs, ten-slot AObj
banks and resource lookup are declared fixture inputs. No compiled new File,
GC allocation, hidden-node constructor, entry callback/physics or actor claim.
"""
import argparse
import ast
import math
import os
from pathlib import Path
import struct
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from scripts.subzero import adapt_entry_low_ready_float32_v1 as A
from scripts.subzero import probe_run_continuous_parser_v1 as I
from scripts.rodman.kit_native_fixture import remember_fault
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose

C, V, MF, FT = A.C, A.V, A.MF, A.FT
ADAPTER_SHA = '680cf06ac64a47d50ceddde6fdae0ce52a6e466fd9982244807ebf5758368ddd'
ADAPTATION_SHA = '9fe446c495636558cc754c5286f2965767a0fb050d163762d37daaa2d49f4057'
V1 = Path(__file__).with_name('probe_entry_low_ready_float32_cold_v1.py')
V1_SHA = '96b64e24d0305cca93cb21af72d00c063590306d6f39c98b6496b8fdcacf7c45'
HNODE = I.NODES + 0x4000
FLOAT_TEXT = (0x8000BD8C, 0x8000BFE8,
              '7eded0117973a9fdfbad2435ead9c273d301b027c7d9827d243d2942d370b515')
TREE_TEXT = (0x8000BAA0, 0x8000BB4C,
             '47f1d798902c317cbc8106b930711b6100397ce74679084c92e9d2a80b29deea')
DETACH_TEXT = (0x800E7818, 0x800E7840,
               '5897d96ac35a590ebf94271bde3c0e28b33158b534be2e55e68fc6736d1622b7')
ENTRIES = {0x800E766C:'reset_fragment', 0x800E0830:'tree_player',
           0x8000BFE8:'Float32_parser', 0x800EC238:'FigaTree16_parser'}
TRS = I.TRS


class FloatRom(I.RunRom):
    @staticmethod
    def offset(address):
        if (FLOAT_TEXT[0] <= address < FLOAT_TEXT[1]
                or TREE_TEXT[0] <= address < TREE_TEXT[1]
                or 0x8003DD64 <= address < 0x8003DD74
                or 0x8003DDD8 <= address < 0x8003DDE0
                or any(a <= address < a+12 for a in (0x8003B8E0, 0x8003B908, 0x8003B918))):
            return address - 0x7FFFF400
        return I.RunRom.offset(address)


class FloatCpu(I.RunCpu):
    def __init__(self, rom, script_size):
        super().__init__(rom, script_size)
        self.watched.update({I.AOBJS:26*10*0x24, I.PARTS:26*0x80, HNODE:0x100})
        self.native_entries = {name:0 for name in ENTRIES.values()}
        self.last_native_fetch = None
        self.graph_observations = []

    def read(self, address, size=4, *, instruction=False):
        if instruction:
            if address != self.last_native_fetch and address in ENTRIES:
                self.native_entries[ENTRIES[address]] += 1
            self.last_native_fetch = address
        return super().read(address, size, instruction=instruction)

    def run(self, *args, **kwargs):
        self.last_native_fetch = None
        entry = args[0] if args else kwargs.get('entry')
        tag = ('reset_load_detach' if entry == 0x800E766C else
               'first_player' if entry == 0x800E0830 and not any(
                   r['call'] == 'first_player' for r in self.graph_observations) else None)
        if tag is None:
            return super().run(*args, **kwargs)
        row = dict(call=tag, before=graph_snapshot(self), returned=False)
        self.graph_observations.append(row)
        try:
            result = super().run(*args, **kwargs)
            row['returned'] = True
            return result
        finally:
            try:
                row['after'] = graph_snapshot(self)
            except BaseException as error:
                row['observation_error'] = dict(type=type(error).__name__, message=str(error))


def pose(cpu, node):
    return [cpu.float_at(node+offset) for offset in TRS]


def graph_snapshot(cpu):
    fields = {'owner':4, 'next':8, 'prev':0xC, 'child':0x10, 'parent':0x14}
    nodes = [I.TOP, *[I.NODES+i*0x100 for i in range(25)], HNODE]
    return dict(flags=cpu.read(I.FP+0x198), TopN=I.TOP, TransN=cpu.read(I.FP+0x8EC),
                body_joint_pointers=[cpu.read(I.FP+0x8E8+(i+4)*4) for i in range(25)],
                nodes=[dict(address=node, **{name:cpu.read(node+off)
                            for name,off in fields.items()}) for node in nodes])


def verify_detach_observations(cpu):
    A.need([r['call'] for r in cpu.graph_observations] == ['reset_load_detach','first_player']
           and all(r['returned'] is True and 'observation_error' not in r
                   for r in cpu.graph_observations), 'Complete native graph boundary observations required')
    reset, player = cpu.graph_observations
    before, after = reset['before'], reset['after']
    expected_before = dict(after, nodes=[dict(row) for row in after['nodes']])
    by_address = {row['address']:row for row in expected_before['nodes']}
    by_address[I.TOP]['child'] = HNODE
    by_address[I.NODES].update(parent=HNODE, next=0)
    by_address[HNODE].update(prev=0, child=I.NODES)
    A.need(before == expected_before, 'Initial wrapper graph or native five-link detach delta differs')
    A.need(player['before'] == after == player['after'], 'First native player changed graph topology')
    return [dict(address=old['address'],field=key,before=old[key],after=new[key])
            for old,new in zip(before['nodes'],after['nodes']) for key in old
            if key != 'address' and old[key] != new[key]]


def topology_and_aobjs(cpu, profile):
    body = [I.NODES+i*0x100 for i in range(25)]
    visited = []
    def visit(node):
        while node:
            A.need(node in {*body, HNODE} and node not in visited and len(visited) < 26,
                   'Full graph foreign node/cycle/extra node')
            visited.append(node)
            visit(cpu.read(node+0x10))
            node = cpu.read(node+8)
    visit(cpu.read(I.TOP+0x10))
    A.need(visited == [*body,HNODE], 'Actual full26 traversal differs')
    A.need([node for node in visited if node != HNODE] == body, 'Actual body25 identities differ')
    A.need(cpu.read(I.TOP+0x10) == body[0]
           and cpu.read(I.FP+0x8EC) == HNODE and cpu.read(HNODE+4) == I.O
           and cpu.read(HNODE+0x10) == 0 and cpu.read(HNODE+0x14) == I.TOP
           and cpu.read(HNODE+8) == 0 and cpu.read(HNODE+0xC) == body[0],
           'Exact native TransN last-sibling links differ')
    children = {}
    for joint in profile['joints'][:25]:
        children.setdefault(joint['parent'],[]).append(joint['index'])
    A.need(children[None] == [0], 'Exact supplied single body-root contract differs')
    for i,node in enumerate(body):
        parent = profile['joints'][i]['parent']
        siblings = children[parent]
        position = siblings.index(i)
        expected = {0x14:I.TOP if parent is None else body[parent],
                    0x10:body[children[i][0]] if children.get(i) else 0,
                    8:HNODE if i == 0 else body[siblings[position+1]] if position+1<len(siblings) else 0,
                    0xC:body[siblings[position-1]] if position else 0}
        A.need(all(cpu.read(node+off)==value for off,value in expected.items()),
               'Exact body25 parent/child/sibling links differ')
    rows, all_seen = [], set()
    for index, node in enumerate([*[I.NODES+i*0x100 for i in range(25)], HNODE]):
        game = index+4 if index < 25 else 1
        if index < 25:
            parent = profile['joints'][index]['parent']
            expected = I.TOP if parent is None else I.NODES+parent*0x100
            A.need(cpu.read(node+0x14) == expected and cpu.read(node+4) == I.O
                   and cpu.read(I.FP+0x8E8+game*4) == node, 'Body owner/parent changed')
        first = I.AOBJS+index*10*0x24
        pointer, linked, tracks, active = cpu.read(node+0x6C), [], set(), 0
        while pointer:
            A.need(pointer not in all_seen and pointer not in linked and len(linked) < 10
                   and first <= pointer < first+10*0x24 and (pointer-first) % 0x24 == 0,
                   'AObj escapes/duplicates supplied per-node bank')
            track, kind = cpu.read(pointer+4, 1), cpu.read(pointer+5, 1)
            A.need(1 <= track <= 10 and track not in tracks, 'AObj track duplicate/outside ABI')
            linked.append(pointer); tracks.add(track); active += kind != 0
            pointer = cpu.read(pointer)
        all_seen.update(linked)
        rows.append(dict(game=game, linked=len(linked), active=active, track_ids=sorted(tracks)))
    return rows


def cold_load(cpu, rom, profile, attrs, descriptor, binary, action, index, facing, kind):
    """Supplied Main-rest graph/zero-state banks; genuine reset/load/detach once."""
    pointers, links = FT.pointer_array(binary, 0)
    A.need(len(pointers) == 26 and set(links) == set(range(0, 104, 4)), 'Staged pointer array differs')
    relocated = bytearray(binary)
    for field, target in links.items():
        struct.pack_into('>I', relocated, field, I.SCRIPT+target)
    cpu.map(I.O, bytes(0xF000)); cpu.map(I.ATTR, attrs)
    cpu.map(I.NODES, bytes(25*0x100)); cpu.map(HNODE, bytes(0x100))
    cpu.map(I.AOBJS, bytes(26*10*0x24)); cpu.map(I.PARTS, bytes(26*0x80))
    cpu.map(I.SCRIPT, bytes(relocated)); cpu.map(I.ARRAY, bytes(26*4))
    cpu.map(I.COMMON, bytes(32)); cpu.map(I.DESC, descriptor+struct.pack('>I',0x12)+bytes(40))
    cpu.map(0x80130100, rom.block(0x80130100,0x74))
    for address,value in ((I.O,0x3E8),(I.O+0x84,I.FP),(I.O+0x74,I.TOP),
            (I.FP+4,I.O),(I.FP+8,kind),(I.FP+0x9C8,I.ATTR),(I.FP+0x44,facing & 0xFFFFFFFF),
            (I.FP+0x8E8,I.TOP),(I.FP+0x8EC,HNODE),(I.FP+0x78,I.TOP+0x1C),
            (I.FP+0x28,index),(I.FP+0x198,A.NATIVE_FLAGS),(I.FP+0x9CC,I.ARRAY),
            (I.TOP+4,I.O),(I.TOP+0x14,1),(I.TOP+0x10,HNODE),(I.TOP+0x74,0xFF7FFFFF),
            (I.TOP+0x84,I.PARTS),(HNODE+4,I.O),(HNODE+0x14,I.TOP),(HNODE+0x10,I.NODES)):
        cpu.write(address,value)
    cpu.write(I.COMMON,I.DESC); cpu.write(I.ATTR+0x2D4,I.COMMON); cpu.write(I.FP+0xE,1,1)
    cpu.float_at(I.FP+0xF8,0.); cpu.float_at(I.FP+0xFC,1.)
    cpu.float_at(I.TOP+0x78,1.); cpu.float_at(I.TOP+0x34,facing*math.pi/2)
    for off in (0x40,0x44,0x48):cpu.float_at(I.TOP+off,1.)
    children = {}
    for joint in profile['joints'][:25]:children.setdefault(joint['parent'],[]).append(joint['index'])
    rest = []
    for i in range(25):
        values = list(struct.unpack_from('>9f',descriptor,i*44+8))
        A.need(all(math.isfinite(v) for v in values), 'Nonfinite actual Main-rest row')
        rest.append(values)
    # These are verified native initialized default vectors, not guessed FP data.
    native_defaults = [rom.block(a,12) for a in (0x8003B908,0x8003B8E0,0x8003B918)]
    A.need(native_defaults == [bytes(12),bytes(12),bytes.fromhex('3f8000003f8000003f800000')], 'Native TransN default arrays differ')
    rest.append(list(struct.unpack('>9f',b''.join(native_defaults))))
    for i,node in enumerate([*[I.NODES+j*0x100 for j in range(25)],HNODE]):
        first, cache = I.AOBJS+i*10*0x24, I.PARTS+i*0x80
        cpu.write(node+4,I.O); cpu.write(node+0x6C,first); cpu.write(node+0x74,0xFF7FFFFF)
        cpu.float_at(node+0x78,1.); cpu.write(node+0x84,cache)
        cpu.write(cache+0xD,i+4 if i<25 else 1,1)
        for off,value in zip(TRS,rest[i]):cpu.float_at(node+off,value)
        for track in range(10):
            at=first+track*0x24; cpu.write(at,at+0x24 if track<9 else 0)
            cpu.write(at+4,track+1,1)  # kind/state remains genuinely zero in this cold bank.
        if i < 25:
            parent=profile['joints'][i]['parent'];siblings=children[parent];position=siblings.index(i)
            cpu.write(I.FP+0x8E8+(i+4)*4,node)
            cpu.write(node+0x14,HNODE if parent is None else I.NODES+parent*0x100)
            cpu.write(node+0xC,I.NODES+siblings[position-1]*0x100 if position else 0)
            cpu.write(node+8,I.NODES+siblings[position+1]*0x100 if position+1<len(siblings) else 0)
            cpu.write(node+0x10,I.NODES+children[i][0]*0x100 if children.get(i) else 0)
    for i,pointer in enumerate(pointers):cpu.write(I.ARRAY+i*4,I.SCRIPT+pointer)
    saved=(cpu.r.copy(),cpu.f.copy(),cpu.hi,cpu.lo,cpu.condition)
    try:
        cpu.r[29]-=0x100; cpu.r[17]=I.FP; cpu.r[16]=HNODE
        cpu.write(cpu.r[29]+0x84,I.ATTR);cpu.write(cpu.r[29]+0x90,I.O)
        cpu.write(cpu.r[29]+0x98,0);cpu.float_at(cpu.r[29]+0x9C,1.)
        A.need(rom.word(0x800E6F9C)==0xAE2B0024,'Native status store changed')
        cpu.r[11]=action;cpu.ordinary(0x800E6F9C)
        cpu.run(0x800E766C,stop_at=0x800E7848,limit=500000)
        cpu.write(I.FP+0x86C,0);cpu.float_at(I.FP+0x868,1.)
        cpu.run(0x800E0830,a0=I.O,limit=600000)
    except BaseException:
        remember_fault(cpu,'cold Float32 reset/load before synthetic register restore')
        raise
    finally:cpu.r[:],cpu.f[:],cpu.hi,cpu.lo,cpu.condition=saved
    return bytes(relocated)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('package','capture','study-dir','adaptation','output'):
        p.add_argument('--'+name,type=Path,required=True)
    args=p.parse_args();A.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing coordinator lease only')
    context=V.verify(args.package,args.study_dir,args.study_dir/'audit-v1/source-native-entrance-audit.json')
    output=V.output_guard(args.output,context,[args.capture.resolve(),args.adaptation.parent.resolve()])
    report=dict(schema='subzero-source62-staged-Float32-cold-resource-player-v2',passed=False,rows=[],contexts=[],
        new_compiled_File_or_File_load_GC_actor_hidden_constructor_entry_callbacks_physics_RSP_GPU_or_install_accepted=False)
    protected=dict(context['readset_RAW']);cpu=None;failure=None
    try:
        A.need(C.sha(V1)==V1_SHA,'Preserved V1 helper changed')
        old_tree,new_tree=ast.parse(V1.read_text()),ast.parse(Path(__file__).read_text())
        for name in ('cold_load','FloatRom','pose'):
            old=next(n for n in old_tree.body if getattr(n,'name',None)==name)
            new=next(n for n in new_tree.body if getattr(n,'name',None)==name)
            A.need(ast.dump(old,include_attributes=False)==ast.dump(new,include_attributes=False),
                   'V2 changed native loader/ROM/pose execution instead of its observer')
        A.need(C.sha(Path(A.__file__))==ADAPTER_SHA and C.sha(args.adaptation)==ADAPTATION_SHA,'Actual executed adapter required')
        adaptation=C.read(args.adaptation)
        A.need(adaptation['passed'] is True and adaptation['exact_TransN_preserved'] is True
               and adaptation['native_CPU_or_binding_or_install_or_GPU_or_manual_accepted'] is False,'Actual host-only four-role transport pass required')
        capture=args.capture.resolve();build=C.read(capture/'build.json')
        A.need(build['schema']==A.BUILD_SCHEMA and build['rom_sha256']==A.ROM_SHA
               and build['symbols_sha256']==A.SYMBOLS_SHA and C.inventory(capture/'inputs')==context['view']['RAW'],'Current public97 capture differs')
        rompath,sympath=Path(build['captured_rom']),Path(build['captured_symbols'])
        A.need(C.sha(rompath)==A.ROM_SHA and C.sha(sympath)==A.SYMBOLS_SHA,'ROM/symbol bytes changed')
        rom=FloatRom(rompath);labels=A.symbols(sympath)
        table=A.SSB.SSBtbl.fromROM(A.SSB.N64(rom.data),pos=build['file_table_rom_offset'],num=build['file_table_count'])
        own=labels['Character.SUBZERO_character_struct'];kind=rom.fighter_id(own)
        me,ce=table[rom.word(own)],table[rom.word(own+12)]
        main,model=bytes(me.extract('data')),bytes(ce.extract('data'))
        profile=C.read(context['package']/'profile.json');attr=rom.word(own+0x60)
        A.need(attr==profile['engine']['attribute_offset'],'Actual attribute offset differs')
        descriptor=model[profile['descriptor']['high_offset']:profile['descriptor']['high_offset']+25*44]
        A.need(len(descriptor)==25*44,'Complete actual25 Main-rest rows required')
        for lo,hi,digest in (FLOAT_TEXT,TREE_TEXT,DETACH_TEXT):A.need(C.digest(rom.block(lo,hi-lo))==digest,'Native Float32/tree/detach text differs')
        for path in (Path(__file__),V1,Path(A.__file__),Path(I.__file__),Path(I.K.__file__),
                     Path(sys.modules[I.KitMips.__module__].__file__),ROOT/'tests/blitz_mips.py',
                     args.adaptation,capture/'build.json',rompath,sympath):protected[str(path.resolve())]=C.sha(path)
        source={slot:decode_tracks((args.study_dir/'animations'/f'{slot}.bin').read_bytes(),26)for slot in V.ENTRY}
        array=rom.word(own+0x64);count=rom.word(own+0x6C)
        for row in adaptation['rows']:
            action=row['action'];duration=V.ENTRY[row['source_slot']]['duration'];facing=1 if action in (0xE0,0xE2) else -1
            binary_path=args.adaptation.parent/row['output'];binary=binary_path.read_bytes()
            A.need(C.digest(binary)==row['sha256'],'Staged private resource differs')
            protected[str(binary_path.resolve())]=C.sha(binary_path)
            words=[rom.word(labels['Character.SUBZERO_action_array']+(action-0xDC)*20+4*i)for i in range(5)];index=words[0]>>22
            A.need(index<count,'Actual contextual parameter index out of bounds')
            old_file,command,flags=[rom.word(array+index*12+4*i)for i in range(3)]
            A.need(flags==A.NATIVE_FLAGS,'Actual contextual native flags changed')
            old=table[old_file];old_binary=bytes(old.extract('data'));pointers,chain=FT.pointer_array(old_binary,old.tbl)
            expected_root,_=MF.simulate_anim(old_binary,chain,pointers[0],duration+5)
            cpu=FloatCpu(rom,len(binary));cache=[]
            report['active_graph_observations']=cpu.graph_observations
            cpu.traps[0x800EB648]=lambda state:cache.append(dict(caller=state.r[31],a0=state.r[4]))
            relocated=cold_load(cpu,rom,profile,main[attr:attr+profile['engine']['attribute_size']],descriptor,
                binary,action,index,facing,kind)
            detach_changes=verify_detach_observations(cpu)
            immutable={I.SCRIPT:relocated,I.ARRAY:I.raw(cpu,I.ARRAY,104),I.COMMON:I.raw(cpu,I.COMMON,32),
                       I.DESC:descriptor+struct.pack('>I',0x12)+bytes(40)}
            final=None
            for tick in range(duration+5):
                if tick:cpu.run(0x800E0830,a0=I.O,limit=600000)
                actual=[pose(cpu,I.NODES+i*0x100)for i in range(25)]
                expected=[unpack_pose(source[row['source_slot']][i].sample(min(tick,duration)))for i in range(25)]
                body_error=max(abs(a-b)for aa,bb in zip(actual,expected)for a,b in zip(aa,bb))
                root=pose(cpu,HNODE);root_expected=[expected_root[tick].get(i,0. if i<7 else 1.)for i in (0,1,2,4,5,6,7,8,9)]
                root_error=max(abs(a-b)for a,b in zip(root,root_expected));clock=cpu.float_at(I.O+0x78)
                accounting=topology_and_aobjs(cpu,profile)
                A.need(all(math.isfinite(x)for rr in [*actual,root]for x in rr)
                       and body_error<=1e-4 and root_error<=.03,'Native source body/carrier TRS bound failed')
                A.need(math.isfinite(clock) and abs(clock-(tick if tick<duration else 0.))<=1e-5,'Continuous finite native clock differs')
                if tick==duration:final=[*actual,root]
                if tick>=duration:
                    A.need([*actual,root]==final,'Finite EOF did not hold exact body/root fields')
                    A.need(all(cpu.read(node+0x74)==0xFF7FFFFF for node in [HNODE,*[I.NODES+i*0x100 for i in range(25)]]),'Native END sentinel differs')
                I.check_guards(cpu)
                A.need(all(I.raw(cpu,at,len(data))==data for at,data in immutable.items()),'Native player changed supplied resource bytes')
                A.need(cpu.read(I.FP+0x198)==A.NATIVE_FLAGS and cpu.read(I.FP+0x24)==action,'Resource context flags/status changed')
                report['rows'].append(dict(action=action,facing=facing,tick=tick,native_clock=clock,
                    actual25_body_TRS_error=body_error,actual_TransN_TRS_error=root_error,
                    supplied_AObjs_linked=sum(r['linked']for r in accounting),supplied_AObjs_active=sum(r['active']for r in accounting)))
            A.need(cpu.native_entries['reset_fragment']==1 and cpu.native_entries['tree_player']==duration+5
                   and cpu.native_entries['Float32_parser']>0 and cpu.native_entries['FigaTree16_parser']==0,'Expected one-load continuous Float32 path only')
            report['contexts'].append(dict(action=action,facing=facing,source_slot=row['source_slot'],duration=duration,
                staged_resource_sha256=row['sha256'],old_compiled_File_context_only=old_file,
                staged_resource_is_compiled_File=False,native_entries=cpu.native_entries,
                actual_AObj_bank_accounting=topology_and_aobjs(cpu,profile),guards_intact=True,
                exact_full26_and_body25_topology=True,graph_observations=cpu.graph_observations,
                actual_native_detach_link_changes=detach_changes,
                exact_resource_bytes_unchanged=True,cache_construction_service=cache))
        A.need(len(report['rows'])==260 and len(report['contexts'])==4,'Exact four-role cold260 observations required')
        report.update(passed=True,rows260=260,reset_load_once_each=True,continuous_finite_clock_and_4held_suffix=True,
            ROM_sha256=A.ROM_SHA,symbols_sha256=A.SYMBOLS_SHA,actual_adapter_receipt_sha256=ADAPTATION_SHA,
            source62_sha256=V.SOURCE_SHA,current97_RAW=context['view']['RAW'],flags=A.NATIVE_FLAGS,
            supplied_DObj_domain=[1,*range(4,29)],supplied_AObj_slots=260,
            rest_source='Actual compiled25 DObjDesc rows and verified native initialized TransN zero/unit default arrays',
            File_boundary='Four uncompiled private artifacts supplied in mapped RAM; existing File IDs are context metadata only',
            AObj_accounting_scope='Ten preprovided linked slots per node, no real GC/freepool/motionheap capacity claim',
            graph_scope='Supplied attached graph; real native detach leaves TransN as final TOP child sibling after25body DFS. No native hidden allocation or fighter construction.',
            native_loader_ROM_and_pose_AST_exact_V1=True,preserved_negative_V1_helper_sha256=V1_SHA,
            max_body_TRS_error=max(r['actual25_body_TRS_error']for r in report['rows']),
            max_carrier_TRS_error=max(r['actual_TransN_TRS_error']for r in report['rows']))
    except BaseException as error:
        failure=error;report['error']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
        if cpu is not None:report['first_fault']=getattr(cpu,'actual_fault_context',None)or I.fault_context(cpu,'cold staged Float32')
    finally:
        report['protected_readset_RAW']=protected
        try:
            report['inputs_unchanged']=all(C.sha(Path(p))==h for p,h in protected.items()) and V.unchanged(context)
        except BaseException as protection_error:
            report['inputs_unchanged']=False
            report['protection_error']=dict(type=type(protection_error).__name__,message=str(protection_error))
            if failure is None:failure=protection_error
        if not report['inputs_unchanged']:
            report['passed']=False
            if failure is None:failure=ValueError('Input changed during cold native probe')
        output.parent.mkdir(parents=True,exist_ok=True)
        with output.open('xb')as stream:stream.write(C.encode(report))
    if failure is not None:raise failure
    print(C.encode(dict(passed=True,rows260=260,max_body_TRS=report['max_body_TRS_error'],max_carrier_TRS=report['max_carrier_TRS_error'],compiled_new_File=False)).decode())


if __name__=='__main__':main()
