"""Read-only ten-clip air study with native world physics external.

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
from scripts.subzero.air_data import SLOTS
from scripts.subzero.air_layout import split_body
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
    draw.text((12,size-30),'Packed air resource; native world travel omitted',fill=(200,210,225));draw.text((12,size-16),'RGBA16 nearest / Z buffer; native VI/gameplay pending',fill=(180,195,210));image.save(path)
    return margin


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing shared lease only')
    p=argparse.ArgumentParser()
    for name in ('study-dir','audit','native-phase','output-dir'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--sequence',choices=('contacts','all',*SLOTS),required=True)
    p.add_argument('--view',choices=('front','side'),default='side')
    args=p.parse_args();study=args.study_dir.resolve();out=args.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve earlier packed previews')
    package=ROOT/'extra_characters/SubZero'
    author=json.loads((study/'authoring.json').read_text(encoding='utf-8'))
    audit=json.loads(args.audit.read_text(encoding='utf-8'))
    phase=json.loads(args.native_phase.read_text(encoding='utf-8'))
    reference_path=study.parent/'reference-v1/reference.json'
    reference=json.loads(reference_path.read_text(encoding='utf-8'))
    source_hash=sha(Path(author['candidate']))
    if not audit['pass_all']or audit['source_sha256']!=source_hash or source_hash!=author['candidate_sha256']or audit['quarter_pose_count']!=958 or audit['hurtbox_rows']!=10538 or sha(args.native_phase)!=author['native_phase_sha256']or not phase['pass_all']or sha(reference_path)!=author['reference_sha256']:
        raise ValueError('Same accepted source/full958/10538/native timing required')
    if any(sha(package/n)!=h for n,h in author['baseline72_files'].items()):raise ValueError('Keep qualified72')
    manifest=json.loads((package/'export-manifest.json').read_text(encoding='utf-8'))
    profile=json.loads((package/'profile.json').read_text(encoding='utf-8'))
    fighter=MF.load(package/'main.bin',package/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    detail=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
    expected,actual=Counter(),Counter()
    for j in detail['joints']:
        if j.dl is None or fighter.char[j.dl]==0xDF:continue
        expected.update((j.index,tuple((tuple(p),tuple(c))for p,c in tri))for tri in triangles(fighter.char,j.dl,profile['donor']['character']['table_head']))
    for tri in geometry.tris:actual[(tri.joint,tuple((tuple(c[1]),tuple(c[4]))for c in tri.corners))]+=1
    if actual!=expected or len(geometry.tris)!=741:raise ValueError('Actual selected741 native face/owner/color inventory differs')
    materials,textures={},{}
    for key,d in geometry.materials.items():
        if not d['tex_on']:materials[key]=None;continue
        width,height=MF.texture_dimensions(d['size'],d['wrap']);fmt,siz=d['tile'];offset=d['img']
        if (fmt,siz)!=(0,2)or offset is None or not 1<=width*height<=2048:raise ValueError('Expected actual native RGBA16 diffuse tile')
        materials[key]=MF.decode_texture(fighter.char,offset,fmt,siz,width,height,d['pal'])
        textures[offset]=dict(offset=offset,width=width,height=height,sha256=hashlib.sha256(fighter.char[offset:offset+width*height*2]).hexdigest())
    tiles={t['offset']:t for t in manifest['model']['textures']}
    if len(textures)!=32 or set(textures)!=set(tiles):raise ValueError('All32 exact original diffuse payloads required')
    for offset,row in textures.items():
        expected=tiles[offset]
        if any(row[k]!=expected[k]for k in('width','height','sha256'))or expected['format']!='RGBA16'or expected['bytes']!=row['width']*row['height']*2:raise ValueError('Actual selected diffuse texture identity differs')
    if sha(package/'character.bin')!=manifest['model']['character_sha256']or sha(package/'character.bin')!=audit['model_sha256']:raise ValueError('Actual selected model identity differs')
    specs=author['motion_tuning'];payloads={s:sha(study/'animations'/f'{s}.bin')for s in SLOTS}
    tracks={}
    for slot in SLOTS:
        native=(study/'animations'/f'{slot}.bin').read_bytes();body=(study/'body-animations'/f'{slot}.bin').read_bytes()
        if payloads[slot]!=author['actions'][slot]['sha256']or hashlib.sha256(body).hexdigest()!=author['actions'][slot]['body_sha256']:raise ValueError('Accepted native/body clips differ')
        tracks[slot]=split_body(slot,native,body,reference)
    roots={(r['slot'],r['tick']):r for r in phase['root_rows']if r['initial_facing']==1}
    size=reference['actual_attribute_size']
    # Camera looking from +X uses -Z for image-right; +Z side uses +X.
    view_matrix=np.asarray(((0,0,-1),(0,1,0),(1,0,0))if args.view=='front'else((1,0,0),(0,1,0),(0,0,1)),float)
    def rows_at(slot,tick):
        matrices=[]
        for j in profile['joints']:
            m=local(unpack_pose(tracks[slot][j['index']].sample(tick)))
            matrices.append(m if j['parent']is None else multiply(matrices[j['parent']],m))
        root=roots.get((slot,tick));yaw=root['actual_top_yaw']if root else np.pi/2
        hidden=local(root['actual_root_trs'])if root is not None and slot!='RUN_TURN'else local((0,0,0,0,0,0,1,1,1))
        prefix=multiply(local((0,yaw,0,0,0,0,size,size,size)),hidden)
        rows=[]
        for tri in geometry.tris:
            native_points=[transform(multiply(prefix,matrices[i]),p)for i,p,*unused in tri.corners]
            points=np.asarray(native_points)@view_matrix.T
            rows.append((points,[c[4]for c in tri.corners],[(c[3][0]-tri.tile_ul[0],c[3][1]-tri.tile_ul[1])for c in tri.corners],materials[tri.material]))
        return rows
    def digest(rows):return hashlib.sha256(np.asarray([p for points,*unused in rows for p in points],dtype='>f8').tobytes()).hexdigest()
    whole=[(s,t)for s in SLOTS for t in range(specs[s]['duration_ticks']+1)]
    contacts={'RUN_TURN':[0,7,14,19,24,28],'JUMP_SQUAT':[0,3,4,11],'JUMP_F':[0,8,18,27,35],'JUMP_B':[0,8,20,31,40],'AIR_JUMP_F':[0,12,25,38,50],'AIR_JUMP_B':[0,8,17,27,35],'FALL':[0,4,8],'FALL_AERIAL':[0,4,8],'LANDING_LIGHT':[0,3,7,11],'LANDING_HEAVY':[0,3,7,11]}
    timeline=[(s,t)for s in SLOTS for t in contacts[s]]if args.sequence=='contacts'else whole if args.sequence=='all'else[(args.sequence,t)for t in range(specs[args.sequence]['duration_ticks']+1)]
    low,high=np.full(3,np.inf),np.full(3,-np.inf);fingerprints={}
    for slot,tick in whole:
        rows=rows_at(slot,tick);points=np.asarray([p for points,*unused in rows for p in points]);low=np.minimum(low,points.min(0));high=np.maximum(high,points.max(0));fingerprints[slot,tick]=digest(rows)
    geometric_low,geometric_high=low.copy(),high.copy()
    # Fixed1% camera construction padding gives real40px clearance without
    # changing the framing guard or any posed point.
    padding=(high-low)*.005;low-=padding;high+=padding
    for order in(timeline,list(reversed(timeline))):
        for slot,tick in order:
            if digest(rows_at(slot,tick))!=fingerprints[slot,tick]:raise ValueError('Repeat-order packed vertices changed')
    out.mkdir(parents=True);records=[]
    receipt=dict(pass_all=False,mode='packed',source=author['candidate'],source_sha256=source_hash,source_fps=60,sequence=args.sequence,view=args.view,actual_native_faces=741,original_rgba16_tiles=list(textures.values()),model_sha256=sha(package/'character.bin'),source_audit_sha256=sha(args.audit),native_phase_sha256=sha(args.native_phase),native_payload_sha256=payloads,records=records,full_family_camera_pose_count=len(whole),camera_view_matrix=view_matrix.tolist(),camera_cloud_bounds=dict(min=low.tolist(),max=high.tolist()),actual_geometry_camera_bounds=dict(min=geometric_low.tolist(),max=geometric_high.tolist()),fixed_camera_over_complete_source_sequence=True,repeated_pose_clouds_exact=True,source_saved=False,native_world_motion_omitted=True,terrain_and_scheduler_omitted=True,live_gameplay_verified=False)
    def save():(out/'preview-manifest.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    save()
    for index,(slot,tick)in enumerate(timeline):
        rows=rows_at(slot,tick)
        if digest(rows)!=fingerprints[slot,tick]:raise ValueError('Render-time actual packed cloud changed')
        path=out/f'frame-{index:03}.png';margin=render(rows,path,(0,1,2),low,high,f'Sub-Zero packed {slot} frame{tick} | {args.view}')
        if margin<40:raise ValueError('Actual native vertices violate fixed40px frame margin')
        records.append(dict(frame=index,sequence_tick=index,slot=slot,action=slot,source_frame=tick,image=str(path),sha256=sha(path),margin_pixels=margin,actual_packed_vertex_cloud_sha256=fingerprints[slot,tick],unused_squat_tail=slot=='JUMP_SQUAT'and tick>=5,run_turn_pre_callback_resource_only=slot=='RUN_TURN',default_size_once=size,hidden_root_composed_once=slot in('JUMP_B','AIR_JUMP_B')));save()
    slot,tick=timeline[0];repeat=out/'repeat-first.png'
    render(rows_at(slot,tick),repeat,(0,1,2),low,high,f'Sub-Zero packed {slot} frame{tick} | {args.view}',early_z=False)
    if sha(repeat)!=records[0]['sha256']:raise ValueError('Conservative raster differs from full first-frame draw')
    if sha(Path(author['candidate']))!=source_hash or any(sha(package/n)!=h for n,h in author['baseline72_files'].items())or any(sha(study/'animations'/f'{s}.bin')!=h for s,h in payloads.items()):raise ValueError('Packed preview changed actual source/native/canonical inputs')
    receipt.update(pass_all=True,minimum_margin_pixels=min(r['margin_pixels']for r in records),conservative_early_z_matches_full_first_frame=True,repeat_first_png_sha256=sha(repeat),meaning='Actual blue741 packed positions/colors/UV/RGBA16. Actual copied Root2 and measured pre-callback TopN/Size compose once; RunTurn TransN remains detached. Actor-only resource study: world travel, terrain, event scheduler and native VI/GPU omitted. Squat5..11 is unused tail; heavy landing integer images require measured native-rate timing.');save()
    print(json.dumps(dict(images=len(records),actual_native_faces=741,minimum_margin_pixels=receipt['minimum_margin_pixels'])),flush=True)


if __name__=='__main__':main()

