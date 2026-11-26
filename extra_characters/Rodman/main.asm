// Original athlete / authentic Hangtime head with owned chest-pass and dunk.
include "./falcon_runtime.asm"
include "./moves_data.asm"
include "./RodmanBasketball.asm"
Character.edit_action_parameters(RODMAN, Action.Idle, File.RODMAN_ANIM_IDLE, -1, 0x1)
Character.edit_action_parameters(RODMAN, 0xE4, File.RODMAN_ANIM_PASS_GROUND, RodmanBasketball.empty_moveset, 0x1)
Character.edit_action_parameters(RODMAN, 0xE5, File.RODMAN_ANIM_PASS_AIR, RodmanBasketball.empty_moveset, 0x1)
Character.edit_action_parameters(RODMAN, 0xEB, File.RODMAN_ANIM_DUNK_GROUND, RodmanBasketball.empty_moveset, 0x1)
Character.edit_action_parameters(RODMAN, 0xEE, File.RODMAN_ANIM_DUNK_AIR, RodmanBasketball.empty_moveset, 0x1)
Character.edit_action_parameters(RODMAN, 0x3A, File.RODMAN_ANIM_FALL_SPECIAL, -1, 0x1)
Character.edit_action_parameters(RODMAN, 0x3B, File.RODMAN_ANIM_LANDING_SPECIAL, -1, 0x1)
Character.edit_action(RODMAN, 0xE4, 0x12, RodmanBasketball.pass_main_, 0, RodmanBasketball.physics_, RodmanBasketball.pass_collision_)
Character.edit_action(RODMAN, 0xE5, 0x12, RodmanBasketball.pass_main_, 0, RodmanBasketball.physics_, RodmanBasketball.pass_collision_)
Character.edit_action(RODMAN, 0xEB, 0x12, RodmanBasketball.dunk_main_, 0, RodmanBasketball.physics_, RodmanBasketball.dunk_collision_)
Character.edit_action(RODMAN, 0xEE, 0x12, RodmanBasketball.dunk_main_, 0, RodmanBasketball.physics_, RodmanBasketball.dunk_collision_)
Character.table_patch_start(ground_nsp, Character.id.RODMAN, 4)
dw RodmanBasketball.pass_ground_
OS.patch_end()
Character.table_patch_start(air_nsp, Character.id.RODMAN, 4)
dw RodmanBasketball.pass_air_
OS.patch_end()
Character.table_patch_start(ground_usp, Character.id.RODMAN, 4)
dw RodmanBasketball.dunk_ground_
OS.patch_end()
Character.table_patch_start(air_usp, Character.id.RODMAN, 4)
dw RodmanBasketball.dunk_air_
OS.patch_end()
Character.table_patch_start(initial_script, Character.id.RODMAN, 4)
dw RodmanBasketball.initial_script_
OS.patch_end()
Character.table_patch_start(crowd_chant_fgm, Character.id.RODMAN, 0x2)
dh 0x02B7
OS.patch_end()
