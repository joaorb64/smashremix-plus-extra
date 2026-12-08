"""Actual private278 capture transition with passive ABI/cache write ledgers.

Native construction, geometry, capture, hold, abort and File publication retain
the frozen V7 actor adapter. The new subject is explicit278; no old277 producer
or runtime receipt is reused as acceptance. Negative fault copies are explicitly isolated from the genuine actor scene.
"""
import argparse
import ast
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import sys
import types

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman import probe_native_grab_owner_control_v1 as BASE
from scripts.bomberman import capture_alignment_compiled_subject_v1 as SUBJECT


def need(value, message):
    if not value:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def make_adapter(subject):
    raw = BASE.BASE.read_bytes()
    need(sha(raw) == BASE.BASE_SHA, 'Exact qualified two-Man fixture required')
    tree = ast.parse(raw.decode('utf-8'))
    edits = dict(heap=0, graph=0, target_choices=0, target_kind=0, push_width=0, animation_loader_observer=0, paired_snapshot=0)
    old_width = ast.dump(ast.parse("build.get('physics_profile',{}).get('value',112.5)", mode='eval').body,
                         include_attributes=False)

    class Adapt(ast.NodeTransformer):
        def visit_Expr(self, node):
            self.generic_visit(node)
            if ast.dump(node, include_attributes=False) == ast.dump(
                    ast.parse('frames.append(row)').body[0], include_attributes=False):
                edits['paired_snapshot'] += 1
                extra = ast.parse('_PAIR_SNAPSHOT(q, files, owner, target, tick)').body[0]
                return [node, ast.copy_location(extra, node)]
            return node

        def visit_Dict(self, node):
            self.generic_visit(node)
            pairs = [(k, v) for k, v in zip(node.keys, node.values)
                     if isinstance(k, ast.Constant) and k.value == 0x800CDC88
                     and isinstance(v, ast.Constant) and v.value == 'FileLoad']
            if pairs:
                need(len(pairs) == 1, 'Unexpected historical File observer dictionary')
                edits['animation_loader_observer'] += 1
                node.keys.append(ast.Constant(value=0x800CDDD8))
                node.values.append(ast.Constant(value='FileLoad'))
            return node

        def visit_Assign(self, node):
            self.generic_visit(node)
            if len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name):
                return node
            name = node.targets[0].id
            if name in ('heap', 'graph'):
                role = 'mathematical_heap_expectation' if name == 'heap' else 'current_Main_graph'
                expected = ("json.loads((a.capture / 'qualification-v1/motion-heap.json').read_bytes())"
                            if name == 'heap' else "json.loads((a.capture/'owned-aux-graph-v1.json').read_bytes())")
                need(ast.dump(node.value, include_attributes=False) == ast.dump(
                    ast.parse(expected, mode='eval').body, include_attributes=False),
                    'Unexpected historical metadata read: ' + name)
                edits[name] += 1
                node.value = ast.parse('_LOWER_CONTEXT[' + repr(role) + ']', mode='eval').body
            elif name == 'target_kind':
                need(ast.dump(node.value, include_attributes=False) == ast.dump(
                    ast.parse("own if a.target_kind=='Bomberman'else 2", mode='eval').body,
                    include_attributes=False), 'Unexpected target identity expression')
                edits[name] += 1
                node.value = ast.parse("own if a.target_kind=='Bomberman' else _LOWER_TARGETS[a.target_kind]",
                                       mode='eval').body
            return node

        def visit_Call(self, node):
            if ast.dump(node, include_attributes=False) == old_width:
                edits['push_width'] += 1
                return ast.copy_location(ast.parse("_LOWER_CONTEXT['push_range_width']", mode='eval').body, node)
            self.generic_visit(node)
            if (isinstance(node.func, ast.Attribute) and node.func.attr == 'add_argument'
                    and node.args and isinstance(node.args[0], ast.Constant)
                    and node.args[0].value == '--target-kind'):
                choice = [x for x in node.keywords if x.arg == 'choices']
                need(len(choice) == 1 and ast.literal_eval(choice[0].value) == ('DK', 'Bomberman'),
                     'Unexpected target parser choices')
                edits['target_choices'] += 1
                choice[0].value = ast.parse("('DK','Bomberman','Kirby','Pikachu')", mode='eval').body
            return node

    tree = ast.fix_missing_locations(Adapt().visit(tree))
    need(edits == dict(heap=1, graph=1, target_choices=1, target_kind=1, push_width=1, animation_loader_observer=1, paired_snapshot=1),
         'Unexpected subject-only AST changes: ' + repr(edits))
    build = json.loads((subject.capture / 'build.json').read_bytes())
    # Actual ftMainSetStatus JAL and delay-slot animation-heap argument.
    need(subject.rom.word(0x800E7590) == 0x0C033776
         and subject.rom.word(0x800E7594) == 0x8E2509D0,
         'Actual compiled animation loader/heap ABI differs')
    generated = (subject.capture / 'Character.asm').read_bytes()
    need(sha(generated) == build['generated_src_RAW']['Character.asm'], 'Actual generated character enum changed')
    scope = re.search(rb'\bscope id\s*\{([^}]+)\}', generated)
    need(scope is not None, 'Actual generated character ID scope missing')
    targets = {}
    target_rows = {}
    for name, constant in (('DK', 'DK'), ('Kirby', 'KIRBY'), ('Pikachu', 'PIKACHU')):
        values = re.findall(rb'\bconstant\s+' + constant.encode() + rb'\((0x[0-9A-Fa-f]+)\)', scope[1])
        need(len(values) == 1, 'Unique actual builtin enum required: ' + name)
        kind = int(values[0], 16)
        data = subject.rom.word(0x80116E10 + kind * 4)
        need(subject.rom.fighter_id(data) == kind, 'Actual builtin FTData/table identity differs')
        targets[name] = kind
        target_rows[name] = dict(kind=kind, FTData=data)
    metadata = dict(base_source_sha256=BASE.BASE_SHA, edits=edits,
        adapted_AST_sha256=sha(ast.dump(tree, include_attributes=False).encode()),
        helper_sha256=sha(Path(__file__).read_bytes()), actual_builtin_targets=target_rows,
        observed_File_entry_points=[0x800CDC88, 0x800CDDD8],
        actual_animation_loader_callsite=0x800E7590,
        mathematical_expectations_are_not_prior_native_receipts=True,
        native_actor_and_runtime_logic_AST_unchanged=True, shared_source_or_ROM_modified=False)
    module = types.ModuleType('_bomberman_lower_grab_' + metadata['adapted_AST_sha256'][:16])
    module.__file__ = str(BASE.BASE)
    module.__dict__.update(_LOWER_CONTEXT=subject.report, _LOWER_TARGETS=targets,
                           _PAIR_SNAPSHOT=capture_pair_snapshot)
    sys.modules[module.__name__] = module
    exec(compile(tree, str(BASE.BASE), 'exec'), module.__dict__)
    return module, metadata


