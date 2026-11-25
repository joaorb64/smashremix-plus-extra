// A package-owned ice shot. Freeze.ELEMENT alone is insufficient in vanilla:
// the required existing Freeze import supplies real entry/mash/thaw/status
// handling. Do not replace that import with a tint or damage-table alias.
if Freeze.ELEMENT != SubZeroIceData.ELEMENT {
    error "Sub-Zero projectile element differs from the real Freeze import"
}
scope SubZeroIce {
    constant GROUND_ACTION(0xE4)
    constant AIR_ACTION(0xE5)
    constant RELEASED(0x17C)
    constant STATUS_CALLBACK(0xA0C)
    OS.align(4)
    empty_moveset:
    dw 0 // no inherited Falcon Punch hitbox/voice/effect commands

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
        sw r0, RELEASED(t0)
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
        lw t1, RELEASED(t0)
        bnez t1, _duration
        nop
        lli t1, SubZeroIceData.RELEASE_FRAME
        mtc1 t1, f6
        cvt.s.w f6, f6
        c.le.s f6, f4
        nop
        bc1f _duration
        nop
        lli t1, 1
        sw t1, RELEASED(t0) // consume before allocation, including pool failure
        jal fire_
        nop
        _duration:
        lw a0, 0x18(sp)
        lli t1, SubZeroIceData.DURATION
        mtc1 t1, f6
        cvt.s.w f6, f6
        lwc1 f4, 0x78(a0)
        c.le.s f6, f4
        nop
        bc1f _end
        nop
        _complete:
        jal 0x800DEE54 // native Wait/Fall and normal status cleanup
        lw a0, 0x18(sp)
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x28
    }
    scope cleanup_: {
        lw t0, 0x84(a0)
        jr ra
        sw r0, RELEASED(t0)
    }
    scope physics_: {
        lw t0, 0x84(a0)
        lw t0, 0x14C(t0)
        bnez t0, _air
        nop
        j 0x800D8BB4 // ground friction
        nop
        _air:
        j 0x800D90E0 // normal aerial gravity/drift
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
    // Retain action frame and consumed release through ground/air transitions.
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
    dw 0, 1, Character.SUBZERO_file_6_ptr, 0, 0x1C000000
    dw projectile_main_, 0x80167C04, remove_, remove_, remove_, remove_
    dw 0x80168A14, remove_, 0, 0, 0

    scope fire_: {
        addiu sp, sp, -0x40
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        sw s1, 0x30(sp)
        sw r0, 0x20(sp)
        sw r0, 0x24(sp)
        sw r0, 0x28(sp)
        lw t0, 0x84(a0)
        lw a0, SubZeroIceData.HAND_STRUCT_OFFSET(t0)
        jal 0x800EDF24
        addiu a1, sp, 0x20
        sw r0, 0x28(sp) // gameplay depth
        lw a0, 0x18(sp)
        lw s1, 0x84(a0) // Remix weapon constructor's saved-caller fighter ABI
        li a1, projectile
        addiu a2, sp, 0x20
        jal 0x801655C8
        lui a3, 0x8000
        beqz v0, _end
        nop
        lw t0, 0x84(v0)
        lli t1, SubZeroIceData.PROJECTILE_LIFETIME
        sw t1, 0x268(t0)
        lw t1, 0x18(t0)
        mtc1 t1, f4
        cvt.s.w f4, f4
        li t1, SubZeroIceData.SPEED_BITS
        mtc1 t1, f6
        mul.s f4, f4, f6
        swc1 f4, 0x20(t0)
        sw r0, 0x24(t0)
        sw r0, 0x28(t0)
        _end:
        lw s1, 0x30(sp)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x40
    }
    scope projectile_main_: {
        j 0x80167FE8 // native finite lifetime; no persistent owner/target pointer
        lw a0, 0x84(a0)
    }
    scope remove_: {
        jr ra // native dispatcher destroys once; reflection/absorption stay native
        lli v0, 1
    }
}
