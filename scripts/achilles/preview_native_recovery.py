"""Actual packed RSP/UV/RGBA16 and decoded recovery/throw pose review.

Uses the existing deterministic model_files decoder and independently compares
all faces with Achilles' strict display walker. Orthographic raw unlit color
with nearest texture samples and per-pixel depth; no emulator/VI/world/victim.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.achilles.native_audit import display_triangles,worlds,transform
from scripts.achilles.signature_pipeline import validate
from scripts.achilles.recovery_data import RECOVERY

SAMPLES=(('USP_GROUND',10),('USP_AIR',10),('FALL_SPECIAL',0),('LANDING_SPECIAL',3),
    ('GRAB',6),('GRAB_PULL',6),('GRAB_WAIT',0),('THROW_F',16),('THROW_B',18))


def render(rows,path,axes,label,size=560,bounds=None):
    horizontal,vertical,depth=axes;cloud=np.array([p for points,unused,unused2,unused3 in rows for p in points]);low,high=(cloud.min(0),cloud.max(0)) if bounds is None else bounds;center=(low+high)/2
    pixels=np.zeros((size,size,3),np.uint8);pixels[:]=(29,36,47);zbuffer=np.full((size,size),-np.inf)
    scale=min((size-80)/max(high[horizontal]-low[horizontal],1),(size-110)/max(high[vertical]-low[vertical],1))
    for points,colors,uv,image in rows:
        points=np.array(points);colors=np.array(colors,dtype=float);uv=np.array(uv,dtype=float)
        xy=np.column_stack((size/2+(points[:,horizontal]-center[horizontal])*scale,size/2+12-(points[:,vertical]-center[vertical])*scale))
        x0=max(0,int(np.floor(xy[:,0].min())));x1=min(size-1,int(np.ceil(xy[:,0].max())))
        y0=max(0,int(np.floor(xy[:,1].min())));y1=min(size-1,int(np.ceil(xy[:,1].max())))
        if x1<x0 or y1<y0:continue
        a,b,c=xy;den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(den)<1e-10:continue
        yy,xx=np.mgrid[y0:y1+1,x0:x1+1];xx=xx+.5;yy=yy+.5
        u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den
        v=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den;w=1-u-v
        z=u*points[0,depth]+v*points[1,depth]+w*points[2,depth];region=zbuffer[y0:y1+1,x0:x1+1]
        mask=(u>=-1e-8)&(v>=-1e-8)&(w>=-1e-8)&(z>=region)
        rgba=u[...,None]*colors[0]+v[...,None]*colors[1]+w[...,None]*colors[2]
        if image is not None:
            st=u[...,None]*uv[0]+v[...,None]*uv[1]+w[...,None]*uv[2]
            x=np.clip(np.floor(st[...,0]).astype(int),0,image.shape[1]-1);y=np.clip(np.floor(st[...,1]).astype(int),0,image.shape[0]-1)
            rgba=rgba*image[y,x]/255
        mask&=rgba[...,3]>=128;region[mask]=z[mask]
        color=np.clip(np.rint(rgba[...,:3]),0,255).astype(np.uint8);pixels[y0:y1+1,x0:x1+1][mask]=color[mask]
    image=Image.fromarray(pixels);draw=ImageDraw.Draw(image);draw.text((12,10),label,fill=(240,245,255))
    draw.text((12,size-30),'Packed geometry + UV/RGBA16; actor only',fill=(200,210,225));draw.text((12,size-16),'Nearest sample / Z buffer; native VI/gameplay pending',fill=(180,195,210));image.save(path)
    return dict(image=str(path.resolve()),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bounds=dict(min=low.tolist(),max=high.tolist()),triangles=len(rows))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--stage',type=Path,required=True);ap.add_argument('--output-dir',type=Path,required=True);args=ap.parse_args()
    stage=args.stage;manifest=validate(stage);profile=json.loads((ROOT/'extra_characters/Achilles/profile.json').read_text())
    before={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in (stage/'character.bin',stage/'main.bin',stage/'achilles.blend',stage/'source-manifest.json')}
    f=MF.load(stage/'main.bin',stage/'character.bin',main_int_head=profile['donor']['main']['table_head'],
        main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    detail=f.details['hi'];joints=detail['joints'];dls=[(j.index,j.dl)for j in joints];geo,unused=MF.decode_model(f,joints,detail['mobjs'],dls)
    expected=Counter();actual=Counter()
    for j in joints:
        if j.dl is None or f.char[j.dl]==0xDF:continue
        expected.update((j.index,tuple((tuple(p),tuple(c))for p,c in tri))for tri in display_triangles(f.char,j.dl,profile['donor']['character']['table_head']))
    for tri in geo.tris:actual[(tri.joint,tuple((tuple(c[1]),tuple(c[4]))for c in tri.corners))]+=1
    if actual!=expected or len(geo.tris)!=2383:raise ValueError('Existing native decoder differs from strict actual2383face walker')
    textures={};materials={}
    for key,desc in geo.materials.items():
        if desc['tex_on']:
            width,height=MF.texture_dimensions(desc['size'],desc['wrap']);fmt,siz=desc['tile'];offset=desc['img']
            if (fmt,siz,width,height)!=(0,2,32,32) or offset is None:raise ValueError('Unexpected actual baseline native texture')
            image=MF.decode_texture(f.char,offset,fmt,siz,width,height,desc['pal']);textures[offset]=dict(offset=offset,width=width,height=height,
                rgba16_sha256=hashlib.sha256(f.char[offset:offset+width*height*2]).hexdigest());materials[key]=image
        else:materials[key]=None
    if len(textures)!=16:raise ValueError('Expected all16 original native source diffuse tiles')
    args.output_dir.mkdir(parents=True,exist_ok=True);views={};anchors=[]
    for slot,tick in SAMPLES:
        matrices=worlds(profile,(stage/'animations'/(slot+'.bin')).read_bytes(),tick);size=manifest['geometry']['default_actor_size'];rows=[]
        for tri in geo.tris:
            points=[tuple(size*v for v in transform(matrices[src],p))for src,p,n,st,rgba in tri.corners]
            rows.append((points,[c[4]for c in tri.corners],[(c[3][0]-tri.tile_ul[0],c[3][1]-tri.tile_ul[1])for c in tri.corners],materials[tri.material]))
        if slot in ('GRAB','GRAB_PULL','GRAB_WAIT','THROW_F','THROW_B'):
            hand=transform(matrices[6],(0,0,0));heavy=transform(matrices[25],(0,0,0))
            anchors.append(dict(slot=slot,tick=tick,actual_hand_L_native=list(hand),original_helper29_native=list(heavy),
                hand_to_helper29_native=sum((a-b)**2 for a,b in zip(hand,heavy))**.5,
                actual_native_rule='Victim root position = full captor hand matrix * (-victim TransN local * victim TopN scale); actor TopN/facing/size supplied by native matrix builder',
                victim_mesh_or_motion_composited=False))
        for view,axes in [('front',(0,1,2)),('side',(2,1,0))]:
            name=f'{slot.lower()}-{tick}-{view}';views[name]=render(rows,args.output_dir/(name+'.png'),axes,f'Achilles actual native {slot} {tick} / {view}')
    for path in (stage/'character.bin',stage/'main.bin',stage/'achilles.blend',stage/'source-manifest.json'):
        if hashlib.sha256(path.read_bytes()).hexdigest()!=before[path.name]:raise ValueError('Read-only packed review changed stage')
    report=dict(stage=str(stage),source_sha256=manifest['blend_sha256'],model_sha256=manifest['character_sha256'],strict_native_faces_exact=2383,
        original_rgba16_tiles=list(textures.values()),actor_attachment_guides=anchors,views=views,live_gameplay_verified=False,
        limitations='Actor-only decoded FK; nearest raw RGBA16 and unlit vertex colors, no native VI/filter/lighting, victim or world trajectory simulation')
    (args.output_dir/'native-review.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(views=len(views),actual_native_faces=2383,original_texture_tiles=len(textures))))


if __name__=='__main__':main()
