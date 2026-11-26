// Original physical cleaver-leading Smash recovery, not a League ability.
scope DrMundoRecoveryData {
    usp_ground:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.HITBOX(16,0,0,-2,-148,-56,276,1,1,11,0,0,1,30,0,85,80,5,2)
    Moveset.HITBOX(6,1,0,48,22,7,293,1,1,7,0,0,1,30,0,85,80,0,2)
    Moveset.WAIT(10)
    Moveset.END_HITBOXES()
    Moveset.END()
    usp_air:
    Moveset.END_HITBOXES()
    Moveset.WAIT(8)
    Moveset.HITBOX(16,0,0,-2,-148,-56,276,1,1,11,0,0,1,30,0,85,80,5,2)
    Moveset.HITBOX(6,1,0,48,22,7,293,1,1,7,0,0,1,30,0,85,80,0,2)
    Moveset.WAIT(10)
    Moveset.END_HITBOXES()
    Moveset.END()
    fall_special:
    Moveset.END_HITBOXES()
    Moveset.END()
    landing_special:
    Moveset.END_HITBOXES()
    Moveset.END()
    rise_velocity:
    float32 11.0,58.0
    fall_drift:
    float32 0.55
    landing_speed:
    float32 1.0
}
