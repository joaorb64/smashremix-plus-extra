// Blitz native26 rig: saved original-player choreography and marker-driven
// football combat. Model, animation and moves_data are one exported set.
include "./falcon_runtime.asm"
include "./model_data.asm"
include "./moves_data.asm"
Character.edit_action_parameters(BLITZ, Action.Idle, File.BLITZ_ANIM_IDLE, BlitzMovesData.empty_moveset, 0x1)
Character.edit_action_parameters(BLITZ, Action.Walk1, File.BLITZ_ANIM_WALK, -1, 0x1)
Character.edit_action_parameters(BLITZ, Action.Walk2, File.BLITZ_ANIM_WALK, -1, 0x1)
Character.edit_action_parameters(BLITZ, Action.Walk3, File.BLITZ_ANIM_WALK, -1, 0x1)
Character.edit_action_parameters(BLITZ, Action.Run, File.BLITZ_ANIM_RUN, BlitzMovesData.RUN_moveset, 0x1)
Character.edit_action_parameters(BLITZ, Action.JumpSquat, File.BLITZ_ANIM_JUMP_SQUAT, -1, 0x1)
Character.edit_action_parameters(BLITZ, Action.ShieldJumpSquat, File.BLITZ_ANIM_JUMP_SQUAT, -1, 0x1)
Character.edit_action_parameters(BLITZ, Action.JumpF, File.BLITZ_ANIM_JUMP, -1, 0x1)
Character.edit_action_parameters(BLITZ, Action.JumpB, File.BLITZ_ANIM_JUMP_BACK, -1, 0x1)
Character.edit_action_parameters(BLITZ, Action.JumpAerialF, File.BLITZ_ANIM_JUMP_AERIAL, -1, 0x1)
Character.edit_action_parameters(BLITZ, Action.JumpAerialB, File.BLITZ_ANIM_JUMP_AERIAL_BACK, -1, 0x1)
Character.edit_action_parameters(BLITZ, Action.Fall, File.BLITZ_ANIM_FALL, -1, 0x1)
Character.edit_action_parameters(BLITZ, Action.FallAerial, File.BLITZ_ANIM_FALL, -1, 0x1)
Character.edit_action_parameters(BLITZ, Action.LandingLight, File.BLITZ_ANIM_LANDING, -1, 0x1)
Character.edit_action_parameters(BLITZ, Action.LandingHeavy, File.BLITZ_ANIM_LANDING, -1, 0x1)

include "./BlitzMeleeBindings.asm"
include "./BlitzSpecial.asm"
include "./BlitzDSP.asm"
include "./BlitzUSP.asm"
include "./BlitzFootball.asm"
include "./BlitzVisuals.asm"
include "./BlitzPresentation.asm"
include "./BlitzUniforms.asm"
// Explicit four-team selection and team-mode routes keep native Falcon's
// inherited4/5/6 costume indices away from the four stock-palette array.
Character.set_default_costumes(Character.id.BLITZ, 0, 1, 2, 3, 2, 0, 1)
Teams.add_team_costume(YELLOW, BLITZ, 2)
Character.set_costume_shield_colors(BLITZ, BLUE, TURQUOISE, RED, WHITE, BLUE, TURQUOISE, RED, WHITE)

Character.edit_action_parameters(BLITZ, 0xE4, File.BLITZ_ANIM_NSP_GROUND, BlitzMovesData.NSP_moveset, 0x1)
Character.edit_action(BLITZ, 0xE4, 0x12, BlitzSpecial.main_, 0, BlitzSpecial.physics_, BlitzSpecial.collision_)
Character.edit_action_parameters(BLITZ, 0xE5, File.BLITZ_ANIM_NSP_AIR, BlitzMovesData.NSP_moveset, 0x1)
Character.edit_action(BLITZ, 0xE5, 0x12, BlitzSpecial.main_, 0, BlitzSpecial.physics_, BlitzSpecial.collision_)
Character.edit_action_parameters(BLITZ, 0xE6, File.BLITZ_ANIM_DSP_GROUND, BlitzMovesData.DSP_moveset, 0x1)
Character.edit_action(BLITZ, 0xE6, -1, BlitzDSP.main_, 0, BlitzDSP.physics_, BlitzDSP.collision_)
Character.edit_action_parameters(BLITZ, 0xE7, File.BLITZ_ANIM_DSP_AIR, BlitzMovesData.DSP_moveset, 0x1)
Character.edit_action(BLITZ, 0xE7, -1, BlitzDSP.main_, 0, BlitzDSP.physics_, BlitzDSP.collision_)
Character.edit_action_parameters(BLITZ, 0xEB, File.BLITZ_ANIM_USP_GROUND, BlitzMovesData.USP_moveset, 0x1)
Character.edit_action(BLITZ, 0xEB, -1, BlitzUSP.main_, 0x80160370, BlitzUSP.physics_, BlitzUSP.collision_)
Character.edit_action_parameters(BLITZ, 0xEE, File.BLITZ_ANIM_USP_AIR, BlitzMovesData.USP_moveset, 0x1)
Character.edit_action(BLITZ, 0xEE, -1, BlitzUSP.main_, 0x80160370, BlitzUSP.physics_, BlitzUSP.collision_)

