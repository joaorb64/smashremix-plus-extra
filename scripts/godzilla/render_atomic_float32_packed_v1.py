"""Four complete actual-byte packed movies; offline semantic alias flattening.

Uses real emitted VTX/TRI/ST/CI4/CI8 and independently decoded Float32 poses.
The camera is the corresponding saved source movie's camera, converted once
to native world units. No source poses, native draw or GPU result is supplied.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback

import numpy as np
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.godzilla import audit_atomic_float32_bytes_v1 as B

P,A,C=B.P,B.A,B.C
WIDTH,HEIGHT=640,560
AUDIT='6084843677e94230fbd2faf52e2782e25dc5fa57d06143ee7c423636eafc8807'
AUDIT_ROOT='a41a0e16b508079774441b860907d8a05928357df105cf2585391d6c3f24ee24'


def subjects(ready,slot,view):
    for group in ('helper_sha256','actual_input_RAW_sha256'):
        for path,h in ready[group].items():P.need(P.sha(ROOT/path)==h,'Frozen packed-movie input changed: '+path)
    encoded=B.encoded_subjects(ready);subjects=ready['actual_packed_movie_subjects']
    audit_item,review_item=subjects['byte578'],subjects['byte578_root']
    P.need(audit_item['sha256']==AUDIT and review_item['sha256']==AUDIT_ROOT,'Actual independent new-byte578/root literals')
    audit,review=P.read(ROOT/audit_item['path']),P.read(ROOT/review_item['path'])
    P.need(audit['measurements_completed'] and audit['pass_all'] and len(audit['rows'])==578 and len(audit['post_END'])==48
           and not audit['violations'] and review['actual_byte578_sha256']==AUDIT
           and review['accepted_for_bounded_native_flags8_order30_preparation_only'],
           'Actual byte audit only; visual/native acceptance is not inferred')
    source_review=P.read(ROOT/subjects['source_visual_root']['path'])
    P.need(source_review['accepted_for_source_only_acting'] and source_review['source_assets_and_actual_saved_scene_preserved']
           and source_review['actual_worker_full8_board_review_sha256']==subjects['source_worker_visual']['sha256'],
           'The matched original four-source-movie review remains a separate source-only proof')
    source_item=subjects['source_views'][slot.lower()+'-'+view]
    source=P.read(ROOT/source_item['path'])
    P.need(source['schema']=='godzilla-original32-atomic-source-preview-v1' and source['pass_all']
           and source['source_only'] and not source['native_or_packed_renderer']
           and source['source_fps']==60 and source['duration']==72 and source['loop'] is False
           and source['source_sha256']==ready['actual_source4_scene']['sha256']
           and source['slot']==slot and source['view']==view
           and [v['tick'] for v in source['records']]==list(range(73)),
           'Exact complete corresponding source73 movie/camera; never source motion input')
    record=encoded['packets'][slot];data=(ROOT/record['path']).read_bytes()
    P.need(P.sha(ROOT/record['path'])==record['sha256'] and record['flags']==8 and len(data)==25816,'Actual encoded packet unchanged')
    main=P.read(ROOT/'artifacts/godzilla/actual-main-model-v1/actual-main-model.json')['candidate']
    own=P.MF.load(main['main'],main['character'],main_int_head=main['main_internal_head'],
                  main_ext_head=main['main_external_head'],char_int_head=main['character_internal_head'])
    order=P.FT.joint_order(own,8)
    poses,keys,array=B.decode(data,record['internal_head'],order,own.details['hi']['joints'][:28])
    P.need(order==record['actual_game_joint_order'] and len(order)==30 and 1 not in order,'Actual flags8 ordinary30/no TransN')
    return record,own,poses,source,source_item


def actual_geometry(own):
    flattened=[]
    for node,joint in enumerate(own.details['hi']['joints']):
        P.need(joint.dl is not None,'Actual pre/post drawing pair required')
        for phase in (0,1):
            target=own.char_int.get(joint.dl+phase*4)
            if target is None:continue
            owner=joint.parent if phase==0 else node
            P.need(owner is not None,'Pre-list must have a real parent owner')
            flattened.append((A.ALIASES.get(owner,owner),target))
    geo,_=P.MF.decode_model(own,own.details['hi']['joints'][:28],{},flattened,carry_state=True)
    A.clouds(P.read(ROOT/'artifacts/godzilla/native-source-v5/source-geometry.json'),own,geo)
    P.need(len(geo.tris)==600 and sum(len(t.corners) for t in geo.tris)==1800,'Actual whole600 native corner inventory')
    textures={};reports=[]
    for key,desc in geo.materials.items():
        width,height=P.MF.texture_dimensions(desc['size'],desc['wrap']);fmt,siz=desc['tile']
        P.need(desc['tex_on'] and fmt==2 and (siz,width,height) in ((0,64,64),(1,64,32))
               and desc['wrap']==(0,0,int(np.log2(width)),int(np.log2(height))),
               'Preserve actual source-derived CI4/CI8 nearest-repeat material contract')
        image=P.MF.decode_texture(own.char,desc['img'],fmt,siz,width,height,desc['pal'])
        textures[key]=image
        reports.append(dict(format='CI4' if siz==0 else 'CI8',width=width,height=height,
                            decoded_RGBA_sha256=hashlib.sha256(image.tobytes()).hexdigest(),
                            native_image_offset=desc['img'],native_palette_offset=desc['pal'],native_wrap=list(desc['wrap'])))
    P.need(len(textures)==2,'Both actual native diffuse materials')
    return geo,textures,reports


def camera(source,view):
    low,high=np.asarray(source['camera_bounds'],float)
    P.need(low.shape==high.shape==(3,) and np.all(high>low),'Actual saved source camera bounds')
    # Source->native C is (4X,4Z,-4Y); Size2.5 is applied once. Front views
    # from negative sourceY; side views from positive sourceX (right=sourceY).
    center=(low+high)/2
    if view=='front':center=np.array((center[0],center[2],-center[1]));width=high[0]-low[0]
    else:center=np.array((center[1],center[2],center[0]));width=high[1]-low[1]
    height=high[2]-low[2]
    ortho=max(width,height*WIDTH/HEIGHT)*1.12*10
    return center*10,WIDTH/ortho,dict(source_camera_bounds=source['camera_bounds'],source_camera_margin=1.12,
        width=WIDTH,height=HEIGHT,source_to_native_ratio=4.,actor_Size=2.5,native_orthographic_width=ortho,
        corresponding_source_camera_preserved=True)


def raster(rows,path,center,scale,label):
    """Same barycentric nearest-repeat/Z/alpha proxy as inherited packed view.

    Only rectangular source-matched framing differs. Normal bytes remain
    normals, never RGB; this is white diffuse with actual vertex/texture alpha.
    """
    pixels=np.zeros((HEIGHT,WIDTH,3),np.uint8);pixels[:]=(29,36,47)
    zbuffer=np.full((HEIGHT,WIDTH),-np.inf)
    pixel_bounds=np.array([[np.inf,np.inf],[-np.inf,-np.inf]])
    for points,colors,uv,image in rows:
        points=np.asarray(points);colors=np.asarray(colors,float);uv=np.asarray(uv,float)
        xy=np.column_stack((WIDTH/2+(points[:,0]-center[0])*scale,HEIGHT/2-(points[:,1]-center[1])*scale))
        pixel_bounds[0]=np.minimum(pixel_bounds[0],xy.min(0));pixel_bounds[1]=np.maximum(pixel_bounds[1],xy.max(0))
        x0=max(0,int(np.floor(xy[:,0].min())));x1=min(WIDTH-1,int(np.ceil(xy[:,0].max())))
        y0=max(0,int(np.floor(xy[:,1].min())));y1=min(HEIGHT-1,int(np.ceil(xy[:,1].max())))
        if x1<x0 or y1<y0:continue
        a,b,c=xy;den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(den)<1e-10:continue
        yy,xx=np.mgrid[y0:y1+1,x0:x1+1];xx=xx+.5;yy=yy+.5
        u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den
        v=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den;w=1-u-v
        z=u*points[0,2]+v*points[1,2]+w*points[2,2];region=zbuffer[y0:y1+1,x0:x1+1]
        mask=(u>=-1e-8)&(v>=-1e-8)&(w>=-1e-8)&(z>=region)
        rgba=u[...,None]*colors[0]+v[...,None]*colors[1]+w[...,None]*colors[2]
        st=u[...,None]*uv[0]+v[...,None]*uv[1]+w[...,None]*uv[2]
        x=np.floor(st[...,0]).astype(int)%image.shape[1];y=np.floor(st[...,1]).astype(int)%image.shape[0]
        rgba=rgba*image[y,x]/255;mask&=rgba[...,3]>=128;region[mask]=z[mask]
        color=np.clip(np.rint(rgba[...,:3]),0,255).astype(np.uint8);pixels[y0:y1+1,x0:x1+1][mask]=color[mask]
    P.need((pixel_bounds[0]>=0).all() and (pixel_bounds[1]<=(WIDTH,HEIGHT)).all(),
           'Actual packed pose is cropped by source-matched camera; preserve failure rather than reframe silently')
    output=Image.fromarray(pixels);draw=ImageDraw.Draw(output);draw.text((10,8),label,fill=(240,245,255))
    draw.text((10,HEIGHT-28),'ACTUAL F32 + VTX/ST/CI4/CI8; semantic aliases; external Size2.5',fill=(210,220,230))
    draw.text((10,HEIGHT-15),'Nearest-repeat diffuse CPU proxy; native draw/lighting/GPU pending',fill=(180,195,210));output.save(path)
    return pixel_bounds.tolist()


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--readiness',type=Path,required=True)
    parser.add_argument('--readiness-sha256',required=True);parser.add_argument('--slot',choices=('GROUND','AIR'),required=True)
    parser.add_argument('--view',choices=('front','side'),required=True);parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args();P.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1' and P.sha(args.readiness)==args.readiness_sha256,'Root exact readiness/sole lease')
    out=args.output_dir.resolve();P.need(not out.exists() and ROOT/'artifacts' in out.parents,'Fresh absolute packed render output');out.mkdir(parents=True)
    start=time.monotonic();result=dict(schema='godzilla-actual-Float32-packed-preview-v1',pass_all=False,records=[])
    try:
        ready=P.read(args.readiness);packet,own,poses,source,source_item=subjects(ready,args.slot,args.view)
        geometry,textures,materials=actual_geometry(own);center,scale,framing=camera(source,args.view)
        for tick in range(73):
            matrices=A.worlds(poses[4*tick],own.details['hi']['joints'][:28]);rows=[]
            for triangle in geometry.tris:
                points=[];colors=[]
                for owner,point,normal,st,rgba in triangle.corners:
                    native=2.5*(matrices[owner][:3,:3]@point+matrices[owner][:3,3])
                    points.append(native if args.view=='front' else np.array((-native[2],native[1],native[0])))
                    colors.append((255,255,255,rgba[3]))
                uv=[(corner[3][0]-triangle.tile_ul[0],corner[3][1]-triangle.tile_ul[1]) for corner in triangle.corners]
                rows.append((points,colors,uv,textures[triangle.material]))
            image=out/('frame-%03d.png'%tick)
            bounds=raster(rows,image,center,scale,'Godzilla '+args.slot+' '+args.view+' packed tick'+str(tick))
            result['records'].append(dict(tick=tick,image=image.name,sha256=P.sha(image),projected_pixel_bounds=bounds))
        result.update(pass_all=True,source_fps=60,duration=72,loop=False,slot=args.slot,view=args.view,
            actual_packet_sha256=packet['sha256'],actual_encoding_sha256=ready['actual_float32_encoded_subjects']['encoding_report']['sha256'],
            actual_byte578_sha256=AUDIT,actual_byte578_root_sha256=AUDIT_ROOT,actual_source_scene_sha256=source['source_sha256'],
            corresponding_source_preview_sha256=source_item['sha256'],source_camera=framing,
            actual_Main_sha256=hashlib.sha256(own.main).hexdigest(),actual_character_sha256=hashlib.sha256(own.char).hexdigest(),
            actual_faces=600,actual_corners_per_frame=1800,original_source_vertices_preserved=1094,
            decoded_materials=materials,actual_decoded_integer_poses=73,source_or_oracle_poses_used_for_motion=False,
            native_aliases_semantically_flattened_offline=True,actual_native_alias_refresh_draw=False,
            actual_InitFighter_Size=False,external_Size2_5_applied_once=True,native_lighting_RSP_GPU_or_install=False,
            helper_sha256=P.sha(__file__),visual_review_pending=True)
    except BaseException:result['exception']=traceback.format_exc();raise
    finally:
        result['elapsed_seconds']=time.monotonic()-start
        (out/'preview.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')


if __name__=='__main__':main()
