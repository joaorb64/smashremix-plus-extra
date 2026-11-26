"""Owned reversible Gáe Bulg, mounted charge and Crúadín first-pass tuning."""
import hashlib

SPEAR_DURATION=38
SPEAR_RELEASE=12
SPEAR_LIFETIME=48
MOUNT_SHOW=6
MOUNT_HIDE=8
SWORD_LAUNCH=5
TIMINGS={
    'SPEAR_GROUND':(SPEAR_DURATION,{'SPEAR_RELEASE':SPEAR_RELEASE}),
    'SPEAR_AIR':(SPEAR_DURATION,{'SPEAR_RELEASE':SPEAR_RELEASE}),
    'MOUNT_START':(20,{'VEHICLE_SHOW':MOUNT_SHOW}),
    'MOUNT_RUN':(36,{'CHARGE_ON':0,'CHARGE_OFF':36}),
    'MOUNT_END':(24,{'VEHICLE_HIDE':MOUNT_HIDE}),
    'MOUNT_END_AIR':(24,{}),
    'MOUNT_AIR_WHIFF':(20,{}),
    'SWORD_GROUND':(44,{'LAUNCH':SWORD_LAUNCH,'HIT_ON':7,'HIT_OFF':20}),
    'SWORD_AIR':(44,{'LAUNCH':SWORD_LAUNCH,'HIT_ON':7,'HIT_OFF':20}),
    'FALL_SPECIAL':(24,{}),
    'LANDING_SPECIAL':(14,{}),
}
SLOTS=tuple(TIMINGS)


def artifact_digest(name,data):
    if name.endswith(('.asm','.json','.txt')):data=data.replace(b'\r\n',b'\n')
    return hashlib.sha256(data).hexdigest()


def move_data(clips,props):
    for slot,(duration,markers) in TIMINGS.items():
        clip=clips[slot];report=clip['report'];found=dict(clip['markers'])
        if (report['duration_ticks']!=duration or report['source_fps']!=60 or report['loop']!=(slot=='FALL_SPECIAL')
            or any(found.get(name)!=report['source_start']+tick for name,tick in markers.items())):
            raise ValueError('Saved Cu Action/native timing differs: '+slot)
    variants=props['variants'];spear=props['spear'];vehicle=props['vehicle'];sword=props['sword']
    lines=['// Generated from saved owned Cu Chulainn Actions and actual native prop geometry.',
           '// Charge is a Smash adaptation; no historical reconstruction or game-rip motion claim.',
           'scope CuMovesData {']
    constants=dict(SPEAR_DURATION=SPEAR_DURATION,SPEAR_RELEASE=SPEAR_RELEASE,LIFETIME=SPEAR_LIFETIME,
        MOUNT_START_DURATION=20,MOUNT_RUN_DURATION=36,MOUNT_END_DURATION=24,MOUNT_WHIFF_DURATION=20,
        MOUNT_SHOW=MOUNT_SHOW,MOUNT_HIDE=MOUNT_HIDE,SWORD_DURATION=44,SWORD_LAUNCH=SWORD_LAUNCH,
        ROOT_STRUCT_OFFSET=0x8f8,HAND_STRUCT_OFFSET=0x928,
        PROBE_COUNT=len(vehicle['probe_distances']),PROBE_HEIGHT_COUNT=len(vehicle['probe_heights']),
        HAND_EMPTY_DISPLAY=variants['hand_empty']['display'],HAND_SWORD_DISPLAY=variants['hand_sword']['display'],
        HAND_LANCE_DISPLAY=variants['hand_lance']['display'])
    for index in range(3):constants['VEHICLE_DISPLAY_'+str(index)]=variants['vehicle_'+str(index)]['display']
    for name,value in constants.items():lines.append(f'    constant {name}({value})')
    floats=dict(spear_grip=spear['hand_grip_native'],spear_velocity=(58.,0.),
        spear_attack_offset=spear['attack_center'],spear_attack_radius=(spear['attack_radius'],),
        spear_map_bounds=spear['native_map_bounds'],
        default_actor_scale=(props['default_actor_scale'],),launch_velocity=(15.,80.),
        charge_speed=(52.,),dismount_speed=(16.,),fall_drift=(.6,),landing_speed=(.7,),
        vehicle_hurt_offset=vehicle['pelvis_hurt_offset'],vehicle_hurt_size=vehicle['pelvis_hurt_size'],
        probe_distances=vehicle['probe_distances'],probe_heights=vehicle['probe_heights'],
        probe_floor_origin=(40.,),probe_floor_limit=(80.,),half_turn=(3.141592653589793,))
    for name,values in floats.items():lines.extend((f'    {name}:','    float32 '+','.join(map(str,values))))
    lines.extend(('    OS.align(4)','    empty_moveset:','    dw 0','    charge_moveset:','    Moveset.END_HITBOXES()'))
    # Strong spear head first, then weaker contiguous vehicle volumes. One
    # shared group0 interaction record prevents stacking body/spear damage.
    hitboxes=[(*vehicle['spear_hitbox'],16,0)]+[(*box,8,index+1) for index,box in enumerate(vehicle['body_hitboxes'])]
    for joint,offset,radius,damage,index in hitboxes:
        lines.append('    Moveset.HITBOX(%d,%d,0,%d,%d,%d,%d,1,1,%d,0,0,1,%d,0,%d,%d,0,2)'%
            (joint,index,*offset,radius,damage,55 if index==0 else 35,75 if index==0 else 55,35))
    lines.extend(('    Moveset.WAIT(36)','    Moveset.END_HITBOXES()','    Moveset.END()',
                  '    sword_moveset:','    Moveset.END_HITBOXES()','    Moveset.WAIT(7)'))
    for index,(joint,offset,radius) in enumerate(sword['hitboxes']):
        lines.append('    Moveset.HITBOX(%d,%d,0,%d,%d,%d,%d,1,1,13,0,0,1,55,0,75,80,0,2)'%(joint,index,*offset,radius))
    lines.extend(('    Moveset.WAIT(13)','    Moveset.END_HITBOXES()','    Moveset.END()','}',''))
    return '\n'.join(lines).encode('ascii')
