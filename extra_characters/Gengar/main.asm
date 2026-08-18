// Gameplay-first VS baseline. The custom Dedede/Gengar action layer below is
// retained for later reintroduction, but disabled until its spawn corruption
// is isolated action by action.
scope Gengar {
    scope Action {
        // Captain's native table ends at 0xEE. Keep Gengar's private special
        // states contiguous so no Captain or multi-jump state is overwritten.
        constant NSP_Ground_Begin(0x0EF)
        constant NSP_Ground_Charge(0x0F0)
        constant NSP_Ground_Shoot(0x0F1)
        constant NSP_Air_Begin(0x0F2)
        constant NSP_Air_Charge(0x0F3)
        constant NSP_Air_Shoot(0x0F4)
        constant USP_Ground_Begin(0x0F5)
        constant USP_Ground_Move(0x0F6)
        constant USP_Ground_End(0x0F7)
        constant USP_Air_Begin(0x0F8)
        constant USP_Air_Move(0x0F9)
        constant USP_Air_End(0x0FA)
    }
}

include "./GengarSpecial.asm"

if 0 {
// Gengar vertical-slice integration on a matched native Dedede container.
// Keep the donor main/character binaries and config offsets together.

scope Gengar {
    scope Action {
        // Dedede/Kirby multi-jump states must remain at 0xDF-0xE3.
        constant Jump2(0x0DF)
        constant Jump3(0x0E0)
        constant Jump4(0x0E1)
        constant Jump5(0x0E2)
        constant Jump6(0x0E3)

        constant USP_Ground_Begin(0x0E4)
        constant USP_Ground_Move(0x0E5)
        constant USP_Ground_End(0x0E6)
        constant NSP_Ground_Begin(0x0E7)
        constant NSP_Ground_Charge(0x0E8)
        constant USP_Air_Begin(0x0E9)
        constant NSP_Ground_Shoot(0x0ED)
        constant NSP_Air_Begin(0x0F0)
        constant NSP_Air_Charge(0x0F1)
        constant USP_Air_Move(0x0F2)
        constant USP_Air_End(0x0F3)
        constant NSP_Air_Shoot(0x0F5)
        constant DSP_Ground(0x0F8)
        constant DSP_Air(0x0FB)
        constant JabLoopStart(0x0FC)
        constant JabLoop(0x0FD)
        constant JabLoopEnd(0x0FE)
    }

    // Mewtwo's combat scripts, played on Dedede's animation skeleton. Keeping
    // the donor animation files prevents joint-count mismatches while the
    // custom Gengar animation bank is authored.
    // The +EXTRA processor inserts every file in moveset/ before this source,
    // using its filename as the symbol. Compose throw prefixes around those
    // generated symbols instead of inserting the binaries a second time.
    GRAB_SCRIPT:; Moveset.THROW_DATA(GRAB_RELEASE_DATA); Moveset.GO_TO(GRAB)
    FTHROW_SCRIPT:; Moveset.CONCURRENT_STREAM(THROW_CONCURRENT); Moveset.THROW_DATA(FORWARD_THROW_DATA); Moveset.GO_TO(FORWARD_THROW)
    BTHROW_SCRIPT:; Moveset.CONCURRENT_STREAM(THROW_CONCURRENT); Moveset.THROW_DATA(BACK_THROW_DATA); Moveset.GO_TO(BACK_THROW)

    // Route foundational states to external Dedede animations, matching the
    // native donor skeleton used by the current gameplay-first baseline.
    Character.edit_action_parameters(GENGAR, Action.Entry,           File.DEDEDE_IDLE,          Dedede.IDLE,              -1)
    Character.edit_action_parameters(GENGAR, 0x006,                  File.DEDEDE_IDLE,          Dedede.IDLE,              -1)
    Character.edit_action_parameters(GENGAR, Action.ReviveWait,      File.DEDEDE_IDLE,          Dedede.IDLE,              -1)
    Character.edit_action_parameters(GENGAR, Action.Idle,            File.DEDEDE_IDLE,          Dedede.IDLE,              -1)
    Character.edit_action_parameters(GENGAR, Action.Walk1,           File.DEDEDE_WALK_1,        -1,                       -1)
    Character.edit_action_parameters(GENGAR, Action.Walk2,           File.DEDEDE_WALK_2,        -1,                       -1)
    Character.edit_action_parameters(GENGAR, Action.Walk3,           File.DEDEDE_WALK_3,        -1,                       -1)
    Character.edit_action_parameters(GENGAR, Action.Dash,            File.DEDEDE_DASH,          Dedede.DASH,              -1)
    Character.edit_action_parameters(GENGAR, Action.Run,             File.DEDEDE_RUN,           Dedede.RUN,               -1)
    Character.edit_action_parameters(GENGAR, Action.RunBrake,        File.DEDEDE_RUN_BRAKE,     -1,                       -1)
    Character.edit_action_parameters(GENGAR, Action.Turn,            File.DEDEDE_TURN,          Dedede.TURN,              -1)
    Character.edit_action_parameters(GENGAR, Action.TurnRun,         File.DEDEDE_TURN_RUN,      -1,                       -1)
    Character.edit_action_parameters(GENGAR, Action.JumpSquat,       File.DEDEDE_LANDING,       -1,                       -1)
    Character.edit_action_parameters(GENGAR, Action.ShieldJumpSquat, File.DEDEDE_LANDING,       -1,                       -1)
    Character.edit_action_parameters(GENGAR, Action.JumpF,           File.DEDEDE_JUMP_F,        Dedede.JUMP,              -1)
    Character.edit_action_parameters(GENGAR, Action.JumpB,           File.DEDEDE_JUMP_B,        Dedede.JUMP,              -1)
    Character.edit_action_parameters(GENGAR, Action.Fall,            File.DEDEDE_FALL,          -1,                       -1)
    Character.edit_action_parameters(GENGAR, Action.FallAerial,      File.DEDEDE_FALL_AERIAL,   -1,                       -1)
    Character.edit_action_parameters(GENGAR, Action.Crouch,          File.DEDEDE_CROUCH,        Dedede.CROUCH,            -1)
    Character.edit_action_parameters(GENGAR, Action.CrouchIdle,      File.DEDEDE_CROUCH_IDLE,   Dedede.CROUCH_IDLE,       -1)
    Character.edit_action_parameters(GENGAR, Action.CrouchEnd,       File.DEDEDE_CROUCH_END,    -1,                       -1)
    Character.edit_action_parameters(GENGAR, Action.LandingLight,    File.DEDEDE_LANDING,       -1,                       -1)
    Character.edit_action_parameters(GENGAR, Action.LandingHeavy,    File.DEDEDE_LANDING,       -1,                       -1)

    Character.edit_action_parameters(GENGAR, Action.Grab,       File.DEDEDE_GRAB,         GRAB_SCRIPT,  0x10000000)
    Character.edit_action_parameters(GENGAR, Action.GrabPull,   File.DEDEDE_GRAB_PULL,    GRAB_PULL,    0x10000000)
    Character.edit_action_parameters(GENGAR, Action.ThrowF,     File.DEDEDE_THROW_F,      FTHROW_SCRIPT, 0x10000000)
    Character.edit_action_parameters(GENGAR, Action.ThrowB,     File.DEDEDE_THROW_B,      BTHROW_SCRIPT, 0x10000000)
    Character.edit_action_parameters(GENGAR, Action.Jab1,       File.DEDEDE_JAB_1,        JAB_1,        0x00000000)
    Character.edit_action_parameters(GENGAR, Action.Jab2,       0,                        0x80000000,   0x00000000)
    Character.edit_action_parameters(GENGAR, Action.DashAttack, File.DEDEDE_DASH_ATTACK,  DASH_ATTACK,  0x40000000)
    Character.edit_action_parameters(GENGAR, Action.FTiltHigh,  File.DEDEDE_F_TILT,       FORWARD_TILT_HIGH, 0x00000000)
    Character.edit_action_parameters(GENGAR, Action.FTilt,      File.DEDEDE_F_TILT,       FORWARD_TILT,      0x00000000)
    Character.edit_action_parameters(GENGAR, Action.FTiltLow,   File.DEDEDE_F_TILT,       FORWARD_TILT_LOW,  0x00000000)
    Character.edit_action_parameters(GENGAR, Action.UTilt,      File.DEDEDE_U_TILT,       UP_TILT,           0x00000000)
    Character.edit_action_parameters(GENGAR, Action.DTilt,      File.DEDEDE_D_TILT,       DOWN_TILT,         0x00000000)
    Character.edit_action_parameters(GENGAR, Action.FSmashHigh, File.DEDEDE_F_SMASH,      FORWARD_SMASH_HIGH, 0x00000000)
    Character.edit_action_parameters(GENGAR, Action.FSmash,     File.DEDEDE_F_SMASH,      FORWARD_SMASH,      0x00000000)
    Character.edit_action_parameters(GENGAR, Action.FSmashLow,  File.DEDEDE_F_SMASH,      FORWARD_SMASH_LOW,  0x00000000)
    Character.edit_action_parameters(GENGAR, Action.USmash,     File.DEDEDE_U_SMASH,      UP_SMASH,           0x00000000)
    Character.edit_action_parameters(GENGAR, Action.DSmash,     File.DEDEDE_D_SMASH,      DOWN_SMASH,         0x00000000)
    Character.edit_action_parameters(GENGAR, Action.AttackAirN, File.DEDEDE_ATTACK_AIR_N, NEUTRAL_AERIAL,     0x00000000)
    Character.edit_action_parameters(GENGAR, Action.AttackAirF, File.DEDEDE_ATTACK_AIR_F, FORWARD_AERIAL,     0x10000000)
    Character.edit_action_parameters(GENGAR, Action.AttackAirB, File.DEDEDE_ATTACK_AIR_B, BACK_AERIAL,        0x00000000)
    Character.edit_action_parameters(GENGAR, Action.AttackAirU, File.DEDEDE_ATTACK_AIR_U, UP_AERIAL,          0x00000000)
    Character.edit_action_parameters(GENGAR, Action.AttackAirD, File.DEDEDE_ATTACK_AIR_D, DOWN_AERIAL,        0x00000000)
    Character.edit_action_parameters(GENGAR, Action.LandingAirN, File.DEDEDE_LANDING,     NEUTRAL_AERIAL_LANDING, 0x00000000)
    Character.edit_action_parameters(GENGAR, Action.LandingAirF, File.DEDEDE_LANDING,     FORWARD_AERIAL_LANDING, 0x00000000)

    // Dedede/Kirby six-jump state table. The shared physics hook added by
    // kirby_jumps supplies Gengar's per-jump height decay.
    Character.edit_action_parameters(GENGAR, Action.JumpAerialF, File.DEDEDE_JUMP_AERIAL_1, JUMP_2, 0x0F000000)
    Character.edit_action_parameters(GENGAR, Action.JumpAerialB, File.DEDEDE_JUMP_AERIAL_1, JUMP_2, 0x0F000000)
    Character.edit_action_parameters(GENGAR, Action.Jump2, File.DEDEDE_JUMP_AERIAL_1, JUMP_2, 0x0F000000)
    Character.edit_action_parameters(GENGAR, Action.Jump3, File.DEDEDE_JUMP_AERIAL_1, JUMP_2, 0x0F000000)
    Character.edit_action_parameters(GENGAR, Action.Jump4, File.DEDEDE_JUMP_AERIAL_1, JUMP_2, 0x0F000000)
    Character.edit_action_parameters(GENGAR, Action.Jump5, File.DEDEDE_JUMP_AERIAL_1, JUMP_2, 0x0F000000)
    Character.edit_action_parameters(GENGAR, Action.Jump6, File.DEDEDE_JUMP_AERIAL_2, JUMP_2, 0x0F000000)
    Character.edit_action(GENGAR, Action.Jump2, -1, 0x8013FB00, 0x8013FB2C, 0x8013FC4C, 0x800DE978)
    Character.edit_action(GENGAR, Action.Jump3, -1, 0x8013FB00, 0x8013FB2C, 0x8013FC4C, 0x800DE978)
    Character.edit_action(GENGAR, Action.Jump4, -1, 0x8013FB00, 0x8013FB2C, 0x8013FC4C, 0x800DE978)
    Character.edit_action(GENGAR, Action.Jump5, -1, 0x8013FB00, 0x8013FB2C, 0x8013FC4C, 0x800DE978)
    Character.edit_action(GENGAR, Action.Jump6, -1, 0x8013FB00, 0x8013FB2C, 0x8013FC4C, 0x800DE978)

    // Existing Captain action slots through 0xEE.
    Character.edit_action_parameters(GENGAR, Action.NSP_Ground_Begin,  File.DEDEDE_NSP_BEGIN, NSPG_BEGIN,  0x10000000)
    Character.edit_action_parameters(GENGAR, Action.NSP_Ground_Charge, File.DEDEDE_NSP_LOOP,  NSPG_CHARGE, 0x10000000)
    Character.edit_action_parameters(GENGAR, Action.NSP_Ground_Shoot,  File.DEDEDE_NSP_SPIT,  NSPG_SHOOT,  0x10000000)
    Character.edit_action_parameters(GENGAR, Action.USP_Ground_Begin, File.DEDEDE_USP_BEGIN, USP_BEGIN, 0)
    Character.edit_action_parameters(GENGAR, Action.USP_Ground_End,   File.DEDEDE_USP_LAND,  USP_END,   0)
    Character.edit_action_parameters(GENGAR, Action.USP_Air_Begin,    File.DEDEDE_USP_BEGIN, USP_BEGIN, 0)
    Character.edit_action(GENGAR, Action.NSP_Ground_Begin,  0x12, GengarNSP.begin_main_, 0x8015D464, 0x800D8BB4, GengarNSP.ground_begin_collision_)
    Character.edit_action(GENGAR, Action.NSP_Ground_Charge, 0x12, GengarNSP.charge_main_, GengarNSP.ground_charge_interrupt_, 0x800D8BB4, GengarNSP.ground_charge_collision_)
    Character.edit_action(GENGAR, Action.NSP_Ground_Shoot,  0x12, GengarNSP.shoot_main_, 0, 0x800D8BB4, GengarNSP.ground_shoot_collision_)
    Character.edit_action(GENGAR, Action.USP_Ground_Begin, 0x11, GengarUSP.begin_main_, 0, 0x800D8BB4, GengarUSP.ground_begin_collision_)
    Character.edit_action(GENGAR, Action.USP_Ground_Move,  0x11, GengarUSP.move_main_,  0, GengarUSP.move_physics_, GengarUSP.ground_move_collision_)
    Character.edit_action(GENGAR, Action.USP_Ground_End,   0x11, GengarUSP.ground_end_main_, 0, 0x800D8BB4, GengarUSP.end_collision_)
    Character.edit_action(GENGAR, Action.USP_Air_Begin, 0x11, GengarUSP.begin_main_, 0, 0x800D91EC, GengarUSP.air_begin_collision_)

    // Captain's parent table ends at 0xEE, so additions must be emitted in
    // exact numeric order. Unused slots are intentional padding.
    Character.add_new_action_params(GENGAR, GENGAR_UNUSED_EF,       -1, File.DEDEDE_IDLE,      0x80000000, 0)
    Character.add_new_action_params(GENGAR, GENGAR_NSP_AIR_BEGIN,   -1, File.DEDEDE_NSP_BEGIN, NSPA_BEGIN,  0x10000000)
    Character.add_new_action_params(GENGAR, GENGAR_NSP_AIR_CHARGE,  -1, File.DEDEDE_NSP_LOOP,  NSPA_CHARGE, 0x10000000)
    Character.add_new_action_params(GENGAR, GENGAR_USP_AIR_MOVE,    -1, File.DEDEDE_USP_LOOP,   0x80000000, 0)
    Character.add_new_action_params(GENGAR, GENGAR_USP_AIR_END,     -1, File.DEDEDE_USP_LAND,  USP_END,     0)
    Character.add_new_action_params(GENGAR, GENGAR_UNUSED_F4,       -1, File.DEDEDE_IDLE,      0x80000000, 0)
    Character.add_new_action_params(GENGAR, GENGAR_NSP_AIR_SHOOT,   -1, File.DEDEDE_NSP_SPIT,  NSPA_SHOOT,  0x10000000)
    Character.add_new_action_params(GENGAR, GENGAR_UNUSED_F6,       -1, File.DEDEDE_IDLE,      0x80000000, 0)
    Character.add_new_action_params(GENGAR, GENGAR_UNUSED_F7,       -1, File.DEDEDE_IDLE,      0x80000000, 0)
    Character.add_new_action_params(GENGAR, GENGAR_DSP_GROUND,      -1, File.DEDEDE_DSP_BEGIN, DSP,         0x10000000)
    Character.add_new_action_params(GENGAR, GENGAR_UNUSED_F9,       -1, File.DEDEDE_IDLE,      0x80000000, 0)
    Character.add_new_action_params(GENGAR, GENGAR_UNUSED_FA,       -1, File.DEDEDE_IDLE,      0x80000000, 0)
    Character.add_new_action_params(GENGAR, GENGAR_DSP_AIR,         -1, File.DEDEDE_DSP_BEGIN, DSP,         0x10000000)
    Character.add_new_action_params(GENGAR, GENGAR_JAB_LOOP_START,  -1, File.DEDEDE_JAB_2,     JAB_LOOP_START, 0)
    Character.add_new_action_params(GENGAR, GENGAR_JAB_LOOP,        -1, File.DEDEDE_JAB_2,     JAB_LOOP,       0)
    Character.add_new_action_params(GENGAR, GENGAR_JAB_LOOP_END,    -1, File.DEDEDE_JAB_2,     0x80000000,    0)

    Character.add_new_action(GENGAR, GENGAR_UNUSED_EF,      -1, ActionParams.GENGAR_UNUSED_EF,      0,    0x800D94C4, 0, 0x800D8BB4, 0x800DDF44)
    Character.add_new_action(GENGAR, GENGAR_NSP_AIR_BEGIN,  -1, ActionParams.GENGAR_NSP_AIR_BEGIN,  0x12, GengarNSP.begin_main_, 0x8015D464, 0x800D90E0, GengarNSP.air_begin_collision_)
    Character.add_new_action(GENGAR, GENGAR_NSP_AIR_CHARGE, -1, ActionParams.GENGAR_NSP_AIR_CHARGE, 0x12, GengarNSP.charge_main_, GengarNSP.air_charge_interrupt_, 0x800D91EC, GengarNSP.air_charge_collision_)
    Character.add_new_action(GENGAR, GENGAR_USP_AIR_MOVE,   -1, ActionParams.GENGAR_USP_AIR_MOVE,   0x11, GengarUSP.move_main_, 0, GengarUSP.move_physics_, GengarUSP.air_move_collision_)
    Character.add_new_action(GENGAR, GENGAR_USP_AIR_END,    -1, ActionParams.GENGAR_USP_AIR_END,    0x11, GengarUSP.air_end_main_, 0, 0x800D91EC, GengarUSP.end_collision_)
    Character.add_new_action(GENGAR, GENGAR_UNUSED_F4,      -1, ActionParams.GENGAR_UNUSED_F4,      0,    0x800D94C4, 0, 0x800D8BB4, 0x800DDF44)
    Character.add_new_action(GENGAR, GENGAR_NSP_AIR_SHOOT,  -1, ActionParams.GENGAR_NSP_AIR_SHOOT,  0x12, GengarNSP.shoot_main_, 0, 0x800D91EC, GengarNSP.air_shoot_collision_)
    Character.add_new_action(GENGAR, GENGAR_UNUSED_F6,      -1, ActionParams.GENGAR_UNUSED_F6,      0,    0x800D94C4, 0, 0x800D8BB4, 0x800DDF44)
    Character.add_new_action(GENGAR, GENGAR_UNUSED_F7,      -1, ActionParams.GENGAR_UNUSED_F7,      0,    0x800D94C4, 0, 0x800D8BB4, 0x800DDF44)
    Character.add_new_action(GENGAR, GENGAR_DSP_GROUND,     -1, ActionParams.GENGAR_DSP_GROUND,     0x1E, 0x800D94C4, 0, 0x800D8BB4, GengarDSP.ground_collision_)
    Character.add_new_action(GENGAR, GENGAR_UNUSED_F9,      -1, ActionParams.GENGAR_UNUSED_F9,      0,    0x800D94C4, 0, 0x800D8BB4, 0x800DDF44)
    Character.add_new_action(GENGAR, GENGAR_UNUSED_FA,      -1, ActionParams.GENGAR_UNUSED_FA,      0,    0x800D94C4, 0, 0x800D8BB4, 0x800DDF44)
    Character.add_new_action(GENGAR, GENGAR_DSP_AIR,        -1, ActionParams.GENGAR_DSP_AIR,        0x1E, 0x800D94E8, 0, 0x800D91EC, GengarDSP.air_collision_)
    Character.add_new_action(GENGAR, GENGAR_JAB_LOOP_START, -1, ActionParams.GENGAR_JAB_LOOP_START, 0x4, 0x8014F0D0, 0, 0x800D8BB4, 0x800DDF44)
    Character.add_new_action(GENGAR, GENGAR_JAB_LOOP,       -1, ActionParams.GENGAR_JAB_LOOP,       0x4, 0x8014F2A8, 0x8014F388, 0x800D8BB4, 0x800DDF44)
    Character.add_new_action(GENGAR, GENGAR_JAB_LOOP_END,   -1, ActionParams.GENGAR_JAB_LOOP_END,   0x4, 0x800D94C4, 0, 0x800D8BB4, 0x800DDF44)

    // Mewtwo's first jab normally enters a rapid-jab subsystem through a
    // character-ID patch. Gengar uses the general action replacement table.
    rapid_jab_action_map:
    dh Action.Jab2; dh Action.JabLoopStart
    dh 0xFFFF; dh 0xFFFF
    Character.table_patch_start(action_replace_map, Character.id.GENGAR, 0x4)
    dw rapid_jab_action_map
    OS.patch_end()

    Character.table_patch_start(ground_nsp, Character.id.GENGAR, 0x4)
    dw GengarNSP.ground_begin_initial_
    OS.patch_end()
    Character.table_patch_start(air_nsp, Character.id.GENGAR, 0x4)
    dw GengarNSP.air_begin_initial_
    OS.patch_end()
    Character.table_patch_start(ground_usp, Character.id.GENGAR, 0x4)
    dw GengarUSP.ground_begin_initial_
    OS.patch_end()
    Character.table_patch_start(air_usp, Character.id.GENGAR, 0x4)
    dw GengarUSP.air_begin_initial_
    OS.patch_end()
    Character.table_patch_start(ground_dsp, Character.id.GENGAR, 0x4)
    dw GengarDSP.ground_initial_
    OS.patch_end()
    Character.table_patch_start(air_dsp, Character.id.GENGAR, 0x4)
    dw GengarDSP.air_initial_
    OS.patch_end()

    // Keep costume selection deterministic while Gengar-specific palettes are
    // authored. These are Dedede's six valid donor costumes.
    Character.set_default_costumes(Character.id.GENGAR, 0, 1, 2, 3, 4, 5, 0)
}
}

