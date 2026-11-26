"""Export and compile one Scorpion baseline; invoke through heavy_resource.py."""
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
    folder=ROOT/'artifacts/scorpion/builds'/started.strftime('%Y%m%d-%H%M%S-%f')
    folder.mkdir(parents=True)
    env=dict(os.environ,PYTHONUNBUFFERED='1')
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    steps=[]
    if not args.skip_export: steps.append(('export',[sys.executable,str(ROOT/'scripts/scorpion_pipeline.py')]))
    steps.extend((('unit',[sys.executable,'-m','unittest','discover','-s','tests','-p','test_scorpion*.py']),
                  ('append',[sys.executable,str(ROOT/'character_appender.py'),'--single_character','Scorpion']),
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
    match=re.search(r'^SCORPION ID: (0x[0-9A-Fa-f]+)',text,re.M)
    if not match or not re.search(r'Added Character:\s*SCORPION\b',text):
        raise RuntimeError('Fresh build did not register Scorpion')
    for source,destination in ((rom,'Scorpion-spear-first-pass.z64'),(log,'output.log'),(symbols,'symbols.log')):
        shutil.copyfile(source,folder/destination)
    encoded_voice=ROOT/'build/extra_characters/Scorpion/sounds/get_over_here.aifc'
    shutil.copyfile(encoded_voice,folder/'get_over_here.aifc')
    result=dict(character='Scorpion',fighter_id=match[1],rom=str(folder/'Scorpion-spear-first-pass.z64'),
                rom_sha256=digest(rom),symbols=str(folder/'symbols.log'),
                symbols_sha256=digest(symbols),started_utc=started.isoformat(),
                encoded_voice_sha256=digest(folder/'get_over_here.aifc'),
                finished_utc=datetime.now(timezone.utc).isoformat(),
                status='compilation_passed_spear_callback_checks_pending',
                custom_spear_implemented=True,source_manifest_sha256=digest(ROOT/'extra_characters/Scorpion/source-manifest.json'))
    (folder/'build.json').write_text(json.dumps(result,indent=2)+'\n')
    command=[sys.executable,str(ROOT/'tests/test_scorpion_spear_runtime.py'),
             '--rom',result['rom'],'--symbols',result['symbols']]
    with (folder/'runtime.stdout.log').open('w') as out,(folder/'runtime.stderr.log').open('w') as err:
        completed=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,timeout=180,creationflags=flags)
    if completed.returncode:raise RuntimeError(f'Compiled spear callback checks failed; see {folder}')
    result['status']='spear_first_pass_build_passed_runtime_not_tested'
    result['compiled_callback_checks']='passed'
    (folder/'build.json').write_text(json.dumps(result,indent=2)+'\n')
    (folder.parent/'latest-build.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2),flush=True)


if __name__=='__main__': main()
