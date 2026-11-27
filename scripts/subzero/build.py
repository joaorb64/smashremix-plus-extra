"""Capture scoped Sub-Zero builds and actual callbacks using the existing lease."""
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


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--skip-export',action='store_true');args=ap.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing scripts/heavy_resource.py lease, never nest wrappers')
    if sha(ROOT/'src/InputDelay.asm')!=sha(ROOT/'smashremix/src/InputDelay.asm'):raise RuntimeError('Canonical InputDelay differs')
    start=datetime.now(timezone.utc);folder=ROOT/'artifacts/subzero/builds'/start.strftime('%Y%m%d-%H%M%S-%f');folder.mkdir(parents=True)
    env=dict(os.environ,PYTHONUNBUFFERED='1');flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    for name in ('SUBZERO_ICE_ROM','SUBZERO_ICE_SYMBOLS'):env.pop(name,None)
    def step(label,command,timeout=900):
        with (folder/(label+'.stdout.log')).open('w')as out,(folder/(label+'.stderr.log')).open('w')as err:
            result=subprocess.run(command,cwd=ROOT,env=env,stdout=out,stderr=err,timeout=timeout,creationflags=flags)
        if result.returncode:raise RuntimeError(label+' failed; retained evidence '+str(folder))
    if not args.skip_export:step('export',[sys.executable,'scripts/subzero_pipeline.py'])
    package=ROOT/'extra_characters/SubZero';shutil.copytree(package,folder/'source-inputs')
    step('unit',[sys.executable,'-m','unittest','discover','-s','tests','-p','test_subzero*.py'])
    step('append',[sys.executable,'character_appender.py','--single_character','SubZero'])
    step('assemble',['cmd.exe','/d','/c','patch_extra.bat'])
    log=(ROOT/'output.log').read_text(errors='replace')
    if re.search(r'NOT ENOUGH ACTION SLOTS|UNSUPPORTED STALING ID|edit_action.*aborted',log,re.I):raise RuntimeError('Invalid action allocation; see '+str(folder))
    match=re.search(r'^SUBZERO ID: (0x[0-9A-Fa-f]+)',log,re.M)
    if not match or not re.search(r'Added Character:\s*SUBZERO\b',log):raise RuntimeError('Fresh SubZero registration missing')
    for name in ('ssb64asm_extra.z64','output.log','logfile.log'):
        source=ROOT/name
        if datetime.fromtimestamp(source.stat().st_mtime,timezone.utc)<start:raise RuntimeError('Stale build output '+name)
        shutil.copyfile(source,folder/name)
    shutil.copyfile(ROOT/'src/File.asm',folder/'File.asm');shutil.copytree(ROOT/'build/extra_characters/SubZero',folder/'package')
    shutil.copyfile(ROOT/'build/extra_imports/Freeze/textures.bin',folder/'freeze-textures.bin')
    rom,symbols=folder/'ssb64asm_extra.z64',folder/'logfile.log'
    frozen=json.loads((folder/'source-inputs/export-manifest.json').read_text());owned_specials=bool(frozen.get('own_specials'));owned_attacks=bool(frozen.get('own_attacks'));owned_combat=bool(frozen.get('own_combat'));owned_grabs=bool(frozen.get('own_grabs'))
    result=dict(character='Sub-Zero',fighter_id=match[1],captured_rom=str(rom),rom_sha256=sha(rom),symbols=str(symbols),symbols_sha256=sha(symbols),own_specials=owned_specials,own_attacks=owned_attacks,own_combat=owned_combat,own_grabs=owned_grabs,
        started_utc=start.isoformat(),source_manifest_sha256=sha(folder/'source-inputs/export-manifest.json'),file_definitions_sha256=sha(folder/'File.asm'),
        freeze_texture_reference_sha256=sha(folder/'freeze-textures.bin'),status=('physical_specials_build_compiled_callbacks_pending'if owned_specials else'lifecycle_build_compiled_callbacks_pending'),live_gameplay_verified=False,
        signature_ice_shot='implemented_offline_runtime_unverified',
        runtime_sources={p.relative_to(ROOT).as_posix():sha(p)for p in package.rglob('*.asm')})
    (folder/'build.json').write_text(json.dumps(result,indent=2)+'\n')
    env.update(SUBZERO_ICE_ROM=str(rom),SUBZERO_ICE_SYMBOLS=str(symbols))
    focused=['tests.test_subzero_ice','tests.test_subzero_lifecycle','tests.test_subzero_package','tests.test_subzero_install','tests.test_subzero_specials','tests.test_subzero_special_runtime']
    if owned_attacks:focused.extend(('tests.test_subzero_attacks','tests.test_subzero_attacks_runtime'))
    if owned_combat:focused.extend(('tests.test_subzero_combat','tests.test_subzero_combat_runtime'))
    if owned_grabs:focused.extend(('tests.test_subzero_grabs','tests.test_subzero_grabs_runtime'))
    if frozen.get('own_dash'):focused.extend(('tests.test_subzero_dash','tests.test_subzero_dash_runtime'))
    step('focused-tests',[sys.executable,'-m','unittest',*focused,'-v'],180)
    step('ice-audit',[sys.executable,'scripts/subzero/check_ice_build.py','--capture',str(folder)],180)
    result.update(status=('physical_specials_build_callbacks_and_resources_passed_gameplay_unverified'if owned_specials else'lifecycle_build_callbacks_and_resources_passed_gameplay_unverified'),compiled_callback_checks='passed',finished_utc=datetime.now(timezone.utc).isoformat(),
        tests_sha256={p.relative_to(ROOT).as_posix():sha(p)for p in (ROOT/'tests').glob('test_subzero*.py')})
    if owned_attacks:result.update(status='physical_A_specials_callbacks_and_resources_passed_gameplay_unverified',first_A_group_compiled_checks='passed')
    if owned_combat:result.update(status='physical_combat_A_specials_callbacks_and_resources_passed_gameplay_unverified',combat_group_compiled_checks='passed')
    if owned_grabs:result.update(status='native_grabs_combat_A_specials_callbacks_resources_passed_gameplay_unverified',native_grab_group_compiled_checks='passed')
    if frozen.get('own_dash'):result.update(status='physical_dash_grabs_combat_A_specials_callbacks_resources_passed_gameplay_unverified',native_dash_group_compiled_checks='passed',own_dash=True)
    (folder/'build.json').write_text(json.dumps(result,indent=2)+'\n');(folder.parent/'latest-build.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))


if __name__=='__main__':main()
