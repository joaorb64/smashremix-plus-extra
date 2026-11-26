// Generated actual packed Achilles weapon bounds and saved own Action timing.
scope AchillesMovesData {
    constant WIND_DURATION(12)
    constant MAX_CHARGE(60)
    constant RELEASE_DURATION(32)
    constant SHIELD_DURATION(42)
    constant REFLECT_ON(6)
    constant REFLECT_OFF(26)
    constant REACT_DURATION(16)
    constant REACT_OFF(8)
    constant CHARGE_MIDDLE(30)
    constant CHARGE_FULL(60)
    constant ANGER_FIRST(50)
    constant ANGER_SECOND(100)
    constant ANGER_THIRD(150)
    multipliers:
    float32 1.0,1.1,1.2,1.3
    anger_colors:
    dw 0xE0140A00,0xE0140A26,0xE0140A4C,0xE0140A73
    empty_moveset:; dw 0
    OS.align(4)
    shield_reflector:
    dh 0,Reflect.reflect_type.NONE
    dw 10
    float32 -32,-36,10
    float32 97,97,97
    dw 80 // finite native reflector overload threshold; physical vulnerability unchanged
    spear_level_0:
    Moveset.END_HITBOXES()
    Moveset.WAIT(6)
    Moveset.HITBOX(16,0,0,-358,6,-60,46,1,1,10,0,0,1,35,0,75,35,0,2)
    Moveset.HITBOX(16,1,0,-241,1,-43,98,1,1,6,0,0,1,35,0,75,35,0,2)
    Moveset.HITBOX(16,2,0,-66,-5,-13,98,1,1,6,0,0,1,35,0,75,35,0,2)
    Moveset.HITBOX(16,3,0,110,-12,16,98,1,1,6,0,0,1,35,0,75,35,0,2)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.END()
    spear_level_1:
    Moveset.END_HITBOXES()
    Moveset.WAIT(6)
    Moveset.HITBOX(16,0,0,-358,6,-60,46,1,1,15,0,0,1,35,0,75,35,0,2)
    Moveset.HITBOX(16,1,0,-241,1,-43,98,1,1,9,0,0,1,35,0,75,35,0,2)
    Moveset.HITBOX(16,2,0,-66,-5,-13,98,1,1,9,0,0,1,35,0,75,35,0,2)
    Moveset.HITBOX(16,3,0,110,-12,16,98,1,1,9,0,0,1,35,0,75,35,0,2)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.END()
    spear_level_2:
    Moveset.END_HITBOXES()
    Moveset.WAIT(6)
    Moveset.HITBOX(16,0,0,-358,6,-60,46,1,1,20,0,0,1,35,0,75,35,0,2)
    Moveset.HITBOX(16,1,0,-241,1,-43,98,1,1,12,0,0,1,35,0,75,35,0,2)
    Moveset.HITBOX(16,2,0,-66,-5,-13,98,1,1,12,0,0,1,35,0,75,35,0,2)
    Moveset.HITBOX(16,3,0,110,-12,16,98,1,1,12,0,0,1,35,0,75,35,0,2)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.END()
}
