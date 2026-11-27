// Native26 masked ninja with custom ground/air Neutral B spear cast/retract.
// Projectile contact/pull is implemented offline; live gameplay gates pending.
include "./falcon_runtime.asm"
scope Scorpion {
include "./moves_data.asm"
include "./projectile_data.asm"
include "./ScorpionSpear.asm"
include "./specials_data.asm"
include "./flame_data.asm"
include "./ScorpionSpecial.asm"
include "./ScorpionFlame.asm"
include "./ScorpionAttacks.asm"
include "./ScorpionCombat.asm"
include "./ScorpionGrabs.asm"
include "./ScorpionDash.asm"
include "./ScorpionMotions.asm"
include "./ScorpionAirMotions.asm"
include "./ScorpionTaunt.asm"
include "./menus_data.asm"
include "./ScorpionEntrance.asm"
Character.edit_action_parameters(SCORPION, 0xE4, File.SCORPION_ANIM_NSP_GROUND, ScorpionMovesData.empty_moveset, 0x1)
Character.edit_action_parameters(SCORPION, 0xE5, File.SCORPION_ANIM_NSP_AIR, ScorpionMovesData.empty_moveset, 0x1)
Character.edit_action(SCORPION, 0xE4, 0x12, ScorpionSpear.main_, 0, ScorpionSpear.physics_, ScorpionSpear.collision_)
Character.edit_action(SCORPION, 0xE5, 0x12, ScorpionSpear.main_, 0, ScorpionSpear.physics_, ScorpionSpear.collision_)
Character.table_patch_start(ground_nsp, Character.id.SCORPION, 0x4)
dw ScorpionSpear.ground_initial_
OS.patch_end()
Character.table_patch_start(air_nsp, Character.id.SCORPION, 0x4)
dw ScorpionSpear.air_initial_
OS.patch_end()
Character.table_patch_start(initial_script, Character.id.SCORPION, 0x4)
dw ScorpionSpecial.initial_script_
OS.patch_end()
Character.edit_action_parameters(SCORPION,0xEB,File.SCORPION_ANIM_USP_GROUND,ScorpionSpecialData.USP_moveset,0x1)
Character.edit_action(SCORPION,0xEB,0x12,ScorpionSpecial.usp_main_,0,ScorpionSpecial.physics_,ScorpionSpecial.usp_collision_)
Character.edit_action_parameters(SCORPION,0xEE,File.SCORPION_ANIM_USP_AIR,ScorpionSpecialData.USP_moveset,0x1)
Character.edit_action(SCORPION,0xEE,0x12,ScorpionSpecial.usp_main_,0,ScorpionSpecial.physics_,ScorpionSpecial.usp_collision_)
Character.edit_action_parameters(SCORPION,0xE6,File.SCORPION_ANIM_DSP_GROUND,ScorpionSpecialData.empty_moveset,0x1)
Character.edit_action(SCORPION,0xE6,0x12,ScorpionSpecial.dsp_main_,0,ScorpionSpecial.physics_,ScorpionSpecial.dsp_collision_)
Character.edit_action_parameters(SCORPION,0xE7,File.SCORPION_ANIM_DSP_AIR,ScorpionSpecialData.empty_moveset,0x1)
Character.edit_action(SCORPION,0xE7,0x12,ScorpionSpecial.dsp_main_,0,ScorpionSpecial.physics_,ScorpionSpecial.dsp_collision_)
Character.table_patch_start(ground_usp,Character.id.SCORPION,0x4)
dw ScorpionSpecial.initial_usp_ground_
OS.patch_end()
Character.table_patch_start(air_usp,Character.id.SCORPION,0x4)
dw ScorpionSpecial.initial_usp_air_
OS.patch_end()
Character.table_patch_start(ground_dsp,Character.id.SCORPION,0x4)
dw ScorpionSpecial.initial_dsp_ground_
OS.patch_end()
Character.table_patch_start(air_dsp,Character.id.SCORPION,0x4)
dw ScorpionSpecial.initial_dsp_air_
OS.patch_end()
Character.edit_action_parameters(SCORPION,0x3A,File.SCORPION_ANIM_FALL_SPECIAL,ScorpionSpecialData.empty_moveset,0x1)
Character.edit_action_parameters(SCORPION,0x3B,File.SCORPION_ANIM_LANDING_SPECIAL,ScorpionSpecialData.empty_moveset,0x1)
// Preserve a neutral generic name placeholder and mute the inherited crowd chant.
Character.table_patch_start(crowd_chant_fgm, Character.id.SCORPION, 0x2)
dh 0x02B7
OS.patch_end()
}