def positions(state):
    value = struct.unpack('>3f', bytes.fromhex(state['position']))
    need(all(math.isfinite(x) for x in value), 'Nonfinite actor position')
    return value


def capture_pair_snapshot(q, files, owner, target, tick):
    if tick not in (0, 5, 6, 7, 17, 18, 20):
        return
    need(not q.native_pending, 'Paired snapshot requires a completed native GC update')
    if not hasattr(q, 'target_facing_observer'):
        q.target_facing_observer = dict(gobj=target['gobj'], FP=target['FP'],
            TopN=q.read(target['gobj'] + 0x74), initialized_after_native_GC_tick=tick)
    def blob(address, size):
        need(0x80000000 <= address <= 0x80800000 - size
             and q.region(address, size) is not None, 'Bounded mapped actor graph required')
        return bytes(q.read(address + n, 1) for n in range(size)).hex()
    # The native CE018 patch supersedes the initial host-declared120 buffer.
    # Validate actual occupied rows against the proven static backing extent;
    # do not pretend that the larger native capacity has adequate backing.
    table_at = files.labels['file_table']
    table_end = files.labels['custom_heap_address']
    hook = files.labels['CharacterSelect.move_filetable_']
    need(table_end - table_at == 0x800,
         'Matching compiled static File table reservation differs')
    expected_hook = [0x3C0B0000, 0x356B0300, 0xAC4B001C,
        0x3C0B0000 | (table_at >> 16), 0x356B0000 | (table_at & 0xFFFF),
        0xAC4B0020, 0x03E00008, 0xAC4E002C]
    need(q.read(0x800CE018, instruction=True) == (0x08000000 | ((hook >> 2) & 0x03FFFFFF))
         and [q.read(hook + n * 4, instruction=True) for n in range(8)] == expected_hook,
         'Exact actual native File table capacity/pointer patch required')
    status_rows, buffer_bounds = [], []
    for number, (count_off, cap_off, at_off) in enumerate(((0x18, 0x1C, 0x20), (0x24, 0x28, 0x2C))):
        count, capacity, at = (q.read(0x800D62E0 + off) for off in (count_off, cap_off, at_off))
        expected_pointer, declared, backing = ((table_at, 768, (table_end - table_at) // 8)
            if number == 0 else (0x803A2000, 7, 7))
        need(at == expected_pointer and capacity == declared
             and 0 <= count <= min(capacity, backing, len(files.table)),
             'Occupied native File rows exceed their exact current backing or metadata')
        need(0x80000000 <= at <= 0x80800000 - count * 8
             and q.region(at, count * 8) is not None, 'Occupied File row range is not mapped')
        rows = [dict(file_id=q.read(at + n * 8), base=q.read(at + n * 8 + 4)) for n in range(count)]
        for row in rows:
            need(0 <= row['file_id'] < len(files.table), 'Occupied native File ID outside actual table')
            raw_entry = files.table[row['file_id']].data
            size = int.from_bytes(raw_entry[4:8], 'big') if raw_entry[:4] == b'vpk0' else len(raw_entry)
            need(0 < size and 0x80000000 <= row['base'] <= 0x80800000 - size
                 and q.region(row['base'], size) is not None, 'Occupied File payload range outside mapped RDRAM')
        status_rows.append(rows)
        buffer_bounds.append(dict(pointer=at, actual_occupied_count=count,
            native_declared_capacity=capacity, verified_backing_records=backing,
            declared_capacity_exceeds_static_backing=capacity > backing,
            occupied_rows_only_validated=True, backing_repaired=False))
    actors = {}
    for role, actor in (('owner', owner), ('target', target)):
        gobj, fp, kind = actor['gobj'], actor['FP'], actor['kind']
        need(q.read(gobj + 0x84) == fp and q.read(fp + 8) == kind,
             'Snapshot actor identity changed')
        data = q.read(0x80116E10 + kind * 4)
        model_id = q.read(data + 0xC)
        bases = sorted({r['base'] for rows in status_rows for r in rows if r['file_id'] == model_id})
        slots = [q.read(fp + 0x8E8 + n * 4) for n in range(32)]
        top = q.read(gobj + 0x74)
        todo = [top, *[at for at in slots if at]]
        objects = {}
        while todo:
            at = todo.pop()
            if at in (0, 1) or str(at) in objects:
                continue
            need(len(objects) < 64 and q.read(at + 4) == gobj,
                 'Actual actor DObj graph is unbounded or foreign')
            parent, child, parts = q.read(at + 0x14), q.read(at + 0x10), q.read(at + 0x84)
            objects[str(at)] = dict(address=at, parent14=parent, child10=child,
                header88=blob(at, 0x88), Parts=parts, Parts90=blob(parts, 0x90) if parts else None,
                translate=blob(at + 0x1C, 12), rotate=blob(at + 0x30, 12), scale=blob(at + 0x40, 12),
                directDL50=q.read(at + 0x50), flags54=q.read(at + 0x54), MObj80=q.read(at + 0x80))
            if parent not in (0, 1):
                todo.append(parent)
        first_xobj = q.read(top + 0x58) if q.read(top + 0x56, 1) else 0
        actors[role] = dict(gobj=gobj, FP=fp, kind=kind, playernum=q.read(fp + 0x18),
            TopN_first_XObj=first_xobj, TopN_first_XObj8_RAW=blob(first_xobj, 8) if first_xobj else None,
            status=q.read(fp + 0x24), motion=q.read(fp + 0x28), clock_word=q.read(gobj + 0x78),
            TopN=top, FP_header_RAW=blob(fp, 0x30), FP_mode190_word=q.read(fp + 0x190), FTData=data, FTData_RAW=blob(data, 0x78),
            FTData_pointer_cell_values={hex(off):q.read(q.read(data + off))
                for off in (0x28, 0x2C, 0x30, 0x34) if q.read(data + off)},
            model_file_id=model_id, model_base=bases[0] if len(bases) == 1 else None,
            model_base_File_status_candidates=bases, joint_slots32=slots, dobjs=objects,
            native_constructor_descriptor=actor['descriptor'])
    phase = ('paired_hold' if actors['owner']['status'] == 0xA8 else
             'capture_pull' if actors['owner']['status'] == 0xA7 else 'grab_before_capture')
    if not hasattr(q, 'paired_pose_snapshots'):
        q.paired_pose_snapshots = []
    q.paired_pose_snapshots.append(dict(tick=tick, phase=phase, actors=actors,
        native_facing_write_count_at_postGC=len(q.target_facing_writes),
        actual_File_status_rows=status_rows, occupied_File_buffer_bounds=buffer_bounds,
        declared768_backing256_capacity_mismatch_not_repaired=True,
        completed_native_GC_update=True,
        examined_FP_joint_slots=32, unexamined_slots_or_GPU_not_claimed=True,
        native_RAM_or_result_modified=False, native_call_added=False))



def alignment_event(q, pc, hooks):
    """Observe actual native instruction dispatch; never call, trap or write RAM."""
    def word(at):
        return q.read(at)
    def raw(at, length):
        if not (0x80000000 <= at <= 0x80800000-length) or q.region(at,length) is None:
            return None
        return bytes(q.read(at+i,1)for i in range(length)).hex()
    def actor(fp):
        if raw(fp,0x848) is None:
            return None
        g=word(fp+4); top=word(g+0x74)if raw(g,0x88)is not None else 0
        return dict(FP=fp,GObj=g,TopN=top,status=word(fp+0x24),motion=word(fp+0x28),
            LR=word(fp+0x44),catch=word(fp+0x840),captured_by=word(fp+0x844),
            position=raw(top+0x1C,12),rotation=raw(top+0x30,12),scale=raw(top+0x40,12),
            clock=word(g+0x78)if raw(g,0x88)is not None else None)
    stack=q.alignment_pending
    while stack and pc==stack[-1]['return_pc'] and q.r[29]==stack[-1]['SP']:
        row=stack.pop();row.update(returned=True,after=actor(row['FP']),
            callee_after=list(q.r[16:24])+[q.r[30]],RA_after=q.r[31],SP_after=q.r[29])
    kind=None
    if pc==hooks['on_action_changed']:kind='package_callback'
    elif pc==hooks['ensure']:kind='sprite_ensure'
    elif pc==hooks['native_alignment']:kind='native_alignment'
    if kind is None:return
    if kind=='package_callback':fp=q.r[4]
    else:
        fp=word(q.r[4]+0x84)if raw(q.r[4],0x88)is not None else 0
    if (kind=='package_callback' and list(q.r[5:7])==[172,171]
            and not getattr(q,'diagnostic_copy',False) and not hasattr(q,'alignment_seed')):
        q.alignment_seed=dict(regions=[(at,bytes(data))for at,data in q.regions],
            r=list(q.r),f=list(q.f),hi=q.hi,lo=q.lo,condition=q.condition,
            fcr31=q.fcr31,rom=q.rom,trap_addresses=sorted(q.traps),FP=fp,PC=pc)
    row=dict(id=len(q.alignment_events),kind=kind,PC=pc,SP=q.r[29],return_pc=q.r[31],
        args=list(q.r[4:8]),FP=fp,before=actor(fp),returned=False,
        callee_before=list(q.r[16:24])+[q.r[30]],RA_before=q.r[31],
        tick=getattr(q,'capture',{}).get('tick'),ancestry=[x['id']for x in stack],writes=[])
    q.alignment_events.append(row);stack.append(row)


def validate_alignment_events(rows):
    need(rows and all(r['returned']for r in rows),'Actual alignment callback ledger incomplete')
    callbacks=[r for r in rows if r['kind']=='package_callback']
    need(callbacks,'No actual package callback observed')
    selected=[]
    for row in callbacks:
        children=[r for r in rows if row['id']in r['ancestry']]
        ensures=[r for r in children if r['kind']=='sprite_ensure']
        align=[r for r in children if r['kind']=='native_alignment']
        need(len(ensures)==1,'Existing sprite ensure must execute exactlyonce per callback')
        need(row['callee_before']==row['callee_after']and row['RA_before']==row['RA_after'],
             'Package callback clobbered callee-saved registers/RA')
        before,after=row['before'],row['after']
        need(before is not None and after is not None,'Actual callback actor identity absent')
        fields=('FP','GObj','TopN','status','motion','LR','catch','captured_by','position','scale','clock')
        need(all(before[n]==after[n]for n in fields),'Alignment callback moved fighter or changed native state')
        trigger=row['args'][1:3]==[172,171]and before['status']==172
        need(len(align)==int(trigger),'Alignment helper must run onlyonce on actual171->172')
        need(ensures[0]['args'][0]==before['GObj'],'Existing ensure received the wrong native actor')
        if trigger:
            native=align[0]
            need(native['args'][0]==before['GObj'] and native['args'][2]==before['TopN']+0x30
                 and native['args'][1]==native['SP']+0x30 and native['SP']==row['SP']-0x50,
                 'Actual native alignment GObj/rotation/scratch/stack ABI differs')
            need(native['callee_before']==native['callee_after']and native['RA_before']==native['RA_after'],
                 'Native alignment clobbered callee-saved registers/RA')
            need(after['rotation']==align[0]['after']['rotation'],
                 'Sprite callback changed the genuine native aligned rotation')
            need(align[0]['before']['position']==align[0]['after']['position'],
                 'Native helper unexpectedly changed TopN position')
            selected.append(dict(callback_id=row['id'],alignment_id=align[0]['id'],
                native_rotation=align[0]['after']['rotation'],old_rotation=before['rotation'],
                position_exact=True,callee_and_RA_exact=True,
                cache_writes=align[0]['writes']))
    need(len(selected)==1,'Exactlyone genuine captured-victim171->172 callback required')
    return dict(passed=True,actual_callbacks=len(callbacks),one_extra_alignment=selected,
        all_ensure_once=True,actual_position_LR_links_clock_scale_preserved=True,
        cache_write_ledger_is_observation_not_purity_claim=True,
        isolated_negative_guard_controls_accepted=False,
        complete_sprite_singleplayer_GPU_or_manual_accepted=False)

def diagnostic_guards(original, Cpu, hooks, output):
    """Execute isolated guard-mutated copies of a genuine callback-entry RAM image."""
    seed=getattr(original,'alignment_seed',None)
    need(seed is not None,'No actual callback-entry snapshot for isolated guards')
    output=output/'alignment-guard-seed';output.mkdir(exist_ok=False)
    ledger=[]
    for i,(at,data)in enumerate(seed['regions']):
        path=output/f'region-{i:03d}-{at:08x}.bin';path.write_bytes(data)
        ledger.append(dict(file=path.name,address=at,length=len(data),sha256=sha(data)))
    save(output/'seed.json',dict(schema='bomberman-actual-callback-entry-guard-seed-v1',
        PC=seed['PC'],FP=seed['FP'],r=seed['r'],f=seed['f'],hi=seed['hi'],lo=seed['lo'],
        fcr31=seed['fcr31'],regions=ledger,source='Genuine natural171->172 BEFORE callback instructions',
        host_diagnostic_patches_applied_to_accepted_scene=False))
    fp=seed['FP']
    def source_word(at):
        for start,data in reversed(seed['regions']):
            if start<=at<=start+len(data)-4:return int.from_bytes(data[at-start:at-start+4],'big')
        return int.from_bytes(seed['rom'].block(at,4),'big')
    g=source_word(fp+4);top=source_word(g+0x74);child=source_word(top+0x10)
    captor=source_word(fp+0x844);cfp=source_word(captor+0x84)
    attrs=source_word(cfp+0x9C8);joint=source_word(attrs+0x334)
    node=source_word(cfp+0x8E8+joint*4)
    cases=[('other-new-action',[],{5:171}),('other-old-action',[],{6:172}),
        ('other-current-status',[(fp+0x24,171)],{}),
        ('NULL-self-GObj',[(fp+4,0)],{}),('NULL-TopN',[(g+0x74,0)],{}),
        ('wrong-TopN-owner',[(top+4,captor)],{}),('NULL-TopN-child',[(top+0x10,0)],{}),
        ('wrong-child-owner',[(child+4,captor)],{}),('NULL-captor',[(fp+0x844,0)],{}),
        ('nonlive-captor',[(fp+0x844,0xDEAD0000)],{}),
        ('wrong-captor-identity',[(cfp+4,g)],{}),('bad-reciprocal',[(cfp+0x840,0)],{}),
        ('NULL-attributes',[(cfp+0x9C8,0)],{}),('joint-index32',[(attrs+0x334,32)],{}),
        ('joint-index-negative',[(attrs+0x334,0xFFFFFFFF)],{}),
        ('NULL-captor-joint',[(cfp+0x8E8+joint*4,0)],{}),('wrong-joint-owner',[(node+4,g)],{}),
        ('NULL-callback-FP',[],{4:0})]
    results=[]
    for name,patches,registers in cases:
        c=Cpu(seed['rom']);c.regions=[(at,bytearray(data))for at,data in seed['regions']]
        c._region_lookup={};c.r=list(seed['r']);c.f=list(seed['f'])
        c.hi,c.lo,c.condition,c.fcr31=seed['hi'],seed['lo'],seed['condition'],seed['fcr31']
        c.diagnostic_copy=True;c.alignment_events=[];c.alignment_pending=[]
        def forbidden(_):raise ValueError('Unexpected trapped service in native guard copy')
        c.traps={at:forbidden for at in seed['trap_addresses']}
        for at,value in patches:c.write(at,value)
        for register,value in registers.items():c.r[register]=value
        before=list(c.r[16:24])+[c.r[30]];sp=c.r[29]
        stores_before=len(c.writes)
        c.native_entry_observer=lambda pc,c=c:alignment_event(c,pc,hooks)
        c.run(seed['PC'],limit=2000000)
        c.native_entry_observer(c.pc)
        rows=c.alignment_events
        callbacks=[x for x in rows if x['kind']=='package_callback']
        ensure=[x for x in rows if x['kind']=='sprite_ensure']
        align=[x for x in rows if x['kind']=='native_alignment']
        need(len(callbacks)==len(ensure)==1 and not align and all(x['returned']for x in rows),
             'Guard did not skip alignment while retaining ensure: '+name)
        need(before==list(c.r[16:24])+[c.r[30]]and c.r[29]==sp,
             'Guard copy clobbered callee-saved registers or SP: '+name)
        writes=list(c.writes)[stores_before:]
        need(all(0x81300000<=at and at+size<=0x81302000 for at,size in writes),
             'Guard copy wrote outside its actual native stack: '+name)
        results.append(dict(case=name,passed=True,host_RAM_patches=patches,host_register_patches=registers,
            actual_callbacks=1,actual_ensure=1,actual_alignment=0,
            callee_saved_SP_exact=True,native_writes_stack_only=True,native_stack_stores=len(writes),events=rows))
    return dict(schema='bomberman-private278-isolated-native-guard-controls-v1',passed=True,
        seed_ledger_sha256=sha((output/'seed.json').read_bytes()),cases=results,
        actual_native_constructor_and_capture_seed=True,host_guard_mutations_only_in_diagnostic_copies=True,
        accepted_scene_modified=False,normal_gameplay_or_GPU_accepted=False)


def main():
    p = argparse.ArgumentParser(description=__doc__, add_help=False)
    for name in ('capture', 'output', 'predecessor-source', 'study', 'packets'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--expected-rom-sha256', required=True)
    p.add_argument('--expected-symbols-sha256', required=True)
    p.add_argument('--expected-outcome', choices=('capture',), required=True)
    args, base_args = p.parse_known_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole outer lease required')
    need(not args.output.exists(), 'Fresh actor/control output required')
    need(not any(x in base_args for x in ('--approach-once', '--incoming-target', '--settle-only')),
         'This bounded control requires a stationary target')
    subject = SUBJECT.read_subject(args.capture, predecessor_source=args.predecessor_source,
        study=args.study, packets=args.packets, expected_rom_sha256=args.expected_rom_sha256,
        expected_symbols_sha256=args.expected_symbols_sha256)
    module, metadata = make_adapter(subject)
    OriginalCpu = module.Cpu
    instances = []

    class ObservedCpu(OriginalCpu):
        def __init__(self, *positional, **keywords):
            self.lower_search_entries = []
            self.target_facing_writes = []
            self.capture_alignment_snapshots = []
            self.alignment_events = []
            self.alignment_pending = []
            super().__init__(*positional, **keywords)
            instances.append(self)

        def write(self, address, value, size=4):
            context = getattr(self, 'target_facing_observer', None)
            traced = context is not None and size == 4 and address in (
                context['TopN'] + 0x34, context['FP'] + 0x44)
            row = None
            if traced:
                def read_word(at):
                    return super(ObservedCpu, self).read(at)
                root, fp = context['TopN'], context['FP']
                xobj = read_word(root + 0x58) if super().read(root + 0x56, 1) else 0
                if xobj:
                    need(0x80000000 <= xobj <= 0x80800000 - 8,
                         'Observed first XObj outside RDRAM')
                row = dict(serial=len(self.target_facing_writes) + 1,
                    tick=getattr(self, 'capture', {}).get('tick'), PC=self.pc,
                    instruction=super().read(self.pc, instruction=True), address=address,
                    field='TopN.rotate.y' if address == root + 0x34 else 'FP.lr',
                    before=read_word(address), written=int(value) & 0xFFFFFFFF,
                    target_GObj=context['gobj'], target_FP=fp, target_TopN=root,
                    target_status=read_word(fp + 0x24), target_motion=read_word(fp + 0x28),
                    target_LR_before=read_word(fp + 0x44), target_FP_mode190_word=read_word(fp + 0x190),
                    owner_LR=read_word(self.capture['owner_FP'] + 0x44),
                    target_clock_word=read_word(context['gobj'] + 0x78),
                    current_native_process=read_word(0x80046A60),
                    native_event_ancestry=[dict(id=r['id'],kind=r['kind'],args=r['args'])
                        for r in getattr(self, 'native_pending', ())],
                    GPR=[int(v) & 0xFFFFFFFF for v in self.r], FPU_words=list(self.f),
                    TopN_first_XObj=xobj, TopN_first_XObj8_RAW=bytes(
                        super(ObservedCpu, self).read(xobj + n, 1) for n in range(8)).hex() if xobj else None)
            cache_rows=[(event,dict(PC=self.pc,address=address,size=size,before=self.read(address,size),
                written=int(value)&((1<<(8*size))-1)))for event in self.alignment_pending if event['kind']=='native_alignment']
            result = super().write(address, value, size)
            for event,store in cache_rows:
                store['committed_readback']=self.read(address,size)
                need(store['committed_readback']==store['written'],'Native alignment store did not commit')
                event['writes'].append(store)
            if row is not None:
                row['after'] = super().read(address)
                row['target_LR_after'] = super().read(context['FP'] + 0x44)
                self.target_facing_writes.append(row)
            return result

        def __setattr__(self, name, value):
            if name == 'native_entry_observer' and callable(value):
                need(0x800CDDD8 not in self.traps
                     and self.read(0x800CDDD8, instruction=True) == int.from_bytes(
                         subject.rom.data[0x800CDDD8 - 0x80084620:0x800CDDDC - 0x80084620], 'big'),
                     'Actual animation File loader must remain native and untrapped')
                checked=[]
                for native in (0x8014A5F0,0x800C9A38,0x800EDA0C,0x800ED3C0):
                    need(native not in self.traps and self.read(native,instruction=True)==self.rom.word(native),
                         'Actual native alignment/cache helper is trapped or incorrectly mapped')
                    checked.append(dict(PC=native,word=self.rom.word(native),untrapped=True))
                metadata['native_alignment_helper_entry_checks']=checked
                original = value
                def observed(pc):
                    original(pc)
                    alignment_event(self,pc,subject.report['capture_alignment_hooks'])
                    context = getattr(self, 'capture', None)
                    if context and pc == 0x8014A63C and any(
                            row['kind'] in ('Capture', 'CapturePhysics', 'CaptureWait')
                            for row in getattr(self, 'native_pending', ())):
                        def word(address):
                            return super(ObservedCpu, self).read(address)
                        def blob(address, size, *, stack_operand=False):
                            rdram = 0x80000000 <= address <= 0x80800000 - size
                            fixture_stack = (stack_operand
                                and 0x81300000 <= address <= 0x81302000 - size)
                            need((rdram or fixture_stack) and self.region(address, size) is not None,
                                 'Bounded already-mapped capture operand required')
                            return bytes(super(ObservedCpu, self).read(address + k, 1)
                                         for k in range(size)).hex()
                        owner = context['owner_FP']
                        attrs = word(owner + 0x9C8)
                        joint = word(attrs + 0x334)
                        need(0 <= joint < 32, 'Actual capture joint outside FP array')
                        node = word(owner + 0x8E8 + joint * 4)
                        chain, seen, at = [], set(), node
                        while at not in (0, 1):
                            need(at not in seen and len(chain) < 40,
                                 'Actual capture DObj ancestor chain invalid')
                            seen.add(at)
                            parent, parts = word(at + 0x14), word(at + 0x84)
                            chain.append(dict(DObj=at, parent_field_14=parent,
                                DObj_header_RAW=blob(at, 0x88), Parts=parts,
                                Parts_RAW=blob(parts, 0x90) if parts else None))
                            at = parent
                        # Native A5F0 saves its incoming victim GObj at sp+68
                        # before the observed C9A38 call; join that actual operand.
                        victim = word(self.r[29] + 0x68)
                        need(word(victim + 0x84) == context['target_FP'],
                             'Actual helper victim GObj/FP identity differs')
                        top = word(victim + 0x74)
                        neighbor = word(top + 0x10)
                        self.capture_alignment_snapshots.append(dict(
                            tick=context['tick'], PC=pc, stack=self.r[29],
                            pending_event_ids=[row['id'] for row in self.native_pending],
                            matrix_after_actual_C9A38_RAW=blob(self.r[29] + 0x1C, 64, stack_operand=True),
                            owner_FP=owner, capture_joint=joint, owner_joint=node,
                            actual_owner_joint_ancestor_chain=chain,
                            victim_GObj=victim, victim_FP=context['target_FP'],
                            victim_TopN=top, victim_TopN_RAW=blob(top, 0x88),
                            victim_neighbor_field10=neighbor,
                            victim_neighbor_RAW=blob(neighbor, 0x50),
                            no_extra_native_call_or_RAM_write=True))
                    if (context and pc == 0x800E5E58 and self.r[4] == context['owner_GObj']):
                        fp = context['owner_FP']
                        self.lower_search_entries.append(dict(tick=context['tick'], PC=pc,
                            owner_GObj=self.r[4], owner_FP=fp,
                            hitbox_state=super(ObservedCpu, self).read(fp + 0x294),
                            radius_word=super(ObservedCpu, self).read(fp + 0x294 + 0x24)))
                value = observed
            super().__setattr__(name, value)

    module.Cpu = ObservedCpu
    original_argv = sys.argv
    failure = None
    try:
        sys.argv = [original_argv[0], '--capture', str(args.capture), '--output', str(args.output), *base_args]
        module.main()
    except BaseException as error:
        failure = error
    finally:
        sys.argv = original_argv
        module.Cpu = OriginalCpu
    need(args.output.is_dir() and (args.output / 'actor.json').is_file(),
         'Native fixture produced no actor receipt: ' + repr(failure))
    raw = (args.output / 'actor.json').read_bytes()
    report = json.loads(raw)
    observed = [q for q in instances if q.lower_search_entries]
    known_miss = type(failure) is ValueError and failure.args == (BASE.MISS,)
    result = dict(schema='bomberman-private278-capture-alignment-native-control-v1', passed=False,
        subject=dict(subject.report), adapter=metadata, actor_sha256=sha(raw),
        actual_alignment_events=[r for cpu in observed for r in cpu.alignment_events],
        isolated_negative_guard_controls_accepted=False,
        actual_search_entries=[r for q in observed for r in q.lower_search_entries],
        capture_alignment_snapshots=[r for q in observed for r in q.capture_alignment_snapshots],
        paired_pose_snapshots=[r for q in observed for r in getattr(q, 'paired_pose_snapshots', [])],
        paired_pose_snapshots_are_native_operands_not_GPU_acceptance=True,
        native_target_facing_writes=[r for q in observed for r in q.target_facing_writes],
        native_facing_observer_initialized_after_postGC_tick0=True,
        later_direct_abort_writes_are_outside_saved_postGC_serial_boundaries=True,
        capture_snapshots_are_raw_operands_not_visible_contact_acceptance=True,
        expected_outcome=args.expected_outcome, base_exception=repr(failure) if failure else None,
        native_world_geometry_and_contact_review_accepted=False,
        GPU_or_controller_feel_or_gameplay_or_install_accepted=False)
    save(args.output / 'lower-grab-control.json', result)
    if failure is not None and not known_miss:
        raise failure.with_traceback(failure.__traceback__)
    need(len(observed) == 1, 'Exactly one actual searching actor CPU required')
    q = observed[0]
    need(report['rom_sha256'] == args.expected_rom_sha256
         and report['symbols_sha256'] == args.expected_symbols_sha256
         and report['fighter_id'] == subject.report['fighter_id'], 'Wrong actual ROM/actor identity')
    events = report.get('events') or report.get('native_capture_hold', {}).get('events') or []
    need(events and all(x['returned'] for x in events) and not report.get('pending'),
         'Native event chain did not close')
    need(len({x['id'] for x in events}) == len(events), 'Duplicate native event IDs')
    active = [r for r in q.lower_search_entries if r['hitbox_state'] == 2]
    need(active and all(r['radius_word'] == 0x41F00000 for r in active), 'Actual active catch radius is not R30')
    geometry = [r for r in events if r['kind'] == 'geometry']
    rectangles = [r for r in events if r['kind'] == 'rectangle']
    need(all(r['attack_bytes'][0x24 * 2:0x28 * 2] == '41f00000' for r in geometry),
         'Actual native geometry attack struct radius at+24 differs')
    need(all(r['radius_word'] == '0x41f00000' for r in rectangles), 'Actual native rectangle radius differs')
    active_frames = [f for f in report['frames'] if f['owner']['status'] in (0xA6, 0xA7, 0xA8)]
    need(active_frames and all(f['owner']['heavy28'] for f in active_frames),
         'Actual owner hidden game-joint28 missing during Grab/Pull/hold')
    selected_loads = [r for r in events if r['kind'] == 'FileLoad'
                      and r['args'][0] in {b['file_id'] for b in subject.bindings.values()}]
    by_id = {r['id']: r for r in events}
    def causal_load(action):
        fid = subject.bindings[action]['file_id']
        return [r for r in selected_loads if r['args'][0] == fid and any(
            by_id[ancestor]['kind'] == 'SetStatus'
            and by_id[ancestor]['args'][:2] == [q.capture['owner_GObj'], action]
            for ancestor in r['ancestry'])]
    need(causal_load(0xA6),
         'Actual A6 File-load did not consume the new selected packet')
    snap = []
    for event in events:
        if event['kind'] in ('Capture', 'CapturePhysics', 'CaptureWait'):
            before, after = positions(event['target_before']), positions(event['target_after'])
            snap.append(dict(event_id=event['id'], kind=event['kind'], tick=event['tick'],
                before=before, after=after, distance=math.dist(before, after)))
    result.update(actual_geometry_queries=len(geometry), actual_rectangle_queries=len(rectangles),
        actual_selected_stream_loads=selected_loads,
        owner_SetStatus_causal_stream_loads={hex(a): causal_load(a) for a in (0xA6, 0xA7)},
        observed_hidden_joint28_present_during_actual_Grab_Pull_hold=True,
        hidden28_presence_after_native_retirement_not_required=True,
        actual_target_capture_callback_displacements=snap,
        max_target_capture_callback_displacement=max((r['distance'] for r in snap), default=0),
        native_world_geometry_and_contact_review_accepted=False)
    if args.expected_outcome == 'miss':
        need(known_miss and report['passed'] is False, 'Declared negative unexpectedly captured')
        proof = BASE.negative_opportunity(report)
        links = {fp + off for fp in (q.capture['owner_FP'], q.capture['target_FP']) for off in (0x840, 0x844)}
        need(not any(w['address'] in links and w['after'] for w in q.capture['writes']),
             'Transient capture link in declared negative')
        result.update(passed=True, status='COMPLETE45_NATIVE_R30_REJECTION', negative_opportunity=proof)
    else:
        hold = report.get('native_capture_hold', {})
        if known_miss:
            result.update(status='NO_CAPTURE_IN_DECLARED_POSITIVE_OPPORTUNITY', completed_miss=True)
            save(args.output / 'lower-grab-control.json', result)
            raise failure
        need(report['passed'] is True and hold.get('passed') is True and hold['paired_hold_updates'] == 3,
             'Positive did not earn genuine three-update paired A8 hold')
        need(causal_load(0xA7),
             'Actual A7 File-load did not consume the new Pull packet')
        need(any(r['result'] for r in geometry), 'Positive lacks actual geometry acceptance')
        release = report['native_held_release']
        need(release['API'] == '0x80149AC8' and len(release['suffix']) == 8
             and release['host_link_or_position_or_status_write'] is False, 'Native abort/suffix incomplete')
        result.update(passed=True, status='POSITIVE_NATIVE_R30_CAPTURE_HOLD_ABORT')
    result['actual_alignment_events']=q.alignment_events
    result['alignment_transaction']=validate_alignment_events(q.alignment_events)
    result['isolated_guard_controls']=diagnostic_guards(q,OriginalCpu,subject.report['capture_alignment_hooks'],args.output)
    result['isolated_negative_guard_controls_accepted']=True
    save(args.output / 'lower-grab-control.json', result)
    print(json.dumps(dict(passed=result['passed'], status=result['status'],
        geometry_queries=len(geometry), max_capture_displacement=result['max_target_capture_callback_displacement'])), flush=True)


if __name__ == '__main__':
    main()
