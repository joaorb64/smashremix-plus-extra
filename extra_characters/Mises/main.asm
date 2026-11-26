// Original suited figure on the native compatibility foundation.
include "./falcon_runtime.asm"
include "./moves_data.asm"
include "./MisesSpecial.asm"
Character.edit_action_parameters(MISES, Action.Idle, File.MISES_ANIM_IDLE, -1, 0x1)
// First original fictional move group; no historical fighting/voice claim.
Character.edit_action_parameters(MISES, 0xE4, File.MISES_ANIM_NSP_GROUND, MisesMovesData.NSP_moveset, 0x1)
Character.edit_action_parameters(MISES, 0xE5, File.MISES_ANIM_NSP_AIR, MisesMovesData.NSP_moveset, 0x1)
Character.edit_action(MISES, 0xE4, 0x12, MisesSpecial.nsp_main_, 0, MisesSpecial.physics_, MisesSpecial.nsp_collision_)
Character.edit_action(MISES, 0xE5, 0x12, MisesSpecial.nsp_main_, 0, MisesSpecial.physics_, MisesSpecial.nsp_collision_)
Character.table_patch_start(ground_nsp, Character.id.MISES, 0x4)
dw MisesSpecial.initial_nsp_ground_
OS.patch_end()
Character.table_patch_start(air_nsp, Character.id.MISES, 0x4)
dw MisesSpecial.initial_nsp_air_
OS.patch_end()
Character.edit_action_parameters(MISES, 0xEB, File.MISES_ANIM_USP_GROUND, MisesMovesData.USP_moveset, 0x1)
Character.edit_action_parameters(MISES, 0xEE, File.MISES_ANIM_USP_AIR, MisesMovesData.USP_moveset, 0x1)
Character.edit_action(MISES, 0xEB, -1, MisesSpecial.usp_main_, 0, MisesSpecial.physics_, MisesSpecial.usp_collision_)
Character.edit_action(MISES, 0xEE, -1, MisesSpecial.usp_main_, 0, MisesSpecial.physics_, MisesSpecial.usp_collision_)
Character.table_patch_start(ground_usp, Character.id.MISES, 0x4)
dw MisesSpecial.initial_usp_ground_
OS.patch_end()
Character.table_patch_start(air_usp, Character.id.MISES, 0x4)
dw MisesSpecial.initial_usp_air_
OS.patch_end()
Character.edit_action_parameters(MISES, Action.FallSpecial, File.MISES_ANIM_FALL_SPECIAL, MisesMovesData.empty_moveset, 0x1)
Character.edit_action_parameters(MISES, Action.LandingSpecial, File.MISES_ANIM_LANDING_SPECIAL, MisesMovesData.empty_moveset, 0x1)
// Down B/A/throws remain explicit native compatibility work for later passes.
