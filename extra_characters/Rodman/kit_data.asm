// Original quiet physical basketball kit; no Hangtime motion/audio claim.
// CHAIN markers queue input only. 58000001 permits the neutral endpoint handoff.
scope RodmanKitData {
    boxout_ground:
    Moveset.END_HITBOXES()
    dw 0x58000000 // clear terminal-ready flag1 at frame0
    Moveset.WAIT(11)
    Moveset.HITBOX(9,0,0,53,0,0,63,1,1,10,0,0,1,40,0,70,65,0,1)
    Moveset.HITBOX(10,1,0,17,0,0,28,1,1,10,0,0,1,40,0,70,65,0,1)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.WAIT(28)
    dw 0x58000001 // exact source neutral endpoint; no early combo branch
    Moveset.END()
    boxout_air:
    Moveset.END_HITBOXES()
    dw 0x58000000 // clear terminal-ready flag1 at frame0
    Moveset.WAIT(11)
    Moveset.HITBOX(9,0,0,53,0,0,63,1,1,10,0,0,1,40,0,70,65,0,1)
    Moveset.HITBOX(10,1,0,17,0,0,28,1,1,10,0,0,1,40,0,70,65,0,1)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.WAIT(28)
    dw 0x58000001 // exact source neutral endpoint; no early combo branch
    Moveset.END()
    jab_1:
    Moveset.END_HITBOXES()
    dw 0x58000000 // clear terminal-ready flag1 at frame0
    Moveset.WAIT(6)
    Moveset.HITBOX(10,0,0,17,0,0,28,1,1,3,0,0,1,12,0,35,70,0,1)
    Moveset.WAIT(3)
    Moveset.END_HITBOXES()
    Moveset.WAIT(9)
    dw 0x58000001 // exact source neutral endpoint; no early combo branch
    Moveset.END()
    jab_2:
    Moveset.END_HITBOXES()
    dw 0x58000000 // clear terminal-ready flag1 at frame0
    Moveset.WAIT(7)
    Moveset.HITBOX(16,0,0,-4,-29,-11,65,1,1,3,0,0,1,12,0,35,60,0,1)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.WAIT(11)
    dw 0x58000001 // exact source neutral endpoint; no early combo branch
    Moveset.END()
    jab_3:
    Moveset.END_HITBOXES()
    dw 0x58000000 // clear terminal-ready flag1 at frame0
    Moveset.WAIT(10)
    Moveset.HITBOX(10,0,0,17,0,0,28,1,1,6,0,0,1,30,0,75,40,0,1)
    Moveset.HITBOX(16,1,0,-4,-29,-11,65,1,1,6,0,0,1,30,0,75,40,0,1)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.WAIT(16)
    dw 0x58000001 // exact source neutral endpoint; no early combo branch
    Moveset.END()
    inactive:
    Moveset.END_HITBOXES()
    Moveset.END()
}
