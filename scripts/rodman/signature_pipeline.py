"""Run owned Rodman signature author/export inside the existing shared lease."""
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import read_donor,derive_profile
from scripts.blitz_pipeline import install_outputs
from scripts.rodman.signature_data import SLOTS
PACKAGE=ROOT/'extra_characters/Rodman'


def run(args):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Run through scripts/heavy_resource.py')
    resources,main,model=read_donor(args.rom);profile=derive_profile(resources,main,model)
    if json.loads((PACKAGE/'profile.json').read_text())!=profile:raise ValueError('Preserve the authored native Rodman rig')
    folder=ROOT/'artifacts/rodman/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    donor=folder/'donor';donor.mkdir(parents=True)
    (donor/'main.bin').write_bytes(main);(donor/'character.bin').write_bytes(model)
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    def step(name,command):
        with (folder/f'{name}.stdout.log').open('w') as out,(folder/f'{name}.stderr.log').open('w') as err:
            result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,creationflags=flags,timeout=600)
        if result.returncode:raise RuntimeError(f'Rodman {name} failed; see {folder}')
    source=PACKAGE/'rodman.blend'
    if args.author_signatures:
        candidate=folder/'rodman-signatures.blend'
        step('author',[str(args.blender),'--background','--threads','2',str(source),'--python-exit-code','1',
                       '--python',str(ROOT/'scripts/rodman/author_signatures.py'),'--','--output',str(candidate),
                       '--evidence-dir',str(folder/'authoring')])
        source=candidate
    before=hashlib.sha256(source.read_bytes()).hexdigest();stage=folder/'package'
    step('export',[str(args.blender),'--background','--threads','2',str(source),'--python-exit-code','1',
                   '--python',str(ROOT/'scripts/rodman/export_signatures.py'),'--','--donor',str(donor),'--output',str(stage)])
    if hashlib.sha256(source.read_bytes()).hexdigest()!=before:raise ValueError('Routine export changed Rodman source')
    expected=('main.bin','character.bin','main_reqlist.txt','character_reqlist.txt','source-manifest.json',
              'rodman.blend','moves_data.asm','basketball.bin',*('animations/'+s+'.bin' for s in ('IDLE',*SLOTS)))
    report=json.loads((stage/'report.json').read_text())
    if set(report['files'])!=set(expected):raise ValueError('Rodman matched signature set is incomplete')
    install_outputs(stage,PACKAGE,expected)
    print(json.dumps(dict(character='Rodman',status='signatures_exported_gameplay_unverified',evidence=str(folder),
                         source_sha256=before,model_sha256=report['character_sha256']),indent=2))
