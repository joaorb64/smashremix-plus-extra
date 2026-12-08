"""Typed actual-ROM subject for the strict private runtime-only278 overlay."""
from dataclasses import dataclass,replace
import json
from pathlib import Path
import struct
from types import MappingProxyType

from scripts.bomberman import capture_alignment_source_v1 as OWN
from scripts.bomberman import compile_lower_grab_matched_trial_v1 as UTIL
from tests.blitz_mips import CompiledRom,symbols
from tests.css_native_files import compiled_file_table

BUILD_SCHEMA='bomberman-private-capture-wait-alignment278-compiled-v1'
SCHEMA='bomberman-private-capture-wait-alignment278-readonly-subject-v1'
EXPECTED_HELPERS=set((*UTIL.HELPERS,
    'scripts/bomberman/capture_alignment_source_v1.py',
    'scripts/bomberman/capture_alignment_compiled_subject_v1.py',
    'scripts/bomberman/compile_capture_alignment_trial_v1.py',
    'scripts/bomberman/runtime/capture_wait_alignment_v1.asm'))
EXPECTED_PROTECTION={*('shared_restored:'+n for n in UTIL.SHARED),
    'canonical275_RAW_exact','actual_overlay278_RAW_exact','private_source278_RAW_exact',
    'overlay_receipt_RAW_exact','parent_source277_RAW_exact','parent_capture_ROM_symbols_exact',
    'original_proof_inputs_exact','declared_helpers_RAW_exact','canonical_InputDelay_RAW_exact','original_ROM_RAW_exact'}


@dataclass(frozen=True)
class CaptureAlignmentSubject:
    capture:Path
    rom_path:Path
    symbols_path:Path
    rom:object
    labels:object
    table:object
    source_files:object
    bindings:object
    heap_expectation:object
    graph_expectation:object
    report:object


