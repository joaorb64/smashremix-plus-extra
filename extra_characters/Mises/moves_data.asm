// Generated from saved Mises Actions and actual packed book geometry.
// Fictional original game design; no historical move/voice claim.
scope MisesMovesData {
    constant NSP_DURATION(36)
    constant NSP_HIT_1_ON(12)
    constant NSP_HIT_1_OFF(16)
    constant USP_DURATION(38)
    constant USP_LAUNCH(6)
    constant BOOK_JOINT(10)
    constant BOOK_RADIUS(64)
    constant BOOK_X(-8)
    constant BOOK_Y(-8)
    constant BOOK_Z(14)
    constant BOOK_DAMAGE(6)
    constant LANDING_LAG_TICKS(18)
    align(4)
    launch_velocity:
    float32 8.0, 70.0
    fall_drift:
    float32 0.65
    landing_speed:
    float32 1.0
    align(4)
    empty_moveset:
    Moveset.END_HITBOXES()
    Moveset.END()
    NSP_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(12)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(10, 0, 0, -8, -8, 14, 64, 1, 1, 6, 0, 0, 1, 25, 0, 70, 40, 0, 1)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.END()
    USP_moveset:
    Moveset.END_HITBOXES()
    Moveset.END()
}
