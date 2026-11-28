"""Actual extended-ST/CI4/TLUT three-point diagnostics, never GPU acceptance.

Includes real source outer-period edges and all64 preserved used witnesses.
No vertex clipping, owner edit, alpha/filter switch or source-corner wrap.
"""
import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import textwrap
import traceback
import numpy as np
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.gyarados import emit_periodic_face_passes as E
from scripts.gyarados.inspect_native_tile_seams import decode_packet,three_point,seam_samples


def repeat_three_point(image,st):
    base=np.floor(st).astype(int);fraction=st-base;x,y=fraction[:,0:1],fraction[:,1:2];h,w=image.shape[:2]
    def fetch(dx,dy):return image[(base[:,1]+dy)%h,(base[:,0]+dx)%w].astype(float)
    a,b,c,d=fetch(0,0),fetch(1,0),fetch(0,1),fetch(1,1)
    return np.where(x+y<=1,a*(1-x-y)+b*x+c*y,d*(x+y-1)+b*(1-y)+c*(1-x))


def samples(face,weights,passes,packets,costume,atlas):
    q=np.asarray([three_point(packets[face['material'],p['tile'],costume],weights@p['actual_ST'])for p in passes])
    alpha=q[:,:,3];survives=alpha>8;count=survives.sum(0);index=np.arange(len(weights))
    first=survives.argmax(0);last=len(q)-1-survives[::-1].argmax(0)
    left,right=q[first,index,:3].copy(),q[last,index,:3].copy();left[count==0]=0;right[count==0]=0
    global_st=weights@np.asarray(face['global_ST']);reference=repeat_three_point(atlas,global_st)[:,:3]
    return dict(count=count,left=left,right=right,reference=reference,global_ST=global_st,q=q,alpha=alpha,
                difference=np.abs(left-right).max(1),left_error=np.abs(left-reference).max(1),right_error=np.abs(right-reference).max(1))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for name in('textures','program','output'):p.add_argument('--'+name,type=Path,required=True)
    for name in('textures-sha256','program-sha256'):p.add_argument('--'+name,required=True)
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(pass_all=False,measurement_completed=False,seams_accepted=False,GPU_verified=False,cache_or_fighter_accepted=False,metrics=[],used_outer_witness_rows=[],worst_source_face_rows=[])
    def save():(out/'periodic-native-seams.json').write_bytes(E.encode(result))
    try:
        program=E.read(a.program/'periodic-face-pass-program.json');proof=E.read(a.textures/'runtime-textures.json')
        if (E.FULL16_REVIEW is None or program['actual_source_full16_review_sha256']!=E.FULL16_REVIEW
                or E.sha(a.program/'periodic-face-pass-program.json')!=a.program_sha256 or E.sha(a.textures/'runtime-textures.json')!=a.textures_sha256
                or not program['pass_all']or program['helper_sha256']!=E.sha(E.__file__)or program['actual_textures_sha256']!=a.textures_sha256
                or proof['helper_sha256']!=E.RGB_HELPER or not proof['pass_all']):raise ValueError('Actual same-RGBV2/pinned full16 reviewed extended packet program required')
        original=json.loads(program['original_RGBV2_emitter_RAW'])
        if hashlib.sha256(program['original_RGBV2_emitter_RAW'].encode()).hexdigest()!=program['actual_emitter_sha256']:
            raise ValueError('Actual original RGBV2 packet/source association changed')
        blob=(a.program/'native-tile-packets.bin').read_bytes();bank=(a.program/'native-ST-s10.5-bank.bin').read_bytes()
        if hashlib.sha256(blob).hexdigest()!=program['packet_bank_sha256']or hashlib.sha256(bank).hexdigest()!=program['ST_bank_sha256']:
            raise ValueError('Actual periodic packet/ST bytes changed')
        prefix=program['original_ST_prefix_bytes']
        if hashlib.sha256(bank[:prefix]).hexdigest()!=original['ST_bank_sha256']or hashlib.sha256(blob).hexdigest()!=original['packet_bank_sha256']:
            raise ValueError('All old6328 ST records and64 shader packets must remain RAW exact')
        rows={r['material']:r for r in proof['rows']};packets={};meta={}
        for row in program['packets']:
            image,_,_,_=decode_packet(blob,row);key=(row['material'],row['tile'],row['costume']);packets[key]=image;meta[key]=row
        if len(packets)!=64:raise ValueError('All64 actual CI4/TLUT/default-state packets required')
        byface=defaultdict(list);old_byface=defaultdict(list);offsets=set();triangles=program['original5598_triangles']
        for row in program['triangle_passes']:
            face=triangles[row['face']];packet=meta[row['material'],row['tile'],'normal'];at=row['ST_bank_offset']
            actual=np.asarray(struct.unpack_from('>6h',bank,at)).reshape(3,2);period=np.asarray(row['whole_triangle_virtual_tile_period'])
            expected=np.rint((np.asarray(face['global_ST'])-np.asarray(packet['source_global_ST_tile_origin'])-period)*32).astype(int)
            if at in offsets or row['material']!=face['material']or not np.array_equal(actual,expected):raise ValueError('Actual whole-source-corner ST/period attribution changed')
            offsets.add(at);parsed=dict(**row,actual_ST=actual/32);byface[row['face']].append(parsed)
            if row['retained_actual_original_pass']:old_byface[row['face']].append(parsed)
        if len(byface)!=5598 or len(offsets)!=6943 or offsets!=set(range(0,len(bank),12))or sum(map(len,old_byface.values()))!=6328:
            raise ValueError('Every original5598 face,6328 old and615 new pass must be represented exactly once')
        atlases={};heatmaps={};metrics={}
        for material,row in rows.items():
            if not material.startswith('Body'):continue
            w,h=row['atlas_dimensions']
            for costume in('normal','shiny'):
                atlas=np.zeros((h,w,4),np.uint8)
                for tile in row['tiles']:
                    x,y,iw,ih,b=[tile[k]for k in('source_x','source_y','width','height','border')]
                    atlas[y:y+ih,x:x+iw]=packets[material,tile['index'],costume][b:b+ih,b:b+iw]
                atlases[material,costume]=atlas;heatmaps[material,costume]=np.zeros((h,w,3),np.uint8)
                metrics[material,costume]=dict(material=material,costume=costume,source_faces_sampled=0,samples=0,prior_program_proxy_holes=0,extended_program_proxy_holes=0,
                    extended_multiple_alpha_survivors=0,maximum_first_last_RGB_difference=0.,maximum_first_vs_periodic_stitched_error=0.,maximum_last_vs_periodic_stitched_error=0.)
        for face in triangles:
            material=face['material']
            if not material.startswith('Body'):continue
            row=rows[material];w,h=row['atlas_dimensions']
            boundaries=[sorted({0,w,*[t['source_x']for t in row['tiles']]}),sorted({0,h,*[t['source_y']for t in row['tiles']]})]
            weights,_=seam_samples(face['global_ST'],boundaries)
            if not len(weights):continue
            for costume in('normal','shiny'):
                data=samples(face,weights,byface[face['face']],packets,costume,atlases[material,costume]);before=samples(face,weights,old_byface[face['face']],packets,costume,atlases[material,costume]);m=metrics[material,costume]
                m['source_faces_sampled']+=1;m['samples']+=len(weights);m['prior_program_proxy_holes']+=int(np.count_nonzero(before['count']==0));m['extended_program_proxy_holes']+=int(np.count_nonzero(data['count']==0));m['extended_multiple_alpha_survivors']+=int(np.count_nonzero(data['count']>1))
                for field,value in(('maximum_first_last_RGB_difference',data['difference']),('maximum_first_vs_periodic_stitched_error',data['left_error']),('maximum_last_vs_periodic_stitched_error',data['right_error'])):m[field]=max(m[field],float(value.max()))
                heat=heatmaps[material,costume]
                for i,point in enumerate(data['global_ST']):
                    x,y=np.floor(point).astype(int)%[w,h];color=np.asarray([255 if data['count'][i]==0 else min(255,max(data['left_error'][i],data['right_error'][i])*4),150 if data['count'][i]>1 else 0,min(255,data['difference'][i]*4)],np.uint8);heat[y,x]=np.maximum(heat[y,x],color)
                worst=int(np.argmax(np.maximum(data['left_error'],data['right_error'])))
                result['worst_source_face_rows'].append(dict(face=face['face'],material=material,costume=costume,original_source_barycentric_weights=weights[worst].tolist(),source_global_ST=data['global_ST'][worst].tolist(),prior_proxy_survivors=int(before['count'][worst]),extended_proxy_survivors=int(data['count'][worst]),
                    actual_tiles_and_whole_periods=[[p['tile'],p['whole_triangle_virtual_tile_period']]for p in byface[face['face']]],filtered_actual_RGBA=data['q'][:,worst].tolist(),maximum_RGB_error=float(max(data['left_error'][worst],data['right_error'][worst]))))
                result['worst_source_face_rows'].sort(key=lambda r:(r['extended_proxy_survivors']==0,r['maximum_RGB_error']),reverse=True);del result['worst_source_face_rows'][256:]
        witness_path=ROOT/'artifacts/gyarados/runtime-fit-20261128/native-tile-packets-v1/seams-v1/used-outer-periodic-boundary-subset-v1.json'
        if E.sha(witness_path)!=E.OUTER_WITNESS:raise ValueError('Actual original used outer source witness changed')
        witness=E.read(witness_path)
        for row in witness['rows']:
            face=triangles[row['face']];weights=np.asarray([row['source_barycentric_weights']])
            for costume in('normal','shiny'):
                key=(face['material'],costume);new=samples(face,weights,byface[face['face']],packets,costume,atlases[key]);old=samples(face,weights,old_byface[face['face']],packets,costume,atlases[key])
                result['used_outer_witness_rows'].append(dict(face=face['face'],material=face['material'],costume=costume,source_barycentric_weights=weights[0].tolist(),prior_RGBV2_program_proxy_survivors=int(old['count'][0]),extended_program_proxy_survivors=int(new['count'][0]),
                    original_source_witness_global_ST=row['source_global_ST'],actual_extended_filtered_RGBA=new['q'][:,0].tolist()))
        if len(witness['rows'])!=64 or len(result['used_outer_witness_rows'])!=128:raise ValueError('All64 actual outer source witnesses in both palettes required')
        boards=[]
        for key,heat in heatmaps.items():
            board=Image.new('RGB',(1024,570),(24,31,43));draw=ImageDraw.Draw(board);draw.text((8,8),key[0]+' '+key[1]+' / actual extended source-period ST + unchanged CI4/TLUT',fill='white')
            draw.text((8,28),'CPU three-point full-coverage proxy only. No GPU/filter/cache adoption.',fill=(205,215,230));board.paste(Image.fromarray(atlases[key][:,:,:3]).resize((512,256),Image.Resampling.NEAREST),(0,57));board.paste(Image.fromarray(heat).resize((512,256),Image.Resampling.NEAREST),(512,57));draw.multiline_text((8,330),textwrap.fill(json.dumps(metrics[key],sort_keys=True),125),fill='white',spacing=5)
            path=out/(key[0]+'-'+key[1]+'-periodic-source-face-diagnostics.png');board.save(path);boards.append(dict(image=path.name,sha256=E.sha(path)))
        result.update(pass_all=True,measurement_completed=True,schema='gyarados-actual-periodic-source-face-three-point-diagnostics-v1',helper_sha256=E.sha(__file__),
            actual_program_sha256=a.program_sha256,actual_textures_sha256=a.textures_sha256,actual_packet_bank_sha256=program['packet_bank_sha256'],actual_ST_bank_sha256=program['ST_bank_sha256'],
            all64_CI4_TLUT_material_packets_decoded=True,all6943_actual_ST_records_preserve5598_source_faces=True,original6328_ST_prefix_RAW_exact=True,metrics=list(metrics.values()),boards=boards,
            CPU_model='Existing Float64 three-point interpolation of actual emitted s10.5 ST; inherited packet clamp, alpha>8 full-coverage proxy. Comparison uses periodic stitched native interiors.',
            boundary='No RDP integer/perspective/Z/coverage/blending/fog/dither/VI prediction, complete model/cache/resource/costume loader, posed geometry or GPU acceptance')
        save();print(json.dumps(dict(pass_all=True,measurement_completed=True,ST_passes=6943,outer_witness_palette_rows=128,seams_accepted=False)))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
