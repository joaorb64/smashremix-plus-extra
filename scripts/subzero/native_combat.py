"""Actual selected-body combat clouds, support/floor and directional proof."""
import math
import struct
import numpy as np
from scripts.blitz_humanoid.profile import chain,target
from scripts.subzero.native_specials import triangles,worlds,local,multiply,transform
from scripts.subzero.combat_data import COMBAT,AERIALS


def geometry(profile,main,model,animations,author,evidence):
    fields=set(chain(model,profile['donor']['character']['table_head']));by_joint={}
    for joint in profile['joints']:
        field=profile['descriptor']['high_offset']+joint['index']*profile['descriptor']['stride_bytes']+4
        if field in fields:by_joint[joint['index']]=triangles(model,target(model,field),profile['donor']['character']['table_head'])
        elif struct.unpack_from('>I',model,field)[0]:raise ValueError('Unrelocated actual combat display')
    if sum(len(ts)for ts in by_joint.values())!=741:raise ValueError('Actual selected741faces changed')
    size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0];clouds={i:np.asarray(sorted({p for tri in ts for p,c in tri}),float)for i,ts in by_joint.items()if ts};result=dict(actual_native_faces=741,default_actor_size=size)
    for name in ('hand.L','hand.R','foot.L','foot.R'):
        index=next(j['index']for j in profile['joints']if j['name']==name);p=clouds[index];center=tuple(round((p[:,axis].min()+p[:,axis].max())/2)for axis in range(3));radius=math.ceil(float(np.linalg.norm(p-center,axis=1).max()))+3
        result[name]=dict(center=center,radius=math.ceil(radius*size),unscaled_radius=radius,engine_joint=profile['joints'][index]['engine_id'],actual_native_faces=len(by_joint[index]))
    contacts=[];floor=[];intent=[];evidence.update(geometry=result,contacts=contacts,floor=floor,intent=intent,actual_packed_triangles=by_joint)
    def posed(p,m):m=np.asarray(m);return p@m[:3,:3].T+m[:3,3]
    baseline=worlds(profile,animations['ICE_SHOT_GROUND'],0);base_floor=min(posed(p,baseline[i])[:,1].min()for i,p in clouds.items());soles={i:posed(clouds[i],baseline[i])[:,1].min()for i in (19,24)}
    supports={(r['slot'],r['tick']):r['support_sides']for r in author['support_guides']}
    for slot,row in COMBAT.items():
        for tick in range(row['duration']+1):
            matrices=worlds(profile,animations[slot],tick)
            if slot not in AERIALS:
                support=[19 if s=='L'else 24 for s in supports.get((slot,tick),('L','R'))]
                floor.append(dict(slot=slot,tick=tick,support_engine_joints=[i+4 for i in support],maximum_support_sole_delta_native=max(abs(posed(clouds[i],matrices[i])[:,1].min()-soles[i])*size for i in support),body_floor_delta_native=(min(posed(p,matrices[i])[:,1].min()for i,p in clouds.items())-base_floor)*size))
            for window,(on,off)in enumerate(row['windows']):
                if not on<=tick<off:continue
                limbs=(row['limbs'][window],)if slot=='DSMASH'else row['limbs']
                for limb in limbs:
                    index=next(j['index']for j in profile['joints']if j['name']==limb);box=result[limb];p=posed(clouds[index],matrices[index]);center=transform(matrices[index],box['center']);pelvis=transform(matrices[1],(0,0,0));origin=transform(matrices[index],(0,0,0));head=transform(matrices[8],(0,0,0))
                    intent.append(dict(slot=slot,tick=tick,window=window,limb=limb,center_height_native=center[1],forward_from_pelvis_native=center[2]-pelvis[2],below_pelvis_native=pelvis[1]-center[1],actual_top_above_head_native=float(p[:,1].max())-head[1],actual_bottom_below_ankle_native=origin[1]-float(p[:,1].min()),actual_vertical_span_native=float(p[:,1].max()-p[:,1].min())))
                    for facing in (-1,1):
                        for factor in (.7,1.,1.3):
                            matrix=multiply(local([0,facing*math.pi/2,0,0,0,0,size*factor,size*factor,size*factor]),matrices[index]);center=transform(matrix,box['center']);radius=math.trunc(2*box['radius']*factor)/2
                            contacts.append(dict(slot=slot,tick=tick,window=window,limb=limb,facing=facing,optional_size=factor,maximum_vertex_outside_native=float((np.linalg.norm(posed(clouds[index],matrix)-np.asarray(center),axis=1)-radius).max())))
    mean=lambda s:sum(r['center_height_native']for r in intent if r['slot']==s)/sum(r['slot']==s for r in intent)
    result.update(maximum_contact_outside_native=max(r['maximum_vertex_outside_native']for r in contacts),maximum_support_sole_delta_native=max(r['maximum_support_sole_delta_native']for r in floor),minimum_body_floor_delta_native=min(r['body_floor_delta_native']for r in floor),
        forward_smash_mean_heights={s:mean(s)for s in ('FSMASH_HIGH','FSMASH','FSMASH_LOW')},up_smash_minimum_above_head=min(r['actual_top_above_head_native']for r in intent if r['slot']=='USMASH'),up_air_minimum_above_head=min(r['actual_top_above_head_native']for r in intent if r['slot']=='UAIR'),
        back_air_maximum_forward=max(r['forward_from_pelvis_native']for r in intent if r['slot']=='BAIR'),back_sweep_maximum_forward=max(r['forward_from_pelvis_native']for r in intent if r['slot']=='DSMASH'and r['window']==1),
        down_air_minimum_below_pelvis=min(r['below_pelvis_native']for r in intent if r['slot']=='DAIR'),down_air_minimum_vertical_span=min(r['actual_vertical_span_native']for r in intent if r['slot']=='DAIR'),down_air_minimum_toe_drop=min(r['actual_bottom_below_ankle_native']for r in intent if r['slot']=='DAIR'))
    if result['maximum_contact_outside_native']>0 or result['maximum_support_sole_delta_native']>2 or result['minimum_body_floor_delta_native']< -2:raise ValueError('Actual combat contact/support/floor bounds fail')
    h=result['forward_smash_mean_heights']
    if h['FSMASH_HIGH']-h['FSMASH']<60 or h['FSMASH']-h['FSMASH_LOW']<60 or result['up_smash_minimum_above_head']<50 or result['up_air_minimum_above_head']<50:raise ValueError('Actual combat upward/height intent fails')
    if result['back_air_maximum_forward']> -100 or result['back_sweep_maximum_forward']> -100:raise ValueError('Actual back kick/sweep does not lead behind actor')
    if result['down_air_minimum_below_pelvis']<200 or result['down_air_minimum_vertical_span']<40 or result['down_air_minimum_toe_drop']<20:raise ValueError('Actual down kick is not physically down-oriented')
    return result
