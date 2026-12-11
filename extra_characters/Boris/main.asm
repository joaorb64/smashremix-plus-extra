// The appender emits Boris's allocated sound IDs into this package namespace.
scope Boris {
}

include "./falcon_runtime.asm"
include "./nsp_data.asm"
include "./knife_data.asm"
include "./weapons_data.asm"
include "./dsp_data.asm"
include "./usp_data.asm"
include "./locomotion_data.asm"
include "./melee_data.asm"
include "./taunt_data.asm"
include "./BorisLedgeData.asm"
include "./BorisLocomotion.asm"
include "./BorisMelee.asm"
include "./BorisNSP.asm"
include "./BorisProjectiles.asm"
include "./BorisDSP.asm"
include "./BorisUSP.asm"
include "./BorisTaunt.asm"
include "./BorisWeaponVisuals.asm"
include "./BorisLifecycle.asm"

// Each gun has phase-matched native statuses and authored recovery. The
// appender counts these explicit calls when allocating Boris's action slots.
scope Boris {
    Character.add_new_action_params(BORIS, NSP_KLOBB_GROUND, 0xE4, File.BORIS_ANIM_NSP_KLOBB_GROUND, BorisNSP.moveset, 0x00000001)
    Character.add_new_action(BORIS, NSP_KLOBB_GROUND, 0xE4, ActionParams.NSP_KLOBB_GROUND, -1, BorisNSP.main_, 0, 0x800D8BB4, BorisNSP.ground_collision_)
    if Action.NSP_KLOBB_GROUND != 0xEF {
        error "Boris gun action IDs differ from the generated weapon ABI"
    }
    Character.add_new_action_params(BORIS, NSP_KLOBB_AIR, 0xE5, File.BORIS_ANIM_NSP_KLOBB_AIR, BorisNSP.moveset, 0x00000001)
    Character.add_new_action(BORIS, NSP_KLOBB_AIR, 0xE5, ActionParams.NSP_KLOBB_AIR, -1, BorisNSP.main_, 0, 0x800D90E0, BorisNSP.air_collision_)
    if Action.NSP_KLOBB_AIR != 0xF0 {
        error "Boris gun action IDs differ from the generated weapon ABI"
    }
    Character.add_new_action_params(BORIS, NSP_PP7_GROUND, 0xE4, File.BORIS_ANIM_NSP_PP7_GROUND, BorisNSP.moveset, 0x00000001)
    Character.add_new_action(BORIS, NSP_PP7_GROUND, 0xE4, ActionParams.NSP_PP7_GROUND, -1, BorisNSP.main_, 0, 0x800D8BB4, BorisNSP.ground_collision_)
    if Action.NSP_PP7_GROUND != 0xF1 {
        error "Boris gun action IDs differ from the generated weapon ABI"
    }
    Character.add_new_action_params(BORIS, NSP_PP7_AIR, 0xE5, File.BORIS_ANIM_NSP_PP7_AIR, BorisNSP.moveset, 0x00000001)
    Character.add_new_action(BORIS, NSP_PP7_AIR, 0xE5, ActionParams.NSP_PP7_AIR, -1, BorisNSP.main_, 0, 0x800D90E0, BorisNSP.air_collision_)
    if Action.NSP_PP7_AIR != 0xF2 {
        error "Boris gun action IDs differ from the generated weapon ABI"
    }
    Character.add_new_action_params(BORIS, NSP_AR33_GROUND, 0xE4, File.BORIS_ANIM_NSP_AR33_GROUND, BorisNSP.moveset, 0x00000001)
    Character.add_new_action(BORIS, NSP_AR33_GROUND, 0xE4, ActionParams.NSP_AR33_GROUND, -1, BorisNSP.main_, 0, 0x800D8BB4, BorisNSP.ground_collision_)
    if Action.NSP_AR33_GROUND != 0xF3 {
        error "Boris gun action IDs differ from the generated weapon ABI"
    }
    Character.add_new_action_params(BORIS, NSP_AR33_AIR, 0xE5, File.BORIS_ANIM_NSP_AR33_AIR, BorisNSP.moveset, 0x00000001)
    Character.add_new_action(BORIS, NSP_AR33_AIR, 0xE5, ActionParams.NSP_AR33_AIR, -1, BorisNSP.main_, 0, 0x800D90E0, BorisNSP.air_collision_)
    if Action.NSP_AR33_AIR != 0xF4 {
        error "Boris gun action IDs differ from the generated weapon ABI"
    }
    Character.add_new_action_params(BORIS, NSP_KF7_GROUND, 0xE4, File.BORIS_ANIM_NSP_KF7_GROUND, BorisNSP.moveset, 0x00000001)
    Character.add_new_action(BORIS, NSP_KF7_GROUND, 0xE4, ActionParams.NSP_KF7_GROUND, -1, BorisNSP.main_, 0, 0x800D8BB4, BorisNSP.ground_collision_)
    if Action.NSP_KF7_GROUND != 0xF5 {
        error "Boris gun action IDs differ from the generated weapon ABI"
    }
    Character.add_new_action_params(BORIS, NSP_KF7_AIR, 0xE5, File.BORIS_ANIM_NSP_KF7_AIR, BorisNSP.moveset, 0x00000001)
    Character.add_new_action(BORIS, NSP_KF7_AIR, 0xE5, ActionParams.NSP_KF7_AIR, -1, BorisNSP.main_, 0, 0x800D90E0, BorisNSP.air_collision_)
    if Action.NSP_KF7_AIR != 0xF6 {
        error "Boris gun action IDs differ from the generated weapon ABI"
    }
    Character.add_new_action_params(BORIS, NSP_SNIPER_GROUND, 0xE4, File.BORIS_ANIM_NSP_SNIPER_GROUND, BorisNSP.moveset, 0x00000001)
    Character.add_new_action(BORIS, NSP_SNIPER_GROUND, 0xE4, ActionParams.NSP_SNIPER_GROUND, -1, BorisNSP.main_, 0, 0x800D8BB4, BorisNSP.ground_collision_)
    if Action.NSP_SNIPER_GROUND != 0xF7 {
        error "Boris gun action IDs differ from the generated weapon ABI"
    }
    Character.add_new_action_params(BORIS, NSP_SNIPER_AIR, 0xE5, File.BORIS_ANIM_NSP_SNIPER_AIR, BorisNSP.moveset, 0x00000001)
    Character.add_new_action(BORIS, NSP_SNIPER_AIR, 0xE5, ActionParams.NSP_SNIPER_AIR, -1, BorisNSP.main_, 0, 0x800D90E0, BorisNSP.air_collision_)
    if Action.NSP_SNIPER_AIR != 0xF8 {
        error "Boris gun action IDs differ from the generated weapon ABI"
    }
    Character.add_new_action_params(BORIS, NSP_MOONRAKER_GROUND, 0xE4, File.BORIS_ANIM_NSP_MOONRAKER_GROUND, BorisNSP.moveset, 0x00000001)
    Character.add_new_action(BORIS, NSP_MOONRAKER_GROUND, 0xE4, ActionParams.NSP_MOONRAKER_GROUND, -1, BorisNSP.main_, 0, 0x800D8BB4, BorisNSP.ground_collision_)
    if Action.NSP_MOONRAKER_GROUND != 0xF9 {
        error "Boris gun action IDs differ from the generated weapon ABI"
    }
    Character.add_new_action_params(BORIS, NSP_MOONRAKER_AIR, 0xE5, File.BORIS_ANIM_NSP_MOONRAKER_AIR, BorisNSP.moveset, 0x00000001)
    Character.add_new_action(BORIS, NSP_MOONRAKER_AIR, 0xE5, ActionParams.NSP_MOONRAKER_AIR, -1, BorisNSP.main_, 0, 0x800D90E0, BorisNSP.air_collision_)
    if Action.NSP_MOONRAKER_AIR != 0xFA {
        error "Boris gun action IDs differ from the generated weapon ABI"
    }
    Character.add_new_action_params(BORIS, NSP_ROCKET_GROUND, 0xE4, File.BORIS_ANIM_NSP_ROCKET_GROUND, BorisNSP.moveset, 0x00000001)
    Character.add_new_action(BORIS, NSP_ROCKET_GROUND, 0xE4, ActionParams.NSP_ROCKET_GROUND, -1, BorisNSP.main_, 0, 0x800D8BB4, BorisNSP.ground_collision_)
    if Action.NSP_ROCKET_GROUND != 0xFB {
        error "Boris gun action IDs differ from the generated weapon ABI"
    }
    Character.add_new_action_params(BORIS, NSP_ROCKET_AIR, 0xE5, File.BORIS_ANIM_NSP_ROCKET_AIR, BorisNSP.moveset, 0x00000001)
    Character.add_new_action(BORIS, NSP_ROCKET_AIR, 0xE5, ActionParams.NSP_ROCKET_AIR, -1, BorisNSP.main_, 0, 0x800D90E0, BorisNSP.air_collision_)
    if Action.NSP_ROCKET_AIR != 0xFC {
        error "Boris gun action IDs differ from the generated weapon ABI"
    }
    Character.add_new_action_params(BORIS, NSP_GOLDEN_GUN_GROUND, 0xE4, File.BORIS_ANIM_NSP_GOLDEN_GUN_GROUND, BorisNSP.moveset, 0x00000001)
    Character.add_new_action(BORIS, NSP_GOLDEN_GUN_GROUND, 0xE4, ActionParams.NSP_GOLDEN_GUN_GROUND, -1, BorisNSP.main_, 0, 0x800D8BB4, BorisNSP.ground_collision_)
    if Action.NSP_GOLDEN_GUN_GROUND != 0xFD {
        error "Boris gun action IDs differ from the generated weapon ABI"
    }
    Character.add_new_action_params(BORIS, NSP_GOLDEN_GUN_AIR, 0xE5, File.BORIS_ANIM_NSP_GOLDEN_GUN_AIR, BorisNSP.moveset, 0x00000001)
    Character.add_new_action(BORIS, NSP_GOLDEN_GUN_AIR, 0xE5, ActionParams.NSP_GOLDEN_GUN_AIR, -1, BorisNSP.main_, 0, 0x800D90E0, BorisNSP.air_collision_)
    if Action.NSP_GOLDEN_GUN_AIR != 0xFE {
        error "Boris gun action IDs differ from the generated weapon ABI"
    }
}


