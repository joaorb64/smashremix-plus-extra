"""Neighbor-source paired8+8 CI4 guard-color experiment; old RGB/packets stay untouched.

Each body tile receives up to8 source-derived paired opaque colors and their
exact RGB transparent counterparts. The transparent ring samples the actual
neighboring source ST texels, instead of extending its own opaque edge. No
filter switch, source UV edit, native
model/cache emission or GPU-seam acceptance is performed.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import traceback

import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.gyarados.prepare_runtime_textures import clusters,metrics,write_paletted,SOURCE_IMAGES

REFERENCE='f86b759972c562476685f9f545118f405cc46fb748c6dea4d3d7a6db1df04c9f'


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--recovery',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--prior-guard',type=Path,required=True);p.add_argument('--seam-review',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();base,reference,out=a.recovery.resolve(),a.reference.resolve(),a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    try:
        old=read(reference/'runtime-textures.json');recovery=read(base/'source-recovery.json')
        prior=read(a.prior_guard/'runtime-textures.json');witness=read(a.seam_review)
        if sha(a.prior_guard/'runtime-textures.json')!='9ce0f4e579558132fec49b204ce0583112fcdda76fa34bdae56e48c664a74be6'or sha(a.seam_review)!='da9e41bee00c0d77cba55bd8a0ae61554dce6be9d103e616c10a9cd86913836d'or not prior['pass_all']or witness['source_OR_native_adoption']:raise ValueError('Actual old RGB guard and source-face emitted-byte witness review required')
        review=read(reference/'source-comparison-v1/root-full16-source-visual-review-v1.json')
        if sha(reference/'runtime-textures.json')!=REFERENCE or not old['pass_all']or not review['accepted_to_prepare_native_fit_cache_and_emitted_tiles']or old['editable_source_sha256']!=sha(recovery['candidate']):raise ValueError('Exact actual reviewed source/tiledV4 reference required')
        source=ROOT/'artifacts/giants/supplied-20261127/Gyarados/original/Pokemon XY/Gyarados';rows=[]
        for original in old['rows']:
            row=copy.deepcopy(original);name=row['material']
            if not name.startswith('Body'):
                for entry in row['outputs']:
                    src=Path(entry['path']);dst=out/src.name
                    if sha(src)!=entry['sha256']:raise ValueError('Original V4 eye/iris preview changed')
                    shutil.copyfile(src,dst);entry['path']=str(dst);entry['sha256']=sha(dst)
                for tile in row['tiles']:
                    for entry in tile['outputs']:
                        src=Path(entry['path']);dst=out/src.name
                        if sha(src)!=entry['sha256']:raise ValueError('Original V4 eye/iris native tile changed')
                        shutil.copyfile(src,dst);entry['path']=str(dst);entry['sha256']=sha(dst)
                row['unchanged_from_reviewed_V4']=True;rows.append(row);continue
            originals=[];pixels=[]
            for folder in ('images','images_shiny'):
                path=source/folder/('pm0130_00_'+name+'.png')
                expected=(recovery['packed_original_PNGs'][SOURCE_IMAGES[name]]if folder=='images'else recovery['packed_shiny_PNGs']['Gyarados_ShinySource_pm0130_00_'+name+'.png'])
                if sha(path)!=expected:raise ValueError('Original normal/shiny body source changed')
                image=Image.open(path).convert('RGBA');originals.append(image);data=np.asarray(image.resize((256,128),Image.Resampling.BOX),np.uint8)
                if np.any(data[:,:,3]!=255):raise ValueError('8+8 body experiment requires actual opaque paired body source')
                pixels.append(data)
            restored=[np.zeros((128,256,4),np.uint8)for _ in range(2)];covered=np.zeros((128,256),bool);tiles=[]
            for original_tile in row['tiles']:
                tile=copy.deepcopy(original_tile);x,y,w,h,b=(tile[k]for k in ('source_x','source_y','width','height','border'))
                if b!=1 or tile['tile_width']*tile['tile_height']//2>2048:raise ValueError('Actual V4 bounded one-border tile required')
                # The ring is the neighboring original source texels at its
                # actual global ST coordinates, including the shared resize.
                # Training includes only this one-texel ring plus the interior;
                # unused far padding cannot consume additional palette colors.
                global_y=(y+np.arange(-b,h+b))%128;global_x=(x+np.arange(-b,w+b))%256
                q=[a[global_y[:,None],global_x[None,:],:3]for a in pixels];points=np.concatenate((q[0].reshape(-1,3)>>3,q[1].reshape(-1,3)>>3),axis=1)
                k=min(8,len(np.unique(points,axis=0)));assignment,colors=clusters(points,k);ring_indices=assignment.reshape(h+2*b,w+2*b).astype(np.uint8)
                indices=ring_indices[b:b+h,b:b+w]
                palettes=[]
                for costume in range(2):
                    colors8=colors[:,costume*3:costume*3+3].astype(int);rgb=(colors8<<3)|(colors8>>2)
                    palettes.append([list(c)+[255]for c in rgb]+[list(c)+[0]for c in rgb])
                yy=np.clip(np.arange(tile['tile_height']),0,h+2*b-1);xx=np.clip(np.arange(tile['tile_width']),0,w+2*b-1)
                image_indices=ring_indices[yy[:,None],xx[None,:]]+k
                image_indices[b:b+h,b:b+w]=indices
                outputs=[];guard_error=0
                for costume,palette in zip(('normal','shiny'),palettes):
                    path=out/(name+'-'+costume+'-tile'+str(tile['index']).zfill(2)+'.png');native=write_paletted(path,image_indices,palette)
                    rgba=np.asarray(native.convert('RGBA'));ci=0 if costume=='normal'else 1
                    restored[ci][y:y+h,x:x+w]=rgba[b:b+h,b:b+w];outputs.append(dict(path=str(path),sha256=sha(path)))
                    expanded=np.asarray(palette,np.uint8)
                    guard_error=max(guard_error,int(np.abs(expanded[:k,:3].astype(int)-expanded[k:,:3].astype(int)).max()))
                    if not np.all(rgba[b:b+h,b:b+w,3]==255):raise ValueError('Native opaque body interior became transparent')
                    transparent=np.ones(image_indices.shape,bool);transparent[b:b+h,b:b+w]=False
                    if not np.all(rgba[transparent,3]==0):raise ValueError('Native tile guard/padding is not transparent')
                covered[y:y+h,x:x+w]=True
                tile.update(outputs=outputs,normal_shiny_indices_exact=True,actual_palette_entries=2*k,opaque_paired_colors=k,
                    RGB_matching_transparent_colors=k,maximum_guard_palette_RGB_error=guard_error,
                    guard_pixels_are_nearest_actual_opaque_edge_RGB=False,guard_pixels_derive_neighbor_original_source_ST_RGB=True,paired_palette_training_includes_only_interior_plus_one_texel_source_ring=True,guard_RGB_sampling_uses_original_source_REPEAT_mode=True,all_outside_interior_padding_transparent=True,
                    original_V4_tile_geometry_and_ST_origin_unchanged=True)
                tiles.append(tile)
            outputs=[];errors=[]
            for i,costume in enumerate(('normal','shiny')):
                candidate=Image.fromarray(restored[i]);path=out/(name+'-'+costume+'-atlas-preview.png');candidate.save(path)
                outputs.append(dict(path=str(path),sha256=sha(path),source_sha256=row['outputs'][i]['source_sha256']))
                measured=metrics(originals[i],candidate);measured['comparison']='Original full source versus actual reconstructed256x128 local-palette body; source UVs unchanged'
                errors.append(dict(costume=costume,**measured))
            row.update(outputs=outputs,errors=errors,tiles=tiles,actual_palette_entries=max(t['actual_palette_entries']for t in tiles),
                local_paired_palette_per_tile=True,atlas_preview_RGBA_reconstructed_per_tile_palettes=True,
                actual_covered_atlas_pixels=int(covered.sum()),old_global15_to_new_local_at_most8_opaque_color_reduction_declared=True)
            row.pop('transparent_border_palette_index',None);rows.append(row)
        proof=copy.deepcopy(old);proof.update(schema='gyarados-paired-RGB-transparent-guard-study-v1',helper_sha256=sha(__file__),rows=rows,
            reviewed_V4_reference_sha256=REFERENCE,accepted_visual_fit=False,neighbor_source_ring_revision=2,prior_RGB_guard_sha256=sha(a.prior_guard/'runtime-textures.json'),actual_source_face_seam_witness_review_sha256=sha(a.seam_review),
            opaque_to_transparent_guard_RGB_exact=True,RGBA5551_alpha_bits_explicit=True,source_filter_not_changed=True,
            source_texture_derivation_only=True,native_tile_program_emitted=False,native_mask_filter_seam_verification_pending=True,
            atlas_preview_is_not_native_mask_filter_render=True,geometry_source_cache_resource_fit_pending=True)
        proof['measured_source_material_layout_budget']['native_palette_bytes_both_costumes']=sum(t['actual_palette_entries']*4 for row in rows if row['material'].startswith('Body')for t in row['tiles'])+128
        # Keep the already reviewed conservative16-entry palette budget; unused
        # local entries are not a claimed File saving until native emission.
        proof['conservative_budget_unchanged_from_V4']=old['measured_source_material_layout_budget']
        proof['pass_all']=True
        if sha(recovery['candidate'])!=old['editable_source_sha256']or sha(reference/'runtime-textures.json')!=REFERENCE:raise ValueError('Read-only candidate changed source/reference')
        (out/'runtime-textures.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(dict(pass_all=True,new_local_body_palettes=True,native_fit_accepted=False)))
    except BaseException:
        (out/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
