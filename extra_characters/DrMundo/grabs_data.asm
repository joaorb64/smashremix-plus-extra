// Original physical free-left-palm search/shove/toss; right cleaver preserved.
scope DrMundoGrabsData {
    grab:
    Moveset.END_HITBOXES()
    Moveset.THROW_DATA(abort_descriptor)
    Moveset.WAIT(10)
    Moveset.HITBOX(10,0,0,70,-16,-11,99,1,1,0,0,0,0,0,0,100,281,0,1)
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
    Moveset.WAIT(20)
    dw 0x5C000001 // native release latch; actor-facing flag1 remains clear
    Moveset.END()
    throw_b:
    Moveset.END_HITBOXES()
    Moveset.THROW_DATA(throw_b_descriptor)
    Moveset.WAIT(22)
    dw 0x5C000002 // native release latch; actor-facing flag1 remains clear
    Moveset.END()
    abort_descriptor:
    dw -1,0,361,0,0,20,0
    dw -1,0,361,0,0,20,0
    throw_f_descriptor:
    dw 0x34,9,50,65,0,40,0
    dw -1,0,361,0,0,20,0 // interrupted native release: no damage
    throw_b_descriptor:
    dw 0x34,10,45,70,0,45,0
    dw -1,0,361,0,0,20,0 // interrupted native release: no damage
}
