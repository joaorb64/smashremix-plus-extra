// Actual MK4 forearm/palm; same group0, one hit per finite window.
scope ScorpionDashData {
    dash_attack:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.SFX(0x002B)
    Moveset.HITBOX(15,0,0,46,-4,-2,69,1,1,10,0,0,1,25,0,80,45,0,1)
    Moveset.HITBOX(16,1,0,18,-4,4,34,1,1,10,0,0,1,25,0,80,45,0,1)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.END()
}
