"""Original classic-Mundo air acting on measured, unchanged native routes."""
SLOTS=('RUN_TURN','JUMP_SQUAT','JUMP_F','JUMP_B','AIR_JUMP_F','AIR_JUMP_B','FALL','FALL_AERIAL','LANDING_LIGHT','LANDING_HEAVY')


def configuration(reference,phase):
    if not reference.get('pass_all')or not phase.get('pass_all')or len(phase['root_rows'])!=212 or len(phase['phase_rows'])!=32:raise ValueError('Actual own classic route/root/phase proof required')
    if not reference['shared_squat_resource_exact']or len(reference['canonical239_files'])!=239 or len(reference['all43_original_native_reexports'])!=43:raise ValueError('Complete239/43/shared-squat baseline required')
    if any(r['attribute_length']!=4 for r in phase['phase_rows']if r['group']=='private_squat_updates'):raise ValueError('New native squat length requires new source bridge design')
    result={}
    for slot in SLOTS:
        native=reference['routes'][slot];actions=[native['action']]+([reference['routes']['SHIELD_JUMP_SQUAT']['action']]if slot=='JUMP_SQUAT'else[])
        result[slot]=dict(action_name='DRMUNDO_'+slot,duration_ticks=native['duration_ticks'],loop=native['loop'],native_actions=actions,native_flags=native['flags']|1,original_native_flags=native['flags'],original_native_commands_unchanged=True,original_native_callbacks_unchanged=True,body_world_carry_baked=False,
            source_acting='Original chunky classic Mundo Smash movement; no recovered League animation',native_animation_rates=sorted({r['request']['rate']for r in phase['phase_rows']if r['group']=='landing'and r['heavy']==(slot=='LANDING_HEAVY')})if slot.startswith('LANDING_')else[1.])
    return result


def markers(slot,row):
    end=row['duration_ticks']
    if slot=='RUN_TURN':return dict(START=0,NATIVE_FACE_FLAG=19,RUN_HANDOFF=end)
    if slot=='JUMP_SQUAT':return dict(START=0,SHARED_TAKEOFF_HOLD=3,SHARED_TAKEOFF_HOLD_END=4,UNUSED_RESOURCE_TAIL=5,RESOURCE_END=end)
    if slot.startswith('JUMP_')or slot.startswith('AIR_JUMP_'):return dict(TAKEOFF=0,TUCK=round(end*.5),ORDINARY_AIR_NEUTRAL=end)
    if slot.startswith('FALL'):return dict(NEUTRAL_HOLD=0,LOOP=end)if row['loop']else dict(NEUTRAL_HOLD=0,END=end)
    return dict(AIR_NEUTRAL=0,WEIGHT_SETTLE=3,IDLE_JOIN=end)
