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
from scripts.scorpion.verify_specials import verify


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
    # Export is completed before snapshotting authoritative package inputs.
    for name,command in steps:
        with (folder/f'{name}.stdout.log').open('w') as out,(folder/f'{name}.stderr.log').open('w') as err:
            completed=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,env=env,timeout=900,creationflags=flags)
        if completed.returncode:raise RuntimeError(f'{name} failed; see {folder}')
    manifest=verify(ROOT/'extra_characters/Scorpion');package=ROOT/'extra_characters/Scorpion';snapshot={}
    for path in sorted(package.rglob('*')):
        if not path.is_file():continue
        if path.suffix in ('.blend1','.blend2'):raise ValueError('Keep Blender backups outside the canonical package')
        name=str(path.relative_to(package)).replace('\\','/');snapshot[name]=digest(path);target=folder/'inputs'/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,target)
    (folder/'source-inputs.json').write_text(json.dumps(snapshot,indent=2)+'\n')
    steps=[]
    steps.extend((('unit',[sys.executable,'-m','unittest','discover','-f','-s','tests','-p','test_scorpion*.py']),
                  ('append',[sys.executable,str(ROOT/'character_appender.py'),'--single_character','Scorpion']),
                  ('assemble',['cmd.exe','/d','/c',str(ROOT/'patch_extra.bat')])))
    for name,command in steps:
        with (folder/f'{name}.stdout.log').open('w') as out,(folder/f'{name}.stderr.log').open('w') as err:
            result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,env=env,
                                  timeout=1800 if name=='unit' else 900,creationflags=flags)
        if result.returncode: raise RuntimeError(f'{name} failed; see {folder}')
    rom=ROOT/'ssb64asm_extra.z64';log=ROOT/'output.log';symbols=ROOT/'logfile.log'
    for output in (rom,log,symbols):
        if datetime.fromtimestamp(output.stat().st_mtime,timezone.utc)<started:
            raise RuntimeError(f'Build output not fresh: {output}')
    text=log.read_text(errors='replace')
    match=re.search(r'^SCORPION ID: (0x[0-9A-Fa-f]+)',text,re.M)
    if not match or not re.search(r'Added Character:\s*SCORPION\b',text):
        raise RuntimeError('Fresh build did not register Scorpion')
    for source,destination in ((rom,'ssb64asm_extra.z64'),(log,'output.log'),(symbols,'symbols.log')):
        shutil.copyfile(source,folder/destination)
    shutil.copyfile(ROOT/'src/File.asm',folder/'File.asm')
    shutil.copytree(ROOT/'build/extra_characters/Scorpion',folder/'package')
    encoded_voice=ROOT/'build/extra_characters/Scorpion/sounds/get_over_here.aifc'
    shutil.copyfile(encoded_voice,folder/'get_over_here.aifc')
    if any(digest(package/n)!=h for n,h in snapshot.items()):raise RuntimeError('Authoritative Scorpion inputs changed during build')
    result=dict(character='Scorpion',fighter_id=match[1],rom=str(folder/'ssb64asm_extra.z64'),
                rom_sha256=digest(rom),symbols=str(folder/'symbols.log'),
                symbols_sha256=digest(symbols),started_utc=started.isoformat(),
                encoded_voice_sha256=digest(folder/'get_over_here.aifc'),
                finished_utc=datetime.now(timezone.utc).isoformat(),
                status='specials_build_passed_callbacks_pending',
                custom_spear_implemented=True,custom_teleport_punch_implemented=True,custom_flame_breath_implemented=True,
                custom_mk_normals_implemented=bool(manifest.get('own_mk_normals')),custom_dash_attack_implemented=bool(manifest.get('own_native_dash')),native_animation_count=len(manifest['animations']),
                custom_taunt_implemented=bool(manifest.get('own_taunt')),
                custom_menu_presentation_implemented=bool(manifest.get('own_menu_presentation')),
                custom_source_portrait_implemented=bool(manifest.get('own_source_portrait')),
                custom_source_stock_HUD_implemented=bool(manifest.get('own_stock_hud_icons')),
                custom_quiet_entrance_implemented=bool(manifest.get('own_grounded_entry')),
                source_manifest_sha256=digest(folder/'inputs/source-manifest.json'),source_inputs_sha256=digest(folder/'source-inputs.json'),file_definitions_sha256=digest(folder/'File.asm'),
                source_blend_sha256=manifest['blend_sha256'],live_gameplay_verified=False)
    (folder/'build.json').write_text(json.dumps(result,indent=2)+'\n')
    # Captured callback/native-resource verifiers are separate explicit gates;
    # their failures retain this successful assembly and its exact inputs.
    (folder.parent/'latest-build.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2),flush=True)


if __name__=='__main__': main()
