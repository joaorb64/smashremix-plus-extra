"""Complete fixed-camera source/native movies from actual saved578 clouds.

No Blender save, pose reconstruction, inverse-bind prediction or native job.
Native display lists/materials are decoded; software lighting is a proxy.
"""
import argparse
from collections import Counter
import hashlib
import os
from pathlib import Path
import sys
import traceback

import numpy as np
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import preview as PV
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite import movie_motion_x2_v1 as M
from scripts.dragonite import motion_x2_support as X
from scripts.dragonite import diagnose_native_bind_v1 as W
from scripts.dragonite.preview_prepost_model_v5 import shading
from scripts.dragonite.preview_native_bind_x2_v2 import CAMERA_RECEIPT,CAMERA_SHA256
from scripts.dragonite.audit_indexed_model_v1 import emitted_tile
from scripts.dragonite.audit_prepost_model_v5 import contexts_for


def decoded_geometry(candidate,proof,plan,mapping):
    built=MF.load(candidate/'main.bin',candidate/'character.bin',*proof['main_heads'],proof['character_head'])
    old=D.read(W.MODEL/'native-model.json');pairs={int(k):v for k,v in old['pair_tables'].items()};geometries=[]
    for detail in ('hi','lo'):
        joints=built.details[detail]['joints'];contexts=contexts_for(built,joints,pairs,old['appended_source_base'])
        geometry,_=MF.decode_model(built,joints,{},[(c['owner'],c['DL'])for c in contexts if c['DL']is not None],carry_state=True)
        D.need(len(geometry.tris)==2343,'Every actual2343 native pass required')
        geometries.append(geometry)
    high,low=geometries
    D.need(high.materials==low.materials and len(high.tris)==len(low.tris) and
        all(a.joint==b.joint and a.material==b.material and a.corners==b.corners for a,b in zip(high.tris,low.tris)),
        'Eight shared native movies require actual compiled high/low route identity, not a resource projection')
    materials,formats={},{}
    for key,material in high.materials.items():
        tile,spec,words=emitted_tile(built.char,material,plan)
        texture=MF.decode_texture(built.char,material['img'],*material['tile'],64,32,material['pal'])
        D.need(np.array_equal(texture,np.asarray([MF.rgba16(int(v))for v in words.flat],np.uint8).reshape(32,64,4)),
               'Actual native texture/TLUT pixels differ from the exact source-derived native words')
        light=shading(material);mode=material['state'].get((0xE2,0),(0xE200001C,0xC4112078))[1]
        D.need(material['tex_on'] and mode&0x30==0x30 and (mode>>16)&3!=0 and
            material['state'].get((0xE3,0x12))==(0xE3001201,0) and
            material['state'].get((0xE2,0x1E))==(0xE2001E01,1) and
            material['state'].get((0xF9,0))==(0xF9000000,8),
            'Actual point/depth/cull/alpha route changed; no render override')
        alpha=PV.combine(light[0],texture.astype(float)/255,np.ones(texture.shape[:2]+(3,)),light[1],light[2])[...,3]
        D.need(np.all((alpha==0)|(alpha==1)),'Unsupported native fractional alpha; no threshold substitution')
        materials[key]=(texture,light,material['geom']&0x600,mode&0x30);formats[tile]=spec['format']
    D.need(Counter(formats.values())=={'CI4':11,'CI8':33},'All44 actual native tiles required')
    for tri in high.tris:
        D.need(all((owner,tuple(position))in mapping for owner,position,*_ in tri.corners),
               'Decoded native corner has no recorded actual producer point input')
    return high,materials


def source_triangles(data,payload,texture,index,material):
    points=data['source_cloud']['source_native'][index]*1.25
    normals=data['source_cloud']['source_native_normals'][index]
    light=(PV.GAME_CC,np.ones(4),np.ones(4),True,np.ones(3),np.full(3,.5))
    cull=MF.G_CULL_BACK if material['use_backface_culling']else 0
    return [(points[f['vertices']],np.asarray(f['source_UV'])*[1.,-1.]+[0.,1.],texture,None,dict(s='repeat',t='repeat'),False,
        (normals[3*i:3*i+3],np.ones((3,4))),cull,light,0x30,None)for i,f in enumerate(payload['faces'])]


