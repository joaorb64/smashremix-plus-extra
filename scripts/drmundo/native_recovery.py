"""Actual classic packed contact, fixed hurtbox and boot proof for owned recovery."""
import math
import struct
from collections import Counter
import numpy as np
from scripts.blitz_humanoid.profile import chain,target
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.drmundo.recovery_data import RECOVERY


def triangles(data,start,head=4):
    fields=set(chain(data,head));cache={};result=[];active=set();commands=0
    def read(entry):
        nonlocal commands
        if entry in active:raise ValueError('Recursive native display')
        active.add(entry);pc=entry
        while True:
            commands+=1
            if commands>20000 or pc%8 or not 0<=pc<=len(data)-8:raise ValueError('Invalid native display boundary')
            a,b=struct.unpack_from('>II',data,pc);op=a>>24
            if op==0xDF:break
            if op==1:
                count=(a>>12)&255;last=(a>>1)&127;first=last-count
                if pc+4 not in fields or not 1<=count<=30 or not 0<=first<last<=32:raise ValueError('Invalid native vertex-cache load')
                address=target(data,pc+4)
                if address+count*16>len(data):raise ValueError('Native vertices outside model')
                for i in range(count):
                    p=struct.unpack_from('>hhhHhhBBBB',data,address+i*16);cache[first+i]=(tuple(p[:3]),tuple(p[-4:]))
            elif op==5:
                indices=[(a>>s)&255 for s in (16,8,0)]
                if any(i%2 or i//2 not in cache for i in indices):raise ValueError('Native triangle vertex-cache miss')
                result.append([cache[i//2]for i in indices])
            elif op==0xDE:
                if pc+4 not in fields:raise ValueError('Native display call lacks relocation')
                read(target(data,pc+4))
            elif op==0xFD:
                if pc+4 not in fields or target(data,pc+4)%8:raise ValueError('Invalid native texture relocation')
            elif op not in (0xE7,0xE6,0xE3,0xE2,0xD7,0xD9,0xFC,0xF5,0xF3,0xF2,0xF9):raise ValueError('Unsupported actual native display opcode '+hex(op))
            pc+=8
        active.remove(entry)
    read(start);return result


def local(v):
    rx,ry,rz,tx,ty,tz,sx,sy,sz=v;a,b,c,d,e,f=math.sin(rx),math.cos(rx),math.sin(ry),math.cos(ry),math.sin(rz),math.cos(rz)
    return [[f*d*sx,(f*c*a-e*b)*sy,(f*c*b+e*a)*sz,tx],[e*d*sx,(e*c*a+f*b)*sy,(e*c*b-f*a)*sz,ty],[-c*sx,d*a*sy,d*b*sz,tz],[0,0,0,1]]


def multiply(a,b):return [[sum(a[r][k]*b[k][c]for k in range(4))for c in range(4)]for r in range(4)]
def transform(m,p):return tuple(sum(m[r][i]*p[i]for i in range(3))+m[r][3]for r in range(3))


def worlds(profile,data,tick):
    tracks=decode_tracks(data,len(profile['joints']));result=[]
    for j in profile['joints']:
        m=local(unpack_pose(tracks[j['index']].sample(tick)));result.append(m if j['parent']is None else multiply(result[j['parent']],m))
    return result


def geometry(profile,main,model,animations,source_weapon,evidence,original_weapon_faces):
    fields=set(chain(model,profile['donor']['character']['table_head']));triangles_by_joint={}
    for joint in profile['joints']:
        field=profile['descriptor']['high_offset']+joint['index']*profile['descriptor']['stride_bytes']+4
        if field in fields:triangles_by_joint[joint['index']]=triangles(model,target(model,field),profile['donor']['character']['table_head'])
        elif struct.unpack_from('>I',model,field)[0]:raise ValueError('Unrelocated actual classic display')
    if sum(len(ts)for ts in triangles_by_joint.values())!=5295:raise ValueError('Actual classic5295face body changed')
    hand=12;weapon=Counter(tuple(sorted(tuple(p)for p in tri))for tri in source_weapon);body={};hand_weapon=[]
    for index,ts in triangles_by_joint.items():
        points=set()
        for tri in ts:
            key=tuple(sorted(p for p,c in tri))
            if index==hand and weapon[key]:weapon[key]-=1;hand_weapon.append([p for p,c in tri]);continue
            points.update(p for p,c in tri)
        body[index]=np.asarray(sorted(points),dtype=float).reshape(-1,3)
    evidence.update(actual_packed_triangles=triangles_by_joint,weapon_attribution=dict(original_source_faces=original_weapon_faces,held_uv_tessellated_source_faces=len(source_weapon),matched_native_faces=len(hand_weapon),
        unmatched_source_faces=[dict(triangle=k,count=v)for k,v in weapon.items()if v],actual_native_hand_faces=len(triangles_by_joint[hand])))
    if original_weapon_faces!=86 or len(source_weapon)!=104 or any(weapon.values())or len(hand_weapon)!=104:raise ValueError('Actual86source/104UV-held cleaver identity failed: '+str({k:v for k,v in evidence['weapon_attribution'].items()if k!='unmatched_source_faces'}))
    contacts=[];floors=[];hurt=[];intent=[];size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
    result=dict(actual_native_faces=5295,original_source_weapon_faces=86,source_attributed_held_uv_weapon_faces=104,default_actor_size=size,profile_hurtboxes_changed=False)
    evidence.update(geometry=result,contacts=contacts,floors=floors,hurtbox_coverage=hurt,intent=intent,actual_packed_triangles=triangles_by_joint)
    for name,index in [('cleaver',hand),('body',2)]:
        points=[p for tri in triangles_by_joint[index]for p,c in tri];center=tuple(round((min(p[i]for p in points)+max(p[i]for p in points))/2)for i in range(3))
        radius=math.ceil(max(math.dist(p,center)for p in points))+3
        result[name]=dict(center=center,radius=math.ceil(radius*size),unscaled_radius=radius,engine_joint=profile['joints'][index]['engine_id'],actual_packed_faces=len(triangles_by_joint[index]))
    def points_at(points,matrix):return points@np.asarray(matrix)[:3,:3].T+np.asarray(matrix)[:3,3]
    evidence['nonrendering_empty_display_joints']=[dict(index=i,engine_joint=profile['joints'][i]['engine_id'],name=profile['joints'][i]['name'])for i,ts in triangles_by_joint.items()if not ts]
    clouds={i:np.asarray([p for tri in ts for p,c in tri],dtype=float)for i,ts in triangles_by_joint.items()if ts}
    reference=worlds(profile,animations['IDLE'],0);base_floor=min(points_at(p,reference[i])[:,1].min()for i,p in clouds.items())
    base_soles={i:points_at(clouds[i],reference[i])[:,1].min()for i in (19,24)}
    # Every body vertex belongs to the existing eleven measured native boxes.
    # The held cleaver is excluded only by its saved source-face attribution.
    groups={5:(5,),6:(6,),12:(12,),14:(14,),8:(8,),15:(15,16),9:(9,10),25:(25,),20:(20,),26:(26,28),21:(21,23)}
    boxes=[];attrs=profile['engine']['attribute_offset']
    for index in range(11):
        j,placement,grabbable,*values=struct.unpack_from('>3i6f',main,attrs+0x104+index*36)
        if j not in groups:raise ValueError('Unexpected classic body hurtbox joint')
        boxes.append((j,np.array(values[:3]),np.array(values[3:])/2))
    for slot,row in RECOVERY.items():
        for tick in range(row['duration']+1):
            matrices=worlds(profile,animations[slot],tick)
            for j,center,half in boxes:
                inverse=np.linalg.inv(np.asarray(matrices[j-4]));outside=-math.inf
                for engine in groups[j]:
                    points=body[engine-4]
                    if not len(points):continue
                    relative=inverse@np.asarray(matrices[engine-4]);posed=points_at(points,relative)
                    outside=max(outside,float((np.abs(posed-center)-half).max()))
                hurt.append(dict(slot=slot,tick=tick,engine_joint=j,maximum_actual_body_outside_native=outside))
            if slot=='LANDING_SPECIAL'or slot=='USP_GROUND'and tick<7:
                posed={i:points_at(p,matrices[i])for i,p in clouds.items()};floor=min(p[:,1].min()for p in posed.values())
                delta=max(abs(posed[i][:,1].min()-v)*size for i,v in base_soles.items())
                floors.append(dict(slot=slot,tick=tick,maximum_actual_sole_delta_native=delta,actual_body_floor_delta_native=(floor-base_floor)*size))
            if 'on'in row and row['on']<=tick<row['off']:
                weapon_points=points_at(np.asarray(hand_weapon).reshape(-1,3),matrices[hand]);head=transform(matrices[8],(0,0,0))
                intent.append(dict(slot=slot,tick=tick,actual_cleaver_top_native=float(weapon_points[:,1].max()),actual_head_origin_native=head[1]))
                for name,index in [('cleaver',hand),('body',2)]:
                    box=result[name]
                    for facing in (-1,1):
                        for factor in (.7,1,1.3):
                            prefix=local([0,facing*math.pi/2,0,0,0,0,size*factor,size*factor,size*factor]);matrix=multiply(prefix,matrices[index]);center=transform(matrix,box['center'])
                            points=points_at(clouds[index],matrix);radius=math.trunc(2*box['radius']*factor)/2
                            contacts.append(dict(slot=slot,tick=tick,name=name,facing=facing,optional_size=factor,maximum_actual_vertex_outside_native=float((np.linalg.norm(points-np.asarray(center),axis=1)-radius).max())))
    result.update(maximum_contact_outside_native=max(r['maximum_actual_vertex_outside_native']for r in contacts),maximum_body_hurtbox_outside_native=max(r['maximum_actual_body_outside_native']for r in hurt),
        maximum_sole_height_delta_native=max(r['maximum_actual_sole_delta_native']for r in floors),minimum_body_floor_delta_native=min(r['actual_body_floor_delta_native']for r in floors),
        peak_cleaver_above_head_native=min(r['actual_cleaver_top_native']-r['actual_head_origin_native']for r in intent if 10<=r['tick']<=17))
    if result['maximum_contact_outside_native']>0:raise ValueError('Actual classic cleaver/body escapes native contact sphere')
    if result['maximum_body_hurtbox_outside_native']>0:raise ValueError('New source pose escapes preserved classic hurt coverage')
    if result['maximum_sole_height_delta_native']>2 or result['minimum_body_floor_delta_native']< -2:raise ValueError('Actual classic grounded boot/floor bound failed')
    if result['peak_cleaver_above_head_native']<50:raise ValueError('Actual rising cleaver does not lead above head')
    return result
