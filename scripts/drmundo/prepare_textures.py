"""Derive bounded native tiles from the pinned original Riot diffuse textures."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]


def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'artifacts/drmundo/source')
    p.add_argument('--output',type=Path,default=ROOT/'artifacts/drmundo/native-textures')
    args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    records=[]
    for key,name,size in (('body','drmundo_base_tx_cm.png',128),('weapon','drmundo_base_weapon_tx_cm.png',64)):
        with Image.open(args.source/name) as source:
            image=source.convert('RGBA').resize((size,size),Image.Resampling.LANCZOS)
        # The baseline's opaque skin and bonesaw do not use alpha clipping.
        image.putalpha(255)
        for y in range(size//32):
            for x in range(size//32):
                tile=image.crop((x*32,y*32,(x+1)*32,(y+1)*32))
                path=args.output/f'{key}_{x}_{y}.png';tile.save(path)
                records.append(dict(name=path.name,size=list(tile.size),
                    rgba_sha256=hashlib.sha256(tile.tobytes()).hexdigest(),source=name))
    (args.output/'tiles.json').write_text(json.dumps(records,indent=2)+'\n')
    print(f'Prepared {len(records)} native RGBA16-compatible32x32 tiles')


if __name__=='__main__':main()