// Bit 0 releases the native cached joint locks. Exported tracks initialize
// every model-local transform. Other animations and gameplay stay native.
Character.edit_action_parameters(BORIS, Action.Idle, File.BORIS_ANIM_IDLE, -1, 0x00000001)
Character.edit_action_parameters(BORIS, Action.Taunt, File.BORIS_ANIM_TAUNT, BorisTaunt.moveset, 0x00000001)

// One authored walk cycle covers the three native walk states. Export derives
// all three cycle lengths from the Action for phase-preserving transitions.
// Retain native slope contouring; Falcon's walk scripts have no timed events.
Character.edit_action_parameters(BORIS, Action.Walk1, File.BORIS_ANIM_WALK, -1, 0x00000001)
Character.edit_action_parameters(BORIS, Action.Walk2, File.BORIS_ANIM_WALK, -1, 0x00000001)
Character.edit_action_parameters(BORIS, Action.Walk3, File.BORIS_ANIM_WALK, -1, 0x00000001)

// Boris owns every ordinary run/pivot pose. Native startup, stop and facing
// events retain their timing; Run uses the exported foot-contact markers.
Character.edit_action_parameters(BORIS, Action.Dash, File.BORIS_ANIM_DASH, -1, 0x00000001)
Character.edit_action_parameters(BORIS, Action.Run, File.BORIS_ANIM_RUN, BorisLocomotion.run_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, Action.RunBrake, File.BORIS_ANIM_RUN_BRAKE, -1, 0x00000001)
Character.edit_action_parameters(BORIS, Action.Turn, File.BORIS_ANIM_TURN, -1, 0x00000001)
Character.edit_action_parameters(BORIS, Action.TurnRun, File.BORIS_ANIM_TURN_RUN, -1, 0x00000001)
// The full-track turn has no native hidden TransN. Preserve its displacement
// through Boris's existing per-fighter action-change extension point.
Character.table_patch_start(on_action_changed, Character.id.BORIS, 0x4)
dw BorisMelee.on_action_changed_
OS.patch_end()

