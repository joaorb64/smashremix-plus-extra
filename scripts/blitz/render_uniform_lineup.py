"""Render all saved team material sets from front and side without saving."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz.render_preview import main as render,write_sheet


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.output_dir=args.output_dir.resolve()
    source=Path(bpy.data.filepath).resolve();digest=hashlib.sha256(source.read_bytes()).hexdigest()
    records=[];args.output_dir.mkdir(parents=True,exist_ok=True)
    for costume in range(4):
        bpy.ops.wm.open_mainfile(filepath=str(source))
        output=args.output_dir/f'costume-{costume}'
        sys.argv=['blender','--','--output-dir',str(output),'--slots','IDLE','--frames','0',
                  '--facings','front,right','--costume',str(costume),'--width','256','--height','320','--samples','4']
        render()
        records.extend(json.loads((output/'preview-manifest.json').read_text())['records'])
    records.sort(key=lambda item:(item['facing']!='front',item['costume']))
    write_sheet(records,args.output_dir/'team-uniform-lineup.png',columns=4)
    if hashlib.sha256(source.read_bytes()).hexdigest()!=digest:raise ValueError('Uniform preview changed source')
    (args.output_dir/'lineup-manifest.json').write_text(json.dumps(dict(source=str(source),
        source_sha256=digest,source_saved=False,gameplay_evidence=False,records=records),indent=2)+'\n')
    print('Rendered four saved uniforms from front/side; source unchanged')


if __name__=='__main__':main()
