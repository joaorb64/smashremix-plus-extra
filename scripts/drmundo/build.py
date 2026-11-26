"""Export/compile DrMundo signatures; invoke through heavy_resource.py."""
from __future__ import annotations

import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))


def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--skip-export',action='store_true')
    args=parser.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise RuntimeError('Run through scripts/heavy_resource.py so shared outputs are serialized')
    if digest(ROOT/'src/InputDelay.asm')!=digest(ROOT/'smashremix/src/InputDelay.asm'):
        raise RuntimeError('InputDelay differs from canonical source')
    started=datetime.now(timezone.utc)
    folder=ROOT/'artifacts/drmundo/builds'/started.strftime('%Y%m%d-%H%M%S-%f')
    folder.mkdir(parents=True)
    env=dict(os.environ,PYTHONUNBUFFERED='1')
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    steps=[]
    if not args.skip_export: steps.append(('export',[sys.executable,str(ROOT/'scripts/drmundo_pipeline.py')]))
    steps.extend((('unit',[sys.executable,'-m','unittest','discover','-s','tests','-p','test_drmundo*.py']),
                  ('append',[sys.executable,str(ROOT/'character_appender.py'),'--single_character','DrMundo']),
                  ('assemble',['cmd.exe','/d','/c',str(ROOT/'patch_extra.bat')])))
    for name,command in steps:
        with (folder/f'{name}.stdout.log').open('w') as out,(folder/f'{name}.stderr.log').open('w') as err:
            result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,env=env,
                                  timeout=900,creationflags=flags)
        if result.returncode: raise RuntimeError(f'{name} failed; see {folder}')
    rom=ROOT/'ssb64asm_extra.z64';log=ROOT/'output.log';symbols=ROOT/'logfile.log'
    for output in (rom,log,symbols):
        if datetime.fromtimestamp(output.stat().st_mtime,timezone.utc)<started:
            raise RuntimeError(f'Build output not fresh: {output}')
    text=log.read_text(errors='replace')
    match=re.search(r'^DRMUNDO ID: (0x[0-9A-Fa-f]+)',text,re.M)
    if not match or not re.search(r'Added Character:\s*DRMUNDO\b',text):
        raise RuntimeError('Fresh build did not register DrMundo')
    for source,destination in ((rom,'DrMundo-bonesaw-dosage.z64'),(log,'output.log'),(symbols,'symbols.log'),
                               (ROOT/'src/File.asm','File.asm')):
        shutil.copyfile(source,folder/destination)
    result=dict(character='DrMundo',fighter_id=match[1],rom=str(folder/'DrMundo-bonesaw-dosage.z64'),
                rom_sha256=digest(rom),symbols=str(folder/'symbols.log'),
                symbols_sha256=digest(symbols),started_utc=started.isoformat(),
                file_definitions_sha256=digest(folder/'File.asm'),
                finished_utc=datetime.now(timezone.utc).isoformat(),
                status='signatures_compiled_callbacks_pending',
                custom_cleaver_implemented=True,custom_regeneration_implemented=True,
                live_gameplay_verified=False,source_manifest_sha256=digest(ROOT/'extra_characters/DrMundo/source-manifest.json'))
    (folder/'build.json').write_text(json.dumps(result,indent=2)+'\n')
    with (folder/'callbacks.stdout.log').open('w') as out,(folder/'callbacks.stderr.log').open('w') as err:
        completed=subprocess.run([sys.executable,str(ROOT/'tests/test_drmundo_signatures.py'),
            '--rom',result['rom'],'--symbols',result['symbols']],cwd=ROOT,stdout=out,stderr=err,
            timeout=180,creationflags=flags)
    if completed.returncode:raise RuntimeError(f'Compiled Mundo callback checks failed; see {folder}')
    result['compiled_callback_checks']='passed'
    if (ROOT/'extra_characters/DrMundo/classic-integration.json').exists():
        result['status']='classic_runtime_and_animation_heap_pending'
        # Helpers verify this exact captured identity before reading resources.
        # Preserve a truthful pending artifact if either later gate fails.
        (folder/'build.json').write_text(json.dumps(result,indent=2)+'\n')
        for name,helper in (('classic-runtime','verify_classic_runtime.py'),('animation-heap','verify_animation_heap.py')):
            with (folder/f'{name}.stdout.log').open('w') as out,(folder/f'{name}.stderr.log').open('w') as err:
                completed=subprocess.run([sys.executable,str(ROOT/'scripts/drmundo'/helper),
                    '--rom',result['rom'],'--symbols',result['symbols'],'--output',str(folder/f'{name}.json')],
                    cwd=ROOT,stdout=out,stderr=err,timeout=180,creationflags=flags)
            if completed.returncode:raise RuntimeError(f'Captured classic {name} checks failed; see {folder}')
        result.update(complete_classic_route_and_constructor_checks='passed',actual_native_animation_heap_checks='passed',
            classic_runtime_proof=str(folder/'classic-runtime.json'),animation_heap_proof=str(folder/'animation-heap.json'))
    result['status']='signatures_build_and_compiled_callbacks_passed_gameplay_unverified'
    result['compiled_callback_checks']='passed'
    (folder/'build.json').write_text(json.dumps(result,indent=2)+'\n')
    (folder.parent/'latest-build.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2),flush=True)


if __name__=='__main__': main()
