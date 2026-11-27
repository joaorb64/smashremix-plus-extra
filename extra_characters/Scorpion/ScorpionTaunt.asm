// Original closed-fist challenge; preserve measured native60-clock/flag60.
// Existing nonloop voice only; no donor hand swap, attack or status hook.
scope ScorpionTaunt {
    OS.align(4)
    taunt:
    Moveset.SLOPE_CONTOUR(3)
    Moveset.AFTER(12)
    Moveset.VOICE(Scorpion.FGM.GET_OVER_HERE)
    Moveset.AFTER(60)
    Moveset.SET_FLAG(1)
    Moveset.END()
}
Character.edit_action_parameters(SCORPION,0xBD,File.SCORPION_ANIM_TAUNT,ScorpionTaunt.taunt,0x1)
