"""Independent actual packed contact geometry and decoded native pose proof."""
import math
import struct
from scripts.blitz_humanoid.profile import chain,target
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.subzero.special_data import SPECIALS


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


def geometry(profile,main,model,animations,evidence=None):
    fields=set(chain(model,profile['donor']['character']['table_head']));by_joint={}
    for j in profile['joints']:
        field=profile['descriptor']['high_offset']+j['index']*profile['descriptor']['stride_bytes']+4
        if field in fields:by_joint[j['index']]=triangles(model,target(model,field),profile['donor']['character']['table_head'])
        elif struct.unpack_from('>I',model,field)[0]!=0:raise ValueError('Unrelocated native joint display')
    if sum(len(t)for t in by_joint.values())!=741:raise ValueError('Original actual MK4 native face count changed')
    size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
    if not .25<=size<=4 or not math.isfinite(size):raise ValueError('Invalid actual native attribute size')
    result=dict(default_actor_size=size,native_attribute_offset=profile['engine']['attribute_offset']);contacts=[];floor=[];intent=[]
    if evidence is not None:evidence.update(geometry=result,contacts=contacts,floor=floor,intent=intent,actual_packed_triangles=by_joint)
    baseline=worlds(profile,animations['ICE_SHOT_GROUND'],0)
    for name,index in [('slide_foot',24),('rising_hand',12)]:
        points=[p for tri in by_joint[index]for p,c in tri]
        if not points:raise ValueError('Actual impact joint has no packed source geometry')
        center=tuple(round((min(p[i]for p in points)+max(p[i]for p in points))/2)for i in range(3));radius=math.ceil(max(math.dist(p,center)for p in points))+3
        result[name]=dict(center=center,radius=math.ceil(radius*size),unscaled_radius=radius,engine_joint=profile['joints'][index]['engine_id'],
            actual_packed_triangles=len(by_joint[index]),default_attribute_size_baked_once=size,optional_size='Native Size scales radius once; offsets/vertices use complete bone+TopN matrix')
    for slot,row in SPECIALS.items():
        if 'on'not in row:continue
        index=24 if slot=='SLIDE_GROUND'else 12;box=result['slide_foot'if index==24 else'rising_hand'];points=[p for tri in by_joint[index]for p,c in tri]
        for tick in range(row['on'],row['off']):
            matrices=worlds(profile,animations[slot],tick);center=transform(matrices[index],box['center']);pelvis=transform(matrices[1],(0,0,0))
            height_from_base=center[1]-transform(baseline[index],box['center'])[1]
            intent.append(dict(slot=slot,tick=tick,actual_contact_center_native=center,contact_forward_from_pelvis_native=center[2]-pelvis[2],contact_height_native=center[1],height_from_baseline_native=height_from_base))
            if slot=='SLIDE_GROUND'and center[2]-pelvis[2]<120:raise ValueError('Actual Slide boot does not lead the body')
            if slot.startswith('USP_')and height_from_base<50:raise ValueError('Actual rising palm does not rise above its original baseline')
            for facing in (-1,1):
                for factor in (.7,1.,1.3):
                    prefix=local([0,facing*math.pi/2,0,0,0,0,size*factor,size*factor,size*factor]);matrix=multiply(prefix,matrices[index]);actual_center=transform(matrix,box['center']);actual_radius=math.trunc(2*box['radius']*factor)/2
                    outside=max(math.dist(transform(matrix,p),actual_center)-actual_radius for p in points)
                    contacts.append(dict(slot=slot,tick=tick,facing=facing,optional_size=factor,maximum_actual_vertex_outside_native=outside))
                    if outside>0:raise ValueError('Actual packed contact surface escapes native hitbox')
    baseline_body=min(transform(baseline[j],p)[1]for j,ts in by_joint.items()for tri in ts for p,c in tri)
    soles={j:min(transform(baseline[j],p)[1]for tri in by_joint[j]for p,c in tri)for j in (19,24)}
    for slot,row in SPECIALS.items():
        if slot not in ('SLIDE_GROUND','USP_GROUND','LANDING_SPECIAL'):continue
        for tick in range(6 if slot=='USP_GROUND'else row['duration']+1):
            matrices=worlds(profile,animations[slot],tick)
            minimum,lowest_joint,lowest_point=min((transform(matrices[j],p)[1],j,p)for j,ts in by_joint.items()for tri in ts for p,c in tri)
            sole_delta=max(abs(min(transform(matrices[j],p)[1]for tri in by_joint[j]for p,c in tri)-reference)*size for j,reference in soles.items())
            body_delta=(minimum-baseline_body)*size;floor.append(dict(slot=slot,tick=tick,maximum_actual_sole_height_delta_native=sole_delta,actual_body_floor_delta_native=body_delta,
                actual_lowest_joint=profile['joints'][lowest_joint]['name'],actual_lowest_packed_vertex=lowest_point))
    result.update(actual_native_faces=741,maximum_contact_outside_native=max(r['maximum_actual_vertex_outside_native']for r in contacts),
        maximum_sole_height_delta_native=max(r['maximum_actual_sole_height_delta_native']for r in floor),minimum_body_floor_delta_native=min(r['actual_body_floor_delta_native']for r in floor),
        source_game_motion_supplied=False,source_pose_intent_verified=True)
    failures=[r for r in floor if r['maximum_actual_sole_height_delta_native']>2 or r['actual_body_floor_delta_native']< -2]
    if failures:raise ValueError('Actual packed ground contact/floor bound failed (%d poses): '%len(failures)+str(min(failures,key=lambda r:r['actual_body_floor_delta_native'])))
    return result,dict(geometry=result,contacts=contacts,floor=floor,intent=intent)
