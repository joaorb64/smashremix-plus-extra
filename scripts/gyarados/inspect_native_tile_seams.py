"""Decode emitted CI4/TLUT/Gfx/ST words and measure CPU three-point seams.

This measures actual emitted bytes, not reconstructed PNGs alone. Filtering
uses the documented triangular three-texel interpolation in UV space. RDP
integer rounding, perspective, coverage quantization, Z/blender and VI are not
emulated; alpha/first-last color results are diagnostics, never GPU acceptance.
"""
import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import sys
import textwrap
import traceback

import numpy as np
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.gyarados.emit_native_tile_packets import source_triangles,SOURCE,DAE,RGB_HELPER

FILTER_DOC='https://ultra64.ca/files/documentation/online-manuals/man/pro-man/pro12/12-05.html'
PHASE_DOC='https://ultra64.ca/files/documentation/online-manuals/man/pro-man/pro13/13-07.html'
COVERAGE_DOC='https://ultra64.ca/files/documentation/online-manuals/man/pro-man/pro15/15-07.html'


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())


def decode_packet(blob,row):
    begin,size=row['display_offset'],row['display_bytes'];code=blob[begin:begin+size];words=list(struct.iter_unpack('>II',code))
    if len(code)!=size or size%8 or words[-1]!=(0xDF000000,0)or any(a>>24==0xDE for a,b in words):raise ValueError('Complete inline native packet/end required')
    filters=[b for a,b in words if a==0xE3001201]
    if filters!=[0x2000]:raise ValueError('Preserve actual default G_TF_BILERP; no point/average fallback')
    if any(a==0xE200001C for a,b in words)or any(a>>24==0xFC and(a,b)!=(0xFC127E05,0xFF17F3FF)for a,b in words):raise ValueError('No replacement render mode or combiner allowed; inherit unchanged game default')
    render=[(a,b)for a,b in words if a>>24==0xF5 and b>>24==0]
    if len(render)!=1:raise ValueError('Exactly one native render tile0 required')
    a,b=render[0];fmt,siz=(a>>21)&7,(a>>19)&3;line=(a>>9)&511;wrap_s,wrap_t=(b>>8)&3,(b>>18)&3;mask_s,mask_t=(b>>4)&15,(b>>14)&15
    sizewords=[(a,b)for a,b in words if a>>24==0xF2]
    if len(sizewords)!=1:raise ValueError('Exactly one actual tile extent required')
    a,b=sizewords[0];ul=np.asarray([(a>>12)&4095,a&4095],float)/4;high=np.asarray([(b>>12)&4095,b&4095],float)/4;width,height=np.rint(high-ul+1).astype(int)
    if(fmt,siz,wrap_s,wrap_t,mask_s,mask_t)!=(2,0,2,2,6,6)or(width,height)!=(row['width'],row['height'])or line*8!=row['stride']or width*height//2>2048 or np.any(ul):raise ValueError('Actual bounded64-square CI4/clamp/ST extent changed')
    images=[b for a,b in words if a==0xFD500000];palettes=[b for a,b in words if a==0xFD100000];tlut=[(b>>14)&1023 for a,b in words if a>>24==0xF0];loads=[b for a,b in words if a>>24==0xF3]
    if images!=[row['image_offset']]or palettes!=[row['palette_offset']]or tlut!=[15]or len(loads)!=1 or ((loads[0]>>12)&4095)+1!=row['stride']*height//2:raise ValueError('Actual image/TLUT/LOADBLOCK words do not address reported native bytes')
    raw=blob[images[0]:images[0]+row['stride']*height];palette=struct.unpack_from('>16H',blob,palettes[0])
    if len(raw)!=row['image_bytes']or len(raw)>2048:raise ValueError('Actual CI4 image bounds changed')
    byte=np.frombuffer(raw,np.uint8).reshape(height,row['stride'])[:,:width//2];indices=np.stack((byte>>4,byte&15),axis=-1).reshape(height,width);colors=np.asarray([(((v>>11)&31)*255//31,((v>>6)&31)*255//31,((v>>1)&31)*255//31,(v&1)*255)for v in palette],np.uint8);image=colors[indices];cutout=bool(np.any(image[:,:,3]==0));alpha=[b for a,b in words if a==0xE2001E01];coverage=[b for a,b in words if a==0xE2001300];blend=[b for a,b in words if a==0xF9000000]
    if cutout and(alpha,coverage,blend)!=([1],[0x1000],[8]):raise ValueError('Preserve actual shared alpha threshold8/CVG_X_ALPHA words')
    if not cutout and(alpha or coverage or blend):raise ValueError('Opaque tile unexpectedly changes native alpha/coverage')
    return image,indices,palette,dict(format=fmt,size=siz,width=int(width),height=int(height),stride=line*8,clamp_s=wrap_s,clamp_t=wrap_t,mask_s=mask_s,mask_t=mask_t,tile_UL=ul.tolist(),filter=filters[0],cutout=cutout,blend_alpha=8 if cutout else None,material_words=[[f'{a:08X}',f'{b:08X}']for a,b in words])


def three_point(image,st):
    # Native BILERP texel centers are at integer ST. Use the actual emitted
    # phase unchanged, not a compensating half-texel/filter switch.
    base=np.floor(st).astype(int);f=st-base;x,y=f[:,0:1],f[:,1:2];h,w=image.shape[:2]
    def fetch(dx,dy):return image[np.clip(base[:,1]+dy,0,h-1),np.clip(base[:,0]+dx,0,w-1)].astype(float)
    a,b,c,d=fetch(0,0),fetch(1,0),fetch(0,1),fetch(1,1)
    return np.where(x+y<=1,a*(1-x-y)+b*x+c*y,d*(x+y-1)+b*(1-y)+c*(1-x))


def seam_samples(triangle,boundaries):
    tri=np.asarray(triangle,float);matrix=np.column_stack((tri[0]-tri[2],tri[1]-tri[2]));det=np.linalg.det(matrix)
    if abs(det)<1e-10:return np.empty((0,3)),0
    inverse=np.linalg.inv(matrix);samples=[];segments=0
    for axis,values in enumerate(boundaries):
        for boundary in values:
            hits=[]
            for i in range(3):
                a,b=tri[i],tri[(i+1)%3];delta=b[axis]-a[axis]
                if abs(delta)<1e-10:continue
                t=(boundary-a[axis])/delta
                if 0<=t<=1:hits.append(a+(b-a)*t)
            unique=[]
            for q in hits:
                if all(np.linalg.norm(q-other)>1e-7 for other in unique):unique.append(q)
            if len(unique)!=2:continue
            segments+=1
            for t in(.25,.5,.75):
                center=unique[0]*(1-t)+unique[1]*t
                for offset in range(-32,33):
                    point=center.copy();point[axis]+=offset/32;ab=inverse@(point-tri[2]);weights=np.asarray([ab[0],ab[1],1-ab.sum()])
                    if weights.min()>=-1e-9:samples.append(weights)
    return np.asarray(samples).reshape(-1,3),segments


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--textures',type=Path,required=True);p.add_argument('--textures-sha256',required=True);p.add_argument('--emitted',type=Path,required=True);p.add_argument('--emitter-sha256',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(pass_all=False,measurement_completed=False,seams_accepted=False,GPU_verified=False,native_fighter_or_cache_accepted=False,material_rows=[],seam_rows=[],witnesses=[])
    def save():(out/'native-tile-seams.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        if any(re.fullmatch('[0-9a-f]{64}',h)is None for h in(a.textures_sha256,a.emitter_sha256)):raise ValueError('Actual completed guard/emitter64-byte identities required')
        proof=read(a.textures/'runtime-textures.json');emitter=read(a.emitted/'emitted-tile-packets.json');blob=(a.emitted/'native-tile-packets.bin').read_bytes();bank=(a.emitted/'native-ST-s10.5-bank.bin').read_bytes()
        if sha(a.textures/'runtime-textures.json')!=a.textures_sha256 or sha(a.emitted/'emitted-tile-packets.json')!=a.emitter_sha256 or not proof['pass_all']or proof['helper_sha256']!=RGB_HELPER or not emitter['pass_all']or emitter['textures_sha256']!=a.textures_sha256 or emitter['schema']!='gyarados-emitted-RGB-guard-tile-packets-v1'or emitter['editable_source_sha256']!=SOURCE or emitter['helper_sha256']!=sha(ROOT/'scripts/gyarados/emit_native_tile_packets.py'):raise ValueError('Real passed RGB guard and actual emitted byte receipts required')
        if hashlib.sha256(blob).hexdigest()!=emitter['packet_bank_sha256']or hashlib.sha256(bank).hexdigest()!=emitter['ST_bank_sha256']or len(emitter['packets'])!=64:raise ValueError('Actual emitted packet/ST bytes changed')
        rows={r['material']:r for r in proof['rows']};packets={};metadata={}
        for row in emitter['packets']:
            image,indices,palette,words=decode_packet(blob,row);source=next(t for t in rows[row['material']]['tiles']if t['index']==row['tile']);path=source['outputs'][0 if row['costume']=='normal'else 1]['path']
            if sha(path)!=row['source_PNG_sha256']:raise ValueError('Actual emitted source PNG attribution changed')
            with Image.open(path)as png:
                if png.mode!='P'or not np.array_equal(indices,np.asarray(png)):raise ValueError('Native readback CI4 indices differ from actual source')
                rgba=np.asarray(png.convert('RGBA'));decoded5=image[:,:,:3]>>3
                if not np.array_equal(decoded5,rgba[:,:,:3]>>3)or not np.array_equal(image[:,:,3],rgba[:,:,3]):raise ValueError('Actual native five-bit RGB/alpha differs, including transparent guards')
            key=(row['material'],row['tile'],row['costume']);packets[key]=image;metadata[key]=row;result['material_rows'].append(dict(material=key[0],tile=key[1],costume=key[2],actual_words=words,CI4_indices_exact=True,all_used_RGB555_alpha_words_exact=True))
        dae=ROOT/'artifacts/giants/supplied-20261127/Gyarados/original/Pokemon XY/Gyarados/GyaradosM_OpenCollada.DAE'
        if sha(dae)!=DAE:raise ValueError('Original5598 source changed')
        triangles=source_triangles(dae,proof)
        if triangles!=emitter['original5598_triangles']:raise ValueError('Original source triangle associations/UV/common periods changed')
        byface=defaultdict(list);used=set()
        for row in emitter['triangle_passes']:
            face=triangles[row['face']];tile=metadata[row['material'],row['tile'],'normal'];offset=row['ST_bank_offset'];actual=np.asarray(struct.unpack_from('>6h',bank,offset)).reshape(3,2);expected=np.rint((np.asarray(face['global_ST'])-np.asarray(tile['source_global_ST_tile_origin']))*32).astype(int)
            if row['material']!=face['material']or not np.array_equal(actual,expected)or offset in used:raise ValueError('Actual native s10.5 ST no longer preserves original whole-triangle deltas')
            used.add(offset);byface[row['face']].append(dict(**row,actual_ST=actual/32))
        if len(byface)!=5598 or len(used)!=6328 or used!=set(range(0,len(bank),12)):raise ValueError('Complete5598 source faces/6328 emitted native ST passes required')
        atlases={};heatmaps={};metrics={}
        for material,row in rows.items():
            if not material.startswith('Body'):continue
            for costume in('normal','shiny'):
                w,h=row['atlas_dimensions'];atlas=np.zeros((h,w,4),np.uint8)
                for tile in row['tiles']:
                    x,y,iw,ih,b=[tile[k]for k in('source_x','source_y','width','height','border')];atlas[y:y+ih,x:x+iw]=packets[material,tile['index'],costume][b:b+ih,b:b+iw]
                atlases[material,costume]=atlas;heatmaps[material,costume]=np.zeros((h,w,3),np.uint8);metrics[material,costume]=dict(material=material,costume=costume,source_faces_sampled=0,seam_segments=0,samples=0,potential_full_coverage_alpha_holes=0,multiple_alpha_survivors=0,maximum_filtered_alpha_sum_error=0.,maximum_first_last_RGB_difference=0.,maximum_first_vs_stitched_RGB_error=0.,maximum_last_vs_stitched_RGB_error=0.)
        for face in triangles:
            material=face['material']
            if not material.startswith('Body'):continue
            row=rows[material];boundaries=[sorted({t['source_x']for t in row['tiles']if t['source_x']>0}),sorted({t['source_y']for t in row['tiles']if t['source_y']>0})];weights,segments=seam_samples(face['global_ST'],boundaries)
            if not len(weights):continue
            global_ST=weights@np.asarray(face['global_ST']);selected=byface[face['face']]
            for costume in('normal','shiny'):
                q=[]
                for emitted in selected:q.append(three_point(packets[material,emitted['tile'],costume],weights@emitted['actual_ST']))
                q=np.asarray(q);alpha=q[:,:,3];survives=alpha>8;count=survives.sum(axis=0);first=survives.argmax(axis=0);last=len(q)-1-survives[::-1].argmax(axis=0);index=np.arange(len(weights));left,right=q[first,index,:3],q[last,index,:3];reference=three_point(atlases[material,costume],global_ST)[:,:3];left[count==0]=0;right[count==0]=0;difference=np.abs(left-right).max(axis=1);left_error=np.abs(left-reference).max(axis=1);right_error=np.abs(right-reference).max(axis=1);m=metrics[material,costume];m['source_faces_sampled']+=1;m['seam_segments']+=segments;m['samples']+=len(weights);m['potential_full_coverage_alpha_holes']+=int(np.count_nonzero(count==0));m['multiple_alpha_survivors']+=int(np.count_nonzero(count>1));m['maximum_filtered_alpha_sum_error']=max(m['maximum_filtered_alpha_sum_error'],float(np.abs(alpha.sum(axis=0)-255).max()));m['maximum_first_last_RGB_difference']=max(m['maximum_first_last_RGB_difference'],float(difference.max()));m['maximum_first_vs_stitched_RGB_error']=max(m['maximum_first_vs_stitched_RGB_error'],float(left_error.max()));m['maximum_last_vs_stitched_RGB_error']=max(m['maximum_last_vs_stitched_RGB_error'],float(right_error.max()))
                heat=heatmaps[material,costume]
                for i,point in enumerate(global_ST):
                    x,y=np.clip(np.floor(point).astype(int),[0,0],[heat.shape[1]-1,heat.shape[0]-1]);color=np.asarray([255 if count[i]==0 else min(255,max(left_error[i],right_error[i])*4),150 if count[i]>1 else 0,min(255,difference[i]*4)],np.uint8);heat[y,x]=np.maximum(heat[y,x],color)
                worst=int(np.argmax(np.maximum(left_error,right_error)))
                result['witnesses'].append(dict(face=face['face'],material=material,costume=costume,global_ST=global_ST[worst].tolist(),actual_emitted_tiles=[r['tile']for r in selected],actual_native_local_ST=[(weights[worst]@r['actual_ST']).tolist()for r in selected],filtered_RGBA=q[:,worst].tolist(),full_coverage_alpha_survivors=int(count[worst]),first_RGB=left[worst].tolist(),last_RGB=right[worst].tolist(),maximum_RGB_error=float(max(left_error[worst],right_error[worst])),potential_holes_in_face=int(np.count_nonzero(count==0)),stitched_native_interior_reference_RGB=reference[worst].tolist()))
                result['witnesses'].sort(key=lambda r:(r['potential_holes_in_face']>0,r['maximum_RGB_error'],r['potential_holes_in_face']),reverse=True);del result['witnesses'][256:]
        boards=[]
        for key,heat in heatmaps.items():
            material,costume=key;atlas=Image.fromarray(atlases[key][:,:,:3]);diagnostic=Image.fromarray(heat);board=Image.new('RGB',(1024,570),(24,31,43));draw=ImageDraw.Draw(board);draw.text((8,8),material+' '+costume+' / ACTUAL emitted CI4+TLUT interiors versus CPU three-point seam diagnostics',fill='white');draw.text((8,27),'Red: color disagreement/hole; green: multiple alpha survivors; blue: draw-order RGB range. No GPU/cache acceptance.',fill=(205,215,230));board.paste(atlas.resize((512,256),Image.Resampling.NEAREST),(0,57));board.paste(diagnostic.resize((512,256),Image.Resampling.NEAREST),(512,57));draw.multiline_text((8,330),textwrap.fill(json.dumps(metrics[key],sort_keys=True),width=125),fill='white',spacing=5);path=out/(material+'-'+costume+'-native-three-point-seams.png');board.save(path);boards.append(dict(image=path.name,sha256=sha(path)))
        result.update(pass_all=True,measurement_completed=True,schema='gyarados-emitted-native-three-point-seam-inspection-v1',helper_sha256=sha(__file__),actual_textures_sha256=a.textures_sha256,actual_emitter_sha256=a.emitter_sha256,actual_packet_bank_sha256=emitter['packet_bank_sha256'],actual_ST_bank_sha256=emitter['ST_bank_sha256'],original_DAE_sha256=DAE,original_source_sha256=SOURCE,all64_native_CI4_TLUT_material_packets_decoded=True,all6328_native_ST_passes_preserve5598_source_faces=True,default_filter_alpha_coverage_words_unchanged=True,seam_rows=list(metrics.values()),boards=boards,
            documented_sources=[FILTER_DOC,PHASE_DOC,COVERAGE_DOC],CPU_filter_model='Float64 triangular three-point interpolation at actual emitted s10.5-derived UV-space samples, clamp edges; no compensating half-texel shift',
            CPU_alpha_model='Full-pixel-coverage proxy, filtered alpha>actual blend8; records potential holes/multiple survivors and first/last passing RGB, not a hardware blender prediction',
            boundaries=['Passed means emitted-byte/ST/material integrity and completed diagnostics only; seams_accepted/GPU_verified/native_fighter_or_cache_accepted stay false',
                'Packet state inherits unchanged game opaque render mode, base combiner/environment and alpha-compare-off context; this bank is not a loaded resource or draw execution',
                'No RDP integer interpolation rounding, RSP perspective, coverage quantization, Z comparison/update, blending, fog, dithering, VI or screenshot equivalence',
                'Stitched native tile interiors are a CPU comparison reference, not a real single256x128 native texture',
                'No source UV/geometry/weight/owner changes or cross-owner clipping; full native fitted mesh/cache32/MIN9/File budget/full motion and GPU review remain required'])
        if sha(a.textures/'runtime-textures.json')!=a.textures_sha256 or sha(a.emitted/'emitted-tile-packets.json')!=a.emitter_sha256:raise ValueError('Inspection changed actual source evidence')
        save();print(json.dumps(dict(pass_all=True,measurement_completed=True,native_packets=64,ST_passes=6328,seams_accepted=False,GPU_verified=False)))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
