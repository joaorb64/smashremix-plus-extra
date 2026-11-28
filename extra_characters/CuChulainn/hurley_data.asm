// Original finite Cu A pass; actual V6 weapon geometry, not extracted game motion.
// Native NONE1 reflector; original damage/KB/resistance are reversible first-pass tuning.
scope CuHurleyData {
    constant SHOW(3)
    constant HIDE(27)
    constant REFLECT_ON(9)
    constant REFLECT_OFF(14)
    OS.align(4)
    head_reflector:
    dh 0,Reflect.reflect_type.NONE
    dw 16
    float32 -209.0611572265625,24.471866607666016,-32.135562896728516
    float32 57.11652374267578,48.90065002441406,21.694049835205078
    dw 24
    hurley_high:
    Moveset.END_HITBOXES()
    Moveset.WAIT(9)
    Moveset.HITBOX(16,0,0,-209,24,-32,52,1,1,12,0,0,1,35,0,75,60,0,2)
    Moveset.HITBOX(16,1,0,-156,4,-28,46,1,1,8,0,0,1,35,0,75,60,0,2)
    Moveset.HITBOX(16,2,0,-82,-2,-13,46,1,1,8,0,0,1,35,0,75,60,0,2)
    Moveset.HITBOX(16,3,0,-7,-6,2,46,1,1,8,0,0,1,35,0,75,60,0,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    hurley_mid:
    Moveset.END_HITBOXES()
    Moveset.WAIT(9)
    Moveset.HITBOX(16,0,0,-209,24,-32,52,1,1,12,0,0,1,35,0,75,45,0,2)
    Moveset.HITBOX(16,1,0,-156,4,-28,46,1,1,8,0,0,1,35,0,75,45,0,2)
    Moveset.HITBOX(16,2,0,-82,-2,-13,46,1,1,8,0,0,1,35,0,75,45,0,2)
    Moveset.HITBOX(16,3,0,-7,-6,2,46,1,1,8,0,0,1,35,0,75,45,0,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    hurley_low:
    Moveset.END_HITBOXES()
    Moveset.WAIT(9)
    Moveset.HITBOX(16,0,0,-209,24,-32,52,1,1,12,0,0,1,35,0,75,30,0,2)
    Moveset.HITBOX(16,1,0,-156,4,-28,46,1,1,8,0,0,1,35,0,75,30,0,2)
    Moveset.HITBOX(16,2,0,-82,-2,-13,46,1,1,8,0,0,1,35,0,75,30,0,2)
    Moveset.HITBOX(16,3,0,-7,-6,2,46,1,1,8,0,0,1,35,0,75,30,0,2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.END()
    spear_up_tilt:
    Moveset.END_HITBOXES()
    Moveset.WAIT(12)
    Moveset.HITBOX(16,0,0,-412,10,-70,52,1,1,12,0,0,1,40,0,80,85,0,2)
    Moveset.HITBOX(16,1,0,-283,4,-45,118,1,1,8,0,0,1,40,0,80,85,0,2)
    Moveset.HITBOX(16,2,0,-70,-3,-14,118,1,1,8,0,0,1,40,0,80,85,0,2)
    Moveset.HITBOX(16,3,0,142,-10,17,118,1,1,8,0,0,1,40,0,80,85,0,2)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.END()
}
