"""Project actual installed native bonesaw triangles in world XY and ZY views.

This tiny offline prop inspection reads the relocated native vertex/display
streams. It neither renders a fighter animation nor simulates collision.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import target


def native_triangles(data):
    display=target(data,0);cache=[];triangles=[]
    for address in range(display,len(data)-7,8):
        first,second=struct.unpack_from('>II',data,address);op=first>>24
        if op==1:
            count=(first>>12)&255;vertices=target(data,address+4)
            if not 1<=count<=30 or vertices+count*16>len(data):raise ValueError('Native cache outside projectile')
            cache=[(struct.unpack_from('>hhh',data,vertices+i*16),tuple(data[vertices+i*16+12:vertices+i*16+16])) for i in range(count)]
        elif op==5:
            ids=[(first>>shift)&255 for shift in (16,8,0)]
            if any(i%2 or i//2>=len(cache) for i in ids):raise ValueError('Native triangle outside cache')
            triangles.append([cache[i//2] for i in ids])
        elif op==0xDF:return triangles
        elif op not in (0xE7,0xD7,0xD9,0xFC):raise ValueError('Unexpected native projectile command')
    raise ValueError('Unterminated native projectile')


def main():
    from PIL import Image,ImageDraw,ImageFont
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'extra_characters/DrMundo/bonesaw.bin')
    p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    data=args.source.read_bytes();triangles=native_triangles(data)
    points=[xyz for tri in triangles for xyz,color in tri]
    low=[min(v[i] for v in points) for i in range(3)];high=[max(v[i] for v in points) for i in range(3)]
    width,height=880,340;image=Image.new('RGB',(width,height),(20,26,39));draw=ImageDraw.Draw(image)
    scale=340/max(b-a for a,b in zip(low,high))
    draw.text((18,12),'Actual native Dr. Mundo bonesaw — source geometry / sampled diffuse',fill=(235,240,248))
    for panel,axis,label in ((0,0,'World XY: visible gameplay plane; forward +X'),(1,2,'World ZY: side thickness')):
        origin=(panel*440+220,180)
        draw.line((origin[0]-180,origin[1],origin[0]+180,origin[1]),fill=(55,68,85))
        draw.line((origin[0],origin[1]-120,origin[0],origin[1]+120),fill=(55,68,85))
        depth=2 if axis==0 else 0
        for tri in sorted(triangles,key=lambda t:sum(v[0][depth] for v in t)):
            poly=[(origin[0]+xyz[axis]*scale,origin[1]-xyz[1]*scale) for xyz,color in tri]
            color=tuple(round(sum(v[1][i] for v in tri)/3) for i in range(3))
            draw.polygon(poly,fill=color)
        draw.text((panel*440+18,45),label,fill=(190,210,231))
    draw.text((18,300),f'Native bounds {tuple(low)} to {tuple(high)}; {len(triangles)} actual source faces; no gameplay evidence',fill=(190,210,231))
    args.output.parent.mkdir(parents=True,exist_ok=True);image.save(args.output)
    args.output.with_suffix('.json').write_text(json.dumps(dict(source=str(args.source.resolve()),
        source_sha256=hashlib.sha256(data).hexdigest(),native_triangles=len(triangles),
        bounds=dict(min=low,max=high),world_views=['XY','ZY'],gameplay_evidence=False),indent=2)+'\n')
    print(json.dumps(dict(output=str(args.output),triangles=len(triangles),bounds=[low,high])))


if __name__=='__main__':main()
