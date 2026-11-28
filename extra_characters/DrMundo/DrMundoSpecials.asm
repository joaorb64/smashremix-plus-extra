// Dr. Mundo's owned specials. Reversible Smash defaults, not League balance.
// No persistent owner pointers or immunity state survive either action.
scope DrMundoSpecials {
    constant THROW_GROUND(0xE4)
    constant THROW_AIR(0xE5)
    constant DOSAGE_GROUND(0xE6)
    constant DOSAGE_AIR(0xE7)
    constant EVENT_COUNT(0x17C)
    constant NEXT_HEAL(0x180)
    constant STARTED(0x184)
    constant STATUS_CALLBACK(0xA0C)
    OS.align(4)
    empty_moveset:; dw 0

    scope throw_ground_: {
        j initial_
        lli a1, THROW_GROUND
    }
    scope throw_air_: {
        j initial_
        lli a1, THROW_AIR
    }
    scope dosage_ground_: {
        j initial_
        lli a1, DOSAGE_GROUND
    }
    scope dosage_air_: {
        j initial_
        lli a1, DOSAGE_AIR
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
        sw r0, EVENT_COUNT(t0)
        sw r0, STARTED(t0)
        lli t1, DrMundoMovesData.HEAL_INTERVAL
        sw t1, NEXT_HEAL(t0)
        li t1, cleanup_
        sw t1, STATUS_CALLBACK(t0)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x28
    }
    scope throw_main_: {
        addiu sp, sp, -0x28
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lw t1, 0x24(t0)
        lli t2, THROW_GROUND
        beq t1, t2, _active
        lli t2, THROW_AIR
        bne t1, t2, _end // a saved old callback must not fire after interruption
        nop
        _active:
        lwc1 f4, 0x78(a0)
        mtc1 r0, f6
        c.le.s f4, f6
        nop
        bc1f _running
        nop
        lw t1, STARTED(t0)
        bnez t1, _complete // after positive playback, zero is the native End sentinel
        nop
        c.lt.s f4, f6
        nop
        bc1t _complete // negative EOF is valid even if no positive frame was seen
        nop
        b _end // the first frame zero is a valid initial pose
        nop
        _running:
        lli t1, 1
        sw t1, STARTED(t0)
        lw t1, EVENT_COUNT(t0)
        bnez t1, _duration
        nop
        lli t1, DrMundoMovesData.RELEASE_FRAME
        mtc1 t1, f6
        cvt.s.w f6, f6
        c.le.s f6, f4
        nop
        bc1f _duration
        nop
        lli t1, 1
        sw t1, EVENT_COUNT(t0) // consume before allocation, including pool failure
        jal fire_
        nop
        _duration:
        lw a0, 0x18(sp)
        lli t1, DrMundoMovesData.THROW_DURATION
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
    scope dosage_main_: {
        addiu sp, sp, -0x28
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lw t1, 0x24(t0)
        lli t2, DOSAGE_GROUND
        beq t1, t2, _active
        lli t2, DOSAGE_AIR
        bne t1, t2, _end // stale saved callbacks cannot heal a later status
        nop
        _active:
        lwc1 f4, 0x78(a0)
        mtc1 r0, f6
        c.le.s f4, f6
        nop
        bc1f _running
        nop
        lw t1, STARTED(t0)
        bnez t1, _complete
        nop
        c.lt.s f4, f6
        nop
        bc1t _complete
        nop
        b _end
        nop
        _running:
        lli t1, 1
        sw t1, STARTED(t0)
        // Catch skipped frames, consume each milestone before healing, and
        // bound the loop to five. Repeated hitlag frames cannot heal twice.
        _heal_loop:
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lw t1, EVENT_COUNT(t0)
        sltiu t2, t1, DrMundoMovesData.HEAL_COUNT
        beqz t2, _duration
        nop
        lw t2, NEXT_HEAL(t0)
        mtc1 t2, f6
        cvt.s.w f6, f6
        lwc1 f4, 0x78(a0)
        c.le.s f6, f4
        nop
        bc1f _duration
        nop
        addiu t1, t1, 1
        sw t1, EVENT_COUNT(t0)
        addiu t2, t2, DrMundoMovesData.HEAL_INTERVAL
        sw t2, NEXT_HEAL(t0)
        lw t1, 0x2C(t0)
        blez t1, _heal_loop // native add_percent must never make percent negative
        nop
        or a0, t0, r0
        jal Character.add_percent_
        addiu a1, r0, -1
        b _heal_loop
        nop
        _duration:
        lli t1, DrMundoMovesData.DOSAGE_DURATION
        mtc1 t1, f6
        cvt.s.w f6, f6
        lw a0, 0x18(sp)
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
    scope cleanup_: {
        lw t0, 0x84(a0)
        sw r0, EVENT_COUNT(t0)
        sw r0, STARTED(t0)
        jr ra
        sw r0, NEXT_HEAL(t0)
    }
    scope physics_: {
        lw t0, 0x84(a0)
        lw t0, 0x14C(t0)
        bnez t0, _air
        nop
        j 0x800D8BB4
        nop
        _air:
        j 0x800D90E0 // normal gravity/drift, including airborne medicine channel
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

    OS.align(16)
    projectile:
    dw 0, 1, Character.DRMUNDO_file_6_ptr, 0, 0x1C000000
    dw projectile_main_, 0x80167C04, remove_, remove_, remove_, remove_
    dw 0x80168A14, remove_, 0, 0, 0

    scope fire_: {
        addiu sp, sp, -0x40
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        sw s1, 0x30(sp)
        li t0, DrMundoCleaverVisual.LOCAL_X_BITS
        sw t0, 0x20(sp)
        li t0, DrMundoCleaverVisual.LOCAL_Y_BITS
        sw t0, 0x24(sp)
        li t0, DrMundoCleaverVisual.LOCAL_Z_BITS
        sw t0, 0x28(sp)
        lw t0, 0x84(a0)
        lw a0, DrMundoMovesData.HAND_STRUCT_OFFSET(t0)
        jal 0x800EDF24
        addiu a1, sp, 0x20
        sw r0, 0x28(sp)
        lw a0, 0x18(sp)
        lw s1, 0x84(a0)
        li a1, projectile
        addiu a2, sp, 0x20
        jal 0x801655C8
        lui a3, 0x8000
        beqz v0, _end
        nop
        lw t0, 0x84(v0)
        lli t1, DrMundoMovesData.PROJECTILE_LIFETIME
        sw t1, 0x268(t0)
        lw t1, 0x18(t0)
        mtc1 t1, f4
        cvt.s.w f4, f4
        li t1, DrMundoMovesData.SPEED_BITS
        mtc1 t1, f6
        mul.s f4, f4, f6
        swc1 f4, 0x20(t0)
        sw r0, 0x24(t0)
        sw r0, 0x28(t0)
        // wpManagerMakeWeapon copies lr but does not rotate its DObj.
        // Match native blaster/reflector world-plane orientation for this
        // asymmetric actual blade, including a left-facing initial throw.
        lw t1, 0x74(v0)
        lw t2, 0x18(t0)
        bgez t2, _visual_right
        nop
        li t2, 0x40490FDB // float32 pi
        b _end
        sw t2, 0x38(t1)
        _visual_right:
        sw r0, 0x38(t1)
        _end:
        lw s1, 0x30(sp)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x40
    }
    scope projectile_main_: {
        j 0x80167FE8 // finite native lifetime; no fighter/target ownership cache
        lw a0, 0x84(a0)
    }
    scope remove_: {
        jr ra
        lli v0, 1
    }
}
