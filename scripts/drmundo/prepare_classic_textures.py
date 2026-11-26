"""Bounded native tiles derived from the verified original classic diffuse."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.drmundo.classic import source_identity


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();source_identity(args.source);args.output.mkdir(parents=True,exist_ok=True)
    with Image.open(args.source/'drmundo_base_tx_cm.png') as source:
        image=source.convert('RGBA').resize((128,128),Image.Resampling.LANCZOS)
    image.putalpha(255);records=[]
    for row in range(4):
        for col in range(4):
            tile=image.crop((col*32,row*32,(col+1)*32,(row+1)*32))
            path=args.output/f'classic_{col}_{row}.png';tile.save(path)
            records.append(dict(name=path.name,size=list(tile.size),rgba_sha256=hashlib.sha256(tile.tobytes()).hexdigest()))
    (args.output/'tiles.json').write_text(json.dumps(dict(source_size=[512,512],native_atlas_size=[128,128],
        resample='Lanczos; opaque native diffuse; original512 pixels retained separately',tiles=records),indent=2)+'\n')
    print('Prepared16 classic32x32 source-derived tiles')


if __name__=='__main__':main()
