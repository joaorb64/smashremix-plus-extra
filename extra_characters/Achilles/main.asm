// Actual gamekorp body/textures; owned charge, native shield reflector and anger.
include "./falcon_runtime.asm"
// Appender counts the ten literal add_new_action calls in this file.
// Reject an older/different allocation before writing adjacent native tables.
if Character.ACHILLES_NEW_ACTION_SLOTS != 10 {
    error "Achilles requires exactly ten new charge/recoil action slots"
}
include "./moves_data.asm"
include "./AchillesStrength.asm"
include "./AchillesSpecials.asm"
include "./AchillesAttacks.asm"
include "./AchillesCombat.asm"
include "./AchillesRecovery.asm"
include "./AchillesGrabs.asm"
include "./AchillesIdentity.asm"
Character.edit_action_parameters(ACHILLES, 0xE4, File.ACHILLES_ANIM_SPEAR_WIND_GROUND, AchillesMovesData.empty_moveset, 0x1)
Character.edit_action_parameters(ACHILLES, 0xE5, File.ACHILLES_ANIM_SPEAR_WIND_AIR, AchillesMovesData.empty_moveset, 0x1)
Character.edit_action_parameters(ACHILLES, 0xE6, File.ACHILLES_ANIM_SHIELD_GROUND, AchillesMovesData.empty_moveset, 0x1)
Character.edit_action_parameters(ACHILLES, 0xE7, File.ACHILLES_ANIM_SHIELD_AIR, AchillesMovesData.empty_moveset, 0x1)
Character.edit_action(ACHILLES, 0xE4, 0x12, AchillesSpecials.wind_main_, 0, AchillesSpecials.physics_, AchillesSpecials.collision_)
Character.edit_action(ACHILLES, 0xE5, 0x12, AchillesSpecials.wind_main_, 0, AchillesSpecials.physics_, AchillesSpecials.collision_)
Character.edit_action(ACHILLES, 0xE6, 0x12, AchillesSpecials.shield_main_, 0, AchillesSpecials.physics_, AchillesSpecials.collision_)
Character.edit_action(ACHILLES, 0xE7, 0x12, AchillesSpecials.shield_main_, 0, AchillesSpecials.physics_, AchillesSpecials.collision_)
Character.add_new_action_params(ACHILLES, ACHILLES_SPEAR_HOLD_GROUND, -1, File.ACHILLES_ANIM_SPEAR_HOLD_GROUND, AchillesMovesData.empty_moveset, 0x1)
Character.add_new_action(ACHILLES, ACHILLES_SPEAR_HOLD_GROUND, -1, ActionParams.ACHILLES_SPEAR_HOLD_GROUND, 0x12, AchillesSpecials.hold_main_, 0, AchillesSpecials.physics_, AchillesSpecials.collision_)
Character.add_new_action_params(ACHILLES, ACHILLES_SPEAR_HOLD_AIR, -1, File.ACHILLES_ANIM_SPEAR_HOLD_AIR, AchillesMovesData.empty_moveset, 0x1)
Character.add_new_action(ACHILLES, ACHILLES_SPEAR_HOLD_AIR, -1, ActionParams.ACHILLES_SPEAR_HOLD_AIR, 0x12, AchillesSpecials.hold_main_, 0, AchillesSpecials.physics_, AchillesSpecials.collision_)
Character.add_new_action_params(ACHILLES, ACHILLES_SPEAR_LOW_GROUND, -1, File.ACHILLES_ANIM_SPEAR_RELEASE_GROUND, AchillesMovesData.spear_level_0, 0x1)
Character.add_new_action(ACHILLES, ACHILLES_SPEAR_LOW_GROUND, -1, ActionParams.ACHILLES_SPEAR_LOW_GROUND, 0x12, AchillesSpecials.release_main_, 0, AchillesSpecials.physics_, AchillesSpecials.collision_)
Character.add_new_action_params(ACHILLES, ACHILLES_SPEAR_LOW_AIR, -1, File.ACHILLES_ANIM_SPEAR_RELEASE_AIR, AchillesMovesData.spear_level_0, 0x1)
Character.add_new_action(ACHILLES, ACHILLES_SPEAR_LOW_AIR, -1, ActionParams.ACHILLES_SPEAR_LOW_AIR, 0x12, AchillesSpecials.release_main_, 0, AchillesSpecials.physics_, AchillesSpecials.collision_)
Character.add_new_action_params(ACHILLES, ACHILLES_SPEAR_MIDDLE_GROUND, -1, File.ACHILLES_ANIM_SPEAR_RELEASE_GROUND, AchillesMovesData.spear_level_1, 0x1)
Character.add_new_action(ACHILLES, ACHILLES_SPEAR_MIDDLE_GROUND, -1, ActionParams.ACHILLES_SPEAR_MIDDLE_GROUND, 0x12, AchillesSpecials.release_main_, 0, AchillesSpecials.physics_, AchillesSpecials.collision_)
Character.add_new_action_params(ACHILLES, ACHILLES_SPEAR_MIDDLE_AIR, -1, File.ACHILLES_ANIM_SPEAR_RELEASE_AIR, AchillesMovesData.spear_level_1, 0x1)
Character.add_new_action(ACHILLES, ACHILLES_SPEAR_MIDDLE_AIR, -1, ActionParams.ACHILLES_SPEAR_MIDDLE_AIR, 0x12, AchillesSpecials.release_main_, 0, AchillesSpecials.physics_, AchillesSpecials.collision_)
Character.add_new_action_params(ACHILLES, ACHILLES_SPEAR_FULL_GROUND, -1, File.ACHILLES_ANIM_SPEAR_RELEASE_GROUND, AchillesMovesData.spear_level_2, 0x1)
Character.add_new_action(ACHILLES, ACHILLES_SPEAR_FULL_GROUND, -1, ActionParams.ACHILLES_SPEAR_FULL_GROUND, 0x12, AchillesSpecials.release_main_, 0, AchillesSpecials.physics_, AchillesSpecials.collision_)
Character.add_new_action_params(ACHILLES, ACHILLES_SPEAR_FULL_AIR, -1, File.ACHILLES_ANIM_SPEAR_RELEASE_AIR, AchillesMovesData.spear_level_2, 0x1)
Character.add_new_action(ACHILLES, ACHILLES_SPEAR_FULL_AIR, -1, ActionParams.ACHILLES_SPEAR_FULL_AIR, 0x12, AchillesSpecials.release_main_, 0, AchillesSpecials.physics_, AchillesSpecials.collision_)
Character.add_new_action_params(ACHILLES, ACHILLES_SHIELD_REACT_GROUND, -1, File.ACHILLES_ANIM_SHIELD_REACT_GROUND, AchillesMovesData.empty_moveset, 0x1)
Character.add_new_action(ACHILLES, ACHILLES_SHIELD_REACT_GROUND, -1, ActionParams.ACHILLES_SHIELD_REACT_GROUND, 0x12, AchillesSpecials.shield_main_, 0, AchillesSpecials.physics_, AchillesSpecials.collision_)
Character.add_new_action_params(ACHILLES, ACHILLES_SHIELD_REACT_AIR, -1, File.ACHILLES_ANIM_SHIELD_REACT_AIR, AchillesMovesData.empty_moveset, 0x1)
Character.add_new_action(ACHILLES, ACHILLES_SHIELD_REACT_AIR, -1, ActionParams.ACHILLES_SHIELD_REACT_AIR, 0x12, AchillesSpecials.shield_main_, 0, AchillesSpecials.physics_, AchillesSpecials.collision_)
Character.table_patch_start(ground_nsp, Character.id.ACHILLES, 4)
dw AchillesSpecials.spear_ground_
OS.patch_end()
Character.table_patch_start(air_nsp, Character.id.ACHILLES, 4)
dw AchillesSpecials.spear_air_
OS.patch_end()
Character.table_patch_start(ground_dsp, Character.id.ACHILLES, 4)
dw AchillesSpecials.shield_ground_
OS.patch_end()
Character.table_patch_start(air_dsp, Character.id.ACHILLES, 4)
dw AchillesSpecials.shield_air_
OS.patch_end()
Character.table_patch_start(initial_script, Character.id.ACHILLES, 4)
dw AchillesStrength.initial_script_
OS.patch_end()
Character.table_patch_start(crowd_chant_fgm, Character.id.ACHILLES, 0x2)
dh 0x02B7
OS.patch_end()
