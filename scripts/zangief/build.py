"""Export/compile/verify Zangief's matched SPD/lariat set under the shared lease."""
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


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser();p.add_argument('--skip-export',action='store_true');args=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Run through scripts/heavy_resource.py')
    if digest(ROOT/'src/InputDelay.asm')!=digest(ROOT/'smashremix/src/InputDelay.asm'):raise RuntimeError('InputDelay differs from canonical')
    started=datetime.now(timezone.utc);folder=ROOT/'artifacts/zangief/builds'/started.strftime('%Y%m%d-%H%M%S-%f');folder.mkdir(parents=True)
    env=dict(os.environ,PYTHONUNBUFFERED='1');flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    def step(name,command,timeout=900):
        with (folder/f'{name}.stdout.log').open('w') as out,(folder/f'{name}.stderr.log').open('w') as err:
            result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,env=env,creationflags=flags,timeout=timeout)
        if result.returncode:raise RuntimeError(f'Zangief {name} failed; see {folder}')
    if not args.skip_export:step('export',[sys.executable,str(ROOT/'scripts/zangief_pipeline.py')])
    package=ROOT/'extra_characters/Zangief';ground_kit=(package/'ground-kit-source.json').is_file()
    if ground_kit:
        from scripts.zangief.ground_kit_contract import guard,inventory
        guard(package);source_inputs=inventory(package)
        shutil.copytree(package,folder/'source-inputs')
    step('unit',[sys.executable,'-m','unittest','discover','-s','tests','-p','test_zangief*.py'])
    step('append',[sys.executable,str(ROOT/'character_appender.py'),'--single_character','Zangief'])
    step('assemble',['cmd.exe','/d','/c',str(ROOT/'patch_extra.bat')])
    if ground_kit:
        if inventory(package)!=source_inputs:raise ValueError('Owned matched43 changed during scoped build')
        shutil.copyfile(ROOT/'src/File.asm',folder/'File.asm')
        shutil.copytree(ROOT/'build/extra_characters/Zangief',folder/'package')
    for source,name in ((ROOT/'ssb64asm_extra.z64','Zangief-spd-lariat.z64'),(ROOT/'output.log','output.log'),(ROOT/'logfile.log','symbols.log')):
        if datetime.fromtimestamp(source.stat().st_mtime,timezone.utc)<started:raise RuntimeError('Stale Zangief output: '+str(source))
        shutil.copyfile(source,folder/name)
    output=(folder/'output.log').read_text(errors='replace');match=re.search(r'^ZANGIEF ID: (0x[0-9A-Fa-f]+)',output,re.M)
    if not match or not re.search(r'Added Character:\s*ZANGIEF\b',output):raise RuntimeError('Fresh assembly lacks Zangief identity')
    result=dict(character='Zangief',fighter_id=match[1],rom=str(folder/'Zangief-spd-lariat.z64'),rom_sha256=digest(folder/'Zangief-spd-lariat.z64'),
        symbols=str(folder/'symbols.log'),symbols_sha256=digest(folder/'symbols.log'),started_utc=started.isoformat(),
        finished_utc=datetime.now(timezone.utc).isoformat(),status='spd_lariat_compiled_callbacks_pending',
        signature_spd_lariat='implemented_offline_runtime_unverified',live_gameplay_verified=False,
        source_manifest_sha256=digest(ROOT/'extra_characters/Zangief/export-manifest.json'))
    if ground_kit:
        result.update(ground_kit_source_sha256=digest(package/'ground-kit-source.json'),
            file_definitions_sha256=digest(folder/'File.asm'),matched43_RAW=source_inputs,
            owned_ground_kit='compiled_focused_native_qualification_pending')
    (folder/'build.json').write_text(json.dumps(result,indent=2)+'\n')
    step('callbacks',[sys.executable,str(ROOT/'tests/test_zangief_signatures.py'),'--rom',result['rom'],'--symbols',result['symbols']],180)
    if ground_kit:
        step('ground-kit-native',[sys.executable,str(ROOT/'scripts/zangief/ground_kit_native_checks.py'),
            '--capture',str(folder),'--output',str(folder/'ground-kit-native')],600)
        result['owned_ground_kit']='focused_native6_passed_manual_gameplay_unverified'
    step('boot',[sys.executable,str(ROOT/'scripts/zangief/check_build.py'),'--capture',str(folder)],180)
    result['status']='spd_lariat_build_and_compiled_callbacks_passed_gameplay_unverified';result['compiled_callback_checks']='passed'
    (folder/'build.json').write_text(json.dumps(result,indent=2)+'\n');(folder.parent/'latest-build.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
