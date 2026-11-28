"""Higher-resolution source-derived body candidate with bounded CI4 tiles.

The rejected64-square study stays immutable. Body atlases here are256x128,
reconstructed for preview from actual <=2048-byte tile interiors. Native
whole-triangle masked multipass/cache emission remains an explicit gate.
"""
import argparse
from collections import defaultdict
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.gyarados.prepare_runtime_textures import clusters,metrics,write_paletted,RECOVERY,SOURCE,REVIEW,NAMES,SOURCE_IMAGES
from scripts.gyarados.inspect_supplied import dae_inventory,NS
from scripts.gyarados.plan_native_contract import arrays


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())


def paired_atlas(normal,shiny,dimensions):
    pixels=[np.asarray(image.resize(dimensions,Image.Resampling.BOX),np.uint8).reshape(-1,4)for image in(normal,shiny)]
    a,b=pixels;alpha=((a[:,3]>=128).astype(int)*2+(b[:,3]>=128)).astype(int)
    groups,counts=np.unique(alpha,return_counts=True);budgets={int(g):1 for g in groups}
    # Index0 is exactly transparent in BOTH costumes for native tile borders.
    for _ in range(15-len(groups)):
        group=max(groups,key=lambda g:(counts[np.flatnonzero(groups==g)[0]]/budgets[int(g)],-int(g)))
        budgets[int(group)]+=1
    palettes=[[[0,0,0,0]],[[0,0,0,0]]];indices=np.zeros(len(a),np.uint8)
    for group in groups:
        selected=alpha==group;points=np.concatenate((a[selected,:3]>>3,b[selected,:3]>>3),axis=1)
        assigned,colors=clusters(points,budgets[int(group)]);indices[selected]=assigned+len(palettes[0])
        for costume in range(2):
            opaque=bool(int(group)&(2 if costume==0 else 1))
            for color in colors[:,costume*3:costume*3+3]:
                rgb=((color.astype(int)<<3)|(color.astype(int)>>2)).tolist()
                palettes[costume].append(rgb+[255 if opaque else 0])
    if len(palettes[0])>16 or int(indices.max())>=16:raise ValueError('Actual paired CI4 palette exceeds16 entries')
    return indices.reshape(dimensions[1],dimensions[0]),palettes


def tiles(dimensions,shape,bordered):
    width,height=dimensions;tw,th=shape;border=1 if bordered else 0
    inner_w,inner_h=tw-2*border,th-2*border
    return [dict(index=i,source_x=x,source_y=y,width=min(inner_w,width-x),height=min(inner_h,height-y),
        tile_width=tw,tile_height=th,border=border,source_global_ST_tile_origin=[x-border,y-border])
        for i,(y,x)in enumerate((y,x)for y in range(0,height,inner_h)for x in range(0,width,inner_w))]


