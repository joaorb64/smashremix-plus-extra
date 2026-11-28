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
