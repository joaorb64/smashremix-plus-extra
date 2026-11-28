"""Actual CI4/TLUT/Gfx/ST packet study, not a fitted fighter or cache proof.

Uses the existing material block/state generator unchanged. Only this owned
packet study encodes RGB555 alpha0 palette words explicitly, because the shared
RGBA5551 encoder intentionally zeroes transparent RGB. Native pointers here
are bank-relative relocation operands, not a loaded game resource.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import sys
import traceback
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import materials as MAT
from scripts.gyarados.inspect_supplied import NS,dae_inventory
from scripts.gyarados.plan_native_contract import arrays

SOURCE='92dc295b75c3e665ff9613316b525c9e7a87fd37811741c296eae619662e12df'
RECOVERY='8dc4baf86e41eeb2e07fe35b8c1143ea21d3fa4aa85f27493c07109503f5e29b'
RGB_HELPER='9fc73e00c7efce62c2a36ebe046c120178cc07827f57bf8dbda86b6a466c7be4'
DAE='1b10615dbb2f81feb0c9ea1727035eae4175422a4e542d7aaf084128d8dc22ce'


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())


def source_triangles(source,proof):
    root=ET.parse(source).getroot();inventory=dae_inventory(source);symbols={n.get('symbol'):n.get('target').lstrip('#')for n in root.findall('.//c:instance_material',NS)};regions={r['id']:Path(r['diffuse_bindings'][0]['source_path']).stem.removeprefix('pm0130_00_')for r in inventory['materials']};mesh=root.find('c:library_geometries/c:geometry/c:mesh',NS);values=arrays(mesh);periods=proof['measured_source_material_layout_budget']['whole_material_common_integer_ST_periods'];rows={r['material']:r for r in proof['rows']};result=[]
    for primitive in mesh.findall('c:triangles',NS):
        region=regions[symbols[primitive.get('material')]];inputs={i.get('semantic'):i for i in primitive.findall('c:input',NS)};stride=1+max(int(i.get('offset'))for i in inputs.values());raw=np.asarray([int(x)for x in primitive.find('c:p',NS).text.split()]).reshape(-1,3,stride);ui=inputs['TEXCOORD'];name=ui.get('source').lstrip('#');node=next(n for n in mesh.findall('c:source',NS)if n.get('id')==name);accessor=node.find('c:technique_common/c:accessor',NS);params=[n.get('name')for n in accessor.findall('c:param',NS)];count=int(accessor.get('count'));step=int(accessor.get('stride','1'));offset=int(accessor.get('offset','0'));uv=np.asarray(values[name])[offset:offset+count*step].reshape(count,step)[:,[params.index('S'),params.index('T')]];period=np.asarray(periods[region]);dimensions=np.asarray(rows[region]['atlas_dimensions'])
        for triangle in raw:
            original=uv[triangle[:,int(ui.get('offset'))]];normalized=original-period
            if normalized.min()< -1e-6 or normalized.max()>1.000001:raise ValueError('Explicit common whole-material period no longer contains original triangle')
            st=normalized.copy();st[:,1]=1-st[:,1];st*=dimensions
            result.append(dict(face=len(result),material=region,original_UV=original.tolist(),common_integer_period=period.tolist(),global_ST=st.tolist()))
    if len(result)!=5598:raise ValueError('All actual5598 source faces required')
    return result


def palette_words(image):
    colors=image.getpalette('RGB')or[];alpha=image.info.get('transparency',255);rgba=[]
    for i in range(16):
        a=alpha[i]if isinstance(alpha,bytes)and i<len(alpha)else(0 if isinstance(alpha,int)and alpha==i else 255);c=colors[i*3:i*3+3]
        if len(c)!=3:raise ValueError('Actual paletted CI4 source must carry16 palette slots')
        rgba.append((*c,a))
    return b''.join(struct.pack('>H',((r>>3)<<11)|((g>>3)<<6)|((b>>3)<<1)|int(a>=128))for r,g,b,a in rgba)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--recovery',type=Path,required=True);p.add_argument('--textures',type=Path,required=True);p.add_argument('--textures-sha256',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(pass_all=False,installed=False,native_fighter_or_cache_accepted=False)
    def save():(out/'emitted-tile-packets.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        recovery=read(a.recovery/'source-recovery.json');proof=read(a.textures/'runtime-textures.json')
        if re.fullmatch('[0-9a-f]{64}',a.textures_sha256)is None or sha(a.textures/'runtime-textures.json')!=a.textures_sha256 or not proof['pass_all']or proof['schema']!='gyarados-paired-RGB-transparent-guard-study-v1'or proof['helper_sha256']!=RGB_HELPER or sha(a.recovery/'source-recovery.json')!=RECOVERY or sha(recovery['candidate'])!=SOURCE or proof['editable_source_sha256']!=SOURCE:raise ValueError('Actually passed RGB guard/recovered source identities required')
        if not proof['source_filter_not_changed']or not proof['opaque_to_transparent_guard_RGB_exact']or proof['native_tile_program_emitted']or proof['accepted_visual_fit']:raise ValueError('Preserve source-only guard study boundaries')
        source=ROOT/'artifacts/giants/supplied-20261127/Gyarados/original/Pokemon XY/Gyarados/GyaradosM_OpenCollada.DAE'
        if sha(source)!=DAE:raise ValueError('Original full5598 source changed')
        blob=bytearray();packets=[];bank=bytearray();passes=[];triangles=source_triangles(source,proof);byregion={r['material']:r for r in proof['rows']}
        def append(data):
            while len(blob)%8:blob.append(0)
            offset=len(blob);blob.extend(data);return offset
        for row in proof['rows']:
            for tile in row['tiles']:
                index_offset=None
                for costume,entry in zip(('normal','shiny'),tile['outputs']):
                    path=Path(entry['path'])
                    if sha(path)!=entry['sha256']:raise ValueError('Actual RGB-guard PNG changed')
                    with Image.open(path)as image:
                        if image.mode!='P'or image.size!=(tile['tile_width'],tile['tile_height']):raise ValueError('Actual paletted bounded tile required')
                        original_indices=np.asarray(image).copy();pal=palette_words(image)
                    material=MAT.Material(row['material']+'_'+str(tile['index'])+'_'+costume,None,b'',a.textures,[MAT.load_indexed(path)],{},1)
                    if material.format!='CI4'or material.w*material.h//2>2048 or len(material.images)!=1 or material.costume_map!=[[0,0]]or material.uses_mobj():raise ValueError('Exactly one inline native CI4/TLUT material packet required')
                    if index_offset is None:index_offset=append(material.images[0])
                    elif bytes(blob[index_offset:index_offset+len(material.images[0])])!=material.images[0]:raise ValueError('Paired palettes no longer share exact native indices')
                    if bytes(np.stack((original_indices[:,::2]<<4,original_indices[:,1::2]),axis=-1).sum(axis=-1).astype(np.uint8).ravel())!=material.images[0]:raise ValueError('Shared writer changed original CI4 index bytes')
                    # Local explicit RGB555 alpha0. Shared encoder/state/filter
                    # implementation and every other character remain untouched.
                    generic_palette=material.palettes[0];material.palettes=[pal];palette_offset=append(pal);block,fix=material.block(0);code=bytearray(MAT.g(0xE7000000)+MAT.g(MAT.FILTER_CMD,MAT.FILTER['bilinear'])+b''.join(MAT.g(*c)for c in material.state_commands())+block+MAT.g(0xDF000000));prefix=len(code)-len(block)-8;relocations=[]
                    for relative,kind in fix:
                        target=index_offset if kind=='image'else palette_offset;struct.pack_into('>I',code,prefix+relative+4,target);relocations.append(dict(field_relative=prefix+relative+4,target_bank_offset=target,kind=kind))
                    dl=append(code);packets.append(dict(material=row['material'],tile=tile['index'],costume=costume,source_PNG_sha256=entry['sha256'],width=material.w,height=material.h,stride=material.stride,image_offset=index_offset,image_bytes=len(material.images[0]),palette_offset=palette_offset,palette_bytes=32,display_offset=dl,display_bytes=len(code),relocations=relocations,source_global_ST_tile_origin=tile['source_global_ST_tile_origin'],source_interior=[tile[k]for k in('source_x','source_y','width','height')],generic_transparent_RGB_words_lost=sum(a!=b for a,b in zip(struct.unpack('>16H',generic_palette),struct.unpack('>16H',pal))),native_palette_alpha0_RGB_preserved=True))
        for triangle in triangles:
            row=byregion[triangle['material']];st=np.asarray(triangle['global_ST']);lo,hi=st.min(axis=0),st.max(axis=0);selected=0
            for tile in row['tiles']:
                x,y,w,h=[tile[k]for k in('source_x','source_y','width','height')]
                if hi[0]<x-1e-6 or lo[0]>x+w+1e-6 or hi[1]<y-1e-6 or lo[1]>y+h+1e-6:continue
                local=(st-np.asarray(tile['source_global_ST_tile_origin']))*32;quantized=np.rint(local).astype(int)
                if np.abs(quantized).max()>32767:raise ValueError('Native whole-triangle ST needs explicit representable fit, no saturation allowed')
                offset=len(bank);bank.extend(struct.pack('>6h',*quantized.ravel()));passes.append(dict(face=triangle['face'],material=triangle['material'],tile=tile['index'],ST_bank_offset=offset));selected+=1
            if not selected:raise ValueError('An original source face lost all tile passes')
        expected=proof['measured_source_material_layout_budget']
        if len(packets)!=expected['used_material_tiles']*2 or len(passes)!=expected['conservative_bbox_triangle_passes']or len(packets)!=64 or len(blob)>=0x3FFFC:raise ValueError('Actual bounded32 paired packet/6328 ST-pass layout changed')
        (out/'native-tile-packets.bin').write_bytes(blob);(out/'native-ST-s10.5-bank.bin').write_bytes(bank)
        result.update(pass_all=True,schema='gyarados-emitted-RGB-guard-tile-packets-v1',helper_sha256=sha(__file__),shared_materials_sha256=sha(ROOT/'scripts/ssb64_model/materials.py'),textures_sha256=a.textures_sha256,editable_source_sha256=SOURCE,source_recovery_sha256=RECOVERY,original_DAE_sha256=DAE,packet_bank_sha256=sha(out/'native-tile-packets.bin'),ST_bank_sha256=sha(out/'native-ST-s10.5-bank.bin'),actual_packet_bank_bytes=len(blob),actual_ST_diagnostic_bank_bytes=len(bank),packets=packets,triangle_passes=passes,original5598_triangles=triangles,
            default_filter_alpha_coverage_preserved=True,source_ST_half_texel_offset_added=False,source_common_integer_periods_preserved=True,all5598_source_triangles_retained=True,
            boundaries=['Real CI4 index/TLUT/material Gfx bytes and s10.5 ST pairs only; packet pointers are bank-relative relocation operands, not a loaded native resource',
                'No fitted3D vertices, source geometry changes, rigid ownership/cache32 schedule, complete fighter File/resource budget or costume loader acceptance',
                'Alpha0 RGB is encoded character-locally; shared materials/importer/MIPS helpers remain unchanged',
                'Default G_TF_BILERP and shared alpha/coverage commands remain exact; native filter seam inspection and GPU review are separate'])
        if sha(recovery['candidate'])!=SOURCE or sha(a.textures/'runtime-textures.json')!=a.textures_sha256:raise ValueError('Read-only packet emitter changed source/guard receipt')
        save();print(json.dumps(dict(pass_all=True,native_packets=64,source_ST_passes=len(passes),fighter_or_cache_accepted=False)))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
