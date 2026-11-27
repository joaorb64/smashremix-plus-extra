"""Unbound future physical catch/F+B toss defaults; no current integration.

Common A8 hold retains terminal Pull (sentinel0x3FE). Its genuine29 basis and
right16 attachment ABI require captured proof before any source/runtime install.
"""
GRABS={
    'GRAB':dict(duration=24,on=7,off=11),
    'GRAB_PULL':dict(duration=14),
    'THROW_F':dict(duration=36,release=16,damage=8,angle=45,kbg=85,bkb=45,direction=1),
    'THROW_B':dict(duration=40,release=18,damage=9,angle=45,kbg=90,bkb=45,direction=2),
}
ACTIONS={0xA6:'GRAB',0xA7:'GRAB_PULL',0xA9:'THROW_F',0xAA:'THROW_B'}
HELD_ACTION=0xA8


def markers(slot):
    row=GRABS[slot];result={'END':row['duration']}
    if slot=='GRAB':result.update(SEARCH_ON=row['on'],SEARCH_OFF=row['off'])
    elif slot=='GRAB_PULL':result['HELD_TERMINAL_POSE']=row['duration']
    else:result['RELEASE']=row['release']
    return result


def move_data(clips,geometry):
    """Finite native search/throw descriptors; future verified callback required."""
    box=geometry['hand.R']
    if box['engine_joint']!=16 or box['actual_native_faces']!=54 or geometry['maximum_contact_outside_native']>0:raise ValueError('Actual selected right16 full-fist coverage required')
    lines=['// Unbound original physical catch/F+B toss events; real native capture required.','scope SubZeroGrabsData {']
    for slot,row in GRABS.items():
        clip=clips[slot];report=clip['report'];found=dict(clip['markers'])
        if report['duration_ticks']!=row['duration']or report['source_fps']!=60 or report['loop']:raise ValueError('Own catch/toss timing differs: '+slot)
        if any(found.get(n)!=report['source_start']+t for n,t in markers(slot).items()):raise ValueError('Own catch/toss marker differs: '+slot)
        lines.extend((f'    {slot.lower()}:','    Moveset.END_HITBOXES()'))
        if slot=='GRAB':
            lines.extend(('    Moveset.THROW_DATA(abort_descriptor)',f"    Moveset.WAIT({row['on']})",
                '    Moveset.HITBOX(16,0,0,%d,%d,%d,%d,1,1,0,0,0,0,0,0,100,281,0,1)'%(*box['center'],box['radius']),
                f"    Moveset.WAIT({row['off']-row['on']})",'    Moveset.END_HITBOXES()'))
        elif slot=='GRAB_PULL':lines.append('    Moveset.THROW_DATA(abort_descriptor)')
        else:lines.extend((f'    Moveset.THROW_DATA(throw_{slot[-1].lower()}_descriptor)',f"    Moveset.WAIT({row['release']})",f"    dw 0x5C00000{row['direction']} // native release latch; no actor-facing flag1"))
        lines.append('    Moveset.END()')
    lines.extend(('    abort_descriptor:','    dw -1,0,361,0,0,20,0','    dw -1,0,361,0,0,20,0'))
    for slot in ('THROW_F','THROW_B'):
        row=GRABS[slot];lines.extend((f'    throw_{slot[-1].lower()}_descriptor:',"    dw 0x34,%d,%d,%d,0,%d,0"%(row['damage'],row['angle'],row['kbg'],row['bkb']),'    dw -1,0,361,0,0,20,0 // interrupted native release: no damage'))
    return ('\n'.join((*lines,'}',''))).encode('ascii')