// Phase clips retain the native four-tick squat and independent forward/back
// jump lengths. Air/ground transitions remain collision- and engine-owned.
// Backward clips intentionally use the same complete-track flags as forward
// clips, without Falcon's hidden XRotN joint from the native backflips.
Character.edit_action_parameters(BORIS, Action.JumpSquat, File.BORIS_ANIM_JUMP_SQUAT, -1, 0x00000001)
Character.edit_action_parameters(BORIS, Action.ShieldJumpSquat, File.BORIS_ANIM_JUMP_SQUAT, -1, 0x00000001)
Character.edit_action_parameters(BORIS, Action.JumpF, File.BORIS_ANIM_JUMP, -1, 0x00000001)
Character.edit_action_parameters(BORIS, Action.JumpB, File.BORIS_ANIM_JUMP_BACK, -1, 0x00000001)
Character.edit_action_parameters(BORIS, Action.JumpAerialF, File.BORIS_ANIM_JUMP_AERIAL, -1, 0x00000001)
Character.edit_action_parameters(BORIS, Action.JumpAerialB, File.BORIS_ANIM_JUMP_AERIAL_BACK, -1, 0x00000001)
Character.edit_action_parameters(BORIS, Action.Fall, File.BORIS_ANIM_FALL, -1, 0x00000001)
Character.edit_action_parameters(BORIS, Action.FallAerial, File.BORIS_ANIM_FALL, -1, 0x00000001)
// Both native landings share an eleven-tick resource. Their inherited entry
// rates remain 1.0 (light) and 0.5 (heavy), preserving recovery/interrupt time.
Character.edit_action_parameters(BORIS, Action.LandingLight, File.BORIS_ANIM_LANDING, -1, 0x00000001)
Character.edit_action_parameters(BORIS, Action.LandingHeavy, File.BORIS_ANIM_LANDING, -1, 0x00000001)