Character.table_patch_start(ground_nsp, Character.id.BLITZ, 0x4)
dw BlitzSpecial.initial_nsp_ground_
OS.patch_end()
Character.table_patch_start(air_nsp, Character.id.BLITZ, 0x4)
dw BlitzSpecial.initial_nsp_air_
OS.patch_end()
Character.table_patch_start(ground_dsp, Character.id.BLITZ, 0x4)
dw BlitzDSP.initial_ground_
OS.patch_end()
Character.table_patch_start(air_dsp, Character.id.BLITZ, 0x4)
dw BlitzDSP.initial_air_
OS.patch_end()
Character.table_patch_start(ground_usp, Character.id.BLITZ, 0x4)
dw BlitzUSP.initial_ground_
OS.patch_end()
Character.table_patch_start(air_usp, Character.id.BLITZ, 0x4)
dw BlitzUSP.initial_air_
OS.patch_end()
Character.table_patch_start(initial_script, Character.id.BLITZ, 0x4)
dw BlitzSpecial.initial_script_
OS.patch_end()
// Normal landing must retain the per-original-owner active football handle.
Character.table_patch_start(grounded_script, Character.id.BLITZ, 0x4)
dw Character.grounded_script.DISABLED
OS.patch_end()

Character.edit_action_parameters(BLITZ, Action.Taunt, File.BLITZ_ANIM_TAUNT, BlitzMovesData.empty_moveset, 0x1)
Character.edit_action_parameters(BLITZ, Action.Dash, File.BLITZ_ANIM_DASH, -1, 0x1)
Character.edit_action_parameters(BLITZ, Action.RunBrake, File.BLITZ_ANIM_RUN_BRAKE, -1, 0x1)
Character.edit_action_parameters(BLITZ, Action.Turn, File.BLITZ_ANIM_TURN, -1, 0x1)
Character.edit_action_parameters(BLITZ, Action.TurnRun, File.BLITZ_ANIM_TURN_RUN, -1, 0x1)
Character.edit_action_parameters(BLITZ, Action.FallSpecial, File.BLITZ_ANIM_FALL_SPECIAL, -1, 0x1)
Character.edit_action_parameters(BLITZ, Action.LandingSpecial, File.BLITZ_ANIM_LANDING_SPECIAL, -1, 0x1)
Character.edit_action_parameters(BLITZ, Action.Crouch, File.BLITZ_ANIM_CROUCH, -1, 0x1)
Character.edit_action_parameters(BLITZ, Action.CrouchIdle, File.BLITZ_ANIM_CROUCH_IDLE, -1, 0x1)
Character.edit_action_parameters(BLITZ, Action.CrouchEnd, File.BLITZ_ANIM_CROUCH_END, -1, 0x1)
// Exact native shield hidden rotations and roll/ledge TransN are carried
// beside the authored body tracks; the skeleton/rest rig remains unchanged.
Character.edit_action_parameters(BLITZ, Action.ShieldOn, File.BLITZ_ANIM_SHIELD_ON, -1, 0xA0000001)
Character.edit_action_parameters(BLITZ, Action.ShieldOff, File.BLITZ_ANIM_SHIELD_OFF, -1, 0xA0000001)
Character.edit_action_parameters(BLITZ, Action.RollF, File.BLITZ_ANIM_ROLL_F, -1, 0x40000001)
Character.edit_action_parameters(BLITZ, Action.RollB, File.BLITZ_ANIM_ROLL_B, -1, 0x40000001)

// The common Appear lifecycle owns camera/ghost/facing/spawn initialization.
Character.table_patch_start(entry_action, Character.id.BLITZ, 0x8)
dw 0xE0, 0xE1
OS.patch_end()
Character.table_patch_start(entry_script, Character.id.BLITZ, 0x4)
dw 0x8013DD68
OS.patch_end()
Character.edit_action_parameters(BLITZ, 0xE0, File.BLITZ_ANIM_ENTRY, BlitzPresentation.entry_moveset, 0x1)
Character.edit_action_parameters(BLITZ, 0xE1, File.BLITZ_ANIM_ENTRY, BlitzPresentation.entry_moveset, 0x1)
Character.edit_action(BLITZ, 0xE0, -1, BlitzPresentation.entry_main_, 0, BlitzPresentation.entry_physics_, 0)
Character.edit_action(BLITZ, 0xE1, -1, BlitzPresentation.entry_main_, 0, BlitzPresentation.entry_physics_, 0)

// Own every menu motion; no donor car/punch animation or command survives.
Character.edit_menu_action_parameters(BLITZ, 0x0, File.BLITZ_ANIM_IDLE, BlitzMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(BLITZ, 0x1, File.BLITZ_ANIM_VICTORY, BlitzMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(BLITZ, 0x2, File.BLITZ_ANIM_VICTORY, BlitzMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(BLITZ, 0x3, File.BLITZ_ANIM_VICTORY, BlitzMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(BLITZ, 0x4, File.BLITZ_ANIM_CSS, BlitzMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(BLITZ, 0x5, File.BLITZ_ANIM_CLAP, BlitzMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(BLITZ, 0x6, File.BLITZ_ANIM_IDLE, BlitzMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(BLITZ, 0x7, File.BLITZ_ANIM_IDLE, BlitzMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(BLITZ, 0x8, File.BLITZ_ANIM_IDLE, BlitzMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(BLITZ, 0x9, File.BLITZ_ANIM_FALL_SPECIAL, BlitzMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(BLITZ, 0xA, File.BLITZ_ANIM_ENTRY, BlitzMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(BLITZ, 0xB, File.BLITZ_ANIM_IDLE, BlitzMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(BLITZ, 0xC, File.BLITZ_ANIM_IDLE, BlitzMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(BLITZ, 0xD, File.BLITZ_ANIM_CSS, BlitzMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(BLITZ, 0xE, File.BLITZ_ANIM_CSS, BlitzMovesData.empty_moveset, 0x1)