scope GengarVSBaseline {
    // The Stadium Gengar visual pair plus the untouched Captain parent action
    // table is the smallest verified combination that enters a VS match.
    Character.set_default_costumes(Character.id.GENGAR, 0, 1, 2, 3, 4, 5, 0)

    // CSS-only face control. Captain's special part 0x0C already has a valid
    // variant table in character.bin. Open eyes are embedded in body Part00
    // so CPU panels cannot expose a hole. Variant 0 clears the eyelid overlay;
    // variant 1 draws the closed eyelid geometry over those eyes.
    // The animation resource remains independently replaceable; this command
    // stream owns only blink timing.
    scope CSS_MODEL {
        constant BODY_SHOW(0xA0000000)
        constant OPEN_EYES(0xA0600000)
        constant CLOSED_EYES(0xA0600001)
    }

    CSS_LOOP:
    dw CSS_MODEL.OPEN_EYES
    Moveset.WAIT(48)                 // frames 0-47: neutral / closing beat
    dw CSS_MODEL.CLOSED_EYES
    Moveset.WAIT(3)                  // frames 48-50: fully closed
    dw CSS_MODEL.OPEN_EYES
    Moveset.WAIT(39)                 // frames 51-89: neutral
    Moveset.GO_TO(CSS_LOOP)

    // CSS.bin is compiled against the accepted 26-joint hierarchy and keys
    // only part 0. The command stream independently swaps part 0x0C variants.
    // This changes menu action 0 only; gameplay actions continue using the
    // working Captain-parent animation table.
    Character.edit_menu_action_parameters(GENGAR, 0x0, File.GENGAR_ANIM_CSS, CSS_LOOP, -1)

    // Gengar-owned fixed-strength Shadow Ball states. These extend Captain's
    // table after 0xEE instead of replacing Falcon's special-action records.
    // Reuse finite, skeleton-compatible Captain animations; GengarSpecial
    // supplies all movement, projectile, and collision behavior. Charge slots
    // remain inert numeric padding, and Teleport stays gated off until neutral
    // B passes its live interruption/repetition gates.
    // add_new_action_params can only clone entries from the parent's extra
    // action table (0xDC+). Cloning common actions such as Action.Jab1 reads
    // before Captain's table and produces an invalid animation pointer.
    Character.add_new_action_params(GENGAR, GENGAR_NSP_GROUND_BEGIN,  Action.CAPTAIN.Jab3, -1, 0x80000000, 0x10000000)
    Character.add_new_action_params(GENGAR, GENGAR_NSP_GROUND_CHARGE, Action.CAPTAIN.Jab3, -1, 0x80000000, 0)
    Character.add_new_action_params(GENGAR, GENGAR_NSP_GROUND_SHOOT,  Action.CAPTAIN.Jab3, -1, 0x80000000, 0x10000000)
    Character.add_new_action_params(GENGAR, GENGAR_NSP_AIR_BEGIN,     Action.CAPTAIN.Jab3, -1, 0x80000000, 0x10000000)
    Character.add_new_action_params(GENGAR, GENGAR_NSP_AIR_CHARGE,    Action.CAPTAIN.Jab3, -1, 0x80000000, 0)
    Character.add_new_action_params(GENGAR, GENGAR_NSP_AIR_SHOOT,     Action.CAPTAIN.Jab3, -1, 0x80000000, 0x10000000)

    Character.add_new_action(GENGAR, GENGAR_NSP_GROUND_BEGIN,  -1, ActionParams.GENGAR_NSP_GROUND_BEGIN,  0x12, GengarNSP.fixed_begin_main_, 0, 0x800D8BB4, GengarNSP.ground_begin_collision_)
    Character.add_new_action(GENGAR, GENGAR_NSP_GROUND_CHARGE, -1, ActionParams.GENGAR_NSP_GROUND_CHARGE, 0, 0x800D94C4, 0, 0x800D8BB4, 0x800DDF44)
    Character.add_new_action(GENGAR, GENGAR_NSP_GROUND_SHOOT,  -1, ActionParams.GENGAR_NSP_GROUND_SHOOT,  0x12, GengarNSP.shoot_main_, 0, 0x800D8BB4, GengarNSP.ground_shoot_collision_)
    Character.add_new_action(GENGAR, GENGAR_NSP_AIR_BEGIN,     -1, ActionParams.GENGAR_NSP_AIR_BEGIN,     0x12, GengarNSP.fixed_begin_main_, 0, 0x800D90E0, GengarNSP.air_begin_collision_)
    Character.add_new_action(GENGAR, GENGAR_NSP_AIR_CHARGE,    -1, ActionParams.GENGAR_NSP_AIR_CHARGE,    0, 0x800D94E8, 0, 0x800D91EC, 0x800DE934)
    Character.add_new_action(GENGAR, GENGAR_NSP_AIR_SHOOT,     -1, ActionParams.GENGAR_NSP_AIR_SHOOT,     0x12, GengarNSP.shoot_main_, 0, 0x800D91EC, GengarNSP.air_shoot_collision_)

    Character.table_patch_start(ground_nsp, Character.id.GENGAR, 0x4)
    dw GengarNSP.ground_begin_initial_
    OS.patch_end()
    Character.table_patch_start(air_nsp, Character.id.GENGAR, 0x4)
    dw GengarNSP.air_begin_initial_
    OS.patch_end()
    Character.edit_action_parameters(GENGAR, Action.Jab1,       -1, Gengar.JAB_1,               -1)
    Character.edit_action_parameters(GENGAR, Action.DashAttack, -1, Gengar.DASH_ATTACK,         -1)
    Character.edit_action_parameters(GENGAR, Action.FTiltHigh,  -1, Gengar.FORWARD_TILT_HIGH,   -1)
    Character.edit_action_parameters(GENGAR, Action.FTilt,      -1, Gengar.FORWARD_TILT,        -1)
    Character.edit_action_parameters(GENGAR, Action.FTiltLow,   -1, Gengar.FORWARD_TILT_LOW,    -1)
    Character.edit_action_parameters(GENGAR, Action.UTilt,      -1, Gengar.UP_TILT,             -1)
    Character.edit_action_parameters(GENGAR, Action.DTilt,      -1, Gengar.DOWN_TILT,           -1)
    Character.edit_action_parameters(GENGAR, Action.FSmashHigh, -1, Gengar.FORWARD_SMASH_HIGH,  -1)
    Character.edit_action_parameters(GENGAR, Action.FSmash,     -1, Gengar.FORWARD_SMASH,       -1)
    Character.edit_action_parameters(GENGAR, Action.FSmashLow,  -1, Gengar.FORWARD_SMASH_LOW,   -1)
    Character.edit_action_parameters(GENGAR, Action.USmash,     -1, Gengar.UP_SMASH,            -1)
    Character.edit_action_parameters(GENGAR, Action.DSmash,     -1, Gengar.DOWN_SMASH,          -1)
    Character.edit_action_parameters(GENGAR, Action.AttackAirN, -1, Gengar.NEUTRAL_AERIAL,      -1)
    Character.edit_action_parameters(GENGAR, Action.AttackAirF, -1, Gengar.FORWARD_AERIAL,      -1)
    Character.edit_action_parameters(GENGAR, Action.AttackAirB, -1, Gengar.BACK_AERIAL,         -1)
    Character.edit_action_parameters(GENGAR, Action.AttackAirU, -1, Gengar.UP_AERIAL,           -1)
    Character.edit_action_parameters(GENGAR, Action.AttackAirD, -1, Gengar.DOWN_AERIAL,         -1)
    Character.edit_action_parameters(GENGAR, Action.LandingAirN, -1, Gengar.NEUTRAL_AERIAL_LANDING, -1)
    Character.edit_action_parameters(GENGAR, Action.LandingAirF, -1, Gengar.FORWARD_AERIAL_LANDING, -1)

    // Gengar is registered with the shared Kirby/Dedede multi-jump hooks, which
    // select actions 0xDF-0xE3 for jumps 2-6. Those IDs are Captain-special
    // states in the active donor table and can move Gengar back toward the
    // ground. Replace only those five states with private copies of Gengar's
    // working aerial-jump parameters and the standard Kirby/Dedede callbacks.
    // Keep the rest of the custom action layer above disabled for VS stability.
    Character.add_new_action_params(GENGAR, GENGAR_VS_JUMP_2, Action.JumpAerialF, -1, -1, -1)
    Character.add_new_action_params(GENGAR, GENGAR_VS_JUMP_3, Action.JumpAerialF, -1, -1, -1)
    Character.add_new_action_params(GENGAR, GENGAR_VS_JUMP_4, Action.JumpAerialF, -1, -1, -1)
    Character.add_new_action_params(GENGAR, GENGAR_VS_JUMP_5, Action.JumpAerialF, -1, -1, -1)
    Character.add_new_action_params(GENGAR, GENGAR_VS_JUMP_6, Action.JumpAerialF, -1, -1, -1)

    // Point the existing Captain action slots at the isolated records above.
    // edit_action cannot change this field, so write only each parameter ID.
    macro set_jump_params(name, action, params) {
        pushvar origin, base
        origin {Character.{name}_action_array_origin} + (({action} - 0x0DC) * 0x14)
        dh ({params} << 6)
        pullvar base, origin
    }
    set_jump_params(GENGAR, 0x0DF, ActionParams.GENGAR_VS_JUMP_2)
    set_jump_params(GENGAR, 0x0E0, ActionParams.GENGAR_VS_JUMP_3)
    set_jump_params(GENGAR, 0x0E1, ActionParams.GENGAR_VS_JUMP_4)
    set_jump_params(GENGAR, 0x0E2, ActionParams.GENGAR_VS_JUMP_5)
    set_jump_params(GENGAR, 0x0E3, ActionParams.GENGAR_VS_JUMP_6)
    Character.edit_action(GENGAR, 0x0DF, -1, 0x8013FB00, 0x8013FB2C, 0x8013FC4C, 0x800DE978)
    Character.edit_action(GENGAR, 0x0E0, -1, 0x8013FB00, 0x8013FB2C, 0x8013FC4C, 0x800DE978)
    Character.edit_action(GENGAR, 0x0E1, -1, 0x8013FB00, 0x8013FB2C, 0x8013FC4C, 0x800DE978)
    Character.edit_action(GENGAR, 0x0E2, -1, 0x8013FB00, 0x8013FB2C, 0x8013FC4C, 0x800DE978)
    Character.edit_action(GENGAR, 0x0E3, -1, 0x8013FB00, 0x8013FB2C, 0x8013FC4C, 0x800DE978)
}
