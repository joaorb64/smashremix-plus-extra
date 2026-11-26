// Own physical rising spear and native common catch/throw events.
scope AchillesRecoveryData {
    empty:
    Moveset.END()
    usp_ground:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.HITBOX(16,0,0,-358,6,-60,46,1,1,10,0,0,1,25,0,85,80,5,2)
    Moveset.HITBOX(16,1,0,-241,1,-43,98,1,1,6,0,0,1,25,0,85,75,5,2)
    Moveset.HITBOX(16,2,0,-66,-5,-13,98,1,1,6,0,0,1,25,0,85,75,5,2)
    Moveset.HITBOX(16,3,0,110,-12,16,98,1,1,6,0,0,1,25,0,85,75,5,2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.END()
    usp_air:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.HITBOX(16,0,0,-358,6,-60,46,1,1,10,0,0,1,25,0,85,80,5,2)
    Moveset.HITBOX(16,1,0,-241,1,-43,98,1,1,6,0,0,1,25,0,85,75,5,2)
    Moveset.HITBOX(16,2,0,-66,-5,-13,98,1,1,6,0,0,1,25,0,85,75,5,2)
    Moveset.HITBOX(16,3,0,110,-12,16,98,1,1,6,0,0,1,25,0,85,75,5,2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.END()
    fall_special:
    Moveset.END_HITBOXES()
    Moveset.END()
    landing_special:
    Moveset.END_HITBOXES()
    Moveset.END()
    grab:
    Moveset.END_HITBOXES()
    Moveset.THROW_DATA(abort_descriptor)
    Moveset.WAIT(6)
    Moveset.HITBOX(10,0,0,-32,-36,10,102,1,1,0,0,0,0,0,0,100,281,0,1)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.END()
    grab_pull:
    Moveset.END_HITBOXES()
    Moveset.THROW_DATA(abort_descriptor)
    Moveset.END()
    grab_wait:
    Moveset.END_HITBOXES()
    Moveset.THROW_DATA(abort_descriptor)
    Moveset.END()
    throw_f:
    Moveset.END_HITBOXES()
    Moveset.THROW_DATA(throw_f_descriptor)
    Moveset.WAIT(16)
    dw 0x5C000001 // native motion flag2: one actual release
    Moveset.END()
    throw_b:
    Moveset.END_HITBOXES()
    Moveset.THROW_DATA(throw_b_descriptor)
    Moveset.WAIT(18)
    dw 0x5C000002 // native motion flag2: one actual release
    Moveset.END()
    abort_descriptor:
    dw -1,0,361,0,0,20,0
    dw -1,0,361,0,0,20,0
    throw_f_descriptor:
    dw 0x34,8,45,85,0,45,0
    dw -1,0,361,0,0,20,0 // native interrupted-capture release: no damage
    throw_b_descriptor:
    dw 0x34,9,45,90,0,45,0
    dw -1,0,361,0,0,20,0 // native interrupted-capture release: no damage
}
