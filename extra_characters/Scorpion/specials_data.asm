// Generated from saved original Scorpion Actions / real source geometry.
scope ScorpionSpecialData {
    constant USP_DURATION(44)
    constant USP_VANISH(12)
    constant USP_REAPPEAR(24)
    constant DSP_DURATION(48)
    constant FLAME_LIFETIME(12)
    constant HEAD_STRUCT_OFFSET(0x918)
    OS.align(4)
    teleport_speed:; float32 96.0
    fall_drift:; float32 0.65
    landing_speed:; float32 1.0
    flame_speed:; float32 24.0
    flame_emissions:; float32 12.0,18.0,24.0
    flame_end:; float32 36.0
    muzzle:; float32 11.3179674,20.9088745,69.0860291
    empty_moveset:
    Moveset.END_HITBOXES()
    Moveset.END()
    USP_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(28)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(16,0,0,18,-4,4,34,1,1,8,0,0,1,25,0,75,45,0,1)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.END()
}
