"""Export/compile Rodman pass/dunk signatures through heavy_resource.py."""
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
    if (ROOT/'extra_characters/Rodman/tilt-source.json').is_file():
        from scripts.rodman.tilt_build import run as tilt_build
        return tilt_build()
    if (ROOT/'extra_characters/Rodman/kit-source.json').is_file():
        from scripts.rodman.kit_build import run as kit_build
        return kit_build()
    parser=argparse.ArgumentParser();parser.add_argument('--skip-export',action='store_true')
    args=parser.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise RuntimeError('Run through scripts/heavy_resource.py so shared outputs are serialized')
    if digest(ROOT/'src/InputDelay.asm')!=digest(ROOT/'smashremix/src/InputDelay.asm'):
        raise RuntimeError('InputDelay differs from canonical source')
    started=datetime.now(timezone.utc)
    folder=ROOT/'artifacts/rodman/builds'/started.strftime('%Y%m%d-%H%M%S-%f')
    folder.mkdir(parents=True)
    env=dict(os.environ,PYTHONUNBUFFERED='1')
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    steps=[]
    if not args.skip_export: steps.append(('export',[sys.executable,str(ROOT/'scripts/rodman_pipeline.py')]))
    steps.extend((('unit',[sys.executable,'-m','unittest','discover','-s','tests','-p','test_rodman*.py']),
                  ('append',[sys.executable,str(ROOT/'character_appender.py'),'--single_character','Rodman']),
                  ('assemble',['cmd.exe','/d','/c',str(ROOT/'patch_extra.bat')])))
    for name,command in steps:
        if name=='unit':
            shutil.copytree(ROOT/'extra_characters/Rodman',folder/'source-inputs')
        with (folder/f'{name}.stdout.log').open('w') as out,(folder/f'{name}.stderr.log').open('w') as err:
            result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,env=env,
                                  timeout=900,creationflags=flags)
        if result.returncode: raise RuntimeError(f'{name} failed; see {folder}')
    rom=ROOT/'ssb64asm_extra.z64';log=ROOT/'output.log';symbols=ROOT/'logfile.log'
    for output in (rom,log,symbols):
        if datetime.fromtimestamp(output.stat().st_mtime,timezone.utc)<started:
            raise RuntimeError(f'Build output not fresh: {output}')
    text=log.read_text(errors='replace')
    match=re.search(r'^RODMAN ID: (0x[0-9A-Fa-f]+)',text,re.M)
    if not match or not re.search(r'Added Character:\s*RODMAN\b',text):
        raise RuntimeError('Fresh build did not register Rodman')
    for source,destination in ((rom,'Rodman-pass-dunk.z64'),(log,'output.log'),(symbols,'symbols.log')):
        shutil.copyfile(source,folder/destination)
    shutil.copyfile(ROOT/'src/File.asm',folder/'File.asm')
    shutil.copytree(ROOT/'build/extra_characters/Rodman',folder/'package')
    result=dict(character='Rodman',fighter_id=match[1],rom=str(folder/'Rodman-pass-dunk.z64'),
                rom_sha256=digest(rom),symbols=str(folder/'symbols.log'),
                symbols_sha256=digest(symbols),started_utc=started.isoformat(),
                file_definitions_sha256=digest(folder/'File.asm'),
                finished_utc=datetime.now(timezone.utc).isoformat(),
                status='pass_dunk_compiled_callbacks_pending',
                custom_basketball_moves_implemented=True,live_gameplay_verified=False,
                source_manifest_sha256=digest(ROOT/'extra_characters/Rodman/source-manifest.json'),
                runtime_sources={path.relative_to(ROOT).as_posix():digest(path) for path in
                    sorted((ROOT/'extra_characters/Rodman').rglob('*.asm'))})
    (folder/'build.json').write_text(json.dumps(result,indent=2)+'\n')
    with (folder/'callbacks.stdout.log').open('w') as out,(folder/'callbacks.stderr.log').open('w') as err:
        completed=subprocess.run([sys.executable,str(ROOT/'tests/test_rodman_signatures.py'),
            '--rom',result['rom'],'--symbols',result['symbols']],cwd=ROOT,stdout=out,stderr=err,
            timeout=180,creationflags=flags)
    if completed.returncode:raise RuntimeError(f'Rodman compiled callbacks failed; see {folder}')
    result['status']='pass_dunk_build_and_compiled_callbacks_passed_gameplay_unverified'
    result['compiled_callback_checks']='passed'
    (folder/'build.json').write_text(json.dumps(result,indent=2)+'\n')
    (folder.parent/'latest-build.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2),flush=True)


if __name__=='__main__': main()
