// Original physical classic cleaver combat; no heal/armor/passive buff.
scope DrMundoCombatData {
    fsmash_high:
    Moveset.END_HITBOXES()
    Moveset.WAIT(17)
    Moveset.HITBOX(16,0,0,-2,-148,-56,276,1,1,18,0,0,1,38,0,95,50,5,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    fsmash:
    Moveset.END_HITBOXES()
    Moveset.WAIT(17)
    Moveset.HITBOX(16,0,0,-2,-148,-56,276,1,1,18,0,0,1,38,0,95,40,5,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    fsmash_low:
    Moveset.END_HITBOXES()
    Moveset.WAIT(17)
    Moveset.HITBOX(16,0,0,-2,-148,-56,276,1,1,18,0,0,1,38,0,95,30,5,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    usmash:
    Moveset.END_HITBOXES()
    Moveset.WAIT(13)
    Moveset.HITBOX(16,0,0,-2,-148,-56,276,1,1,16,0,0,1,36,0,90,90,5,2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.END()
    dsmash:
    Moveset.END_HITBOXES()
    Moveset.WAIT(15)
    Moveset.HITBOX(16,0,0,-2,-148,-56,276,1,1,14,0,0,1,32,0,85,35,5,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.WAIT(12)
    Moveset.HITBOX(10,0,0,70,-16,-11,99,1,1,14,0,0,1,32,0,85,35,0,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    nair:
    Moveset.END_HITBOXES()
    dw 0x58000000 //native early autocancel
    Moveset.WAIT(4)
    dw 0x58000064 //finite ordinary aerial landing
    Moveset.WAIT(3)
    Moveset.HITBOX(16,0,0,-2,-148,-56,276,1,1,10,0,0,1,25,0,80,50,5,2)
    Moveset.HITBOX(6,1,0,48,22,7,293,1,1,7,0,0,1,25,0,80,50,0,2)
    Moveset.WAIT(7)
    Moveset.END_HITBOXES()
    Moveset.WAIT(15)
    dw 0x58000000 //native late autocancel
    Moveset.END()
    fair:
    Moveset.END_HITBOXES()
    dw 0x58000000 //native early autocancel
    Moveset.WAIT(5)
    dw 0x58000064 //finite ordinary aerial landing
    Moveset.WAIT(6)
    Moveset.HITBOX(16,0,0,-2,-148,-56,276,1,1,13,0,0,1,30,0,90,45,5,2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.WAIT(15)
    dw 0x58000000 //native late autocancel
    Moveset.END()
    bair:
    Moveset.END_HITBOXES()
    dw 0x58000000 //native early autocancel
    Moveset.WAIT(5)
    dw 0x58000064 //finite ordinary aerial landing
    Moveset.WAIT(5)
    Moveset.HITBOX(10,0,0,70,-16,-11,99,1,1,12,0,0,1,30,0,90,40,0,2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.WAIT(16)
    dw 0x58000000 //native late autocancel
    Moveset.END()
    uair:
    Moveset.END_HITBOXES()
    dw 0x58000000 //native early autocancel
    Moveset.WAIT(4)
    dw 0x58000064 //finite ordinary aerial landing
    Moveset.WAIT(3)
    Moveset.HITBOX(16,0,0,-2,-148,-56,276,1,1,11,0,0,1,25,0,85,85,5,2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.WAIT(14)
    dw 0x58000000 //native late autocancel
    Moveset.END()
    dair:
    Moveset.END_HITBOXES()
    dw 0x58000000 //native early autocancel
    Moveset.WAIT(6)
    dw 0x58000064 //finite ordinary aerial landing
    Moveset.WAIT(7)
    Moveset.HITBOX(16,0,0,-2,-148,-56,276,1,1,14,0,0,1,25,0,80,270,5,2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.WAIT(16)
    dw 0x58000000 //native late autocancel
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
    db 11,8,10,0
}
