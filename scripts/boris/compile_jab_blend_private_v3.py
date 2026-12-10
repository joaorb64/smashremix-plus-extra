"""V3 copies the appender-owned version.txt into its isolated workspace.

Root enables only after actual guard controls and explicit build review.
Appender code is copied so its __file__-relative smashremix path is LOCAL.
No source export, canonical package write or shared generated-output restore.
"""
import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.boris.captured_jab_subject_v2 import safe,sha,load,inventory,need,ManRom
from tests.blitz_mips import symbols

PRIOR_MICRO48_SHA='e30febced7bfe318080211e84d651373a253ff7cdceee817c899971199362ab3'
GUARDS_SHA='a31d6c7d19703e8ce11bad068bd8304c980fb798956a58a7cbbe177669fdc5ba' # Actual stage6 Micro52; stage5 remains historical synthetic evidence.
ROOT_FULL_BUILD_AUTHORIZED=True # Root alone enables after reviewing this successor.


def encode(v):return (json.dumps(v,indent=2)+'\n').encode()


def code_inventory(path):
    return {n:h for n,h in inventory(path).items()if '__pycache__'not in Path(n).parts and not n.endswith('.pyc')}


def copy_regular_tree(source,target,skip_cache=False):
    target.mkdir(parents=True,exist_ok=False)
    for relative in inventory(source):
        if skip_cache and ('__pycache__'in Path(relative).parts or relative.endswith('.pyc')):continue
        dest=target/relative;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(safe(source/relative),dest)


