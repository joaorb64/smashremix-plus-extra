"""Decode/project the actual native basketball geometry and RGBA16 surface."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import target


def decode(data):
    display=target(data,0);cache=[];triangles=[];texture=None;dimensions=None
    for address in range(display,len(data)-7,8):
        a,b=struct.unpack_from('>II',data,address);op=a>>24
        if op==1:
            count=(a>>12)&255;vertices=target(data,address+4)
            if not 1<=count<=30 or vertices+count*16>len(data):raise ValueError('Native ball vertex cache outside resource')
            cache=[(struct.unpack_from('>hhh',data,vertices+i*16),struct.unpack_from('>hh',data,vertices+i*16+8)) for i in range(count)]
        elif op==5:
            ids=[(a>>shift)&255 for shift in (16,8,0)]
            if any(v%2 or v//2>=len(cache) for v in ids):raise ValueError('Native ball triangle outside cache')
            triangles.append([cache[v//2] for v in ids])
        elif op==0xFD:texture=target(data,address+4)
        elif op==0xF2 and not b>>24:dimensions=(((b>>12)&4095)//4+1,(b&4095)//4+1)
        elif op==0xDF:break
        elif op not in (0xE7,0xD7,0xD9,0xFC,0xE3,0xE2,0xF5,0xE6,0xF3,0xF2):raise ValueError('Unexpected ball display command')
    else:raise ValueError('Native ball display has no End')
    if texture is None or not dimensions:raise ValueError('Actual native ball RGBA16 texture missing')
    w,h=dimensions
    if w*h*2>4096 or texture+w*h*2>len(data):raise ValueError('Native ball texture outside resource/TMEM')
    pixels=[]
    for value in struct.unpack_from('>'+str(w*h)+'H',data,texture):
        pixels.append((round(((value>>11)&31)*255/31),round(((value>>6)&31)*255/31),round(((value>>1)&31)*255/31)))
    return triangles,dict(width=w,height=h,pixels=pixels,offset=texture)


def main():
    from PIL import Image,ImageDraw
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'extra_characters/Rodman/basketball.bin')
    p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    data=args.source.read_bytes();triangles,texture=decode(data)
    points=[xyz for tri in triangles for xyz,uv in tri];low=[min(p[i] for p in points) for i in range(3)];high=[max(p[i] for p in points) for i in range(3)]
    image=Image.new('RGB',(720,350),(20,26,39));draw=ImageDraw.Draw(image);pix=image.load();scale=2.8
    draw.text((14,12),'Actual native Rodman basketball / original mesh and RGBA16 seams',fill=(235,240,248))
    for panel,axis,label in ((0,0,'World XY / gameplay plane'),(1,2,'World ZY / side')):
        origin=(panel*360+180,184);zbuffer=[-math.inf]*(360*290)
        draw.text((panel*360+20,42),label,fill=(190,210,231))
        depth=2 if axis==0 else 0
        for tri in triangles:
            projected=[(origin[0]+xyz[axis]*scale,origin[1]-xyz[1]*scale) for xyz,uv in tri]
            (ax,ay),(bx,by),(cx,cy)=projected;den=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
            if abs(den)<1e-6:continue
            for y in range(max(60,math.floor(min(v[1] for v in projected))),min(319,math.ceil(max(v[1] for v in projected)))+1):
                for x in range(max(panel*360,math.floor(min(v[0] for v in projected))),min(panel*360+359,math.ceil(max(v[0] for v in projected)))+1):
                    wa=((by-cy)*(x+.5-cx)+(cx-bx)*(y+.5-cy))/den
                    wb=((cy-ay)*(x+.5-cx)+(ax-cx)*(y+.5-cy))/den;wc=1-wa-wb
                    if min(wa,wb,wc)<-1e-6:continue
                    z=sum(weight*corner[0][depth] for weight,corner in zip((wa,wb,wc),tri));index=(y-40)*360+x-panel*360
                    if z<=zbuffer[index]:continue
                    zbuffer[index]=z
                    s,t=[sum(weight*corner[1][i] for weight,corner in zip((wa,wb,wc),tri)) for i in range(2)]
                    tx=min(texture['width']-1,max(0,int(s/32)));ty=min(texture['height']-1,max(0,int(t/32)))
                    pix[x,y]=texture['pixels'][ty*texture['width']+tx]
    draw.text((14,328),f'{len(triangles)} source triangles; bounds {tuple(low)} to {tuple(high)}; no gameplay evidence',fill=(190,210,231))
    args.output.parent.mkdir(parents=True,exist_ok=True);image.save(args.output)
    args.output.with_suffix('.json').write_text(json.dumps(dict(source=str(args.source.resolve()),source_sha256=hashlib.sha256(data).hexdigest(),
        triangles=len(triangles),bounds=dict(min=low,max=high),texture=dict(width=texture['width'],height=texture['height']),
        world_views=['XY','ZY'],gameplay_evidence=False),indent=2)+'\n')
    print(json.dumps(dict(output=str(args.output),triangles=len(triangles),bounds=[low,high])))


if __name__=='__main__':main()
