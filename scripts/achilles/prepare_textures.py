"""Preserve source UV sampling with a16-tile native diffuse derivative."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image


def prepare(source,output):
    output.mkdir(parents=True,exist_ok=True)
    lock=json.loads(Path(__file__).with_name('source-lock.json').read_text())
    path=source/'texture.png'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=lock['files']['texture.png']['sha256']:
        raise ValueError('Diffuse differs from original source')
    with Image.open(path) as original:
        if original.size!=(2048,2048):raise ValueError('Unexpected source diffuse dimensions')
        image=original.convert('RGBA').resize((128,128),Image.Resampling.LANCZOS)
    image.putalpha(255);records=[]
    for y in range(4):
        for x in range(4):
            tile=image.crop((x*32,y*32,(x+1)*32,(y+1)*32));name=f'body_{x}_{y}.png'
            tile.save(output/name);records.append(dict(name=name,size=list(tile.size),
                rgba_sha256=hashlib.sha256(tile.tobytes()).hexdigest()))
    report=dict(source_sha256=lock['files']['texture.png']['sha256'],source_size=[2048,2048],
        native_atlas_size=[128,128],native_tile_size=[32,32],method='Lanczos resize; opaque diffuse; exact UV clipping at4x4 tile boundaries',tiles=records)
    (output/'tiles.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args();prepare(a.source,a.output)
