// Gengar.asm

// This file contains file inclusions, action edits, and assembly for Polygon Mewtwo.

scope Gengar {
    // Modify Action Parameters             // Action                   // Animation                // Moveset Data             // Flags
    Character.edit_action_parameters(GENGAR,  Action.DeadU,               File.GENGAR_ANIM_TUMBLE,           -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ScreenKO,            File.GENGAR_ANIM_TUMBLE,           -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.Entry,               File.GENGAR_ANIM_IDLE_CUSTOM, -1,                              0x00000000)
    Character.edit_action_parameters(GENGAR,  0x006,                      File.GENGAR_ANIM_IDLE_CUSTOM, -1,                              0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.Revive1,             File.GENGAR_ANIM_DOWN_BNCE_D,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.Revive2,             File.GENGAR_ANIM_DOWN_STND_D,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ReviveWait,          File.GENGAR_ANIM_IDLE,             -1,                                0x00000000)
    // Custom Blender-authored idle, baked to Gengar's runtime joint tracks.
    Character.edit_action_parameters(GENGAR,  Action.Idle,                File.GENGAR_ANIM_IDLE_CUSTOM, -1,                              0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.Walk1,               File.GENGAR_ANIM_WALK_1,           -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.Walk2,               File.GENGAR_ANIM_WALK_2,           -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.Walk3,               File.GENGAR_ANIM_WALK_3,           -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  0x00E,                      File.GENGAR_ANIM_WALK_END,         -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.Dash,                File.GENGAR_ANIM_DASH,             -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.Run,                 File.GENGAR_ANIM_RUN,       Mewtwo.RUN_LOOP,                   0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.RunBrake,            File.GENGAR_ANIM_RUN_BRAKE,        -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.Turn,                File.GENGAR_ANIM_TURN,             -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.TurnRun,             File.GENGAR_ANIM_TURN_RUN,         Mewtwo.RUN_TURN,                   0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.JumpSquat,           File.GENGAR_ANIM_LANDING,          -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ShieldJumpSquat,     File.GENGAR_ANIM_LANDING,          -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.JumpF,               File.GENGAR_ANIM_JUMP_F,    Mewtwo.JUMP_1,                     0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.JumpB,               File.GENGAR_ANIM_JUMP_B,    Mewtwo.JUMP_1,                     0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.JumpAerialF,         File.GENGAR_ANIM_JUMP_AERIAL_F, Mewtwo.JUMP_2,                  0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.JumpAerialB,         File.GENGAR_ANIM_JUMP_AERIAL_B, Mewtwo.JUMP_2,                  0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.Fall,                File.GENGAR_ANIM_FALL,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.FallAerial,          File.GENGAR_ANIM_FALL_AERIAL, -1,                              0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.Crouch,              File.GENGAR_ANIM_CROUCH_BEGIN,     -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.CrouchIdle,          File.GENGAR_ANIM_CROUCH_IDLE,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.CrouchEnd,           File.GENGAR_ANIM_CROUCH_END,       -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.LandingLight,        File.GENGAR_ANIM_LANDING,          -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.LandingHeavy,        File.GENGAR_ANIM_LANDING,          -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.Pass,                File.GENGAR_ANIM_PLAT_DROP,        -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ShieldDrop,          File.GENGAR_ANIM_PLAT_DROP,        -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.Teeter,              File.GENGAR_ANIM_TEETER,           0x80000000,                        0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.TeeterStart,         File.GENGAR_ANIM_TEETER_START,     0x80000000,                        0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DamageHigh1,         File.GENGAR_ANIM_DMG_HIGH_1,       -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DamageHigh2,         File.GENGAR_ANIM_DMG_HIGH_2,       -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DamageHigh3,         File.GENGAR_ANIM_DMG_HIGH_3,       -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DamageMid1,          File.GENGAR_ANIM_DMG_MID_1,        -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DamageMid2,          File.GENGAR_ANIM_DMG_MID_2,        -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DamageMid3,          File.GENGAR_ANIM_DMG_MID_3,        -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DamageLow1,          File.GENGAR_ANIM_DMG_LOW_1,        -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DamageLow2,          File.GENGAR_ANIM_DMG_LOW_2,        -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DamageLow3,          File.GENGAR_ANIM_DMG_LOW_3,        -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DamageAir1,          File.GENGAR_ANIM_DMG_AIR_1,        -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DamageAir2,          File.GENGAR_ANIM_DMG_AIR_2,        -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DamageAir3,          File.GENGAR_ANIM_DMG_AIR_3,        -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DamageElec1,         File.GENGAR_ANIM_DMG_ELEC,         -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DamageElec2,         File.GENGAR_ANIM_DMG_ELEC,         -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DamageFlyHigh,       File.GENGAR_ANIM_DMG_FLY_HIGH,     -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DamageFlyMid,        File.GENGAR_ANIM_DMG_FLY_MID,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DamageFlyLow,        File.GENGAR_ANIM_DMG_FLY_LOW,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DamageFlyTop,        File.GENGAR_ANIM_DMG_FLY_TOP,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DamageFlyRoll,       File.GENGAR_ANIM_DMG_FLY_ROLL,     -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.WallBounce,          File.GENGAR_ANIM_TUMBLE,           -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.Tumble,              File.GENGAR_ANIM_TUMBLE,           -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.FallSpecial,         File.GENGAR_ANIM_FALL_SPECIAL, -1,                             0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.LandingSpecial,      File.GENGAR_ANIM_LANDING,          -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.Tornado,             File.GENGAR_ANIM_TUMBLE,           -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.EnterPipe,           File.GENGAR_ANIM_ENTER_PIPE,       -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ExitPipe,            File.GENGAR_ANIM_EXIT_PIPE,        -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ExitPipeWalk,        File.GENGAR_ANIM_EXIT_PIPE_WALK,   -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.CeilingBonk,         File.GENGAR_ANIM_CEILING_BONK,     -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DownBounceD,         File.GENGAR_ANIM_DOWN_BNCE_D,      Mewtwo.DOWN_BOUNCE,                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DownBounceU,         File.GENGAR_ANIM_DOWN_BNCE_U,      Mewtwo.DOWN_BOUNCE,                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DownStandD,          File.GENGAR_ANIM_DOWN_STND_D,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DownStandU,          File.GENGAR_ANIM_DOWN_STND_U,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.TechF,               File.GENGAR_ANIM_TECH_F,           Mewtwo.TECH_ROLL,                  0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.TechB,               File.GENGAR_ANIM_TECH_B,           Mewtwo.TECH_ROLL,                  0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.DownForwardD,        File.GENGAR_ANIM_DOWN_FWRD_D,      -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.DownForwardU,        File.GENGAR_ANIM_DOWN_FWRD_U,      -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.DownBackD,           File.GENGAR_ANIM_DOWN_BACK_D,      -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.DownBackU,           File.GENGAR_ANIM_DOWN_BACK_U,      -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.DownAttackD,         File.GENGAR_ANIM_DOWN_ATTK_D,      Mewtwo.DOWN_ATTACK_D,              0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DownAttackU,         File.GENGAR_ANIM_DOWN_ATTK_U,      Mewtwo.DOWN_ATTACK_U,              0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.Tech,                File.GENGAR_ANIM_TECH,             Mewtwo.TECH,                       0x00000000)
    Character.edit_action_parameters(GENGAR,  0x053,                      File.GENGAR_ANIM_UNKNOWN_053,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.CliffCatch,          File.GENGAR_ANIM_CLF_CATCH,        Mewtwo.EDGE_GRAB,                  0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.CliffWait,           File.GENGAR_ANIM_CLF_WAIT,         Mewtwo.EDGE_WAIT,                  0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.CliffQuick,          File.GENGAR_ANIM_CLF_QUICK,        -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.CliffClimbQuick1,    File.GENGAR_ANIM_CLF_CLM_Q_1,      -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.CliffClimbQuick2,    File.GENGAR_ANIM_CLF_CLM_Q_2,      -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.CliffSlow,           File.GENGAR_ANIM_CLF_SLOW,         -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.CliffClimbSlow1,     File.GENGAR_ANIM_CLF_CLM_S_1,      -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.CliffClimbSlow2,     File.GENGAR_ANIM_CLF_CLM_S_2,      -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.CliffAttackQuick1,   File.GENGAR_ANIM_CLF_ATK_Q_1,      -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.CliffAttackQuick2,   File.GENGAR_ANIM_CLF_ATK_Q_2,      Mewtwo.EDGE_ATTACK_QUICK_2,        0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.CliffAttackSlow1,    File.GENGAR_ANIM_CLF_ATK_S_1,      -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.CliffAttackSlow2,    File.GENGAR_ANIM_CLF_ATK_S_2,      Mewtwo.EDGE_ATTACK_SLOW_2,         0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.CliffEscapeQuick1,   File.GENGAR_ANIM_CLF_ESC_Q_1,      -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.CliffEscapeQuick2,   File.GENGAR_ANIM_CLF_ESC_Q_2,      -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.CliffEscapeSlow1,    File.GENGAR_ANIM_CLF_ESC_S_1,      -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.CliffEscapeSlow2,    File.GENGAR_ANIM_CLF_ESC_S_2,      -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.LightItemPickup,     File.GENGAR_ANIM_L_ITM_PICKUP,     -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.HeavyItemPickup,     File.GENGAR_ANIM_H_ITM_PICKUP,     -1,                                0x10000000)
    Character.edit_action_parameters(GENGAR,  Action.ItemDrop,            File.GENGAR_ANIM_ITM_DROP,         -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ItemThrowDash,       File.GENGAR_ANIM_ITM_THROW_DASH,   -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.ItemThrowF,          File.GENGAR_ANIM_ITM_THROW_F,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ItemThrowB,          File.GENGAR_ANIM_ITM_THROW_F,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ItemThrowU,          File.GENGAR_ANIM_ITM_THROW_U,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ItemThrowD,          File.GENGAR_ANIM_ITM_THROW_D,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ItemThrowSmashF,     File.GENGAR_ANIM_ITM_THROW_F,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ItemThrowSmashB,     File.GENGAR_ANIM_ITM_THROW_F,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ItemThrowSmashU,     File.GENGAR_ANIM_ITM_THROW_U,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ItemThrowSmashD,     File.GENGAR_ANIM_ITM_THROW_D,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ItemThrowAirF,       File.GENGAR_ANIM_ITM_THROW_AIR_F,  -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ItemThrowAirB,       File.GENGAR_ANIM_ITM_THROW_AIR_F,  -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ItemThrowAirU,       File.GENGAR_ANIM_ITM_THROW_AIR_U,  -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ItemThrowAirD,       File.GENGAR_ANIM_ITM_THROW_AIR_D,  -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ItemThrowAirSmashF,  File.GENGAR_ANIM_ITM_THROW_AIR_F,  -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ItemThrowAirSmashB,  File.GENGAR_ANIM_ITM_THROW_AIR_F,  -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ItemThrowAirSmashU,  File.GENGAR_ANIM_ITM_THROW_AIR_U,  -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ItemThrowAirSmashD,  File.GENGAR_ANIM_ITM_THROW_AIR_D,  -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.HeavyItemThrowF,     File.GENGAR_ANIM_HEAVY_ITM_THROW,  -1,                                0x10000000)
    Character.edit_action_parameters(GENGAR,  Action.HeavyItemThrowB,     File.GENGAR_ANIM_HEAVY_ITM_THROW,  -1,                                0x10000000)
    Character.edit_action_parameters(GENGAR,  Action.HeavyItemThrowSmashF,File.GENGAR_ANIM_HEAVY_ITM_THROW,  -1,                                0x10000000)
    Character.edit_action_parameters(GENGAR,  Action.HeavyItemThrowSmashB,File.GENGAR_ANIM_HEAVY_ITM_THROW,  -1,                                0x10000000)
    Character.edit_action_parameters(GENGAR,  Action.BeamSwordNeutral,    File.GENGAR_ANIM_ITM_NEUTRAL,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.BeamSwordTilt,       File.GENGAR_ANIM_ITM_TILT,         -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.BeamSwordSmash,      File.GENGAR_ANIM_ITM_SMASH,        -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.BeamSwordDash,       File.GENGAR_ANIM_ITM_DASH,         -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.BatNeutral,          File.GENGAR_ANIM_ITM_NEUTRAL,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.BatTilt,             File.GENGAR_ANIM_ITM_TILT,         -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.BatSmash,            File.GENGAR_ANIM_ITM_SMASH,        -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.BatDash,             File.GENGAR_ANIM_ITM_DASH,         -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.FanNeutral,          File.GENGAR_ANIM_ITM_NEUTRAL,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.FanTilt,             File.GENGAR_ANIM_ITM_TILT,         -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.FanSmash,            File.GENGAR_ANIM_ITM_SMASH,        -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.FanDash,             File.GENGAR_ANIM_ITM_DASH,         -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.StarRodNeutral,      File.GENGAR_ANIM_ITM_NEUTRAL,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.StarRodTilt,         File.GENGAR_ANIM_ITM_TILT,         -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.StarRodSmash,        File.GENGAR_ANIM_ITM_SMASH,        -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.StarRodDash,         File.GENGAR_ANIM_ITM_DASH,         -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.RayGunShoot,         File.GENGAR_ANIM_ITM_SHOOT,        Mewtwo.ITEM_SHOOT,                 0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.RayGunShootAir,      File.GENGAR_ANIM_ITM_SHOOT_AIR,    Mewtwo.ITEM_SHOOT,                 0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.FireFlowerShoot,     File.GENGAR_ANIM_ITM_SHOOT,        Mewtwo.ITEM_SHOOT,                 0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.FireFlowerShootAir,  File.GENGAR_ANIM_ITM_SHOOT_AIR,    Mewtwo.ITEM_SHOOT,                 0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.HammerIdle,          File.GENGAR_ANIM_HAMMER_IDLE,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.HammerWalk,          File.GENGAR_ANIM_HAMMER_MOVE,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.HammerTurn,          File.GENGAR_ANIM_HAMMER_MOVE,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.HammerJumpSquat,     File.GENGAR_ANIM_HAMMER_MOVE,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.HammerAir,           File.GENGAR_ANIM_HAMMER_MOVE,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.HammerLanding,       File.GENGAR_ANIM_HAMMER_MOVE,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ShieldOn,            File.GENGAR_ANIM_SHIELD_ON, -1,                                0xA0000000)
    Character.edit_action_parameters(GENGAR,  Action.ShieldOff,           File.GENGAR_ANIM_SHIELD_OFF,-1,                                0xA0000000)
    Character.edit_action_parameters(GENGAR,  Action.RollF,               File.GENGAR_ANIM_ROLL_F,           -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.RollB,               File.GENGAR_ANIM_ROLL_B,           -1,                                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.ShieldBreak,         File.GENGAR_ANIM_DMG_FLY_TOP,      Mewtwo.SHIELD_BREAK,               0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ShieldBreakFall,     File.GENGAR_ANIM_TUMBLE,           Mewtwo.SPARKLE,                    0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.StunLandD,           File.GENGAR_ANIM_DOWN_BNCE_D,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.StunLandU,           File.GENGAR_ANIM_DOWN_BNCE_U,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.StunStartD,          File.GENGAR_ANIM_DOWN_STND_D,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.StunStartU,          File.GENGAR_ANIM_DOWN_STND_U,      -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.Stun,                File.GENGAR_ANIM_STUN,             Mewtwo.STUN,                       0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.Sleep,               File.GENGAR_ANIM_STUN,             Mewtwo.ASLEEP,                     0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.Grab,                File.GENGAR_ANIM_CATCH,            Mewtwo.GRAB,                       0x10000000)
    Character.edit_action_parameters(GENGAR,  Action.GrabPull,            File.GENGAR_ANIM_CATCH_PULL,       Mewtwo.GRAB_PULL,                  0x10000000)
    Character.edit_action_parameters(GENGAR,  Action.ThrowF,              File.GENGAR_ANIM_THROW_F,          Mewtwo.FTHROW,                     0x10000000)
    Character.edit_action_parameters(GENGAR,  Action.ThrowB,              File.GENGAR_ANIM_THROW_B,          Mewtwo.BTHROW,                     0x10000000)
    Character.edit_action_parameters(GENGAR,  Action.CapturePulled,       File.GENGAR_ANIM_CAPTURE_PULLED,   -1,                                0x80000000)
    Character.edit_action_parameters(GENGAR,  Action.InhalePulled,        File.GENGAR_ANIM_TUMBLE,           -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.InhaleSpat,          File.GENGAR_ANIM_TUMBLE,           -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.InhaleCopied,        File.GENGAR_ANIM_TUMBLE,           -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.EggLayPulled,        File.GENGAR_ANIM_CAPTURE_PULLED,   -1,                                0x80000000)
    Character.edit_action_parameters(GENGAR,  Action.EggLay,              File.GENGAR_ANIM_IDLE,             -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.FalconDivePulled,    File.GENGAR_ANIM_DMG_HIGH_3,       -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  0x0B4,                      File.GENGAR_ANIM_TUMBLE,           -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.ThrownDKPulled,      File.GENGAR_ANIM_THROWN_DK_PULLED, -1,                                0x80000000)
    Character.edit_action_parameters(GENGAR,  Action.ThrownMarioBros,     File.GENGAR_ANIM_THROWN_BROS,      -1,                                0x80000000)
    Character.edit_action_parameters(GENGAR,  Action.ThrownDK,            File.GENGAR_ANIM_THROWN_DK,        -1,                                0x80000000)
    Character.edit_action_parameters(GENGAR,  Action.Thrown1,             File.GENGAR_ANIM_THROWN_1,         -1,                                0x80000000)
    Character.edit_action_parameters(GENGAR,  Action.Thrown2,             File.GENGAR_ANIM_THROWN_2,         -1,                                0x80000000)
    // Model ABI v1 qualification gate: arm-only until its runtime gate passes.
    // Bit 0 releases Mewtwo's animation-locked roots; the FigaTree explicitly
    // supplies bind tracks for every released root and compatibility toe tip.
    Character.edit_action_parameters(GENGAR,  Action.Taunt,               File.GENGAR_ANIM_ARTICULATION_TEST, -1,                           0x00000001)
    Character.edit_action_parameters(GENGAR,  Action.Jab1,                File.GENGAR_ANIM_JAB_1,     Mewtwo.JAB_1,                      0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.Jab2,                0,                          0x80000000,                        0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DashAttack,          File.GENGAR_ANIM_DASH_ATTACK,      Mewtwo.DASH_ATTACK,                0x40000000)
    Character.edit_action_parameters(GENGAR,  Action.FTiltHigh,           File.GENGAR_ANIM_FTILT_HIGH,       Mewtwo.FTILT_HI,                   0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.FTilt,               File.GENGAR_ANIM_FTILT,            Mewtwo.FTILT,                      0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.FTiltLow,            File.GENGAR_ANIM_FTILT_LOW,        Mewtwo.FTILT_LO,                   0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.UTilt,               File.GENGAR_ANIM_UTILT,            Mewtwo.UTILT,                      0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DTilt,               File.GENGAR_ANIM_DTILT,            Mewtwo.DTILT,                      0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.FSmashHigh,          File.GENGAR_ANIM_FSMASH_HIGH,      Mewtwo.FSMASH_HI,                  0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.FSmash,              File.GENGAR_ANIM_FSMASH,           Mewtwo.FSMASH,                     0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.FSmashLow,           File.GENGAR_ANIM_FSMASH_LOW,       Mewtwo.FSMASH_LO,                  0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.USmash,              File.GENGAR_ANIM_USMASH,           Mewtwo.USMASH,                     0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.DSmash,              File.GENGAR_ANIM_DSMASH,           Mewtwo.DSMASH,                     0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.AttackAirN,          File.GENGAR_ANIM_ATTACK_AIR_N,     Mewtwo.NAIR,                       0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.AttackAirF,          File.GENGAR_ANIM_ATTACK_AIR_F,     Mewtwo.FAIR,                       0x10000000)
    Character.edit_action_parameters(GENGAR,  Action.AttackAirB,          File.GENGAR_ANIM_ATTACK_AIR_B,     Mewtwo.BAIR,                       0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.AttackAirU,          File.GENGAR_ANIM_ATTACK_AIR_U,     Mewtwo.UAIR,                       0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.AttackAirD,          File.GENGAR_ANIM_ATTACK_AIR_D,     Mewtwo.DAIR,                       0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.LandingAirN,         File.GENGAR_ANIM_LANDING_AIR_N,    Mewtwo.NAIR_LANDING,               0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.LandingAirF,         File.GENGAR_ANIM_LANDING_AIR_F,    Mewtwo.FAIR_LANDING,               0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.LandingAirB,         File.GENGAR_ANIM_LANDING,          -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.LandingAirU,         File.GENGAR_ANIM_LANDING,          -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.LandingAirD,         File.GENGAR_ANIM_LANDING,          -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  Action.LandingAirX,         File.GENGAR_ANIM_LANDING,          -1,                                0x00000000)
    Character.edit_action_parameters(GENGAR,  0xDC,                       File.GENGAR_ANIM_ENTRY_R,          Mewtwo.ENTRY,                      0x40000000)
    Character.edit_action_parameters(GENGAR,  0xDD,                       File.GENGAR_ANIM_ENTRY_L,          Mewtwo.ENTRY,                      0x40000000)
    Character.edit_action_parameters(GENGAR,  0xDE,                       File.GENGAR_ANIM_NSPG_BEGIN, Mewtwo.NSPG_BEGIN,               0x10000000)
    Character.edit_action_parameters(GENGAR,  0xDF,                       File.GENGAR_ANIM_NSPG_CHARGE, Mewtwo.NSPG_CHARGE,             0x10000000)
    Character.edit_action_parameters(GENGAR,  0xE0,                       File.GENGAR_ANIM_NSPG_SHOOT, Mewtwo.NSPG_SHOOT,               0x10000000)
    Character.edit_action_parameters(GENGAR,  0xE1,                       File.GENGAR_ANIM_NSPA_BEGIN, Mewtwo.NSPA_BEGIN,               0x10000000)
    Character.edit_action_parameters(GENGAR,  0xE2,                       File.GENGAR_ANIM_NSPA_CHARGE, Mewtwo.NSPA_CHARGE,             0x10000000)
    Character.edit_action_parameters(GENGAR,  0xE4,                       File.GENGAR_ANIM_NSPA_SHOOT, Mewtwo.NSPA_SHOOT,               0x10000000)
    Character.edit_action_parameters(GENGAR,  0xE5,                       File.GENGAR_ANIM_DSPG,      Mewtwo.DSP,                        0x10000000)
    Character.edit_action_parameters(GENGAR,  0xE6,                       File.GENGAR_ANIM_DSPA,      Mewtwo.DSP,                        0x10000000)
    Character.edit_action_parameters(GENGAR,  0xE7,                       File.GENGAR_ANIM_JAB_2,     Mewtwo.JAB_LOOP_START,             0x00000000)
    Character.edit_action_parameters(GENGAR,  0xE8,                       File.GENGAR_ANIM_JAB_2_LOOP,Mewtwo.JAB_LOOP,                   0x00000000)
    Character.edit_action_parameters(GENGAR,  0xE9,                       File.GENGAR_ANIM_JAB_2_END, 0x80000000,                        0x00000000)

    // Modify Actions            // Action          // Staling ID   // Main ASM                     // Interrupt/Other ASM              // Movement/Physics ASM         // Collision ASM
    Character.edit_action(GENGAR, 0xDC,                -1,              0x8013D994,                   0x00000000,                         0x00000000,                     0x00000000)
    Character.edit_action(GENGAR, 0xDD,                -1,              0x8013D994,                   0x00000000,                         0x00000000,                     0x00000000)
    Character.edit_action(GENGAR, 0xDE,               0x12,             MewtwoNSP.begin_main_,        0x8015D464,                         0x800D8BB4,                     MewtwoNSP.ground_begin_collision_)  //NSP_Ground_Begin
    Character.edit_action(GENGAR, 0xDF,               0x12,             MewtwoNSP.charge_main_,       MewtwoNSP.ground_charge_interrupt_, 0x800D8BB4,                     MewtwoNSP.ground_charge_collision_) //NSP_Ground_Charge
    Character.edit_action(GENGAR, 0xE0,               0x12,             MewtwoNSP.shoot_main_,        0,                                  0x800D8BB4,                     MewtwoNSP.ground_shoot_collision_)  //NSP_Ground_Shoot
    Character.edit_action(GENGAR, 0xE1,               0x12,             MewtwoNSP.begin_main_,        0x8015D464,                         0x800D90E0,                     MewtwoNSP.air_begin_collision_)     //NSP_Air_Begin
    Character.edit_action(GENGAR, 0xE2,               0x12,             MewtwoNSP.charge_main_,       MewtwoNSP.air_charge_interrupt_,    0x800D91EC,                     MewtwoNSP.air_charge_collision_)    //NSP_Air_Charge
    Character.edit_action(GENGAR, 0xE4,               0x12,             MewtwoNSP.shoot_main_,        0,                                  0x800D91EC,                     MewtwoNSP.air_shoot_collision_)     //NSP_Air_Shoot
    Character.edit_action(GENGAR, 0xE5,               0x1E,             0x800D94C4,                   0,                                  0x800D8BB4,                     MewtwoDSP.ground_collision_)        //DSP_Ground
    Character.edit_action(GENGAR, 0xE6,               0x1E,             0x800D94E8,                   0,                                  0x800D91EC,                     MewtwoDSP.air_collision_)           //DSP_Air
    Character.edit_action(GENGAR, 0xE5,               0x1E,             0x800D94C4,                   0,                                  0x800D8BB4,                     MewtwoDSP.ground_collision_)        //DSP_Ground_Begin
    Character.edit_action(GENGAR, 0xE6,               0x1E,             0x800D94E8,                   0,                                  0x800D91EC,                     MewtwoDSP.air_collision_)           //DSP_Air
    Character.edit_action(GENGAR, 0xE7,               0x4,              0x8014F0D0,                   0,                                  0x800D8BB4,                     0x800DDF44)                         //RapidJabStart
    Character.edit_action(GENGAR, 0xE8,               0x4,              0x8014F2A8,                   0x8014F388,                         0x800D8BB4,                     0x800DDF44)                         //RapidJabLoop
    Character.edit_action(GENGAR, 0xE9,               0x4,              0x800D94C4,                   0,                                  0x800D8BB4,                     0x800DDF44)                         //RapidJabEnd
    // Keep Mewtwo's forward-air behavior, but reveal Gengar's tongue while
    // this action is active. The action-change cleanup below hides it again
    // on landing, interruption, damage, or normal animation completion.
    Character.edit_action(GENGAR, Action.AttackAirF,  -1,               forward_air_main_,           -1,                                 -1,                             -1)

    // Add Action Parameters                // Action Name      // Base Action  // Animation                // Moveset Data             // Flags
    Character.add_new_action_params(GENGAR,   USP_Ground_Begin,   -1,             File.GENGAR_ANIM_USPG_BEGIN, Mewtwo.USP_BEGIN,                 0)
    Character.add_new_action_params(GENGAR,   USP_Ground_End,     -1,             File.GENGAR_ANIM_USPG_END,  Mewtwo.USP_END,                   0)
    Character.add_new_action_params(GENGAR,   USP_Air_Begin,      -1,             File.GENGAR_ANIM_USPA_BEGIN, Mewtwo.USP_BEGIN,                 0)
    Character.add_new_action_params(GENGAR,   USP_Air_End,        -1,             File.GENGAR_ANIM_USPA_END,  Mewtwo.USP_END,                   0)

    // Add Actions                   // Action Name     // Base Action  //Parameters                        // Staling ID   // Main ASM                     // Interrupt/Other ASM          // Movement/Physics ASM             // Collision ASM
    Character.add_new_action(GENGAR,   USP_Ground_Begin,  -1,             ActionParams.USP_Ground_Begin,      0x11,           MewtwoUSP.begin_main_,          0,                              0x800D8BB4,                         MewtwoUSP.ground_begin_collision_)
    Character.add_new_action(GENGAR,   USP_Ground_Move,   -1,             -1,                                 0x11,           MewtwoUSP.move_main_,           0,                              MewtwoUSP.move_physics_,            MewtwoUSP.ground_move_collision_)
    Character.add_new_action(GENGAR,   USP_Ground_End,    -1,             ActionParams.USP_Ground_End,        0x11,           MewtwoUSP.ground_end_main_,     0,                              0x800D8BB4,                         MewtwoUSP.end_collision_)
    Character.add_new_action(GENGAR,   USP_Air_Begin,     -1,             ActionParams.USP_Air_Begin,         0x11,           MewtwoUSP.begin_main_,          0,                              0x800D91EC,                         MewtwoUSP.air_begin_collision_)
    Character.add_new_action(GENGAR,   USP_Air_Move,      -1,             -1,                                 0x11,           MewtwoUSP.move_main_,           0,                              MewtwoUSP.move_physics_,            MewtwoUSP.air_move_collision_)
    Character.add_new_action(GENGAR,   USP_Air_End,       -1,             ActionParams.USP_Air_End,           0x11,           MewtwoUSP.air_end_main_,        0,                              0x800D91EC,                         MewtwoUSP.end_collision_)

    // Modify Menu Action Parameters                // Action       // Animation                 // Moveset Data             // Flags
    Character.edit_menu_action_parameters(GENGAR,     0x0,            File.GENGAR_ANIM_IDLE_CUSTOM_CSS, -1,                     -1)
    Character.edit_menu_action_parameters(GENGAR,     0x1,            File.GENGAR_ANIM_VICTORY_1,        Mewtwo.VICTORY_1,                  -1)
    Character.edit_menu_action_parameters(GENGAR,     0x2,            File.GENGAR_ANIM_VICTORY_2,        Mewtwo.VICTORY_2,                  -1)
    Character.edit_menu_action_parameters(GENGAR,     0x3,            File.GENGAR_ANIM_VICTORY_3,        Mewtwo.VICTORY_3,                  -1)
    Character.edit_menu_action_parameters(GENGAR,     0x4,            File.GENGAR_ANIM_VICTORY_2,        Mewtwo.VICTORY_2,                  -1)
    Character.edit_menu_action_parameters(GENGAR,     0x5,            File.GENGAR_ANIM_CLAP,             0x80000000,                 -1)
    Character.edit_menu_action_parameters(GENGAR,     0x9,            File.GENGAR_ANIM_CONTINUE_FALL,    0x80000000,                 -1)
    Character.edit_menu_action_parameters(GENGAR,     0xA,            File.GENGAR_ANIM_CONTINUE_UP,      0x80000000,                 -1)
    Character.edit_menu_action_parameters(GENGAR,     0xD,            File.GENGAR_ANIM_POSE_1P,          0x80000000,                 -1)
    Character.edit_menu_action_parameters(GENGAR,     0xE,            File.GENGAR_ANIM_1P_CPU_POSE,      0x80000000,                 -1)

    // Set subroutines for special move initiations.
    Character.table_patch_start(ground_nsp, Character.id.GENGAR, 0x4)
    dw      MewtwoNSP.ground_begin_initial_
    OS.patch_end()
    Character.table_patch_start(air_nsp, Character.id.GENGAR, 0x4)
    dw      MewtwoNSP.air_begin_initial_
    OS.patch_end()
    Character.table_patch_start(ground_usp, Character.id.GENGAR, 0x4)
    dw      MewtwoUSP.ground_begin_initial_
    OS.patch_end()
    Character.table_patch_start(air_usp, Character.id.GENGAR, 0x4)
    dw      MewtwoUSP.air_begin_initial_
    OS.patch_end()
    Character.table_patch_start(ground_dsp, Character.id.GENGAR, 0x4)
    dw      MewtwoDSP.ground_initial_
    OS.patch_end()
    Character.table_patch_start(air_dsp, Character.id.GENGAR, 0x4)
    dw      MewtwoDSP.air_initial_
    OS.patch_end()

    // Set subroutines for rapid jab actions.
    Character.table_patch_start(rapid_jab_begin_action, Character.id.GENGAR, 0x4)
    dw      Mewtwo.set_rapid_jab_begin_action_
    OS.patch_end()
    Character.table_patch_start(rapid_jab_loop_action, Character.id.GENGAR, 0x4)
    dw      Mewtwo.set_rapid_jab_loop_action_
    OS.patch_end()
    Character.table_patch_start(rapid_jab_ending_action, Character.id.GENGAR, 0x4)
    dw      Mewtwo.set_rapid_jab_ending_action_
    OS.patch_end()

    // Set menu zoom size.
    Character.table_patch_start(menu_zoom, Character.id.GENGAR, 0x4)
    float32 0.9
    OS.patch_end()
    // C buttons: standard, blue, Slimer green, Game Boy.
    // Teams: red, blue, Slimer green; yellow uses the gold costume.
    Character.set_default_costumes(Character.id.GENGAR, 0, 4, 6, 1, 3, 4, 6)
    Teams.add_team_costume(YELLOW, GENGAR, 0x5)
    Character.set_costume_shield_colors(GENGAR, PURPLE, PURPLE, PINK, RED, BLUE, YELLOW, GREEN, WHITE)

    // Match normal Mewtwo's lifecycle and support tables (not Polygon
    // Mewtwo's polygon_setup shortcuts).
    Character.table_patch_start(entry_script, Character.id.GENGAR, 0x4)
    dw 0x8013DD68
    OS.patch_end()
    Character.table_patch_start(grounded_script, Character.id.GENGAR, 0x4)
    dw Character.grounded_script.DISABLED
    OS.patch_end()
    Character.table_patch_start(crowd_chant_fgm, Character.id.GENGAR, 0x2)
    dh 0x3B1
    OS.patch_end()
    Character.table_patch_start(kirby_inhale_struct, 0x2, Character.id.GENGAR, 0xC)
    dh 0x1B
    OS.patch_end()
    Character.table_patch_start(gfx_routine_end, Character.id.GENGAR, 0x4)
    // The articulated hierarchy adds DObjs before the tongue, invalidating the
    // old hard-coded player-struct offset used by gfx_routine_end_. Keep
    // Mewtwo's charge cleanup without dereferencing a stale model pointer.
    dw Mewtwo.charge_gfx_routine_
    OS.patch_end()
    Character.table_patch_start(initial_script, Character.id.GENGAR, 0x4)
    dw costume_initial_script_
    OS.patch_end()

    // Joint 15 is runtime part 19 because fighter model part IDs include the
    // engine's four-part prefix. Its default Gfx pointer targets a one-command
    // ended display list; the visible tongue begins eight bytes later.
    constant TONGUE_DOBJ_OFFSET(0x0934)

    scope show_tongue_: {
        lw      t0, TONGUE_DOBJ_OFFSET(a0)       // t0 = tongue DObj
        beqz    t0, _end
        nop
        lw      t0, 0x0050(t0)                  // t0 = DObjDLLink
        beqz    t0, _end
        nop
        lw      t1, 0x0004(t0)                  // t1 = current Gfx pointer
        beqz    t1, _end
        nop
        lw      t2, 0x0000(t1)
        lui     at, 0xDF00                       // hidden list begins with G_ENDDL
        bne     t2, at, _end                     // already showing
        nop
        addiu   t1, t1, 0x0008                   // real tongue display
        sw      t1, 0x0004(t0)
        _end:
        jr      ra
        nop
    }

    scope hide_tongue_: {
        lw      t0, TONGUE_DOBJ_OFFSET(a0)       // t0 = tongue DObj
        beqz    t0, _end
        nop
        lw      t0, 0x0050(t0)                  // t0 = DObjDLLink
        beqz    t0, _end
        nop
        lw      t1, 0x0004(t0)                  // t1 = current Gfx pointer
        beqz    t1, _end
        nop
        lw      t2, 0x0000(t1)
        lui     at, 0xDF00
        beq     t2, at, _end                     // already hidden
        nop
        addiu   t1, t1, -0x0008                  // preceding hidden list
        sw      t1, 0x0004(t0)
        _end:
        jr      ra
        nop
    }

    scope forward_air_main_: {
        addiu   sp, sp, -0x0018
        sw      ra, 0x0014(sp)
        sw      a0, 0x0010(sp)
        lw      a0, 0x0084(a0)                  // a0 = player struct
        jal     show_tongue_
        nop
        lw      a0, 0x0010(sp)                  // a0 = player object
        jal     0x800D94E8                      // standard aerial animation main
        nop
        lw      ra, 0x0014(sp)
        addiu   sp, sp, 0x0018
        jr      ra
        nop
    }

    // Called by the engine when an action changes or a GFX routine ends.
    // Always restore the hidden tongue, then retain Mewtwo's charge-flash
    // behavior exactly as before.
    scope gfx_routine_end_: {
        lw      a0, 0x0020(sp)                  // a0 = player object
        lw      a0, 0x0084(a0)                  // a0 = player struct
        jal     hide_tongue_
        sw      a3, 0x001C(sp)
        lw      a3, 0x001C(sp)
        j       Mewtwo.charge_gfx_routine_
        nop
    }

    // The rigid Stadium body is a raw display list, so its palettes are not
    // addressable through the stock material-costume tables. Each costume has
    // a private command stream in character.bin which shares geometry and CI
    // texture indexes but points at its own small palette payloads. Select the
    // stream on part 1's per-fighter DObj so mirror matches can use different
    // colors simultaneously.
    scope costume_initial_script_: {
        addiu   sp, sp, -0x0010
        sw      ra, 0x0004(sp)
        or      a0, r0, r0                      // current DObj starts at standard
        jal     apply_costume_
        nop
        lw      ra, 0x0004(sp)
        addiu   sp, sp, 0x0010
        j       0x800D7F0C                      // continue stock initial routine
        nop
    }

    // v1 - fighter struct; a0 - costume ID currently installed on the DObj.
    // Safe to call for every character; only Gengar is modified. Used both by
    // the spawn initial script and CSS costume update.
    scope apply_costume_: {
        // Articulated candidates do not use the legacy rigid-body DL offsets.
        jr      ra
        nop

        lw      t0, 0x0008(v1)                  // t0 = character ID
        lli     at, Character.id.GENGAR
        bne     t0, at, _return
        nop

        lbu     t1, 0x0010(v1)                  // t1 = costume ID
        sltiu   at, t1, 0x0008
        beqzl   at, pc() + 8
        or      t1, r0, r0                      // invalid costume -> standard
        sll     t1, t1, 0x0002
        li      t2, costume_dl_offsets
        addu    t2, t2, t1
        lw      t1, 0x0000(t2)                  // t1 = selected resource offset

        lw      t0, 0x08FC(v1)                  // t0 = part 1 DObj
        beqz    t0, _return
        nop
        lw      t0, 0x0050(t0)                  // t0 = part 1 DObjDLLink
        beqz    t0, _return
        nop
        // Capture the relocated character.bin base whenever the currently
        // installed costume is standard. The spawn wrapper guarantees that
        // the live link begins at STANDARD_DL, and later 0 -> 1 transitions
        // safely refresh the same per-player value.
        lbu     t3, 0x000D(v1)                  // t3 = player port
        sll     t3, t3, 0x0002
        li      at, costume_resource_bases
        addu    at, at, t3
        bnez    a0, _load_resource_base
        lw      t2, 0x0004(t0)                  // t2 = current Gfx pointer
        li      t3, 0x0001D8D8
        subu    t2, t2, t3                      // t2 = character.bin RAM base
        b       _have_resource_base
        sw      t2, 0x0000(at)

        _load_resource_base:
        lw      t2, 0x0000(at)

        _have_resource_base:
        addu    t2, t2, t1
        sw      t2, 0x0004(t0)                  // install per-fighter costume DL

        _return:
        jr      ra
        nop
    }

    costume_dl_offsets:
    dw 0x0001D8D8                              // 0 standard purple
    dw 0x00029990                              // 1 Game Boy black/lavender
    dw 0x0002ABE8                              // 2 pink
    dw 0x0002BE40                              // 3 red
    dw 0x0002D098                              // 4 blue
    dw 0x0002E2F0                              // 5 yellow
    dw 0x0002F548                              // 6 Slimer green
    dw 0x000307A0                              // 7 white

    align(4)
    costume_resource_bases:
    fill 0x10
    Character.table_patch_start(remix_1p_end_bgm, Character.id.GENGAR, 0x2)
    dh {MIDI.id.KANTO_WILD_BATTLE}
    OS.patch_end()

    // Mewtwo AI contract.
    Character.table_patch_start(ai_behaviour, Character.id.GENGAR, 0x4)
    dw Mewtwo.CPU_ATTACKS
    OS.patch_end()
    Character.table_patch_start(ai_attack_prevent, Character.id.GENGAR, 0x4)
    dw AI.PREVENT_ATTACK.ROUTINE.NONE
    OS.patch_end()
    Character.table_patch_start(ai_long_range, Character.id.GENGAR, 0x4)
    dw AI.LONG_RANGE.ROUTINE.NSP_SHOOT
    OS.patch_end()
    Character.table_patch_start(cpu_post_process, Character.id.GENGAR, 0x4)
    dw Mewtwo.cpu_post_process
    OS.patch_end()

    // Kirby copy entry points use Gengar as the copied-character table index.
    Character.table_patch_start(kirby_ground_nsp, Character.id.GENGAR, 0x4)
    dw MewtwoNSP.ground_begin_initial_
    OS.patch_end()
    Character.table_patch_start(kirby_air_nsp, Character.id.GENGAR, 0x4)
    dw MewtwoNSP.air_begin_initial_
    OS.patch_end()

    // Set Magnifying Glass Scale Override
    Character.table_patch_start(magnifying_glass_zoom, Character.id.GENGAR, 0x2)
    dh  0x006B
    OS.patch_end()

    // @ Description
    // Gengar's extra actions
    scope Action {
        constant Appear1(0x0DC)
        constant Appear2(0x0DD)
        constant ShadowBallStart(0x0DE)
        constant ShadowBallCharge(0x0DF)
        constant ShadowBallShoot(0x0E0)
        constant ShadowBallStartAir(0x0E1)
        constant ShadowBallChargeAir(0x0E2)
        //constant x(0x0E3)
        constant ShadowBallShootAir(0x0E4)
        constant Disable(0x0E5)
        constant DisableAir(0x0E6)
        constant JabLoopStart(0x0E7)
        constant JabLoop(0x0E8)
        constant JabLoopEnd(0x0E9)
        constant TeleportStart(0x0EA)
        constant Teleport(0x0EB)
        constant TeleportEnd(0x0EC)
        constant TeleportStartAir(0x0ED)
        constant TeleportAir(0x0EE)
        constant TeleportEndAir(0x0EF)
    }

    // Set action strings
    Character.table_patch_start(action_string, Character.id.GENGAR, 0x4)
    dw  Mewtwo.Action.action_string_table
    OS.patch_end()

}
