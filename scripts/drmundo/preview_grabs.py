"""Serialize only packed grab contact/full previews under the existing caller lease."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use caller-owned existing heavy lease; never nest')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--phase',choices=('contacts','full'),required=True);a=p.parse_args();folder=a.study_dir.resolve()
    jobs=[('contacts',v,'native-contacts-'+v)for v in ('front','side')]if a.phase=='contacts'else[(s,'side','native-full-'+s)for s in ('GRAB','GRAB_PULL','THROW_F','THROW_B')]
    if any((folder/name).exists()for slot,view,name in jobs):raise FileExistsError('Preserve earlier render attempts')
    renderer=ROOT/'scripts/drmundo/render_native_grabs.py';hashes={n:sha(ROOT/'scripts/drmundo'/n)for n in ('render_native_grabs.py','grab_data.py','native_recovery.py')};rows=[]
    for slot,view,name in jobs:
        command=[sys.executable,str(renderer),'--study-dir',str(folder),'--sequence',slot,'--view',view,'--step','2','--output-dir',str(folder/name)]
        out=folder/(name+'.stdout.log');err=folder/(name+'.stderr.log')
        with out.open('w',encoding='utf-8')as stdout,err.open('w',encoding='utf-8')as stderr:
            result=subprocess.run(command,cwd=ROOT,stdout=stdout,stderr=stderr,timeout=300,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        rows.append(dict(name=name,command=command,exit_code=result.returncode,stdout_sha256=sha(out),stderr_sha256=sha(err),helpers_sha256=hashes))
        (folder/('packed-'+a.phase+'-steps.json')).write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
        if result.returncode:raise RuntimeError('Packed preview failed; preserve logs: '+name)
    if any(sha(ROOT/'scripts/drmundo'/n)!=v for n,v in hashes.items()):raise ValueError('Frozen render helpers changed')
    print(json.dumps(dict(pass_all=True,jobs=len(rows),source_renders_reused_not_repeated=True)))


if __name__=='__main__':main()
