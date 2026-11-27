// Original quiet Sub-Zero challenge; native60 duration/cancel retained.
// No donor VOICE151/hand20,50 swaps, recording, attack or new ice.
scope SubZeroTauntData {
    OS.align(4)
    taunt:
    Moveset.SLOPE_CONTOUR(3)
    Moveset.AFTER(60)
    Moveset.SET_FLAG(1)
    Moveset.END()
}
Character.edit_action_parameters(SUBZERO,0xBD,File.SUBZERO_ANIM_TAUNT,SubZeroTauntData.taunt,0x1)
