// Original classic-Mundo quiet boast; measured native finite60ticks.
// No donor voice, rumble, model change or gameplay effect.
scope DrMundoTaunt {
    taunt:
    Moveset.AFTER(60)
    Moveset.SET_FLAG(1)
    Moveset.END()
}
Character.edit_action_parameters(DRMUNDO,0xBD,File.DRMUNDO_ANIM_TAUNT,DrMundoTaunt.taunt,0x00000001)
