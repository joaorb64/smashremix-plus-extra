"""Compile strict private278 runtime overlay; preserve both shared build inputs."""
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
from scripts.bomberman import capture_alignment_source_v1 as OWN
from scripts.bomberman import capture_alignment_compiled_subject_v1 as SUBJECT
from scripts.bomberman import compile_lower_grab_matched_trial_v1 as UTIL

SCHEMA=SUBJECT.BUILD_SCHEMA
SHARED=UTIL.SHARED
GENERATED=UTIL.GENERATED
HELPERS=tuple(dict.fromkeys((*UTIL.HELPERS,
    'scripts/bomberman/capture_alignment_source_v1.py',
    'scripts/bomberman/capture_alignment_compiled_subject_v1.py',
    'scripts/bomberman/compile_capture_alignment_trial_v1.py',
    'scripts/bomberman/runtime/capture_wait_alignment_v1.asm')))


def file_sha(path):return OWN.sha(OWN.chain(path).read_bytes())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in('overlay','base-capture','predecessor-source','study','packets','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole outer root lease required')
    overlay,base,canonical,study,packets=map(OWN.chain,(a.overlay,a.base_capture,a.predecessor_source,a.study,a.packets))
    OWN.need(canonical==OWN.chain(ROOT/'extra_characters/Bomberman'),'Preserve actual canonical275')
    out=OWN.chain(a.output,True)
    OWN.need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh private output required')
    for protected in(overlay,base,canonical,study,packets):
        OWN.need(not(out==protected or out.is_relative_to(protected)or protected.is_relative_to(out)),'Build overlaps protected input')
    overlay_path=OWN.chain(overlay/'overlay.json');overlay_raw=overlay_path.read_bytes();o=json.loads(overlay_raw)
    OWN.need(o['schema']==OWN.SCHEMA and o['passed'] is True and o['phase']=='complete-private278-overlay'
        and o['actual_full278_RAW_exact'] is True and o['final_protection']['all_exact'],
        'Actual positive full278 overlay preparation required')
    source=OWN.chain(o['stage'])
    OWN.need(source==OWN.chain(overlay/'inputs') and OWN.chain(o['base_capture'])==base
        and OWN.chain(o['predecessor_source'])==canonical and OWN.chain(o['study'])==study and OWN.chain(o['packets'])==packets,
        'Overlay subject/context differs')
    parent,files=OWN.guard(source,base,canonical,study,packets)
    OWN.need({n:OWN.sha(b)for n,b in files.items()}==o['source_inputs_RAW'],'Actual full278 overlay map differs')
    OWN.need(all(file_sha(Path(n))==h for n,h in o['helpers'].items()),'Overlay helper context changed')
    baseline_raw=(base/'build.json').read_bytes()
    parent277=dict(parent.source_files);canonical_before=OWN.SAFE.snapshot(canonical,275)
    consumed=OWN.PARENT.SOURCE.proposal(canonical,study,packets)['consumed']
    delays={n:file_sha(ROOT/n)for n in('src/InputDelay.asm','smashremix/src/InputDelay.asm')}
    OWN.need(len(set(delays.values()))==1,'Canonical InputDelay mismatch')
    helpers={n:file_sha(ROOT/n)for n in HELPERS} # Every declared implementation must exist before output/shared writes.
    shared_before={n:OWN.chain(ROOT/n).read_bytes()if(ROOT/n).exists()else None for n in SHARED}
    original_rom_sha=file_sha(ROOT/'smashremix/roms/original.z64')
    out.mkdir(parents=True);cap=out/'capture';space=out/'workspace';cap.mkdir();space.mkdir()
    report=dict(schema=SCHEMA,passed=False,installed=False,phase='prepare-private278',base_capture=str(base),
        overlay_sha256=OWN.sha(overlay_raw),parent_build_sha256=OWN.PARENT_BUILD_SHA,
        parent_ROM_sha256=OWN.PARENT_ROM_SHA,parent_symbols_sha256=OWN.PARENT_SYMBOLS_SHA,
        source_inputs_RAW={n:OWN.sha(b)for n,b in files.items()},parent_source277_RAW={n:OWN.sha(b)for n,b in parent277.items()},
        canonical275_RAW={n:OWN.sha(b)for n,b in canonical_before.items()},helpers=helpers,steps=[],
        native_actor_alignment_heap_contact_or_GPU_accepted=False,new_captured_posture_bound=False)
    package=space/'extra_characters/Bomberman';shared_written=False
    try:
        UTIL.copy_bytes(files,package)
        OWN.need(OWN.SAFE.snapshot(package,278)==dict(files),'Private actual full278 staging differs')
        UTIL.copy_bytes(files,cap/'inputs')
        UTIL.write_new(cap/'source-inputs.json',OWN.encode(report['source_inputs_RAW']))
        UTIL.write_new(cap/'overlay.json',overlay_raw);UTIL.write_new(cap/'parent-build.json',baseline_raw)
        for name,raw in shared_before.items():
            if raw is not None:UTIL.write_new(out/'shared-backup'/Path(name).name,raw)
        UTIL.save(out/'shared-journal.json',dict(phase='both-backups-complete-before-append',
            files={n:dict(existed=b is not None,sha256=OWN.sha(b)if b is not None else None)for n,b in shared_before.items()}))
        for name in('smashremix','extra_resources','extra_imports','extra_graphics','extra_music','extra_toggles','extra_stages'):
            subprocess.run(['cmd.exe','/d','/c','mklink','/J',str(space/name),str(ROOT/name)],check=True,
                stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        started=datetime.now(timezone.utc)
        for name,argv in(
            ('append',[sys.executable,'-B',str(ROOT/'character_appender.py'),'--single_character','Bomberman']),
            ('assemble',['cmd.exe','/d','/c',str(ROOT/'patch_extra.bat')])):
            report['phase']=name;UTIL.save(cap/'build.json',report);shared_written=True
            with(cap/(name+'.stdout.log')).open('xb')as stdout,(cap/(name+'.stderr.log')).open('xb')as stderr:
                result=subprocess.run(argv,cwd=space,stdout=stdout,stderr=stderr,check=True,
                    env=dict(os.environ,PYTHONUNBUFFERED='1',PYTHONDONTWRITEBYTECODE='1'),
                    creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            report['steps'].append(dict(step=name,exit_code=result.returncode))
        report['phase']='capture-actual-current-outputs'
        for name,dest in(('ssb64asm_extra.z64','ssb64asm_extra.z64'),('logfile.log','symbols.log'),('output.log','output.log')):
            q=OWN.chain(space/name)
            OWN.need(datetime.fromtimestamp(q.stat().st_mtime,timezone.utc)>=started,'Stale private build output')
            UTIL.write_new(cap/dest,q.read_bytes())
        generated=OWN.SAFE.snapshot(space/'src',12000);UTIL.copy_bytes(generated,cap/'generated-src')
        UTIL.write_new(cap/'generated-main.asm',(space/'main.asm').read_bytes())
        for name in GENERATED:UTIL.write_new(cap/name,generated[name])
        processed=OWN.SAFE.snapshot(space/'build/extra_characters/Bomberman',2048)
        UTIL.copy_bytes(processed,cap/'package');UTIL.save(cap/'processed-inputs.json',{n:OWN.sha(b)for n,b in processed.items()})
        subject,records=SUBJECT.inspect_compiled(cap,parent,files)
        log=(cap/'output.log').read_text(errors='replace');ids=re.findall(r'^BOMBERMAN ID: (0x[0-9A-Fa-f]+)',log,re.M)
        OWN.need(len(ids)==1 and int(ids[0],16)==subject.report['fighter_id'],'Fresh scoped native fighter registration differs')
        OWN.need(generated['InputDelay.asm']==(ROOT/'src/InputDelay.asm').read_bytes(),'Generated InputDelay changed')
        UTIL.save(cap/'compiled-readback.json',dict(subject.report))
        UTIL.save(cap/'all-File-correspondence.json',dict(schema='bomberman-runtime-only-same-File-table-v1',
            old_count=len(parent.table),new_count=len(subject.table),differences=[],actual_new_table=records))
        report.update(passed=True,phase='complete-private-capture-alignment278',
            fighter_id=subject.report['fighter_id'],rom=str(subject.rom_path),rom_sha256=subject.report['rom_sha256'],
            symbols=str(subject.symbols_path),symbols_sha256=subject.report['symbols_sha256'],
            source_inputs_sha256=file_sha(cap/'source-inputs.json'),source_manifest_sha256=file_sha(cap/'inputs/source-manifest.json'),
            generated_src_RAW={n:OWN.sha(b)for n,b in generated.items()},processed_package_RAW={n:OWN.sha(b)for n,b in processed.items()},
            compiled_readback_sha256=file_sha(cap/'compiled-readback.json'),all_parent_native_File_payloads_exact=True,
            capture_alignment_hooks=dict(subject.report['capture_alignment_hooks']))
    except BaseException:
        report['exception']=traceback.format_exc();raise
    finally:
        primary,checks,errors=sys.exc_info()[1],{},[]
        for name,raw in shared_before.items():
            try:
                q=OWN.chain(ROOT/name,True);current=q.read_bytes()if q.exists()else None
                if shared_written and current is not None:UTIL.write_new(out/'shared-after-build'/Path(name).name,current)
                if current!=raw:
                    OWN.need(shared_written,'Shared input changed before our child')
                    if raw is None:q.unlink()
                    else:
                        temp=q.with_name('.capture-align-restore-'+uuid.uuid4().hex+'.tmp')
                        UTIL.write_new(temp,raw);os.replace(temp,q)
                checks['shared_restored:'+name]=(q.read_bytes()if q.exists()else None)==raw
            except Exception as e:errors.append('Shared restore '+name+': '+repr(e))
        for name,fn in(
            ('canonical275_RAW_exact',lambda:OWN.SAFE.snapshot(canonical,275)==canonical_before),
            ('actual_overlay278_RAW_exact',lambda:OWN.SAFE.snapshot(source,278)==dict(files)),
            ('private_source278_RAW_exact',lambda:not package.exists()or OWN.SAFE.snapshot(package,278)==dict(files)),
            ('overlay_receipt_RAW_exact',lambda:overlay_path.read_bytes()==overlay_raw),
            ('parent_source277_RAW_exact',lambda:OWN.SAFE.snapshot(base/'inputs',277)==parent277),
            ('parent_capture_ROM_symbols_exact',lambda:(base/'build.json').read_bytes()==baseline_raw
                and file_sha(base/'ssb64asm_extra.z64')==OWN.PARENT_ROM_SHA and file_sha(base/'symbols.log')==OWN.PARENT_SYMBOLS_SHA),
            ('original_proof_inputs_exact',lambda:all(file_sha(Path(n))==h for n,h in consumed.items())),
            ('declared_helpers_RAW_exact',lambda:{n:file_sha(ROOT/n)for n in HELPERS}==helpers),
            ('canonical_InputDelay_RAW_exact',lambda:{n:file_sha(ROOT/n)for n in delays}==delays),
            ('original_ROM_RAW_exact',lambda:file_sha(ROOT/'smashremix/roms/original.z64')==original_rom_sha)):
            try:checks[name]=bool(fn())
            except Exception as e:errors.append(name+': '+repr(e))
        report['final_protection']=dict(checks=checks,errors=errors)
        if primary is not None or errors or not all(checks.values()):report['passed']=False
        UTIL.save(cap/'build.json',report)
        UTIL.save(out/'shared-journal.json',dict(phase='restored'if all(checks.get('shared_restored:'+n,False)for n in SHARED)else'recovery-required',
            checks=checks,errors=errors,child_may_have_written=shared_written,
            hard_termination_requires_exact_two_backup_recovery=True))
        if primary is None:OWN.need(report['passed'],'Private278 compile/protection failed; retain all evidence')
    print(json.dumps(dict(passed=True,rom_sha256=report['rom_sha256'],symbols_sha256=report['symbols_sha256'],native_accepted=False)))


if __name__=='__main__':main()
