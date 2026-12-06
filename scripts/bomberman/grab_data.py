"""Uninstalled Hero catch/hold/toss study; native common grab ABI, own tuning."""
TAKES={
    'GRAB_NATIVE_V1':dict(action='BOMBERMAN_GRAB_NATIVE_V1',duration=28,loop=False,on=8,off=11),
    'GRAB_PULL_NATIVE_V1':dict(action='BOMBERMAN_GRAB_PULL_NATIVE_V1',duration=12,loop=False),
    'GRAB_WAIT_REFERENCE_V1':dict(action='BOMBERMAN_GRAB_WAIT_REFERENCE_V1',duration=24,loop=True,descriptorless_reference=True),
    'THROW_F_NATIVE_V1':dict(action='BOMBERMAN_THROW_F_NATIVE_V1',duration=36,loop=False,release=14,damage=7,angle=45,kbg=80,bkb=35,direction=1),
    'THROW_B_NATIVE_V1':dict(action='BOMBERMAN_THROW_B_NATIVE_V1',duration=40,loop=False,release=17,damage=8,angle=45,kbg=85,bkb=35,direction=2),
}
FLAGS=0x10000001
HEAVY_SOURCE=24
HEAVY_GAME=28
HAND_SOURCE=12
HAND_GAME=16
BOUND_ACTIONS={'GRAB_NATIVE_V1':0xA6,'GRAB_PULL_NATIVE_V1':0xA7,'THROW_F_NATIVE_V1':0xA9,'THROW_B_NATIVE_V1':0xAA}
JOINS=[(('IDLE',0),('GRAB_NATIVE_V1',0)),(('GRAB_NATIVE_V1',8),('GRAB_PULL_NATIVE_V1',0)),
       (('GRAB_NATIVE_V1',11),('GRAB_PULL_NATIVE_V1',0)),(('GRAB_PULL_NATIVE_V1',12),('GRAB_WAIT_REFERENCE_V1',0)),
       (('GRAB_WAIT_REFERENCE_V1',0),('GRAB_WAIT_REFERENCE_V1',24)),(('GRAB_WAIT_REFERENCE_V1',0),('THROW_F_NATIVE_V1',0)),
       (('GRAB_WAIT_REFERENCE_V1',0),('THROW_B_NATIVE_V1',0)),(('THROW_F_NATIVE_V1',36),('IDLE',0)),(('THROW_B_NATIVE_V1',40),('IDLE',0))]
def markers(slot):
    r=TAKES[slot];out={'END':r['duration']}
    for k,n in [('on','SEARCH_ON'),('off','SEARCH_OFF'),('release','RELEASE')]:
        if k in r:out[n]=r[k]
    if slot=='GRAB_PULL_NATIVE_V1':out['HELD_TERMINAL']=r['duration']
    return out
def moveset(geometry):
    """Geometry must be measured by the same source export; no guessed catch box."""
    box=geometry['right_glove_local'];center=box['center'];radius=box['radius']
    if box['source_joint']!=HAND_SOURCE or box['game_joint']!=HAND_GAME or box['source_vertices']<3 or radius<=0:raise ValueError('Actual Hero right glove geometry required')
    lines=['// Uninstalled original Hero common catch/toss defaults; actual native proof required.','scope BombermanGrabsData {']
    for slot,r in TAKES.items():
        if r.get('descriptorless_reference'):continue
        lines.extend((slot.lower()+':','Moveset.END_HITBOXES()','dw 0xAC000000 // neutral own eyes'))
        if slot.startswith('GRAB_NATIVE'):
            lines.extend(('Moveset.THROW_DATA(abort_descriptor)',f"Moveset.WAIT({r['on']})",
                'Moveset.HITBOX(%d,0,0,%d,%d,%d,%d,1,1,0,0,0,0,0,0,100,281,0,1)'%(HAND_GAME,*center,radius),
                f"Moveset.WAIT({r['off']-r['on']})",'Moveset.END_HITBOXES()'))
        elif slot.startswith('GRAB_PULL'):lines.append('Moveset.THROW_DATA(abort_descriptor)')
        else:lines.extend((f"Moveset.THROW_DATA(throw_{slot[6].lower()}_descriptor)",f"Moveset.WAIT({r['release']})",f"dw 0x5C00000{r['direction']} // native flag2 release, not facing flag1"))
        lines.append('Moveset.END()')
    lines.extend(('abort_descriptor:','dw -1,0,361,0,0,20,0','dw -1,0,361,0,0,20,0'))
    for slot in ('THROW_F_NATIVE_V1','THROW_B_NATIVE_V1'):
        r=TAKES[slot];lines.extend((f"throw_{slot[6].lower()}_descriptor:",f"dw 0x34,{r['damage']},{r['angle']},{r['kbg']},0,{r['bkb']},0",'dw -1,0,361,0,0,20,0 // native interrupted release: no damage'))
    return ('\n'.join([*lines,'}',''])).encode('ascii')
