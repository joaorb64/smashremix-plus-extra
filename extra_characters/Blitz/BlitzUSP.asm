// Blitz's upward pass-catching attack. Replaces native Falcon Dive for Blitz:
// no captive fighter throw, hit-confirm bounce or recovery reset.
// Markers, velocities and hitboxes come from generated
// BlitzMovesData; the authored Action owns the pose and this code owns travel.
// Native references: ftmain.c, ftparam.c, mpcommon.c in
// https://github.com/VetriTheRetri/ssb-decomp-re .
scope BlitzUSP {
    constant GROUND_ACTION(0x00EB)
    constant AIR_ACTION(0x00EE)
    constant LANDING_ACTION(0x003B)     // native LandingSpecial
    constant EVENT_CURSOR(0x017C)       // motion_vars.flags.flag0, owned by this move
    constant TURN_FLAG(0x0180)          // motion_vars.flags.flag1, read by 0x80160370
    constant STATUS_CALLBACK(0x0A0C)
    constant KINETICS(0x014C)           // ground_air: 0 ground, 1 air
    constant FACING(0x0044)             // lr: -1 or +1
    constant VEL_X(0x0048)              // vel_air.x
    constant VEL_Y(0x004C)              // vel_air.y
    constant JUMPS_USED(0x0148)         // byte
    constant ATTR(0x09C8)
    constant ATTR_JUMPS_MAX(0x0064)     // word

    OS.align(4)
    event_table:
    dw BlitzMovesData.USP_LAUNCH, launch_
    dw BlitzMovesData.USP_HIT_1_ON, catch_effect_

    scope initial_ground_: {
        j       initial_
        lli     a1, GROUND_ACTION
    }
    scope initial_air_: {
        j       initial_
        lli     a1, AIR_ACTION
    }
    scope initial_: {
        addiu   sp, sp, -0x0028
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        or      a2, r0, r0
        lui     a3, 0x3F80
        jal     0x800E6F24             // ftMainSetStatus; never the native catch
        sw      r0, 0x0010(sp)
        lw      a0, 0x0018(sp)
        lw      t0, 0x0084(a0)
        sw      r0, EVENT_CURSOR(t0)
        sw      r0, TURN_FLAG(t0)
        // The leap commits Blitz's remaining jumps like the native rise.
        lw      t1, ATTR(t0)
        lw      t1, ATTR_JUMPS_MAX(t1)
        sb      t1, JUMPS_USED(t0)
        li      t1, cleanup_
        sw      t1, STATUS_CALLBACK(t0)
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0028
    }

    // GObj.anim_frame advances during the animation; End makes it <= 0.
    // Consume the launch before dispatch: repeated frames, hitlag and a
    // platform departure cannot fire it twice, and a skipped frame fires it
    // on the next update. Ground and air share this callback; the physics
    // and collision callbacks route by current kinetics instead.
    scope main_: {
        addiu   sp, sp, -0x0028
        sw      ra, 0x0020(sp)
        sw      a0, 0x0024(sp)
        // Also reject an old callback after an interrupt/status transition.
        // Native SetStatus uninstalls it; this guard keeps event dispatch local
        // even if another package calls a saved routine on a later frame.
        lw      t0, 0x0084(a0)
        lw      t1, 0x0024(t0)
        lli     t2, GROUND_ACTION
        beq     t1, t2, _active
        lli     t2, AIR_ACTION
        bne     t1, t2, _end
        nop
        _active:
        lwc1    f4, 0x0078(a0)
        mtc1    r0, f6
        c.le.s  f4, f6
        nop
        bc1t    _complete
        nop
        _events:
        lw      a0, 0x0024(sp)
        lw      t0, 0x0084(a0)
        lw      t1, EVENT_CURSOR(t0)
        sltiu   t2, t1, 2
        beqz    t2, _duration
        nop
        sll     t2, t1, 3
        li      t3, event_table
        addu    t3, t3, t2
        lw      t4, 0x0000(t3)
        mtc1    t4, f6
        cvt.s.w f6, f6
        lwc1    f4, 0x0078(a0)
        c.le.s  f6, f4
        nop
        bc1f    _duration
        nop
        addiu   t1, t1, 1
        sw      t1, EVENT_CURSOR(t0)
        lw      t9, 0x0004(t3)
        jalr    t9
        nop
        b       _events
        nop
        _duration:
        lw      a0, 0x0024(sp)
        lli     t0, BlitzMovesData.USP_DURATION
        mtc1    t0, f6
        cvt.s.w f6, f6
        lwc1    f4, 0x0078(a0)
        c.le.s  f6, f4
        nop
        bc1f    _end
        nop
        _complete:
        // Helpless fall with the authored drift multiplier and landing lag.
        lw      a0, 0x0024(sp)
        li      t0, BlitzMovesData.fall_drift
        lw      a1, 0x0000(t0)         // drift multiplier bits
        or      a2, r0, r0
        lli     a3, 0x0001             // fall accelerate allowed
        lli     t0, 0x0001
        sw      t0, 0x0010(sp)         // land into LandingSpecial
        li      t0, BlitzMovesData.landing_speed
        lw      t0, 0x0000(t0)
        sw      t0, 0x0014(sp)         // landing animation speed
        jal     0x801438F0             // ftCommonFallSpecialSetStatus
        sw      r0, 0x0018(sp)         // no interrupt
        _end:
        lw      ra, 0x0020(sp)
        jr      ra
        addiu   sp, sp, 0x0028
    }

    // The single launch impulse, fired exactly once by the event cursor.
    // Forward travel follows the locked facing; a grounded start becomes
    // airborne here, an air start keeps its current kinetics.
    scope launch_: {
        addiu   sp, sp, -0x0028
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        lw      t0, 0x0084(a0)
        sw      r0, TURN_FLAG(t0)      // facing locks at launch
        li      t1, BlitzMovesData.launch_velocity
        lwc1    f4, 0x0000(t1)
        lwc1    f6, 0x0004(t1)
        lw      t2, FACING(t0)
        mtc1    t2, f8
        cvt.s.w f8, f8
        mul.s   f4, f4, f8
        swc1    f4, VEL_X(t0)
        swc1    f6, VEL_Y(t0)
        lw      t2, KINETICS(t0)
        bnez    t2, _end
        nop
        jal     0x800DEEC8             // mpCommonSetFighterAir
        or      a0, t0, r0
        _end:
        jal     launch_effect_
        lw      a0, 0x0018(sp)
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0028
    }

    // The common jump ring owns its own short lifetime. No attached object,
    // private model pointer or shared effect setting is stored on the fighter.
    // Native ABI used by Crash/Wario/Sonic: Vec3f*, type1, scale1.0.
    scope launch_effect_: {
        addiu sp, sp, -0x30
        sw ra, 0x14(sp)
        lw t0, 0x74(a0)
        lw t1, 0x1C(t0)
        sw t1, 0x20(sp)
        lw t1, 0x20(t0)
        sw t1, 0x24(sp)
        lw t1, 0x24(t0)
        sw t1, 0x28(sp)
        addiu a0, sp, 0x20
        lli a1, 1
        jal 0x800FF3F4 // native jump ring/smoke
        lui a2, 0x3F80
        jal 0x800269C0
        lli a0, BlitzMovesData.USP_LAUNCH_SFX
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x30
    }

    // A compact native impact flash at the actual midpoint of both hands.
    // Native joint transforms supply all coordinates; there is no fake catch
    // point or persistent prop. This is presentation, not a second attack.
    scope catch_effect_: {
        addiu sp, sp, -0x48
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        sw r0, 0x20(sp)
        sw r0, 0x24(sp)
        sw r0, 0x28(sp)
        lw t0, 0x84(a0)
        lw a0, BlitzModelData.HAND_STRUCT_OFFSET(t0)
        jal 0x800EDF24
        addiu a1, sp, 0x20
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        sw r0, 0x30(sp)
        sw r0, 0x34(sp)
        sw r0, 0x38(sp)
        lw a0, BlitzModelData.LEFT_HAND_STRUCT_OFFSET(t0)
        jal 0x800EDF24
        addiu a1, sp, 0x30
        lui t0, 0x3F00 // 0.5
        mtc1 t0, f10
        lwc1 f4, 0x20(sp)
        lwc1 f6, 0x30(sp)
        add.s f4, f4, f6
        mul.s f4, f4, f10
        swc1 f4, 0x20(sp)
        lwc1 f4, 0x24(sp)
        lwc1 f6, 0x34(sp)
        add.s f4, f4, f6
        mul.s f4, f4, f10
        swc1 f4, 0x24(sp)
        lwc1 f4, 0x28(sp)
        lwc1 f6, 0x38(sp)
        add.s f4, f4, f6
        mul.s f4, f4, f10
        swc1 f4, 0x28(sp)
        addiu a0, sp, 0x20
        or a1, r0, r0
        lli a2, BlitzMovesData.USP_CATCH_FX_STRENGTH
        jal 0x800FDC04 // native normal-impact flash; no shared effect edits
        or a3, r0, r0
        jal 0x800269C0
        lli a0, BlitzMovesData.USP_CATCH_SFX
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x48
    }

    // Both actions share these callbacks; current kinetics select the native
    // service, so a platform departure during startup needs no action change.
    scope physics_: {
        lw      t0, 0x0084(a0)
        lw      t0, KINETICS(t0)
        bnez    t0, _air
        nop
        j       0x800D8BB4             // ground friction
        nop
        _air:
        j       0x800D90E0             // air drift and gravity
        nop
    }
    scope collision_: {
        lw      t0, 0x0084(a0)
        lw      t0, KINETICS(t0)
        bnez    t0, _air
        nop
        li      a1, depart_
        j       0x800DDDDC             // platform departure, normal slide-off
        nop
        _air:
        li      a1, land_
        j       0x800DE80C             // landing and ledge grab
        nop
    }

    // Platform departure during grounded startup. Only kinetics change:
    // animation phase, the moveset and the event cursor keep running, so
    // the launch and hit events neither repeat nor skip.
    scope depart_: {
        lw      a0, 0x0084(a0)
        j       0x800DEEC8             // mpCommonSetFighterAir
        nop
    }

    // Ground contact after launch: native special landing clears the hitboxes.
    scope land_: {
        addiu   sp, sp, -0x0028
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        lw      a0, 0x0084(a0)
        jal     0x800DEE98             // mpCommonSetFighterGround
        nop
        lw      a0, 0x0018(sp)
        lli     a1, LANDING_ACTION
        or      a2, r0, r0
        li      t0, BlitzMovesData.landing_speed
        lw      a3, 0x0000(t0)         // landing frames / lag ticks bits
        jal     0x800E6F24             // ftMainSetStatus
        sw      r0, 0x0010(sp)
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0028
    }

    // ftMainSetStatus invokes this even when the new action preserves models.
    // Damage, capture, death, landing and interruption exits clear scratch.
    scope cleanup_: {
        lw      t0, 0x0084(a0)
        sw      r0, EVENT_CURSOR(t0)
        jr      ra
        sw      r0, TURN_FLAG(t0)
    }
}