// Own both neutral-special action records and entry points. InputDelay retains
// the native dispatch and the normal B-button held-item precedence.
Character.edit_action_parameters(BORIS, 0xE4, File.BORIS_ANIM_NSP_GROUND, BorisNSP.moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xE5, File.BORIS_ANIM_NSP_AIR, BorisNSP.moveset, 0x00000001)
Character.edit_action(BORIS, 0xE4, 0x12, BorisNSP.main_, 0, 0x800D8BB4, BorisNSP.ground_collision_)
Character.edit_action(BORIS, 0xE5, 0x12, BorisNSP.main_, 0, 0x800D90E0, BorisNSP.air_collision_)
// Dedicated throw occupies Boris's unused former Falcon Kick states. All
// native kick entries are already replaced by DSP; Falcon Dive starts at EB.
Character.edit_action_parameters(BORIS, 0xE8, File.BORIS_ANIM_KNIFE_GROUND, BorisNSP.moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xE9, File.BORIS_ANIM_KNIFE_AIR, BorisNSP.moveset, 0x00000001)
Character.edit_action(BORIS, 0xE8, 0x12, BorisNSP.knife_main_, 0, 0x800D8BB4, BorisNSP.knife_ground_collision_)
Character.edit_action(BORIS, 0xE9, 0x12, BorisNSP.knife_main_, 0, 0x800D90E0, BorisNSP.knife_air_collision_)
Character.table_patch_start(ground_nsp, Character.id.BORIS, 0x4)
dw BorisNSP.initial_ground_
OS.patch_end()
Character.table_patch_start(air_nsp, Character.id.BORIS, 0x4)
dw BorisNSP.initial_air_
OS.patch_end()

// Own both Down B entries explicitly: native air entry used E9, while Boris
// uses E6/E7. No callback reaches the old kick launch/landing/recoil states.
// Up B 0xEB/0xEE are fully replaced by BorisUSP below; native 0xEC/0xED stay unreachable.
Character.edit_action_parameters(BORIS, 0xE6, File.BORIS_ANIM_DSP_GROUND, BorisDSP.moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xE7, File.BORIS_ANIM_DSP_AIR, BorisDSP.moveset, 0x00000001)
Character.edit_action(BORIS, 0xE6, -1, BorisDSP.main_, 0, 0x800D8BB4, BorisDSP.ground_collision_)
Character.edit_action(BORIS, 0xE7, -1, BorisDSP.main_, 0, 0x800D90E0, BorisDSP.air_collision_)
Character.table_patch_start(ground_dsp, Character.id.BORIS, 0x4)
dw BorisDSP.initial_ground_
OS.patch_end()
Character.table_patch_start(air_dsp, Character.id.BORIS, 0x4)
dw BorisDSP.initial_air_
OS.patch_end()
// Own both Up B entries completely: the keyboard flip replaces native Falcon
// Dive. Staling -1 preserves the native attack metadata; no callback ever
// registers the native catch, so 0xEC/0xED remain unreachable native records.
Character.edit_action_parameters(BORIS, 0xEB, File.BORIS_ANIM_USP_GROUND, BorisUSPData.moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xEE, File.BORIS_ANIM_USP_AIR, BorisUSPData.moveset, 0x00000001)
Character.edit_action(BORIS, 0xEB, -1, BorisUSP.main_, 0x80160370, BorisUSP.physics_, BorisUSP.collision_)
Character.edit_action(BORIS, 0xEE, -1, BorisUSP.main_, 0x80160370, BorisUSP.physics_, BorisUSP.collision_)
Character.table_patch_start(ground_usp, Character.id.BORIS, 0x4)
dw BorisUSP.initial_ground_
OS.patch_end()
Character.table_patch_start(air_usp, Character.id.BORIS, 0x4)
dw BorisUSP.initial_air_
OS.patch_end()
Character.table_patch_start(initial_script, Character.id.BORIS, 0x4)
dw BorisNSP.initial_script_
OS.patch_end()

