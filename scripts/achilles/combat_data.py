"""Owned reversible spear smashes/aerials with finite native landing windows."""
COMBAT={
    'FSMASH_HIGH':dict(duration=44,windows=((14,18),),tip=16,shaft=10,angle=45,kbg=95,bkb=32,charge=10),
    'FSMASH':dict(duration=44,windows=((14,18),),tip=16,shaft=10,angle=40,kbg=95,bkb=32,charge=10),
    'FSMASH_LOW':dict(duration=44,windows=((14,18),),tip=16,shaft=10,angle=30,kbg=95,bkb=32,charge=10),
    'USMASH':dict(duration=42,windows=((12,17),),tip=14,shaft=9,angle=90,kbg=95,bkb=32,charge=8),
    'DSMASH':dict(duration=48,windows=((14,18),(28,32)),tip=12,shaft=8,angle=35,kbg=90,bkb=25,charge=10),
    'NAIR':dict(duration=36,windows=((6,12),),tip=9,shaft=6,angle=50,kbg=85,bkb=20,lag_on=4,lag_off=24),
    'FAIR':dict(duration=40,windows=((8,14),),tip=11,shaft=7,angle=40,kbg=90,bkb=24,lag_on=4,lag_off=28),
    'BAIR':dict(duration=42,windows=((9,15),),tip=12,shaft=8,angle=35,kbg=95,bkb=25,lag_on=4,lag_off=30),
    'UAIR':dict(duration=36,windows=((6,12),),tip=9,shaft=6,angle=85,kbg=90,bkb=22,lag_on=3,lag_off=25),
    'DAIR':dict(duration=46,windows=((10,17),),tip=12,shaft=8,angle=270,shaft_angle=70,kbg=75,bkb=20,lag_on=6,lag_off=34),
    'LANDING_NAIR':dict(duration=12,windows=()),'LANDING_FAIR':dict(duration=14,windows=()),
    'LANDING_BAIR':dict(duration=16,windows=()),'LANDING_UAIR':dict(duration=12,windows=()),
    'LANDING_DAIR':dict(duration=18,windows=()),
}
AERIALS=('NAIR','FAIR','BAIR','UAIR','DAIR')


def markers(slot):
    row=COMBAT[slot];result={}
    for index,(on,off) in enumerate(row['windows']):
        suffix='' if index==0 else '_'+str(index+1)
        result['HIT'+suffix+'_ON']=on;result['HIT'+suffix+'_OFF']=off
    if 'charge' in row:result['CHARGE_READY']=row['charge']
    if 'lag_on' in row:result['AUTO_CANCEL_OFF']=row['lag_on'];result['AUTO_CANCEL_ON']=row['lag_off']
    if slot.startswith('LANDING_'):result.update(CONTACT=0,RECOVER=row['duration'])
    return result


def move_data(clips,geometry):
    lines=['// Own physical spear smashes/aerials; actual native landing/autocancel flags.','scope AchillesCombatData {']
    for slot,row in COMBAT.items():
        clip=clips[slot];report=clip['report'];found=dict(clip['markers'])
        if report['duration_ticks']!=row['duration'] or report['source_fps']!=60 or report['loop']:raise ValueError('Owned combat timing differs: '+slot)
        if any(found.get(name)!=report['source_start']+tick for name,tick in markers(slot).items()):raise ValueError('Owned combat marker differs: '+slot)
        lines.extend((f'    {slot.lower()}:','    Moveset.END_HITBOXES()'));events={}
        if slot in AERIALS:
            lines.append('    dw 0x58000000 // native motion flag1 starts in autocancel')
            events.setdefault(row['lag_on'],[]).append('    dw 0x58000064 //100: ordinary native landing, own finite animation')
            events.setdefault(row['lag_off'],[]).append('    dw 0x58000000 // late native autocancel')
        for on,off in row['windows']:
            for index,box in enumerate(geometry['spear']['hitboxes']):
                damage=row['tip'] if index==0 else row['shaft'];angle=row['angle'] if index==0 else row.get('shaft_angle',row['angle'])
                events.setdefault(on,[]).append('    Moveset.HITBOX(16,%d,0,%d,%d,%d,%d,1,1,%d,0,0,1,%d,0,%d,%d,5,2)'%
                    (index,*box['center'],box['radius'],damage,row['bkb'],row['kbg'],angle))
            events.setdefault(off,[]).append('    Moveset.END_HITBOXES()')
        tick=0
        for frame,commands in sorted(events.items()):
            if frame>tick:lines.append(f'    Moveset.WAIT({frame-tick})')
            lines.extend(commands);tick=frame
        lines.append('    Moveset.END()')
    lines.extend(('}',''));return '\n'.join(lines).encode('ascii')
