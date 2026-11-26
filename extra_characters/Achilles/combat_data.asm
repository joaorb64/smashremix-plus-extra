// Own physical spear smashes/aerials; actual native landing/autocancel flags.
scope AchillesCombatData {
    fsmash_high:
    Moveset.END_HITBOXES()
    Moveset.WAIT(14)
    Moveset.HITBOX(16,0,0,-358,6,-60,46,1,1,16,0,0,1,32,0,95,45,5,2)
    Moveset.HITBOX(16,1,0,-241,1,-43,98,1,1,10,0,0,1,32,0,95,45,5,2)
    Moveset.HITBOX(16,2,0,-66,-5,-13,98,1,1,10,0,0,1,32,0,95,45,5,2)
    Moveset.HITBOX(16,3,0,110,-12,16,98,1,1,10,0,0,1,32,0,95,45,5,2)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.END()
    fsmash:
    Moveset.END_HITBOXES()
    Moveset.WAIT(14)
    Moveset.HITBOX(16,0,0,-358,6,-60,46,1,1,16,0,0,1,32,0,95,40,5,2)
    Moveset.HITBOX(16,1,0,-241,1,-43,98,1,1,10,0,0,1,32,0,95,40,5,2)
    Moveset.HITBOX(16,2,0,-66,-5,-13,98,1,1,10,0,0,1,32,0,95,40,5,2)
    Moveset.HITBOX(16,3,0,110,-12,16,98,1,1,10,0,0,1,32,0,95,40,5,2)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.END()
    fsmash_low:
    Moveset.END_HITBOXES()
    Moveset.WAIT(14)
    Moveset.HITBOX(16,0,0,-358,6,-60,46,1,1,16,0,0,1,32,0,95,30,5,2)
    Moveset.HITBOX(16,1,0,-241,1,-43,98,1,1,10,0,0,1,32,0,95,30,5,2)
    Moveset.HITBOX(16,2,0,-66,-5,-13,98,1,1,10,0,0,1,32,0,95,30,5,2)
    Moveset.HITBOX(16,3,0,110,-12,16,98,1,1,10,0,0,1,32,0,95,30,5,2)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.END()
    usmash:
    Moveset.END_HITBOXES()
    Moveset.WAIT(12)
    Moveset.HITBOX(16,0,0,-358,6,-60,46,1,1,14,0,0,1,32,0,95,90,5,2)
    Moveset.HITBOX(16,1,0,-241,1,-43,98,1,1,9,0,0,1,32,0,95,90,5,2)
    Moveset.HITBOX(16,2,0,-66,-5,-13,98,1,1,9,0,0,1,32,0,95,90,5,2)
    Moveset.HITBOX(16,3,0,110,-12,16,98,1,1,9,0,0,1,32,0,95,90,5,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    dsmash:
    Moveset.END_HITBOXES()
    Moveset.WAIT(14)
    Moveset.HITBOX(16,0,0,-358,6,-60,46,1,1,12,0,0,1,25,0,90,35,5,2)
    Moveset.HITBOX(16,1,0,-241,1,-43,98,1,1,8,0,0,1,25,0,90,35,5,2)
    Moveset.HITBOX(16,2,0,-66,-5,-13,98,1,1,8,0,0,1,25,0,90,35,5,2)
    Moveset.HITBOX(16,3,0,110,-12,16,98,1,1,8,0,0,1,25,0,90,35,5,2)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.WAIT(10)
    Moveset.HITBOX(16,0,0,-358,6,-60,46,1,1,12,0,0,1,25,0,90,35,5,2)
    Moveset.HITBOX(16,1,0,-241,1,-43,98,1,1,8,0,0,1,25,0,90,35,5,2)
    Moveset.HITBOX(16,2,0,-66,-5,-13,98,1,1,8,0,0,1,25,0,90,35,5,2)
    Moveset.HITBOX(16,3,0,110,-12,16,98,1,1,8,0,0,1,25,0,90,35,5,2)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.END()
    nair:
    Moveset.END_HITBOXES()
    dw 0x58000000 // native motion flag1 starts in autocancel
    Moveset.WAIT(4)
    dw 0x58000064 //100: ordinary native landing, own finite animation
    Moveset.WAIT(2)
    Moveset.HITBOX(16,0,0,-358,6,-60,46,1,1,9,0,0,1,20,0,85,50,5,2)
    Moveset.HITBOX(16,1,0,-241,1,-43,98,1,1,6,0,0,1,20,0,85,50,5,2)
    Moveset.HITBOX(16,2,0,-66,-5,-13,98,1,1,6,0,0,1,20,0,85,50,5,2)
    Moveset.HITBOX(16,3,0,110,-12,16,98,1,1,6,0,0,1,20,0,85,50,5,2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.WAIT(12)
    dw 0x58000000 // late native autocancel
    Moveset.END()
    fair:
    Moveset.END_HITBOXES()
    dw 0x58000000 // native motion flag1 starts in autocancel
    Moveset.WAIT(4)
    dw 0x58000064 //100: ordinary native landing, own finite animation
    Moveset.WAIT(4)
    Moveset.HITBOX(16,0,0,-358,6,-60,46,1,1,11,0,0,1,24,0,90,40,5,2)
    Moveset.HITBOX(16,1,0,-241,1,-43,98,1,1,7,0,0,1,24,0,90,40,5,2)
    Moveset.HITBOX(16,2,0,-66,-5,-13,98,1,1,7,0,0,1,24,0,90,40,5,2)
    Moveset.HITBOX(16,3,0,110,-12,16,98,1,1,7,0,0,1,24,0,90,40,5,2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.WAIT(14)
    dw 0x58000000 // late native autocancel
    Moveset.END()
    bair:
    Moveset.END_HITBOXES()
    dw 0x58000000 // native motion flag1 starts in autocancel
    Moveset.WAIT(4)
    dw 0x58000064 //100: ordinary native landing, own finite animation
    Moveset.WAIT(5)
    Moveset.HITBOX(16,0,0,-358,6,-60,46,1,1,12,0,0,1,25,0,95,35,5,2)
    Moveset.HITBOX(16,1,0,-241,1,-43,98,1,1,8,0,0,1,25,0,95,35,5,2)
    Moveset.HITBOX(16,2,0,-66,-5,-13,98,1,1,8,0,0,1,25,0,95,35,5,2)
    Moveset.HITBOX(16,3,0,110,-12,16,98,1,1,8,0,0,1,25,0,95,35,5,2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.WAIT(15)
    dw 0x58000000 // late native autocancel
    Moveset.END()
    uair:
    Moveset.END_HITBOXES()
    dw 0x58000000 // native motion flag1 starts in autocancel
    Moveset.WAIT(3)
    dw 0x58000064 //100: ordinary native landing, own finite animation
    Moveset.WAIT(3)
    Moveset.HITBOX(16,0,0,-358,6,-60,46,1,1,9,0,0,1,22,0,90,85,5,2)
    Moveset.HITBOX(16,1,0,-241,1,-43,98,1,1,6,0,0,1,22,0,90,85,5,2)
    Moveset.HITBOX(16,2,0,-66,-5,-13,98,1,1,6,0,0,1,22,0,90,85,5,2)
    Moveset.HITBOX(16,3,0,110,-12,16,98,1,1,6,0,0,1,22,0,90,85,5,2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.WAIT(13)
    dw 0x58000000 // late native autocancel
    Moveset.END()
    dair:
    Moveset.END_HITBOXES()
    dw 0x58000000 // native motion flag1 starts in autocancel
    Moveset.WAIT(6)
    dw 0x58000064 //100: ordinary native landing, own finite animation
    Moveset.WAIT(4)
    Moveset.HITBOX(16,0,0,-358,6,-60,46,1,1,12,0,0,1,20,0,75,270,5,2)
    Moveset.HITBOX(16,1,0,-241,1,-43,98,1,1,8,0,0,1,20,0,75,70,5,2)
    Moveset.HITBOX(16,2,0,-66,-5,-13,98,1,1,8,0,0,1,20,0,75,70,5,2)
    Moveset.HITBOX(16,3,0,110,-12,16,98,1,1,8,0,0,1,20,0,75,70,5,2)
    Moveset.WAIT(7)
    Moveset.END_HITBOXES()
    Moveset.WAIT(17)
    dw 0x58000000 // late native autocancel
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
}