def inspect_compiled(capture,parent,source):
    """Actual current File/code readback only; no CPU/native procedure executes."""
    cap=OWN.chain(capture);rom=CompiledRom(cap/'ssb64asm_extra.z64');labels=symbols(cap/'symbols.log')
    rom_sha=OWN.sha(rom.data);symbol_sha=OWN.sha((cap/'symbols.log').read_bytes())
    table=compiled_file_table(rom);old=parent.table
    OWN.need(len(table)==len(old),'Runtime-only overlay must not add or remove any native File')
    records=[]
    for i,(a,b)in enumerate(zip(old,table)):
        OWN.need((a.data,a.idx,a.tbl,a.res)==(b.data,b.idx,b.tbl,b.res),'Protected compiled File differs: '+str(i))
        records.append(UTIL.table_record(i,b))
    definitions=UTIL.aliases(cap/'File.asm')
    OWN.need(definitions==UTIL.aliases(parent.capture/'File.asm'),'Actual generated File aliases changed')
    processed=OWN.SAFE.snapshot(OWN.chain(cap/'package'),2048)
    previous=OWN.SAFE.snapshot(parent.capture/'package',2048)
    OWN.need(set(processed)==set(previous)|{OWN.NEW_FILE},'Processed full package domain differs')
    for n,b in previous.items():
        if n not in OWN.CHANGED:OWN.need(processed[n]==b,'Protected processed payload changed: '+n)
    OWN.need(processed['main.asm']==OWN.rewrite_main(previous['main.asm']),
        'Processed callback/include differs beyond the exact runtime overlay')
    OWN.need(processed['source-manifest.json']==source['source-manifest.json']
        and processed[OWN.NEW_FILE]==source[OWN.NEW_FILE],'Processed owned source metadata/code differs')
    st=labels['Character.BOMBERMAN_character_struct'];fighter=rom.fighter_id(st)
    OWN.need(fighter==parent.report['fighter_id'],'Dynamic fighter identity changed')
    motion,count=rom.word(st+0x64),rom.word(st+0x6C)
    old_st=parent.report['character_struct'];old_motion,old_count=parent.rom.word(old_st+0x64),parent.rom.word(old_st+0x6C)
    OWN.need(0<count<=512 and count==old_count and rom.block(motion,count*12)==parent.rom.block(old_motion,count*12),
        'Runtime-only hook changed native descriptor File/events/flags')
    bindings={}
    for action,slot in zip((0xA6,0xA7),OWN.PARENT.SOURCE.NEW):
        status=struct.unpack('>5I',rom.block(0x80128DD8+action*20,20));index=status[0]>>22
        OWN.need(index<count,'Selected native descriptor invalid')
        fid,event,flags=struct.unpack('>3I',rom.block(motion+index*12,12))
        symbol='Bomberman.BombermanGrabsData.'+('grab_native_v1'if action==0xA6 else'grab_pull_native_v1')
        OWN.need(fid==definitions['BOMBERMAN_ANIM_'+slot] and event==labels[symbol] and flags==0x10000001,
            'Current selected lower-grab binding differs')
        raw=bytes(table[fid].extract('data'));ticks,expected=OWN.PARENT.SOURCE.NEW[slot]
        OWN.need(raw==source['animations/'+slot+'.bin']and OWN.sha(raw)==expected,'Selected P5 packet differs')
        bindings[action]=dict(action=action,actual_descriptor=index,file_id=fid,flags=flags,event_pointer=event,
            event_symbol=symbol,slot=slot,packet_sha256=OWN.sha(raw),P5_decoded_frames=ticks+1,P5_actual_pointer_entries=25,loop=False)
    OWN.need(rom.word(0x80128DD8+0xA8*20)>>22==0x3FE,'A8 descriptorless-2 changed')
    abort=labels['Bomberman.BombermanGrabsData.abort_descriptor']
    OWN.need(struct.unpack('>14i',rom.block(abort,56))==tuple([-1,0,361,0,0,20,0]*2),'Abort descriptor changed')
    event=OWN.PARENT.catch_script(rom.block(bindings[0xA6]['event_pointer'],0x34),abort)
    OWN.need(rom.block(bindings[0xA7]['event_pointer'],20)==struct.pack('>5I',0x18000000,0xAC000000,0x30000000,abort,0),
        'Actual Pull events changed')
    main_id,model_id=rom.word(st),rom.word(st+0xC)
    OWN.need(main_id==definitions['BOMBERMAN_MAIN'] and model_id==definitions['BOMBERMAN_CHARACTER'],'Current Main/model IDs differ')
    main,model=bytes(table[main_id].extract('data')),bytes(table[model_id].extract('data'));attr=rom.word(st+0x60)
    OWN.need(main==processed['main.bin'] and model==processed['character.bin'],'Actual processed/compiled pair differs')
    OWN.need(source['main.bin']==parent.source_files['main.bin'] and source['character.bin']==parent.source_files['character.bin'],
        'Independent raw source Main/model differs')
    OWN.need(struct.unpack_from('>f',main,attr+0x80)[0]==72.,'Actual push72 changed')
    fgm=UTIL.audio_aliases(cap/'package/main.asm')
    OWN.need(fgm==parent.report['actual_generated_FGM_roles'] and int.from_bytes(main[attr+0xBA:attr+0xBC],'big')==fgm['HERO_HURT_0'],
        'Actual compiled audio role identities changed')
    hooks=dict(on_action_changed=labels['Bomberman.action_changed_'],
        alignment_wrapper=labels['Bomberman.BombermanCaptureAlignmentV1.action_changed_'],
        main_callback=labels['Bomberman.action_changed_'],ensure=labels['Bomberman.BombermanSprites.ensure_'],
        live_fighter=labels['Bomberman.BombermanSprites.live_fighter_'],native_alignment=0x8014A5F0)
    table_entry=rom.word(labels['Character.on_action_changed.table']+fighter*4)
    OWN.need(table_entry==hooks['main_callback'],'Actual character callback table differs')
    def jump_target(pc,opcode):
        w=rom.word(pc);OWN.need(w>>26==opcode,'Expected actual J/JAL at '+hex(pc))
        return ((pc+4)&0xF0000000)|((w&0x3FFFFFF)<<2)
    OWN.need(jump_target(hooks['main_callback'],2)==hooks['alignment_wrapper'] and rom.word(hooks['main_callback']+4)==0,
        'Current callback does not forward unchanged FTStruct ABI')
    start,end=hooks['alignment_wrapper'],hooks['main_callback']
    OWN.need(0<end-start<=4096 and rom.word(start)==0x27BDFFB0,'Bounded wrapper/prologue differs')
    words=[rom.word(pc)for pc in range(start,end,4)]
    calls=[jump_target(pc,3)for pc in range(start,end,4)if rom.word(pc)>>26==3]
    OWN.need(calls.count(0x8014A5F0)==1 and calls.count(hooks['ensure'])==1
        and calls.count(hooks['live_fighter'])==2 and len(calls)==4,'Wrapper exact native/helper call sites differ')
    OWN.need(all((w>>21)&31==29 for w in words if w>>26==43)
        and not any(w>>26 in(40,41,57)for w in words),'Wrapper contains a nonstack direct game-state store')
    OWN.need(words[-6:]==[0x8FB20020,0x8FB1001C,0x8FB00018,0x8FBF0014,0x03E00008,0x27BD0050],
        'Wrapper callee-saved/RA/SP restore differs')
    heap,graph=OWN.PARENT.derive_resources(rom,labels,table,st,rom_sha256=rom_sha,symbols_sha256=symbol_sha)
    OWN.need(heap['complete_motion_heap_bytes']==parent.heap_expectation['complete_motion_heap_bytes']
        and graph['forward_closure_ids']==parent.graph_expectation['forward_closure_ids'],'Runtime-only resource heap/graph changed')
    resources=[]
    old_resources=json.loads((parent.capture/'compiled-readback.json').read_bytes())['compiled_resources']
    for row in old_resources:
        fid=definitions[row['alias']];raw=bytes(table[fid].extract('data'));path=row['path']
        OWN.need(fid==row['file_id'] and OWN.sha(raw)==row['sha256'] and raw==processed[path],
            'Complete actual own-resource identity differs: '+row['alias'])
        resources.append(dict(row))
    report=dict(schema=SCHEMA,passed=True,rom_sha256=rom_sha,symbols_sha256=symbol_sha,
        source278_RAW={n:OWN.sha(b)for n,b in source.items()},parent_source277_RAW=dict(parent.report['source277_RAW']),
        fighter_id=fighter,character_struct=st,Main_file_id=main_id,model_file_id=model_id,
        model_sha256=OWN.sha(model),Main_sha256=OWN.sha(main),Main_attribute_offset=attr,push_range_width=72.,
        source_model_sha256=OWN.sha(source['character.bin']),source_Main_sha256=OWN.sha(source['main.bin']),
        raw_source_and_processed_compiled_Main_model_are_distinct_roles=True,
        actual_File6_bomb_id=rom.word(st+0x14),actual_File7_sprites_id=rom.word(st+0x18),
        actual_generated_FGM_roles=fgm,bindings={hex(k):v for k,v in bindings.items()},compiled_catch_event=event,
        source55_scene_sha256=parent.report['source55_scene_sha256'],P5_receipt_sha256=parent.report['P5_receipt_sha256'],
        original196_and_new2_source_packets_exact=True,source_joint_count=25,
        hidden_heavy_source_joint=24,hidden_heavy_game_joint=28,capture_alignment_hooks=hooks,
        mathematical_heap_expectation=heap,current_Main_graph=graph,native_File_count=len(table),
        all_parent_File_storage_and_dependency_records_exact=True,compiled_resources=resources,
        actual_File_aliases=definitions,native_motion_count=count,compiled_wrapper_bytes=end-start,
        new_captured_posture_bound=False,native_parser_heap_actor_contact_or_GPU_executed=False)
    return CaptureAlignmentSubject(cap,cap/'ssb64asm_extra.z64',cap/'symbols.log',rom,MappingProxyType(labels),table,
        MappingProxyType(dict(source)),MappingProxyType(bindings),MappingProxyType(heap),MappingProxyType(graph),MappingProxyType(report)),records


