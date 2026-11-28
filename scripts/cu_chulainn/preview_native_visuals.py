"""Render the actual packed actor/props for visual redesign acceptance.

Uses real relocated display commands and decoded animation FK. No source-mesh
substitute, stage simulation, lighting, or emulator claim. Shared lease only.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import numpy as np
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import chain,target
from scripts.cu_chulainn.native_audit import display_triangles,worlds,transform,local,multiply


def projection(triangles,path,axes,label,*,bounds=None,size=(900,600)):
    """Orthographic barycentric Z buffer; layered cloth needs per-pixel depth.

    Sorting faces by average depth misrepresents overlapping armor, trim and
    body planes. Use decoded native positions and interpolated native colors.
    """
    horizontal,vertical,depth=axes;cloud=np.array([p for t in triangles for p,c in t],dtype=float)
    low,high=(cloud.min(axis=0),cloud.max(axis=0)) if bounds is None else (np.asarray(bounds[0]),np.asarray(bounds[1]))
    width,height=size
    scale=min((width-80)/max(high[horizontal]-low[horizontal],1),(height-100)/max(high[vertical]-low[vertical],1))
    center=(low+high)/2;pixels=np.empty((height,width,3),dtype=np.uint8);pixels[:]=(29,36,47)
    zbuffer=np.full((height,width),-np.inf)
    for triangle in triangles:
        points=np.array([p for p,c in triangle],dtype=float);colors=np.array([c[:3] for p,c in triangle],dtype=float)
        xy=np.column_stack((width/2+(points[:,horizontal]-center[horizontal])*scale,
            55+(height-80)/2-(points[:,vertical]-center[vertical])*scale))
        x0=max(0,int(np.floor(xy[:,0].min())));x1=min(width-1,int(np.ceil(xy[:,0].max())))
        y0=max(0,int(np.floor(xy[:,1].min())));y1=min(height-1,int(np.ceil(xy[:,1].max())))
        if x1<x0 or y1<y0:continue
        a,b,c=xy;den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(den)<1e-10:continue
        yy,xx=np.mgrid[y0:y1+1,x0:x1+1];xx=xx+.5;yy=yy+.5
        u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den
        v=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den;w=1-u-v
        zz=u*points[0,depth]+v*points[1,depth]+w*points[2,depth]
        region=zbuffer[y0:y1+1,x0:x1+1];mask=(u>=-1e-8)&(v>=-1e-8)&(w>=-1e-8)&(zz>=region)
        color=np.clip(np.rint(u[...,None]*colors[0]+v[...,None]*colors[1]+w[...,None]*colors[2]),0,255).astype(np.uint8)
        region[mask]=zz[mask];pixels[y0:y1+1,x0:x1+1][mask]=color[mask]
    image=Image.fromarray(pixels);draw=ImageDraw.Draw(image);draw.text((18,12),label,fill=(235,240,250))
    draw.text((18,height-22),'Actual native triangles / per-pixel depth / raw RGB; gameplay and VI review pending',fill=(190,200,215));image.save(path)
    return dict(image=str(path.resolve()),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        triangle_count=len(triangles),axes=axes,bounds=dict(min=low.tolist(),max=high.tolist()),visibility='per-pixel barycentric Z buffer')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--package',type=Path,required=True);ap.add_argument('--output-dir',type=Path,required=True)
    ap.add_argument('--inherited-poses',type=Path);ap.add_argument('--inherited-only',action='store_true')
    args=ap.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy lease')
    folder=args.package;report=json.loads((folder/'source-manifest.json').read_text());model=(folder/'character.bin').read_bytes()
    if hashlib.sha256(model).hexdigest()!=report['model_sha256']:raise ValueError('Staged model/manifest mismatch')
    profile=json.loads((ROOT/'extra_characters/CuChulainn/profile.json').read_text());head=profile['donor']['character']['table_head'];fields=set(chain(model,head))
    props=report['props'];variants=props['variants'];views={};args.output_dir.mkdir(parents=True,exist_ok=True)
    samples=[] if args.inherited_only else [(slot,frame,worlds(profile,(folder/'animations'/(slot+'.bin')).read_bytes(),frame))
        for slot,frame in (('IDLE',0),('SPEAR_GROUND',9),('SPEAR_GROUND',12),('SWORD_GROUND',9),('MOUNT_RUN',4))]
    inherited_sha=None
    if args.inherited_poses:
        poses=json.loads(args.inherited_poses.read_text());inherited_sha=hashlib.sha256(args.inherited_poses.read_bytes()).hexdigest()
        if poses['profile_sha256']!=hashlib.sha256((ROOT/'extra_characters/CuChulainn/profile.json').read_bytes()).hexdigest():
            raise ValueError('Inherited source profile differs')
        for slot,frame in (('WALK',18),('RUN',9),('JUMP_F',15),('FALL',5)):
            matches=[p for p in poses['clips'][slot]['samples'] if p['frame']==frame]
            if len(matches)!=1:raise ValueError('Expected exact inherited sample')
            matrices=[]
            for joint,values in zip(profile['joints'],matches[0]['local_trs']):
                matrix=local(values);matrices.append(matrix if joint['parent'] is None else multiply(matrices[joint['parent']],matrix))
            samples.append((slot,frame,matrices))
    if not samples:raise ValueError('No native visual samples requested')
    for slot,frame,matrices in samples:
        all_triangles=[];head_triangles=[]
        for j in profile['joints']:
            index=j['index'];field=profile['descriptor']['high_offset']+index*profile['descriptor']['stride_bytes']+4
            if slot=='MOUNT_RUN' and j['engine_id']==4:offset=variants['vehicle_1']['display']
            elif j['name']=='hand.R' and slot=='MOUNT_RUN':offset=variants['hand_lance']['display']
            elif j['name']=='hand.R' and slot.startswith('SWORD'):offset=variants['hand_sword']['display']
            elif j['name']=='hand.R' and slot.startswith('SPEAR') and frame>=12:offset=variants['hand_empty']['display']
            elif field in fields:offset=target(model,field)
            else:
                if struct.unpack_from('>I',model,field)[0]!=0:raise ValueError('Unrelocated native descriptor')
                continue
            if model[offset]==0xdf:continue
            triangles=display_triangles(model,offset,head=head)
            posed=[[(tuple(v*props['default_actor_scale'] for v in transform(matrices[index],p)),c) for p,c in tri] for tri in triangles]
            all_triangles.extend(posed)
            if j['name']=='head':head_triangles.extend(posed)
        for name,axes in (('front',(0,1,2)),('side',(2,1,0))):
            key=f'{slot.lower()}-{frame}-{name}'
            views[key]=projection(all_triangles,args.output_dir/(key+'.png'),axes,f'Cu redesign / actual packed {slot} {frame} / {name}')
        if slot=='IDLE':views['head']=projection(head_triangles,args.output_dir/'head.png',(0,1,2),'Cu redesign / actual packed head')
    (args.output_dir/'native-visual-review.json').write_text(json.dumps(dict(model_sha256=report['model_sha256'],
        blend_sha256=report['blend_sha256'],geometry_from='actual relocated RSP displays, packed RGB and decoded animation FK',
        inherited_native_pose_source_sha256=inherited_sha,live_gameplay_verified=False,views=views),indent=2)+'\n')
    print(json.dumps(dict(views=len(views),output=str(args.output_dir))))


if __name__=='__main__':main()
