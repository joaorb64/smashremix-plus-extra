"""Actual284 typed readback; no old-source guard or native execution.

All old character File IDs must survive. The only allowed old global File move
is the existing labelled final Freeze import after the two new animations.
"""
import ast
import inspect as pyinspect
import json
from pathlib import Path
import re
import struct
import textwrap
from types import MappingProxyType, SimpleNamespace

from scripts.bomberman import owned_grab_step58_contract_v1 as OWN
from scripts.bomberman import compile_lower_grab_matched_trial_v1 as UTIL
from scripts.bomberman.lower_grab_compiled_subject_v2 import LowerGrabSubject, catch_script, derive_resources, file_symbols
from tests.blitz_mips import CompiledRom, symbols
from tests.css_native_files import compiled_file_table

SCHEMA = 'bomberman-private-owned58-required284-compiled-subject-v1'
NEW_ALIASES = {n: 'BOMBERMAN_ANIM_' + OWN.ROLES.FILES[n][:-4] for n in OWN.ROLES.VARIANTS}


def pointer_equal(old, new, old_labels, labels):
    if old < 0x80400000 or old in (0xFFFFFFFF, 0xFFFFFFFE): return old == new
    return any(labels.get(n) == new for n,v in old_labels.items() if v == old)


def native_prefix(capture, parent, files, old_files):
    """Existing File/processed-pair math with exact two role-name changes."""
    tree = ast.parse(textwrap.dedent(pyinspect.getsource(UTIL.inspect_compiled)))
    changes = dict(parent_grab=0, parent_pull=0, file_ledger=0, readback=0)
    class Names(ast.NodeTransformer):
        def visit_Constant(self, n):
            table = {'GRAB_NATIVE_V1': ('parent_grab','GRAB_LOWER_REACH_STUDY_V1'),
                'GRAB_PULL_NATIVE_V1': ('parent_pull','GRAB_PULL_LOWER_REACH_STUDY_V1'),
                'all-File-correspondence.json': ('file_ledger','generic-two-File-prefix-correspondence.json'),
                'compiled-readback.json': ('readback','generic-two-File-prefix-readback.json')}
            if isinstance(n.value,str) and n.value in table:
                key,value=table[n.value];changes[key]+=1;return ast.copy_location(ast.Constant(value),n)
            return n
    tree=ast.fix_missing_locations(Names().visit(tree))
    OWN.need(changes==dict(parent_grab=1,parent_pull=1,file_ledger=1,readback=1), 'Exact current two-stream math sites differ')
    # The reused math originally writes two diagnostic JSON files. Collect those
    # values privately so a typed readback never rewrites its immutable capture.
    collected={}
    def collect(path,value):
        name=Path(path).name
        OWN.need(name not in collected,'Duplicate private static prefix ledger')
        collected[name]=value
    ns=dict(UTIL.__dict__,OWN=SimpleNamespace(need=OWN.need,NEW=tuple(OWN.ROLES.FILES[n][:-4] for n in OWN.ROLES.VARIANTS)),save=collect)
    exec(compile(tree,'<private284 exact existing two-File math>','exec'),ns)
    try:result=ns['inspect_compiled'](capture,parent,files,old_files)
    except BaseException as error:
        error.static_prefix_ledgers=collected
        raise
    OWN.need(set(collected)=={'generic-two-File-prefix-correspondence.json','generic-two-File-prefix-readback.json'},
        'Exact privately collected static prefix evidence required')
    return result,dict(exact_sites=changes,actual58_roles_not_old277_source_guard=True,
        read_only_diagnostic_values_collected_not_written={n:OWN.sha(OWN.encode(v))for n,v in collected.items()},
        adapted_AST_sha256=OWN.sha(ast.dump(tree,include_attributes=False).encode()))


def freeze_id(path):
    values=re.findall(r'^\s*constant\s+EXTRA_IMPORT_FREEZE_TEXTURES\(0x([0-9A-Fa-f]+)\)',path.read_text(),re.M)
    OWN.need(len(values)==1,'Unique actual terminal Freeze import alias required')
    return int(values[0],16)


