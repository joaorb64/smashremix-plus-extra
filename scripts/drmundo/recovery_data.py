"""Original physical cleaver-leading recovery; no League movement claim."""
BASELINE_SCENE='91ef95929c8ad7d56198d82da99f9b396473e592bd6006cd3a06e351059567d9'
BASELINE_PROFILE='a743a99ba425f331d023a68f8772f999a8831365a67667c6cfb36e561ee79ea1'
BASELINE_MODEL='bde6c95f545527b9f45b25ce667a67c55acebc517a03923196a1b0c4a6727d35'
RECOVERY={'USP_GROUND':dict(duration=40,launch=7,on=8,off=18),
    'USP_AIR':dict(duration=40,launch=7,on=8,off=18),
    'FALL_SPECIAL':dict(duration=24,loop=True),'LANDING_SPECIAL':dict(duration=22)}


def markers(slot):
    row=RECOVERY[slot];result={'END':row['duration']}
    for key,label in [('launch','LAUNCH'),('on','HIT_ON'),('off','HIT_OFF')]:
        if key in row:result[label]=row[key]
    if slot=='LANDING_SPECIAL':result['CONTACT']=0
    return result


def move_data(actions,geometry):
    lines=['// Original physical cleaver-leading Smash recovery, not a League ability.','scope DrMundoRecoveryData {']
    for slot,row in RECOVERY.items():
        clip=actions[slot];r=clip['report'];found=dict(clip['markers'])
        if r['duration_ticks']!=row['duration']or r['source_fps']!=60 or r['loop']!=row.get('loop',False):raise ValueError('Owned Mundo recovery timing differs')
        if any(found.get(name)!=r['source_start']+tick for name,tick in markers(slot).items()):raise ValueError('Owned Mundo recovery marker differs')
        lines.extend((f'    {slot.lower()}:','    Moveset.END_HITBOXES()'))
        if 'on'in row:
            lines.append(f"    Moveset.WAIT({row['on']})")
            for index,name,damage in [(0,'cleaver',11),(1,'body',7)]:
                box=geometry[name]
                lines.append('    Moveset.HITBOX(%d,%d,0,%d,%d,%d,%d,1,1,%d,0,0,1,30,0,85,80,%d,2)'%(box['engine_joint'],index,*box['center'],box['radius'],damage,5 if index==0 else 0))
            lines.extend((f"    Moveset.WAIT({row['off']-row['on']})",'    Moveset.END_HITBOXES()'))
        lines.append('    Moveset.END()')
    lines.extend(('    rise_velocity:','    float32 11.0,58.0','    fall_drift:','    float32 0.55','    landing_speed:','    float32 1.0','}',''))
    return '\n'.join(lines).encode('ascii')
