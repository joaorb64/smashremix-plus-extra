// Acquired source mesh; native common capture/throw SPD and owned lariat.
include "./falcon_runtime.asm"
include "./moves_data.asm"
include "./ZangiefSPD.asm"
include "./ZangiefLariat.asm"
Character.edit_action_parameters(ZANGIEF, Action.Idle, File.ZANGIEF_ANIM_IDLE, -1, 0x1)
Character.edit_action_parameters(ZANGIEF, 0xE4, File.ZANGIEF_ANIM_SPD_START, ZangiefMovesData.start_moveset, 0x1)
Character.edit_action_parameters(ZANGIEF, 0xE5, File.ZANGIEF_ANIM_SPD_AIR_WHIFF, ZangiefMovesData.empty_moveset, 0x1)
Character.edit_action(ZANGIEF, 0xE4, 0x12, ZangiefSPD.start_main_, 0, ZangiefSPD.physics_, ZangiefSPD.start_collision_)
Character.edit_action(ZANGIEF, 0xE5, 0x12, ZangiefSPD.start_main_, 0, ZangiefSPD.physics_, ZangiefSPD.start_collision_)
Character.add_new_action_params(ZANGIEF, ZANGIEF_SPD_HOLD, -1, File.ZANGIEF_ANIM_SPD_HOLD, ZangiefMovesData.hold_moveset, 0x10000001)
Character.add_new_action(ZANGIEF, ZANGIEF_SPD_HOLD, -1, ActionParams.ZANGIEF_SPD_HOLD, 0x12, ZangiefSPD.hold_main_, 0, ZangiefSPD.physics_, ZangiefSPD.hold_collision_)
Character.add_new_action_params(ZANGIEF, ZANGIEF_SPD_RECOVERY, -1, File.ZANGIEF_ANIM_SPD_RECOVERY, ZangiefMovesData.empty_moveset, 0x1)
Character.add_new_action(ZANGIEF, ZANGIEF_SPD_RECOVERY, -1, ActionParams.ZANGIEF_SPD_RECOVERY, 0x12, ZangiefSPD.start_main_, 0, ZangiefSPD.physics_, ZangiefSPD.start_collision_)
Character.edit_action_parameters(ZANGIEF, 0xEB, File.ZANGIEF_ANIM_LARIAT_GROUND, ZangiefMovesData.lariat_moveset, 0x1)
Character.edit_action_parameters(ZANGIEF, 0xEE, File.ZANGIEF_ANIM_LARIAT_AIR, ZangiefMovesData.lariat_moveset, 0x1)
Character.edit_action(ZANGIEF, 0xEB, 0x13, ZangiefLariat.main_, 0, ZangiefSPD.physics_, ZangiefLariat.collision_)
Character.edit_action(ZANGIEF, 0xEE, 0x13, ZangiefLariat.main_, 0, ZangiefSPD.physics_, ZangiefLariat.collision_)
Character.edit_action_parameters(ZANGIEF, 0x3A, File.ZANGIEF_ANIM_FALL_SPECIAL, -1, 0x1)
Character.edit_action_parameters(ZANGIEF, 0x3B, File.ZANGIEF_ANIM_LANDING_SPECIAL, -1, 0x1)
Character.table_patch_start(ground_nsp, Character.id.ZANGIEF, 4)
dw ZangiefSPD.initial_ground_
OS.patch_end()
Character.table_patch_start(air_nsp, Character.id.ZANGIEF, 4)
dw ZangiefSPD.initial_air_
OS.patch_end()
Character.table_patch_start(ground_usp, Character.id.ZANGIEF, 4)
dw ZangiefLariat.ground_
OS.patch_end()
Character.table_patch_start(air_usp, Character.id.ZANGIEF, 4)
dw ZangiefLariat.air_
OS.patch_end()
// Owned original crouch and five wrestling tilts.
include "./tilt_data.asm"
Character.edit_action_parameters(ZANGIEF, 0x1C, File.ZANGIEF_ANIM_CROUCH_DOWN, -1, 0x1)
Character.edit_action_parameters(ZANGIEF, 0x1D, File.ZANGIEF_ANIM_CROUCH_WAIT, -1, 0x1)
Character.edit_action_parameters(ZANGIEF, 0x1E, File.ZANGIEF_ANIM_CROUCH_UP, -1, 0x1)
Character.edit_action_parameters(ZANGIEF, 0xC1, File.ZANGIEF_ANIM_TILT_F_HIGH, ZangiefGroundKitData.tilt_f_high, 0x1)
Character.edit_action_parameters(ZANGIEF, 0xC2, File.ZANGIEF_ANIM_TILT_F_HIGH, ZangiefGroundKitData.tilt_f_high, 0x1)
Character.edit_action_parameters(ZANGIEF, 0xC3, File.ZANGIEF_ANIM_TILT_F, ZangiefGroundKitData.tilt_f, 0x1)
Character.edit_action_parameters(ZANGIEF, 0xC4, File.ZANGIEF_ANIM_TILT_F_LOW, ZangiefGroundKitData.tilt_f_low, 0x1)
Character.edit_action_parameters(ZANGIEF, 0xC5, File.ZANGIEF_ANIM_TILT_F_LOW, ZangiefGroundKitData.tilt_f_low, 0x1)
Character.edit_action_parameters(ZANGIEF, 0xC7, File.ZANGIEF_ANIM_TILT_U, ZangiefGroundKitData.tilt_u, 0x1)
Character.edit_action_parameters(ZANGIEF, 0xC9, File.ZANGIEF_ANIM_TILT_D, ZangiefGroundKitData.tilt_d, 0x1)
