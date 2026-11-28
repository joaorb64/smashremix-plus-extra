"""Own selected-source regions derived from actual native11 descriptors/tree.

No other fighter's region map or zero-exposure claim. Each actual visible
source owner goes to the nearest descriptor joint in this profile's tree;
ties use actual qualified Idle cloud/box exposure. All owners are accounted.
Offset3 stays unchanged; native ftParam halves the three size components.
"""
import hashlib,math,struct
import numpy as np

def transform(q,m):return q@m[:3,:3].T+m[:3,3]
def descriptors(main,profile):
    start=profile['engine']['attribute_offset']+0x104;raw=main[start:start+11*36]
    if len(raw)!=396:raise ValueError('Complete actual native11 hurt descriptors required')
    boxes=[]
    for i in range(11):
        engine,placement,grab,*v=struct.unpack_from('>3i6f',raw,i*36)
        if engine not in {j['engine_id']for j in profile['joints']}or not all(math.isfinite(x)for x in v)or min(v[3:])<=0:raise ValueError('Actual selected native hurt ownership/dimensions are invalid')
        boxes.append(dict(engine_joint=engine,index=engine-4,placement=placement,grabbable=grab,offset=np.asarray(v[:3]),half_size=np.asarray(v[3:])/2))
    if len({b['engine_joint']for b in boxes})!=11:raise ValueError('Measure duplicate actual hurt ownership explicitly')
    return raw,boxes
def _owner_outside(box,matrices,owner,cloud):
    return float((np.abs(transform(cloud,np.linalg.inv(matrices[box['index']])@matrices[owner])-box['offset'])-box['half_size']).max())
def derive_regions(profile,boxes,clouds,idle):
    def path(i):
        values=[]
        while i is not None:
            if i in values:raise ValueError('Selected native skeleton tree is cyclic')
            values.append(i);i=profile['joints'][i]['parent']
        return values
    paths={j['index']:path(j['index'])for j in profile['joints']};regions={b['engine_joint']:[]for b in boxes};proof=[]
    for owner,cloud in sorted(clouds.items()):
        if not len(cloud):raise ValueError('No empty source owner may silently disappear')
        scores=[]
        for box in boxes:
            left,right=paths[owner],paths[box['index']];distance=min(left.index(x)+right.index(x)for x in set(left)&set(right));outside=_owner_outside(box,idle,owner,cloud);scores.append((distance,outside,box['engine_joint']))
        winner=min(scores);regions[winner[2]].append(owner)
        proof.append(dict(source_owner_index=owner,source_owner_name=profile['joints'][owner]['name'],source_points=len(cloud),selected_engine_joint=winner[2],tree_distance=winner[0],qualified_Idle_tie_exposure_native=winner[1],candidate_scores=[dict(tree_distance=d,Idle_exposure_native=o,engine_joint=e)for d,o,e in scores]))
    if set(x for ids in regions.values()for x in ids)!=set(clouds)or sum(map(len,regions.values()))!=len(clouds)or any(not ids for ids in regions.values()):raise ValueError('Every selected visible owner and all11 actual hurt regions must be represented')
    return regions,proof
def outside(box,matrices,clouds,regions):return max(_owner_outside(box,matrices,i,clouds[i])for i in regions[box['engine_joint']])
def compare(box,source,packed,clouds,regions,baseline):
    a,b=np.linalg.inv(source[box['index']]),np.linalg.inv(packed[box['index']]);bound=actual=0.
    for owner in regions[box['engine_joint']]:
        q=clouds[owner];u,v=a@source[owner],b@packed[owner];bound=max(bound,float(np.linalg.norm(u[:3,:3]-v[:3,:3],2))*float(np.linalg.norm(q,axis=1).max())+float(np.linalg.norm(u[:3,3]-v[:3,3])));actual=max(actual,float(np.linalg.norm(transform(q,u)-transform(q,v),axis=1).max()))
    sv,nv=outside(box,source,clouds,regions),outside(box,packed,clouds,regions)
    if actual>bound+1e-6 or sv>baseline+1e-5 or nv>baseline+bound+1e-5:raise ValueError('Actual own regional exposure exceeds qualified nine-clip envelope/derived codec bound: '+str((box['engine_joint'],sv,nv,baseline,bound,actual)))
    return dict(engine_joint=box['engine_joint'],new_source_outside_native=sv,new_packed_outside_native=nv,qualified9_maximum_outside_native=baseline,derived_local_operator_bound_native=bound,actual_source_packed_local_point_delta_native=actual)
