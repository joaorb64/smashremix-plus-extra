"""Original ninja acting on the own112639 measured eleven native air routes."""
import math

SLOTS=('RUN_TURN','JUMP_SQUAT','JUMP_F','JUMP_B','AIR_JUMP_F','AIR_JUMP_B',
       'FALL','FALL_AERIAL','LANDING_LIGHT','LANDING_HEAVY')


def configuration(reference,phase):
    expected=sum((reference['routes'][s]['duration_ticks']+1)*2
                 for s in ('RUN_TURN','JUMP_B','AIR_JUMP_B'))
    phase_count=4*math.ceil(reference['actual_attribute_floats']['0x34'])+16
    if not reference.get('pass_all')or not phase.get('pass_all')or len(phase['root_rows'])!=expected or len(phase['phase_rows'])!=phase_count:
        raise ValueError('Complete own blue741 source and actual native root/phase proof required')
    if len(reference['canonical72_files'])!=72 or len(reference['all43_action_curves'])!=43 or len(reference['all43_native_reexports'])!=43 or not reference['shared_squat_resource_exact']:
        raise ValueError('Exact own72/43/43/shared-squat reference required')
    squat={r['attribute_length']for r in phase['phase_rows']if r['group']=='private_squat_updates'}
    if squat!={4.}:raise ValueError('Revisit source takeoff bridge for a different measured private length')
    flips={r['tick']for r in phase['root_rows']if r['slot']=='RUN_TURN'and r['flag_before_update']}
    if len(flips)!=1:raise ValueError('One measured RunTurn facing flag required')
    result={}
    for slot in SLOTS:
        old=reference['routes'][slot]
        result[slot]=dict(action_name='SUBZERO_AIR_MOTION_'+slot,
            duration_ticks=old['duration_ticks'],loop=old['loop'],
            native_actions=[old['action']]+([reference['routes']['SHIELD_JUMP_SQUAT']['action']]if slot=='JUMP_SQUAT'else[]),
            original_native_flags=old['flags'],native_flags=old['flags']|1,
            original_native_callbacks_unchanged=True,original_native_commands_unchanged=True,
            body_world_carry_baked=False,source_acting='Original physical ninja Smash motion; no recovered MK4 animation',
            measured_native_face_flag_tick=next(iter(flips)),
            native_animation_rates=sorted({r['request']['rate']for r in phase['phase_rows']if r['group']=='landing'and r['heavy']==(slot=='LANDING_HEAVY')})if slot.startswith('LANDING_')else[1.])
    return result


def markers(slot,row):
    end=row['duration_ticks']
    if slot=='RUN_TURN':return dict(START=0,NATIVE_FACE_FLAG=row['measured_native_face_flag_tick'],RUN_HANDOFF=end)
    if slot=='JUMP_SQUAT':return dict(START=0,SHARED_TAKEOFF_HOLD=3,SHARED_TAKEOFF_HOLD_END=4,UNUSED_RESOURCE_TAIL=5,RESOURCE_END=end)
    if slot.startswith('JUMP_')or slot.startswith('AIR_JUMP_'):return dict(TAKEOFF=0,TUCK=round(end*.4),ORDINARY_AIR_NEUTRAL=end)
    if slot.startswith('FALL'):return dict(AIR_NEUTRAL=0,RESTRAINED_LAG=4,LOOP=end)if row['loop']else dict(AIR_NEUTRAL=0,RESTRAINED_LAG=4,END=end)
    return dict(AIR_NEUTRAL=0,WEIGHT_SETTLE=3,IDLE_JOIN=end)