def measure_layout(source,layout):
    inventory=dae_inventory(source);root=ET.parse(source).getroot()
    symbols={n.get('symbol'):n.get('target').lstrip('#')for n in root.findall('.//c:instance_material',NS)}
    materials={r['id']:Path(r['diffuse_bindings'][0]['source_path']).stem.removeprefix('pm0130_00_')for r in inventory['materials']}
    mesh=root.find('c:library_geometries/c:geometry/c:mesh',NS);values=arrays(mesh)
    total_faces=0;passes=0;wedges=set();tile_faces=defaultdict(int)
    source_ST=defaultdict(list);accessor_records={};material_periods={}
    for primitive in mesh.findall('c:triangles',NS):
        region=materials[symbols[primitive.get('material')]]
        if region not in layout:raise ValueError('Unattributed actual source material')
        info=layout[region];width,height=info['dimensions'];inputs={i.get('semantic'):i for i in primitive.findall('c:input',NS)}
        stride=1+max(int(i.get('offset'))for i in inputs.values())
        raw=np.asarray([int(v)for v in primitive.find('c:p',NS).text.split()]).reshape(-1,3,stride)
        uv_id=inputs['TEXCOORD'].get('source').lstrip('#')
        uv_source=next(n for n in mesh.findall('c:source',NS) if n.get('id')==uv_id)
        accessor=uv_source.find('c:technique_common/c:accessor',NS)
        uv_stride=int(accessor.get('stride','1'));uv_count=int(accessor.get('count'));uv_offset=int(accessor.get('offset','0'))
        params=[n.get('name')for n in accessor.findall('c:param',NS)]
        if params.count('S')!=1 or params.count('T')!=1 or max(params.index('S'),params.index('T'))>=uv_stride:
            raise ValueError('Actual source TEXCOORD accessor must explicitly identify S and T')
        flat=np.asarray(values[uv_id]);stop=uv_offset+uv_count*uv_stride
        if stop>len(flat):raise ValueError('Actual TEXCOORD accessor exceeds original float array')
        uv=flat[uv_offset:stop].reshape(uv_count,uv_stride)[:,[params.index('S'),params.index('T')]]
        accessor_records[uv_id]=dict(stride=uv_stride,count=uv_count,offset=uv_offset,params=params,selected_columns=[params.index('S'),params.index('T')])
        po,no,uo=(int(inputs[k].get('offset'))for k in('VERTEX','NORMAL','TEXCOORD'))
        referenced=uv[raw[:,:,uo].reshape(-1)]
        # The actual DAE stores BodyB/Eye/Iris in whole material T periods
        # +1/+2/+3. Translate ALL corners of the complete primitive by one
        # common integer period. Preserve every original ST/triangle delta;
        # individual corner wrapping or clamping would distort interpolation.
        period=np.floor(referenced.min(axis=0)).astype(int)
        normalized=referenced-period
        if normalized.min()<-1e-6 or normalized.max()>1.000001:
            raise ValueError('Actual material spans repeated periods; explicit virtual tile program still required')
        if region in material_periods and material_periods[region]!=period.tolist():raise ValueError('Multiple source primitive periods need explicit native draws')
        material_periods[region]=period.tolist()
        for triangle in raw:
            total_faces+=1;coordinates=uv[triangle[:,uo]]
            source_ST[region].extend(coordinates.tolist())
            coordinates=coordinates-period
            if coordinates.min()<-1e-6 or coordinates.max()>1.000001:raise ValueError('Actual wrapped UV needs an explicit source-preserving tile program')
            coordinates=coordinates.copy();coordinates[:,1]=1-coordinates[:,1] # source UV-up -> actual PNG row-down
            lo=coordinates.min(axis=0)*[width,height];hi=coordinates.max(axis=0)*[width,height];selected=[]
            for tile in info['tiles']:
                x,y,w,h=tile['source_x'],tile['source_y'],tile['width'],tile['height']
                if hi[0]>=x-1e-6 and lo[0]<=x+w+1e-6 and hi[1]>=y-1e-6 and lo[1]<=y+h+1e-6:selected.append(tile['index'])
            if not selected:raise ValueError('Source triangle receives no native tile pass')
            for tile in selected:
                passes+=1;tile_faces[region+'_'+str(tile)]+=1
                wedges.update((region,tile,int(r[po]),int(r[no]),int(r[uo]))for r in triangle)
    if total_faces!=5598:raise ValueError('Complete5598 source faces required for material budget')
    used={name:{int(key.rsplit('_',1)[1])for key in tile_faces if key.startswith(name+'_')}for name in layout}
    images=sum(sum(t['tile_width']*t['tile_height']//2 for t in row['tiles']if t['index']in used[name])for name,row in layout.items())
    material_count=sum(map(len,used.values()));palettes=material_count*64
    # Explicit conservative estimate, not emitted native-file proof. Existing
    # writer keys include material name, so tile duplicates are counted rather
    # than claiming free cross-material vertex sharing.
    budget=dict(actual_source_faces=5598,conservative_bbox_triangle_passes=passes,
        material_specific_source_attribute_keys=len(wedges),used_material_tiles=material_count,
        native_index_image_bytes=images,native_palette_bytes_both_costumes=palettes,
        conservative_vertex_bytes=len(wedges)*16,conservative_triangle_command_bytes=passes*8,
        conservative_vertex_load_command_bytes=math.ceil(len(wedges)/9)*8,
        per_material_nontexture_allowance=512,structural_joint_and_header_allowance=8192)
    budget['original_TEXCOORD_accessors']=accessor_records
    budget['original_ST_sorted_corners_by_material']={name:sorted(points)for name,points in source_ST.items()}
    budget['whole_material_common_integer_ST_periods']=material_periods
    budget['original_ST_deltas_preserved_by_common_translation']=True
    budget['estimated_upper_file_bytes']=sum((images,palettes,budget['conservative_vertex_bytes'],budget['conservative_triangle_command_bytes'],
        budget['conservative_vertex_load_command_bytes'],material_count*512,8192))
    budget.update(file_cap=0x3FFFC,estimate_within_unchanged_cap=budget['estimated_upper_file_bytes']<0x3FFFC,
        actual_emitted_File_or_cache_accepted=False,all_source_faces_receive_at_least_one_pass=True)
    return budget,used,tile_faces


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--recovery',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();base,out=a.recovery.resolve(),a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    try:
        recovery=read(base/'source-recovery.json')
        if sha(base/'source-recovery.json')!=RECOVERY or sha(recovery['candidate'])!=SOURCE or sha(base/'reference-rigid-views-v1/root-full-source-visual-review-v1.json')!=REVIEW:
            raise ValueError('Actual original recovery/posed source and completed16-view source review required')
        source=ROOT/'artifacts/giants/supplied-20261127/Gyarados/original/Pokemon XY/Gyarados'
        plan=read(ROOT/'artifacts/gyarados/native-plan-20261128/v1/contract.json')
        if sha(source/'GyaradosM_OpenCollada.DAE')!=plan['source_DAE_sha256']:raise ValueError('Selected ordinary male source mesh changed')
        alternatives=[]
        for shape in((64,64),(128,32)):
            layout={name:dict(dimensions=(256,128)if name.startswith('Body')else(64,64),
                tiles=tiles((256,128),shape,True)if name.startswith('Body')else tiles((64,64),(64,64),False))for name in NAMES}
            budget,used,counts=measure_layout(source/'GyaradosM_OpenCollada.DAE',layout)
            alternatives.append((budget['estimated_upper_file_bytes'],shape,layout,budget,used,counts))
        _,shape,layout,budget,used,counts=min(alternatives,key=lambda row:row[0])
        rows=[]
        for name in NAMES:
            originals=[];paths=[]
            for folder in('images','images_shiny'):
                path=source/folder/('pm0130_00_'+name+'.png')
                expected=(recovery['packed_original_PNGs'][SOURCE_IMAGES[name]]if folder=='images'else recovery['packed_shiny_PNGs']['Gyarados_ShinySource_pm0130_00_'+name+'.png'])
                if sha(path)!=expected:raise ValueError('Actual packed original normal/shiny PNG changed')
                originals.append(Image.open(path).convert('RGBA'));paths.append(path)
            dimensions=layout[name]['dimensions'];indices,palettes=paired_atlas(*originals,dimensions)
            outputs=[];errors=[];tile_records=[];restored=np.zeros_like(indices);covered=np.zeros_like(indices,dtype=bool)
            for tile in layout[name]['tiles']:
                if tile['index']not in used[name]:continue
                x,y,w,h,b=tile['source_x'],tile['source_y'],tile['width'],tile['height'],tile['border']
                data=np.zeros((tile['tile_height'],tile['tile_width']),np.uint8);data[b:b+h,b:b+w]=indices[y:y+h,x:x+w]
                paths_out=[]
                for costume,palette in zip(('normal','shiny'),palettes):
                    path=out/(name+'-'+costume+'-tile'+str(tile['index']).zfill(2)+'.png');write_paletted(path,data,palette)
                    paths_out.append(dict(path=str(path),sha256=sha(path)))
                restored[y:y+h,x:x+w]=data[b:b+h,b:b+w];covered[y:y+h,x:x+w]=True
                tile_records.append(dict(**tile,native_image_bytes=data.size//2,native_palette_bytes_both_costumes=64,
                    conservative_source_triangle_passes=counts[name+'_'+str(tile['index'])],outputs=paths_out,normal_shiny_indices_exact=True))
            if not np.array_equal(restored[covered],indices[covered]):raise ValueError('Actual tile interiors failed exact atlas reconstruction')
            for costume,palette,original in zip(('normal','shiny'),palettes,originals):
                path=out/(name+'-'+costume+'-atlas-preview.png');candidate=write_paletted(path,restored,palette)
                outputs.append(dict(path=str(path),sha256=sha(path),source_sha256=sha(paths[len(outputs)])))
                errors.append(dict(costume=costume,**metrics(original,candidate)))
            rows.append(dict(material=name,source_dimensions=list(originals[0].size),atlas_dimensions=list(dimensions),
                outputs=outputs,errors=errors,tiles=tile_records,normal_shiny_indices_exact=True,original_UVs_unchanged=True,
                atlas_preview_is_reconstruction_not_native_unsplit_material=True,actual_covered_atlas_pixels=int(covered.sum()),
                transparent_border_palette_index=0,actual_palette_entries=len(palettes[0])))
        result=dict(schema='gyarados-source-tiled-ci4-v2',pass_all=True,accepted_visual_fit=False,source_texture_derivation_only=True,
            helper_sha256=sha(__file__),source_recovery_sha256=RECOVERY,review_sha256=REVIEW,editable_source_sha256=SOURCE,
            rows=rows,chosen_body_tile_dimensions=list(shape),unchanged_per_tile_CI_limit=2048,
            native_filter_intent='Existing native bilinear default; no point override to disguise lost samples',
            atlas_coordinates='S=source_U*width, T=(1-source_V)*height; PNG row-down coordinates; actual native importer roundtrip still pending',
            measured_source_material_layout_budget=budget,alternative_layout_budgets=[dict(tile_dimensions=list(v[1]),**v[3])for v in alternatives],
            whole_triangle_masked_tile_program_not_emitted=True,native_cache_and_exact_File_budget_pending=True,
            original_all62_40_5598_UVs_weights_normal_shiny_PNGs_untouched=True,native_model_exported=False,installed=False)
        if sha(recovery['candidate'])!=SOURCE:raise ValueError('Read-only source derivation changed editable original')
        (out/'runtime-textures.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
        print(json.dumps(dict(pass_all=True,body_resolution=[256,128],tile_shape=list(shape),estimated_upper_bytes=budget['estimated_upper_file_bytes'],actual_native_fit_accepted=False)))
    except BaseException:
        (out/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
