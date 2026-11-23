// Finite ghost flight. The native generic aerial-jump interrupt already checks
// fresh presses and attr->jumps_max. Intercept only its initializer for Gengar;
// Kirby/Puff and their existing clone integrations retain their native paths.
scope Flight {
    constant MAX_JUMPS(6)                     // ground takeoff + five air lifts

    // Owned ROM prologue at 0x8013FD74: 27BDFFD0 AFBF0024.
    // No existing Remix patch occupies these two instructions. Resume before
    // the original s0/a1 saves so every other fighter sees the same frame/args.
    OS.patch_start(0xBA7B4, 0x8013FD74)
    j       jump_initial_
    nop
    OS.patch_end()

    scope jump_initial_: {
        lw      t0, 0x0084(a0)                // fighter struct
        lw      t1, 0x0008(t0)                // character ID
        lli     at, Character.id.GENGAR
        beq     t1, at, begin_
        nop

        addiu   sp, sp, -0x0030               // original instruction 1
        sw      ra, 0x0024(sp)                // original instruction 2
        j       0x8013FD7C
        nop
    }

    // a0 = fighter GObj, a1 = native jump-input source (both use stick X).
    // Keep the native jumps_used byte, not a parallel counter: landing/ledge/
    // respawn and special-fall restrictions consequently retain engine rules;
    // attacks, damage and animation changes cannot refill the lift bank.
    scope begin_: {
        addiu   sp, sp, -0x0040
        sw      ra, 0x0034(sp)
        sw      s0, 0x0030(sp)
        lw      s0, 0x0084(a0)
        lbu     t0, 0x0148(s0)
        bnez    t0, _have_count
        nop
        lli     t0, 1                        // defensive walk-off normalization
        _have_count:
        sltiu   at, t0, MAX_JUMPS
        beqz    at, _return                   // also guard direct initializers
        nop
        sw      t0, 0x0028(sp)
        addiu   t1, t0, -1
        sll     t1, t1, 2
        li      t2, lift_actions
        addu    t2, t2, t1
        lw      a1, 0x0000(t2)
        or      a2, r0, r0                    // start frame 0.0
        lui     a3, 0x3F80                    // animation speed 1.0
        lli     t2, 0x0100                    // FTSTATUS_PRESERVE_PLAYERTAG
        jal     0x800E6F24                    // ftMainSetStatus
        sw      t2, 0x0010(sp)

        lw      t0, 0x0028(sp)                // pre-change jump count
        addiu   t1, t0, -1
        sll     t1, t1, 2
        li      t2, lift_velocities
        addu    t2, t2, t1
        lwc1    f0, 0x0000(t2)
        swc1    f0, 0x004C(s0)                // actual upward speed; no TransN

        lw      t2, 0x09C8(s0)
        lb      t1, 0x01C2(s0)                // signed stick X
        mtc1    t1, f0
        cvt.s.w f0, f0
        lwc1    f2, 0x0044(t2)                // aerial_jump_vel_x
        mul.s   f0, f0, f2
        swc1    f0, 0x0048(s0)

        addiu   t0, t0, 1
        sb      t0, 0x0148(s0)                // exactly one charge consumed
        lli     t0, 0x00FE
        sb      t0, 0x0269(s0)                // native stick-buffer reset
        lbu     t0, 0x0192(s0)
        ori     t0, t0, 0x0080
        sb      t0, 0x0192(s0)                // special interrupts allowed
        sw      r0, 0x0180(s0)                // native multi-jump motion flag1

        lw      t0, 0x0044(s0)                // facing +/-1
        mult    t0, t1
        mflo    t0
        slti    at, t0, -30
        beqz    at, _no_turn
        or      t0, r0, r0
        lli     t0, 12                       // native smooth aerial turn
        _no_turn:
        sw      t0, 0x0B20(s0)
        jal     0x8013FA90                    // first model-yaw update
        or      a0, s0, r0

        _return:
        lw      s0, 0x0030(sp)
        lw      ra, 0x0034(sp)
        addiu   sp, sp, 0x0040
        jr      ra
        nop
    }

    align(4)
    lift_actions:
    dw Action.FlightLift1, Action.FlightLift2, Action.FlightLift3
    dw Action.FlightLift4, Action.FlightLift5

    // Last four values are the native Kirby curve. The first is tuned below
    // Mewtwo's 79-unit impulse for the lower Gengar gravity. Keep these gameplay
    // velocities separate from the 24-unit purely visual hover elevation.
    lift_velocities:
    float32 64.0, 60.0, 52.0, 47.0, 40.0
}