def inspect_compiled(capture,parent_capture,source):
    cap,parent=OWN.chain(capture),OWN.chain(parent_capture)
    subject=OWN.validate_matched_files(source);old_files=dict(subject['parent_files'])
    old,rom=CompiledRom(parent/'ssb64asm_extra.z64'),CompiledRom(cap/'ssb64asm_extra.z64')
    old_labels,labels=symbols(parent/'symbols.log'),symbols(cap/'symbols.log')
    OWN.need(OWN.sha(old.data)==OWN.PARENT.QUALIFIED_ROM_SHA
        and OWN.sha((parent/'symbols.log').read_bytes())==OWN.PARENT.QUALIFIED_SYMBOLS_SHA,'Exact current922e/5771 parent required')
    prefix,adaptation=native_prefix(cap,parent,source,old_files)
    table,old_table=compiled_file_table(rom),compiled_file_table(old)
    definitions,old_definitions=UTIL.aliases(cap/'File.asm'),UTIL.aliases(parent/'File.asm')
    additions={definitions[name] for name in NEW_ALIASES.values()}
    old_freeze,new_freeze=freeze_id(parent/'File.asm'),freeze_id(cap/'File.asm')
    OWN.need(old_freeze==len(old_table)-1 and new_freeze==len(table)-1==old_freeze+2
        and additions=={old_freeze,old_freeze+1},'Only two character Files before the labelled final Freeze are allowed')
    OWN.need(set(definitions)==set(old_definitions)|set(NEW_ALIASES.values())
        and len(old_definitions)==204 and len(definitions)==206
        and all(definitions[n]==i for n,i in old_definitions.items()),'All204 old Bom File IDs plus exactly two new aliases required')
    for i in range(old_freeze):
        a,b=old_table[i],table[i]
        OWN.need((a.data,a.idx,a.tbl,a.res)==(b.data,b.idx,b.tbl,b.res),'Old native File changed at same ID: '+str(i))
    a,b=old_table[old_freeze],table[new_freeze]
    OWN.need((a.data,a.idx,a.tbl,a.res)==(b.data,b.idx,b.tbl,b.res),'Final Freeze payload/dependencies/metadata changed')
    processed=OWN.SAFE.snapshot(cap/'package',2048);old_processed=OWN.SAFE.snapshot(parent/'package',2048)
    for n in ('main.bin','character.bin',*[n for n in old_files if n.startswith('animations/')]):
        OWN.need(processed[n]==old_processed[n],'Actual processed old Main/model/199 resource changed: '+n)
    OWN.need(all((cap/n).read_bytes()==(cap/'generated-src'/n).read_bytes()for n in UTIL.GENERATED),
        'Actual selected six generated copies differ')
    st,old_st=labels['Character.BOMBERMAN_character_struct'],old_labels['Character.BOMBERMAN_character_struct']
    fighter=rom.fighter_id(st);OWN.need(fighter==old.fighter_id(old_st),'Scoped fighter identity changed')
    motion,count=rom.word(st+0x64),rom.word(st+0x6C);old_motion,old_count=old.word(old_st+0x64),old.word(old_st+0x6C)
    OWN.need(count==old_count and 0<count<=512,'A6/A7 rebind must not reserve a new parameter row')
    bindings={};changed={}
    for action,slot in ((0xA6,'GRAB_STEP_RESEARCH_V1'),(0xA7,'GRAB_PULL_STEP_RESEARCH_V1')):
        index=rom.word(0x80128DD8+action*20)>>22
        descriptor=struct.unpack('>3I',rom.block(motion+index*12,12))
        old_descriptor=struct.unpack('>3I',old.block(old_motion+index*12,12))
        event='Bomberman.BombermanGrabsData.'+('grab_native_v1'if action==0xA6 else'grab_pull_native_v1')
        alias=NEW_ALIASES[slot]
        OWN.need(descriptor==(definitions[alias],labels[event],0x10000001)
            and old_descriptor==(old_definitions['BOMBERMAN_ANIM_'+OWN.ROLES.VARIANTS[slot][0]],old_labels[event],0x10000001),
            'Actual new/current Grab-Pull File/event/flags roles differ')
        filename='animations/'+OWN.ROLES.FILES[slot]
        OWN.need(bytes(table[descriptor[0]].extract('data'))==source[filename],'Actual selected new packet differs')
        bindings[action]=dict(action=action,parameter=index,actual_descriptor=index,file_id=descriptor[0],flags=descriptor[2],
            move=descriptor[1],command=descriptor[1],slot=slot,filename=filename,alias=alias,command_symbol=event)
        changed[index]=descriptor[0]
    relocations=[]
    for i in range(count):
        before=struct.unpack('>3I',old.block(old_motion+i*12,12));after=struct.unpack('>3I',rom.block(motion+i*12,12))
        OWN.need(after[0]==changed.get(i,before[0]) and before[2]==after[2]
            and pointer_equal(before[1],after[1],old_labels,labels),'Unrelated descriptor File/flags/command changed: '+str(i))
        if before[1]!=after[1]:relocations.append(dict(kind='descriptor',index=i,old=before[1],new=after[1]))
    for action in range(220):
        before=struct.unpack('>5I',old.block(0x80128DD8+action*20,20));after=struct.unpack('>5I',rom.block(0x80128DD8+action*20,20))
        OWN.need(before[0]==after[0] and all(pointer_equal(a,b,old_labels,labels)for a,b in zip(before[1:],after[1:])),
            'Shared native status semantics changed: '+str(action))
        if before!=after:relocations.append(dict(kind='shared_status',action=action,old=before,new=after))
    profile=json.loads(source[OWN.PARENT.PROFILE])
    OWN.need(rom.block(motion+150*12,12).hex()==profile['old150_RAW']
        and rom.block(0x80128DD8+171*20,20).hex()==profile['old171_shared_status_RAW']
        and rom.block(0x80128DD8+177*20,20).hex()==profile['old177_shared_status_RAW'], 'Original150/File5528/shared171/177 must remain RAW')
    def private_count(folder,files):
        text=(folder/'Character.asm').read_text();scope=text.split('scope action_array_size {',1)[1].split('}',1)[0]
        values=re.findall(r'constant\s+MARIO\(0x([0-9A-Fa-f]+)\)',scope)
        OWN.need(len(values)==1 and int(values[0],16)%20==0,'Actual Mario private-array extent required')
        return int(values[0],16)//20+files['main.asm'].count(b'Character.add_new_action(BOMBERMAN,')
    private=private_count(cap,source);OWN.need(private==private_count(parent,old_files),'Existing private action extent changed')
    for i in range(private):
        before=struct.unpack('>5I',old.block(old_labels['Character.BOMBERMAN_action_array']+i*20,20))
        after=struct.unpack('>5I',rom.block(labels['Character.BOMBERMAN_action_array']+i*20,20))
        OWN.need(before[0]==after[0] and all(pointer_equal(a,b,old_labels,labels)for a,b in zip(before[1:],after[1:])),
            'Existing private status semantics changed: '+str(i))
    mapping=rom.word(labels['Character.action_replace_map.table']+fighter*4)
    old_mapping=old.word(old_labels['Character.action_replace_map.table']+fighter*4)
    map_raw=rom.block(mapping,8);OWN.need(map_raw==old.block(old_mapping,8),'Captured171 replacement map changed')
    original_status,captured_action,end=struct.unpack('>HHI',map_raw)
    OWN.need(original_status==171 and end==0xFFFFFFFF,'Exact171-only replacement map required')
    captured=struct.unpack('>5I',rom.block(labels['Character.BOMBERMAN_action_array']+(captured_action-0xDC)*20,20))
    capture_index=captured[0]>>22;capture_descriptor=struct.unpack('>3I',rom.block(motion+capture_index*12,12))
    OWN.need(captured==(capture_index<<22,0,0,0x8014A6B4,0x8014A72C)
        and capture_descriptor==(definitions['BOMBERMAN_ANIM_ZZ_CAPTURE_TORSO_TUCK_V1'],440,0x80000001),
        'Existing isolated captured CUB callbacks/descriptor changed')
    event=labels['Bomberman.BombermanGrabsData.grab_native_v1'];old_event=old_labels['Bomberman.BombermanGrabsData.grab_native_v1']
    script=rom.block(event,52);old_script=old.block(old_event,52)
    catch=catch_script(script,struct.unpack_from('>I',script,12)[0]);catch_script(old_script,struct.unpack_from('>I',old_script,12)[0])
    OWN.need(pointer_equal(struct.unpack_from('>I',old_script,12)[0],struct.unpack_from('>I',script,12)[0],old_labels,labels),
        'Catch abort source pointer semantics changed')
    hooks={k:labels[n]for k,n in {'on_action_changed':'Bomberman.action_changed_',
        'main_callback':'Bomberman.action_changed_','alignment_wrapper':'Bomberman.BombermanCaptureAlignmentV1.action_changed_',
        'ensure':'Bomberman.BombermanSprites.ensure_','live_fighter':'Bomberman.BombermanSprites.live_fighter_'}.items()}
    OWN.need(rom.word(labels['Character.on_action_changed.table']+fighter*4)==hooks['main_callback'],'Actual callback table changed')
    old_start=old_labels['Bomberman.BombermanCaptureAlignmentV1.action_changed_'];start=hooks['alignment_wrapper']
    old_end=old_labels['Bomberman.action_changed_']+8;end=hooks['main_callback']+8
    OWN.need(end-start==old_end-old_start,'Existing alignment wrapper extent changed')
    for off in range(0,end-start,4):
        a,b=old.word(old_start+off),rom.word(start+off)
        if a!=b:
            OWN.need(a>>26==b>>26 and a>>26 in (2,3),'Non-J/JAL existing alignment instruction changed')
            target_a=((old_start+off+4)&0xF0000000)|((a&0x3FFFFFF)<<2)
            target_b=((start+off+4)&0xF0000000)|((b&0x3FFFFFF)<<2)
            OWN.need(pointer_equal(target_a,target_b,old_labels,labels),'Existing alignment call target changed')
    main_id,model_id=rom.word(st),rom.word(st+0xC);main=bytes(table[main_id].extract('data'));attr=rom.word(st+0x60)
    OWN.need(0<=attr and attr+0x338<=len(main) and struct.unpack_from('>f',main,attr+0x80)[0]==72.
        and struct.unpack_from('>I',main,attr+0x334)[0]==28,'Actual push72/captor28 layout changed')
    rom_sha,sym_sha=OWN.sha(rom.data),OWN.sha((cap/'symbols.log').read_bytes())
    heap,graph=derive_resources(rom,labels,table,st,rom_sha256=rom_sha,symbols_sha256=sym_sha)
    records=[UTIL.table_record(i,e)for i,e in enumerate(table)]
    report=dict(schema=SCHEMA,passed=True,rom_sha256=rom_sha,symbols_sha256=sym_sha,fighter_id=fighter,
        character_struct=st,native_File_count=len(table),old_native_File_count=len(old_table),actual_File_aliases=definitions,
        actual_optional_File_symbol_checks=file_symbols(labels,definitions),compiled_resources=prefix['compiled_resources'],
        Main_file_id=main_id,model_file_id=model_id,Main_attribute_offset=attr,Main_sha256=OWN.sha(main),
        model_sha256=OWN.sha(bytes(table[model_id].extract('data'))),push_range_width=72.,native_motion_count=count,
        bindings=bindings,compiled_catch_event=catch,compiled_catch_event_address=event,radius_runtime_word_expected=0x41F00000,
        capture_binding=dict(original_status=171,private_action=captured_action,parameter=capture_index,descriptor=capture_descriptor),
        capture_alignment_hooks=hooks,old150_File5528_171_177_RAW_exact=True,
        all204_old_Bom_File_IDs_and_all199_payloads_exact=True,
        only_old_File_ID_move=dict(alias='EXTRA_IMPORT_FREEZE_TEXTURES',old=old_freeze,new=new_freeze,payload_dependency_metadata_exact=True),
        all_other_old_File_records_same_ID_RAW_exact=True,labelled_pointer_relocations=relocations,
        actual_generated_FGM_roles=prefix['actual_generated_FGM_roles'],native_prefix_adaptation=adaptation,
        mathematical_heap_expectation=heap,current_Main_graph=graph,source_required_core_files=284,source_Actions=58,
        native_or_AObj_heap_or_contact_or_GPU_accepted=False)
    return report,records


