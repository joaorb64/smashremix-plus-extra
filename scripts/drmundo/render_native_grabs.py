"""Read-only continuous packed classic grab studies with one full-bank camera.

This uses actual native RSP vertices, UVs and RGBA16 tiles, decoded owned clips
and a depth buffer. It omits victim/world motion and native VI presentation.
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
from scripts.drmundo.native_recovery import triangles,worlds,transform
from scripts.drmundo.grab_data import GRABS
from scripts.drmundo.signature_data import artifact_digest
from scripts.drmundo.recovery_data import BASELINE_MODEL


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def render(rows,path,axes,low,high,label,size=560):
    horizontal,vertical,depth=axes;center=(low+high)/2
    scale=min((size-80)/max(high[horizontal]-low[horizontal],1),(size-110)/max(high[vertical]-low[vertical],1))
    pixels=np.full((size,size,3),(29,36,47),np.uint8);zbuffer=np.full((size,size),-np.inf);projected=[]
    for points,colors,uv,texture in rows:
        points=np.asarray(points);colors=np.asarray(colors,float);uv=np.asarray(uv,float)
        xy=np.column_stack((size/2+(points[:,horizontal]-center[horizontal])*scale,size/2+12-(points[:,vertical]-center[vertical])*scale));projected.extend(xy)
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
        if texture is not None:
            st=u[...,None]*uv[0]+v[...,None]*uv[1]+w[...,None]*uv[2]
            x=np.clip(np.floor(st[...,0]).astype(int),0,texture.shape[1]-1);y=np.clip(np.floor(st[...,1]).astype(int),0,texture.shape[0]-1)
            rgba=rgba*texture[y,x]/255
        mask&=rgba[...,3]>=128;region[mask]=z[mask]
        color=np.clip(np.rint(rgba[...,:3]),0,255).astype(np.uint8);pixels[y0:y1+1,x0:x1+1][mask]=color[mask]
    projected=np.asarray(projected);margin=float(min(projected[:,0].min(),projected[:,1].min(),size-projected[:,0].max(),size-projected[:,1].max()))
    if margin<20:raise ValueError('Actual packed vertices violate fixed20px framing: '+str(margin))
    image=Image.fromarray(pixels);draw=ImageDraw.Draw(image);draw.text((12,10),label,fill=(240,245,255))
    draw.text((12,size-30),'Actual packed actor only; victim/world omitted',fill=(200,210,225));draw.text((12,size-16),'RGBA16 nearest / Z buffer; native VI/gameplay pending',fill=(180,195,210));image.save(path)
    return margin


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--study-dir',type=Path,required=True);ap.add_argument('--output-dir',type=Path,required=True)
    ap.add_argument('--sequence',choices=('contacts',*GRABS),required=True);ap.add_argument('--view',choices=('front','side'),default='side');ap.add_argument('--step',type=int,default=2);args=ap.parse_args()
    if args.step<1:raise ValueError('Positive sampling step required')
    study=args.study_dir.resolve();stage=ROOT/'extra_characters/DrMundo';manifest=json.loads((stage/'source-manifest.json').read_text());author=json.loads((study/'authoring.json').read_text());proof=json.loads((study/'packed-grab-evidence.json').read_text())
    if not proof['pass_all']:raise ValueError('Strict savedsource/native audit required')
    source=study.with_suffix('.blend')
    if sha(source)!=author['candidate_sha256']:raise ValueError('Saved source identity changed')
    before={n:sha(stage/n)for n in author['baseline223_files']}
    if any(artifact_digest(n,(stage/n).read_bytes())!=h for n,h in author['baseline223_files'].items()):raise ValueError('Protected223files changed')
    profile=json.loads((stage/'profile.json').read_text())
    f=MF.load(stage/'main.bin',stage/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    detail=f.details['hi'];joints=detail['joints'];geo,unused=MF.decode_model(f,joints,detail['mobjs'],[(j.index,j.dl)for j in joints]);expected=Counter();actual=Counter()
    for j in joints:
        if j.dl is None or f.char[j.dl]==0xDF:continue
        expected.update((j.index,tuple((tuple(p),tuple(c))for p,c in tri))for tri in triangles(f.char,j.dl,profile['donor']['character']['table_head']))
    for tri in geo.tris:actual[(tri.joint,tuple((tuple(c[1]),tuple(c[4]))for c in tri.corners))]+=1
    if actual!=expected or len(geo.tris)!=5295:raise ValueError('Actual5295face native decoder/walker mismatch')
    textures={};materials={}
    for key,desc in geo.materials.items():
        if not desc['tex_on']:materials[key]=None;continue
        width,height=MF.texture_dimensions(desc['size'],desc['wrap']);fmt,siz=desc['tile'];offset=desc['img']
        if (fmt,siz)!=(0,2)or offset is None or not 1<=width*height<=2048:raise ValueError('Unexpected actual native RGBA16 texture')
        materials[key]=MF.decode_texture(f.char,offset,fmt,siz,width,height,desc['pal']);textures[offset]=dict(offset=offset,width=width,height=height,sha256=hashlib.sha256(f.char[offset:offset+width*height*2]).hexdigest())
    if len(textures)!=16 or sha(stage/'character.bin')!=BASELINE_MODEL:raise ValueError('Actual classic5295body/16source textures changed')
    actor_size=proof['geometry']['default_actor_size'];tracks={s:(study/'animations'/(s+'.bin')).read_bytes()for s in GRABS}
    if any(sha(study/'animations'/(s+'.bin'))!=author['actions'][s]['sha256']for s in GRABS):raise ValueError('Actual new BIN identity changed')
    def rows_at(slot,tick):
        matrices=worlds(profile,tracks[slot],tick);rows=[]
        for tri in geo.tris:
            points=[tuple(actor_size*v for v in transform(matrices[src],p))for src,p,n,st,rgba in tri.corners]
            rows.append((points,[c[4]for c in tri.corners],[(c[3][0]-tri.tile_ul[0],c[3][1]-tri.tile_ul[1])for c in tri.corners],materials[tri.material]))
        return rows
    def cloud_digest(rows):return hashlib.sha256(np.asarray([p for points,*unused in rows for p in points],dtype='>f8').tobytes()).hexdigest()
    low=np.full(3,np.inf);high=np.full(3,-np.inf);pose_clouds={}
    for slot,row in GRABS.items():
        for tick in range(row['duration']+1):
            rows=rows_at(slot,tick);cloud=np.asarray([p for points,*unused in rows for p in points]);low=np.minimum(low,cloud.min(0));high=np.maximum(high,cloud.max(0));pose_clouds[(slot,tick)]=cloud_digest(rows)
    args.output_dir.mkdir(parents=True,exist_ok=True);records=[]
    if args.sequence=='contacts':timeline=[('GRAB',0),('GRAB',10),('GRAB',14),('GRAB',26),('GRAB_PULL',0),('GRAB_PULL',18),('THROW_F',0),('THROW_F',20),('THROW_F',44),('THROW_B',0),('THROW_B',22),('THROW_B',48)]
    else:
        ticks=list(range(0,GRABS[args.sequence]['duration']+1,args.step))
        if ticks[-1]!=GRABS[args.sequence]['duration']:ticks.append(GRABS[args.sequence]['duration'])
        timeline=[(args.sequence,t)for t in ticks]
    axes=(0,1,2)if args.view=='front'else(2,1,0)
    repeat_clouds=[]
    for slot,tick in [*reversed(timeline),*timeline]:
        actual=cloud_digest(rows_at(slot,tick));expected=pose_clouds[(slot,tick)]
        if actual!=expected:raise ValueError('Repeated packed pose cloud differs: '+str(tick))
        repeat_clouds.append(dict(tick=tick,sha256=actual))
    for order,(slot,tick)in enumerate(timeline):
        rows=rows_at(slot,tick)
        if cloud_digest(rows)!=pose_clouds[(slot,tick)]:raise ValueError('Render-time packed cloud differs')
        path=(args.output_dir/f'frame-{order:03}.png').resolve();margin=render(rows,path,axes,low,high,f'Classic Mundo native {slot} {tick} / {args.view}')
        records.append(dict(frame=tick,sequence_tick=tick,action=slot,slot=slot,source_frame=tick,image=str(path),sha256=sha(path),margin_pixels=margin))
    repeat_path=args.output_dir/'repeat-first.png';slot,tick=timeline[0]
    render(rows_at(slot,tick),repeat_path,axes,low,high,f'Classic Mundo native {slot} {tick} / {args.view}')
    if sha(repeat_path)!=records[0]['sha256']:raise ValueError('Repeated actual packed render bytes differ')
    if any(sha(stage/n)!=h for n,h in before.items()):raise ValueError('Packed review changed matched source/export')
    report=dict(source=str(source),source_sha256=author['candidate_sha256'],model_sha256=manifest['character_sha256'],source_fps=60,sequence=args.sequence,view=args.view,records=records,
        actual_native_faces=5295,original_rgba16_tiles=list(textures.values()),fixed_camera_over_all_four_complete_sequences=True,camera_cloud_bounds=dict(min=low.tolist(),max=high.tolist()),minimum_evaluated_vertex_margin_pixels=min(r['margin_pixels']for r in records),
        repeated_pose_clouds=repeat_clouds,repeat_first_png_sha256=sha(repeat_path),all_managed_input_files_unchanged=True,
        source_saved=False,native_world_motion_omitted=True,live_gameplay_verified=False,meaning='Actual classic5295face actor/freeleft grasp/rightheldcleaver; victim/world/nativefacingturn/native VI omitted')
    (args.output_dir/'preview-manifest.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(images=len(records),actual_native_faces=5295,minimum_margin_pixels=report['minimum_evaluated_vertex_margin_pixels'])))


if __name__=='__main__':main()
