"""Scoped compile of a genuinely positive complete58/284 private export.

Both shared generated inputs are backed up before the child and restored in
finally. No public dispatch/install/native CPU run occurs in this helper.
"""
import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import traceback
import uuid

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import owned_grab_step58_contract_v1 as OWN
from scripts.bomberman import export_owned_grab_step58_v1 as PRODUCER
from scripts.bomberman import owned_grab_step58_compiled_v1 as READER
from scripts.bomberman import compile_owned_captured_source56_v1 as BASE
from scripts.bomberman import compile_lower_grab_matched_trial_v1 as UTIL

SCHEMA='bomberman-private-owned58-required284-scoped-compiled-v1'
SHARED,GENERATED=BASE.SHARED,BASE.GENERATED
PARENT_BUILD_SHA='72a1212ba8e82fe4b5a5e018b06612fcc034c80de3fe31108887dca7b50a9dbc'
HELPERS=tuple(dict.fromkeys((*BASE.HELPERS,*PRODUCER.HELPERS,
    'scripts/bomberman/compile_owned_grab_step58_v1.py',
    'scripts/bomberman/owned_grab_step58_compiled_v1.py',
    'scripts/bomberman/lower_grab_compiled_subject_v2.py')))
PROTECTION={*('shared_restored:'+n for n in SHARED),'canonical_owned280_RAW_exact',
    'matched_source_all_actual_files_RAW_exact','private_source_all_actual_files_RAW_exact',
    'matched_receipt_RAW_exact','parity_ROM_symbols_RAW_exact','declared_helpers_RAW_exact',
    'both_InputDelay_RAW_exact','locked_original_ROM_RAW_exact','parent_build_RAW_exact','parent_inputs_RAW_exact'}


def file_sha(path):return OWN.sha(OWN.chain(path).read_bytes())


