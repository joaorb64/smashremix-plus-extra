"""Owned chest-pass/dunk tuning and native basketball format."""
import hashlib
import math
import struct
from scripts.blitz.projectile import LAYOUT
from scripts.blitz_humanoid.profile import chain,target
from scripts.blitz_humanoid.textures import pack_uv,texture_commands,validate_texture

PASS_DURATION=34
PASS_RELEASE=12
DUNK_DURATION=42
DUNK_LAUNCH=7
DUNK_RELEASE=20
BALL_SHOW=2
LIFETIME=75
SLOTS=('PASS_GROUND','PASS_AIR','DUNK_GROUND','DUNK_AIR','FALL_SPECIAL','LANDING_SPECIAL')
TIMINGS={'IDLE':(96,{}),'PASS_GROUND':(PASS_DURATION,{'BALL_SHOW':BALL_SHOW,'BALL_RELEASE':PASS_RELEASE}),
    'PASS_AIR':(PASS_DURATION,{'BALL_SHOW':BALL_SHOW,'BALL_RELEASE':PASS_RELEASE}),
    'DUNK_GROUND':(DUNK_DURATION,{'BALL_SHOW':BALL_SHOW,'LAUNCH':DUNK_LAUNCH,'BALL_RELEASE':DUNK_RELEASE}),
    'DUNK_AIR':(DUNK_DURATION,{'BALL_SHOW':BALL_SHOW,'LAUNCH':DUNK_LAUNCH,'BALL_RELEASE':DUNK_RELEASE}),
    'FALL_SPECIAL':(24,{}),'LANDING_SPECIAL':(12,{})}
HITBOX=dict(size=86,angle=35,knockback_scale=70,damage=9,element=0,
    knockback_weight=0,shield_damage=0,attack_count=1,can_setoff=1,sfx=28,
    priority=1,can_rehit_item=0,can_rehit_fighter=0,can_hop=0,can_reflect=1,
    can_absorb=0,can_shield=1,unused_0x2F_b6=0,unused_0x2F_b7=0,knockback_base=30)


def artifact_digest(name,data):
    if name.endswith(('.asm','.txt')):data=data.replace(b'\r\n',b'\n')
    return hashlib.sha256(data).hexdigest()


def basketball_bytes(source):
    """One native resident resource with pass/dunk attributes and real UV ball."""
    triangles=source['triangles'];texture=source['texture'];validate_texture(texture)
    if not 16<=len(triangles)<=512:raise ValueError('Bounded authored basketball source required')
    points=[p for tri in triangles for p,uv in tri]
    if any(len(p)!=3 or any(type(v)!=int or not -32000<=v<=32000 for v in p) for p in points):
        raise ValueError('Basketball native coordinate overflow')
    low=[min(p[i] for p in points) for i in range(3)];high=[max(p[i] for p in points) for i in range(3)]
    if any(abs(a+b)>1 for a,b in zip(low,high)):raise ValueError('Basketball source must be centered in weapon-world space')
    radius=math.ceil(max(math.sqrt(sum(v*v for v in p)) for p in points))+4
    if radius>100:raise ValueError('Basketball source exceeds intended native prop budget')
    data=bytearray(128);pointers={}
    for offset,dunk in ((0,False),(64,True)):
        struct.pack_into('>4h',data,offset+0x1c,high[1]+4,0,low[1]-4,max(abs(low[0]),abs(high[0]))+4)
        tuning=dict(HITBOX,size=radius*2)
        if dunk:tuning.update(angle=270,damage=12,knockback_scale=55,knockback_base=35)
        words=[]
        for fields in LAYOUT:
            word,width=0,0
            for name,bits in fields:
                value=tuning[name]
                if not 0<=value<1<<bits:raise ValueError('Basketball native attribute overflow')
                word=(word<<bits)|value;width+=bits
            words.append(word<<(32-width))
        struct.pack_into('>4I',data,offset+0x24,*words)
    texture_offset=len(data);data.extend(texture['rgba16']);data.extend(bytes((-len(data))%8))
    batches=[]
    for triangle in triangles:
        if len(triangle)!=3:raise ValueError('Triangulated basketball source required')
        batches.append(len(data))
        for xyz,uv in triangle:data.extend(struct.pack('>hhhHhhBBBB',*xyz,0,*pack_uv(uv,texture),255,255,255,255))
    display=len(data);pointers[0]=display;pointers[64]=display
    commands=[(0xE7000000,0),(0xD7000000,0),(0xD9F1FFFF,5),(0xFC121824,0xFF33FFFF)]
    for first,second in texture_commands(texture,texture_offset):
        if first>>24==0xFD:pointers[display+len(commands)*8+4]=texture_offset
        commands.append((first,second))
    for vertices in batches:
        pointers[display+len(commands)*8+4]=vertices
        commands.extend(((0x01003006,0),(0x05000204,0)))
    commands.extend(((0xE7000000,0),(0xD7000000,0),(0xE2001E01,0),(0xD9FFFFFF,0x20000),(0xDF000000,0)))
    for a,b in commands:data.extend(struct.pack('>II',a,b))
    fields=sorted(pointers)
    for i,field in enumerate(fields):
        following=fields[i+1] if i+1<len(fields) else 0x3fffc
        struct.pack_into('>HH',data,field,following//4,pointers[field]//4)
    if chain(data,0)!=fields or any(target(data,p)!=v for p,v in pointers.items()):raise ValueError('Basketball relocation graph differs')
    return bytes(data)


def move_data(actions,model):
    for slot in ('IDLE',*SLOTS):
        clip=actions[slot];report=clip['report'];duration,markers=TIMINGS[slot]
        if report['duration_ticks']!=duration or report['source_fps']!=60 or report['loop']!=(slot in ('IDLE','FALL_SPECIAL')):
            raise ValueError('Rodman saved Action timing/rate/loop differs from native contract')
        actual=dict(clip['markers'])
        if any(actual.get(name)!=report['source_start']+tick for name,tick in markers.items()):
            raise ValueError('Rodman ball/launch markers differ from native event tuning')
    lines=['// Generated from saved Rodman Actions and the actual hand-ball model variant.','scope RodmanMovesData {']
    for name,value in dict(PASS_DURATION=PASS_DURATION,PASS_RELEASE=PASS_RELEASE,DUNK_DURATION=DUNK_DURATION,
        DUNK_LAUNCH=DUNK_LAUNCH,DUNK_RELEASE=DUNK_RELEASE,BALL_SHOW=BALL_SHOW,LIFETIME=LIFETIME,
        HAND_STRUCT_OFFSET=0x928,HELD_BALL_DISPLAY=model['held_football_display']).items():
        lines.append(f'    constant {name}({value})')
    for name,values in dict(pass_velocity=(55.,10.),dunk_velocity=(18.,-70.),launch_velocity=(16.,84.),
                            gravity=(.75,95.),spin=(.16,),fall_drift=(.65,),landing_speed=(.6,)).items():
        lines.extend((f'    {name}:','    float32 '+','.join(map(str,values))))
    lines.extend(('    ball_grip:','    float32 '+','.join(map(str,model['variants']['football']['grip'])),'}',''))
    return '\n'.join(lines).encode('ascii')
