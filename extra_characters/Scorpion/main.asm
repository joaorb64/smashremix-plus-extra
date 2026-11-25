// Native26 masked ninja with custom ground/air Neutral B spear cast/retract.
// Projectile contact/pull is implemented offline; live gameplay gates pending.
include "./falcon_runtime.asm"
scope Scorpion {
include "./moves_data.asm"
include "./projectile_data.asm"
include "./ScorpionSpear.asm"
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
dw ScorpionSpear.initial_script_
OS.patch_end()
// Preserve a neutral generic name placeholder and mute the inherited crowd chant.
Character.table_patch_start(crowd_chant_fgm, Character.id.SCORPION, 0x2)
dh 0x02B7
OS.patch_end()
}
