"""Owned native command-grab/lariat timing, events and throw descriptions."""
import hashlib

SPD_START_DURATION=28
GRAB_ON=6
GRAB_OFF=10
HOLD_DURATION=64
LIFT=6
DROP=24
LANDED_MIN=24
LARIAT_DURATION=44
LARIAT_LAUNCH=5
SLOTS=('SPD_START','SPD_AIR_WHIFF','SPD_HOLD','SPD_RECOVERY','LARIAT_GROUND','LARIAT_AIR','FALL_SPECIAL','LANDING_SPECIAL')
TIMINGS={'SPD_START':(SPD_START_DURATION,{'GRAB_ON':GRAB_ON,'GRAB_OFF':GRAB_OFF}),
    'SPD_AIR_WHIFF':(SPD_START_DURATION,{}),'SPD_HOLD':(HOLD_DURATION,{'LIFT':LIFT,'DROP':DROP}),
    'SPD_RECOVERY':(20,{}),'LARIAT_GROUND':(LARIAT_DURATION,{'LAUNCH':LARIAT_LAUNCH,'HIT_ON':8,'HIT_OFF':16,'FINISH_ON':22,'FINISH_OFF':30}),
    'LARIAT_AIR':(LARIAT_DURATION,{'LAUNCH':LARIAT_LAUNCH,'HIT_ON':8,'HIT_OFF':16,'FINISH_ON':22,'FINISH_OFF':30}),
    'FALL_SPECIAL':(24,{}),'LANDING_SPECIAL':(12,{})}
# Reviewed source-derived joint support adds at most three native units to
# each actual swept extent. Keep damage, windows and shared victim group exact.
LARIAT_HITBOXES=((6,0,(0,30,0),235),(10,1,(0,0,0),153),(16,2,(0,0,0),153))
# Native engine joint4 is already at torso height(Y444.73), not floor zero.
GRAB_HITBOX=(4,(0,0,150),140)


def artifact_digest(name,data):
    if name.endswith(('.asm','.txt')):data=data.replace(b'\r\n',b'\n')
    return hashlib.sha256(data).hexdigest()


def move_data(profile,actions):
    if profile['attachments']['item_heavy']!=29:raise ValueError('Zangief native heavy attachment contract changed')
    for slot in SLOTS:
        clip=actions[slot];report=clip['report'];duration,markers=TIMINGS[slot]
        if report['duration_ticks']!=duration or report['source_fps']!=60 or report['loop']!=(slot=='FALL_SPECIAL'):
            raise ValueError('Owned Zangief Action differs from native duration/rate/loop contract')
        found=dict(clip['markers'])
        if any(found.get(name)!=report['source_start']+tick for name,tick in markers.items()):
            raise ValueError('Owned Zangief pose markers differ from actual native events')
    lines=['// Generated from saved acquired-mesh Zangief Actions; do not hand edit.','scope ZangiefMovesData {']
    for name,value in dict(START_DURATION=SPD_START_DURATION,GRAB_ON=GRAB_ON,GRAB_OFF=GRAB_OFF,HOLD_DURATION=HOLD_DURATION,
        LIFT=LIFT,DROP=DROP,LANDED_MIN=LANDED_MIN,LARIAT_DURATION=LARIAT_DURATION,LARIAT_LAUNCH=LARIAT_LAUNCH,
        HAND_STRUCT_OFFSET=0x928,HEAVY_STRUCT_OFFSET=0x95c).items():lines.append(f'    constant {name}({value})')
    for name,values in dict(spd_lift=(0.,68.),spd_drop=(-85.,),lariat_lift=(14.,76.),fall_drift=(.6,),landing_speed=(.6,)).items():
        lines.extend((f'    {name}:','    float32 '+','.join(map(str,values))))
    lines.extend(('    OS.align(4)','    abort_data:','    dw -1,0,361,0,0,20,0','    dw -1,0,361,0,0,20,0',
        '    throw_data:','    dw 0x34,22,80,65,0,70,0','    dw -1,0,361,0,0,20,0',
        '    start_moveset:','    Moveset.THROW_DATA(abort_data)','    Moveset.END_HITBOXES()',f'    Moveset.WAIT({GRAB_ON})',
        # Native common capture search uses these real grabbable spheres and
        # catch mask, not a damage contact pretending to be a command grab.
        '    Moveset.HITBOX(%d,0,0,%d,%d,%d,%d,1,0,0,0,0,0,0,0,100,281,0,1)'%
            (GRAB_HITBOX[0],*GRAB_HITBOX[1],GRAB_HITBOX[2]),
        f'    Moveset.WAIT({GRAB_OFF-GRAB_ON})','    Moveset.END_HITBOXES()','    Moveset.END()',
        '    hold_moveset:','    Moveset.THROW_DATA(throw_data)','    Moveset.END_HITBOXES()','    Moveset.END()',
        '    empty_moveset:; dw 0','    lariat_moveset:','    Moveset.END_HITBOXES()','    Moveset.WAIT(8)'))
    # All volumes use group0. Native ftMainSetHitInteractStats shares records
    # across that group, so overlapping fists/torso cannot triple-hit a victim.
    for damage,base,kbg,angle,level in ((4,45,35,85,1),(7,65,70,75,2)):
        for joint,index,offset,radius in LARIAT_HITBOXES:
            lines.append('    Moveset.HITBOX(%d,%d,0,%d,%d,%d,%d,1,1,%d,0,0,1,%d,0,%d,%d,0,%d)'%
                         (joint,index,*offset,radius,damage,base,kbg,angle,level))
        lines.extend(('    Moveset.WAIT(8)','    Moveset.END_HITBOXES()'))
        if damage==4:lines.append('    Moveset.WAIT(6)')
    lines.extend(('    Moveset.END()','}',''))
    return '\n'.join(lines).encode('ascii')