// Captain's grounded callback at 0x800DE440 clears passive word 0xADC in
// the delay slot at 0x800DE444. Boris owns that word as weapon selection.
// Skip only that inherited clear; native landing and AirDodge reset remain.
Character.table_patch_start(grounded_script, Character.id.BORIS, 0x4)
dw Character.grounded_script.DISABLED
OS.patch_end()

// Complete-track Slapper attacks replace the donor feet/weapon events.
// Hidden TransN flags are intentionally cleared: these Actions have no
// hidden joint tracks. BorisMelee supplies native ledge displacement only.
Character.edit_action_parameters(BORIS, 0xBE, File.BORIS_ANIM_JAB1, BorisMeleeData.JAB1_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xBF, File.BORIS_ANIM_JAB2, BorisMeleeData.JAB2_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xDC, File.BORIS_ANIM_JAB3, BorisMeleeData.JAB3_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xDD, File.BORIS_ANIM_RAPID_START, BorisMeleeData.RAPID_START_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xDE, File.BORIS_ANIM_RAPID_LOOP, BorisMeleeData.RAPID_LOOP_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xDF, File.BORIS_ANIM_RAPID_END, BorisMeleeData.RAPID_END_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xC0, File.BORIS_ANIM_DASH_ATTACK, BorisMeleeData.DASH_ATTACK_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xC1, File.BORIS_ANIM_FTILT_HIGH, BorisMeleeData.FTILT_HIGH_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xC2, File.BORIS_ANIM_FTILT_MIDHIGH, BorisMeleeData.FTILT_MIDHIGH_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xC3, File.BORIS_ANIM_FTILT, BorisMeleeData.FTILT_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xC4, File.BORIS_ANIM_FTILT_MIDLOW, BorisMeleeData.FTILT_MIDLOW_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xC5, File.BORIS_ANIM_FTILT_LOW, BorisMeleeData.FTILT_LOW_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xC7, File.BORIS_ANIM_UTILT, BorisMeleeData.UTILT_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xC9, File.BORIS_ANIM_DTILT, BorisMeleeData.DTILT_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xCA, File.BORIS_ANIM_FSMASH_HIGH, BorisMeleeData.FSMASH_HIGH_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xCC, File.BORIS_ANIM_FSMASH, BorisMeleeData.FSMASH_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xCE, File.BORIS_ANIM_FSMASH_LOW, BorisMeleeData.FSMASH_LOW_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xCF, File.BORIS_ANIM_USMASH, BorisMeleeData.USMASH_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xD0, File.BORIS_ANIM_DSMASH, BorisMeleeData.DSMASH_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xD1, File.BORIS_ANIM_NAIR, BorisMeleeData.NAIR_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xD2, File.BORIS_ANIM_FAIR, BorisMeleeData.FAIR_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xD3, File.BORIS_ANIM_BAIR, BorisMeleeData.BAIR_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xD4, File.BORIS_ANIM_UAIR, BorisMeleeData.UAIR_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xD5, File.BORIS_ANIM_DAIR, BorisMeleeData.DAIR_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xD7, File.BORIS_ANIM_LANDING_FAIR, BorisMeleeData.LANDING_FAIR_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xD8, File.BORIS_ANIM_LANDING_BAIR, BorisMeleeData.LANDING_BAIR_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xDB, File.BORIS_ANIM_MELEE_LANDING, BorisMeleeData.MELEE_LANDING_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0x4F, File.BORIS_ANIM_GETUP_FRONT, BorisMeleeData.GETUP_FRONT_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0x50, File.BORIS_ANIM_GETUP_BACK, BorisMeleeData.GETUP_BACK_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0x5C, File.BORIS_ANIM_LEDGE_QUICK1, BorisMeleeData.LEDGE_QUICK1_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0x5D, File.BORIS_ANIM_LEDGE_QUICK2, BorisMeleeData.LEDGE_QUICK2_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0x5E, File.BORIS_ANIM_LEDGE_SLOW1, BorisMeleeData.LEDGE_SLOW1_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0x5F, File.BORIS_ANIM_LEDGE_SLOW2, BorisMeleeData.LEDGE_SLOW2_moveset, 0x00000001)

// Native table-based entries/interrupts stay intact. Captain-only main
// dispatch is scoped to Boris and full-track ground clips use friction.
Character.edit_action(BORIS, 0xDC, -1, BorisMelee.jab3_main_, -1, 0x800D8BB4, -1)
Character.edit_action(BORIS, 0xDD, -1, -1, -1, 0x800D8BB4, -1)
Character.edit_action(BORIS, 0xDE, -1, -1, -1, 0x800D8BB4, -1)
Character.edit_action(BORIS, 0xDF, -1, -1, -1, 0x800D8BB4, -1)
