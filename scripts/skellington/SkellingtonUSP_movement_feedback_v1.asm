// Skellington's flame burst Up B. Replaces native Falcon Dive for Skellington only: no
// catch registration, captive throw, hit-confirm bounce or recovery reset.
// Markers, velocities, hitboxes and the flame display come from generated
// SkellingtonMovesData; the authored Action owns the pose and this code owns travel.
// Native references: ftmain.c, ftparam.c, mpcommon.c in
// https://github.com/VetriTheRetri/ssb-decomp-re .
scope SkellingtonUSP {
    constant GROUND_ACTION(0x00EB)
    constant AIR_ACTION(0x00EE)
    constant LANDING_ACTION(0x003B)     // native LandingSpecial
    constant EVENT_CURSOR(0x017C)       // motion_vars.flags.flag0, owned by this move
    constant TURN_FLAG(0x0180)          // motion_vars.flags.flag1, read by 0x80160370
    // Per-move origin latch. Neither the authored moveset nor native turn
    // interrupt uses flag2. Set at initialization, never inferred from an
    // action/kinetics transition; cleanup clears it before another move.
    constant ORIGIN_AIR(0x0184)        // motion_vars.flags.flag2: air1, ground0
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
    dw SkellingtonMovesData.USP_LAUNCH, launch_
    dw SkellingtonMovesData.USP_LAUNCH + 4, flame_
    dw SkellingtonMovesData.USP_LAUNCH + 8, flame_
    dw SkellingtonMovesData.USP_LAUNCH + 12, flame_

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
        // Latch the start origin once. Later floor loss or an action-ID
        // change must not grant an aerial recovery to a grounded start.
        lw      t1, 0x0024(t0)
        lli     t2, AIR_ACTION
        xor     t1, t1, t2
        sltiu   t1, t1, 1
        sw      t1, ORIGIN_AIR(t0)
        beqz    t1, _ground_start
        nop
        // Only an airborne recovery commits the remaining jumps.
        lw      t1, ATTR(t0)
        lw      t1, ATTR_JUMPS_MAX(t1)
        sb      t1, JUMPS_USED(t0)
        b       _cleanup_hook
        nop
        _ground_start:
        sw      r0, VEL_Y(t0)
        _cleanup_hook:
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
        sltiu   t2, t1, 4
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
        lli     t0, SkellingtonMovesData.USP_DURATION
        mtc1    t0, f6
        cvt.s.w f6, f6
        lwc1    f4, 0x0078(a0)
        c.le.s  f6, f4
        nop
        bc1f    _end
        nop
        _complete:
        lw      a0, 0x0024(sp)
        lw      t0, 0x0084(a0)
        lw      t0, ORIGIN_AIR(t0)
        beqz    t0, _ground_complete
        nop
        // Air-origin recovery retains authored helpless drift and landing lag.
        li      t0, SkellingtonMovesData.fall_drift
        lw      a1, 0x0000(t0)         // drift multiplier bits
        or      a2, r0, r0
        lli     a3, 0x0001             // fall accelerate allowed
        lli     t0, 0x0001
        sw      t0, 0x0010(sp)         // land into LandingSpecial
        li      t0, SkellingtonMovesData.landing_speed
        lw      t0, 0x0000(t0)
        sw      t0, 0x0014(sp)         // landing animation speed
        jal     0x801438F0             // ftCommonFallSpecialSetStatus
        sw      r0, 0x0018(sp)         // no interrupt
        b       _end
        nop
        _ground_complete:
        // Wait on a floor; ordinary Fall if the platform was left naturally.
        jal     0x800DEE54             // mpCommonSetFighterWaitOrFall
        nop
        _end:
        lw      ra, 0x0020(sp)
        jr      ra
        addiu   sp, sp, 0x0028
    }

    // The single launch impulse, fired exactly once by the event cursor.
    // A ground-origin burst has no launch impulse, even after pre-marker
    // floor loss or an action-ID change. Air-origin travel stays unchanged.
    scope launch_: {
        addiu   sp, sp, -0x0028
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        lw      t0, 0x0084(a0)
        sw      r0, TURN_FLAG(t0)      // facing locks at launch
        lw      t2, ORIGIN_AIR(t0)
        beqz    t2, _ground
        nop
        li      t1, SkellingtonMovesData.launch_velocity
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
        b       _end
        nop
        _ground:
        lw      t2, KINETICS(t0)
        bnez    t2, _end              // retain natural falling speed off an edge
        nop
        sw      r0, VEL_Y(t0)
        _end:
        jal     flame_
        lw      a0, 0x0018(sp)
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0028
    }

    // Common particle bank, native Vec3f/lr ABI. Four small bursts follow the
    // rising fighter; no imported effect files or Falcon punch resources.
    scope flame_: {
        addiu   sp, sp, -0x30
        sw      ra, 0x0014(sp)
        lw      t0, 0x0074(a0)
        lw      t1, 0x0084(a0)
        lw      a1, FACING(t1)
        lw      t2, 0x001C(t0)
        sw      t2, 0x0020(sp)
        lwc1    f4, 0x0020(t0)
        lui     t2, 0x4316             // torso offset: 150 runtime units
        mtc1    t2, f6
        add.s   f4, f4, f6
        swc1    f4, 0x0024(sp)
        lw      t2, 0x0024(t0)
        sw      t2, 0x0028(sp)
        jal     0x800FE9B4             // efManagerFlameLRMakeEffect
        addiu   a0, sp, 0x0020
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x30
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
        li      t0, SkellingtonMovesData.landing_speed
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
        sw      r0, ORIGIN_AIR(t0)
        jr      ra
        sw      r0, TURN_FLAG(t0)
    }
}

