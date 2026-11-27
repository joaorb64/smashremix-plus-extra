"""Read-only continuous seven-motion ground study with native world physics external.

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
from scripts.subzero.native_specials import triangles,multiply,transform
from scripts.subzero.motion_data import SLOTS
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.blitz_humanoid.animation import unpack_pose
from scripts.subzero.native_specials import local
GRABS=SLOTS


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def render(rows,path,axes,low,high,label,size=560,early_z=True):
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
        region=zbuffer[y0:y1+1,x0:x1+1]
        # Preserve original draw order and every submitted face. Skip only a
        # triangle whose ENTIRE bounding rectangle is already nearer opaque
        # depth. The epsilon covers the existing barycentric edge allowance.
        depth_values=points[:,depth];epsilon=float(np.ptp(depth_values))*3e-8+1e-6
        if early_z and float(depth_values.max())+epsilon<float(region.min()):continue
        yy,xx=np.mgrid[y0:y1+1,x0:x1+1];xx=xx+.5;yy=yy+.5
        u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den
        v=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den;w=1-u-v
        z=u*points[0,depth]+v*points[1,depth]+w*points[2,depth]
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
    draw.text((12,size-30),'Packed ninja gait; native world movement omitted',fill=(200,210,225));draw.text((12,size-16),'RGBA16 nearest / Z buffer; native VI/gameplay pending',fill=(180,195,210));image.save(path)
    return margin


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--study-dir',type=Path,required=True);ap.add_argument('--output-dir',type=Path,required=True)
    ap.add_argument('--sequence',choices=('contacts','all',*GRABS),required=True);ap.add_argument('--view',choices=('front','side'),default='side');ap.add_argument('--step',type=int,default=2);ap.add_argument('--audit',type=Path);args=ap.parse_args()
    if args.step<1:raise ValueError('Positive sampling step required')
    args.output_dir=args.output_dir.resolve()
    if args.output_dir.exists():raise FileExistsError('Preserve earlier actual native preview evidence')
    study=args.study_dir.resolve();stage=ROOT/'extra_characters/SubZero';manifest=json.loads((stage/'export-manifest.json').read_text(encoding='utf-8'));author=json.loads((study/'authoring.json').read_text(encoding='utf-8'));audit_path=(args.audit or study/'source-native-motion-audit.json').resolve();audit=json.loads(audit_path.read_text(encoding='utf-8'))
    if not audit['pass_all']or audit['source_sha256']!=author['candidate_sha256']or audit['actual_native_faces']!=741 or sha(Path(author['candidate']))!=author['candidate_sha256']:raise ValueError('Qualified same-source seven-motion source/native proof required')
    payload_hashes={slot:sha(study/'animations'/f'{slot}.bin')for slot in SLOTS}
    if any(payload_hashes[slot]!=author['actions'][slot]['sha256']for slot in SLOTS):raise ValueError('Actual candidate native payload changed after source proof')
    before=author['baseline64_files']
    if any(sha(stage/n)!=h for n,h in before.items()):raise ValueError('Protected canonical source changed')
    profile=json.loads((ROOT/'extra_characters/SubZero/profile.json').read_text(encoding='utf-8'))
    f=MF.load(stage/'main.bin',stage/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    detail=f.details['hi'];joints=detail['joints'];geo,unused=MF.decode_model(f,joints,detail['mobjs'],[(j.index,j.dl)for j in joints]);expected=Counter();actual=Counter()
    for j in joints:
        if j.dl is None or f.char[j.dl]==0xDF:continue
        expected.update((j.index,tuple((tuple(p),tuple(c))for p,c in tri))for tri in triangles(f.char,j.dl,profile['donor']['character']['table_head']))
    for tri in geo.tris:actual[(tri.joint,tuple((tuple(c[1]),tuple(c[4]))for c in tri.corners))]+=1
    if actual!=expected or len(geo.tris)!=741:raise ValueError('Actual741face native decoder/walker mismatch')
    textures={};materials={}
    for key,desc in geo.materials.items():
        if not desc['tex_on']:materials[key]=None;continue
        width,height=MF.texture_dimensions(desc['size'],desc['wrap']);fmt,siz=desc['tile'];offset=desc['img']
        if (fmt,siz)!=(0,2)or offset is None or not 1<=width*height<=2048:raise ValueError('Unexpected actual native RGBA16 texture')
        materials[key]=MF.decode_texture(f.char,offset,fmt,siz,width,height,desc['pal']);textures[offset]=dict(offset=offset,width=width,height=height,sha256=hashlib.sha256(f.char[offset:offset+width*height*2]).hexdigest())
    expected_tiles={t['offset']:t for t in manifest['model']['textures']}
    if len(textures)!=32 or set(textures)!=set(expected_tiles):raise ValueError('Expected32 original MK4 diffuse tiles')
    for offset,row in textures.items():
        if any(row[k]!=expected_tiles[offset][k] for k in ('width','height','sha256')):raise ValueError('Actual selected diffuse pixels changed')
    if sha(stage/'character.bin')!=manifest['model']['character_sha256']:raise ValueError('Actual selected blue MK4 model changed')
    actor_size=next(iter(author['motion_tuning'].values()))['default_actor_size'];specs=author['motion_tuning'];tracks_by_slot={slot:decode_tracks((study/'animations'/f'{slot}.bin').read_bytes(),26)for slot in SLOTS}
    def body_world(slot,tick):
        tracks=tracks_by_slot[slot]
        result=[]
        for j in profile['joints']:
            m=local(unpack_pose(tracks[j['index']].sample(tick)));result.append(m if j['parent']is None else multiply(result[j['parent']],m))
        return result
    def rows_at(slot,tick):
        matrices=body_world(slot,tick);rows=[]
        for tri in geo.tris:
            points=[tuple(actor_size*v for v in transform(matrices[src],p))for src,p,n,st,rgba in tri.corners]
            rows.append((points,[c[4]for c in tri.corners],[(c[3][0]-tri.tile_ul[0],c[3][1]-tri.tile_ul[1])for c in tri.corners],materials[tri.material]))
        return rows
    def cloud_digest(rows):return hashlib.sha256(np.asarray([p for points,*unused in rows for p in points],dtype='>f8').tobytes()).hexdigest()
    low=np.full(3,np.inf);high=np.full(3,-np.inf);pose_clouds={}
    for slot,row in specs.items():
        for tick in range(row['duration_ticks']+1):
            rows=rows_at(slot,tick);cloud=np.asarray([p for points,*unused in rows for p in points]);low=np.minimum(low,cloud.min(0));high=np.maximum(high,cloud.max(0));pose_clouds[(slot,tick)]=cloud_digest(rows)
    args.output_dir.mkdir(parents=True,exist_ok=True);records=[]
    def contact_ticks(slot):
        row=specs[slot];end=row['duration_ticks']
        if slot=='RUN':return [0,2,4,9,14,19,end]
        if slot=='DASH':return [0,4,8,10,14,16,end]
        if slot=='RUN_BRAKE':return [0,4,6,10,15,20,end]
        if slot=='TURN':return [0,2,3,4,5,8,end]
        period=row['period'];return sorted({round(v)for v in(0,period/4,period/2,3*period/4,period,1.5*period,end)})
    if args.sequence=='all':
        if args.step!=1:raise ValueError('The full family manifest preserves every native tick')
        timeline=[(slot,t)for slot in SLOTS for t in range(specs[slot]['duration_ticks']+1)]
    elif args.sequence=='contacts':timeline=[(s,t)for s in SLOTS for t in contact_ticks(s)]
    else:
        end=specs[args.sequence]['duration_ticks'];ticks=list(range(0,end+1,args.step))
        if ticks[-1]!=end:ticks.append(end)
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
        path=(args.output_dir/f'frame-{order:03}.png').resolve();margin=render(rows,path,axes,low,high,f'Sub-Zero native {slot} {tick} / {args.view}')
        records.append(dict(frame=order if args.sequence in('contacts','all')else tick,sequence_tick=order if args.sequence in('contacts','all')else tick,action=slot,slot=slot,source_frame=tick,image=str(path),sha256=sha(path),margin_pixels=margin))
    repeat_path=args.output_dir/'repeat-first.png';slot,tick=timeline[0]
    render(rows_at(slot,tick),repeat_path,axes,low,high,f'Sub-Zero native {slot} {tick} / {args.view}',early_z=False)
    if sha(repeat_path)!=records[0]['sha256']:raise ValueError('Repeated actual packed render bytes differ')
    if any(sha(stage/n)!=h for n,h in before.items()):raise ValueError('Packed review changed matched source/export')
    if any(sha(study/'animations'/f'{slot}.bin')!=expected for slot,expected in payload_hashes.items()):raise ValueError('Native payload changed during render')
    report=dict(source=author['candidate'],source_sha256=author['candidate_sha256'],model_sha256=manifest['model']['character_sha256'],source_fps=60,sequence=args.sequence,view=args.view,records=records,
        actual_native_faces=741,original_rgba16_tiles=list(textures.values()),fixed_camera_over_complete_source_sequence=True,camera_cloud_bounds=dict(min=low.tolist(),max=high.tolist()),minimum_evaluated_vertex_margin_pixels=min(r['margin_pixels']for r in records),
        repeated_pose_clouds=repeat_clouds,repeat_first_png_sha256=sha(repeat_path),conservative_early_z_first_frame_matches_original_raster=True,all_managed_input_files_unchanged=True,
        source_audit_path=str(audit_path),source_audit_sha256=sha(audit_path),native_payload_sha256=payload_hashes,
        source_saved=False,native_world_motion_omitted=True,live_gameplay_verified=False,meaning='Actual blue MK4741-face ground motions, UV/RGBA16: native world movement and command scripts remain external; modelroot0 and pelvis horizontal carry fixed; source and packed side cameras have opposite horizontal headings; native VI/gameplay omitted')
    (args.output_dir/'preview-manifest.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(images=len(records),actual_native_faces=741,minimum_margin_pixels=report['minimum_evaluated_vertex_margin_pixels'])))


if __name__=='__main__':main()
