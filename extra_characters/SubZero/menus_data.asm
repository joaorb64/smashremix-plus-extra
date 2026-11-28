// Original quiet Sub-Zero menu acting; native demo lifecycle retained.
// Preserve15 rows, selected4/alias3, NULL callbacks and unrelated6..E.
// No donor FGM0x161/162/159, extra callback or appearance-root rewrite.
scope SubZeroMenuData {
    OS.align(4)
    quiet:
    Moveset.END()
}
Character.edit_menu_action_parameters(SUBZERO,0,File.SUBZERO_ANIM_MENU_WAIT,SubZeroMenuData.quiet,0x1)
Character.edit_menu_action_parameters(SUBZERO,1,File.SUBZERO_ANIM_MENU_WIN1,SubZeroMenuData.quiet,0x1)
Character.edit_menu_action_parameters(SUBZERO,2,File.SUBZERO_ANIM_MENU_WIN2,SubZeroMenuData.quiet,0x1)
Character.edit_menu_action_parameters(SUBZERO,3,File.SUBZERO_ANIM_MENU_WIN3,SubZeroMenuData.quiet,0x1)
Character.edit_menu_action_parameters(SUBZERO,4,File.SUBZERO_ANIM_MENU_WIN3,SubZeroMenuData.quiet,0x1)
Character.edit_menu_action_parameters(SUBZERO,5,File.SUBZERO_ANIM_MENU_LOSE,SubZeroMenuData.quiet,0x1)
