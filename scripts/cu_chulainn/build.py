"""Scoped matched source/export/build/captured-callback checkpoint, shared lease only."""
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

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
PACKAGE=ROOT/'extra_characters/CuChulainn'


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--skip-export',action='store_true')
    ap.add_argument('--hurley-backup35',type=Path);ap.add_argument('--hurley-repeat',type=Path);ap.add_argument('--hurley-repeat-sha256')
    ap.add_argument('--baseline-capture',type=Path,default=ROOT/'artifacts/cu_chulainn/builds/20261126-201617-509605');args=ap.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use scripts/heavy_resource.py')
    if (PACKAGE/'hurley-source.json').is_file():
        from scripts.cu_chulainn.hurley_build import run
        return run(args)
    if args.hurley_backup35 or args.hurley_repeat or args.hurley_repeat_sha256:raise ValueError('Matched42 build arguments require installed reviewed layer')
    if digest(ROOT/'src/InputDelay.asm')!=digest(ROOT/'smashremix/src/InputDelay.asm'):raise ValueError('Canonical InputDelay required')
    started=datetime.now(timezone.utc);folder=ROOT/'artifacts/cu_chulainn/builds'/started.strftime('%Y%m%d-%H%M%S-%f');folder.mkdir(parents=True)
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0)
    env=dict(os.environ,PYTHONUNBUFFERED='1')
    def step(name,command,timeout=900):
        with (folder/(name+'.stdout.log')).open('w') as out,(folder/(name+'.stderr.log')).open('w') as err:
            result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,env=env,creationflags=flags,timeout=timeout)
        if result.returncode:raise RuntimeError('Cu '+name+' failed; see '+str(folder))
    if not args.skip_export:step('export',[sys.executable,'scripts/cu_chulainn_pipeline.py'])
    inputs={str(p.relative_to(PACKAGE)):digest(p) for p in PACKAGE.rglob('*') if p.is_file() and p.suffix.lower() in ('.asm','.bin','.yaml','.json','.blend','.txt')}
    (folder/'source-inputs.json').write_text(json.dumps(inputs,indent=2)+'\n')
    step('unit',[sys.executable,'-m','unittest','discover','-s','tests','-p','test_cu_chulainn*.py'])
    step('append',[sys.executable,'character_appender.py','--single_character','CuChulainn'])
    step('assemble',['cmd.exe','/d','/c',str(ROOT/'patch_extra.bat')])
    for path,name in ((ROOT/'ssb64asm_extra.z64','CuChulainn-signatures.z64'),(ROOT/'output.log','output.log'),(ROOT/'logfile.log','symbols.log')):
        if datetime.fromtimestamp(path.stat().st_mtime,timezone.utc)<started:raise ValueError('Stale build output: '+str(path))
        shutil.copyfile(path,folder/name)
    shutil.copyfile(ROOT/'src/File.asm',folder/'File.asm')
    shutil.copytree(ROOT/'build/extra_characters/CuChulainn',folder/'package')
    for name,sha in inputs.items():
        if digest(PACKAGE/name)!=sha:raise ValueError('Package changed during scoped build: '+name)
    log=(folder/'output.log').read_text(errors='replace');match=re.search(r'^CUCHULAINN ID: (0x[0-9A-Fa-f]+)',log,re.M)
    if not match or 'Added Character: CUCHULAINN' not in log:raise ValueError('Captured assembly lacks Cu identity')
    build=dict(character='CuChulainn',fighter_id=match[1],rom=str(folder/'CuChulainn-signatures.z64'),
        rom_sha256=digest(folder/'CuChulainn-signatures.z64'),symbols=str(folder/'symbols.log'),symbols_sha256=digest(folder/'symbols.log'),
        started_utc=started.isoformat(),finished_utc=datetime.now(timezone.utc).isoformat(),
        source_manifest_sha256=digest(PACKAGE/'source-manifest.json'),package_source_hashes=inputs,
        file_definitions_sha256=digest(folder/'File.asm'),
        signature_spear_chariot='implemented_offline_gameplay_unverified',live_gameplay_verified=False,
        status='signature_compile_passed_callbacks_pending')
    (folder/'build.json').write_text(json.dumps(build,indent=2)+'\n')
    step('callbacks',[sys.executable,'tests/test_cu_chulainn_signatures.py','--rom',build['rom'],'--symbols',build['symbols']],180)
    step('boot',[sys.executable,'scripts/cu_chulainn/check_build.py','--capture',str(folder)],180)
    build.update(status='signature_build_and_compiled_callbacks_passed_gameplay_unverified',compiled_callbacks='passed')
    (folder/'build.json').write_text(json.dumps(build,indent=2)+'\n');(folder.parent/'latest-build.json').write_text(json.dumps(build,indent=2)+'\n')
    print(json.dumps(build,indent=2))


if __name__=='__main__':main()
