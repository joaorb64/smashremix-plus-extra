"""Stage actual blue MK4 mesh and review views/budget without installing it."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import read_donor


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Run once through heavy_resource.py')
    output=args.output or ROOT/'artifacts/subzero/mk4-reviews'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
    output=output.resolve();output.mkdir(parents=True,exist_ok=True)
    source=ROOT/'extra_characters/SubZero/subzero.blend';before=hashlib.sha256(source.read_bytes()).hexdigest()
    candidate=output/'subzero-mk4-blue.blend';blender='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
    flags=(subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS) if os.name=='nt' else 0
    def step(name,arguments):
        with (output/(name+'.log')).open('w') as log:
            subprocess.run([blender,'--background','--threads','2','--python-exit-code','1',*arguments],
                cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=300,creationflags=flags)
    step('fit',['--python',str(ROOT/'scripts/subzero/import_mk4_base.py'),'--','--blend',str(source),
        '--source',str(ROOT/'artifacts/subzero/source/mk4-base/Scorpion'),
        '--textures',str(ROOT/'artifacts/subzero/source/mk4-base/subzero-native-textures'),'--output',str(candidate)])
    step('fitted-stills',['--python',str(ROOT/'scripts/scorpion/render_mk4_static.py'),'--','--blend',str(candidate),'--output',str(output/'fitted')])
    reference=ROOT/'artifacts/scorpion/mk4-fit/original';original=output/'original-mk4';original.mkdir(exist_ok=True)
    for name in ('front.png','side.png','render.json'):shutil.copy2(reference/name,original/name)
    _,native_main,native_body=read_donor(ROOT/'smashremix/roms/original.z64')
    donor=output/'donor';donor.mkdir(exist_ok=True);(donor/'main.bin').write_bytes(native_main);(donor/'character.bin').write_bytes(native_body)
    step('budget',[str(candidate),'--python',str(ROOT/'scripts/subzero/preflight_mk4.py'),'--','--donor',str(donor),'--output',str(output/'budget.json')])
    sheet=Image.new('RGB',(768,1064),(20,26,36));draw=ImageDraw.Draw(sheet)
    for column,(folder,title) in enumerate(((original,'Actual MK4 source mesh'),(output/'fitted','Sub-Zero blue native fit'))):
        draw.text((column*384+12,8),title,fill='white')
        for row,name in enumerate(('front.png','side.png')):
            with Image.open(folder/name) as image:sheet.paste(image.convert('RGB'),(column*384,24+row*520))
    sheet.save(output/'source-vs-fitted.png')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=before:raise ValueError('Canonical source changed before review')
    report=dict(candidate=str(candidate),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),
        canonical_source_preserved=True,canonical_source_sha256=before,installed=False,
        source_comparison=str(output/'source-vs-fitted.png'),budget=json.loads((output/'budget.json').read_text()))
    (output/'review.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))


if __name__=='__main__':main()
