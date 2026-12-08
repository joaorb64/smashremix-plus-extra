"""Scoped closed280 compile and complete922e/5771 byte-parity capture.

The owned280 source guard is used directly. Historical parity files are explicit
transition inputs, not a routine export prerequisite. No native CPU runs here.
"""
import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import traceback
import uuid

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import owned_captured_source56_v1 as OWN
from scripts.bomberman import export_owned_captured_source56_v2 as PRODUCER
from scripts.bomberman import compile_lower_grab_matched_trial_v1 as UTIL
from tests.blitz_mips import CompiledRom,symbols
from tests.css_native_files import compiled_file_table

SCHEMA='bomberman-closed-owned280-scoped-compiled-parity-v1'
SHARED,GENERATED=UTIL.SHARED,UTIL.GENERATED
HELPERS=tuple(dict.fromkeys((*UTIL.HELPERS,*PRODUCER.HELPERS,
    'scripts/bomberman/compile_owned_captured_source56_v1.py',
    'scripts/bomberman/export.py')))
PROTECTION={*('shared_restored:'+n for n in SHARED),'canonical275_RAW_exact',
    'matched_source_all_actual_files_RAW_exact','private_source_all_actual_files_RAW_exact',
    'matched_receipt_RAW_exact','parity_ROM_symbols_RAW_exact','declared_helpers_RAW_exact',
    'both_InputDelay_RAW_exact','locked_original_ROM_RAW_exact'}


def file_sha(path):return OWN.sha(OWN.chain(path).read_bytes())


