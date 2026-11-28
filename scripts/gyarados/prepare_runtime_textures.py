"""Separate source-derived64-square CI4 normal/shiny texture candidate.

Original source pixels/UVs/skins stay untouched. Both costume palettes use the
same indices, optimized jointly from their actual corresponding source colors.
This establishes a bounded TMEM study, not an accepted visual/native fighter.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback

import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
RECOVERY='8dc4baf86e41eeb2e07fe35b8c1143ea21d3fa4aa85f27493c07109503f5e29b'
REVIEW='9eb172e68846f34525fa9c17465369008d48b15d2875da8614afb93bd9a7dd93'
SOURCE='92dc295b75c3e665ff9613316b525c9e7a87fd37811741c296eae619662e12df'
NAMES=('BodyA1','BodyB1','Eye1','Iris1')
SOURCE_IMAGES=dict(BodyA1='Map #28',BodyB1='Map #26',Eye1='Map #27',Iris1='Map #29')


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())


def clusters(points,k):
    """Deterministic weighted six-channel color fit; no random/library relock."""
    unique,inverse,counts=np.unique(points,axis=0,return_inverse=True,return_counts=True)
    k=min(k,len(unique));centers=[unique[counts.argmax()].astype(float)]
    while len(centers)<k:
        distance=np.min(np.sum((unique[:,None,:]-np.asarray(centers)[None,:,:])**2,axis=2),axis=1)
        centers.append(unique[np.argmax(distance*counts)].astype(float))
    centers=np.asarray(centers)
    for _ in range(40):
        assignment=np.sum((unique[:,None,:]-centers[None,:,:])**2,axis=2).argmin(axis=1)
        new=centers.copy()
        for i in range(k):
            selected=assignment==i
            if selected.any():new[i]=np.average(unique[selected],axis=0,weights=counts[selected])
        if np.max(np.abs(new-centers))<1e-7:break
        centers=new
    # Quantize the actual runtime palette to RGBA5551 channels, then choose
    # nearest joint-costume entries again using those exact five-bit colors.
    centers=np.clip(np.rint(centers),0,31).astype(np.uint8)
    assignment=np.sum((points[:,None,:].astype(float)-centers[None,:,:])**2,axis=2).argmin(axis=1)
    return assignment,centers


def paired_palette(normal,shiny):
    a,b=[np.asarray(image.resize((64,64),Image.Resampling.BOX),np.uint8).reshape(-1,4) for image in(normal,shiny)]
    alpha=((a[:,3]>=128).astype(int)*2+(b[:,3]>=128)).astype(int)
    groups,counts=np.unique(alpha,return_counts=True)
    budgets={int(g):1 for g in groups}
    for _ in range(16-len(groups)):
        g=max(groups,key=lambda g:(counts[np.flatnonzero(groups==g)[0]]/budgets[int(g)],-int(g)))
        budgets[int(g)]+=1
    indices=np.zeros(4096,np.uint8);palettes=[[],[]]
    for group in groups:
        selected=alpha==group
        points=np.concatenate((a[selected,:3]>>3,b[selected,:3]>>3),axis=1)
        assigned,colors=clusters(points,budgets[int(group)])
        offset=len(palettes[0]);indices[selected]=assigned+offset
        for costume in range(2):
            opaque=bool(int(group)&(2 if costume==0 else 1))
            for color in colors[:,costume*3:costume*3+3]:
                rgb=((color.astype(int)<<3)|(color.astype(int)>>2)).tolist()
                palettes[costume].append(rgb+[255 if opaque else 0])
    if len(palettes[0])>16 or int(indices.max())>=16:raise ValueError('Bounded actual CI4 palette overflow')
    return indices.reshape(64,64),palettes


def write_paletted(path,indices,palette):
    image=Image.fromarray(indices,'P')
    image.putpalette([v for color in palette for v in color[:3]]+[0]*(768-3*len(palette)))
    image.info['transparency']=bytes([c[3]for c in palette]+[0]*(256-len(palette)))
    image.save(path,bits=4,optimize=False)
    check=Image.open(path)
    if check.mode!='P' or not np.array_equal(np.asarray(check),indices):raise ValueError('Saved actual runtime CI4 index bytes changed')
    return check.convert('RGBA')


def metrics(original,candidate):
    source=np.asarray(original,np.int16)
    fitted=np.asarray(candidate.resize(original.size,Image.Resampling.BILINEAR),np.int16)
    visible=source[:,:,3]>=128
    errors=(source[:,:,:3]-fitted[:,:,:3]).astype(float)
    return dict(full_source_pixels=int(source.shape[0]*source.shape[1]),
        visible_RGB_RMS=float(np.sqrt(np.mean(errors[visible]**2))),
        maximum_visible_channel_error=float(np.abs(errors[visible]).max()),
        alpha_coverage_disagreement_pixels=int(np.count_nonzero(visible!=(fitted[:,:,3]>=128))),
        comparison='Actual native5551 palette +64-square derived image, bilinear UV-normalized reconstruction at full source resolution')


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole lease required')
    p=argparse.ArgumentParser();p.add_argument('--recovery',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();base=a.recovery.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    try:
        recovery=read(base/'source-recovery.json')
        if (sha(base/'source-recovery.json')!=RECOVERY or sha(recovery['candidate'])!=SOURCE
                or sha(base/'reference-rigid-views-v1/root-full-source-visual-review-v1.json')!=REVIEW or not recovery['pass_all']):
            raise ValueError('Actual62/40 recovery +33 posed study +completed16 original/rigid views required')
        source=ROOT/'artifacts/giants/supplied-20261127/Gyarados'
        inventory=read(source/'inventory.json');files={r['path']:r['sha256'] for r in inventory['files']}
        rows=[]
        for name in NAMES:
            originals=[];paths=[]
            for folder in('images','images_shiny'):
                relative='Pokemon XY/Gyarados/'+folder+'/pm0130_00_'+name+'.png'
                path=source/'original'/relative
                reference=(recovery['packed_original_PNGs'][SOURCE_IMAGES[name]] if folder=='images' else
                    recovery['packed_shiny_PNGs']['Gyarados_ShinySource_pm0130_00_'+name+'.png'])
                if sha(path)!=files[relative] or sha(path)!=reference:raise ValueError('Selected original ordinary source PNG changed: '+relative)
                paths.append(path);originals.append(Image.open(path).convert('RGBA'))
            if originals[0].size!=originals[1].size:raise ValueError('Actual normal/shiny source layout differs')
            indices,palettes=paired_palette(*originals);outputs=[];errors=[]
            for costume,palette,original in zip(('normal','shiny'),palettes,originals):
                path=out/(name+'-'+costume+'-ci4.png')
                derived=write_paletted(path,indices,palette)
                outputs.append(dict(path=str(path),sha256=sha(path),source_sha256=sha(paths[len(outputs)])))
                errors.append(dict(costume=costume,**metrics(original,derived)))
            if not np.array_equal(np.asarray(Image.open(outputs[0]['path'])),np.asarray(Image.open(outputs[1]['path']))):
                raise ValueError('Actual costume pair does not share exact native index texels')
            rows.append(dict(material=name,source_dimensions=list(originals[0].size),runtime_dimensions=[64,64],native_format='CI4',
                native_image_bytes=2048,native_palette_bytes_per_costume=32,actual_palette_entries=len(palettes[0]),
                source_PNGs=list(map(str,paths)),outputs=outputs,errors=errors,
                exact_native_index_sha256=hashlib.sha256(indices.tobytes()).hexdigest(),normal_shiny_indices_exact=True,
                alpha_patterns_fit_independently=True,original_UVs_unchanged=True))
        result=dict(pass_all=True,source_texture_derivation_only=True,accepted_visual_fit=False,native_model_exported=False,
            source_recovery_sha256=RECOVERY,review_sha256=REVIEW,editable_source_sha256=SOURCE,helper_sha256=sha(__file__),rows=rows,
            per_material_image_bytes=2048,unchanged_per_material_CI_limit=2048,
            total_native_image_bytes=8192,total_native_palette_bytes_both_costumes=256,
            original_all62_40_5598_UVs_weights_normal_shiny_PNGs_untouched=True,
            native_vertex_cache_resource_allocation_source_fit_front_side_motion_review_pending=True)
        if sha(recovery['candidate'])!=SOURCE:raise ValueError('Read-only derivation changed editable source')
        (out/'runtime-textures.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
        print(json.dumps(dict(pass_all=True,image_bytes=8192,palette_bytes=256,visual_fit_accepted=False)))
    except BaseException:
        (out/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
