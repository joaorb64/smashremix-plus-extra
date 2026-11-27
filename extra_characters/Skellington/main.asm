// Skellington package-local native action bindings.
include "./falcon_runtime.asm"
include "./model_data.asm"
include "./moves_data.asm"
include "./SkellingtonLocomotion.asm"
include "./SkellingtonMelee.asm"
include "./SkellingtonThrow.asm"
include "./SkellingtonSpecial.asm"
include "./SkellingtonUSP.asm"
include "./SkellingtonHead.asm"
include "./SkellingtonVisuals.asm"
include "./SkellingtonPresentation.asm"
include "./SkellingtonEntry.asm"

// Full native-model tracks; no hidden Falcon translation/rotation channels.
Character.edit_action_parameters(SKELLINGTON, Action.Idle, File.SKELLINGTON_ANIM_IDLE, SkellingtonMovesData.empty_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.Taunt, File.SKELLINGTON_ANIM_TAUNT, SkellingtonMovesData.empty_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.Walk1, File.SKELLINGTON_ANIM_WALK, -1, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.Walk2, File.SKELLINGTON_ANIM_WALK, -1, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.Walk3, File.SKELLINGTON_ANIM_WALK, -1, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.Dash, File.SKELLINGTON_ANIM_DASH, -1, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.Run, File.SKELLINGTON_ANIM_RUN, SkellingtonMovesData.RUN_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.RunBrake, File.SKELLINGTON_ANIM_RUN_BRAKE, -1, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.Turn, File.SKELLINGTON_ANIM_TURN, -1, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.TurnRun, File.SKELLINGTON_ANIM_TURN_RUN, -1, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.JumpSquat, File.SKELLINGTON_ANIM_JUMP_SQUAT, -1, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.ShieldJumpSquat, File.SKELLINGTON_ANIM_JUMP_SQUAT, -1, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.JumpF, File.SKELLINGTON_ANIM_JUMP, -1, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.JumpB, File.SKELLINGTON_ANIM_JUMP_BACK, -1, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.JumpAerialF, File.SKELLINGTON_ANIM_JUMP_AERIAL, -1, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.JumpAerialB, File.SKELLINGTON_ANIM_JUMP_AERIAL_BACK, -1, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.Fall, File.SKELLINGTON_ANIM_FALL, -1, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.FallAerial, File.SKELLINGTON_ANIM_FALL, -1, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.LandingLight, File.SKELLINGTON_ANIM_LANDING, -1, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.LandingHeavy, File.SKELLINGTON_ANIM_LANDING, -1, 0x1)

Character.table_patch_start(on_action_changed, Character.id.SKELLINGTON, 0x4)
dw SkellingtonMelee.on_action_changed_
OS.patch_end()

Character.edit_action_parameters(SKELLINGTON, 0xE4, File.SKELLINGTON_ANIM_NSP_GROUND, SkellingtonMovesData.NSP_moveset, 0x1)
Character.edit_action(SKELLINGTON, 0xE4, 0x12, SkellingtonSpecial.main_, 0, SkellingtonSpecial.physics_, SkellingtonSpecial.collision_)
Character.edit_action_parameters(SKELLINGTON, 0xE5, File.SKELLINGTON_ANIM_NSP_AIR, SkellingtonMovesData.NSP_moveset, 0x1)
Character.edit_action(SKELLINGTON, 0xE5, 0x12, SkellingtonSpecial.main_, 0, SkellingtonSpecial.physics_, SkellingtonSpecial.collision_)
Character.edit_action_parameters(SKELLINGTON, 0xE6, File.SKELLINGTON_ANIM_DSP_GROUND, SkellingtonMovesData.DSP_moveset, 0x1)
Character.edit_action(SKELLINGTON, 0xE6, -1, SkellingtonSpecial.main_, 0, SkellingtonSpecial.physics_, SkellingtonSpecial.collision_)
Character.edit_action_parameters(SKELLINGTON, 0xE7, File.SKELLINGTON_ANIM_DSP_AIR, SkellingtonMovesData.DSP_moveset, 0x1)
Character.edit_action(SKELLINGTON, 0xE7, -1, SkellingtonSpecial.main_, 0, SkellingtonSpecial.physics_, SkellingtonSpecial.collision_)
Character.table_patch_start(ground_nsp, Character.id.SKELLINGTON, 0x4)
dw SkellingtonSpecial.initial_nsp_ground_
OS.patch_end()
Character.table_patch_start(air_nsp, Character.id.SKELLINGTON, 0x4)
dw SkellingtonSpecial.initial_nsp_air_
OS.patch_end()
Character.table_patch_start(ground_dsp, Character.id.SKELLINGTON, 0x4)
dw SkellingtonSpecial.initial_dsp_ground_
OS.patch_end()
Character.table_patch_start(air_dsp, Character.id.SKELLINGTON, 0x4)
dw SkellingtonSpecial.initial_dsp_air_
OS.patch_end()

