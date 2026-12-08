"""Build a scoped Bomberman audio candidate with the existing append/assembly path."""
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
from scripts.bomberman.audio_contract_v1 import check_source,runtime


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inventory(folder):
    return {p.relative_to(folder).as_posix():sha(p) for p in sorted(folder.rglob('*')) if p.is_file()}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-package','export-repeat','baseline-capture','output'):
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1' or a.output.exists():raise ValueError('Existing lease and fresh candidate required')
    source=a.source_package.resolve();stage=a.export_repeat/'first/Bomberman'
    repeat=json.loads((a.export_repeat/'repeat.json').read_bytes())
    old=json.loads((a.baseline_capture/'build.json').read_bytes())
    if sha(a.baseline_capture/'ssb64asm_extra.z64')!=old['rom_sha256']:raise ValueError('Exact baseline capture required')
    manifest=json.loads((stage/'source-manifest.json').read_bytes())
    contract=check_source(stage,manifest)
    if not repeat['passed'] or sha(stage/'source-manifest.json')!=repeat['first_manifest_sha256'] or contract is None:raise ValueError('Repeated exact public audio stage required')
    base=a.baseline_capture/'inputs';protected=[]
    old_manifest=json.loads((base/'source-manifest.json').read_bytes())
    for name in old_manifest['files']:
        if name not in ('config.yaml','BombermanSpecial.asm'):
            if sha(stage/name)!=sha(base/name):raise ValueError('Unrelated baseline payload changed: '+name)
            protected.append(name)
    if (stage/'BombermanSpecial.asm').read_bytes()!=runtime((base/'BombermanSpecial.asm').read_bytes()):raise ValueError('Exact one-shot symbolic audio delta required')
    canonical=ROOT/'extra_characters/Bomberman';before=inventory(canonical);source_before=inventory(source)
    delays=[ROOT/'src/InputDelay.asm',ROOT/'smashremix/src/InputDelay.asm']
    if len({sha(q) for q in delays})!=1:raise ValueError('InputDelay mismatch')
    a.output.mkdir(parents=True);space=a.output/'workspace';capture=a.output/'capture'
    space.mkdir();capture.mkdir();package=space/'extra_characters/Bomberman'
    shutil.copytree(source,package)
    for name,digest in manifest['files'].items():
        if not (stage/name).resolve().is_relative_to(stage.resolve()) or sha(stage/name)!=digest:raise ValueError('Managed stage identity/path differs')
        dest=package/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(stage/name,dest)
    shutil.copyfile(stage/'source-manifest.json',package/'source-manifest.json')
    if check_source(package,manifest)!=contract:raise ValueError('Complete candidate audio profile differs')
    for name in ('smashremix','extra_resources','extra_imports','extra_graphics','extra_music','extra_toggles','extra_stages'):
        subprocess.run(['cmd.exe','/d','/c','mklink','/J',str((space/name).resolve()),str(ROOT/name)],check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    inputs=inventory(package);shutil.copytree(package,capture/'inputs')
    (capture/'source-inputs.json').write_text(json.dumps(inputs,indent=2)+'\n',encoding='utf-8')
    shutil.copyfile(a.export_repeat/'repeat.json',capture/'public-export-repeat.json')
    started=datetime.now(timezone.utc);steps=[]
    for name,argv in [('append',[sys.executable,'-B',str(ROOT/'character_appender.py'),'--single_character','Bomberman']),('assemble',['cmd.exe','/d','/c',str(ROOT/'patch_extra.bat')])]:
        print(json.dumps(dict(step=name,argv=argv,cwd=str(space))),flush=True)
        with (capture/(name+'.stdout.log')).open('wb') as out,(capture/(name+'.stderr.log')).open('wb') as err:
            result=subprocess.run(argv,cwd=space,stdout=out,stderr=err,timeout=1200,env=dict(os.environ,PYTHONUNBUFFERED='1',PYTHONDONTWRITEBYTECODE='1'),creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        steps.append(dict(step=name,exit_code=result.returncode))
        if result.returncode:raise RuntimeError('Scoped audio build failed: '+name)
    log=(space/'output.log').read_text(encoding='utf-8',errors='replace')
    found=re.search(r'^BOMBERMAN ID: (0x[0-9A-Fa-f]+)',log,re.M)
    if not found or not re.search(r'Added Character:\s*BOMBERMAN\b',log):raise ValueError('Fresh registration absent')
    for name,dest in [('ssb64asm_extra.z64','ssb64asm_extra.z64'),('logfile.log','symbols.log'),('output.log','output.log')]:
        path=space/name
        if datetime.fromtimestamp(path.stat().st_mtime,timezone.utc)<started:raise ValueError('Stale output')
        shutil.copyfile(path,capture/dest)
    shutil.copytree(space/'build/extra_characters/Bomberman',capture/'package')
    for name in ('File.asm','Character.asm','CharacterSelect.asm','TagTeam.asm','FGM.asm'):
        shutil.copyfile(space/'src'/name,capture/name)
    if inventory(package)!=inputs or inventory(source)!=source_before or inventory(canonical)!=before:raise ValueError('Source/canonical inputs changed')
    if any(sha(q)!=sha(space/'src/InputDelay.asm') for q in delays):raise ValueError('InputDelay changed')
    report=dict(schema='bomberman-scoped-Hero-audio-trial-v1',fighter_id=found[1],rom=str((capture/'ssb64asm_extra.z64').resolve()),
        rom_sha256=sha(capture/'ssb64asm_extra.z64'),symbols=str((capture/'symbols.log').resolve()),symbols_sha256=sha(capture/'symbols.log'),
        baseline_ROM_sha256=old['rom_sha256'],protected_baseline_outputs=len(protected),source_inputs_sha256=sha(capture/'source-inputs.json'),
        source_manifest_sha256=sha(capture/'inputs/source-manifest.json'),audio_profile=contract['marker'],
        producer_repeat_sha256=sha(capture/'public-export-repeat.json'),canonical_package_unchanged=True,
        canonical_input_delay_sha256=sha(delays[0]),all196_packets_RAW_exact=True,steps=steps,
        installed=False,compiled_native_or_render_or_gameplay_accepted=False)
    (capture/'build.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report),flush=True)


if __name__=='__main__':main()
