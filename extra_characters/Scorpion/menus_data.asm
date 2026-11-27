// Original quiet menu acting; measured NULL screen callbacks stay native.
// Rows6..E and dynamic appearances remain exact. Never write slotF.
scope ScorpionMenuData {
    OS.align(4)
    quiet:
    Moveset.END()
}
Character.edit_menu_action_parameters(SCORPION,0,File.SCORPION_ANIM_IDLE,ScorpionMenuData.quiet,0x1)
Character.edit_menu_action_parameters(SCORPION,1,File.SCORPION_ANIM_MENU_VICTORY_1,ScorpionMenuData.quiet,0x1)
Character.edit_menu_action_parameters(SCORPION,2,File.SCORPION_ANIM_MENU_VICTORY_2,ScorpionMenuData.quiet,0x1)
Character.edit_menu_action_parameters(SCORPION,3,File.SCORPION_ANIM_MENU_SELECTED,ScorpionMenuData.quiet,0x1)
Character.edit_menu_action_parameters(SCORPION,4,File.SCORPION_ANIM_MENU_SELECTED,ScorpionMenuData.quiet,0x1)
Character.edit_menu_action_parameters(SCORPION,5,File.SCORPION_ANIM_MENU_LOSE,ScorpionMenuData.quiet,0x1)
