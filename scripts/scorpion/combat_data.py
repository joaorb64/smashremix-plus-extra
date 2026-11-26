"""Original reversible Smash power strikes/flying attacks; no MK4 motion rip."""
COMBAT={
    'FSMASH':dict(duration=44,windows=((14,18),),limbs=('foot.R',),damage=14,angle=40,bkb=30,kbg=95,charge=10),
    'USMASH':dict(duration=42,windows=((12,17),),limbs=('hand.R',),damage=14,angle=90,bkb=30,kbg=95,charge=8),
    'DSMASH':dict(duration=48,windows=((12,16),(24,28)),limbs=('foot.R','foot.L'),damage=11,angle=45,phase_angles=(45,135),
        sequential_phase_policy='Separate END_HITBOXES windows, same hit group0; one hit per phase, possible second hit after reset',bkb=25,kbg=90,charge=8),
    'NAIR':dict(duration=36,windows=((6,12),),limbs=('foot.R','foot.L'),damage=7,angle=50,bkb=20,kbg=80,lag_on=3,lag_off=24),
    'FAIR':dict(duration=40,windows=((8,14),),limbs=('foot.R',),damage=10,angle=40,bkb=24,kbg=90,lag_on=4,lag_off=28),
    'BAIR':dict(duration=40,windows=((7,13),),limbs=('foot.L',),damage=11,angle=35,bkb=25,kbg=90,lag_on=4,lag_off=28),
    'UAIR':dict(duration=34,windows=((6,12),),limbs=('hand.R',),damage=8,angle=85,bkb=22,kbg=85,lag_on=3,lag_off=23),
    'DAIR':dict(duration=44,windows=((10,17),),limbs=('foot.R',),damage=11,angle=270,bkb=20,kbg=75,lag_on=6,lag_off=32),
    'LANDING_NAIR':dict(duration=12,windows=(),limbs=()),'LANDING_FAIR':dict(duration=14,windows=(),limbs=()),
    'LANDING_BAIR':dict(duration=14,windows=(),limbs=()),'LANDING_UAIR':dict(duration=12,windows=(),limbs=()),'LANDING_DAIR':dict(duration=18,windows=(),limbs=()),
}
AERIALS=('NAIR','FAIR','BAIR','UAIR','DAIR')


def markers(slot):
    row=COMBAT[slot];result={}
    for i,(on,off) in enumerate(row['windows']):
        suffix='' if i==0 else '_'+str(i+1);result['HIT'+suffix+'_ON']=on;result['HIT'+suffix+'_OFF']=off
    if 'charge'in row:result['CHARGE_READY']=row['charge']
    if 'lag_on'in row:result['AUTO_CANCEL_OFF']=row['lag_on'];result['AUTO_CANCEL_ON']=row['lag_off']
    if slot.startswith('LANDING_'):result.update(CONTACT=0,RECOVER=row['duration'])
    return result
