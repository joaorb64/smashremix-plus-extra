// Original finite heavy-punch/cleaver jabs and tilts; physical damage.
scope DrMundoAttacksData {
    jab_1:
    Moveset.END_HITBOXES()
    dw 0x58000000 //native motion flag1; third/rapid jab disabled
    Moveset.WAIT(6)
    Moveset.HITBOX(10,0,0,70,-16,-11,99,1,1,5,0,0,1,25,0,45,65,0,2)
    Moveset.WAIT(3)
    Moveset.END_HITBOXES()
    Moveset.WAIT(5)
    dw 0x58000001 //Jab2 enabled only after exact source rest endpoint
    Moveset.END()
    jab_2:
    Moveset.END_HITBOXES()
    dw 0x58000000 //native motion flag1; third/rapid jab disabled
    Moveset.WAIT(10)
    Moveset.HITBOX(16,0,0,-2,-148,-56,276,1,1,9,0,0,1,30,0,80,40,5,2)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.END()
    ftilt_high:
    Moveset.END_HITBOXES()
    Moveset.WAIT(10)
    Moveset.HITBOX(16,0,0,-2,-148,-56,276,1,1,11,0,0,1,30,0,90,50,5,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    ftilt:
    Moveset.END_HITBOXES()
    Moveset.WAIT(10)
    Moveset.HITBOX(16,0,0,-2,-148,-56,276,1,1,11,0,0,1,30,0,90,40,5,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    ftilt_low:
    Moveset.END_HITBOXES()
    Moveset.WAIT(10)
    Moveset.HITBOX(16,0,0,-2,-148,-56,276,1,1,11,0,0,1,30,0,90,30,5,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    utilt:
    Moveset.END_HITBOXES()
    Moveset.WAIT(11)
    Moveset.HITBOX(16,0,0,-2,-148,-56,276,1,1,12,0,0,1,35,0,90,90,5,2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.END()
    dtilt:
    Moveset.END_HITBOXES()
    Moveset.WAIT(9)
    Moveset.HITBOX(16,0,0,-2,-148,-56,276,1,1,9,0,0,1,25,0,75,75,5,2)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.END()
}
