// Generated from boris.blend and up_special.json. Do not edit.
scope BorisUSPData: {
    constant KEYBOARD_DISPLAY(0x0003E630)
    constant TURN_FRAME(4)
    constant LAUNCH_FRAME(8)
    constant HIT_ON_FRAME(10)
    constant HIT_OFF_FRAME(21)
    constant DURATION(38)
    constant LANDING_LAG_TICKS(24)
    constant LANDING_ANIMATION_FRAMES(11)
    align(4)
    launch_velocity:
    float32 20.0, 92.0
    fall_drift:
    float32 0.72
    landing_speed:
    float32 0.458333333
    align(4)
    moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(4)
    Moveset.SET_FLAG(1)
    Moveset.WAIT(6)
    Moveset.SFX(43)
    Moveset.HITBOX(16, 0, 0, 35, -60, -14, 48, 1, 1, 10, 0, 0, 1, 30, 0, 90, 80, 0, 1)
    Moveset.HITBOX(16, 0, 0, 35, 0, -14, 48, 1, 1, 10, 0, 0, 1, 30, 0, 90, 80, 0, 1)
    Moveset.HITBOX(16, 0, 0, 35, 60, -14, 48, 1, 1, 10, 0, 0, 1, 30, 0, 90, 80, 0, 1)
    Moveset.WAIT(11)
    Moveset.END_HITBOXES()
    Moveset.END()
}
