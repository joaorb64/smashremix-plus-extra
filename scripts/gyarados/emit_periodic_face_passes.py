"""Whole-source-face virtual-period/filter ST program, no geometry adoption.

Reuses actual RGBV2 CI4/TLUT/material bytes unchanged. Original6328 ST records
stay an exact prefix; conservative whole-triangle copies add only615 records.
The real RGBV2 full16 root review must be pinned before this job can execute.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import sys
import traceback
import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.gyarados.emit_native_tile_packets import source_triangles,SOURCE,RECOVERY,DAE
from scripts.gyarados.inspect_native_tile_seams import decode_packet

RGB_HELPER='507678946028f113041c2db75c3c67c9c076a90fffd7287c6bcac00bcb1f4483'
RGB_EMITTER_ADAPTER='78c565c18324ed6b8f1cb98c85183cad831d331c3ac1ec567a5d4d2972cbdbbd'
BASE_EMITTER='bc1c3436ecf2b118ba31f139f7e46832fa3034b5b07bfcfd399f5b1adb7a27b0'
OUTER_WITNESS='3fe20841665e84806f95979cbb600e5498c3b25713b55151038f87333bf95f5f'
PLAN='3551d149ee158f4bc580727b1d407680a24093fe39c6002be35d78b45e747df0'
FULL16_REVIEW=None # Actual completed RGBV2 source-image root review only.


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_bytes())
def encode(value):return(json.dumps(value,indent=2)+'\n').encode()


def build_passes(proof,emitted,bank):
    """No pixel/position/UV edit: translate each complete ST triangle once."""
    rows={r['material']:r for r in proof['rows']};triangles=emitted['original5598_triangles']
    if len(triangles)!=5598 or len(emitted['triangle_passes'])!=6328 or len(bank)!=6328*12:
        raise ValueError('Actual original5598 faces/6328 complete ST records required')
    passes=[];keys=set()
    for original in emitted['triangle_passes']:
        row=dict(original);row.update(whole_triangle_virtual_tile_period=[0,0],retained_actual_original_pass=True)
        passes.append(row);keys.add((row['face'],row['tile'],0,0))
    output=bytearray(bank);extra=Counter();material_counts=Counter();maximum=int(np.abs(np.frombuffer(bank,dtype='>i2').astype(int)).max())
    catalogs={}
    for material,row in rows.items():
        if not material.startswith('Body'):continue
        width,height=row['atlas_dimensions'];catalog=[]
        for tile in row['tiles']:
            for dx in(-width,0,width):
                for dy in(-height,0,height):
                    x,y,w,h=[tile[k]for k in('source_x','source_y','width','height')]
                    catalog.append((tile,dx,dy,[x+dx,y+dy],[x+dx+w,y+dy+h]))
        catalogs[material]=(catalog,np.asarray([r[3]for r in catalog]),np.asarray([r[4]for r in catalog]))
    for face in triangles:
        material=face['material']
        if not material.startswith('Body'):continue
        row=rows[material];width,height=row['atlas_dimensions']
        if(width,height)!=(256,128):raise ValueError('Actual reviewed paired256x128 body layout required')
        st=np.asarray(face['global_ST'],float);lo,hi=st.min(0),st.max(0);reference=np.rint(st*32).astype(int)
        catalog,origins,ends=catalogs[material]
        # Opaque centers are x..x+w-1. Their three-point support reaches
        # x-1..x+w: the old upper bbox is already one past the last center.
        selected=np.flatnonzero(np.all(hi>=origins-1-1e-6,axis=1)&np.all(lo<=ends+1e-6,axis=1))
        for at in selected:
            tile,dx,dy,_,_=catalog[at];key=(face['face'],tile['index'],dx,dy)
            if key in keys:continue
            shifted_origin=np.asarray(tile['source_global_ST_tile_origin'])+np.asarray([dx,dy])
            quantized=np.rint((st-shifted_origin)*32).astype(int)
            if not np.array_equal(quantized-quantized[0],reference-reference[0]):raise ValueError('Whole-triangle period changed original quantized UV deltas')
            peak=int(np.abs(quantized).max());maximum=max(maximum,peak)
            if peak>32767:raise ValueError('Actual whole-triangle signed10.5 overflow; no clamp or per-corner wrap')
            offset=len(output);output.extend(struct.pack('>6h',*quantized.ravel()));keys.add(key)
            kind='periodic'if dx or dy else'neighbor_filter'
            extra[kind]+=1;material_counts[material]+=1
            passes.append(dict(face=face['face'],material=material,tile=tile['index'],ST_bank_offset=offset,
                               whole_triangle_virtual_tile_period=[dx,dy],retained_actual_original_pass=False,
                               original_corner_UV_deltas_preserved=True,conservative_reason=kind))
    if(len(passes),extra['periodic'],extra['neighbor_filter'],len(output)-len(bank),maximum)!=(6943,327,288,7380,2327):
        raise ValueError('Actual unchanged measured6943/327/288/7380/2327 periodic-filter plan differs: '+str((len(passes),extra['periodic'],extra['neighbor_filter'],len(output)-len(bank),maximum)))
    if bytes(output[:len(bank)])!=bank or {r['face']for r in passes}!=set(range(5598)):
        raise ValueError('Original every6328 pass/all5598 source faces must remain exact')
    return bytes(output),passes,dict(periodic=extra['periodic'],neighbor_filter=extra['neighbor_filter'],per_material=dict(material_counts),maximum_absolute_s10_5=maximum)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for name in('textures','emitted','review','output'):p.add_argument('--'+name,type=Path,required=True)
    for name in('textures-sha256','emitter-sha256','review-sha256'):p.add_argument('--'+name,required=True)
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(pass_all=False,source_or_native_adopted=False,cache_or_GPU_accepted=False)
    def save():(out/'periodic-face-pass-program.json').write_bytes(encode(result))
    try:
        if FULL16_REVIEW is None or a.review_sha256!=FULL16_REVIEW or sha(a.review)!=FULL16_REVIEW:
            raise ValueError('Actual completed RGBV2 full16 source root review must be pinned before new packet work')
        if any(re.fullmatch('[0-9a-f]{64}',h)is None for h in(a.textures_sha256,a.emitter_sha256)):
            raise ValueError('Actual completed RGBV2 texture/packet identities required')
        proof=read(a.textures/'runtime-textures.json');emitted=read(a.emitted/'emitted-tile-packets.json');review=read(a.review)
        if (sha(a.textures/'runtime-textures.json')!=a.textures_sha256 or sha(a.emitted/'emitted-tile-packets.json')!=a.emitter_sha256
                or not proof['pass_all']or proof['helper_sha256']!=RGB_HELPER or proof['neighbor_source_ring_revision']!=2
                or not emitted['pass_all']or emitted['textures_sha256']!=a.textures_sha256 or emitted['editable_source_sha256']!=SOURCE
                or emitted['helper_sha256']!=BASE_EMITTER or emitted['adapter_helper_sha256']!=RGB_EMITTER_ADAPTER):
            raise ValueError('Actual same-source passed RGBV2 and emitted64 packet inputs required')
        if (review['schema']!='gyarados-root-full16-neighbor-source-RGB-review-v2'or not review['personally_reviewed_all16_source_views']
                or not review['accepted_to_prepare_periodic_emitted_packet_study']or review['actual_textures_sha256']!=a.textures_sha256
                or len(review['actual16_images_RAW'])!=16 or any(sha(n)!=h for n,h in review['actual16_images_RAW'].items())):
            raise ValueError('Actual viewed16 RGBV2 images and source-appearance acceptance required, not a numerical material pass')
        evidence=ROOT/'artifacts/gyarados/runtime-fit-20261128/native-tile-packets-v1/seams-v1'
        if sha(evidence/'used-outer-periodic-boundary-subset-v1.json')!=OUTER_WITNESS or sha(evidence/'virtual-periodic-filter-pass-plan-v1.json')!=PLAN:
            raise ValueError('Actual used outer-periodic witnesses and unchanged virtual plan required')
        blob=(a.emitted/'native-tile-packets.bin').read_bytes();bank=(a.emitted/'native-ST-s10.5-bank.bin').read_bytes()
        if hashlib.sha256(blob).hexdigest()!=emitted['packet_bank_sha256']or hashlib.sha256(bank).hexdigest()!=emitted['ST_bank_sha256']or len(emitted['packets'])!=64:
            raise ValueError('Actual complete64 CI4/TLUT/material bytes and original ST bank changed')
        decoded=[]
        for packet in emitted['packets']:
            _,_,_,words=decode_packet(blob,packet);decoded.append(dict(material=packet['material'],tile=packet['tile'],costume=packet['costume'],actual_words=words))
        dae=ROOT/'artifacts/giants/supplied-20261127/Gyarados/original/Pokemon XY/Gyarados/GyaradosM_OpenCollada.DAE'
        if sha(dae)!=DAE or source_triangles(dae,proof)!=emitted['original5598_triangles']:
            raise ValueError('Actual original source-face UV/ST association changed')
        extended,passes,stats=build_passes(proof,emitted,bank)
        (out/'native-tile-packets.bin').write_bytes(blob);(out/'native-ST-s10.5-bank.bin').write_bytes(extended)
        result.update(pass_all=True,schema='gyarados-whole-source-face-periodic-filter-ST-program-v1',helper_sha256=sha(__file__),
            actual_textures_sha256=a.textures_sha256,actual_emitter_sha256=a.emitter_sha256,actual_source_full16_review_sha256=FULL16_REVIEW,
            actual_outer_source_witness_sha256=OUTER_WITNESS,actual_virtual_filter_plan_sha256=PLAN,original_source_sha256=SOURCE,original_recovery_sha256=RECOVERY,
            all64_packet_bytes_RAW_unchanged=True,packet_bank_sha256=sha(out/'native-tile-packets.bin'),ST_bank_sha256=sha(out/'native-ST-s10.5-bank.bin'),
            packets=emitted['packets'],original_RGBV2_emitter_RAW=(a.emitted/'emitted-tile-packets.json').read_bytes().decode(),
            original6328_ST_bytes_exact_prefix=True,original_ST_prefix_bytes=len(bank),actual_program_passes=len(passes),triangle_passes=passes,
            original5598_triangles=emitted['original5598_triangles'],actual_packet_material_rows=decoded,statistics=stats,
            all5598_positions_faces_UV_weights_pixels_unchanged=True,no_barycentric_vertex_or_owner_reassignment=True,
            native_filter_alpha_coverage_TMEM_words_unchanged=True,cache32_MIN9_engine37_and_0x3FFFC_caps_unchanged=True,
            boundary='Bank-relative actual shader/ST reference program only; no fitted3D vertices, geometry display/cache emission, loaded resource, hardware filter or GPU acceptance')
        save();print(json.dumps(dict(pass_all=True,source_faces=5598,ST_passes=6943,packet_bytes_unchanged=True,native_or_cache_accepted=False)))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
