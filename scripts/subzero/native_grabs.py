"""Actual right-fist search, stationary support, hold/throw source pose proof."""
import math
import struct
import numpy as np
from scripts.blitz_humanoid.profile import chain,target
from scripts.subzero.native_specials import triangles,worlds,local,multiply,transform
from scripts.subzero.grab_data import GRABS


def geometry(profile,main,model,animations,author,evidence):
    fields=set(chain(model,profile['donor']['character']['table_head']));by_joint={}
    for j in profile['joints']:
        field=profile['descriptor']['high_offset']+j['index']*profile['descriptor']['stride_bytes']+4
        if field in fields:by_joint[j['index']]=triangles(model,target(model,field),profile['donor']['character']['table_head'])
        elif struct.unpack_from('>I',model,field)[0]:raise ValueError('Unrelocated actual grab display')
    if sum(len(ts)for ts in by_joint.values())!=741:raise ValueError('Actual selected741face body changed')
    clouds={i:np.asarray(sorted({p for tri in ts for p,c in tri}),float)for i,ts in by_joint.items()if ts};size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0];p=clouds[12]
    center=tuple(round((p[:,axis].min()+p[:,axis].max())/2)for axis in range(3));radius=math.ceil(float(np.linalg.norm(p-center,axis=1).max()))+3
    result=dict(default_actor_size=size,actual_native_faces=741,**{'hand.R':dict(engine_joint=16,center=center,radius=math.ceil(radius*size),unscaled_radius=radius,actual_native_faces=len(by_joint[12]))})
    contacts=[];floor=[];intent=[];evidence.update(geometry=result,contacts=contacts,floor=floor,intent=intent,actual_packed_triangles=by_joint)
    def posed(points,m):m=np.asarray(m);return points@m[:3,:3].T+m[:3,3]
    base=worlds(profile,animations['ICE_SHOT_GROUND'],0);base_floor=min(posed(p,base[i])[:,1].min()for i,p in clouds.items());soles={i:posed(clouds[i],base[i])[:,1].min()for i in (19,24)};supports={(r['slot'],r['tick']):r['support_sides']for r in author['support_guides']}
    for slot,row in GRABS.items():
        for tick in range(row['duration']+1):
            matrices=worlds(profile,animations[slot],tick);support=[19 if s=='L'else 24 for s in supports.get((slot,tick),('L','R'))]
            floor.append(dict(slot=slot,tick=tick,support_engine_joints=[i+4 for i in support],maximum_support_sole_delta_native=max(abs(posed(clouds[i],matrices[i])[:,1].min()-soles[i])*size for i in support),body_floor_delta_native=(min(posed(p,matrices[i])[:,1].min()for i,p in clouds.items())-base_floor)*size))
            hand=transform(matrices[12],(0,0,0));held=transform(matrices[25],(0,0,0));pelvis=transform(matrices[1],(0,0,0));intent.append(dict(slot=slot,tick=tick,right16_native_point=hand,genuine29_native_point=held,hand_forward_from_pelvis_native=hand[2]-pelvis[2]))
            if slot=='GRAB'and row['on']<=tick<row['off']:
                for facing in (-1,1):
                    for factor in (.7,1.,1.3):
                        m=multiply(local([0,facing*math.pi/2,0,0,0,0,size*factor,size*factor,size*factor]),matrices[12]);c=transform(m,center);r=math.trunc(2*result['hand.R']['radius']*factor)/2
                        contacts.append(dict(slot=slot,tick=tick,facing=facing,optional_size=factor,maximum_vertex_outside_native=float((np.linalg.norm(posed(clouds[12],m)-np.asarray(c),axis=1)-r).max())))
    result.update(maximum_contact_outside_native=max(r['maximum_vertex_outside_native']for r in contacts),maximum_support_sole_delta_native=max(r['maximum_support_sole_delta_native']for r in floor),minimum_body_floor_delta_native=min(r['body_floor_delta_native']for r in floor),minimum_search_forward_native=min(r['hand_forward_from_pelvis_native']for r in intent if r['slot']=='GRAB'and GRABS['GRAB']['on']<=r['tick']<GRABS['GRAB']['off']))
    if result['maximum_contact_outside_native']>0 or result['maximum_support_sole_delta_native']>2 or result['minimum_body_floor_delta_native']< -2 or result['minimum_search_forward_native']<100:raise ValueError('Actual grab search/support/floor intent failed')
    return result
