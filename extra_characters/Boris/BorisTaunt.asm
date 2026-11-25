// Boris owns the taunt voice and cancel timing. Native taunt entry, animation
// completion, grounded physics and collision callbacks remain unchanged.
scope BorisTaunt {
    moveset:
    dw 0xBC000003                    // native ground slope contouring
    Moveset.AFTER(BorisTauntData.VOICE_START)
    Moveset.VOICE_2(Boris.FGM.I_AM_INVINCIBLE)
    Moveset.AFTER(BorisTauntData.VOICE_END)
    Moveset.SET_FLAG(1)               // native taunt shield/grab cancel window
    Moveset.END()
}
