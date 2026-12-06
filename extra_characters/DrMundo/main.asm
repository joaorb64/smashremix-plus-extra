// Actual Riot source model with owned bonesaw/medicine Actions and specials.
include "./falcon_runtime.asm"
include "./inherited_bank.asm"
include "./moves_data.asm"
include "./cleaver_visual.asm"
include "./DrMundoSpecials.asm"
include "./DrMundoRecovery.asm"
include "./DrMundoAttacks.asm"
include "./DrMundoCombat.asm"
include "./DrMundoGrabs.asm"
include "./dash_data.asm"
include "./motions_data.asm"
include "./air_motions_data.asm"
include "./taunt_data.asm"
include "./menus_data.asm"
include "./arrival_data.asm"
Character.edit_action_parameters(DRMUNDO, Action.Idle, File.DRMUNDO_ANIM_IDLE, -1, 0x1)
Character.edit_action_parameters(DRMUNDO, 0xE4, File.DRMUNDO_ANIM_BONESAW_GROUND, DrMundoSpecials.empty_moveset, 0x1)
Character.edit_action_parameters(DRMUNDO, 0xE5, File.DRMUNDO_ANIM_BONESAW_AIR, DrMundoSpecials.empty_moveset, 0x1)
Character.edit_action_parameters(DRMUNDO, 0xE6, File.DRMUNDO_ANIM_DOSAGE_GROUND, DrMundoSpecials.empty_moveset, 0x1)
Character.edit_action_parameters(DRMUNDO, 0xE7, File.DRMUNDO_ANIM_DOSAGE_AIR, DrMundoSpecials.empty_moveset, 0x1)
Character.edit_action(DRMUNDO, 0xE4, 0x12, DrMundoSpecials.throw_main_, 0, DrMundoSpecials.physics_, DrMundoSpecials.collision_)
Character.edit_action(DRMUNDO, 0xE5, 0x12, DrMundoSpecials.throw_main_, 0, DrMundoSpecials.physics_, DrMundoSpecials.collision_)
Character.edit_action(DRMUNDO, 0xE6, 0x12, DrMundoSpecials.dosage_main_, 0, DrMundoSpecials.physics_, DrMundoSpecials.collision_)
Character.edit_action(DRMUNDO, 0xE7, 0x12, DrMundoSpecials.dosage_main_, 0, DrMundoSpecials.physics_, DrMundoSpecials.collision_)
Character.table_patch_start(ground_nsp, Character.id.DRMUNDO, 4)
dw DrMundoSpecials.throw_ground_
OS.patch_end()
Character.table_patch_start(air_nsp, Character.id.DRMUNDO, 4)
dw DrMundoSpecials.throw_air_
OS.patch_end()
Character.table_patch_start(ground_dsp, Character.id.DRMUNDO, 4)
dw DrMundoSpecials.dosage_ground_
OS.patch_end()
Character.table_patch_start(air_dsp, Character.id.DRMUNDO, 4)
dw DrMundoSpecials.dosage_air_
OS.patch_end()
// Preserve a neutral generic name placeholder and mute the inherited crowd chant.
Character.table_patch_start(crowd_chant_fgm, Character.id.DRMUNDO, 0x2)
dh 0x02B7
OS.patch_end()
