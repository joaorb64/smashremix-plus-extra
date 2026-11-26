// Original finite physical punch/kick normals; no added ice/freeze.
scope SubZeroAttacksData {
    jab_1:
    Moveset.END_HITBOXES()
    dw 0x58000000 // native motion flag1; finite two-punch chain
    Moveset.WAIT(4)
    Moveset.HITBOX(10,0,0,18,-4,2,35,1,1,3,0,0,1,20,0,45,65,0,2)
    Moveset.WAIT(3)
    Moveset.END_HITBOXES()
    Moveset.WAIT(4)
    dw 0x58000001 // second punch after source rest endpoint
    Moveset.END()
    jab_2:
    Moveset.END_HITBOXES()
    dw 0x58000000 // native motion flag1; finite two-punch chain
    Moveset.WAIT(7)
    Moveset.HITBOX(16,0,0,18,-4,4,34,1,1,5,0,0,1,25,0,70,45,0,2)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.END()
    ftilt_high:
    Moveset.END_HITBOXES()
    Moveset.WAIT(10)
    Moveset.HITBOX(28,0,0,28,-2,-2,55,1,1,9,0,0,1,30,0,85,55,1,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    ftilt:
    Moveset.END_HITBOXES()
    Moveset.WAIT(10)
    Moveset.HITBOX(28,0,0,28,-2,-2,55,1,1,9,0,0,1,30,0,85,40,1,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    ftilt_low:
    Moveset.END_HITBOXES()
    Moveset.WAIT(10)
    Moveset.HITBOX(28,0,0,28,-2,-2,55,1,1,9,0,0,1,30,0,85,30,1,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    utilt:
    Moveset.END_HITBOXES()
    Moveset.WAIT(11)
    Moveset.HITBOX(16,0,0,18,-4,4,34,1,1,12,0,0,1,35,0,90,90,0,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    dtilt:
    Moveset.END_HITBOXES()
    Moveset.WAIT(9)
    Moveset.HITBOX(28,0,0,28,-2,-2,55,1,1,8,0,0,1,25,0,70,70,1,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
}
