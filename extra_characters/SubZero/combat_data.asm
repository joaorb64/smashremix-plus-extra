// Original physical combat; native charge/autocancel, no new ice/freezing.
scope SubZeroCombatData {
    fsmash_high:
    Moveset.END_HITBOXES()
    Moveset.WAIT(13)
    Moveset.HITBOX(10,0,0,18,-4,2,35,1,1,16,0,0,1,35,0,95,50,0,2)
    Moveset.HITBOX(16,1,0,18,-4,4,34,1,1,16,0,0,1,35,0,95,50,0,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    fsmash:
    Moveset.END_HITBOXES()
    Moveset.WAIT(13)
    Moveset.HITBOX(10,0,0,18,-4,2,35,1,1,16,0,0,1,35,0,95,40,0,2)
    Moveset.HITBOX(16,1,0,18,-4,4,34,1,1,16,0,0,1,35,0,95,40,0,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    fsmash_low:
    Moveset.END_HITBOXES()
    Moveset.WAIT(13)
    Moveset.HITBOX(10,0,0,18,-4,2,35,1,1,16,0,0,1,35,0,95,30,0,2)
    Moveset.HITBOX(16,1,0,18,-4,4,34,1,1,16,0,0,1,35,0,95,30,0,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    usmash:
    Moveset.END_HITBOXES()
    Moveset.WAIT(10)
    Moveset.HITBOX(10,0,0,18,-4,2,35,1,1,13,0,0,1,32,0,90,90,0,2)
    Moveset.HITBOX(16,1,0,18,-4,4,34,1,1,13,0,0,1,32,0,90,90,0,2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.END()
    dsmash:
    Moveset.END_HITBOXES()
    Moveset.WAIT(12)
    Moveset.HITBOX(28,0,0,28,-2,-2,55,1,1,12,0,0,1,25,0,85,35,1,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.WAIT(7)
    Moveset.HITBOX(23,0,0,28,-2,5,55,1,1,12,0,0,1,25,0,85,35,1,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    nair:
    Moveset.END_HITBOXES()
    dw 0x58000000 // native early autocancel
    Moveset.WAIT(3)
    dw 0x58000064 // native finite ordinary landing
    Moveset.WAIT(2)
    Moveset.HITBOX(28,0,0,28,-2,-2,55,1,1,9,0,0,1,20,0,80,50,1,2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.WAIT(12)
    dw 0x58000000 // native late autocancel
    Moveset.END()
    fair:
    Moveset.END_HITBOXES()
    dw 0x58000000 // native early autocancel
    Moveset.WAIT(4)
    dw 0x58000064 // native finite ordinary landing
    Moveset.WAIT(4)
    Moveset.HITBOX(28,0,0,28,-2,-2,55,1,1,11,0,0,1,25,0,85,40,1,2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.WAIT(13)
    dw 0x58000000 // native late autocancel
    Moveset.END()
    bair:
    Moveset.END_HITBOXES()
    dw 0x58000000 // native early autocancel
    Moveset.WAIT(4)
    dw 0x58000064 // native finite ordinary landing
    Moveset.WAIT(3)
    Moveset.HITBOX(23,0,0,28,-2,5,55,1,1,12,0,0,1,25,0,90,35,1,2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.WAIT(14)
    dw 0x58000000 // native late autocancel
    Moveset.END()
    uair:
    Moveset.END_HITBOXES()
    dw 0x58000000 // native early autocancel
    Moveset.WAIT(3)
    dw 0x58000064 // native finite ordinary landing
    Moveset.WAIT(2)
    Moveset.HITBOX(28,0,0,28,-2,-2,55,1,1,10,0,0,1,25,0,85,80,1,2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.WAIT(12)
    dw 0x58000000 // native late autocancel
    Moveset.END()
    dair:
    Moveset.END_HITBOXES()
    dw 0x58000000 // native early autocancel
    Moveset.WAIT(5)
    dw 0x58000064 // native finite ordinary landing
    Moveset.WAIT(5)
    Moveset.HITBOX(28,0,0,28,-2,-2,55,1,1,12,0,0,1,20,0,75,270,1,2)
    Moveset.WAIT(7)
    Moveset.END_HITBOXES()
    Moveset.WAIT(15)
    dw 0x58000000 // native late autocancel
    Moveset.END()
    landing_nair:
    Moveset.END_HITBOXES()
    Moveset.END()
    landing_fair:
    Moveset.END_HITBOXES()
    Moveset.END()
    landing_bair:
    Moveset.END_HITBOXES()
    Moveset.END()
    landing_uair:
    Moveset.END_HITBOXES()
    Moveset.END()
    landing_dair:
    Moveset.END_HITBOXES()
    Moveset.END()
    charge_frames:
    db 9,7,8,0
}