def native_triangles(data,geometry,materials,index):
    points=data['native_cloud']['native_packed'][index]*1.25
    worlds=data['native_cloud']['actual_native_point_basis_worlds'][index]
    normal_matrices={int(owner):np.linalg.inv(worlds[int(owner),:3,:3]).T for owner in set(data['source_cloud']['owners'])}
    result=[]
    for tri in geometry.tris:
        texture,light,cull,zmode=materials[tri.material];p,n,colors,uv=[],[],[],[]
        for owner,position,normal,st,color in tri.corners:
            vertex=data['native_vertex_map'][owner,tuple(position)];p.append(points[vertex])
            normal=normal_matrices[owner]@np.asarray(normal,float)
            D.need(np.linalg.norm(normal)>0 and color[3]==255,'Actual native normal/vertex alpha unsupported')
            n.append(normal/np.linalg.norm(normal));srgb=np.asarray(color[:3],float)/255
            colors.append([*np.where(srgb<=.04045,srgb/12.92,((srgb+.055)/1.055)**2.4),1.])
            uv.append((np.asarray(st)-tri.tile_ul)/[64.,32.])
        result.append((np.asarray(p),np.asarray(uv),texture,None,dict(s='clamp',t='clamp'),False,
            (np.asarray(n),np.asarray(colors)),cull,light,zmode,None))
    return result


def labeled(image,label):
    result=Image.new('RGB',(image.width,image.height+48),(18,24,33));result.paste(image,(0,48));draw=ImageDraw.Draw(result)
    draw.text((6,4),label,fill='white');draw.text((6,19),'Actual cloud | CPU lighting/raster proxy | no GPU/display proof',fill=(194,204,217))
    return result


