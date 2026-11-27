// Original physical shoulder/forearm check; no ice/freeze/armor.
// Two actual limb volumes share group0 and one finite hit window.
scope SubZeroDashData {
    dash_attack:
    Moveset.END_HITBOXES()
    Moveset.WAIT(9)
    Moveset.HITBOX(14,0,0,51,-2,4,82,1,1,10,0,0,1,25,0,80,50,0,1)
    Moveset.HITBOX(15,1,0,46,-4,-2,69,1,1,10,0,0,1,25,0,80,50,0,1)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.END()
}
// Parameter-only edit: native C0 main/interrupt/physics/map stay exact.
Character.edit_action_parameters(SUBZERO,0xC0,File.SUBZERO_ANIM_DASH_ATTACK,SubZeroDashData.dash_attack,0x40000001)