// Ordinary rising attack; native Falcon Dive catch is never registered.
Character.edit_action_parameters(SKELLINGTON, 0xEB, File.SKELLINGTON_ANIM_USP_GROUND, SkellingtonMovesData.USP_moveset, 0x1)
Character.edit_action(SKELLINGTON, 0xEB, -1, SkellingtonUSP.main_, 0x80160370, SkellingtonUSP.physics_, SkellingtonUSP.collision_)
Character.edit_action_parameters(SKELLINGTON, 0xEE, File.SKELLINGTON_ANIM_USP_AIR, SkellingtonMovesData.USP_moveset, 0x1)
Character.edit_action(SKELLINGTON, 0xEE, -1, SkellingtonUSP.main_, 0x80160370, SkellingtonUSP.physics_, SkellingtonUSP.collision_)
Character.table_patch_start(ground_usp, Character.id.SKELLINGTON, 0x4)
dw SkellingtonUSP.initial_ground_
OS.patch_end()
Character.table_patch_start(air_usp, Character.id.SKELLINGTON, 0x4)
dw SkellingtonUSP.initial_air_
OS.patch_end()
Character.table_patch_start(initial_script, Character.id.SKELLINGTON, 0x4)
dw SkellingtonEntry.initial_script_
OS.patch_end()
// Preserve the active-head passive word across normal ground contact.
Character.table_patch_start(grounded_script, Character.id.SKELLINGTON, 0x4)
dw Character.grounded_script.DISABLED
OS.patch_end()

// Punch/kick contacts are generated from the same Actions as their poses.
Character.edit_action_parameters(SKELLINGTON, 0xBE, File.SKELLINGTON_ANIM_JAB1, SkellingtonMovesData.JAB1_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xBF, File.SKELLINGTON_ANIM_JAB2, SkellingtonMovesData.JAB2_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xDC, File.SKELLINGTON_ANIM_JAB3, SkellingtonMovesData.JAB3_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xC0, File.SKELLINGTON_ANIM_DASH_ATTACK, SkellingtonMovesData.DASH_ATTACK_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xC1, File.SKELLINGTON_ANIM_FTILT_HIGH, SkellingtonMovesData.FTILT_HIGH_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xC2, File.SKELLINGTON_ANIM_FTILT_MID_HIGH, SkellingtonMovesData.FTILT_MID_HIGH_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xC3, File.SKELLINGTON_ANIM_FTILT, SkellingtonMovesData.FTILT_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xC4, File.SKELLINGTON_ANIM_FTILT_MID_LOW, SkellingtonMovesData.FTILT_MID_LOW_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xC5, File.SKELLINGTON_ANIM_FTILT_LOW, SkellingtonMovesData.FTILT_LOW_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xC7, File.SKELLINGTON_ANIM_UTILT, SkellingtonMovesData.UTILT_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xC9, File.SKELLINGTON_ANIM_DTILT, SkellingtonMovesData.DTILT_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xCA, File.SKELLINGTON_ANIM_FSMASH_HIGH, SkellingtonMovesData.FSMASH_HIGH_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xCC, File.SKELLINGTON_ANIM_FSMASH, SkellingtonMovesData.FSMASH_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xCE, File.SKELLINGTON_ANIM_FSMASH_LOW, SkellingtonMovesData.FSMASH_LOW_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xCF, File.SKELLINGTON_ANIM_USMASH, SkellingtonMovesData.USMASH_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xD0, File.SKELLINGTON_ANIM_DSMASH, SkellingtonMovesData.DSMASH_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xD1, File.SKELLINGTON_ANIM_NAIR, SkellingtonMovesData.NAIR_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xD2, File.SKELLINGTON_ANIM_FAIR, SkellingtonMovesData.FAIR_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xD3, File.SKELLINGTON_ANIM_BAIR, SkellingtonMovesData.BAIR_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xD4, File.SKELLINGTON_ANIM_UAIR, SkellingtonMovesData.UAIR_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xD5, File.SKELLINGTON_ANIM_DAIR, SkellingtonMovesData.DAIR_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xD6, File.SKELLINGTON_ANIM_LANDING_AIR_N, SkellingtonMovesData.LANDING_AIR_N_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xD7, File.SKELLINGTON_ANIM_LANDING_AIR_F, SkellingtonMovesData.LANDING_AIR_F_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xD8, File.SKELLINGTON_ANIM_LANDING_AIR_B, SkellingtonMovesData.LANDING_AIR_B_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xD9, File.SKELLINGTON_ANIM_LANDING_AIR_U, SkellingtonMovesData.LANDING_AIR_U_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xDA, File.SKELLINGTON_ANIM_LANDING_AIR_D, SkellingtonMovesData.LANDING_AIR_D_moveset, 0x1)
// Jab3 ends normally; no inherited rapid-jab resource or continuation.
Character.edit_action(SKELLINGTON, 0xDC, -1, 0x800D94C4, -1, 0x800D8BB4, -1)

