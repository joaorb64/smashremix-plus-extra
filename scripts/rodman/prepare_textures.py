"""Preserve genuine head views and make small opaque native texture derivatives."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.rodman.decode_heads import decode,SOURCE_SHA256


def fill_background(image):
    # Extend the photographed silhouette into unused pixels, rather than put
    # sprite transparency holes through the separately authored 3D head.
    pixels=image.convert('RGBA');points=[(x,y,pixels.getpixel((x,y)))
        for y in range(pixels.height) for x in range(pixels.width) if pixels.getpixel((x,y))[3]]
    for y in range(pixels.height):
        for x in range(pixels.width):
            if pixels.getpixel((x,y))[3]==0:
                _,_,value=min(points,key=lambda p:(x-p[0])**2+(y-p[1])**2)
                pixels.putpixel((x,y),value)
    return pixels.resize((32,64),Image.Resampling.NEAREST)


def prepare(source,output):
    output.mkdir(parents=True,exist_ok=True)
    records=decode((source/'IMG_HDS9.IMG').read_bytes())
    reference=output/'head_reference';reference.mkdir(exist_ok=True)
    report={}
    for name,(image,metadata) in sorted(records.items()):
        image.save(reference/f'{name}.png')
        report[name]=dict(**metadata,rgba_sha256=hashlib.sha256(image.tobytes()).hexdigest())
    for label,name in (('front','RODCLR2'),('side','RODMAN3'),('back','RODMAN1')):
        fill_background(records[name][0]).save(output/f'head_{label}.png')
    # Original lettering, not an extracted uniform texture. Number91 is verified
    # by the Bulls' own history page; source PLYRAT assigns the Chicago palette.
    for label,word in (('jersey_front','BULLS'),('jersey_back','RODMAN')):
        canvas=Image.new('RGBA',(32,64),(187,12,34,255));draw=ImageDraw.Draw(canvas)
        box=draw.textbbox((0,0),word);width=box[2]-box[0]
        # Pillow's bundled font keeps the editable source reproducible without
        # machine fonts; narrow glyphs are rendered first then resized to fit.
        lettering=Image.new('RGBA',(max(width,1),12),(187,12,34,255))
        ImageDraw.Draw(lettering).text((0,-1),word,fill='white',stroke_width=0)
        canvas.alpha_composite(lettering.resize((28,10),Image.Resampling.NEAREST),(2,8))
        numbers=Image.new('RGBA',(18,14),(187,12,34,255))
        ImageDraw.Draw(numbers).text((0,-1),'91',fill='white',stroke_width=1,stroke_fill='black')
        canvas.alpha_composite(numbers.resize((24,30),Image.Resampling.NEAREST),(4,24))
        canvas.save(output/f'{label}.png')
    manifest=dict(schema='rodman-head-derivatives-v1',container_sha256=SOURCE_SHA256,
        origin='Midway NBA Hangtime archived IMG; exact shipping revision not established',
        body_geometry='new original athlete geometry; not extracted from Hangtime',
        applied_views={'front':'RODCLR2','side':'RODMAN3','back':'RODMAN1'},
        runtime_derivative='nearest opaque silhouette extension to32x64; original pixels preserved in head_reference',
        records=report)
    (output/'head-source.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args();prepare(a.source,a.output)
