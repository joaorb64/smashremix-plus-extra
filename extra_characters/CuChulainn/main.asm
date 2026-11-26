// Owned physical Gae Bulg, two-horse mounted charge and Cruadin recovery.
include "./falcon_runtime.asm"
include "./moves_data.asm"
include "./CuSpecials.asm"
include "./CuSpear.asm"
include "./CuVehicle.asm"
Character.edit_action_parameters(CUCHULAINN, Action.Idle, File.CUCHULAINN_ANIM_IDLE, -1, 0x1)
Character.edit_action_parameters(CUCHULAINN, 0xE4, File.CUCHULAINN_ANIM_SPEAR_GROUND, CuMovesData.empty_moveset, 0x1)
Character.edit_action_parameters(CUCHULAINN, 0xE5, File.CUCHULAINN_ANIM_SPEAR_AIR, CuMovesData.empty_moveset, 0x1)
Character.edit_action(CUCHULAINN, 0xE4, 0x12, CuSpecials.spear_main_, 0, CuSpecials.physics_, CuSpecials.collision_)
Character.edit_action(CUCHULAINN, 0xE5, 0x12, CuSpecials.spear_main_, 0, CuSpecials.physics_, CuSpecials.collision_)
Character.edit_action_parameters(CUCHULAINN, 0xE6, File.CUCHULAINN_ANIM_MOUNT_START, CuMovesData.empty_moveset, 0x1)
Character.edit_action_parameters(CUCHULAINN, 0xE7, File.CUCHULAINN_ANIM_MOUNT_AIR_WHIFF, CuMovesData.empty_moveset, 0x1)
Character.edit_action(CUCHULAINN, 0xE6, 0x12, CuSpecials.mount_main_, 0, CuSpecials.mount_physics_, CuSpecials.mount_collision_)
Character.edit_action(CUCHULAINN, 0xE7, 0x12, CuSpecials.mount_main_, 0, CuSpecials.mount_physics_, CuSpecials.mount_collision_)
Character.add_new_action_params(CUCHULAINN, CUCHULAINN_MOUNT_RUN, -1, File.CUCHULAINN_ANIM_MOUNT_RUN, CuMovesData.charge_moveset, 0x1)
Character.add_new_action(CUCHULAINN, CUCHULAINN_MOUNT_RUN, -1, ActionParams.CUCHULAINN_MOUNT_RUN, 0x12, CuSpecials.mount_main_, 0, CuSpecials.mount_physics_, CuSpecials.mount_collision_)
Character.add_new_action_params(CUCHULAINN, CUCHULAINN_MOUNT_END, -1, File.CUCHULAINN_ANIM_MOUNT_END, CuMovesData.empty_moveset, 0x1)
Character.add_new_action(CUCHULAINN, CUCHULAINN_MOUNT_END, -1, ActionParams.CUCHULAINN_MOUNT_END, 0x12, CuSpecials.mount_main_, 0, CuSpecials.physics_, CuSpecials.mount_collision_)
Character.add_new_action_params(CUCHULAINN, CUCHULAINN_MOUNT_END_AIR, -1, File.CUCHULAINN_ANIM_MOUNT_END_AIR, CuMovesData.empty_moveset, 0x1)
Character.add_new_action(CUCHULAINN, CUCHULAINN_MOUNT_END_AIR, -1, ActionParams.CUCHULAINN_MOUNT_END_AIR, 0x12, CuSpecials.mount_main_, 0, CuSpecials.physics_, CuSpecials.mount_collision_)
Character.edit_action_parameters(CUCHULAINN, 0xEB, File.CUCHULAINN_ANIM_SWORD_GROUND, CuMovesData.sword_moveset, 0x1)
Character.edit_action_parameters(CUCHULAINN, 0xEE, File.CUCHULAINN_ANIM_SWORD_AIR, CuMovesData.sword_moveset, 0x1)
Character.edit_action(CUCHULAINN, 0xEB, 0x13, CuSpecials.sword_main_, 0, CuSpecials.physics_, CuSpecials.sword_collision_)
Character.edit_action(CUCHULAINN, 0xEE, 0x13, CuSpecials.sword_main_, 0, CuSpecials.physics_, CuSpecials.sword_collision_)
Character.edit_action_parameters(CUCHULAINN, 0x3A, File.CUCHULAINN_ANIM_FALL_SPECIAL, -1, 0x1)
Character.edit_action_parameters(CUCHULAINN, 0x3B, File.CUCHULAINN_ANIM_LANDING_SPECIAL, -1, 0x1)
Character.table_patch_start(ground_nsp, Character.id.CUCHULAINN, 4)
dw CuSpecials.spear_ground_
OS.patch_end()
Character.table_patch_start(air_nsp, Character.id.CUCHULAINN, 4)
dw CuSpecials.spear_air_
OS.patch_end()
Character.table_patch_start(ground_dsp, Character.id.CUCHULAINN, 4)
dw CuSpecials.mount_ground_
OS.patch_end()
Character.table_patch_start(air_dsp, Character.id.CUCHULAINN, 4)
dw CuSpecials.mount_air_
OS.patch_end()
Character.table_patch_start(ground_usp, Character.id.CUCHULAINN, 4)
dw CuSpecials.sword_ground_
OS.patch_end()
Character.table_patch_start(air_usp, Character.id.CUCHULAINN, 4)
dw CuSpecials.sword_air_
OS.patch_end()
Character.table_patch_start(initial_script, Character.id.CUCHULAINN, 4)
dw CuSpecials.initial_script_
OS.patch_end()
