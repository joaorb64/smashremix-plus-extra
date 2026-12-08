"""Lightweight mathematical analysis of saved GBI inputs, without native execution.

The declared row-vector reconstruction uses new-matrix premultiplication and
clip=p*MV*P. This is neither an RSP arithmetic implementation nor GPU readback.
"""
import argparse,hashlib,json,math,struct,sys
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.subzero import analyze_native_projection as BASE


def sha(b):return hashlib.sha256(b).hexdigest()


def multiply(a,b):return[[sum(a[i][k]*b[k][j]for k in range(4))for j in range(4)]for i in range(4)]


def exact_chain(matrices,tokens):
    result=[[Fraction(int(i==j))for j in range(4)]for i in range(4)]
    for token in tokens:result=multiply(matrices[token],result)
    return result


def analyze(raw):
    x=json.loads(raw);matrices=[];exact=[]
    if x['schema']!='subzero-read-only-native-F3DEX2-provenance-v1'or x['own_triangles']!=741:raise ValueError('Actual complete saved741-triangle capture required')
    for z in x['matrices']:
        data=bytes.fromhex(z['raw_hex'])
        if len(data)!=64 or sha(data)!=z['sha256']:raise ValueError('Saved matrix RAW/hash differs')
        hi=struct.unpack('>16h',data[:32]);lo=struct.unpack('>16H',data[32:]);q=[h*65536+l for h,l in zip(hi,lo)]
        values=[v/65536 for v in q]
        if values!=z['native_fixed_values']:raise ValueError('Independent Q16.16 matrix decode differs')
        matrices.append(np.array(values).reshape(4,4));exact.append([[Fraction(q[i*4+j],65536)for j in range(4)]for i in range(4)])
    combined={};loads=[];max_host_error=0.;max_intermediate=0.
    for z in x['vertex_loads']:
        tokens=tuple(z['modelview_tokens']),tuple(z['projection_tokens'])
        for group,is_projection in zip(tokens,(False,True)):
            if not group or any(type(t)is not int or not 0<=t<len(matrices)for t in group):raise ValueError('Invalid captured matrix-token domain')
            if any(bool(x['matrices'][t]['flags']&4)!=is_projection for t in group)or not x['matrices'][group[0]]['flags']&2:raise ValueError('Unresolved matrix load/stack semantics')
        if tokens not in combined:
            a,b=np.eye(4),np.eye(4)
            for t in tokens[0]:a=matrices[t]@a
            for t in tokens[1]:b=matrices[t]@b
            combined[tokens]=(a,a@b,multiply(exact_chain(exact,tokens[0]),exact_chain(exact,tokens[1])))
        a,mp,rational=combined[tokens];data=bytes.fromhex(z['raw_hex'])
        if len(data)!=z['count']*16 or sha(data)!=z['sha256']:raise ValueError('Saved VTX bytes/hash differs')
        vertices=[(*struct.unpack_from('>3h',data,i*16),1)for i in range(z['count'])];v=np.array(vertices,dtype=np.float64);world=v@a;clip=v@mp
        if not np.isfinite(clip).all():raise ValueError('Nonfinite mathematical transform')
        for i,p in enumerate(vertices):
            for j in range(4):
                value=sum(Fraction(p[k])*rational[k][j]for k in range(4));max_host_error=max(max_host_error,abs(float(value)-clip[i,j]))
        max_intermediate=max(max_intermediate,float(np.abs(world).max()),float(np.abs(clip).max()));loads.append((z,clip))
    parts=defaultdict(list)
    for triangle in x['triangles']:
        corners=[]
        for li,vi in triangle['corners']:
            if type(li)is not int or type(vi)is not int or not 0<=li<len(loads)or not 0<=vi<len(loads[li][1]):raise ValueError('Invalid recorded vertex-cache reference')
            if loads[li][0]['joint']!=triangle['joint']:raise ValueError('Triangle consumes another part vertex load')
            corners.append(loads[li][1][vi])
        parts[triangle['joint']].append((np.array(corners),triangle['geometry']))
    summary={}
    for joint,triangles in parts.items():
        v=np.concatenate([t[0]for t in triangles]);w=v[:,3];counts={name:0 for name in('left','right','bottom','top','near','far')};areas=[];crossing=0;cull=defaultdict(int)
        for p,geometry in triangles:
            planes=np.column_stack((p[:,3]+p[:,0],p[:,3]-p[:,0],p[:,3]+p[:,1],p[:,3]-p[:,1],p[:,3]+p[:,2],p[:,3]-p[:,2]))
            for name,column in zip(counts,planes.T):counts[name]+=int(np.all(column<0))
            crossing+=int(np.any((planes.min(axis=0)<0)&(planes.max(axis=0)>=0)))
            if np.all(p[:,3]>0):
                n=p[:,:2]/p[:,3,None];areas.append(float((n[1,0]-n[0,0])*(n[2,1]-n[0,1])-(n[2,0]-n[0,0])*(n[1,1]-n[0,1])))
            cull[hex(geometry&0x600)]+=1
        ndc=v[:,:3]/w[:,None]if np.all(w>0)else None
        summary[joint]=dict(triangles=len(triangles),homogeneous_min=v.min(axis=0).tolist(),homogeneous_max=v.max(axis=0).tolist(),
          positive_W=bool(np.all(w>0)),NDC_min=ndc.min(axis=0).tolist()if ndc is not None else None,NDC_max=ndc.max(axis=0).tolist()if ndc is not None else None,
          wholly_outside_same_standard_plane=counts,standard_plane_crossing_triangles=crossing,projected_area_positive=sum(a>0 for a in areas),projected_area_negative=sum(a<0 for a in areas),projected_area_zero=sum(a==0 for a in areas),
          captured_cull_masks=dict(cull),RSP_cull_or_scissor_or_raster_visibility_accepted=False)
    return dict(saved_input_sha256=sha(raw),saved_matrices=len(matrices),saved_vertex_loads=len(loads),triangles=sum(v['triangles']for v in summary.values()),parts=summary,
      maximum_abs_intermediate_or_clip_component=max_intermediate,maximum_Float64_vs_exact_rational_host_error=max_host_error,
      error_scope='Host evaluation of the same exact Q16.16 inputs; not an RSP rounding/error bound')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise ValueError('Fresh mathematical diagnostic required')
    raw=(a.capture/'native-display.json').read_bytes();native=json.loads(raw)
    if native['phase']!='complete'or not native['all_body_DL_triangle_counts_match']or len(native['rows'])!=4:raise ValueError('Actual complete four-case native capture required')
    rows=[]
    for z in native['rows']:
        path=Path(z['GBI_provenance']['path'])
        if not path.resolve().is_relative_to(a.capture.resolve()):raise ValueError('Saved GBI path outside captured subject')
        data=path.read_bytes()
        if sha(data)!=z['GBI_provenance']['sha256']:raise ValueError('Saved GBI input changed')
        result=analyze(data);original=BASE.analyze(json.loads(data));delta=0.
        if result['triangles']!=original['triangles']or set(result['parts'])!=set(original['joints']):raise ValueError('Existing Float64 diagnostic and independent reconstruction disagree on source domain')
        for joint,part in result['parts'].items():
            old=original['joints'][joint]
            if part['triangles']!=old['triangles']:raise ValueError('Part triangle count differs from existing diagnostic')
            if part['NDC_min']is not None:
                delta=max(delta,max(abs(a-b)for a,b in zip(part['NDC_min'],old['ndc_min'])),max(abs(a-b)for a,b in zip(part['NDC_max'],old['ndc_max'])))
            part.update(captured_vertex_alpha_min=old['vertex_alpha_min'],captured_vertex_alpha_max=old['vertex_alpha_max'])
        if delta>1e-10:raise ValueError('Independent host projection implementations disagree')
        result.update(selected=z['selected'],context=z['context'],existing_Float64_maximum_NDC_difference=delta);rows.append(result)
    if len({(z['selected'],z['context'])for z in rows})!=4:raise ValueError('Repeated native capture contexts')
    result=dict(schema='subzero-captured-Q16-input-mathematical-projection-v1',analysis_completed=True,native_capture_sha256=sha(raw),ROM_sha256=native['rom_sha256'],rows=rows,
      declared_convention='Row vectors; new matrix premultiplies the resolved token chain; clip=p*MV*P',
      primary_matrix_state_reference='https://ultra64.ca/files/documentation/online-manuals/man/pro-man/pro11/11-03.html',
      primary_fixed_matrix_reference='https://ultra64.ca/files/documentation/online-manuals/man/n64man/gsp/gSPMatrix.html',
      analysis_helper_sha256=sha(Path(__file__).read_bytes()),existing_Float64_helper_sha256=sha(Path(BASE.__file__).read_bytes()),
      RSP_fixed_arithmetic_or_GPU_pixels_or_source_fix_or_gameplay_accepted=False,viewport_and_scissor_applied=False)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(analysis_completed=True,rows=4,triangles_per_row=[z['triangles']for z in rows],maximum_host_error=max(z['maximum_Float64_vs_exact_rational_host_error']for z in rows))),flush=True)


if __name__=='__main__':main()