def parent_capture(capture,files):
    cap=OWN.chain(capture);raw=(cap/'build.json').read_bytes();r=json.loads(raw)
    OWN.need(OWN.sha(raw)==PARENT_BUILD_SHA and r['schema']==BASE.SCHEMA and r['passed']is True
        and r['phase']=='complete-closed280-parity'and r['whole_ROM_and_symbols_RAW_exact']is True
        and r['final_protection']['all_exact']is True,'Exact actual positive current280 build required')
    expected={n:OWN.sha(b)for n,b in files.items()if n!=OWN.BACKUP}
    OWN.need({n:h for n,h in r['source_inputs_RAW'].items()if n!=OWN.BACKUP}==expected
        and {n:OWN.sha(b)for n,b in OWN.PARENT.guard(cap/'inputs')['core_files'].items()}==expected,
        'Whole actual parent280 core differs; optional backup is not a source prerequisite')
    OWN.need(file_sha(cap/'ssb64asm_extra.z64')==OWN.PARENT.QUALIFIED_ROM_SHA
        and file_sha(cap/'symbols.log')==OWN.PARENT.QUALIFIED_SYMBOLS_SHA,'Literal current922e/5771 parent differs')
    OWN.need(set(r['helpers'])==set(BASE.HELPERS)
        and all(file_sha(ROOT/n)==h for n,h in r['helpers'].items()),'Executed parent helper context changed')
    return raw,r


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in('matched-export','parent-capture','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole coordinator heavy lease required')
    matched,parent,out=OWN.chain(a.matched_export),OWN.chain(a.parent_capture),OWN.chain(a.output,True)
    canonical=OWN.chain(ROOT/'extra_characters/Bomberman')
    OWN.need(not out.exists()and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh scoped output required')
    for protected in(matched,parent,canonical):
        OWN.need(not(out==protected or out.is_relative_to(protected)or protected.is_relative_to(out)),'Output overlaps a protected input')
    export_path=matched/'export.json';export_raw=export_path.read_bytes();export=json.loads(export_raw)
    OWN.need(export['schema']=='bomberman-private-actual58-required284-matched-export-v1'
        and export['passed']is True and export['installed']is False and export['phase']=='complete'
        and export['actual58_Actions_extracted']is True and export['actual201_packets_fresh']is True
        and export['historical199_fresh_RAW_exact']is True and export['model_Main_fresh_RAW_exact']is True
        and export['final_protection']['all_exact']is True,'Actual successful complete284 export required before build writes')
    source=OWN.chain(export['stage']);OWN.need(source==OWN.chain(matched/'Bomberman'),'Actual matched stage differs')
    checked=OWN.guard_matched(source);files=dict(checked['files']);parent_files=dict(checked['parent_files'])
    OWN.need({n:OWN.sha(b)for n,b in files.items()if n!=OWN.BACKUP}==export['required284_RAW'],
        'Actual complete284 source ledger differs')
    parent_raw,parent_report=parent_capture(parent,parent_files)
    canonical_before=dict(OWN.PARENT.guard(canonical)['files'])
    OWN.need({n:b for n,b in canonical_before.items()if n!=OWN.BACKUP}=={n:b for n,b in parent_files.items()if n!=OWN.BACKUP},
        'Current canonical280 core is not the actual study parent')
    parity_raw=(parent/'ssb64asm_extra.z64').read_bytes();parity_symbols=(parent/'symbols.log').read_bytes()
    helpers={n:file_sha(ROOT/n)for n in HELPERS}
    OWN.need(set(export['helpers'])==set(PRODUCER.HELPERS)
        and all(file_sha(ROOT/n)==h for n,h in export['helpers'].items()),'Executed producer helpers changed')
    delays={n:file_sha(ROOT/n)for n in('src/InputDelay.asm','smashremix/src/InputDelay.asm')}
    OWN.need(len(set(delays.values()))==1,'Both InputDelay copies must match')
    shared_before={n:OWN.chain(ROOT/n).read_bytes()if(ROOT/n).exists()else None for n in SHARED}
    original=OWN.chain(ROOT/'smashremix/roms/original.z64');original_sha=file_sha(original)
    OWN.need(original_sha==OWN.ORIGINAL_ROM_SHA,'Locked original ROM differs')
    out.mkdir(parents=True);cap,space=out/'capture',out/'workspace';cap.mkdir();space.mkdir()
    package=space/'extra_characters/Bomberman';shared_written=False
    report=dict(schema=SCHEMA,passed=False,installed=False,phase='prepare-private-owned58',steps=[],
        matched_export=str(matched),matched_export_sha256=OWN.sha(export_raw),parent_capture=str(parent),
        parent_build_sha256=OWN.sha(parent_raw),source_inputs_RAW={n:OWN.sha(b)for n,b in files.items()},
        required_core_files=284,physical_inputs=len(files),helpers=helpers,
        native_or_GPU_or_contact_or_adoption_accepted=False)
    try:
        UTIL.copy_bytes(files,package);UTIL.copy_bytes(files,cap/'inputs');UTIL.copy_bytes(parent_files,cap/'parent-inputs')
        UTIL.write_new(cap/'source-inputs.json',OWN.encode(report['source_inputs_RAW']))
        UTIL.write_new(cap/'matched-export.json',export_raw);UTIL.write_new(cap/'parent-build.json',parent_raw)
        for n,raw in shared_before.items():
            if raw is not None:UTIL.write_new(out/'shared-backup'/Path(n).name,raw)
        UTIL.save(out/'shared-journal.json',dict(phase='both-backups-complete-before-append',files={
            n:dict(existed=b is not None,sha256=OWN.sha(b)if b is not None else None)for n,b in shared_before.items()}))
        for n in('smashremix','extra_resources','extra_imports','extra_graphics','extra_music','extra_toggles','extra_stages'):
            subprocess.run(['cmd.exe','/d','/c','mklink','/J',str(space/n),str(ROOT/n)],check=True,
                stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        started=datetime.now(timezone.utc)
        for n,argv in(('append',[sys.executable,'-B',str(ROOT/'character_appender.py'),'--single_character','Bomberman']),
            ('assemble',['cmd.exe','/d','/c',str(ROOT/'patch_extra.bat')])):
            report['phase']=n;UTIL.save(cap/'build.json',report);shared_written=True
            with(cap/(n+'.stdout.log')).open('xb')as stdout,(cap/(n+'.stderr.log')).open('xb')as stderr:
                result=subprocess.run(argv,cwd=space,stdout=stdout,stderr=stderr,check=True,
                    env=dict(os.environ,PYTHONUNBUFFERED='1',PYTHONDONTWRITEBYTECODE='1'),
                    creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            report['steps'].append(dict(step=n,exit_code=result.returncode))
        report['phase']='capture-actual284-outputs'
        for n,dest in(('ssb64asm_extra.z64','ssb64asm_extra.z64'),('logfile.log','symbols.log'),('output.log','output.log')):
            path=OWN.chain(space/n);OWN.need(datetime.fromtimestamp(path.stat().st_mtime,timezone.utc)>=started,'Stale scoped output')
            UTIL.write_new(cap/dest,path.read_bytes())
        generated=OWN.SAFE.snapshot(space/'src',12000);UTIL.copy_bytes(generated,cap/'generated-src')
        UTIL.write_new(cap/'generated-main.asm',(space/'main.asm').read_bytes())
        for n in GENERATED:UTIL.write_new(cap/n,generated[n])
        processed=OWN.SAFE.snapshot(space/'build/extra_characters/Bomberman',2048);UTIL.copy_bytes(processed,cap/'package')
        UTIL.save(cap/'processed-inputs.json',{n:OWN.sha(b)for n,b in processed.items()})
        readback,records=READER.inspect_compiled(cap,parent,files)
        ids=re.findall(r'^BOMBERMAN ID: (0x[0-9A-Fa-f]+)',(cap/'output.log').read_text(errors='replace'),re.M)
        OWN.need(len(ids)==1 and int(ids[0],16)==readback['fighter_id'],'Actual appender/ROM fighter identity differs')
        OWN.need(generated['InputDelay.asm']==(ROOT/'src/InputDelay.asm').read_bytes(),'Generated InputDelay differs')
        UTIL.write_new(cap/'compiled-readback.json',OWN.encode(readback))
        UTIL.write_new(cap/'all-File-correspondence.json',OWN.encode(dict(schema='bomberman284-old-prefix-and-terminal-Freeze-File-ledger-v1',
            actual_File_table=records,only_old_ID_move=readback['only_old_File_ID_move'])))
        report.update(passed=True,phase='complete-private-owned58',fighter_id=readback['fighter_id'],
            rom=str(cap/'ssb64asm_extra.z64'),rom_sha256=file_sha(cap/'ssb64asm_extra.z64'),
            symbols=str(cap/'symbols.log'),symbols_sha256=file_sha(cap/'symbols.log'),
            all204_old_Bom_File_IDs_and_all199_payloads_exact=True,new2_actual_bindings=readback['bindings'],
            generated_src_RAW={n:OWN.sha(b)for n,b in generated.items()},processed_package_RAW={n:OWN.sha(b)for n,b in processed.items()},
            source_manifest_sha256=OWN.sha(files['source-manifest.json']),compiled_readback_sha256=file_sha(cap/'compiled-readback.json'),
            all_File_correspondence_sha256=file_sha(cap/'all-File-correspondence.json'))
    except BaseException as error:
        if getattr(error,'static_prefix_ledgers',None):
            UTIL.write_new(cap/'static-prefix-rejection.json',OWN.encode(error.static_prefix_ledgers))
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
                        temp=path.with_name('.owned58-restore-'+uuid.uuid4().hex+'.tmp');UTIL.write_new(temp,raw);os.replace(temp,path)
                checks['shared_restored:'+n]=(path.read_bytes()if path.exists()else None)==raw
            except Exception as error:errors.append('Shared restore '+n+': '+repr(error))
        for n,fn in(
            ('canonical_owned280_RAW_exact',lambda:dict(OWN.PARENT.guard(canonical)['files'])==canonical_before),
            ('matched_source_all_actual_files_RAW_exact',lambda:OWN.SAFE.snapshot(source,285)==files),
            ('private_source_all_actual_files_RAW_exact',lambda:not package.exists()or OWN.SAFE.snapshot(package,285)==files),
            ('matched_receipt_RAW_exact',lambda:export_path.read_bytes()==export_raw),
            ('parity_ROM_symbols_RAW_exact',lambda:(parent/'ssb64asm_extra.z64').read_bytes()==parity_raw and(parent/'symbols.log').read_bytes()==parity_symbols),
            ('declared_helpers_RAW_exact',lambda:helpers=={n:file_sha(ROOT/n)for n in HELPERS}),
            ('both_InputDelay_RAW_exact',lambda:delays=={n:file_sha(ROOT/n)for n in delays}),
            ('locked_original_ROM_RAW_exact',lambda:file_sha(original)==original_sha),
            ('parent_build_RAW_exact',lambda:(parent/'build.json').read_bytes()==parent_raw),
            ('parent_inputs_RAW_exact',lambda:dict(OWN.PARENT.guard(cap/'parent-inputs')['files'])==parent_files)):
            try:checks[n]=bool(fn())
            except Exception as error:checks[n]=False;errors.append(n+': '+repr(error))
        report['final_protection']=dict(checks=checks,errors=errors,all_exact=set(checks)==PROTECTION and all(checks.values())and not errors)
        report['passed']=report['passed']and report['final_protection']['all_exact'];UTIL.save(cap/'build.json',report)
        UTIL.save(out/'shared-journal.json',dict(phase='restored'if all(checks.get('shared_restored:'+n,False)for n in SHARED)else'recovery-required',
            checks=checks,errors=errors,child_may_have_written=shared_written,hard_termination_requires_exact_two_backup_recovery=True))
        if primary is None:OWN.need(report['passed'],'Private284 compile/protection failed')
    print(json.dumps(dict(passed=True,fighter_id=report['fighter_id'],rom_sha256=report['rom_sha256'],symbols_sha256=report['symbols_sha256'],new_native_execution=False)))


if __name__=='__main__':main()
