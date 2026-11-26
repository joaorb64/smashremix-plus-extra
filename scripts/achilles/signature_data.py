"""Owned reversible Achilles charge/reflector/anger contract, no donor effects."""
import hashlib

BASELINE_SCENE_SHA256='629f1a29096b9b00ca2e5d126b26b84db2f448164da831c0af0af9648a7da555'
BASELINE_MODEL_SHA256='f315b7b4fec3b67ee05110e230e18991c0a05309b78c4559500cea52da2791c7'
ANGER_THRESHOLDS=(50,100,150)
ANGER_MULTIPLIERS=(1.,1.1,1.2,1.3)
ANGER_COLORS=((224,20,10,0),(224,20,10,38),(224,20,10,76),(224,20,10,115))
WIND_DURATION=12
HOLD_DURATION=12
MAX_CHARGE=60
CHARGE_THRESHOLDS=(30,60)
RELEASE_DURATION=32
SPEAR_ON=6
SPEAR_OFF=10
SHIELD_DURATION=42
REFLECT_ON=6
REFLECT_OFF=26
REACT_DURATION=16
REACT_OFF=8
TIMINGS={
    'SPEAR_WIND_GROUND':(WIND_DURATION,{}),'SPEAR_WIND_AIR':(WIND_DURATION,{}),
    'SPEAR_HOLD_GROUND':(HOLD_DURATION,{}),'SPEAR_HOLD_AIR':(HOLD_DURATION,{}),
    'SPEAR_RELEASE_GROUND':(RELEASE_DURATION,{'HIT_ON':SPEAR_ON,'HIT_OFF':SPEAR_OFF}),
    'SPEAR_RELEASE_AIR':(RELEASE_DURATION,{'HIT_ON':SPEAR_ON,'HIT_OFF':SPEAR_OFF}),
    'SHIELD_GROUND':(SHIELD_DURATION,{'REFLECT_ON':REFLECT_ON,'REFLECT_OFF':REFLECT_OFF}),
    'SHIELD_AIR':(SHIELD_DURATION,{'REFLECT_ON':REFLECT_ON,'REFLECT_OFF':REFLECT_OFF}),
    'SHIELD_REACT_GROUND':(REACT_DURATION,{'REFLECT_ON':0,'REFLECT_OFF':REACT_OFF}),
    'SHIELD_REACT_AIR':(REACT_DURATION,{'REFLECT_ON':0,'REFLECT_OFF':REACT_OFF}),
}
SLOTS=tuple(TIMINGS)


def anger_tier(percent):return sum(percent>=value for value in ANGER_THRESHOLDS)


def artifact_digest(name,data):
    if name.endswith(('.asm','.txt','.json')):data=data.replace(b'\r\n',b'\n')
    return hashlib.sha256(data).hexdigest()


def move_data(clips,geometry):
    for slot,(duration,markers) in TIMINGS.items():
        clip=clips[slot];report=clip['report'];found=dict(clip['markers'])
        if report['duration_ticks']!=duration or report['source_fps']!=60 or report['loop']!=('HOLD' in slot):
            raise ValueError('Owned Achilles Action timing differs: '+slot)
        if any(found.get(name)!=report['source_start']+tick for name,tick in markers.items()):
            raise ValueError('Owned Achilles Action markers differ: '+slot)
    lines=['// Generated actual packed Achilles weapon bounds and saved own Action timing.','scope AchillesMovesData {']
    for name,value in dict(WIND_DURATION=WIND_DURATION,MAX_CHARGE=MAX_CHARGE,RELEASE_DURATION=RELEASE_DURATION,
        SHIELD_DURATION=SHIELD_DURATION,REFLECT_ON=REFLECT_ON,REFLECT_OFF=REFLECT_OFF,
        REACT_DURATION=REACT_DURATION,REACT_OFF=REACT_OFF,
        CHARGE_MIDDLE=CHARGE_THRESHOLDS[0],CHARGE_FULL=CHARGE_THRESHOLDS[1],
        ANGER_FIRST=ANGER_THRESHOLDS[0],ANGER_SECOND=ANGER_THRESHOLDS[1],ANGER_THIRD=ANGER_THRESHOLDS[2]).items():lines.append(f'    constant {name}({value})')
    lines.extend(('    multipliers:','    float32 '+','.join(map(str,ANGER_MULTIPLIERS)),'    anger_colors:',
        '    dw '+','.join('0x'+''.join(f'{v:02X}' for v in color) for color in ANGER_COLORS)))
    lines.extend(('    empty_moveset:; dw 0','    OS.align(4)','    shield_reflector:',
        '    dh 0,Reflect.reflect_type.NONE','    dw 10',
        '    float32 '+','.join(map(str,geometry['shield']['center'])),
        '    float32 '+','.join([str(geometry['shield']['radius'])]*3),
        '    dw 80 // finite native reflector overload threshold; physical vulnerability unchanged'))
    for tier,(tip,shaft) in enumerate(((10,6),(15,9),(20,12))):
        lines.extend((f'    spear_level_{tier}:','    Moveset.END_HITBOXES()',f'    Moveset.WAIT({SPEAR_ON})'))
        for index,box in enumerate(geometry['spear']['hitboxes']):
            damage=tip if index==0 else shaft
            lines.append('    Moveset.HITBOX(16,%d,0,%d,%d,%d,%d,1,1,%d,0,0,1,35,0,75,35,0,2)'%
                (index,*box['center'],box['radius'],damage))
        lines.extend((f'    Moveset.WAIT({SPEAR_OFF-SPEAR_ON})','    Moveset.END_HITBOXES()','    Moveset.END()'))
    lines.extend(('}',''))
    return '\n'.join(lines).encode('ascii')
