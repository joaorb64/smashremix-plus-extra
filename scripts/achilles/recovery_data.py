"""Finite physical recovery and ordinary native forward/back throw defaults."""
RECOVERY={
    'USP_GROUND':dict(duration=38,launch=6,on=8,off=14),
    'USP_AIR':dict(duration=38,launch=6,on=8,off=14),
    'FALL_SPECIAL':dict(duration=24,loop=True),
    'LANDING_SPECIAL':dict(duration=24),
    'GRAB':dict(duration=22,on=6,off=10),
    'GRAB_PULL':dict(duration=12),
    'GRAB_WAIT':dict(duration=24,loop=True),
    'THROW_F':dict(duration=34,release=16,damage=8,angle=45,kbg=85,bkb=45,direction=1),
    'THROW_B':dict(duration=36,release=18,damage=9,angle=45,kbg=90,bkb=45,direction=2),
}
GRABS=('GRAB','GRAB_PULL','GRAB_WAIT','THROW_F','THROW_B')


def markers(slot):
    row=RECOVERY[slot];result={'END':row['duration']}
    for key,name in [('launch','LAUNCH'),('on','HIT_ON' if slot.startswith('USP_') else 'SEARCH_ON'),
                     ('off','HIT_OFF' if slot.startswith('USP_') else 'SEARCH_OFF'),('release','RELEASE')]:
        if key in row:result[name]=row[key]
    if slot=='LANDING_SPECIAL':result['CONTACT']=0
    return result


def move_data(clips,geometry):
    lines=['// Own physical rising spear and native common catch/throw events.','scope AchillesRecoveryData {','    empty:','    Moveset.END()']
    for slot,row in RECOVERY.items():
        report=clips[slot]['report'];found=dict(clips[slot]['markers'])
        if report['duration_ticks']!=row['duration'] or report['source_fps']!=60 or report['loop']!=row.get('loop',False):raise ValueError('Owned recovery timing differs: '+slot)
        if any(found.get(name)!=report['source_start']+tick for name,tick in markers(slot).items()):raise ValueError('Owned recovery marker differs: '+slot)
        lines.extend((f'    {slot.lower()}:','    Moveset.END_HITBOXES()'))
        if slot.startswith('USP_'):
            lines.append(f"    Moveset.WAIT({row['on']})")
            for index,box in enumerate(geometry['spear']['hitboxes']):
                lines.append('    Moveset.HITBOX(16,%d,0,%d,%d,%d,%d,1,1,%d,0,0,1,25,0,85,%d,5,2)'%
                    (index,*box['center'],box['radius'],10 if index==0 else 6,80 if index==0 else 75))
            lines.extend((f"    Moveset.WAIT({row['off']-row['on']})",'    Moveset.END_HITBOXES()'))
        elif slot=='GRAB':
            box=geometry['grab'];lines.extend(('    Moveset.THROW_DATA(abort_descriptor)',f"    Moveset.WAIT({row['on']})",
                '    Moveset.HITBOX(10,0,0,%d,%d,%d,%d,1,1,0,0,0,0,0,0,100,281,0,1)'%(*box['center'],box['radius']),
                f"    Moveset.WAIT({row['off']-row['on']})",'    Moveset.END_HITBOXES()'))
        elif slot.startswith('THROW_'):
            lines.extend((f'    Moveset.THROW_DATA(throw_{slot[-1].lower()}_descriptor)',
                f"    Moveset.WAIT({row['release']})",f"    dw 0x5C00000{row['direction']} // native motion flag2: one actual release"))
        elif slot in ('GRAB_PULL','GRAB_WAIT'):lines.append('    Moveset.THROW_DATA(abort_descriptor)')
        lines.append('    Moveset.END()')
    lines.extend(('    abort_descriptor:','    dw -1,0,361,0,0,20,0','    dw -1,0,361,0,0,20,0'))
    for slot in ('THROW_F','THROW_B'):
        row=RECOVERY[slot];lines.extend((f'    throw_{slot[-1].lower()}_descriptor:',
            '    dw 0x34,%d,%d,%d,0,%d,0'%(row['damage'],row['angle'],row['kbg'],row['bkb']),
            '    dw -1,0,361,0,0,20,0 // native interrupted-capture release: no damage'))
    return ('\n'.join(lines)+'\n}\n').encode('ascii')
