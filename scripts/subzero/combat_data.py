"""Reversible original physical smashes/aerials/landings; no extra freeze."""
COMBAT={
    'FSMASH_HIGH':dict(duration=42,windows=((13,18),),damage=16,angle=50,kbg=95,bkb=35,charge=9,limbs=('hand.L','hand.R')),
    'FSMASH':dict(duration=42,windows=((13,18),),damage=16,angle=40,kbg=95,bkb=35,charge=9,limbs=('hand.L','hand.R')),
    'FSMASH_LOW':dict(duration=42,windows=((13,18),),damage=16,angle=30,kbg=95,bkb=35,charge=9,limbs=('hand.L','hand.R')),
    'USMASH':dict(duration=40,windows=((10,16),),damage=13,angle=90,kbg=90,bkb=32,charge=7,limbs=('hand.L','hand.R')),
    'DSMASH':dict(duration=48,windows=((12,17),(24,29)),damage=12,angle=35,kbg=85,bkb=25,charge=8,limbs=('foot.R','foot.L')),
    'NAIR':dict(duration=34,windows=((5,11),),damage=9,angle=50,kbg=80,bkb=20,lag_on=3,lag_off=23,limbs=('foot.R',)),
    'FAIR':dict(duration=38,windows=((8,14),),damage=11,angle=40,kbg=85,bkb=25,lag_on=4,lag_off=27,limbs=('foot.R',)),
    'BAIR':dict(duration=38,windows=((7,13),),damage=12,angle=35,kbg=90,bkb=25,lag_on=4,lag_off=27,limbs=('foot.L',)),
    'UAIR':dict(duration=32,windows=((5,11),),damage=10,angle=80,kbg=85,bkb=25,lag_on=3,lag_off=23,limbs=('foot.R',)),
    'DAIR':dict(duration=44,windows=((10,17),),damage=12,angle=270,kbg=75,bkb=20,lag_on=5,lag_off=32,limbs=('foot.R',)),
    'LANDING_NAIR':dict(duration=12,windows=()),'LANDING_FAIR':dict(duration=14,windows=()),
    'LANDING_BAIR':dict(duration=15,windows=()),'LANDING_UAIR':dict(duration=12,windows=()),'LANDING_DAIR':dict(duration=18,windows=()),
}
AERIALS=('NAIR','FAIR','BAIR','UAIR','DAIR')


def markers(slot):
    row=COMBAT[slot];result={'END':row['duration']}
    for index,(on,off)in enumerate(row['windows']):
        suffix=''if index==0 else'_'+str(index+1);result['HIT'+suffix+'_ON']=on;result['HIT'+suffix+'_OFF']=off
    if 'charge'in row:result['CHARGE_READY']=row['charge']
    if 'lag_on'in row:result.update(AUTO_CANCEL_OFF=row['lag_on'],AUTO_CANCEL_ON=row['lag_off'])
    if slot.startswith('LANDING_'):result.update(CONTACT=0,RECOVER=row['duration'])
    return result


def move_data(clips,geometry):
    lines=['// Original physical combat; native charge/autocancel, no new ice/freezing.','scope SubZeroCombatData {']
    for slot,row in COMBAT.items():
        clip=clips[slot];r=clip['report'];found=dict(clip['markers'])
        if r['duration_ticks']!=row['duration']or r['source_fps']!=60 or r['loop']:raise ValueError('Own combat timing differs: '+slot)
        if any(found.get(n)!=r['source_start']+t for n,t in markers(slot).items()):raise ValueError('Own combat marker differs: '+slot)
        lines.extend((f'    {slot.lower()}:','    Moveset.END_HITBOXES()'));events={}
        if slot in AERIALS:
            lines.append('    dw 0x58000000 // native early autocancel')
            events.setdefault(row['lag_on'],[]).append('    dw 0x58000064 // native finite ordinary landing')
            events.setdefault(row['lag_off'],[]).append('    dw 0x58000000 // native late autocancel')
        for window,(on,off)in enumerate(row['windows']):
            limbs=(row['limbs'][window],)if slot=='DSMASH'else row['limbs']
            for index,limb in enumerate(limbs):
                box=geometry[limb];events.setdefault(on,[]).append('    Moveset.HITBOX(%d,%d,0,%d,%d,%d,%d,1,1,%d,0,0,1,%d,0,%d,%d,%d,2)'%(box['engine_joint'],index,*box['center'],box['radius'],row['damage'],row['bkb'],row['kbg'],row['angle'],0 if limb.startswith('hand')else 1))
            events.setdefault(off,[]).append('    Moveset.END_HITBOXES()')
        tick=0
        for frame,commands in sorted(events.items()):
            if frame>tick:lines.append(f'    Moveset.WAIT({frame-tick})')
            lines.extend(commands);tick=frame
        lines.append('    Moveset.END()')
    lines.extend(('    charge_frames:','    db 9,7,8,0','}',''));return '\n'.join(lines).encode('ascii')


def bindings():
    rows=[('FSmashHigh','FSMASH_HIGH'),('FSmashMidHigh','FSMASH_HIGH'),('FSmash','FSMASH'),('FSmashMidLow','FSMASH_LOW'),('FSmashLow','FSMASH_LOW'),('USmash','USMASH'),('DSmash','DSMASH')]
    rows.extend(zip(('AttackAirN','AttackAirF','AttackAirB','AttackAirU','AttackAirD'),AERIALS))
    rows.extend(zip(('LandingAirN','LandingAirF','LandingAirB','LandingAirU','LandingAirD'),('LANDING_'+s for s in AERIALS)))
    lines=['// Generated own physical smashes/aerials/finite landings; common callbacks.','include "./combat_data.asm"']
    for action,slot in rows:lines.append(f'Character.edit_action_parameters(SUBZERO,Action.{action},File.SUBZERO_ANIM_{slot},SubZeroCombatData.{slot.lower()},0x1)')
    lines.append('ChargeSmashAttacks.set_charged_smash_attacks(Character.id.SUBZERO,SubZeroCombatData.charge_frames)')
    return ('\n'.join(lines)+'\n').encode('ascii')
