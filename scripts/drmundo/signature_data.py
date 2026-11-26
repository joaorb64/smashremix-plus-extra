"""Dr. Mundo's reversible Smash timing and native bonesaw format."""
import struct
import hashlib
import math
from scripts.blitz.projectile import LAYOUT
from scripts.blitz_humanoid.profile import chain,target

THROW_DURATION=46
RELEASE=14
DOSAGE_DURATION=180
HEAL_TICKS=(30,60,90,120,150)
LIFETIME=70
SPEED=65.0
SLOTS=('BONESAW_GROUND','BONESAW_AIR','DOSAGE_GROUND','DOSAGE_AIR')
HITBOX=dict(size=170,angle=25,knockback_scale=55,damage=10,element=0,
    knockback_weight=0,shield_damage=0,attack_count=1,can_setoff=1,sfx=28,
    priority=1,can_rehit_item=0,can_rehit_fighter=0,can_hop=0,can_reflect=1,
    can_absorb=0,can_shield=1,unused_0x2F_b6=0,unused_0x2F_b7=0,knockback_base=35)


def artifact_digest(name,data):
    """Git text checkout conversion must not invalidate a matched artifact set."""
    if name.endswith(('.asm','.txt')):data=data.replace(b'\r\n',b'\n')
    return hashlib.sha256(data).hexdigest()


def align_projectile_source(triangles):
    """Rotate fighter-model +Z forward into WP-world +X, then center blade.

    The saved source mesh stays in its original fitted hand-grip space. Native
    weapons move in world X/Y, while the fighter model faces model Z. Keeping
    the original model coordinates would make the thrown blade edge-on.
    """
    rotated=[[(tuple((xyz[2],xyz[1],-xyz[0])),rgba) for xyz,rgba in triangle] for triangle in triangles]
    points=[xyz for triangle in rotated for xyz,rgba in triangle]
    if not points:raise ValueError('Actual source bonesaw has no vertices')
    low=tuple(min(p[i] for p in points) for i in range(3));high=tuple(max(p[i] for p in points) for i in range(3))
    center=tuple(round((a+b)/2) for a,b in zip(low,high))
    result=[[(tuple(v-c for v,c in zip(xyz,center)),rgba) for xyz,rgba in triangle] for triangle in rotated]
    return result,dict(model_to_projectile_rotation=[[0,0,1],[0,1,0],[-1,0,0]],
                       source_grip_center_native=center,uncentered_bounds=dict(min=low,max=high),
                       centered_bounds=dict(min=[a-c for a,c in zip(low,center)],max=[b-c for b,c in zip(high,center)]))


def projectile_bytes(source):
    """Serialize the actual source bonesaw, with sampled diffuse vertex colors.

    Each triangle has its own 3-vertex cache, preserving the edited source
    silhouette. This small projectile uses source-derived colors, not a new
    body mesh or an assertion of full projectile texture fidelity.
    """
    triangles=source['triangles']
    if not 1<=len(triangles)<=512:raise ValueError('Bounded source bonesaw required')
    points=[]
    for triangle in triangles:
        if len(triangle)!=3:raise ValueError('Triangulated source required')
        for xyz,rgba in triangle:
            if len(xyz)!=3 or any(type(v)!=int or not -32768<=v<=32767 for v in xyz):
                raise ValueError('Bonesaw coordinates exceed native vertex bounds')
            if len(rgba)!=4 or any(type(v)!=int or not 0<=v<=255 for v in rgba):
                raise ValueError('Bonesaw source color invalid')
            points.append(xyz)
    low=[min(p[i] for p in points) for i in range(3)];high=[max(p[i] for p in points) for i in range(3)]
    radius=max(25,math.ceil(max(math.sqrt(sum(v*v for v in p)) for p in points))+4)
    top,bottom,width=high[1]+4,low[1]-4,max(abs(low[0]),abs(high[0]))+4
    if any(not -32768<=v<=32767 for v in (top,bottom,width,radius)):
        raise ValueError('Bonesaw collision bounds exceed native map coordinates')
    data=bytearray(64);struct.pack_into('>hhhh',data,0x1c,top,0,bottom,width)
    words=[]
    for fields in LAYOUT:
        word,width=0,0
        for name,bits in fields:
            value=radius*2 if name=='size' else HITBOX[name]
            if not 0<=value<1<<bits:raise ValueError('Bonesaw native attribute overflow')
            word=(word<<bits)|value;width+=bits
        words.append(word<<(32-width))
    struct.pack_into('>4I',data,0x24,*words)
    starts=[]
    for triangle in triangles:
        if len(triangle)!=3:raise ValueError('Triangulated source required')
        starts.append(len(data))
        for xyz,rgba in triangle:
            if len(xyz)!=3 or any(type(v)!=int or not -32768<=v<=32767 for v in xyz):
                raise ValueError('Bonesaw coordinates exceed native vertex bounds')
            if len(rgba)!=4 or any(type(v)!=int or not 0<=v<=255 for v in rgba):
                raise ValueError('Bonesaw source color invalid')
            data.extend(struct.pack('>hhhHhhBBBB',*xyz,0,0,0,*rgba))
    display=len(data)
    commands=[(0xE7000000,0),(0xD7000000,0),(0xD9FDF9FF,5),(0xFCFFFFFF,0xFFFE793C)]
    pointers={0:display}
    for start in starts:
        pointers[display+len(commands)*8+4]=start
        commands.extend(((0x01003006,0),(0x05000204,0)))
    commands.extend(((0xE7000000,0),(0xD9FFFFFF,0x00020000),(0xDF000000,0)))
    for a,b in commands:data.extend(struct.pack('>II',a,b))
    fields=sorted(pointers)
    for i,field in enumerate(fields):
        following=fields[i+1] if i+1<len(fields) else 0x3fffc
        struct.pack_into('>HH',data,field,following//4,pointers[field]//4)
    if chain(data,0)!=fields or any(target(data,p)!=v for p,v in pointers.items()):
        raise ValueError('Bonesaw relocation chain differs from real displays')
    return bytes(data)


def move_data(actions):
    for slot in SLOTS:
        clip=actions[slot];report=clip['report'];markers=dict(clip['markers'])
        duration=THROW_DURATION if slot.startswith('BONESAW') else DOSAGE_DURATION
        required={'BONESAW_RELEASE':RELEASE} if slot.startswith('BONESAW') else {
            'DOSAGE_HEAL_'+str(i+1):tick for i,tick in enumerate(HEAL_TICKS)}
        if report['loop'] or report['duration_ticks']!=duration or report['source_fps']!=60:
            raise ValueError('Signature animation duration/loop/rate differs from tuning')
        if any(markers.get(name)!=report['source_start']+tick for name,tick in required.items()):
            raise ValueError('Signature markers differ from native events')
    return ('''// Generated from saved Dr. Mundo Actions; do not hand edit.
scope DrMundoMovesData {
    constant THROW_DURATION(%d)
    constant RELEASE_FRAME(%d)
    constant DOSAGE_DURATION(%d)
    constant HEAL_INTERVAL(%d)
    constant HEAL_COUNT(%d)
    constant PROJECTILE_LIFETIME(%d)
    constant HAND_STRUCT_OFFSET(0x928)
    constant SPEED_BITS(0x%08X)
}
'''%(THROW_DURATION,RELEASE,DOSAGE_DURATION,HEAL_TICKS[0],len(HEAL_TICKS),LIFETIME,
     struct.unpack('>I',struct.pack('>f',SPEED))[0])).encode('ascii')
