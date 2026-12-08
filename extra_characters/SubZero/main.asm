// Original model with the owned ground/air ice-shot cast and projectile.
include "./falcon_runtime.asm"
include "./moves_data.asm"
include "./SubZeroIce.asm"
include "./SubZeroSpecials.asm"
include "./SubZeroAttacks.asm"
include "./SubZeroCombat.asm"
include "./SubZeroGrabs.asm"
include "./dash_data.asm"
include "./motions_data.asm"
include "./air_data.asm"
include "./taunt_data.asm"
include "./menus_data.asm"
Character.edit_action_parameters(SUBZERO, Action.Idle, File.SUBZERO_ANIM_IDLE, -1, 0x1)
Character.edit_action_parameters(SUBZERO, 0xE4, File.SUBZERO_ANIM_ICE_SHOT_GROUND, SubZeroIce.empty_moveset, 0x1)
Character.edit_action_parameters(SUBZERO, 0xE5, File.SUBZERO_ANIM_ICE_SHOT_AIR, SubZeroIce.empty_moveset, 0x1)
Character.edit_action(SUBZERO, 0xE4, 0x12, SubZeroIce.main_, 0, SubZeroIce.physics_, SubZeroIce.collision_)
Character.edit_action(SUBZERO, 0xE5, 0x12, SubZeroIce.main_, 0, SubZeroIce.physics_, SubZeroIce.collision_)
Character.table_patch_start(ground_nsp, Character.id.SUBZERO, 4)
dw SubZeroIce.initial_ground_
OS.patch_end()
Character.table_patch_start(air_nsp, Character.id.SUBZERO, 4)
dw SubZeroIce.initial_air_
OS.patch_end()

// Private low-ready source62 entry. Native common entry yaw/Wait cleanup retained.
include "./SubZeroEntryLowReady.asm"
Character.table_patch_start(entry_action, Character.id.SUBZERO, 0x8)
dw 0xE0, 0xE1
OS.patch_end()
Character.table_patch_start(entry_script, Character.id.SUBZERO, 0x4)
dw 0x8013DD68
OS.patch_end()
Character.edit_action_parameters(SUBZERO, 0xE0, File.SUBZERO_ANIM_ENTRY_START, SubZeroEntryLowReady.entry_moveset, 0x1)
Character.edit_action_parameters(SUBZERO, 0xE1, File.SUBZERO_ANIM_ENTRY_START, SubZeroEntryLowReady.entry_moveset, 0x1)
Character.edit_action_parameters(SUBZERO, 0xE2, File.SUBZERO_ANIM_ENTRY_END, SubZeroEntryLowReady.entry_moveset, 0x1)
Character.edit_action_parameters(SUBZERO, 0xE3, File.SUBZERO_ANIM_ENTRY_END, SubZeroEntryLowReady.entry_moveset, 0x1)
Character.edit_action(SUBZERO, 0xE0, -1, 0x8013DF7C, 0, SubZeroEntryLowReady.entry_physics_, 0)
Character.edit_action(SUBZERO, 0xE1, -1, 0x8013DF7C, 0, SubZeroEntryLowReady.entry_physics_, 0)
Character.edit_action(SUBZERO, 0xE2, -1, 0x8013DA94, 0, SubZeroEntryLowReady.entry_physics_, 0)
Character.edit_action(SUBZERO, 0xE3, -1, 0x8013DA94, 0, SubZeroEntryLowReady.entry_physics_, 0)