// Native capture attachment/ownership and victim physics stay authoritative.
Character.edit_action_parameters(SKELLINGTON, Action.ThrowF, File.SKELLINGTON_ANIM_THROW_F, SkellingtonMovesData.THROW_F_moveset, 0x1)
// Reuse the wrapping pirouette for back throw; its release flag selects -facing.
Character.edit_action_parameters(SKELLINGTON, Action.ThrowB, File.SKELLINGTON_ANIM_THROW_F, SkellingtonMovesData.THROW_B_moveset, 0x1)

// Support poses retain native state physics, recovery and defensive timing.
Character.edit_action_parameters(SKELLINGTON, Action.FallSpecial, File.SKELLINGTON_ANIM_FALL_SPECIAL, -1, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.LandingSpecial, File.SKELLINGTON_ANIM_LANDING_SPECIAL, -1, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.Crouch, File.SKELLINGTON_ANIM_CROUCH, -1, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.CrouchIdle, File.SKELLINGTON_ANIM_CROUCH_IDLE, -1, 0x1)
Character.edit_action_parameters(SKELLINGTON, Action.CrouchEnd, File.SKELLINGTON_ANIM_CROUCH_END, -1, 0x1)
// The separate shield-pose asset owns native Guard/GuardStun and stick angles.
// GuardOn/Off keep the hidden XRotN/YRotN joints required by that machinery.
Character.edit_action_parameters(SKELLINGTON, Action.ShieldOn, File.SKELLINGTON_ANIM_SHIELD_ON, -1, 0xA0000001)
Character.edit_action_parameters(SKELLINGTON, Action.ShieldOff, File.SKELLINGTON_ANIM_SHIELD_OFF, -1, 0xA0000001)
// Exact donor TransN tracks are carried beside the new body poses at export.
Character.edit_action_parameters(SKELLINGTON, Action.RollF, File.SKELLINGTON_ANIM_ROLL_F, -1, 0x40000001)
Character.edit_action_parameters(SKELLINGTON, Action.RollB, File.SKELLINGTON_ANIM_ROLL_B, -1, 0x40000001)

// Stand/bow entry uses the native generic appear lifecycle, not Falcon's car.
Character.table_patch_start(entry_action, Character.id.SKELLINGTON, 0x8)
dw 0xE0, 0xE1
OS.patch_end()
Character.table_patch_start(entry_script, Character.id.SKELLINGTON, 0x4)
dw SkellingtonEntry.entry_begin_
OS.patch_end()
Character.edit_action_parameters(SKELLINGTON, 0xE0, File.SKELLINGTON_ANIM_ENTRY_HILL, SkellingtonPresentation.entry_moveset, 0x1)
Character.edit_action_parameters(SKELLINGTON, 0xE1, File.SKELLINGTON_ANIM_ENTRY_HILL, SkellingtonPresentation.entry_moveset, 0x1)
Character.edit_action(SKELLINGTON, 0xE0, -1, SkellingtonPresentation.entry_main_, 0, SkellingtonPresentation.entry_physics_, 0)
Character.edit_action(SKELLINGTON, 0xE1, -1, SkellingtonPresentation.entry_main_, 0, SkellingtonPresentation.entry_physics_, 0)

// Menus have a separate motion table. Remove all fifteen donor poses/commands.
Character.edit_menu_action_parameters(SKELLINGTON, 0x0, File.SKELLINGTON_ANIM_IDLE, SkellingtonMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(SKELLINGTON, 0x1, File.SKELLINGTON_ANIM_VICTORY, SkellingtonMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(SKELLINGTON, 0x2, File.SKELLINGTON_ANIM_VICTORY, SkellingtonMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(SKELLINGTON, 0x3, File.SKELLINGTON_ANIM_VICTORY, SkellingtonMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(SKELLINGTON, 0x4, File.SKELLINGTON_ANIM_CSS, SkellingtonMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(SKELLINGTON, 0x5, File.SKELLINGTON_ANIM_CLAP, SkellingtonMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(SKELLINGTON, 0x6, File.SKELLINGTON_ANIM_IDLE, SkellingtonMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(SKELLINGTON, 0x7, File.SKELLINGTON_ANIM_IDLE, SkellingtonMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(SKELLINGTON, 0x8, File.SKELLINGTON_ANIM_IDLE, SkellingtonMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(SKELLINGTON, 0x9, File.SKELLINGTON_ANIM_FALL_SPECIAL, SkellingtonMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(SKELLINGTON, 0xA, File.SKELLINGTON_ANIM_ENTRY, SkellingtonMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(SKELLINGTON, 0xB, File.SKELLINGTON_ANIM_IDLE, SkellingtonMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(SKELLINGTON, 0xC, File.SKELLINGTON_ANIM_IDLE, SkellingtonMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(SKELLINGTON, 0xD, File.SKELLINGTON_ANIM_CSS, SkellingtonMovesData.empty_moveset, 0x1)
Character.edit_menu_action_parameters(SKELLINGTON, 0xE, File.SKELLINGTON_ANIM_CSS, SkellingtonMovesData.empty_moveset, 0x1)
