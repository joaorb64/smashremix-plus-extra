// Fictional original book strike/hop. The actual book stays on hand.L.
// No projectile, catch, historical voice, model swap or persistent allocation.
scope MisesSpecial {
    constant NSP_GROUND(0xE4)
    constant NSP_AIR(0xE5)
    constant USP_GROUND(0xEB)
    constant USP_AIR(0xEE)
    constant LANDING_ACTION(0x3B)
    constant EVENT_CURSOR(0x17C)
    constant TURN_FLAG(0x180)
    constant STARTED(0x184)
    constant STATUS_CALLBACK(0xA0C)
    constant KINETICS(0x14C)
    constant FACING(0x44)
    constant VEL_X(0x48)
    constant VEL_Y(0x4C)

    // a1 mask: 0=own actor, 1=Neutral, 2=Up, 3=either special.
    // v0 bool; t0 player when valid. Never touch foreign actor scratch.
    scope eligible_: {
        or v0, r0, r0
        beqz a0, _end
        nop
        lw t0, 0x84(a0)
        beqz t0, _end
        nop
        lw t1, 8(t0)
        lli t2, Character.id.MISES
        bne t1, t2, _end
        nop
        beqz a1, _yes
        nop
        lw t1, 0x24(t0)
        addiu t2, t1, -NSP_GROUND
        sltiu t2, t2, 2
        beqz t2, _up
        nop
        andi t2, a1, 1
        bnez t2, _yes
        nop
        _up:
        andi t2, a1, 2
        beqz t2, _end
        nop
        lli t2, USP_GROUND
        beq t1, t2, _yes
        nop
        lli t2, USP_AIR
        bne t1, t2, _end
        nop
        _yes:
        lli v0, 1
        _end:
        jr ra
        nop
    }
    scope initial_nsp_ground_: {
        j initial_
        lli a1, NSP_GROUND
    }
    scope initial_nsp_air_: {
        j initial_
        lli a1, NSP_AIR
    }
    scope initial_usp_ground_: {
        j initial_usp_
        lli a1, USP_GROUND
    }
    scope initial_usp_air_: {
        j initial_usp_
        lli a1, USP_AIR
    }
    scope initial_: {
        addiu sp, sp, -0x28
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        sw a1, 0x1C(sp)
        jal eligible_
        or a1, r0, r0
        beqz v0, _end
        nop
        lw a1, 0x1C(sp)
        or a2, r0, r0
        lui a3, 0x3F80
        jal 0x800E6F24
        sw r0, 0x10(sp)
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        sw r0, EVENT_CURSOR(t0)
        sw r0, TURN_FLAG(t0)
        sw r0, STARTED(t0)
        li t1, cleanup_
        sw t1, STATUS_CALLBACK(t0)
        _end:
        lw a0, 0x18(sp)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x28
    }
    scope initial_usp_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        jal initial_
        sw a0, 0x18(sp)
        jal eligible_
        lli a1, 2
        beqz v0, _end
        nop
        jal consume_jumps_
        nop
        _end:
        lw a0, 0x18(sp)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope consume_jumps_: {
        beqz a0, _end
        nop
        lw t0, 0x84(a0)
        beqz t0, _end
        nop
        lw t1, 8(t0)
        lli t2, Character.id.MISES
        bne t1, t2, _end
        nop
        lw t1, 0x9C8(t0)
        lw t1, 0x64(t1)
        sb t1, 0x148(t0)
        _end:
        jr ra
        nop
    }
    scope nsp_main_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        lli a1, 1
        beqz v0, _end
        nop
        lwc1 f4, 0x78(a0)
        mtc1 r0, f6
        c.lt.s f4, f6
        nop
        bc1t _complete
        nop
        c.eq.s f4, f6
        nop
        bc1f _positive
        nop
        lw t1, STARTED(t0)
        beqz t1, _end // initial frame zero is a valid pose
        nop
        b _complete // terminal zero after positive playback
        nop
        _positive:
        lli t1, 1
        sw t1, STARTED(t0)
        lli t1, MisesMovesData.NSP_DURATION
        mtc1 t1, f6
        cvt.s.w f6, f6
        c.le.s f6, f4
        nop
        bc1f _end
        nop
        _complete:
        jal 0x800DEE54
        lw a0, 0x18(sp)
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope usp_main_: {
        addiu sp, sp, -0x28
        sw ra, 0x20(sp)
        sw a0, 0x24(sp)
        jal eligible_
        lli a1, 2
        beqz v0, _end
        nop
        lwc1 f4, 0x78(a0)
        mtc1 r0, f6
        c.lt.s f4, f6
        nop
        bc1t _complete
        nop
        c.eq.s f4, f6
        nop
        bc1f _positive
        nop
        lw t1, STARTED(t0)
        beqz t1, _end
        nop
        b _complete
        nop
        _positive:
        lli t1, 1
        sw t1, STARTED(t0)
        lli t1, MisesMovesData.USP_DURATION
        mtc1 t1, f6
        cvt.s.w f6, f6
        c.le.s f6, f4
        nop
        bc1t _complete
        nop
        lw t1, EVENT_CURSOR(t0)
        bnez t1, _end
        nop
        lli t1, MisesMovesData.USP_LAUNCH
        mtc1 t1, f6
        cvt.s.w f6, f6
        c.le.s f6, f4
        nop
        bc1f _end
        nop
        lli t1, 1
        sw t1, EVENT_CURSOR(t0) // claimed before dispatch
        jal launch_
        nop
        b _end
        nop
        _complete:
        lw a0, 0x24(sp)
        li t0, MisesMovesData.fall_drift
        lw a1, 0(t0)
        or a2, r0, r0
        lli a3, 1
        lli t0, 1
        sw t0, 0x10(sp)
        li t0, MisesMovesData.landing_speed
        lw t0, 0(t0)
        sw t0, 0x14(sp)
        jal 0x801438F0 // native helpless, special landing, no interrupt
        sw r0, 0x18(sp)
        jal consume_jumps_
        lw a0, 0x24(sp)
        _end:
        lw ra, 0x20(sp)
        jr ra
        addiu sp, sp, 0x28
    }
    scope launch_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        lli a1, 2
        beqz v0, _end
        nop
        lw t1, EVENT_CURSOR(t0)
        lli t2, 1
        bne t1, t2, _end
        nop
        lw t1, KINETICS(t0)
        bnez t1, _impulse
        nop
        jal 0x800DEEC8
        or a0, t0, r0
        _impulse:
        lw a0, 0x18(sp)
        jal consume_jumps_ // SetAir resets jumps to one; consume max AFTER it
        nop
        lw t0, 0x84(a0)
        lli t1, 2
        sw t1, EVENT_CURSOR(t0) // committed; private launch cannot fire twice
        li t1, MisesMovesData.launch_velocity
        lwc1 f4, 0(t1)
        lwc1 f6, 4(t1)
        lw t2, FACING(t0)
        mtc1 t2, f8
        cvt.s.w f8, f8
        mul.s f4, f4, f8
        swc1 f4, VEL_X(t0)
        swc1 f6, VEL_Y(t0)
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope physics_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        lli a1, 3
        beqz v0, _end
        nop
        lw t1, KINETICS(t0)
        bnez t1, _air
        nop
        li t9, 0x800D8BB4
        b _dispatch
        nop
        _air:
        li t9, 0x800D90E0
        _dispatch:
        lw a0, 0x18(sp)
        lw ra, 0x14(sp)
        addiu sp, sp, 0x20
        jr t9
        nop
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope nsp_collision_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        lli a1, 1
        beqz v0, _end
        nop
        lw t1, KINETICS(t0)
        bnez t1, _air
        nop
        li a1, depart_
        li t9, 0x800DDDDC
        b _dispatch
        nop
        _air:
        li a1, nsp_land_
        li t9, 0x800DE6E4
        _dispatch:
        lw a0, 0x18(sp)
        lw ra, 0x14(sp)
        addiu sp, sp, 0x20
        jr t9
        nop
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope usp_collision_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        lli a1, 2
        beqz v0, _end
        nop
        lw t1, KINETICS(t0)
        bnez t1, _air
        nop
        li a1, depart_
        li t9, 0x800DDDDC
        b _dispatch
        nop
        _air:
        li a1, usp_land_
        li t9, 0x800DE80C
        _dispatch:
        lw a0, 0x18(sp)
        lw ra, 0x14(sp)
        addiu sp, sp, 0x20
        jr t9
        nop
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope depart_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        lli a1, 3
        beqz v0, _end
        nop
        jal 0x800DEEC8
        or a0, t0, r0
        lw a0, 0x18(sp)
        jal eligible_
        lli a1, 2
        beqz v0, _end
        nop
        jal consume_jumps_ // Up startup walked off: SetAir also resets jumps
        nop
        _end:
        lw a0, 0x18(sp)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope nsp_land_: {
        // Kinetics only: do not reset commands or single-hit victim records.
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        jal eligible_
        lli a1, 1
        beqz v0, _end
        nop
        jal 0x800DEE98
        or a0, t0, r0
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope usp_land_: {
        addiu sp, sp, -0x28
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        lli a1, 2
        beqz v0, _end
        nop
        jal 0x800DEE98
        or a0, t0, r0
        lw a0, 0x18(sp)
        lli a1, LANDING_ACTION
        or a2, r0, r0
        lui a3, 0x3F80
        jal 0x800E6F24
        sw r0, 0x10(sp)
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x28
    }
    scope cleanup_: {
        beqz a0, _end
        nop
        lw t0, 0x84(a0)
        beqz t0, _end
        nop
        lw t1, 8(t0)
        lli t2, Character.id.MISES
        bne t1, t2, _end
        nop
        sw r0, EVENT_CURSOR(t0)
        sw r0, TURN_FLAG(t0)
        sw r0, STARTED(t0)
        _end:
        jr ra
        nop
    }
}
