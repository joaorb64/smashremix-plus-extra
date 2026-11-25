// Shared ground/air lifecycle for Head Toss and Fright. Motion flag0 is an
// event cursor; the head display itself is derived from action/frame per draw.
scope SkellingtonSpecial {
    constant NSP_GROUND(0xE4)
    constant NSP_AIR(0xE5)
    constant DSP_GROUND(0xE6)
    constant DSP_AIR(0xE7)
    constant EVENT_CURSOR(0x017C)
    constant ACTIVE_HEAD(0x0ADC) // Captain passive word; native specials replaced
    constant STATUS_CALLBACK(0x0A0C)

    scope initial_script_: {
        sw r0, ACTIVE_HEAD(v1)
        lw t0, 0x0004(v1)
        lw t1, 0x002C(t0)
        li t2, SkellingtonVisuals.NATIVE_DISPLAY
        bne t1, t2, _continue
        nop
        li t1, SkellingtonVisuals.display_
        sw t1, 0x002C(t0)
        _continue:
        j 0x800D7F0C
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
    scope initial_dsp_ground_: {
        j initial_
        lli a1, DSP_GROUND
    }
    scope initial_dsp_air_: {
        j initial_
        lli a1, DSP_AIR
    }
    scope initial_: {
        addiu sp, sp, -0x28
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        or a2, r0, r0
        lui a3, 0x3F80
        jal 0x800E6F24
        sw r0, 0x10(sp)
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        sw r0, EVENT_CURSOR(t0)
        li t1, cleanup_
        sw t1, STATUS_CALLBACK(t0)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x28
    }
    scope main_: {
        addiu sp, sp, -0x28
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        lwc1 f4, 0x78(a0)
        mtc1 r0, f6
        c.le.s f4, f6
        nop
        bc1t _complete
        nop
        lw t0, 0x84(a0)
        lw t1, 0x24(t0)
        addiu t1, t1, -NSP_GROUND
        sltiu t1, t1, 2
        beqz t1, _fright
        nop
        lw t1, EVENT_CURSOR(t0)
        bnez t1, _nsp_duration
        nop
        lli t1, SkellingtonMovesData.NSP_HEAD_RELEASE
        mtc1 t1, f6
        cvt.s.w f6, f6
        c.le.s f6, f4
        nop
        bc1f _nsp_duration
        nop
        lli t1, 1
        sw t1, EVENT_CURSOR(t0) // consume before allocation, including hitlag
        jal SkellingtonHead.fire_
        nop
        _nsp_duration:
        lli t1, SkellingtonMovesData.NSP_DURATION
        b _duration
        nop
        _fright:
        lli t1, SkellingtonMovesData.DSP_DURATION
        _duration:
        lw a0, 0x18(sp)
        mtc1 t1, f6
        cvt.s.w f6, f6
        lwc1 f4, 0x78(a0)
        c.le.s f6, f4
        nop
        bc1f _end
        nop
        _complete:
        jal 0x800DEE54 // native wait/fall clears attacks and move scratch
        lw a0, 0x18(sp)
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x28
    }
    scope cleanup_: {
        lw t0, 0x84(a0)
        jr ra
        sw r0, EVENT_CURSOR(t0)
    }
    scope ground_collision_: {
        j collision_
        nop
    }
    scope air_collision_: {
        j collision_
        nop
    }
    scope physics_: {
        lw t0, 0x84(a0)
        lw t0, 0x14C(t0)
        bnez t0, _air
        nop
        j 0x800D8BB4
        nop
        _air:
        j 0x800D90E0
        nop
    }
    scope collision_: {
        lw t0, 0x84(a0)
        lw t0, 0x14C(t0)
        bnez t0, _air
        nop
        li a1, depart_
        j 0x800DDDDC
        nop
        _air:
        li a1, land_
        j 0x800DE6E4
        nop
    }
    // Switch only kinetics. Keeping the existing action/moveset preserves the
    // single-hit victim records and consumed projectile event across contact.
    scope depart_: {
        lw a0, 0x84(a0)
        j 0x800DEEC8
        nop
    }
    scope land_: {
        lw a0, 0x84(a0)
        j 0x800DEE98
        nop
    }
}
