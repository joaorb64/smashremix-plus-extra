"""Saved-data HUD/body and standard RGBA16 base-tile footprint audit.

No native execution, RSP quantization, RDP pixel or active-cycle evaluation.
UV cell tests use exact integers under two declared nominal coordinate models.
"""
import hashlib,json,struct
from collections import Counter
from pathlib import Path
from scripts.scorpion import audit_submitted_material_state_v1 as A

def need(ok,message):
    if not ok:raise ValueError(message)

def sha(raw):return hashlib.sha256(raw).hexdigest()

def _uv_cells(points,width,height,denominator):
    # Texel cells for a declared floor/point model after clamp.
    # Inclusive convex SAT also retains zero-area/boundary possibilities.
    xs=[p[0] for p in points];ys=[p[1] for p in points]
    x0=max(0,min(width-1,min(xs)//denominator))
    x1=max(0,min(width-1,max(xs)//denominator))
    y0=max(0,min(height-1,min(ys)//denominator))
    y1=max(0,min(height-1,max(ys)//denominator))
    axes=[(1,0),(0,1)]
    for i in range(3):
        a,b=points[i],points[(i+1)%3]
        dx,dy=b[0]-a[0],b[1]-a[1]
        if dx or dy:axes.append((-dy,dx))
    projections=[(min(x*a+y*b for x,y in points),
                  max(x*a+y*b for x,y in points),a,b) for a,b in axes]
    result=set()
    for y in range(y0,y1+1):
        bottom=min(ys)-1 if y==0 else y*denominator
        top=max(ys)+1 if y==height-1 else (y+1)*denominator
        for x in range(x0,x1+1):
            left=min(xs)-1 if x==0 else x*denominator
            right=max(xs)+1 if x==width-1 else (x+1)*denominator
            corners=((left,bottom),(right,bottom),(right,top),(left,top))
            separated=False
            for lo,hi,a,b in projections:
                q=[u*a+v*b for u,v in corners]
                if hi<min(q) or max(q)<lo:
                    separated=True;break
            if not separated:result.add(y*width+x)
    need(result,'empty conservative UV cell set')
    return result

def standard_rgba16(trace,state):
    s=state
    if not s['texture'] or s['texture']['on']!=1:return None,'texture_off_or_unknown'
    if s['texture']['level']!=0:return None,'nonzero_texture_level'
    tile=s['texture']['tile']
    render=s['tiles'].get(tile);size=s['sizes'].get(tile)
    if render is None or size is None:return None,'render_tile_or_size_unknown'
    h,hknown=s['H'];l,lknown=s['L']
    if hknown&0xF000!=0xF000:return None,'filter_or_TLUT_mode_unknown'
    if (h>>12)&3:return None,'nonpoint_filter'
    if (h>>14)&3:return None,'active_TLUT'
    if s['geometry_known']&0xC0000!=0xC0000 or s['geometry']&0xC0000:
        return None,'texgen_unknown_or_enabled'
    if not (render['fmt']==0 and render['size']==2 and
            render['cms']==2 and render['cmt']==2 and
            render['masks']==render['maskt']==render['shifts']==render['shiftt']==0):
        return None,'render_contract_not_clamped_unshifted_RGBA16'
    if size['uls'] or size['ult'] or size['lrs']%4 or size['lrt']%4:
        return None,'noninteger_or_nonzero_tile_bounds'
    width,height=size['lrs']//4+1,size['lrt']//4+1
    if render['line']*8!=width*2:return None,'render_stride_mismatch'
    if not s['load_ids']:return None,'no_load'
    index=s['load_ids'][-1]
    load=trace['native_material_capture']['texture_or_TLUT_source_reads'][index]
    lt=load['tile'];image=load['image']
    if load['opcode']!=0xF3 or lt is None or image is None:return None,'last_load_not_LoadBlock'
    if (lt['w0']>>21)&7 or (lt['w0']>>19)&3!=2:return None,'load_tile_not_RGBA16'
    if image['fmt']!=0 or image['size']!=2:return None,'image_transfer_not_RGBA16'
    if (lt['w0']&511)!=render['tmem']:return None,'load_render_TMEM_origin_mismatch'
    if load['words'][0]&0xFFFFFF:return None,'nonzero_LoadBlock_origin'
    if load['load_units']!=width*height:return None,'load_texel_count_mismatch'
    expected_dxt=(2048+render['line']-1)//render['line']
    if load['words'][1]&4095!=expected_dxt:return None,'DXT_mismatch'
    data=A.raw(load)
    if len(data)!=width*height*2 or render['tmem']*8+len(data)>4096:
        return None,'incomplete_or_out_of_bounds_TMEM_span'
    words=struct.unpack('>'+str(len(data)//2)+'H',data)
    return dict(load_index=index,load=load,width=width,height=height,
                alpha=tuple(255 if w&1 else 0 for w in words)),None

def footprint_summary(trace,states):
    targets=('pelvis','spine','head','shin.L','shin.R','foot.L','foot.R')
    bypc={t['pc']:t for t in trace['triangles']}
    vr={}
    output={}
    for joint in targets:
        rows=[r for r in states if r['joint']==joint];need(rows,'missing target')
        summary=dict(triangles=len(rows),supported_base_tile_triangles=0,
            unsupported={},alpha_compare=[],BlendAlpha=[],base_plus_one_tile=[],
            models={m:dict(opaque_only=0,transparent_only=0,mixed=0,
                zero_alpha_reachable_triangles=0,UV_outside_tile_triangles=0,
                texel_unions={}) for m in ('unscaled_S10_5','nominal_D7_scaled_S10_5')})
        unsupported=Counter();ac=set();ba=set();tile1=set()
        for row in rows:
            s=row['state'];v,k=s['L']
            ac.add((v&3) if k&3==3 else None)
            ba.add(None if s['blend'] is None else s['blend'][1]&255)
            if s['texture']:
                tid=(s['texture']['tile']+1)&7
                tile1.add(json.dumps(dict(tile=tid,descriptor=s['tiles'].get(tid),
                    size=s['sizes'].get(tid)),sort_keys=True))
            sample,error=standard_rgba16(trace,s)
            if error:unsupported[error]+=1;continue
            summary['supported_base_tile_triangles']+=1
            tri=bypc[row['pc']];st=[]
            for load_id,local in tri['corners']:
                if load_id not in vr:vr[load_id]=A.raw(trace['vertex_loads'][load_id])
                st.append(struct.unpack_from('>hh',vr[load_id],local*16+8))
            width,height=sample['width'],sample['height']
            for mode in summary['models']:
                if mode=='unscaled_S10_5':
                    points=st;den=32
                else:
                    points=[(u*s['texture']['scale_s'],t*s['texture']['scale_t']) for u,t in st]
                    den=32*65536
                cells=_uv_cells(points,width,height,den)
                aa={sample['alpha'][i] for i in cells}
                key='opaque_only' if aa=={255} else 'transparent_only' if aa=={0} else 'mixed'
                model=summary['models'][mode];model[key]+=1
                model['zero_alpha_reachable_triangles']+=int(0 in aa)
                model['UV_outside_tile_triangles']+=int(any(
                    u<0 or u>(width-1)*den or t<0 or t>(height-1)*den for u,t in points))
                texture=sample['load']['sha256']
                bucket=model['texel_unions'].setdefault(texture,dict(
                    width=width,height=height,texels=set(),alpha=sample['alpha']))
                bucket['texels'].update(cells)
        summary['unsupported']=dict(unsupported)
        summary['alpha_compare']=sorted(ac,key=lambda x:-1 if x is None else x)
        summary['BlendAlpha']=sorted(ba,key=lambda x:-1 if x is None else x)
        summary['base_plus_one_tile']=[json.loads(x) for x in sorted(tile1)]
        for model in summary['models'].values():
            for bucket in model['texel_unions'].values():
                cells=bucket.pop('texels');alpha=bucket.pop('alpha')
                bucket.update(unique_reachable_texels=len(cells),
                              zero_alpha_reachable_texels=sum(alpha[i]==0 for i in cells))
        output[joint]=summary
    return output

def run(capture,package,processed_path):
    capture,package,processed_path=map(Path,(capture,package,processed_path))
    paths=[capture/'native-display.json',package/'character.bin',package/'profile.json',processed_path,
           Path(__file__),Path(A.__file__),
           package.parents[1]/'scripts/scorpion/source_contract.py',
           package.parents[1]/'scripts/blitz_humanoid/profile.py']
    before={str(p):sha(p.read_bytes()) for p in paths}
    report=json.loads((capture/'native-display.json').read_bytes())
    need(report['phase']=='complete' and report['fighter_id']==99,'wrong capture')
    source=(package/'character.bin').read_bytes()
    processed=processed_path.read_bytes();profile=json.loads((package/'profile.json').read_bytes())
    need(sha(source)==report['source_package_RAW']['character.bin'],'source model mismatch')
    need(sha(processed).startswith('445f945e'),'unexpected processed subject')
    traces=[];states=[];summaries=[]
    for row in report['rows']:
        path=Path(row['GBI_provenance']['path']);data=path.read_bytes()
        need(sha(data)==row['GBI_provenance']['sha256'],'trace SHA mismatch')
        before[str(path)]=sha(data)
        trace=json.loads(data);state=A.triangle_states(trace,row['actual_task_roots'])
        traces.append(trace);states.append(state);summaries.append(footprint_summary(trace,state))
    hud=A.hud_check(source,processed,profile,report['rows'],traces)
    for path,h in before.items():need(sha(Path(path).read_bytes())==h,'input changed '+path)
    for rel,h in report['source_package_RAW'].items():
        need(sha((package/rel).read_bytes())==h,'source181 changed '+rel)
    grouped={}
    for row,summary in zip(report['rows'],summaries):
        key=json.dumps(summary,sort_keys=True,separators=(',',':'))
        grouped.setdefault(key,[]).append([row['selected'],row['context']])
    return dict(schema='scorpion-saved-HUD-material-footprint-v1',
        cases_and_parts=[dict(cases=cases,parts=json.loads(key)) for key,cases in grouped.items()],
        HUD=hud,readset_RAW=before,source181_unchanged=True,
        scope=dict(saved_data_only=True,standard_contiguous_RGBA16_base_tile_dataflow=True,
            both_alpha_cycles_unselected=True,nominal_UV_models_not_RSP_quantization=True,
            native_execution=False,RSP_or_GPU_or_pixel_rejection_evaluated=False))
