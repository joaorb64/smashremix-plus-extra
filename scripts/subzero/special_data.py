"""Original Smash defaults: classic low Slide and physical rising palm strike."""
BASELINE_SCENE='2e9e60c4bb20c03ad7064a2711aadc063f3db3fd423b8676da43ab657138f7a0'
BASELINE_MODEL='1d65f72cfbb5a0528544bc51eb2f12956f865e7c9d786e75d9bbd4f584dac303'
SPECIALS={
    'SLIDE_GROUND':dict(duration=40,launch=6,on=6,off=18,brake=18,damage=10,angle=30,kbg=80,bkb=35),
    'SLIDE_AIR_WHIFF':dict(duration=20),
    'USP_GROUND':dict(duration=38,launch=6,on=8,off=14,damage=9,angle=80,kbg=90,bkb=25),
    'USP_AIR':dict(duration=38,launch=6,on=8,off=14,damage=9,angle=80,kbg=90,bkb=25),
    'FALL_SPECIAL':dict(duration=24,loop=True),
    'LANDING_SPECIAL':dict(duration=20),
}


def markers(slot):
    row=SPECIALS[slot];result={'END':row['duration']}
    for key,name in [('launch','LAUNCH'),('on','HIT_ON'),('off','HIT_OFF'),('brake','BRAKE')]:
        if key in row:result[name]=row[key]
    if slot=='LANDING_SPECIAL':result['CONTACT']=0
    return result


def move_data(actions,geometry):
    lines=['// Original finite physical Slide/recovery; no source-game timing or ice damage claim.','scope SubZeroSpecialData {']
    for slot,row in SPECIALS.items():
        clip=actions[slot];report=clip['report'];found=dict(clip['markers'])
        if report['duration_ticks']!=row['duration'] or report['source_fps']!=60 or report['loop']!=row.get('loop',False):raise ValueError('SubZero owned special timing differs: '+slot)
        if any(found.get(name)!=report['source_start']+tick for name,tick in markers(slot).items()):raise ValueError('SubZero owned special markers differ: '+slot)
        lines.extend((f'    {slot.lower()}:','    Moveset.END_HITBOXES()'))
        if 'on' in row:
            box=geometry['slide_foot' if slot=='SLIDE_GROUND' else 'rising_hand']
            lines.extend((f"    Moveset.WAIT({row['on']})",
                '    Moveset.HITBOX(%d,0,0,%d,%d,%d,%d,1,1,%d,0,0,1,%d,0,%d,%d,%d,2)'%
                (box['engine_joint'],*box['center'],box['radius'],row['damage'],row['bkb'],row['kbg'],row['angle'],1 if slot=='SLIDE_GROUND' else 0),
                f"    Moveset.WAIT({row['off']-row['on']})",'    Moveset.END_HITBOXES()'))
        lines.append('    Moveset.END()')
    lines.extend(('    slide_speed:','    float32 42.0','    rise_velocity:','    float32 13.0,60.0','    fall_drift:','    float32 0.65','    landing_speed:','    float32 1.0','}',''))
    return '\n'.join(lines).encode('ascii')
