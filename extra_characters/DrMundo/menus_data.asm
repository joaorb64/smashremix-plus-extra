// Original quiet classic menu acting; native NULL callbacks remain.
// Slots6..E, hidden resources and gameplay entrances remain separate.
scope DrMundoMenuData {
    OS.align(4)
    quiet:
    Moveset.END()
}
Character.edit_menu_action_parameters(DRMUNDO,0,File.DRMUNDO_ANIM_IDLE,DrMundoMenuData.quiet,0x1)
Character.edit_menu_action_parameters(DRMUNDO,1,File.DRMUNDO_ANIM_MENU_VICTORY_1,DrMundoMenuData.quiet,0x1)
Character.edit_menu_action_parameters(DRMUNDO,2,File.DRMUNDO_ANIM_MENU_VICTORY_2,DrMundoMenuData.quiet,0x1)
Character.edit_menu_action_parameters(DRMUNDO,3,File.DRMUNDO_ANIM_MENU_SELECTED,DrMundoMenuData.quiet,0x1)
Character.edit_menu_action_parameters(DRMUNDO,4,File.DRMUNDO_ANIM_MENU_SELECTED,DrMundoMenuData.quiet,0x1)
Character.edit_menu_action_parameters(DRMUNDO,5,File.DRMUNDO_ANIM_MENU_LOSE,DrMundoMenuData.quiet,0x1)
