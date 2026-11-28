"""Export, compile and capture Achilles charge/reflect/anger under shared lease."""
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
    from scripts.achilles.identity_build_contract import identity_branch
    if identity_branch(ROOT/'extra_characters/Achilles'):
        from scripts.achilles.identity_build import run as identity_build
        return identity_build(args)
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise RuntimeError('Run through scripts/heavy_resource.py so shared outputs are serialized')
    if digest(ROOT/'src/InputDelay.asm')!=digest(ROOT/'smashremix/src/InputDelay.asm'):
        raise RuntimeError('InputDelay differs from canonical source')
    started=datetime.now(timezone.utc)
    folder=ROOT/'artifacts/achilles/builds'/started.strftime('%Y%m%d-%H%M%S-%f')
    folder.mkdir(parents=True)
    env=dict(os.environ,PYTHONUNBUFFERED='1')
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    steps=[]
    if not args.skip_export: steps.append(('export',[sys.executable,str(ROOT/'scripts/achilles_pipeline.py')]))
    steps.extend((('unit',[sys.executable,'-m','unittest','discover','-s','tests','-p','test_achilles*.py']),
                  ('append',[sys.executable,str(ROOT/'character_appender.py'),'--single_character','Achilles']),
                  ('assemble',['cmd.exe','/d','/c',str(ROOT/'patch_extra.bat')])))
    for name,command in steps:
        if name=='unit':
            shutil.copytree(ROOT/'extra_characters/Achilles',folder/'source-inputs')
        with (folder/f'{name}.stdout.log').open('w') as out,(folder/f'{name}.stderr.log').open('w') as err:
            result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,env=env,
                                  timeout=900,creationflags=flags)
        if result.returncode: raise RuntimeError(f'{name} failed; see {folder}')
        if name=='assemble' and re.search(r'NOT ENOUGH ACTION SLOTS|UNSUPPORTED STALING ID',
            (folder/f'{name}.stdout.log').read_text(errors='replace')+(folder/f'{name}.stderr.log').read_text(errors='replace'),re.I):
            raise RuntimeError('Achilles native action allocation warning; see '+str(folder))
    rom=ROOT/'ssb64asm_extra.z64';log=ROOT/'output.log';symbols=ROOT/'logfile.log'
    for output in (rom,log,symbols):
        if datetime.fromtimestamp(output.stat().st_mtime,timezone.utc)<started:
            raise RuntimeError(f'Build output not fresh: {output}')
    text=log.read_text(errors='replace')
    match=re.search(r'^ACHILLES ID: (0x[0-9A-Fa-f]+)',text,re.M)
    if not match or not re.search(r'Added Character:\s*ACHILLES\b',text):
        raise RuntimeError('Fresh build did not register Achilles')
    for source,destination in ((rom,'Achilles-charge-shield.z64'),(log,'output.log'),(symbols,'symbols.log')):
        shutil.copyfile(source,folder/destination)
    shutil.copyfile(ROOT/'src/File.asm',folder/'File.asm')
    shutil.copytree(ROOT/'build/extra_characters/Achilles',folder/'package')
    result=dict(character='Achilles',fighter_id=match[1],rom=str(folder/'Achilles-charge-shield.z64'),
                rom_sha256=digest(rom),symbols=str(folder/'symbols.log'),
                file_definitions_sha256=digest(folder/'File.asm'),
                symbols_sha256=digest(symbols),started_utc=started.isoformat(),
                finished_utc=datetime.now(timezone.utc).isoformat(),
                status='charge_reflect_anger_compiled_callbacks_pending',live_gameplay_verified=False,
                custom_signature_mechanics_implemented=True,source_manifest_sha256=digest(ROOT/'extra_characters/Achilles/source-manifest.json'),
                own_spear_normals=json.loads((ROOT/'extra_characters/Achilles/source-manifest.json').read_text()).get('own_spear_normals',False),
                own_recovery_throws=json.loads((ROOT/'extra_characters/Achilles/source-manifest.json').read_text()).get('own_recovery_throws',False),
                runtime_sources={path.relative_to(ROOT).as_posix():digest(path) for path in
                    sorted((ROOT/'extra_characters/Achilles').rglob('*.asm'))})
    if result['own_recovery_throws']:result['status']='physical_recovery_native_throws_compiled_callbacks_pending'
    (folder/'build.json').write_text(json.dumps(result,indent=2)+'\n')
    with (folder/'callbacks.stdout.log').open('w') as out,(folder/'callbacks.stderr.log').open('w') as err:
        completed=subprocess.run([sys.executable,str(ROOT/'tests/test_achilles_signatures.py'),
            '--rom',result['rom'],'--symbols',result['symbols']],cwd=ROOT,stdout=out,stderr=err,
            timeout=180,creationflags=flags)
    if completed.returncode:raise RuntimeError('Achilles captured native callbacks failed; see '+str(folder))
    if json.loads((folder/'source-inputs/source-manifest.json').read_text()).get('own_recovery_throws'):
        with (folder/'recovery-callbacks.stdout.log').open('w') as out,(folder/'recovery-callbacks.stderr.log').open('w') as err:
            completed=subprocess.run([sys.executable,str(ROOT/'tests/test_achilles_recovery.py'),
                '--rom',result['rom'],'--symbols',result['symbols']],cwd=ROOT,stdout=out,stderr=err,
                timeout=180,creationflags=flags)
        if completed.returncode:raise RuntimeError('Achilles captured recovery/throw callbacks failed; see '+str(folder))
    from scripts.achilles.verify_build import verify
    verify(folder)
    if json.loads((folder/'source-inputs/source-manifest.json').read_text()).get('own_quiet_identity'):
        from scripts.achilles.verify_identity_build import verify as verify_identity
        identity=verify_identity(folder)
        result['quiet_identity_actual_compiled_bindings']='passed'
        result['quiet_identity_resources']=len(identity['actual45_resources'])
    result['status']='charge_reflect_anger_build_and_captured_callbacks_passed_gameplay_unverified'
    if result['own_recovery_throws']:result['status']='physical_recovery_native_throws_and_prior_combat_build_callbacks_passed_gameplay_unverified'
    result['compiled_callback_checks']='passed'
    (folder/'build.json').write_text(json.dumps(result,indent=2)+'\n')
    (folder.parent/'latest-build.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2),flush=True)


if __name__=='__main__': main()
