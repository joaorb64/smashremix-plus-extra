"""Actual Cú body-owner regions and inherited signed exposure, not full cover.

The actor's weapon meshes do not become hurt-body skin. Region assignment uses
this actual profile/tree/Idle geometry and unchanged native descriptors only.
Three size components are halved; the three offset components are preserved.
"""
import math,struct
import numpy as np

def transform(q,m):return q@m[:3,:3].T+m[:3,3]

def descriptors(main,profile):
    start=profile['engine']['attribute_offset']+0x104;raw=main[start:start+11*36];boxes=[]
    if len(raw)!=396:raise ValueError('All actual native11 hurt descriptors required')
    for i in range(11):
        joint,placement,grabbable,*v=struct.unpack_from('>3i6f',raw,i*36)
        if joint not in{j['engine_id']for j in profile['joints']}or not all(math.isfinite(x)for x in v)or min(v[3:])<=0:raise ValueError('Actual Cú descriptor ownership/dimensions are invalid')
        boxes.append(dict(engine_joint=joint,index=joint-4,placement=placement,grabbable=grabbable,offset=np.asarray(v[:3]),half_size=np.asarray(v[3:])/2))
    if len({b['engine_joint']for b in boxes})!=11:raise ValueError('Duplicate hurt ownership needs explicit actual interpretation')
    return raw,boxes

def _outside(box,matrices,owner,cloud):return float((np.abs(transform(cloud,np.linalg.inv(matrices[box['index']])@matrices[owner])-box['offset'])-box['half_size']).max())

def derive_regions(profile,boxes,clouds,idle):
    def path(i):
        p=[]
        while i is not None:
            if i in p:raise ValueError('Actual Cú skeleton has a cyclic parent path')
            p.append(i);i=profile['joints'][i]['parent']
        return p
    paths={j['index']:path(j['index'])for j in profile['joints']};regions={b['engine_joint']:[]for b in boxes};proof=[]
    for owner,cloud in sorted(clouds.items()):
        if not len(cloud):raise ValueError('No selected body-owner cloud may disappear')
        scores=[]
        for box in boxes:
            a,b=paths[owner],paths[box['index']];distance=min(a.index(x)+b.index(x)for x in set(a)&set(b));scores.append((distance,_outside(box,idle,owner,cloud),box['engine_joint']))
        winner=min(scores);regions[winner[2]].append(owner);proof.append(dict(actual_body_owner_index=owner,actual_body_owner_name=profile['joints'][owner]['name'],points=len(cloud),engine_joint=winner[2],tree_distance=winner[0],Idle_exposure=winner[1],candidate_scores=scores))
    if set(x for ids in regions.values()for x in ids)!=set(clouds)or sum(map(len,regions.values()))!=len(clouds)or any(not ids for ids in regions.values()):raise ValueError('Every selected body owner and all11 actual hurt regions must be represented')
    return regions,proof

def outside(box,matrices,clouds,regions):return max(_outside(box,matrices,j,clouds[j])for j in regions[box['engine_joint']])

def compare(box,source,packed,clouds,regions,baseline):
    left,right=np.linalg.inv(source[box['index']]),np.linalg.inv(packed[box['index']]);bound=actual=0.
    for owner in regions[box['engine_joint']]:
        q=clouds[owner];a,b=left@source[owner],right@packed[owner];bound=max(bound,float(np.linalg.norm(a[:3,:3]-b[:3,:3],2))*float(np.linalg.norm(q,axis=1).max())+float(np.linalg.norm(a[:3,3]-b[:3,3])));actual=max(actual,float(np.linalg.norm(transform(q,a)-transform(q,b),axis=1).max()))
    source_exposure,packed_exposure=outside(box,source,clouds,regions),outside(box,packed,clouds,regions)
    row=dict(engine_joint=box['engine_joint'],new_source_outside_native=source_exposure,new_packed_outside_native=packed_exposure,actual_old12_integer_maximum_outside_native=baseline,derived_local_operator_bound_native=bound,actual_source_packed_local_point_delta_native=actual)
    if actual>bound+1e-6 or source_exposure>baseline+1e-5 or packed_exposure>baseline+bound+1e-5:raise ValueError('Own actual body-region exposure exceeds preserved twelve-clip envelope/derived codec bound: '+str(row))
    return row
