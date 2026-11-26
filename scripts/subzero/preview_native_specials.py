"""Actual selected MK4 packed RSP/UV/RGBA16 and decoded physical-special review.

Uses the existing deterministic model_files decoder and independently compares
all faces with Sub-Zero's strict display walker. Orthographic raw unlit color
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
from scripts.subzero.native_specials import triangles as display_triangles,worlds,transform
from scripts.subzero_pipeline import validate

SAMPLES=(('SLIDE_GROUND',12),('SLIDE_AIR_WHIFF',10),('USP_GROUND',10),('USP_AIR',10),('FALL_SPECIAL',0),('LANDING_SPECIAL',3))


def render(rows,path,axes,label,size=560):
    horizontal,vertical,depth=axes;cloud=np.array([p for points,unused,unused2,unused3 in rows for p in points]);low=cloud.min(0);high=cloud.max(0);center=(low+high)/2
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
    stage=args.stage;manifest=validate(stage);profile=json.loads((ROOT/'extra_characters/SubZero/profile.json').read_text())
    before={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in (stage/'character.bin',stage/'main.bin',stage/'subzero.blend',stage/'export-manifest.json')}
    f=MF.load(stage/'main.bin',stage/'character.bin',main_int_head=profile['donor']['main']['table_head'],
        main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    detail=f.details['hi'];joints=detail['joints'];dls=[(j.index,j.dl)for j in joints];geo,unused=MF.decode_model(f,joints,detail['mobjs'],dls)
    expected=Counter();actual=Counter()
    for j in joints:
        if j.dl is None or f.char[j.dl]==0xDF:continue
        expected.update((j.index,tuple((tuple(p),tuple(c))for p,c in tri))for tri in display_triangles(f.char,j.dl,profile['donor']['character']['table_head']))
    for tri in geo.tris:actual[(tri.joint,tuple((tuple(c[1]),tuple(c[4]))for c in tri.corners))]+=1
    if actual!=expected or len(geo.tris)!=741:raise ValueError('Existing native decoder differs from strict actual741face walker')
    textures={};materials={}
    for key,desc in geo.materials.items():
        if desc['tex_on']:
            width,height=MF.texture_dimensions(desc['size'],desc['wrap']);fmt,siz=desc['tile'];offset=desc['img']
            if (fmt,siz)!=(0,2) or offset is None or not 1<=width*height<=2048:raise ValueError('Unexpected actual source native RGBA16 texture')
            image=MF.decode_texture(f.char,offset,fmt,siz,width,height,desc['pal']);textures[offset]=dict(offset=offset,width=width,height=height,
                rgba16_sha256=hashlib.sha256(f.char[offset:offset+width*height*2]).hexdigest());materials[key]=image
        else:materials[key]=None
    expected_tiles={t['offset']:t for t in manifest['model']['textures']}
    if set(textures)!=set(expected_tiles) or len(textures)!=32:raise ValueError('Expected all32 exact original source diffuse tiles')
    for offset,tile in textures.items():
        ref=expected_tiles[offset]
        if (tile['width'],tile['height'],tile['rgba16_sha256'])!=(ref['width'],ref['height'],ref['sha256']):raise ValueError('Actual native texture differs from source tile')
    args.output_dir.mkdir(parents=True,exist_ok=True);views={}
    for slot,tick in SAMPLES:
        matrices=worlds(profile,(stage/'animations'/(slot+'.bin')).read_bytes(),tick);size=manifest['special_geometry']['default_actor_size'];rows=[]
        for tri in geo.tris:
            points=[tuple(size*v for v in transform(matrices[src],p))for src,p,n,st,rgba in tri.corners]
            rows.append((points,[c[4]for c in tri.corners],[(c[3][0]-tri.tile_ul[0],c[3][1]-tri.tile_ul[1])for c in tri.corners],materials[tri.material]))
        for view,axes in [('front',(0,1,2)),('side',(2,1,0))]:
            name=f'{slot.lower()}-{tick}-{view}';views[name]=render(rows,args.output_dir/(name+'.png'),axes,f'Sub-Zero actual native {slot} {tick} / {view}')
    for path in (stage/'character.bin',stage/'main.bin',stage/'subzero.blend',stage/'export-manifest.json'):
        if hashlib.sha256(path.read_bytes()).hexdigest()!=before[path.name]:raise ValueError('Read-only packed review changed stage')
    report=dict(stage=str(stage),source_sha256=manifest['source_blend_sha256'],model_sha256=manifest['files']['character.bin']['sha256'],strict_native_faces_exact=741,
        original_rgba16_tiles=list(textures.values()),views=views,live_gameplay_verified=False,
        limitations='Actor-only decoded FK; nearest raw RGBA16 and unlit vertex colors, no native VI/filter/lighting, victim or world trajectory simulation')
    (args.output_dir/'native-review.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(views=len(views),actual_native_faces=741,original_texture_tiles=len(textures))))


if __name__=='__main__':main()
