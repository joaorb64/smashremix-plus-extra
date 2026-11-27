"""Original classic-Mundo boast on the measured60-tick native taunt contract."""
ACTION='DRMUNDO_TAUNT_BOAST'
DURATION=60
MARKERS={'START_IDLE':0,'GATHER':12,'BOAST':25,'HEAD_ACKNOWLEDGMENT':34,'SETTLE':45,'END_IDLE':60}
SOURCE='4381cd310a0ef2ae29ab565e85a21ef369aa750597c17545520f9f9f9373be0a'
REFERENCE='ec4273e5e3e34f74c2e95c157c684654392a0c0e8966f521c597c4cf748e2d73'
CHANGED=('spine','head','upper_arm.L','forearm.L','upper_arm.R')


def tuning():
    return dict(action=ACTION,duration_ticks=DURATION,loop=False,native_action=0xBD,native_flags=1,
        original_callbacks=[0x800D94C4,0x8014E6A0,0x800D8BB4,0x800DDEE8],
        left_upper_world_Y_radians=-.38,left_forearm_world_Y_radians=-.95,
        spine_local_X_radians=.035,head_local_X_radians=-.10,head_local_Z_radians=.10,
        right_upper_world_Z_radians=.035,changed_upper_bones=list(CHANGED),
        original_Smash_acting=True,source_game_animation_imported=False,
        body_carrier_or_physics_tuned=False,feet_pelvis_hands_fixed_relative_Idle=True,
        quiet_owned_event_placeholder=True,authentic_voice_claimed=False,
        gesture='Free-left flex/boast and head acknowledgment; actual right held cleaver stays low/outboard; no self-contact or attack claim')
