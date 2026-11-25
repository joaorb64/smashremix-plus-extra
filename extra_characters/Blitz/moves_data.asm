// Generated from Blitz Actions; do not edit.
scope BlitzMovesData {
    align(4)
    empty_moveset:
    Moveset.END()
    constant RUN_DURATION(32)
    constant RUN_STEP_LEFT(0)
    constant RUN_STEP_RIGHT(16)
    RUN_moveset:
    Moveset.SLOPE_CONTOUR(3)
    run_cycle:
    Moveset.SFX(0x006A)
    Moveset.WAIT(16)
    Moveset.SFX(0x006A)
    dw 0x94000000
    Moveset.GO_TO(run_cycle)
    constant DASH_ATTACK_HIT_1_ON(7)
    constant DASH_ATTACK_HIT_1_OFF(18)
    align(4)
    dash_charge_speed:
    float32 58.0
    align(4)
    JAB1_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(5)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(10, 0, 0, 0, 0, 0, 85, 1, 1, 5, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.HITBOX(4, 1, 0, 0, 170, 180, 100, 1, 1, 5, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.WAIT(1)
    Moveset.SET_FLAG(1)
    Moveset.END()
    align(4)
    JAB2_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(6)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(10, 0, 0, 0, 0, 0, 85, 1, 1, 4, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.WAIT(1)
    Moveset.SET_FLAG(1)
    Moveset.END()
    align(4)
    JAB3_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(9)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(6, 0, 0, 0, 0, 0, 85, 1, 1, 7, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    DASH_ATTACK_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(7)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(6, 0, 0, 0, 0, 0, 85, 1, 1, 11, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.HITBOX(4, 1, 0, 0, 170, 180, 100, 1, 1, 11, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.WAIT(11)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    FTILT_HIGH_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 85, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.HITBOX(4, 1, 0, 0, 170, 180, 100, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    FTILT_MID_HIGH_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 85, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.HITBOX(4, 1, 0, 0, 170, 180, 100, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    FTILT_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 85, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.HITBOX(4, 1, 0, 0, 170, 180, 100, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    FTILT_MID_LOW_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 85, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.HITBOX(4, 1, 0, 0, 170, 180, 100, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    FTILT_LOW_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 85, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.HITBOX(4, 1, 0, 0, 170, 180, 100, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    UTILT_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 85, 1, 1, 9, 0, 0, 1, 25, 0, 75, 80, 0, 1)
    Moveset.WAIT(7)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    DTILT_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(7)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 85, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    FSMASH_HIGH_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(16)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 105, 1, 1, 15, 0, 0, 1, 35, 0, 90, 361, 0, 2)
    Moveset.HITBOX(4, 1, 0, 0, 170, 180, 100, 1, 1, 15, 0, 0, 1, 35, 0, 90, 361, 0, 2)
    Moveset.WAIT(7)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    FSMASH_MID_HIGH_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(16)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 105, 1, 1, 15, 0, 0, 1, 35, 0, 90, 361, 0, 2)
    Moveset.HITBOX(4, 1, 0, 0, 170, 180, 100, 1, 1, 15, 0, 0, 1, 35, 0, 90, 361, 0, 2)
    Moveset.WAIT(7)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    FSMASH_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(16)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 105, 1, 1, 15, 0, 0, 1, 35, 0, 90, 361, 0, 2)
    Moveset.HITBOX(4, 1, 0, 0, 170, 180, 100, 1, 1, 15, 0, 0, 1, 35, 0, 90, 361, 0, 2)
    Moveset.WAIT(7)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    FSMASH_MID_LOW_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(16)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 105, 1, 1, 15, 0, 0, 1, 35, 0, 90, 361, 0, 2)
    Moveset.HITBOX(4, 1, 0, 0, 170, 180, 100, 1, 1, 15, 0, 0, 1, 35, 0, 90, 361, 0, 2)
    Moveset.WAIT(7)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    FSMASH_LOW_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(16)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 105, 1, 1, 15, 0, 0, 1, 35, 0, 90, 361, 0, 2)
    Moveset.HITBOX(4, 1, 0, 0, 170, 180, 100, 1, 1, 15, 0, 0, 1, 35, 0, 90, 361, 0, 2)
    Moveset.WAIT(7)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    USMASH_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(13)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 105, 1, 1, 15, 0, 0, 1, 35, 0, 90, 80, 0, 2)
    Moveset.WAIT(8)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    DSMASH_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(14)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(5, 0, 0, 0, 0, 0, 105, 1, 1, 15, 0, 0, 1, 35, 0, 90, 361, 0, 2)
    Moveset.WAIT(10)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    NAIR_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(3)
    dw 0x58000001
    Moveset.WAIT(4)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(6, 0, 0, 0, 0, 0, 85, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.HITBOX(10, 1, 0, 0, 0, 0, 85, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.WAIT(16)
    Moveset.END_HITBOXES()
    Moveset.WAIT(7)
    dw 0x58000000
    Moveset.END()
    align(4)
    FAIR_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(3)
    dw 0x58000001
    Moveset.WAIT(7)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(6, 0, 0, 0, 0, 0, 85, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.WAIT(10)
    Moveset.END_HITBOXES()
    Moveset.WAIT(11)
    dw 0x58000000
    Moveset.END()
    align(4)
    BAIR_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(3)
    dw 0x58000001
    Moveset.WAIT(5)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(10, 0, 0, 0, 0, 0, 85, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.WAIT(9)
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
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 85, 1, 1, 9, 0, 0, 1, 25, 0, 75, 80, 0, 1)
    Moveset.WAIT(11)
    Moveset.END_HITBOXES()
    Moveset.WAIT(10)
    dw 0x58000000
    Moveset.END()
    align(4)
    DAIR_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(3)
    dw 0x58000001
    Moveset.WAIT(9)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(5, 0, 0, 0, 0, 0, 85, 1, 1, 13, 0, 0, 1, 25, 0, 75, 270, 0, 1)
    Moveset.WAIT(13)
    Moveset.END_HITBOXES()
    Moveset.WAIT(10)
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
    GETUP_ATTACK_D_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(12)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 85, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.HITBOX(4, 1, 0, 0, 120, -150, 115, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.HITBOX(4, 2, 0, 0, 120, 150, 115, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.WAIT(11)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    GETUP_ATTACK_U_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(12)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 85, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.HITBOX(4, 1, 0, 0, 120, -150, 115, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.HITBOX(4, 2, 0, 0, 120, 150, 115, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.WAIT(11)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    LEDGE_ATTACK_QUICK_1_moveset:
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    LEDGE_ATTACK_QUICK_2_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 85, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.WAIT(8)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    LEDGE_ATTACK_SLOW_1_moveset:
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    LEDGE_ATTACK_SLOW_2_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(10)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 85, 1, 1, 9, 0, 0, 1, 25, 0, 75, 361, 0, 1)
    Moveset.WAIT(8)
    Moveset.END_HITBOXES()
    Moveset.END()
    align(4)
    THROW_F_hit_data:
    dw 0x34, 11, 45, 75, 0, 55, 0
    THROW_F_moveset:
    Moveset.THROW_DATA(THROW_F_hit_data)
    Moveset.WAIT(20)
    dw 0x5C000002
    Moveset.END()
    align(4)
    THROW_B_hit_data:
    dw 0x34, 11, 135, 75, 0, 55, 0
    THROW_B_moveset:
    Moveset.THROW_DATA(THROW_B_hit_data)
    Moveset.WAIT(22)
    dw 0x5C000002
    Moveset.END()
    align(4)
    grab_release_data:
    dw 0x34, 6, 361, 100, 0, 30, 0
    CATCH_moveset:
    Moveset.END_HITBOXES()
    Moveset.THROW_DATA(grab_release_data)
    Moveset.WAIT(6)
    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 130, 1, 0, 1, 0, 0, 1, 0, 0, 100, 281, 0, 1)
    Moveset.HITBOX(4, 1, 0, 0, 160, 160, 110, 1, 0, 1, 0, 0, 1, 0, 0, 100, 281, 0, 1)
    Moveset.WAIT(3)
    Moveset.END_HITBOXES()
    Moveset.END()
    constant NSP_DURATION(34)
    constant NSP_BALL_SHOW(2)
    constant NSP_BALL_RELEASE(12)
    constant NSP_BALL_HIDE(13)
    constant USP_DURATION(40)
    constant USP_LAUNCH(7)
    constant USP_HIT_1_ON(10)
    constant USP_HIT_1_OFF(26)
    constant DSP_DURATION(46)
    constant DSP_LAUNCH(9)
    constant DSP_HIT_1_ON(9)
    constant DSP_HIT_1_OFF(25)
    constant DSP_BRAKE(26)
    align(4)
    launch_velocity:
    float32 16.0, 79.12
    tackle_velocity:
    float32 76.0, -8.0
    fall_drift:
    float32 0.65
    landing_speed:
    float32 0.5
    constant USP_LAUNCH_SFX(0x005E)
    constant USP_CATCH_SFX(0x003C)
    constant USP_CATCH_FX_STRENGTH(18)
    constant BALL_LIFETIME(48)
    ball_speed:
    float32 140.0
    ball_initial_y:
    float32 -8.0
    ball_gravity:
    float32 0.45, 150.0
    ball_spin_step:
    float32 0.448798950513
    ball_grip:
    float32 45.0, 0.0, 20.0
    NSP_moveset:
    Moveset.END_HITBOXES()
    Moveset.END()
    USP_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(10)
    Moveset.HITBOX(6, 0, 0, 0, 0, 0, 115, 1, 1, 11, 0, 0, 1, 40, 0, 80, 78, 0, 2)
    Moveset.HITBOX(16, 1, 0, 0, 0, 0, 95, 1, 1, 11, 0, 0, 1, 40, 0, 80, 78, 0, 2)
    Moveset.WAIT(16)
    Moveset.END_HITBOXES()
    Moveset.END()
    DSP_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(9)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(6, 0, 0, 0, 0, 0, 120, 1, 1, 14, 0, 0, 1, 45, 0, 85, 35, 0, 2)
    Moveset.HITBOX(4, 1, 0, 0, 140, 210, 120, 1, 1, 14, 0, 0, 1, 45, 0, 85, 35, 0, 2)
    Moveset.WAIT(16)
    Moveset.END_HITBOXES()
    Moveset.END()
}
