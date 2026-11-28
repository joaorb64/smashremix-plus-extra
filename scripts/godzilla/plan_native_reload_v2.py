"""Read-only600-face cache schedule using native parent/current DL contexts.

This is a concrete lossless cache plan, not a model export or runtime acceptance.
Four appended matrix aliases are hypothetical until animation/setup/procedural
transform equivalence and actual emitted native traversal are proved.
"""
import argparse
from collections import defaultdict,Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import numpy as np
import gbi_writer as GW
from scripts.godzilla.build_native_model import OwnMaterials


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-dir',type=Path,required=True)
    p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();output=a.output_dir.resolve()
    if output.exists():raise FileExistsError('Preserve exact cache schedule attempts')
    source=a.source_dir/'source-geometry.json';payload=json.loads(source.read_text())
    if sha(source)!='6d0894fbe7cdc6567613f50f4b2c4e8f633aad986e3616f4b538151821a0bdfa':raise ValueError('Exact actually exported source600 required')
    textures=OwnMaterials(payload['materials']);inverse=[np.linalg.inv(j['bind_world_native'])for j in payload['joints']]
    vertex_keys={};faces=[]
    for order,(material,indices)in enumerate(payload['tris']):
        keys=[]
        for v in indices:
            owner=payload['joint'][v];tex=textures.get(material)
            point=(inverse[owner]@[*payload['pos'][v],1])[:3]
            normal=inverse[owner][:3,:3]@payload['nrm'][v];normal/=np.linalg.norm(normal)or 1
            data=GW.vertex(point,normal,np.array(payload['uv'][v])*[tex.w,tex.h])
            key=(owner,material,data.hex());vertex_keys[(v,material)]=key;keys.append(key)
        faces.append(dict(source_face=order,material=material,source_corners=indices,keys=keys,
            owners=sorted({k[0]for k in keys}),node=max(k[0]for k in keys)))
    # Source pelvis corners needed at both later clavicles must stay live
    # through head/jaw. Fit the first1/2 seam pass around this actual pool.
    clav={k for f in faces if f['node']in(6,10)for k in f['keys']if k[0]==1}
    seam=[f for f in faces if f['owners']==[1,2]];group_a=set(clav);moved_seam=[]
    for f in seam:
        needed={k for k in f['keys']if k[0]==1}
        if len(group_a|needed)<=23:group_a|=needed
        else:f['node']=29;moved_seam.append(f['source_face'])
    moved_jaw=[]
    for f in faces:
        if 2 in f['owners']and 4 in f['owners']:
            f['node']=31;moved_jaw.append(f['source_face'])
    aliases={28:1,29:2,30:3,31:4}
    parent={j['index']:j['parent']for j in payload['joints']}
    parent.update({28:0,29:28,30:29,31:30})
    semantic={j:j for j in range(28)}|aliases
    contexts=[]
    for node in range(32):
        contexts.append(dict(node=node,phase='pre',owner=None if parent[node]is None else semantic[parent[node]]))
        contexts.append(dict(node=node,phase='post',owner=semantic[node]))
    post={c['node']:i for i,c in enumerate(contexts)if c['phase']=='post'}
    episodes={};uses={};assigned=defaultdict(list)
    for face in faces:
        index=post[face['node']];assigned[index].append(face)
        if semantic[face['node']]not in face['owners']:raise ValueError('Current draw context has no source face owner')
        for key in face['keys']:
            owner=key[0]
            if owner==semantic[face['node']]:continue
            choices=[i for i,c in enumerate(contexts[:index])if c['owner']==owner]
            if not choices:raise ValueError('Face has no earlier real source-owner matrix context')
            start=choices[-1];episode=(key,start)
            entry=episodes.setdefault(episode,dict(key=key,start=start,end=index))
            entry['end']=max(entry['end'],index)
            uses[(face['source_face'],key)]=episode
    # Concrete retained slots9..31; fixed ordinary scratch0..8. No32/MIN9
    # relaxation, overflow fallback, changed normals, owner or material/ST.
    live={};event_rows=[];cache={};maximum=0;drawn=[]
    for index,context in enumerate(contexts):
        before=len(live);triangles=assigned[index]
        if before>23:raise ValueError('Actual retained pool leaves fewer than9 scratch slots')
        draw_rows=[]
        for face in triangles:
            slots=[]
            for key in face['keys']:
                if key[0]==context['owner']:slots.append('current-owner-scratch0..8')
                else:
                    episode=uses[(face['source_face'],key)]
                    if episode not in live or cache[live[episode]]!=key:raise ValueError('Actual foreign source corner missing from planned cache')
                    slots.append(live[episode])
            draw_rows.append(dict(source_face=face['source_face'],material=face['material'],corner_slots=slots))
            drawn.append(face['source_face'])
        for episode in list(live):
            if episodes[episode]['end']==index:del live[episode]
        loads=[]
        starting=[(episode,e)for episode,e in episodes.items()if e['start']==index]
        for episode,e in sorted(starting,key=lambda item:item[0]):
            if e['key'][0]!=context['owner']:raise ValueError('Planned native VTX is not loaded under its actual owner context')
            free=sorted(set(range(9,32))-set(live.values()),reverse=True)
            if not free:raise ValueError('Planned retained VTX overflows unchanged23 slots')
            slot=free[0];live[episode]=slot;cache[slot]=e['key']
            loads.append(dict(slot=slot,source_owner=e['key'][0],material=e['key'][1],native_VTX_hex=e['key'][2],last_use_context=e['end']))
        maximum=max(maximum,before,len(live))
        event_rows.append(dict(context=index,**context,retained_before_draw=before,
            scratch_available_before_draw=32-before,draw=draw_rows,retained_after_load=len(live),loads=loads))
    if sorted(drawn)!=list(range(600))or live:raise ValueError('Every source face must draw exactly once and finish with no retained vertices')
    if Counter(drawn)!=Counter(range(600)):raise ValueError('Source face multiplicity changed')
    output.mkdir(parents=True)
    report=dict(schema='godzilla-exact600-32context-prepost-cache-plan-v1',cache_schedule_pass=True,
        implemented_model=False,animation_alias_equivalence_proven=False,native_CPU_or_GPU_acceptance=False,
        source_geometry_sha256=sha(source),source_faces=600,actual_native_surface_owners=sorted(set(payload['joint'])),
        original_reference_bones=32,original_runtime_frames=28,proposed_runtime_frames=32,
        aliases=[dict(node=k,semantic_original=v,parent=parent[k])for k,v in aliases.items()],
        all_original28_indices_and_protected5_14_27_preserved=True,
        max_retained=maximum,cache32=32,MIN_FREE_SLOTS=9,minimum_scratch=32-maximum,
        all600_faces_exactly_once=True,all_corner_positions_normals_ST_materials_and_semantic_owners_unchanged=True,
        moved_seam_faces=moved_seam,moved_torso_jaw_faces=moved_jaw,
        initial_actual_clavicle_retained_keys=len(clav),first_seam_plus_clavicle_keys=len(group_a),
        events=event_rows,helper_sha256=sha(__file__),required_before_model=[
            'Actual32-frame descriptor/setup/animlock/156 pointer-array plan and identical original program blobs',
            'Procedural native TRS updates to original1/2/3/4 must also reach aliases; animation pointer reuse alone is insufficient',
            'Native commonparts/head/electric lowflag1 pre/post arrays and actual traversal decoder',
            'Actual emitted32-slot GBI cache decode all600 and all visible LOD/forms, native integer/fractional full surfaces and views'])
    (output/'cache-plan.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k]for k in('cache_schedule_pass','source_faces','proposed_runtime_frames','max_retained','minimum_scratch','implemented_model')}))


if __name__=='__main__':main()
