"""Run the shared source-motion render/GIF tools sequentially under one lease."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output-dir',type=Path)
    parser.add_argument('--blend',type=Path,default=ROOT/'extra_characters/SubZero/subzero.blend')
    args=parser.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing heavy_resource.py once')
    output=args.output_dir or ROOT/'artifacts/subzero/previews'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
    output=output.resolve();output.mkdir(parents=True,exist_ok=True)
    source=args.blend.resolve();original=hashlib.sha256(source.read_bytes()).hexdigest()
    blender='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
    flags=(subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS) if os.name=='nt' else 0
    results=[]
    for side in ('GROUND','AIR'):
        action='SUBZERO_ICE_SHOT_'+side;frames=output/side.lower()
        with (output/(side.lower()+'.log')).open('w') as log:
            subprocess.run([blender,'--background','--threads','2','--python-exit-code','1','--python',
                str(ROOT/'scripts/render_action_preview.py'),'--','--blend',str(source),'--action',action,
                '--output-dir',str(frames),'--native-unlit'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=600,creationflags=flags)
            gif=output/('subzero-ice-shot-'+side.lower()+'.gif')
            subprocess.run([sys.executable,str(ROOT/'scripts/make_preview_gif.py'),'--manifest',str(frames/'preview-manifest.json'),
                '--clip',action,'--title','Sub-Zero | Ice Shot '+side.title(),'--output',str(gif)],
                cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=90,creationflags=flags)
        results.append(dict(action=action,gif=str(gif),frames=[0,44],release_frame=16))
    if hashlib.sha256(source.read_bytes()).hexdigest()!=original:raise ValueError('Preview altered saved source')
    (output/'previews.json').write_text(json.dumps(dict(source_sha256=original,source_unchanged=True,
        gameplay_evidence=False,projectile_and_freeze_not_rendered=True,clips=results),indent=2)+'\n')
    print(json.dumps(dict(output=str(output),clips=results)))


if __name__=='__main__':main()