def read_subject(capture,*,predecessor_source,study,packets,expected_rom_sha256,expected_symbols_sha256):
    cap=OWN.chain(capture);build_raw=OWN.chain(cap/'build.json').read_bytes();build=json.loads(build_raw)
    OWN.need(build['schema']==BUILD_SCHEMA and build['passed'] is True and build['phase']=='complete-private-capture-alignment278',
        'Actual positive private278 compilation required')
    OWN.need(not build['final_protection']['errors'] and set(build['final_protection']['checks'])==EXPECTED_PROTECTION
        and all(v is True for v in build['final_protection']['checks'].values()),
        'Private278 compilation protection failed')
    parent,source=OWN.guard(cap/'inputs',build['base_capture'],predecessor_source,study,packets)
    OWN.need({n:OWN.sha(b)for n,b in source.items()}==build['source_inputs_RAW'],'Actual full278 source ledger differs')
    source_ledger=(cap/'source-inputs.json').read_bytes()
    OWN.need(OWN.sha(source_ledger)==build['source_inputs_sha256'] and json.loads(source_ledger)==build['source_inputs_RAW']
        and OWN.sha(source['source-manifest.json'])==build['source_manifest_sha256'],'Captured full278 source ledger differs')
    OWN.need(set(build['helpers'])==EXPECTED_HELPERS
        and all(OWN.sha(OWN.chain(OWN.ROOT/n).read_bytes())==h for n,h in build['helpers'].items()),'Compiled helper context changed')
    OWN.need(OWN.sha((cap/'overlay.json').read_bytes())==build['overlay_sha256']
        and (cap/'parent-build.json').read_bytes()==(parent.capture/'build.json').read_bytes(),'Captured overlay/parent receipts differ')
    processed=OWN.SAFE.snapshot(cap/'package',2048)
    OWN.need({n:OWN.sha(b)for n,b in processed.items()}==build['processed_package_RAW'],'Actual processed package changed')
    generated=OWN.SAFE.snapshot(cap/'generated-src',12000)
    OWN.need({n:OWN.sha(b)for n,b in generated.items()}==build['generated_src_RAW'],'Actual captured generated source changed')
    OWN.need(all((cap/n).read_bytes()==generated[n]for n in UTIL.GENERATED),'Selected generated source copies differ')
    subject,records=inspect_compiled(cap,parent,source)
    OWN.need(subject.report['rom_sha256']==build['rom_sha256']==expected_rom_sha256
        and subject.report['symbols_sha256']==build['symbols_sha256']==expected_symbols_sha256,'Exact current ROM/symbol pair required')
    readback=(cap/'compiled-readback.json').read_bytes()
    OWN.need(OWN.sha(readback)==build['compiled_readback_sha256'] and json.loads(readback)==dict(subject.report),'Actual typed readback differs')
    OWN.need(json.loads((cap/'all-File-correspondence.json').read_bytes())['actual_new_table']==records,'Complete File record ledger differs')
    return replace(subject,report=MappingProxyType(dict(subject.report,
        build_sha256=OWN.sha(build_raw),overlay_receipt_sha256=build['overlay_sha256'],
        parent_build_sha256=OWN.PARENT_BUILD_SHA)))
