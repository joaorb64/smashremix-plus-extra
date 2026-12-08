"""Frozen Hero/audio producer plus the explicit named push-range source profile."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman.prepare import PACKAGE
from scripts.bomberman.physics_contract_v1 import PROFILE,check_source,validate,configuration,marker,sha


def digest(path):return sha(Path(path).read_bytes())


def install(stage,source,out):
    """Install source config/profile and manifest last; preserve conflicting edits."""
    current=json.loads((source/'source-manifest.json').read_bytes());new=json.loads((stage/'source-manifest.json').read_bytes())
    if set(new['files'])-set(current['files'])not in(set(),{PROFILE})or set(current['files'])-set(new['files']):raise ValueError('Unexpected physics inventory migration')
    for name in set(current['files'])&set(new['files'])-{'config.yaml'}:
        if digest(source/name)!=digest(stage/name):raise ValueError('Physics install would change protected output '+name)
    before={p.relative_to(source).as_posix():digest(p)for p in source.rglob('*')if p.is_file()}
    if any(before[n]!=h for n,h in current['files'].items()):raise ValueError('Managed source changed before install')
    journal=dict(before=before,new={n:digest(stage/n)for n in('config.yaml',PROFILE,'source-manifest.json')},paths=[PROFILE,'config.yaml','source-manifest.json'])
    (out/'install-journal.json').write_text(json.dumps(journal,indent=2)+'\n',encoding='utf-8')
    shutil.copytree(source,out/'previous-package')
    if before!={p.relative_to(source).as_posix():digest(p)for p in source.rglob('*')if p.is_file()}:raise ValueError('Concurrent source change during backup')
    created=not(source/'physics_source').exists();written=[]
    pending=out/'pending';pending.mkdir();serial=0
    def publish(path,data,expected):
        nonlocal serial
        serial+=1;temporary=pending/f'{serial}.tmp';temporary.write_bytes(data)
        actual=digest(path)if path.exists()else None
        if actual!=expected:raise ValueError('Concurrent edit before atomic publication: '+str(path))
        os.replace(temporary,path)
    try:
        for name in journal['paths']:
            path=source/name;path.parent.mkdir(parents=True,exist_ok=True)
            prior=before.get(name)
            if (digest(path)if path.exists()else None)!=prior:raise ValueError('Concurrent source edit before write: '+name)
            publish(path,(stage/name).read_bytes(),prior);written.append(name)
            if digest(path)!=journal['new'][name]:raise ValueError('Physics install byte readback failed')
        after={p.relative_to(source).as_posix():digest(p)for p in source.rglob('*')if p.is_file()}
        if any(after.get(n)!=h for n,h in before.items()if n not in journal['paths'])or set(after)-set(before)-{PROFILE}:raise ValueError('Unrelated package bytes changed during install')
    except BaseException:
        conflicts=[]
        # Restore data before the old manifest, and only while our exact new
        # bytes remain. A user edit is preserved and reported as a conflict.
        for name in [n for n in written if n!='source-manifest.json']:
            path=source/name
            if not path.exists()or digest(path)!=journal['new'][name]:conflicts.append(name);continue
            if name in before:publish(path,(out/'previous-package'/name).read_bytes(),journal['new'][name])
            else:path.unlink()
        for name,wanted in before.items():
            if name=='source-manifest.json':continue
            path=source/name
            if not path.exists()or digest(path)!=wanted:conflicts.append(name)
        current_paths={p.relative_to(source).as_posix()for p in source.rglob('*')if p.is_file()}
        conflicts.extend(sorted(current_paths-set(before)-({'source-manifest.json'}if 'source-manifest.json'in written else set())))
        if 'source-manifest.json'in written:
            path=source/'source-manifest.json'
            if conflicts or digest(path)!=journal['new']['source-manifest.json']:conflicts.append('source-manifest.json')
            else:publish(path,(out/'previous-package/source-manifest.json').read_bytes(),journal['new']['source-manifest.json'])
        if created and(source/'physics_source').is_dir()and not any((source/'physics_source').iterdir()):(source/'physics_source').rmdir()
        (out/'rollback.json').write_text(json.dumps(dict(conflicts=conflicts),indent=2)+'\n')
        if conflicts:raise RuntimeError('Physics rollback preserved conflicting edits: '+', '.join(conflicts))
        raise
    journal.update(installed=True,after=after)
    (out/'installation.json').write_text(json.dumps(journal,indent=2)+'\n',encoding='utf-8')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-package',type=Path,default=PACKAGE);p.add_argument('--output',type=Path);p.add_argument('--bomb-profile',choices=('hero',),default='hero');a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise ValueError('Existing shared heavy lease required')
    source=a.source_package.resolve()
    if source!=PACKAGE.resolve()and a.output is None:raise ValueError('External source requires a fresh uninstalled output')
    original=json.loads((source/'source-manifest.json').read_bytes());contract=check_source(source,original)
    if contract is None:raise ValueError('Explicit qualified physics profile required')
    inputs={n:digest(source/n)for n in original['files']};scene=digest(source/'bomberman.blend');raw=(source/PROFILE).read_bytes()
    out=a.output.resolve()if a.output else ROOT/'artifacts/bomberman/physics-exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    if out.exists()or out.is_relative_to(source)or source.is_relative_to(out):raise ValueError('Fresh disjoint export directory required')
    subprocess.run([sys.executable,'-B',str(ROOT/'scripts/bomberman/export_v11.py'),'--source-package',str(source),'--output',str(out),'--bomb-profile','hero'],cwd=ROOT,check=True,timeout=1800)
    execution=json.loads((out/'export.json').read_bytes());stage=Path(execution['stage']);base=json.loads((stage/'source-manifest.json').read_bytes())
    if len(base['files'])!=228 or base.get('owned_physics')or execution['installed']:raise ValueError('Unexpected frozen V11 baseline')
    for name in base['files']:
        if name!='config.yaml'and digest(stage/name)!=inputs[name]:raise ValueError('V11 changed a protected source output: '+name)
    validate(stage,raw,source/'bomberman.blend')
    (stage/'config.yaml').write_bytes(configuration((stage/'config.yaml').read_bytes(),contract['profile']))
    (stage/'physics_source').mkdir();(stage/PROFILE).write_bytes(raw)
    base['files']['config.yaml']=digest(stage/'config.yaml');base['files'][PROFILE]=sha(raw);base['owned_physics']=marker(raw)
    (stage/'source-manifest.json').write_bytes((json.dumps(base,indent=2)+'\n').encode('utf-8'))
    if len(base['files'])!=229 or inputs!={n:digest(source/n)for n in inputs}or scene!=digest(source/'bomberman.blend'):raise ValueError('Inventory or source changed during physics export')
    execution.update(files=229,owned_physics=base['owned_physics'],physics_layer_protected_outputs=227,source_Main_RAW_unchanged=True,installed=False)
    if a.output is None:install(stage,source,out);execution['installed']=True
    (out/'export.json').write_text(json.dumps(execution,indent=2)+'\n',encoding='utf-8')
    if execution['installed']:(ROOT/'artifacts/bomberman/latest-export.json').write_bytes((out/'export.json').read_bytes())
    print(json.dumps(execution),flush=True)


if __name__=='__main__':main()