def junction(target,source,workspace):
    need(not target.exists()and target.is_relative_to(workspace),'Only a fresh workspace junction may be created')
    subprocess.run(['cmd.exe','/d','/c','mklink','/J',str(target),str(source)],check=True,
        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in('stage','guard-controls','baseline-capture','output'):ap.add_argument('--'+name,type=Path,required=True)
    ap.add_argument('--protected-rom',type=Path)
    a=ap.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root sole heavy lease required')
    need(ROOT_FULL_BUILD_AUTHORIZED is True,'DISABLED: Root full-build approval pending; actual Micro52 is separate')
    stage,baseline,out=map(safe,(a.stage,a.baseline_capture,a.output));proof=load(stage/'stage.json')
    need(sha(a.guard_controls)==GUARDS_SHA,'Actual guard control pin differs')
    controls=load(a.guard_controls)
    need(controls['passed']is True and controls['cases_count']==52
         and controls['stage_sha256']==sha(stage/'stage.json')and all(controls['protections'].values()),
         'Complete current52-case standalone guard prerequisite required')
    need(proof['protections']==dict(canonical129_unchanged=True,consumed_inputs_unchanged=True),
         'Whole protected stage prerequisite required')
    source=stage/'package';source_raw=inventory(source)
    need(proof['passed']is True and len(source_raw)==131 and source_raw==proof['private131_RAW'],
         'Exact private staged131 source required')
    canonical=ROOT/'extra_characters/Boris';canonical_raw=inventory(canonical)
    need(canonical_raw==proof['baseline129_RAW']and len(canonical_raw)==129,'Canonical original129 changed')
    need(not out.exists()and out.is_relative_to(ROOT/'artifacts/boris')
         and not out.is_relative_to(stage)and not stage.is_relative_to(out)
         and not out.is_relative_to(baseline),'Fresh disjoint private build root required')
    delays={n:sha(ROOT/n)for n in('src/InputDelay.asm','smashremix/src/InputDelay.asm')}
    need(len(set(delays.values()))==1,'InputDelay copies differ')
    protected=dict(proof['consumed_inputs_RAW'])
    for p in(Path(__file__),stage/'stage.json',a.guard_controls,baseline/'Boris-capture-authority.json',
              ROOT/'character_appender.py',ROOT/'patch_extra.bat',ROOT/'SSB.py',ROOT/'version.txt',ROOT/'smashremix_extra/constants.py'):
        protected[str(p)]=sha(p)
    if a.protected_rom:protected[str(safe(a.protected_rom))]=sha(safe(a.protected_rom))
    for n,h in delays.items():protected[str(ROOT/n)]=h
    shared={n:sha(ROOT/'smashremix/roms'/n)if(ROOT/'smashremix/roms'/n).exists()else None
        for n in('original_extra.z64','filename_overrides_extra.txt')}
    before_code={name:code_inventory(ROOT/name)for name in('smashremix_extra','smashremix_overwrite')}
    need(all(sha(p)==h for p,h in protected.items()),'Stage/helper prerequisite already differs before output')
    authority=load(baseline/'Boris-capture-authority.json')
    need(authority['passed'] is True and authority['source129_RAW']==canonical_raw
         and authority['animations82_exact'] is True and authority['Main_model_processed_exact'] is True,
         'Actual matching baseline129 capture authority required')
    baseline_native_paths=[safe(p) for p,h in proof['consumed_inputs_RAW'].items()
                           if h==proof['baseline_native_sha256']]
    need(len(baseline_native_paths)==1,'Exact stage-authenticated baseline native receipt required')
    native=load(baseline_native_paths[0])
    need(native['passed'] is True and native['source129_RAW']==canonical_raw
         and native['ROM_sha256']==authority['ROM_sha256'],
         'Matching original real-input baseline required')
    baseline_static={name:sha(baseline/'processed-Boris'/name) for name in('main.bin','character.bin')}
    rows={r['role']:r['sha256'] for r in native['actual_Main_model']}
    need(baseline_static=={'main.bin':rows['BORIS_MAIN'],'character.bin':rows['BORIS_CHARACTER']},
         'Original baseline Main/model changed since actual native qualification')
    for name,h in baseline_static.items():protected[str(baseline/'processed-Boris'/name)]=h
    out.mkdir(parents=True);space=out/'workspace';cap=out/'capture';space.mkdir();cap.mkdir()
    report=dict(schema='boris-private-runtime131-scoped-capture-v1',passed=False,installed=False,
        source_inputs_RAW=source_raw,baseline129_RAW=canonical_raw,source_stage_sha256=sha(stage/'stage.json'),
        stage=str(stage),guard_controls_sha256=GUARDS_SHA,baseline_capture=str(baseline),
        baseline_capture_authority_sha256=sha(baseline/'Boris-capture-authority.json'),
        baseline_Main_model_RAW=baseline_static,Root_full_build_authorized=ROOT_FULL_BUILD_AUTHORIZED,
        helpers_and_input_RAW=protected,shared_generated_before=shared,steps=[],
        native_or_attack_or_visual_or_public_accepted=False,sram_profile='legacy32-scoped-single-character')
    failure=None
    try:
        copy_regular_tree(source,space/'extra_characters/Boris');copy_regular_tree(source,cap/'inputs')
        for name in('character_appender.py','patch_extra.bat','SSB.py','version.txt'):shutil.copy2(ROOT/name,space/name)
        copy_regular_tree(ROOT/'smashremix_extra',space/'smashremix_extra',True)
        for name in('smashremix_overwrite','templates','extra_resources','extra_imports','extra_graphics','extra_music','extra_toggles','extra_stages'):
            junction(space/name,ROOT/name,space)
        base=space/'smashremix';base.mkdir()
        for p in(ROOT/'smashremix').iterdir():
            if p.name in('roms','.git'):continue
            if p.is_dir():junction(base/p.name,p,space)
            else:shutil.copy2(p,base/p.name)
        (base/'roms').mkdir()
        # Actual copies: even an accidental private write cannot mutate a hardlinked input.
        originals={}
        for n in('original.z64','ssb.rom','filename_overrides.txt'):
            p=safe(ROOT/'smashremix/roms'/n);originals[str(p)]=sha(p);shutil.copy2(p,base/'roms'/n)
        protected.update(originals)
        env=os.environ.copy();env.pop('PYTHONPATH',None)
        env.update(OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',MKL_NUM_THREADS='2',PYTHONDONTWRITEBYTECODE='1')
        started=datetime.now(timezone.utc)
        for name,argv in(('append',[sys.executable,'-B',str(space/'character_appender.py'),
            '--single_character','Boris','--sram-profile','legacy32']),
            ('assemble',['cmd.exe','/d','/c',str(space/'patch_extra.bat')])):
            with(cap/(name+'.stdout.log')).open('wb')as so,(cap/(name+'.stderr.log')).open('wb')as se:
                result=subprocess.run(argv,cwd=space,env=env,stdout=so,stderr=se,
                    creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            report['steps'].append(dict(name=name,argv=argv,exit_code=result.returncode))
            print(json.dumps(report['steps'][-1]),flush=True)
            need(result.returncode==0,'Scoped private build failed: '+name)
        for src,dst in(('ssb64asm_extra.z64','Boris-private.z64'),('logfile.log','symbols.log'),('output.log','output.log')):
            p=space/src;need(datetime.fromtimestamp(p.stat().st_mtime,timezone.utc)>=started,'Stale build output: '+src)
            shutil.copy2(p,cap/dst)
        copy_regular_tree(space/'build/extra_characters/Boris',cap/'processed')
        copy_regular_tree(space/'src',cap/'generated-src')
        for n in('File','Character','CharacterSelect','TagTeam','FGM','SRAM'):
            shutil.copy2(space/'src'/(n+'.asm'),cap/(n+'.asm'))
        shutil.copy2(stage/'stage.json',cap/'source-stage.json')
        shutil.copy2(a.guard_controls,cap/'guard-controls.json')
        shutil.copy2(ROOT/'src/InputDelay.asm',cap/'canonical-InputDelay.asm')
        labels=symbols(cap/'symbols.log');rom=ManRom(cap/'Boris-private.z64')
        count,rem=divmod(labels['Character.SEGMENT_SIZE_TABLE_END']-labels['Character.SEGMENT_SIZE_TABLE'],12)
        need(not rem and 0<count<256,'Actual roster extent required')
        struct_at=labels['Character.BORIS_character_struct']
        ids=[i for i in range(count)if rom.word(0x80116E10+4*i)==struct_at]
        printed=re.findall(r'^BORIS ID: (0x[0-9A-Fa-f]+)',(cap/'output.log').read_text(errors='replace'),re.M)
        need(len(ids)==len(printed)==1 and ids[0]==int(printed[0],16),'Actual Boris ID/symbol/log mapping differs')
        record_size=labels['BorisJabBlend.records_end']-labels['BorisJabBlend.records']
        need(record_size==4288,'Actual bounded private snapshot storage differs')
        report.update(passed=True,fighter_id=ids[0],roster_count=count,
            captured_rom=str(cap/'Boris-private.z64'),captured_symbols=str(cap/'symbols.log'),
            rom_sha256=sha(cap/'Boris-private.z64'),symbols_sha256=sha(cap/'symbols.log'),
            File_sha256=sha(cap/'File.asm'),processed_inputs_RAW=inventory(cap/'processed'),
            snapshot_bytes=record_size,root_package_assets_not_exported=True)
    except BaseException as e:failure=e;report.update(error=repr(e),traceback=traceback.format_exc())
    finally:
        protections=dict(canonical129_unchanged=inventory(canonical)==canonical_raw,
            private131_unchanged=inventory(source)==source_raw,
            helper_and_input_readsets_unchanged=all(sha(p)==h for p,h in protected.items()),
            appender_code_unchanged=all(code_inventory(ROOT/n)==h for n,h in before_code.items()),
            private_generated_InputDelay_matches=(space/'src/InputDelay.asm').is_file()
                and sha(space/'src/InputDelay.asm')==next(iter(delays.values())),
            shared_generated_outputs_untouched=all((sha(ROOT/'smashremix/roms'/n)if(ROOT/'smashremix/roms'/n).exists()else None)==h for n,h in shared.items()))
        report.update(protections=protections,passed=report['passed']and all(protections.values()))
        with(cap/'build.json').open('xb')as f:f.write(encode(report))
    print(json.dumps(dict(capture=str(cap),SHA=sha(cap/'build.json'),passed=report['passed'])),flush=True)
    if failure:raise failure
    need(report['passed'],'Private build/readset protection refused')


if __name__=='__main__':main()