def guide(image,points,sole,yaw,bounds,row,label):
    result=image.copy();draw=ImageDraw.Draw(result);low,high=map(np.asarray,bounds)
    scale=(512-16)/max(high[1]-low[1],high[0]-low[0],1e-6)
    floor=(high[1]-0)*scale+8
    draw.line((0,floor,image.width-1,floor),fill=(190,190,100),width=1)
    c,s=np.cos(yaw),np.sin(yaw);rotation=np.asarray([[c,0,s],[0,1,0],[-s,0,c]])
    for side,color in [('L',(75,185,255)),('R',(255,130,110))]:
        for p in points[sole[side]]@rotation.T:
            x=(p[0]-low[0])*scale+8;y=(high[1]-p[1])*scale+8
            draw.ellipse((x-2,y-2,x+2,y+2),outline=color,width=1)
    result=labeled(result,label+' | actual floorY0 / L-blue R-red sole cloud')
    ImageDraw.Draw(result).text((6,34),'in-place pose; planted-travel metrics '+str(row.get('contacts',row.get('grounded_sole_rows',[])))[:115],fill='white')
    return result


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole resource helper required')
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('candidate','study','source-samples','native-hi','native-lo','root-review','readiness','output'):p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--mode',choices=('source','native'),required=True);p.add_argument('--view',choices=('front','side'),required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='dragonite-x2-full-actual-cloud-motion-preview-v1',pass_all=False,frames=[],mode=a.mode,view=a.view,
        native_predicted_or_continuous_fallback=False,GPU_fullDisplay_or_functional_positive=None)
    try:
        data=M.require_inputs(a);payload=D.read(W.PAYLOAD)
        D.need([f['face']for f in payload['faces']]==list(range(1554)),'Actual evaluated normal/corner source face order required')
        fit,plan,_=D.prerequisites(ROOT/'artifacts/dragonite/native32-fit-v1',ROOT/'artifacts/dragonite/runtime-texture256-v1')
        source_material=M.source_material(data['source']['source_material_capture'],plan)
        texture=np.asarray(Image.open(plan['candidate_image']).convert('RGBA'),np.uint8)
        D.need(np.all(texture[:,:,3]==255),'Bounded original source material is opaque; do not alter actual alpha')
        geometry,materials=decoded_geometry(a.candidate,data['candidate'],plan,data['native_vertex_map'])
        D.need(D.sha(CAMERA_RECEIPT)==CAMERA_SHA256,'Actual fixed original camera receipt changed')
        camera=D.read(CAMERA_RECEIPT);bounds=next(c['fixed_bounds']for c in camera['comparisons']if c['view']==a.view)
        yaw=0. if a.view=='front'else -np.pi/2
        for slot,clip in X.CLIPS.items():
            clip_rows=[]
            for tick in range(clip['duration']+1):
                index=data['expected_rows'].index((slot,float(tick)))
                rows=source_triangles(data,payload,texture,index,source_material)if a.mode=='source'else native_triangles(data,geometry,materials,index)
                rendered=PV.render(rows,yaw,512,tuple(map(np.asarray,bounds)))
                label=slot+' '+str(tick)+' / '+a.mode+' / '+a.view
                image=labeled(rendered,label);path=a.output/(slot.lower()+'-%04d.png'%tick);image.save(path)
                points=data['source_cloud']['source_native'][index]*1.25 if a.mode=='source'else data['native_cloud']['native_packed'][index]*1.25
                c,s=np.cos(yaw),np.sin(yaw);projected=points@np.asarray([[c,0,s],[0,1,0],[-s,0,c]]).T
                low,high=map(np.asarray,bounds);scale=(512-16)/max(high[1]-low[1],high[0]-low[0],1e-6)
                xs=(projected[:,0]-low[0])*scale+8;ys=(high[1]-projected[:,1])*scale+8
                D.need(min(xs.min(),ys.min(),rendered.width-1-xs.max(),rendered.height-1-ys.max())>=16,
                       'Actual complete source/native body clips the original fixed camera; no automatic reframing')
                audit_row=(data['source']if a.mode=='source'else data['hi'])['rows'][index]
                g=guide(rendered,points,{'L':data['source_cloud']['sole_L'],'R':data['source_cloud']['sole_R']},yaw,bounds,audit_row,label)
                gp=a.output/(slot.lower()+'-%04d-guide.png'%tick);g.save(gp)
                row=dict(slot=slot,tick=tick,view=a.view,action=clip['action']+'-'+a.mode,source_row_index=index,
                    image=path.name,sha256=D.sha(path),guide_image=gp.name,guide_sha256=D.sha(gp),full_loop_endpoint=tick==clip['duration'])
                result['frames'].append(row);clip_rows.append(row)
            proof=dict(schema='dragonite-x2-full-actual-cloud-clip-preview-v1',pass_all=True,source_fps=60,duration_ticks=clip['duration'],
                loop=clip['loop'],mode=a.mode,view=a.view,frames=clip_rows,source_sha256=data['author']['candidate_sha256'],
                actual_source578_sha256=M.ACTUAL_SOURCE578_SHA256,actual_native578_hi_sha256=M.ACTUAL_NATIVE578_HI_SHA256,
                actual_native578_lo_sha256=M.ACTUAL_NATIVE578_LO_SHA256,actual_root_quarter_review_sha256=M.ACTUAL_ROOT_QUARTER_REVIEW_SHA256,
                candidate_sha256=D.sha(a.candidate/'neutral-bind-candidate.json'),all_high_low_clouds_and_compiled_routes_exact=True,
                fixed_bounds=bounds,source_material_capture=data['source']['source_material_capture'],
                native_positions_are_saved_real_point_outputs=True if a.mode=='native'else False,
                source_positions_normals_are_saved_evaluated_source_outputs=True if a.mode=='source'else False,
                helper_sha256=D.sha(__file__),lighting_raster_and_normal_basis_are_CPU_proxies=True,
                native_display_GPU_or_live_accepted=False)
            D.write(a.output/(slot.lower()+'-preview.json'),proof)
        D.need(len(result['frames'])==146 and all(D.sha(path)==h for path,h in data['protected'].items()),
               'All97+49 integer RAW endpoints and unchanged actual inputs required')
        X.require_frozen(a.readiness)
        result.update(pass_all=True,source_sha256=data['author']['candidate_sha256'],source_fps=60,all146_RAW_and_guides=True,
            original_camera_bounds=bounds,actual_material_UV_pixels_alpha_filter_routes_retained=True,
            high_low_native_stream_bit_exact=True,protected_input_RAW_sha256=data['protected'],helper_sha256=D.sha(__file__),
            boundary='Saved actual source and native cloud movie only. Source Principled and native RSP lighting are software proxies; no live/display38/full Files/physics/item/GPU acceptance.')
        D.write(a.output/'preview.json',result)
    except BaseException:
        result['exception']=traceback.format_exc();D.write(a.output/'preview.json',result);raise


if __name__=='__main__':main()
