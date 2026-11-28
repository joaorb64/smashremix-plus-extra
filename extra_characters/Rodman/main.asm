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

// Original finite box-out + delayed queued basketball jabs.
// Existing pass/dunk, movement input and original runtime bytes remain separate.
include "./kit_data.asm"
include "./RodmanKit.asm"
Character.edit_action_parameters(RODMAN,0xBE,File.RODMAN_ANIM_JAB_1,RodmanKitData.jab_1,0x1)
Character.edit_action_parameters(RODMAN,0xBF,File.RODMAN_ANIM_JAB_2,RodmanKitData.jab_2,0x1)
Character.edit_action_parameters(RODMAN,0xDC,File.RODMAN_ANIM_JAB_3,RodmanKitData.jab_3,0x1)
Character.edit_action_parameters(RODMAN,0xE6,File.RODMAN_ANIM_BOXOUT_GROUND,RodmanKitData.boxout_ground,0x1)
Character.edit_action_parameters(RODMAN,0xE9,File.RODMAN_ANIM_BOXOUT_AIR,RodmanKitData.boxout_air,0x1)
Character.edit_action(RODMAN,0xDC,0x12,RodmanKit.main_,0,0x800D8BB4,0x800DDF44)
Character.edit_action(RODMAN,0xE6,0x12,RodmanKit.main_,0,RodmanKit.box_physics_,RodmanKit.box_collision_)
Character.edit_action(RODMAN,0xE9,0x12,RodmanKit.main_,0,RodmanKit.box_physics_,RodmanKit.box_collision_)
Character.edit_action_parameters(RODMAN,0xDD,File.RODMAN_ANIM_JAB_3,RodmanKitData.inactive,0x1)
Character.edit_action(RODMAN,0xDD,0x12,RodmanKit.inactive_main_,0,0x800D8BB4,0x800DDF44)
Character.edit_action_parameters(RODMAN,0xDE,File.RODMAN_ANIM_JAB_3,RodmanKitData.inactive,0x1)
Character.edit_action(RODMAN,0xDE,0x12,RodmanKit.inactive_main_,0,0x800D8BB4,0x800DDF44)
Character.edit_action_parameters(RODMAN,0xDF,File.RODMAN_ANIM_JAB_3,RodmanKitData.inactive,0x1)
Character.edit_action(RODMAN,0xDF,0x12,RodmanKit.inactive_main_,0,0x800D8BB4,0x800DDF44)
Character.edit_action_parameters(RODMAN,0xE7,File.RODMAN_ANIM_BOXOUT_AIR,RodmanKitData.inactive,0x1)
Character.edit_action(RODMAN,0xE7,0x12,RodmanKit.inactive_main_,0,0x800D8BB4,0x800DDF44)
Character.edit_action_parameters(RODMAN,0xE8,File.RODMAN_ANIM_BOXOUT_AIR,RodmanKitData.inactive,0x1)
Character.edit_action(RODMAN,0xE8,0x12,RodmanKit.inactive_main_,0,0x800D8BB4,0x800DDF44)
Character.edit_action_parameters(RODMAN,0xEA,File.RODMAN_ANIM_BOXOUT_AIR,RodmanKitData.inactive,0x1)
Character.edit_action(RODMAN,0xEA,0x12,RodmanKit.inactive_main_,0,0x800D8BB4,0x800DDF44)
Character.table_patch_start(jab_3,Character.id.RODMAN,4)
dw Character.jab_3.DISABLED
OS.patch_end()
Character.table_patch_start(rapid_jab,Character.id.RODMAN,4)
dw Character.rapid_jab.DISABLED
OS.patch_end()
Character.table_patch_start(on_action_changed,Character.id.RODMAN,4)
dw RodmanKit.on_action_changed_
OS.patch_end()
Character.table_patch_start(ground_dsp,Character.id.RODMAN,4)
dw RodmanKit.box_ground_
OS.patch_end()
Character.table_patch_start(air_dsp,Character.id.RODMAN,4)
dw RodmanKit.box_air_
OS.patch_end()
Character.table_patch_start(initial_script,Character.id.RODMAN,4)
dw RodmanKit.initial_script_
OS.patch_end()
