// Dedicated forward spear. It owns one launch and one brake event, while
// native kinetics/collision retain grounded travel, ledge departure and land.
scope BlitzDSP {
    constant GROUND_ACTION(0xE6)
    constant AIR_ACTION(0xE7)
    constant EVENT_CURSOR(0x17C)
    constant STATUS_CALLBACK(0xA0C)
    align(4)
    event_table:
    dw BlitzMovesData.DSP_LAUNCH, launch_
    dw BlitzMovesData.DSP_BRAKE, brake_

    scope initial_ground_: {
        j initial_
        lli a1, GROUND_ACTION
    }
    scope initial_air_: {
        j initial_
        lli a1, AIR_ACTION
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
        _events:
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lw t1, EVENT_CURSOR(t0)
        sltiu t2, t1, 2
        beqz t2, _duration
        nop
        sll t2, t1, 3
        li t3, event_table
        addu t3, t3, t2
        lw t4, 0(t3)
        mtc1 t4, f6
        cvt.s.w f6, f6
        lwc1 f4, 0x78(a0)
        c.le.s f6, f4
        nop
        bc1f _duration
        nop
        addiu t1, t1, 1
        sw t1, EVENT_CURSOR(t0) // consume before dispatch, including skipped ticks
        lw t9, 4(t3)
        jalr t9
        nop
        b _events
        nop
        _duration:
        lw a0, 0x18(sp)
        lli t1, BlitzMovesData.DSP_DURATION
        mtc1 t1, f6
        cvt.s.w f6, f6
        lwc1 f4, 0x78(a0)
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
        addiu sp, sp, 0x28
    }
    scope launch_: {
        lw t0, 0x84(a0)
        li t1, BlitzMovesData.tackle_velocity
        lwc1 f4, 0(t1)
        lw t2, 0x44(t0)
        mtc1 t2, f6
        cvt.s.w f6, f6
        mul.s f4, f4, f6
        swc1 f4, 0x48(t0)
        // Native ground velocity is facing-relative. Ground transfer applies
        // lr, so keep this value positive for a forward spear in both facings.
        lw t2, 0(t1)
        sw t2, 0x60(t0)
        lw t2, 0x14C(t0)
        beqz t2, _end
        nop
        lw t2, 4(t1)
        sw t2, 0x4C(t0)
        _end:
        jr ra
        nop
    }
    scope brake_: {
        lw t0, 0x84(a0)
        sw r0, 0x48(t0)
        jr ra
        sw r0, 0x60(t0)
    }
    scope physics_: {
        lw t0, 0x84(a0)
        lw t1, EVENT_CURSOR(t0)
        lli t2, 1
        bne t1, t2, _ordinary
        nop
        lw t1, 0x14C(t0)
        bnez t1, _spear_air
        nop
        j 0x800D87D0 // native ground-to-air velocity transfer
        nop
        _spear_air:
        // Gravity preserves stage interaction while locked spear velocity
        // prevents ordinary stick drift from changing its attack direction.
        lw t1, 0x9C8(t0)
        or a0, t0, r0
        lw a1, 0x58(t1)
        j 0x800D8D68
        lw a2, 0x5C(t1)
        _ordinary:
        j BlitzSpecial.physics_
        nop
    }
    scope collision_: {
        j BlitzSpecial.collision_
        nop
    }
    scope cleanup_: {
        lw t0, 0x84(a0)
        jr ra
        sw r0, EVENT_CURSOR(t0)
    }
}