def inspect(capture,parity_capture,source):
    """Static actual File/descriptor readback after full ROM and symbol parity."""
    cap=OWN.chain(capture); baseline=OWN.chain(parity_capture)
    rom_raw=(cap/'ssb64asm_extra.z64').read_bytes();syms_raw=(cap/'symbols.log').read_bytes()
    old_raw=(baseline/'ssb64asm_extra.z64').read_bytes();old_syms=(baseline/'symbols.log').read_bytes()
    OWN.need(OWN.sha(old_raw)==OWN.QUALIFIED_ROM_SHA and OWN.sha(old_syms)==OWN.QUALIFIED_SYMBOLS_SHA,
        'Literal qualified922e/5771 parity reference required')
    OWN.need(rom_raw==old_raw and syms_raw==old_syms,'Whole actual scoped ROM/symbol bytes differ from qualified subject')
    rom,old_rom=CompiledRom(cap/'ssb64asm_extra.z64'),CompiledRom(baseline/'ssb64asm_extra.z64')
    labels=symbols(cap/'symbols.log');table,old_table=compiled_file_table(rom),compiled_file_table(old_rom)
    OWN.need(len(table)==len(old_table),'Actual native File table extent changed')
    records=[]
    for i,(entry,old)in enumerate(zip(table,old_table)):
        OWN.need((entry.data,entry.idx,entry.tbl,entry.res)==(old.data,old.idx,old.tbl,old.res),
            'Actual native File/dependency/relocation record differs: '+str(i))
        records.append(UTIL.table_record(i,entry))
    OWN.need(all((cap/n).read_bytes()==(cap/'generated-src'/n).read_bytes()for n in GENERATED),
        'All six selected generated copies must equal actual generated tree')
    definitions=UTIL.aliases(cap/'File.asm');resources=[]
    processed=OWN.SAFE.snapshot(cap/'package',2048)
    for alias,fid in definitions.items():
        short=alias.removeprefix('BOMBERMAN_')
        path=('animations/'+short.removeprefix('ANIM_')+'.bin'if short.startswith('ANIM_')else
            {'MAIN':'main.bin','CHARACTER':'character.bin','SHIELD_POSE':'shield_pose.bin',
             'FILE_BOMB':'bomb.bin','FILE_SPRITES':'sprites.bin'}[short])
        OWN.need(0<=fid<len(table)and path in processed,'Actual generated own File alias/domain differs: '+alias)
        data=bytes(table[fid].extract('data'))
        OWN.need(data==processed[path],'Compiled resource differs from actual processed package: '+path)
        if path.startswith('animations/'):
            OWN.need(data==source[path],'Processed motion differs from actual fresh owned source: '+path)
        resources.append(dict(alias=alias,file_id=fid,path=path,bytes=len(data),sha256=OWN.sha(data)))
    OWN.need(len([r for r in resources if r['path'].startswith('animations/')])==199,
        'Actual compiled199 animation aliases required')
    st=labels['Character.BOMBERMAN_character_struct'];fighter=rom.fighter_id(st)
    main_id,model_id=rom.word(st),rom.word(st+0xC)
    main,model=bytes(table[main_id].extract('data')),bytes(table[model_id].extract('data'))
    OWN.need(main==processed['main.bin']and model==processed['character.bin'],
        'Actual processed Main/model pair differs; sourceRAW and HUD-processed roles remain distinct')
    attr=rom.word(st+0x60)
    OWN.need(0<=attr and attr+0x338<=len(main),'Compiled Main attribute extent invalid')
    push=struct.unpack_from('>f',main,attr+0x80)[0]
    OWN.need(push==72. and struct.unpack_from('>I',main,attr+0x334)[0]==28,
        'Actual push72/captor anchor28 contract differs')
    motion,count=rom.word(st+0x64),rom.word(st+0x6C)
    profile=json.loads(source[OWN.PROFILE])
    OWN.need(rom.block(motion+150*12,12).hex()==profile['old150_RAW']
        and rom.block(0x80128DD8+171*20,20).hex()==profile['old171_shared_status_RAW']
        and rom.block(0x80128DD8+177*20,20).hex()==profile['old177_shared_status_RAW'],
        'Original shared150/171/177 native records changed')
    replace_pointer=rom.word(labels['Character.action_replace_map.table']+fighter*4)
    original_status,private_action,end=struct.unpack('>HHI',rom.block(replace_pointer,8))
    OWN.need(original_status==171 and end==0xFFFFFFFF and private_action>=0xDC,
        'Actual character-owned171 replacement map differs')
    actions=labels['Character.BOMBERMAN_action_array']
    status=struct.unpack('>5I',rom.block(actions+(private_action-0xDC)*20,20));index=status[0]>>22
    OWN.need(index<count and status==(index<<22,0,0,0x8014A6B4,0x8014A72C),
        'Actual private captured action/callbacks differ')
    descriptor=struct.unpack('>3I',rom.block(motion+index*12,12))
    capture_id=definitions['BOMBERMAN_ANIM_ZZ_CAPTURE_TORSO_TUCK_V1']
    OWN.need(descriptor==(capture_id,440,0x80000001)
        and bytes(table[capture_id].extract('data'))==source[OWN.PACKET],
        'Actual selected finite capture File/flags/event offset differs')
    lower=[]
    for action,slot in ((0xA6,'GRAB_LOWER_REACH_STUDY_V1'),(0xA7,'GRAB_PULL_LOWER_REACH_STUDY_V1')):
        parameter=rom.word(0x80128DD8+action*20)>>22
        descriptor_lower=struct.unpack('>3I',rom.block(motion+parameter*12,12))
        OWN.need(descriptor_lower[0]==definitions['BOMBERMAN_ANIM_'+slot]
            and descriptor_lower[2]==0x10000001,'Actual lower Grab/Pull parameter binding differs')
        lower.append(dict(action=action,parameter=parameter,descriptor=list(descriptor_lower)))
    return dict(schema='bomberman-closed280-whole-ROM-static-readback-v1',passed=True,
        ROM_sha256=OWN.sha(rom_raw),symbols_sha256=OWN.sha(syms_raw),whole_ROM_and_symbols_RAW_exact=True,
        fighter_id=fighter,character_struct=st,native_File_count=len(table),actual_File_aliases=definitions,
        compiled_resources=resources,actual_generated_FGM_roles=UTIL.audio_aliases(cap/'package/main.asm'),
        Main_file_id=main_id,model_file_id=model_id,Main_attribute_offset=attr,push_range_width=push,
        processed_Main_sha256=OWN.sha(main),processed_model_sha256=OWN.sha(model),
        raw_source_Main_sha256=OWN.sha(source['main.bin']),raw_source_model_sha256=OWN.sha(source['character.bin']),
        native_motion_count=count,old150_shared171_177_RAW_exact=True,
        capture_binding=dict(original_status=171,private_action=private_action,parameter=index,
            descriptor=list(descriptor),packet_sha256=OWN.PACKET_SHA),lower_bindings=lower,
        native_CPU_or_GPU_or_gameplay_reexecuted=False),records


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('matched-export','parity-capture','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole outer root lease required')
    matched,parity=OWN.chain(a.matched_export),OWN.chain(a.parity_capture)
    canonical=OWN.chain(ROOT/'extra_characters/Bomberman');out=OWN.chain(a.output,True)
    OWN.need(not out.exists()and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh own scoped output required')
    for protected in(matched,parity,canonical):
        OWN.need(not(out==protected or out.is_relative_to(protected)or protected.is_relative_to(out)),'Build overlaps a protected input')
    export_path=matched/'export.json';export_raw=export_path.read_bytes();export=json.loads(export_raw)
    OWN.need(export['schema']=='bomberman-closed-owned56-required280-export-v2'
        and export['passed']is True and export['installed']is False and export['phase']=='complete'
        and export['required280_RAW_exact']is True and export['actual199_packets_fresh_RAW_exact']is True
        and export['protected198_packets_and_model_Main_fresh_RAW_exact']is True
        and export['final_protection']['all_exact']is True,'Actual positive closed280 full export V2 required')
    source=OWN.chain(export['stage']);OWN.need(source==OWN.chain(matched/'Bomberman'),'Actual selected matched stage differs')
    checked=OWN.guard(source);files=dict(checked['files'])
    OWN.need({n:OWN.sha(b)for n,b in checked['core_files'].items()}==export['source_required280_RAW'],
        'Actual full required280 export ledger differs')
    OWN.need(set(export['helpers'])==set(PRODUCER.HELPERS)
        and all(file_sha(ROOT/n)==h for n,h in export['helpers'].items()),'Executed producer helpers changed')
    selection=export.get('public_producer_selection')
    if selection is not None:
        OWN.need(selection['producer']==PRODUCER.__name__
            and selection['producer_sha256']==file_sha(PRODUCER.__file__)
            and selection['public_dispatch_sha256']==file_sha(ROOT/'scripts/bomberman/export.py')
            and selection['required_core_files']==280 and selection['physical_source_files']==len(files)
            and selection['actual_child_exit_code']==0,'Actual public producer selection changed')
    parity_raw=(parity/'ssb64asm_extra.z64').read_bytes();parity_syms=(parity/'symbols.log').read_bytes()
    OWN.need(OWN.sha(parity_raw)==OWN.QUALIFIED_ROM_SHA and OWN.sha(parity_syms)==OWN.QUALIFIED_SYMBOLS_SHA,
        'Actual922e/5771 parity files required')
    canonical_before=OWN.SAFE.snapshot(canonical,275);OWN.need(len(canonical_before)==275,'Protect actual current canonical275')
    delays={n:file_sha(ROOT/n)for n in('src/InputDelay.asm','smashremix/src/InputDelay.asm')}
    OWN.need(len(set(delays.values()))==1,'Both canonical InputDelay copies must match')
    helpers={n:file_sha(ROOT/n)for n in HELPERS}
    shared_before={n:OWN.chain(ROOT/n).read_bytes()if(ROOT/n).exists()else None for n in SHARED}
    original_rom=OWN.chain(ROOT/'smashremix/roms/original.z64');original_sha=file_sha(original_rom)
    OWN.need(original_sha==OWN.ORIGINAL_ROM_SHA,'Exact locked original ROM required')
    out.mkdir(parents=True);cap,space=out/'capture',out/'workspace';cap.mkdir();space.mkdir()
    report=dict(schema=SCHEMA,passed=False,installed=False,phase='prepare-actual-owned280',steps=[],
        matched_export=str(matched),matched_export_sha256=OWN.sha(export_raw),parity_capture=str(parity),
        parity_ROM_sha256=OWN.QUALIFIED_ROM_SHA,parity_symbols_sha256=OWN.QUALIFIED_SYMBOLS_SHA,
        source_inputs_RAW={n:OWN.sha(b)for n,b in files.items()},required_core_files=280,
        physical_inputs=len(files),canonical275_RAW={n:OWN.sha(b)for n,b in canonical_before.items()},helpers=helpers,
        public_producer_selection=selection,
        public_dispatch_or_canonical_adoption_or_new_native_acceptance=False)
    package=space/'extra_characters/Bomberman';shared_written=False
    try:
        UTIL.copy_bytes(files,package);UTIL.copy_bytes(files,cap/'inputs')
        UTIL.write_new(cap/'source-inputs.json',OWN.encode(report['source_inputs_RAW']))
        UTIL.write_new(cap/'matched-export.json',export_raw)
        for n,raw in shared_before.items():
            if raw is not None:UTIL.write_new(out/'shared-backup'/Path(n).name,raw)
        UTIL.save(out/'shared-journal.json',dict(phase='both-backups-complete-before-append',
            files={n:dict(existed=b is not None,sha256=OWN.sha(b)if b is not None else None)for n,b in shared_before.items()}))
        for n in('smashremix','extra_resources','extra_imports','extra_graphics','extra_music','extra_toggles','extra_stages'):
            subprocess.run(['cmd.exe','/d','/c','mklink','/J',str(space/n),str(ROOT/n)],check=True,
                stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        started=datetime.now(timezone.utc)
        for n,argv in(
            ('append',[sys.executable,'-B',str(ROOT/'character_appender.py'),'--single_character','Bomberman']),
            ('assemble',['cmd.exe','/d','/c',str(ROOT/'patch_extra.bat')])):
            report['phase']=n;UTIL.save(cap/'build.json',report);shared_written=True
            with(cap/(n+'.stdout.log')).open('xb')as stdout,(cap/(n+'.stderr.log')).open('xb')as stderr:
                result=subprocess.run(argv,cwd=space,stdout=stdout,stderr=stderr,check=True,
                    env=dict(os.environ,PYTHONUNBUFFERED='1',PYTHONDONTWRITEBYTECODE='1'),
                    creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            report['steps'].append(dict(step=n,exit_code=result.returncode))
        report['phase']='capture-actual-owned280-outputs'
        for n,dest in(('ssb64asm_extra.z64','ssb64asm_extra.z64'),('logfile.log','symbols.log'),('output.log','output.log')):
            path=OWN.chain(space/n)
            OWN.need(datetime.fromtimestamp(path.stat().st_mtime,timezone.utc)>=started,'Stale scoped build output')
            UTIL.write_new(cap/dest,path.read_bytes())
        generated=OWN.SAFE.snapshot(space/'src',12000);UTIL.copy_bytes(generated,cap/'generated-src')
        UTIL.write_new(cap/'generated-main.asm',(space/'main.asm').read_bytes())
        for n in GENERATED:UTIL.write_new(cap/n,generated[n])
        processed=OWN.SAFE.snapshot(space/'build/extra_characters/Bomberman',2048)
        UTIL.copy_bytes(processed,cap/'package')
        UTIL.save(cap/'processed-inputs.json',{n:OWN.sha(b)for n,b in processed.items()})
        readback,records=inspect(cap,parity,files)
        ids=re.findall(r'^BOMBERMAN ID: (0x[0-9A-Fa-f]+)',(cap/'output.log').read_text(errors='replace'),re.M)
        OWN.need(len(ids)==1 and int(ids[0],16)==readback['fighter_id'],'Actual appender/ROM fighter identity differs')
        OWN.need(generated['InputDelay.asm']==(ROOT/'src/InputDelay.asm').read_bytes(),'Generated InputDelay differs')
        UTIL.save(cap/'compiled-readback.json',readback)
        UTIL.save(cap/'all-File-parity.json',dict(schema='bomberman-closed280-all-native-File-byte-parity-v1',
            table_count=len(records),all_records_same_ID_RAW_exact=True,actual_File_table=records))
        report.update(passed=True,phase='complete-closed280-parity',fighter_id=readback['fighter_id'],
            rom=str(cap/'ssb64asm_extra.z64'),rom_sha256=file_sha(cap/'ssb64asm_extra.z64'),
            symbols=str(cap/'symbols.log'),symbols_sha256=file_sha(cap/'symbols.log'),
            whole_ROM_and_symbols_RAW_exact=True,all_native_File_records_same_ID_RAW_exact=True,
            generated_src_RAW={n:OWN.sha(b)for n,b in generated.items()},
            processed_package_RAW={n:OWN.sha(b)for n,b in processed.items()},
            source_manifest_sha256=OWN.sha(files['source-manifest.json']),
            compiled_readback_sha256=file_sha(cap/'compiled-readback.json'),
            all_File_parity_sha256=file_sha(cap/'all-File-parity.json'))
    except BaseException:
        report['exception']=traceback.format_exc();raise
    finally:
        primary=sys.exc_info()[1];checks={};errors=[]
        for n,raw in shared_before.items():
            try:
                path=OWN.chain(ROOT/n,True);current=path.read_bytes()if path.exists()else None
                if shared_written and current is not None:UTIL.write_new(out/'shared-after-build'/Path(n).name,current)
                if current!=raw:
                    OWN.need(shared_written,'Shared input changed before our child')
                    if raw is None:path.unlink()
                    else:
                        temporary=path.with_name('.owned280-restore-'+uuid.uuid4().hex+'.tmp')
                        UTIL.write_new(temporary,raw);os.replace(temporary,path)
                checks['shared_restored:'+n]=(path.read_bytes()if path.exists()else None)==raw
            except Exception as error:errors.append('Shared restore '+n+': '+repr(error))
        for n,check in(
            ('canonical275_RAW_exact',lambda:OWN.SAFE.snapshot(canonical,275)==canonical_before),
            ('matched_source_all_actual_files_RAW_exact',lambda:OWN.source_files(source)==files),
            ('private_source_all_actual_files_RAW_exact',lambda:not package.exists()or OWN.SAFE.snapshot(package,281)==files),
            ('matched_receipt_RAW_exact',lambda:export_path.read_bytes()==export_raw),
            ('parity_ROM_symbols_RAW_exact',lambda:(parity/'ssb64asm_extra.z64').read_bytes()==parity_raw and(parity/'symbols.log').read_bytes()==parity_syms),
            ('declared_helpers_RAW_exact',lambda:helpers=={n:file_sha(ROOT/n)for n in HELPERS}),
            ('both_InputDelay_RAW_exact',lambda:delays=={n:file_sha(ROOT/n)for n in delays}),
            ('locked_original_ROM_RAW_exact',lambda:file_sha(original_rom)==original_sha)):
            try:checks[n]=bool(check())
            except Exception as error:checks[n]=False;errors.append(n+': '+repr(error))
        report['final_protection']=dict(checks=checks,errors=errors,all_exact=set(checks)==PROTECTION and all(checks.values())and not errors)
        report['passed']=report['passed']and report['final_protection']['all_exact']
        UTIL.save(cap/'build.json',report)
        UTIL.save(out/'shared-journal.json',dict(phase='restored'if all(checks.get('shared_restored:'+n,False)for n in SHARED)else'recovery-required',
            checks=checks,errors=errors,child_may_have_written=shared_written,
            hard_termination_requires_exact_two_backup_recovery=True))
        if primary is None:OWN.need(report['passed'],'Closed280 scoped compile/protection failed')
    print(json.dumps(dict(passed=True,fighter_id=report['fighter_id'],whole_ROM_and_symbols_RAW_exact=True,
        rom_sha256=report['rom_sha256'],symbols_sha256=report['symbols_sha256'],new_native_execution=False)))


if __name__=='__main__':main()
