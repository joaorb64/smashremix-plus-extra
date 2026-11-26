"""Owned spear normals: spacing/tipper emphasis, no exact Melee clone claim."""
ATTACKS={
    'JAB_1':dict(duration=18,on=4,off=7,tip=4,shaft=2,angle=70,kbg=50,bkb=18,combo=12),
    'JAB_2':dict(duration=26,on=6,off=10,tip=6,shaft=3,angle=40,kbg=80,bkb=30),
    'FTILT_HIGH':dict(duration=28,on=7,off=11,tip=9,shaft=5,angle=50,kbg=90,bkb=28),
    'FTILT':dict(duration=28,on=7,off=11,tip=9,shaft=5,angle=40,kbg=90,bkb=28),
    'FTILT_LOW':dict(duration=28,on=7,off=11,tip=9,shaft=5,angle=30,kbg=90,bkb=28),
    'UTILT':dict(duration=32,on=8,off=14,tip=8,shaft=5,angle=95,kbg=90,bkb=28),
    'DTILT':dict(duration=26,on=6,off=10,tip=7,shaft=4,angle=75,kbg=75,bkb=22),
}


def markers(slot):
    row=ATTACKS[slot];result=dict(HIT_ON=row['on'],HIT_OFF=row['off'])
    if 'combo' in row:result['COMBO_ON']=row['combo']
    return result


def move_data(clips,geometry):
    lines=['// Own spear jab/tilt group, original physical source prop and stronger tip.','scope AchillesAttacksData {']
    for slot,row in ATTACKS.items():
        clip=clips[slot];report=clip['report'];found=dict(clip['markers'])
        if report['duration_ticks']!=row['duration'] or report['source_fps']!=60 or report['loop']:raise ValueError('Own attack timing differs: '+slot)
        if any(found.get(name)!=report['source_start']+tick for name,tick in markers(slot).items()):raise ValueError('Own attack markers differ: '+slot)
        lines.extend((f'    {slot.lower()}:','    Moveset.END_HITBOXES()'))
        if slot.startswith('JAB'):lines.append('    dw 0x58000000 // native motion flag1; finite two-jab chain')
        lines.append(f"    Moveset.WAIT({row['on']})")
        for index,box in enumerate(geometry['spear']['hitboxes']):
            damage=row['tip'] if index==0 else row['shaft']
            lines.append('    Moveset.HITBOX(16,%d,0,%d,%d,%d,%d,1,1,%d,0,0,1,%d,0,%d,%d,5,1)'%
                (index,*box['center'],box['radius'],damage,row['bkb'],row['kbg'],row['angle']))
        lines.extend((f"    Moveset.WAIT({row['off']-row['on']})",'    Moveset.END_HITBOXES()'))
        if 'combo' in row:
            lines.extend((f"    Moveset.WAIT({row['combo']-row['off']})",'    dw 0x58000001 // native jab1->jab2 enabled after exact rest endpoint'))
        lines.append('    Moveset.END()')
    lines.extend(('}',''));return '\n'.join(lines).encode('ascii')
