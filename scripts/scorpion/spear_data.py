"""Owned first-pass spear tuning and generated native event/weapon data."""
import struct

RELEASE=12
RETRACT=28
DURATION=56
OUTBOUND_TICKS=16
PULL_TICKS=18
RETURN_TICKS=12
OUTBOUND_SPEED=100.0
PULL_SPEED=95.0
RETURN_SPEED=180.0
STOP_DISTANCE=200.0


def attribute_words():
    # Native US WPAttributes bitfield layout, independently documented by the
    # matching US decomp. Diameter -> radius in wpManagerMakeWeapon.
    # Fixed-weight knockback still multiplies by knockback_scale before the
    # native engine adds the base. Scale0/base0 suppresses damage status and
    # hitstun, so the attributed pull guard can never acquire its hurt victim.
    # Unit scale activates the existing weight80 without changing its tuning.
    fields=[[(240,16),(180,10)],[(100,10),(5,8),(0,4),(80,10)],
        [(0,8),(1,2),(1,1),(28,10),(1,3),(0,1),(0,1),(0,1),(1,1),(1,1),(1,1),(0,1)],
        [(0,1),(0,10)]]
    words=[]
    for row in fields:
        value=0;width=0
        for number,bits in row:
            if not 0<=number<1<<bits:raise ValueError('Weapon field exceeds bit width')
            value=(value<<bits)|number;width+=bits
        words.append(value<<(32-width))
    return words


def build_events(profile,animation_reports):
    expected={'SPEAR_RELEASE':RELEASE,'SPEAR_RETRACT':RETRACT,'RECOVER_END':DURATION}
    for report in animation_reports.values():
        if report['duration_ticks']!=DURATION or report['markers']!=expected:
            raise ValueError('Spear animation and runtime events must remain synchronized')
    hand=next(j['engine_id'] for j in profile['joints'] if j['name']=='hand.R')
    lines=['// Generated from the saved spear Actions; do not hand edit.', 'scope ScorpionMovesData {']
    for key,value in dict(RELEASE=RELEASE,RETRACT=RETRACT,DURATION=DURATION,OUTBOUND_TICKS=OUTBOUND_TICKS,
        PULL_TICKS=PULL_TICKS,RETURN_TICKS=RETURN_TICKS,HAND_STRUCT_OFFSET=0x8e8+hand*4).items():
        lines.append(f'    constant {key}({value})')
    for key,value in dict(outbound_speed=OUTBOUND_SPEED,pull_speed=PULL_SPEED,return_speed=RETURN_SPEED,
        stop_distance=STOP_DISTANCE).items():lines.append(f'    {key}:; float32 {value}')
    lines.extend(('    empty_moveset:; dw 0','}',''))
    return '\n'.join(lines).encode('ascii')


def build_projectile(meshes):
    # Absolute assembly pointers belong to package-owned resident data. They
    # are not ROM offsets or unrelocated imported resource addresses.
    lines=['// Generated from editable ScorpionProjectileSource meshes.',
        'scope ScorpionProjectileData {','    OS.align(16)','    file_ptr:; dw attributes',
        '    attributes:','    dw nodes, 0, 0, 0','    dh 0,0,0,0,0,0','    dh 80,0,-80,80',
        '    dw '+', '.join(f'0x{word:08X}' for word in attribute_words()),'    dw 0,0,0',
        '    OS.align(16)','    nodes:',
        '    dw 0, head_display','    float32 0,0,0, 0,0,0, 1,1,1',
        '    dw 1, rope_display','    float32 0,0,0, 0,0,0, 1,1,1',
        '    dw 18,0','    float32 0,0,0, 0,0,0, 1,1,1']
    for name in ('head','rope'):
        record=meshes[name];vertices=record['vertices'];faces=record['faces'];color=record['color']
        if not 3<=len(vertices)<=30:raise ValueError('Spear source must fit one native vertex cache')
        for xyz in vertices:
            if any(type(v) is not int or not -32768<=v<=32767 for v in xyz):raise ValueError('Spear vertex outside native coordinates')
        lines+=['    OS.align(16)',f'    {name}_vertices:']
        for xyz in vertices:
            lines+=['    dh '+','.join(map(str,(*xyz,0,0,0))), '    db '+','.join(map(str,color))]
        lines +=[f'    {name}_display:','    dw 0xE7000000,0','    dw 0xD7000000,0',
            '    dw 0xD9FDFFFF,0x00000005','    dw 0xFCFFFFFF,0xFFFE793C',
            f'    dw 0x{0x01000000|len(vertices)<<12|len(vertices)*2:08X}, {name}_vertices']
        for face in faces:
            if len(face)!=3 or any(not 0<=v<len(vertices) for v in face):raise ValueError('Invalid spear triangle')
            a,b,c=face;word=0x05000000|(a*2)<<16|(b*2)<<8|c*2
            lines.append(f'    dw 0x{word:08X},0')
        lines+=['    dw 0xDF000000,0']
    return '\n'.join([*lines,'}','']).encode('ascii')
