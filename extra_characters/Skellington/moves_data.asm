// Generated from skellington.blend Actions. Do not edit.
scope SkellingtonMovesData {
    constant NSP_DURATION(60)
    constant NSP_HEAD_TAKE(8)
    constant NSP_HEAD_RELEASE(24)
    constant NSP_HEAD_RETURN(46)
    constant USP_DURATION(38)
    constant USP_LAUNCH(8)
    constant USP_HIT_1_ON(8)
    constant USP_HIT_1_OFF(23)
    constant DSP_DURATION(48)
    constant DSP_SCARE_ON(15)
    constant DSP_HIT_1_ON(15)
    constant DSP_HIT_1_OFF(23)
    constant DSP_SCARE_OFF(30)
    constant TAUNT_DURATION(156)
    constant TAUNT_HEAD_TAKE(20)
    constant TAUNT_HEAD_RELEASE(112)
    constant TAUNT_HEAD_RETURN(112)
    align(4)
    launch_velocity:
    float32 14.0, 85.0
    fall_drift:
    float32 0.65
    landing_speed:
    float32 0.5
    constant LANDING_LAG_TICKS(24)
    constant HEAD_LIFETIME(36)
    head_speed:
    float32 90.0
    head_initial_y:
    float32 -52.0
    head_gravity:
    float32 3.0, 150.0
    head_bounce_y:
    float32 28.0
    head_roll_step:
    float32 0.523598775598
    head_grip:
    float32 36.24712514877319, -9.770727157592773, 4.312650680541992
    align(4)
    empty_moveset:
    Moveset.END()
    NSP_moveset:
    Moveset.END_HITBOXES()
    Moveset.END()
    USP_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.SFX(0x0033)
    Moveset.HITBOX(6, 0, 0, 0, 0, 0, 120, 1, 1, 10, 0, 3, 1, 40, 0, 75, 78, 0, 2)
    Moveset.WAIT(15)
    Moveset.END_HITBOXES()
    Moveset.END()
    DSP_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(15)
    Moveset.SFX(0x0034)
    Moveset.HITBOX(12, 0, 0, 0, 68, 39, 97, 1, 1, 13, 0, 0, 1, 45, 0, 90, 40, 0, 2)
    Moveset.HITBOX(0, 1, 0, 0, 310, 170, 130, 1, 1, 13, 0, 0, 1, 45, 0, 90, 40, 0, 2)
    Moveset.WAIT(8)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    JAB1_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(5)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 72, 1, 1, 3, 0, 0, 1, 20, 0, 70, 361, 0, 1)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.WAIT(1)
    Moveset.SET_FLAG(1)
    Moveset.END()
    align(4)
    JAB2_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(6)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(10, 0, 0, 0, 0, 0, 72, 1, 1, 3, 0, 0, 1, 20, 0, 70, 361, 0, 1)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.WAIT(1)
    Moveset.SET_FLAG(1)
    Moveset.END()
    align(4)
    JAB3_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(9)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(28, 0, 0, 0, 0, 0, 72, 1, 1, 6, 0, 0, 1, 20, 0, 70, 361, 0, 1)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    DASH_ATTACK_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 72, 1, 1, 8, 0, 0, 1, 20, 0, 70, 361, 0, 1)
    Moveset.WAIT(7)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    FTILT_HIGH_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(28, 0, 0, 0, 0, 0, 72, 1, 1, 8, 0, 0, 1, 20, 0, 70, 361, 0, 1)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    FTILT_MID_HIGH_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(28, 0, 0, 0, 0, 0, 72, 1, 1, 8, 0, 0, 1, 20, 0, 70, 361, 0, 1)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    FTILT_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(28, 0, 0, 0, 0, 0, 72, 1, 1, 8, 0, 0, 1, 20, 0, 70, 361, 0, 1)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    FTILT_MID_LOW_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(28, 0, 0, 0, 0, 0, 72, 1, 1, 8, 0, 0, 1, 20, 0, 70, 361, 0, 1)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    FTILT_LOW_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(28, 0, 0, 0, 0, 0, 72, 1, 1, 8, 0, 0, 1, 20, 0, 70, 361, 0, 1)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    UTILT_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 72, 1, 1, 8, 0, 0, 1, 20, 0, 70, 80, 0, 1)
    Moveset.WAIT(7)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    DTILT_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(7)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(28, 0, 0, 0, 0, 0, 72, 1, 1, 8, 0, 0, 1, 20, 0, 70, 361, 0, 1)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    FSMASH_HIGH_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(16)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(28, 0, 0, 0, 0, 0, 90, 1, 1, 15, 0, 0, 1, 35, 0, 90, 361, 0, 2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    FSMASH_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(16)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(28, 0, 0, 0, 0, 0, 90, 1, 1, 15, 0, 0, 1, 35, 0, 90, 361, 0, 2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    FSMASH_LOW_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(16)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(28, 0, 0, 0, 0, 0, 90, 1, 1, 15, 0, 0, 1, 35, 0, 90, 361, 0, 2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    USMASH_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(13)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 90, 1, 1, 15, 0, 0, 1, 35, 0, 90, 80, 0, 2)
    Moveset.WAIT(8)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    DSMASH_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(14)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(28, 0, 0, 0, 0, 0, 90, 1, 1, 15, 0, 0, 1, 35, 0, 90, 361, 0, 2)
    Moveset.WAIT(14)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    NAIR_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(3)
    dw 0x58000001
    Moveset.WAIT(4)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 72, 1, 1, 8, 0, 0, 1, 20, 0, 70, 361, 0, 1)
    Moveset.HITBOX(10, 1, 0, 0, 0, 0, 72, 1, 1, 8, 0, 0, 1, 20, 0, 70, 361, 0, 1)
    Moveset.WAIT(16)
    Moveset.END_HITBOXES()
    Moveset.WAIT(6)
    dw 0x58000000
    Moveset.END()
    align(4)
    FAIR_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(4)
    dw 0x58000001
    Moveset.WAIT(7)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(28, 0, 0, 0, 0, 0, 72, 1, 1, 8, 0, 0, 1, 20, 0, 70, 361, 0, 1)
    Moveset.WAIT(8)
    Moveset.END_HITBOXES()
    Moveset.WAIT(12)
    dw 0x58000000
    Moveset.END()
    align(4)
    BAIR_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(3)
    dw 0x58000001
    Moveset.WAIT(5)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(23, 0, 0, 0, 0, 0, 72, 1, 1, 8, 0, 0, 1, 20, 0, 70, 361, 0, 1)
    Moveset.WAIT(8)
    Moveset.END_HITBOXES()
    Moveset.WAIT(11)
    dw 0x58000000
    Moveset.END()
    align(4)
    UAIR_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(3)
    dw 0x58000001
    Moveset.WAIT(4)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(28, 0, 0, 0, 0, 0, 72, 1, 1, 8, 0, 0, 1, 20, 0, 70, 80, 0, 1)
    Moveset.WAIT(10)
    Moveset.END_HITBOXES()
    Moveset.WAIT(10)
    dw 0x58000000
    Moveset.END()
    align(4)
    DAIR_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(4)
    dw 0x58000001
    Moveset.WAIT(8)
    Moveset.ATTACK_VOICE()
    Moveset.SFX(0x002B)
    Moveset.HITBOX(28, 0, 0, 0, 0, 0, 72, 1, 1, 8, 0, 0, 1, 20, 0, 70, 270, 0, 1)
    Moveset.WAIT(10)
    Moveset.END_HITBOXES()
    Moveset.WAIT(11)
    dw 0x58000000
    Moveset.END()
    align(4)
    LANDING_AIR_N_moveset:
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    LANDING_AIR_F_moveset:
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    LANDING_AIR_B_moveset:
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    LANDING_AIR_U_moveset:
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    LANDING_AIR_D_moveset:
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    throw_hit_data:
    dw 0x34, 10, 45, 70, 0, 55, 0
    THROW_F_moveset:
    Moveset.THROW_DATA(throw_hit_data)
    Moveset.WAIT(26)
    dw 0x5C000001 // damage-facing is -lr, so launch forward
    Moveset.END()
    THROW_B_moveset:
    Moveset.THROW_DATA(throw_hit_data)
    Moveset.WAIT(26)
    dw 0x5C000002 // damage-facing is +lr, so launch backward
    Moveset.END()
    align(4)
    RUN_moveset:
    Moveset.SLOPE_CONTOUR(3)
    run_cycle:
    Moveset.SFX(0x006A)
    constant RUN_DURATION(32)
    constant RUN_STEP_LEFT(0)
    constant RUN_STEP_RIGHT(16)
    Moveset.WAIT(16)
    Moveset.SFX(0x006A)
    dw 0x94000000
    Moveset.GO_TO(run_cycle)
}
