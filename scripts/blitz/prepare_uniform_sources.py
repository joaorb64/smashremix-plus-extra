"""Prepare exact pinned arcade uniform tiles for explicit Blender authoring."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz.prepare_textures import decode_image
from scripts.blitz.prepare_identity import helmet_icon
from scripts.blitz.uniforms import TEAMS


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args()
    lock=json.loads((ROOT/'extra_characters/Blitz/uniform_sources.json').read_text())
    args.output_dir.mkdir(parents=True,exist_ok=True)
    teams=[]
    for slot,(code,team) in enumerate(zip(('BEA','DOL','FOR','COW'),TEAMS)):
        source=args.source_dir/f'{code}HLOD.wms'
        entry=next(item for item in lock['files'] if item['path'].endswith(source.name))
        if hashlib.sha256(source.read_bytes()).hexdigest()!=entry['sha256']:
            raise ValueError(f'Uniform source differs from pinned archive: {source}')
        image=decode_image(source)
        if image.size!=(128,256):
            raise ValueError('Uniform atlas must match the saved 128x256 UV layout')
        tiles=[]
        for column in range(2):
            for row in range(8):
                top=256-(row+1)*32
                tile=image.crop((column*64,top,(column+1)*64,top+32))
                name=f'{code}_{column}_{row}.png';tile.save(args.output_dir/name)
                tiles.append(dict(column=column,row=row,file=name,
                                  sha256=hashlib.sha256((args.output_dir/name).read_bytes()).hexdigest()))
        teams.append(dict(slot=slot,code=code,team=team,source=entry,tiles=tiles))
        helmet_icon(slot).save(ROOT/f'extra_characters/Blitz/stock_icon_{slot}.png')
    (args.output_dir/'uniform-tiles.json').write_text(json.dumps(dict(schema='blitz-team-tiles-v1',
        teams=teams,source_pixels_preserved=True),indent=2)+'\n')
    print('Prepared64 lossless64x32 tiles and four matching8x10 stock palettes')


if __name__=='__main__':main()
