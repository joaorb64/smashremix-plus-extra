// Unbound original physical catch/F+B toss events; real native capture required.
scope SubZeroGrabsData {
    grab:
    Moveset.END_HITBOXES()
    Moveset.THROW_DATA(abort_descriptor)
    Moveset.WAIT(7)
    Moveset.HITBOX(16,0,0,18,-4,4,34,1,1,0,0,0,0,0,0,100,281,0,1)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.END()
    grab_pull:
    Moveset.END_HITBOXES()
    Moveset.THROW_DATA(abort_descriptor)
    Moveset.END()
    throw_f:
    Moveset.END_HITBOXES()
    Moveset.THROW_DATA(throw_f_descriptor)
    Moveset.WAIT(16)
    dw 0x5C000001 // native release latch; no actor-facing flag1
    Moveset.END()
    throw_b:
    Moveset.END_HITBOXES()
    Moveset.THROW_DATA(throw_b_descriptor)
    Moveset.WAIT(18)
    dw 0x5C000002 // native release latch; no actor-facing flag1
    Moveset.END()
    abort_descriptor:
    dw -1,0,361,0,0,20,0
    dw -1,0,361,0,0,20,0
    throw_f_descriptor:
    dw 0x34,8,45,85,0,45,0
    dw -1,0,361,0,0,20,0 // interrupted native release: no damage
    throw_b_descriptor:
    dw 0x34,9,45,90,0,45,0
    dw -1,0,361,0,0,20,0 // interrupted native release: no damage
}
