"""Locked-dependency Bomberman export/build with an immutable ROM capture."""
from datetime import datetime,timezone
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--skip-export',action='store_true');args=ap.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use heavy_resource.py')
    if sha(ROOT/'src/InputDelay.asm')!=sha(ROOT/'smashremix/src/InputDelay.asm'):raise RuntimeError('Canonical InputDelay mismatch')
    started=datetime.now(timezone.utc);out=ROOT/'artifacts/bomberman/builds'/started.strftime('%Y%m%d-%H%M%S-%f');out.mkdir(parents=True)
    commands=[]
    if not args.skip_export:commands.append(('export',[sys.executable,str(ROOT/'scripts/bomberman/export.py')]))
    commands.extend([('model-checks',[sys.executable,'-m','unittest','discover','-s','tests','-p','test_bomberman_model.py']),
                     ('source-checks',[sys.executable,'-m','unittest','discover','-s','tests','-p','test_bomberman_sprites.py']),
                     ('append',[sys.executable,str(ROOT/'character_appender.py'),'--single_character','Bomberman']),
                     ('assemble',['cmd.exe','/d','/c',str(ROOT/'patch_extra.bat')])])
    package=ROOT/'extra_characters/Bomberman'
    snapshot=None
    for name,command in commands:
        if name=='append':
            snapshot={str(p.relative_to(package)).replace('\\','/'):sha(p)for p in package.rglob('*')if p.is_file()and not re.search(r'\.blend\d+$',p.name)}
            for filename in snapshot:
                dest=out/'inputs'/filename;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(package/filename,dest)
            (out/'source-inputs.json').write_text(json.dumps(snapshot,indent=2)+'\n')
        with (out/(name+'.stdout.log')).open('w')as stdout,(out/(name+'.stderr.log')).open('w')as stderr:
            result=subprocess.run(command,cwd=ROOT,stdout=stdout,stderr=stderr,timeout=1800,env=dict(os.environ,PYTHONUNBUFFERED='1'))
        if result.returncode:raise RuntimeError(name+' failed; see '+str(out))
    for name in ('ssb64asm_extra.z64','output.log','logfile.log'):
        path=ROOT/name
        if datetime.fromtimestamp(path.stat().st_mtime,timezone.utc)<started:raise RuntimeError('Stale '+name)
        shutil.copyfile(path,out/('symbols.log'if name=='logfile.log'else name))
    text=(out/'output.log').read_text(errors='replace');match=re.search(r'^BOMBERMAN ID: (0x[0-9A-Fa-f]+)',text,re.M)
    if not match or not re.search(r'Added Character:\s*BOMBERMAN\b',text):raise RuntimeError('Missing fresh Bomberman registration')
    shutil.copyfile(ROOT/'src/File.asm',out/'File.asm');shutil.copytree(ROOT/'build/extra_characters/Bomberman',out/'package')
    if any(sha(package/n)!=h for n,h in snapshot.items()):raise RuntimeError('Package changed during build')
    receipt=dict(character='Bomberman',fighter_id=match[1],rom=str(out/'ssb64asm_extra.z64'),
        rom_sha256=sha(out/'ssb64asm_extra.z64'),symbols=str(out/'symbols.log'),symbols_sha256=sha(out/'symbols.log'),
        source_inputs_sha256=sha(out/'source-inputs.json'),started_utc=started.isoformat(),finished_utc=datetime.now(timezone.utc).isoformat(),
        canonical_input_delay_sha256=sha(ROOT/'src/InputDelay.asm'),status='build_passed_native_tests_pending',live_verified=False)
    (out/'build.json').write_text(json.dumps(receipt,indent=2)+'\n')
    (out.parent/'latest-build.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))


if __name__=='__main__':main()
