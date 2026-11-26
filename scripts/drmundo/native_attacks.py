"""Actual classic fist/cleaver contacts and preserved hurt/floor proof for A."""
from collections import Counter
import math
import numpy as np
from scripts.drmundo.native_recovery import worlds,local,multiply,transform
from scripts.drmundo.attack_data import ATTACKS


def geometry(profile,main,animations,recovery_proof,evidence):
    triangles={int(i):ts for i,ts in recovery_proof['actual_packed_triangles'].items()}
    if sum(len(ts)for ts in triangles.values())!=5295:raise ValueError('Actual classic A geometry inventory differs')
    clouds={i:np.asarray([p for tri in ts for p,c in tri],dtype=float)for i,ts in triangles.items()if ts}
    expected=Counter(tuple(sorted(tuple(p)for p in t))for t in recovery_proof['source_weapon_triangles']);body={}
    for i,ts in triangles.items():
        points=set()
        for tri in ts:
            key=tuple(sorted(tuple(p)for p,c in tri))
            if i==12 and expected[key]:expected[key]-=1;continue
            points.update(p for p,c in tri)
        body[i]=np.asarray(sorted(points),dtype=float).reshape(-1,3)
    if any(expected.values())or len(recovery_proof['source_weapon_triangles'])!=104 or recovery_proof['geometry']['original_source_weapon_faces']!=86:raise ValueError('A body hurt coverage must exclude exact104 held/86original weapon identity')
    size=recovery_proof['geometry']['default_actor_size'];result=dict(default_actor_size=size,actual_native_faces=5295,held_uv_weapon_faces=104,original_thrown_weapon_faces=86)
    for name,i in [('fist_left',6),('cleaver',12)]:
        points=clouds[i];center=tuple(round((points[:,axis].min()+points[:,axis].max())/2)for axis in range(3));radius=math.ceil(float(np.linalg.norm(points-center,axis=1).max()))+3
        result[name]=dict(center=center,radius=math.ceil(radius*size),unscaled_radius=radius,engine_joint=profile['joints'][i]['engine_id'],actual_native_faces=len(triangles[i]))
    contacts=[];floor=[];hurt=[];intent=[];evidence.update(geometry=result,contacts=contacts,floor=floor,hurtbox_coverage=hurt,intent=intent)
    def posed(p,m):m=np.asarray(m);return p@m[:3,:3].T+m[:3,3]
    baseline=worlds(profile,animations['IDLE'],0);base_floor=min(posed(p,baseline[i])[:,1].min()for i,p in clouds.items());soles={i:posed(clouds[i],baseline[i])[:,1].min()for i in (19,24)}
    # Same exact measured eleven-box calibration used by the recovery audit.
    import struct
    attrs=profile['engine']['attribute_offset'];groups={5:(5,),6:(6,),12:(12,),14:(14,),8:(8,),15:(15,16),9:(9,10),25:(25,),20:(20,),26:(26,28),21:(21,23)}
    boxes=[]
    for index in range(11):
        j,placement,grab,*v=struct.unpack_from('>3i6f',main,attrs+0x104+index*36);boxes.append((j,np.array(v[:3]),np.array(v[3:])/2))
    for slot,row in ATTACKS.items():
        joint=6 if row['contact']=='fist_left'else 12;box=result[row['contact']]
        for tick in range(row['duration']+1):
            matrices=worlds(profile,animations[slot],tick)
            floor.append(dict(slot=slot,tick=tick,body_floor_delta_native=(min(posed(p,matrices[i])[:,1].min()for i,p in clouds.items())-base_floor)*size,
                maximum_sole_delta_native=max(abs(posed(clouds[i],matrices[i])[:,1].min()-v)*size for i,v in soles.items())))
            for j,center,half in boxes:
                inverse=np.linalg.inv(np.asarray(matrices[j-4]));outside=-math.inf
                for child in groups[j]:
                    points=body[child-4]
                    if len(points):outside=max(outside,float((np.abs(posed(points,inverse@np.asarray(matrices[child-4]))-center)-half).max()))
                hurt.append(dict(slot=slot,tick=tick,engine_joint=j,maximum_body_outside_native=outside))
            if row['on']<=tick<row['off']:
                center=transform(matrices[joint],box['center']);pelvis=transform(matrices[1],(0,0,0))
                intent.append(dict(slot=slot,tick=tick,center_height_native=center[1],forward_from_pelvis_native=center[2]-pelvis[2],cleaver_top_native=float(posed(clouds[12],matrices[12])[:,1].max()),head_origin_native=transform(matrices[8],(0,0,0))[1]))
                for facing in (-1,1):
                    for factor in (.7,1.,1.3):
                        matrix=multiply(local([0,facing*math.pi/2,0,0,0,0,size*factor,size*factor,size*factor]),matrices[joint]);center=transform(matrix,box['center']);radius=math.trunc(2*box['radius']*factor)/2
                        contacts.append(dict(slot=slot,tick=tick,facing=facing,optional_size=factor,maximum_vertex_outside_native=float((np.linalg.norm(posed(clouds[joint],matrix)-np.asarray(center),axis=1)-radius).max())))
    mean=lambda slot:sum(r['center_height_native']for r in intent if r['slot']==slot)/sum(r['slot']==slot for r in intent)
    result.update(maximum_contact_outside_native=max(r['maximum_vertex_outside_native']for r in contacts),maximum_body_hurtbox_outside_native=max(r['maximum_body_outside_native']for r in hurt),
        maximum_sole_height_delta_native=max(r['maximum_sole_delta_native']for r in floor),minimum_body_floor_delta_native=min(r['body_floor_delta_native']for r in floor),
        forward_tilt_mean_heights={s:mean(s)for s in ('FTILT_HIGH','FTILT','FTILT_LOW')},low_tilt_mean_height=mean('DTILT'),
        up_tilt_cleaver_above_head_native=min(r['cleaver_top_native']-r['head_origin_native']for r in intent if r['slot']=='UTILT'))
    if result['maximum_contact_outside_native']>0 or result['maximum_body_hurtbox_outside_native']>0:raise ValueError('Actual A contact or preserved body hurt coverage fails')
    if result['maximum_sole_height_delta_native']>2 or result['minimum_body_floor_delta_native']< -2:raise ValueError('Actual grounded A sole/floor bound fails')
    h=result['forward_tilt_mean_heights']
    if h['FTILT_HIGH']-h['FTILT']<40 or h['FTILT']-h['FTILT_LOW']<40 or h['FTILT']-mean('DTILT')<100:raise ValueError('Actual packed A tilt heights do not distinguish intent')
    if min(r['forward_from_pelvis_native']for r in intent if r['slot']!='UTILT')<100:raise ValueError('Actual packed punch/cleaver does not lead forward')
    if result['up_tilt_cleaver_above_head_native']<50:raise ValueError('Actual packed up-tilt does not reach above head')
    return result
