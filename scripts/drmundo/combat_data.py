"""Reversible original classic cleaver smashes/aerials/finite landings."""
COMBAT={
    'FSMASH_HIGH':dict(duration=48,windows=((17,22),),damage=18,angle=50,kbg=95,bkb=38,charge=11,contacts=('cleaver',)),
    'FSMASH':dict(duration=48,windows=((17,22),),damage=18,angle=40,kbg=95,bkb=38,charge=11,contacts=('cleaver',)),
    'FSMASH_LOW':dict(duration=48,windows=((17,22),),damage=18,angle=30,kbg=95,bkb=38,charge=11,contacts=('cleaver',)),
    'USMASH':dict(duration=44,windows=((13,19),),damage=16,angle=90,kbg=90,bkb=36,charge=8,contacts=('cleaver',)),
    'DSMASH':dict(duration=54,windows=((15,20),(32,37)),damage=14,angle=35,kbg=85,bkb=32,charge=10,contacts=('cleaver','fist_left')),
    'NAIR':dict(duration=40,windows=((7,14),),damage=10,body_damage=7,angle=50,kbg=80,bkb=25,lag_on=4,lag_off=29,contacts=('cleaver','torso')),
    'FAIR':dict(duration=44,windows=((11,17),),damage=13,angle=45,kbg=90,bkb=30,lag_on=5,lag_off=32,contacts=('cleaver',)),
    'BAIR':dict(duration=44,windows=((10,16),),damage=12,angle=40,kbg=90,bkb=30,lag_on=5,lag_off=32,contacts=('fist_left',)),
    'UAIR':dict(duration=38,windows=((7,13),),damage=11,angle=85,kbg=85,bkb=25,lag_on=4,lag_off=27,contacts=('cleaver',)),
    'DAIR':dict(duration=48,windows=((13,19),),damage=14,angle=270,kbg=80,bkb=25,lag_on=6,lag_off=35,contacts=('cleaver',)),
    'LANDING_NAIR':dict(duration=12,windows=()),'LANDING_FAIR':dict(duration=16,windows=()),
    'LANDING_BAIR':dict(duration=16,windows=()),'LANDING_UAIR':dict(duration=12,windows=()),'LANDING_DAIR':dict(duration=20,windows=()),
}
AERIALS=('NAIR','FAIR','BAIR','UAIR','DAIR')


def markers(slot):
    row=COMBAT[slot];result={'END':row['duration']}
    for i,(on,off)in enumerate(row['windows']):
        suffix=''if i==0 else'_'+str(i+1);result['HIT'+suffix+'_ON']=on;result['HIT'+suffix+'_OFF']=off
    if 'charge'in row:result['CHARGE_READY']=row['charge']
    if 'lag_on'in row:result.update(AUTO_CANCEL_OFF=row['lag_on'],AUTO_CANCEL_ON=row['lag_off'])
    if slot.startswith('LANDING_'):result.update(CONTACT=0,RECOVER=row['duration'])
    return result


def move_data(clips,geometry):
    lines=['// Original physical classic cleaver combat; no heal/armor/passive buff.','scope DrMundoCombatData {']
    for slot,row in COMBAT.items():
        clip=clips[slot];r=clip['report'];found=dict(clip['markers'])
        if r['duration_ticks']!=row['duration']or r['source_fps']!=60 or r['loop']:raise ValueError('Owned combat timing differs: '+slot)
        if any(found.get(n)!=r['source_start']+tick for n,tick in markers(slot).items()):raise ValueError('Owned combat markers differ: '+slot)
        lines.extend((f'    {slot.lower()}:','    Moveset.END_HITBOXES()'));events={}
        if slot in AERIALS:
            lines.append('    dw 0x58000000 //native early autocancel')
            events.setdefault(row['lag_on'],[]).append('    dw 0x58000064 //finite ordinary aerial landing')
            events.setdefault(row['lag_off'],[]).append('    dw 0x58000000 //native late autocancel')
        for window,(on,off)in enumerate(row['windows']):
            contacts=(row['contacts'][window],)if slot=='DSMASH'else row['contacts']
            for index,name in enumerate(contacts):
                box=geometry[name];damage=row.get('body_damage',row['damage'])if name=='torso'else row['damage']
                events.setdefault(on,[]).append('    Moveset.HITBOX(%d,%d,0,%d,%d,%d,%d,1,1,%d,0,0,1,%d,0,%d,%d,%d,2)'%(box['engine_joint'],index,*box['center'],box['radius'],damage,row['bkb'],row['kbg'],row['angle'],5 if name=='cleaver'else 0))
            events.setdefault(off,[]).append('    Moveset.END_HITBOXES()')
        tick=0
        for frame,commands in sorted(events.items()):
            if frame>tick:lines.append(f'    Moveset.WAIT({frame-tick})')
            lines.extend(commands);tick=frame
        lines.append('    Moveset.END()')
    lines.extend(('    charge_frames:','    db 11,8,10,0','}',''));return '\n'.join(lines).encode('ascii')


def bindings():
    rows=[('FSmashHigh','FSMASH_HIGH'),('FSmashMidHigh','FSMASH_HIGH'),('FSmash','FSMASH'),('FSmashMidLow','FSMASH_LOW'),('FSmashLow','FSMASH_LOW'),('USmash','USMASH'),('DSmash','DSMASH')]
    rows.extend(zip(('AttackAirN','AttackAirF','AttackAirB','AttackAirU','AttackAirD'),AERIALS));rows.extend(zip(('LandingAirN','LandingAirF','LandingAirB','LandingAirU','LandingAirD'),('LANDING_'+s for s in AERIALS)))
    lines=['// Original physical classic cleaver smashes/aerials/finite landings.','include "./combat_data.asm"']
    for action,slot in rows:lines.append(f'Character.edit_action_parameters(DRMUNDO,Action.{action},File.DRMUNDO_ANIM_{slot},DrMundoCombatData.{slot.lower()},0x1)')
    lines.append('ChargeSmashAttacks.set_charged_smash_attacks(Character.id.DRMUNDO,DrMundoCombatData.charge_frames)')
    return ('\n'.join(lines)+'\n').encode('ascii')