def read_subject(capture,*,expected_rom_sha256,expected_symbols_sha256):
    from scripts.bomberman import compile_owned_grab_step58_v1 as BUILD
    cap=OWN.chain(capture);raw=(cap/'build.json').read_bytes();build=json.loads(raw)
    final=build['final_protection']
    OWN.need(build['schema']==BUILD.SCHEMA and build['passed']is True and build['installed']is False
        and build['phase']=='complete-private-owned58'and build['steps']==[dict(step='append',exit_code=0),dict(step='assemble',exit_code=0)]
        and final['all_exact']is True and set(final['checks'])==BUILD.PROTECTION and not final['errors']
        and all(v is True for v in final['checks'].values()),'Actual complete284 compile and all protections required')
    OWN.need(set(build['helpers'])==set(BUILD.HELPERS)
        and all(OWN.sha(OWN.chain(OWN.ROOT/n).read_bytes())==h for n,h in build['helpers'].items()),'Executed compile helper context changed')
    checked=OWN.guard_matched(cap/'inputs');source=dict(checked['files'])
    OWN.need(build['source_inputs_RAW']=={n:OWN.sha(b)for n,b in source.items()}
        ==json.loads((cap/'source-inputs.json').read_bytes()),'Actual full284 source ledger differs')
    matched=(cap/'matched-export.json').read_bytes();producer=json.loads(matched)
    OWN.need(OWN.sha(matched)==build['matched_export_sha256']and producer['passed']is True
        and producer['schema']=='bomberman-private-actual58-required284-matched-export-v1'
        and producer['phase']=='complete'and producer['installed']is False
        and producer['actual58_Actions_extracted']is True and producer['model_Main_fresh_RAW_exact']is True
        and producer['historical199_fresh_RAW_exact']is True and producer['actual201_packets_fresh']is True
        and producer['required284_RAW']=={n:OWN.sha(b)for n,b in source.items()if n!=OWN.BACKUP}
        and producer['final_protection']['all_exact']is True,'Actual successful full58 matched receipt required')
    OWN.need(set(producer['helpers'])==set(BUILD.PRODUCER.HELPERS)
        and all(OWN.sha(OWN.chain(OWN.ROOT/n).read_bytes())==h for n,h in producer['helpers'].items()),
        'Captured successful matched-export helper context differs')
    parent=OWN.chain(build['parent_capture']);BUILD.parent_capture(parent,checked['parent_files'])
    OWN.need((cap/'parent-build.json').read_bytes()==(parent/'build.json').read_bytes()
        and OWN.sha((cap/'parent-build.json').read_bytes())==build['parent_build_sha256'], 'Actual parent-build provenance differs')
    for folder,key,limit in(('package','processed_package_RAW',2048),('generated-src','generated_src_RAW',12000)):
        OWN.need({n:OWN.sha(b)for n,b in OWN.SAFE.snapshot(cap/folder,limit).items()}==build[key],'Captured '+folder+' ledger differs')
    OWN.need(json.loads((cap/'processed-inputs.json').read_bytes())==build['processed_package_RAW']
        and OWN.sha(source['source-manifest.json'])==build['source_manifest_sha256'],'Independent processed/source-manifest ledger differs')
    OWN.need(all((cap/n).read_bytes()==(cap/'generated-src'/n).read_bytes()for n in BUILD.GENERATED),'Six selected generated copies differ')
    report,records=inspect_compiled(cap,parent,source)
    stored=(cap/'compiled-readback.json').read_bytes();ledger=(cap/'all-File-correspondence.json').read_bytes()
    OWN.need(stored==OWN.encode(report) and OWN.sha(stored)==build['compiled_readback_sha256']
        and OWN.sha(ledger)==build['all_File_correspondence_sha256']and json.loads(ledger)['actual_File_table']==records,
        'Independent complete284 readback/File ledger differs')
    OWN.need(report['rom_sha256']==build['rom_sha256']==expected_rom_sha256
        and report['symbols_sha256']==build['symbols_sha256']==expected_symbols_sha256,'Caller expected a different actual284 ROM/symbol pair')
    report.update(build_sha256=OWN.sha(raw),radius_runtime_word_expected=0x41F00000,
        actual_native_radius_or_new_pose_consumption_qualified=False,no_old275_or_R46_subject_projection=True)
    rom=CompiledRom(cap/'ssb64asm_extra.z64');labels=symbols(cap/'symbols.log');table=compiled_file_table(rom)
    return LowerGrabSubject(cap,cap/'ssb64asm_extra.z64',cap/'symbols.log',rom,MappingProxyType(labels),table,
        MappingProxyType(source),MappingProxyType({int(k):MappingProxyType(v)for k,v in report['bindings'].items()}),
        MappingProxyType(report['mathematical_heap_expectation']),MappingProxyType(report['current_Main_graph']),MappingProxyType(report))
