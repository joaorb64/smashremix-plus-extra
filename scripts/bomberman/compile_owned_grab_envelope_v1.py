"""Compile the distinct current-owned280-parent R46 research subject only.

No public export/install and no native execution. The sole compiled payload
change must be the literal catch-radius halfword, plus optional header CRC.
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
from scripts.bomberman import owned_grab_envelope_trial_v1 as TRIAL
from scripts.bomberman import compile_owned_captured_source56_v1 as BASE
from scripts.bomberman import compile_lower_grab_matched_trial_v1 as UTIL
from scripts.bomberman.lower_grab_compiled_subject_v2 import catch_script,derive_resources
from tests.blitz_mips import CompiledRom,symbols
from tests.css_native_files import compiled_file_table

SCHEMA='bomberman-private-owned280-R46-compiled-v1'
SHARED,GENERATED=BASE.SHARED,BASE.GENERATED
HELPERS=tuple(dict.fromkeys((*BASE.HELPERS,
    'scripts/bomberman/owned_grab_envelope_trial_v1.py',
    'scripts/bomberman/compile_owned_grab_envelope_v1.py',
    'scripts/bomberman/lower_grab_compiled_subject_v2.py')))
PROTECTION={*('shared_restored:'+n for n in SHARED),'canonical_owned280_RAW_exact',
    'prepared_trial_all_actual_files_RAW_exact','private_source_all_actual_files_RAW_exact',
    'trial_preparation_receipt_RAW_exact','parity_ROM_symbols_RAW_exact','declared_helpers_RAW_exact',
    'both_InputDelay_RAW_exact','locked_original_ROM_RAW_exact','prepared_parent_owned280_RAW_exact',
    'parent_compiled_build_RAW_exact'}


def file_sha(path):return OWN.sha(OWN.chain(path).read_bytes())


def inspect(capture,parity_capture,source):
    cap,baseline=OWN.chain(capture),OWN.chain(parity_capture)
    old,rom=CompiledRom(baseline/'ssb64asm_extra.z64'),CompiledRom(cap/'ssb64asm_extra.z64')
    old_labels,labels=symbols(baseline/'symbols.log'),symbols(cap/'symbols.log')
    OWN.need(OWN.sha(old.data)==OWN.QUALIFIED_ROM_SHA and file_sha(baseline/'symbols.log')==OWN.QUALIFIED_SYMBOLS_SHA,
        'Literal current-owned280 R30 parent ROM/symbols required')
    OWN.need((cap/'symbols.log').read_bytes()==(baseline/'symbols.log').read_bytes(),
        'Radius-only research changed symbols')
    event=old_labels[TRIAL.EVENT];field=event+0x18
    old_script=old.block(event,52)
    original=catch_script(old_script,struct.unpack_from('>I',old_script,12)[0])
    new_script=old_script[:0x18]+struct.pack('>H',TRIAL.RADIUS*2)+old_script[0x1A:]
    OWN.need(labels[TRIAL.EVENT]==event and rom.block(event,52)==new_script,
        'Actual selected catch script differs beyond the one declared R30-to46 halfword')
    OWN.need(old.block(field,2)==b'\x00\x3c'and rom.block(field,2)==b'\x00\x5c','Actual event halfword is not60-to92')
    OWN.need(len(old.data)==len(rom.data),'Radius-only research changed ROM size')
    differences=[i for i,(a,b)in enumerate(zip(old.data,rom.data))if a!=b]
    offset=old.offset(field)
    OWN.need(set(differences)-set(range(0x10,0x18))=={offset+1},
        'ROM payload delta must be exactly the radius low byte, plus optional header CRC')
    table,old_table=compiled_file_table(rom),compiled_file_table(old)
    OWN.need(len(table)==len(old_table),'Native File count changed')
    for i,(a,b)in enumerate(zip(table,old_table)):
        OWN.need((a.data,a.idx,a.tbl,a.res)==(b.data,b.idx,b.tbl,b.res),'Native File changed: '+str(i))
    records=[UTIL.table_record(i,e)for i,e in enumerate(table)]
    definitions=UTIL.aliases(cap/'File.asm');processed=OWN.SAFE.snapshot(cap/'package',2048)
    old_processed=OWN.SAFE.snapshot(baseline/'package',2048)
    for n in ('main.bin','character.bin',*[x for x in source if x.startswith('animations/')]):
        OWN.need(processed[n]==old_processed[n],
            'Processed model/Main/199-packet payload changed: '+n)
    st=labels['Character.BOMBERMAN_character_struct'];fighter=rom.fighter_id(st)
    motion,count=rom.word(st+0x64),rom.word(st+0x6C);main_id,model_id=rom.word(st),rom.word(st+0xC)
    main,model=bytes(table[main_id].extract('data')),bytes(table[model_id].extract('data'));attr=rom.word(st+0x60)
    OWN.need(main==processed['main.bin']and model==processed['character.bin']and attr+0x338<=len(main),
        'Actual compiled versus processed Main/model pair differs')
    push=struct.unpack_from('>f',main,attr+0x80)[0];OWN.need(push==72.,'Push width72 changed')
    bindings={}
    for action,slot in ((166,'GRAB_LOWER_REACH_STUDY_V1'),(167,'GRAB_PULL_LOWER_REACH_STUDY_V1')):
        index=rom.word(0x80128DD8+action*20)>>22;descriptor=struct.unpack('>3I',rom.block(motion+index*12,12))
        fid=definitions['BOMBERMAN_ANIM_'+slot]
        OWN.need(descriptor[0]==fid and descriptor[2]==0x10000001
            and bytes(table[fid].extract('data'))==source['animations/'+slot+'.bin'],'Actual selected Grab/Pull stream changed')
        bindings[action]=dict(action=action,parameter=index,file_id=fid,flags=descriptor[2],move=descriptor[1],slot=slot)
    rom_sha=OWN.sha(rom.data);sym_sha=file_sha(cap/'symbols.log')
    heap,graph=derive_resources(rom,labels,table,st,rom_sha256=rom_sha,symbols_sha256=sym_sha)
    return dict(schema='bomberman-private-owned280-R46-static-readback-v1',passed=True,
        rom_sha256=rom_sha,symbols_sha256=sym_sha,fighter_id=fighter,character_struct=st,
        native_File_count=len(table),actual_File_aliases=definitions,
        Main_file_id=main_id,model_file_id=model_id,Main_attribute_offset=attr,push_range_width=push,
        Main_sha256=OWN.sha(main),model_sha256=OWN.sha(model),native_motion_count=count,
        actual_generated_FGM_roles=UTIL.audio_aliases(cap/'package/main.asm'),bindings=bindings,
        compiled_catch_event=dict(event_address=event,radius_halfword_address=field,
            radius_halfword=92,gameplay_radius=46,cosmetic_source_glove_radius=30,
            local_center=[3,2,1],search_window=dict(start=8,end_exclusive=11),
            original_R30_script=original,new_script_RAW=new_script.hex()),
        ROM_difference_offsets=differences,ROM_payload_delta_is_radius_only=True,
        all_native_Files_same_ID_RAW_exact=True,all199_model_Main_source_unchanged=True,
        mathematical_heap_expectation=heap,current_Main_graph=graph,
        native_or_visual_or_gameplay_or_install_accepted=False),records


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('trial','parent-capture','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole root lease required')
    trial,parity,out=OWN.chain(a.trial),OWN.chain(a.parent_capture),OWN.chain(a.output,True)
    canonical=OWN.chain(ROOT/'extra_characters/Bomberman')
    OWN.need(not out.exists()and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh own scoped output required')
    for protected in(trial,parity,canonical):
        OWN.need(not(out==protected or out.is_relative_to(protected)or protected.is_relative_to(out)),'Build overlaps protected input')
    export_path=trial/'prepare.json';export_raw=export_path.read_bytes();export=json.loads(export_raw)
    OWN.need(export['schema']=='bomberman-private-owned280-R46-source-preparation-v1'
        and export['passed']is True and export['phase']=='complete-private-source'
        and export['final_protection']['all_exact']is True,'Actual complete private R46 source preparation required')
    source=OWN.chain(export['stage']);OWN.need(source==OWN.chain(trial/'Bomberman'),'Actual private source differs')
    checked=TRIAL.guard(source,trial/'parent-owned280');files=dict(checked['files']);parent_files=checked['parent_files']
    OWN.need(export['actual_trial_RAW']=={n:OWN.sha(b)for n,b in files.items()},'Actual private source ledger changed')
    parent_build_raw,parent_build=TRIAL.parent_capture(parity,parent_files)
    OWN.need(OWN.chain(export['parent_capture'])==parity,'Actual explicit parent capture differs')
    canonical_before=OWN.source_files(canonical);OWN.guard(canonical)
    OWN.need(canonical_before==parent_files,'Current owned280 differs from the sealed actual study parent')
    parity_raw=(parity/'ssb64asm_extra.z64').read_bytes();parity_syms=(parity/'symbols.log').read_bytes()
    helpers={n:file_sha(ROOT/n)for n in HELPERS}
    OWN.need(all(file_sha(ROOT/n)==h for n,h in export['helpers'].items()),'Executed preparation helpers changed')
    delays={n:file_sha(ROOT/n)for n in ('src/InputDelay.asm','smashremix/src/InputDelay.asm')}
    OWN.need(len(set(delays.values()))==1,'Both InputDelay copies must match')
    shared_before={n:OWN.chain(ROOT/n).read_bytes()if(ROOT/n).exists()else None for n in SHARED}
    original_rom=OWN.chain(ROOT/'smashremix/roms/original.z64');original_sha=file_sha(original_rom)
    OWN.need(original_sha==OWN.ORIGINAL_ROM_SHA,'Locked original ROM changed')
    out.mkdir(parents=True);cap,space=out/'capture',out/'workspace';cap.mkdir();space.mkdir()
    report=dict(schema=SCHEMA,passed=False,installed=False,phase='prepare-private-owned46',steps=[],
        prepared_trial=str(trial),trial_prepare_sha256=OWN.sha(export_raw),parent_capture=str(parity),
        parent_build_sha256=OWN.sha(parent_build_raw),source_inputs_RAW={n:OWN.sha(b)for n,b in files.items()},
        required_core_files=281,physical_inputs=len(files),canonical_owned280_RAW={n:OWN.sha(b)for n,b in canonical_before.items()},
        helpers=helpers,native_or_visual_or_gameplay_or_install_accepted=False)
    package=space/'extra_characters/Bomberman';shared_written=False
    try:
        UTIL.copy_bytes(files,package);UTIL.copy_bytes(files,cap/'inputs');UTIL.copy_bytes(parent_files,cap/'parent-inputs')
        UTIL.write_new(cap/'source-inputs.json',OWN.encode(report['source_inputs_RAW']))
        UTIL.write_new(cap/'trial-prepare.json',export_raw);UTIL.write_new(cap/'parent-build.json',parent_build_raw)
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
        report['phase']='capture-actual-private-owned46-outputs'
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
        UTIL.save(cap/'all-File-parity.json',dict(schema='bomberman-owned46-all-native-File-byte-parity-v1',
            table_count=len(records),all_records_same_ID_RAW_exact=True,actual_File_table=records))
        report.update(passed=True,phase='complete-private-owned46',fighter_id=readback['fighter_id'],
            rom=str(cap/'ssb64asm_extra.z64'),rom_sha256=file_sha(cap/'ssb64asm_extra.z64'),
            symbols=str(cap/'symbols.log'),symbols_sha256=file_sha(cap/'symbols.log'),
            ROM_payload_delta_is_radius_only=True,symbols_RAW_exact=True,all_native_File_records_same_ID_RAW_exact=True,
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
                        temporary=path.with_name('.owned46-restore-'+uuid.uuid4().hex+'.tmp')
                        UTIL.write_new(temporary,raw);os.replace(temporary,path)
                checks['shared_restored:'+n]=(path.read_bytes()if path.exists()else None)==raw
            except Exception as error:errors.append('Shared restore '+n+': '+repr(error))
        for n,check in(
            ('canonical_owned280_RAW_exact',lambda:OWN.source_files(canonical)==canonical_before),
            ('prepared_trial_all_actual_files_RAW_exact',lambda:OWN.SAFE.snapshot(source,282)==files),
            ('private_source_all_actual_files_RAW_exact',lambda:not package.exists()or OWN.SAFE.snapshot(package,282)==files),
            ('trial_preparation_receipt_RAW_exact',lambda:export_path.read_bytes()==export_raw),
            ('parity_ROM_symbols_RAW_exact',lambda:(parity/'ssb64asm_extra.z64').read_bytes()==parity_raw and(parity/'symbols.log').read_bytes()==parity_syms),
            ('declared_helpers_RAW_exact',lambda:helpers=={n:file_sha(ROOT/n)for n in HELPERS}),
            ('both_InputDelay_RAW_exact',lambda:delays=={n:file_sha(ROOT/n)for n in delays}),
            ('prepared_parent_owned280_RAW_exact',lambda:OWN.source_files(trial/'parent-owned280')==parent_files and OWN.source_files(cap/'parent-inputs')==parent_files),
            ('parent_compiled_build_RAW_exact',lambda:(parity/'build.json').read_bytes()==parent_build_raw),
            ('locked_original_ROM_RAW_exact',lambda:file_sha(original_rom)==original_sha)):
            try:checks[n]=bool(check())
            except Exception as error:checks[n]=False;errors.append(n+': '+repr(error))
        report['final_protection']=dict(checks=checks,errors=errors,all_exact=set(checks)==PROTECTION and all(checks.values())and not errors)
        report['passed']=report['passed']and report['final_protection']['all_exact']
        UTIL.save(cap/'build.json',report)
        UTIL.save(out/'shared-journal.json',dict(phase='restored'if all(checks.get('shared_restored:'+n,False)for n in SHARED)else'recovery-required',
            checks=checks,errors=errors,child_may_have_written=shared_written,
            hard_termination_requires_exact_two_backup_recovery=True))
        if primary is None:OWN.need(report['passed'],'Private owned46 scoped compile/protection failed')
    print(json.dumps(dict(passed=True,fighter_id=report['fighter_id'],ROM_payload_delta_is_radius_only=True,symbols_RAW_exact=True,
        rom_sha256=report['rom_sha256'],symbols_sha256=report['symbols_sha256'],new_native_execution=False)))


if __name__=='__main__':main()
