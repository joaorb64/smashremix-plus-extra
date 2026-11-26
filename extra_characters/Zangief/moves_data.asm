// Generated from saved acquired-mesh Zangief Actions; do not hand edit.
scope ZangiefMovesData {
    constant START_DURATION(28)
    constant GRAB_ON(6)
    constant GRAB_OFF(10)
    constant HOLD_DURATION(64)
    constant LIFT(6)
    constant DROP(24)
    constant LANDED_MIN(24)
    constant LARIAT_DURATION(44)
    constant LARIAT_LAUNCH(5)
    constant HAND_STRUCT_OFFSET(2344)
    constant HEAVY_STRUCT_OFFSET(2396)
    spd_lift:
    float32 0.0,68.0
    spd_drop:
    float32 -85.0
    lariat_lift:
    float32 14.0,76.0
    fall_drift:
    float32 0.6
    landing_speed:
    float32 0.6
    OS.align(4)
    abort_data:
    dw -1,0,361,0,0,20,0
    dw -1,0,361,0,0,20,0
    throw_data:
    dw 0x34,22,80,65,0,70,0
    dw -1,0,361,0,0,20,0
    start_moveset:
    Moveset.THROW_DATA(abort_data)
    Moveset.END_HITBOXES()
    Moveset.WAIT(6)
    Moveset.HITBOX(4,0,0,0,0,150,140,1,0,0,0,0,0,0,0,100,281,0,1)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.END()
    hold_moveset:
    Moveset.THROW_DATA(throw_data)
    Moveset.END_HITBOXES()
    Moveset.END()
    empty_moveset:; dw 0
    lariat_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.HITBOX(6,0,0,0,30,0,232,1,1,4,0,0,1,45,0,35,85,0,1)
    Moveset.HITBOX(10,1,0,0,0,0,150,1,1,4,0,0,1,45,0,35,85,0,1)
    Moveset.HITBOX(16,2,0,0,0,0,150,1,1,4,0,0,1,45,0,35,85,0,1)
    Moveset.WAIT(8)
    Moveset.END_HITBOXES()
    Moveset.WAIT(6)
    Moveset.HITBOX(6,0,0,0,30,0,232,1,1,7,0,0,1,65,0,70,75,0,2)
    Moveset.HITBOX(10,1,0,0,0,0,150,1,1,7,0,0,1,65,0,70,75,0,2)
    Moveset.HITBOX(16,2,0,0,0,0,150,1,1,7,0,0,1,65,0,70,75,0,2)
    Moveset.WAIT(8)
    Moveset.END_HITBOXES()
    Moveset.END()
}
