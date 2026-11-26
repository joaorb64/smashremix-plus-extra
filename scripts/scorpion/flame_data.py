"""Source-backed finite flame puff, native WPAttributes and real display lists."""
import math

EMISSIONS=(12,18,24)
LIFETIME=12
SPEED=24.
LAYOUT=(
    (('size',16),('angle',10)),
    (('knockback_scale',10),('damage',8),('element',4),('knockback_weight',10)),
    (('shield_damage',8),('attack_count',2),('can_setoff',1),('sfx',10),('priority',3),
     ('can_rehit_item',1),('can_rehit_fighter',1),('can_hop',1),('can_reflect',1),('can_absorb',1),('can_shield',1),('unused_0x2F_b6',1)),
    (('unused_0x2F_b7',1),('knockback_base',10)))


def contract(meshes):
    if set(meshes)!={'outer','core'}:raise ValueError('Actual saved outer/core flame surfaces required')
    points=[v for part in meshes.values() for v in part['vertices']]
    maximum=max(math.sqrt(sum(c*c for c in v)) for v in points);radius=math.ceil(maximum)+2
    fields=dict(size=2*radius,angle=35,knockback_scale=30,damage=3,element=1,knockback_weight=0,shield_damage=0,
        attack_count=1,can_setoff=1,sfx=28,priority=1,can_rehit_item=0,can_rehit_fighter=0,can_hop=0,can_reflect=1,can_absorb=1,can_shield=1,
        unused_0x2F_b6=0,unused_0x2F_b7=0,knockback_base=20)
    return dict(radius=radius,maximum_vertex_radius=maximum,coverage_margin=radius-maximum,attribute_fields=fields,
        emission_frames=list(EMISSIONS),lifetime=LIFETIME,speed_native_world=SPEED,
        source_faces=sum(len(p['faces']) for p in meshes.values()),source_vertices=len(points),actor_default_baked_once=True)


def attribute_words(fields):
    words=[]
    for row in LAYOUT:
        word=0;width=0
        for name,bits in row:
            value=fields[name]
            if type(value) is not int or not 0<=value<1<<bits:raise ValueError('Native flame field overflow: '+name)
            word=(word<<bits)|value;width+=bits
        words.append(word<<(32-width))
    return words


def build(meshes):
    info=contract(meshes);radius=info['radius'];words=attribute_words(info['attribute_fields'])
    lines=['// Generated ONLY from saved ScorpionFlameSource meshes.','// Default actor size is baked once; native WP nodes start at unit scale.',
        'scope ScorpionFlameData {','    OS.align(16)','    file_ptr:; dw attributes','    attributes:',
        '    dw nodes,0,0,0','    dh 0,0,0,0,0,0',f'    dh {radius},0,{-radius},{radius}',
        '    dw '+','.join(f'0x{v:08X}' for v in words),'    dw 0,0,0','    OS.align(16)','    nodes:',
        '    dw 0,outer_display','    float32 0,0,0, 0,0,0, 1,1,1',
        '    dw 1,core_display','    float32 0,0,0, 0,0,0, 1,1,1',
        '    dw 18,0','    float32 0,0,0, 0,0,0, 1,1,1']
    for name in ('outer','core'):
        record=meshes[name];vertices=record['vertices'];faces=record['faces'];color=record['color']
        if not 3<=len(vertices)<=30 or len(color)!=4 or any(type(c) is not int or not 0<=c<256 for c in color):raise ValueError('Invalid actual flame vertex/color cache')
        lines+=['    OS.align(16)',f'    {name}_vertices:']
        for v in vertices:
            if len(v)!=3 or any(type(c) is not int or not -32768<=c<=32767 for c in v):raise ValueError('Flame coordinate outside native signed range')
            lines+=['    dh '+','.join(map(str,(*v,0,0,0))),'    db '+','.join(map(str,color))]
        lines +=[f'    {name}_display:','    dw 0xE7000000,0','    dw 0xD7000000,0','    dw 0xD9FDF9FF,0x00000005',
            '    dw 0xFCFFFFFF,0xFFFE793C',f'    dw 0x{0x01000000|len(vertices)<<12|len(vertices)*2:08X},{name}_vertices']
        for face in faces:
            if len(face)!=3 or any(type(v) is not int or not 0<=v<len(vertices) for v in face):raise ValueError('Invalid saved flame triangle')
            a,b,c=face;lines.append(f'    dw 0x{0x05000000|(a*2)<<16|(b*2)<<8|c*2:08X},0')
        lines+=['    dw 0xD9FFFFFF,0x00020400','    dw 0xDF000000,0']
    return ('\n'.join([*lines,'}',''])+'\n').encode(),info
