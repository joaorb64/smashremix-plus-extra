"""Sub-Zero's owned ice-shot tuning, native weapon bytes and marker contract."""
import struct
from scripts.blitz_humanoid.profile import chain,target
from scripts.blitz.projectile import LAYOUT

DURATION=44
RELEASE=16
LIFETIME=60
SPEED=75.0
ELEMENT=5
HITBOX=dict(size=130,angle=20,knockback_scale=0,damage=8,element=ELEMENT,
    knockback_weight=0,shield_damage=0,attack_count=1,can_setoff=1,sfx=28,
    priority=1,can_rehit_item=0,can_rehit_fighter=0,can_hop=0,can_reflect=1,
    can_absorb=1,can_shield=1,unused_0x2F_b6=0,unused_0x2F_b7=0,knockback_base=60)
SLOTS=('ICE_SHOT_GROUND','ICE_SHOT_AIR')
OUTPUTS=('main.bin','character.bin','animations/IDLE.bin',
         'animations/ICE_SHOT_GROUND.bin','animations/ICE_SHOT_AIR.bin',
         'ice_shot.bin','moves_data.asm','main_reqlist.txt','character_reqlist.txt','subzero.blend')


def projectile_bytes():
    """Original opaque ice crystal, native WPAttributes plus internal relocations."""
    data=bytearray(64)
    struct.pack_into('>hhhh',data,0x1C,45,0,-45,65)
    words=[]
    for fields in LAYOUT:
        word,width=0,0
        for name,bits in fields:
            value=HITBOX[name]
            if not 0<=value<1<<bits:raise ValueError('Native ice-shot field overflow: '+name)
            word=(word<<bits)|value;width+=bits
        words.append(word<<(32-width))
    struct.pack_into('>4I',data,0x24,*words)
    colors=((205,245,255,255),(50,145,230,255),(150,225,255,255))
    points=[(-65,0,0),(65,0,0),(0,45,0),(0,-45,0),(0,0,45),(0,0,-45)]
    vertices=len(data)
    for index,point in enumerate(points):data.extend(struct.pack('>hhhHhhBBBB',*point,0,0,0,*colors[index%3]))
    display=len(data)
    commands=[(0xE7000000,0),(0xD7000000,0),(0xD9FDF9FF,5),(0xFCFFFFFF,0xFFFE793C),
              (0x01000000|len(points)<<12|len(points)<<1,0)]
    triangles=[(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)]
    for triangle in triangles:
        a,b,c=triangle;commands.append((0x05000000|(2*a<<16)|(2*b<<8)|2*c,0))
    commands.extend(((0xE7000000,0),(0xD9FFFFFF,0x00020000),(0xDF000000,0)))
    for first,second in commands:data.extend(struct.pack('>II',first,second))
    pointers={0:display,display+4*8+4:vertices};fields=sorted(pointers)
    for index,field in enumerate(fields):
        following=fields[index+1] if index+1<len(fields) else 0x3FFFC
        struct.pack_into('>HH',data,field,following//4,pointers[field]//4)
    if chain(data,0)!=fields or any(target(data,key)!=value for key,value in pointers.items()):
        raise ValueError('Ice projectile internal relocation failed')
    return bytes(data)


def move_data(actions):
    """Runtime timing is generated from the actual exported nonlooping Actions."""
    for slot in SLOTS:
        action=actions[slot];report=action['report'];markers=action['markers']
        if report['loop'] or report['duration_ticks']!=DURATION or report['source_fps']!=60:
            raise ValueError('Ice cast must be the authored44-tick nonlooping60Hz clip')
        release=[frame for name,frame in markers if name=='ICE_RELEASE']
        if release!=[report['source_start']+RELEASE]:raise ValueError('Ice release marker and tuning differ')
    text='''// Generated from saved Sub-Zero ice-shot Actions; do not hand edit.
scope SubZeroIceData {
    constant DURATION(%d)
    constant RELEASE_FRAME(%d)
    constant PROJECTILE_LIFETIME(%d)
    constant ELEMENT(%d)
    constant HAND_STRUCT_OFFSET(0x928)
    constant SPEED_BITS(0x%08X)
}
'''%(DURATION,RELEASE,LIFETIME,ELEMENT,struct.unpack('>I',struct.pack('>f',SPEED))[0])
    return text.encode('ascii')
