// One football per original owner. Native weapon ownership/team/reflection,
// swept collision and proc_dead destruction remain authoritative.
scope BlitzFootball {
    constant ORIGINAL_OWNER(0x02A0) // unused generic WP status-vars word
    OS.align(16)
    projectile:
    dw 0, 1, Character.BLITZ_file_4_ptr
    dw BlitzModelData.FOOTBALL_PROJECTILE_ATTRIBUTES, 0x1C000000
    dw main_, stage_, hit_, hit_, hit_, hit_
    dw reflect_, 0, 0, 0, 0

    scope fire_: {
        addiu sp, sp, -0x40
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        sw s1, 0x30(sp)
        lw t0, 0x84(a0)
        lw t1, BlitzSpecial.ACTIVE_BALL(t0)
        bnez t1, _end
        nop
        li t1, BlitzMovesData.ball_grip
        lw t2, 0(t1)
        sw t2, 0x20(sp)
        lw t2, 4(t1)
        sw t2, 0x24(sp)
        lw t2, 8(t1)
        sw t2, 0x28(sp)
        lw a0, BlitzModelData.HAND_STRUCT_OFFSET(t0)
        jal 0x800EDF24
        addiu a1, sp, 0x20
        sw r0, 0x28(sp) // gameplay depth
        lw a0, 0x18(sp)
        lw s1, 0x84(a0) // Remix constructor's saved-caller fighter ABI
        li a1, projectile
        addiu a2, sp, 0x20
        jal 0x801655C8
        lui a3, 0x8000
        beqz v0, _end // local weapon-pool exhaustion
        nop
        lw t0, 0x18(sp)
        lw t1, 0x84(t0)
        sw v0, BlitzSpecial.ACTIVE_BALL(t1)
        lw t1, 0x84(v0)
        sw t0, ORIGINAL_OWNER(t1)
        li t0, hit_
        sw t0, 0x298(t1) // proc_dead also covers external cleanup
        lli t0, BlitzMovesData.BALL_LIFETIME
        sw t0, 0x268(t1)
        lw t0, 0x18(t1)
        mtc1 t0, f4
        cvt.s.w f4, f4
        li t0, BlitzMovesData.ball_speed
        lwc1 f6, 0(t0)
        mul.s f4, f4, f6
        swc1 f4, 0x20(t1)
        li t0, BlitzMovesData.ball_initial_y
        lw t0, 0(t0)
        sw t0, 0x24(t1)
        sw r0, 0x28(t1)
        _end:
        lw s1, 0x30(sp)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x40
    }
    scope main_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lw t1, ORIGINAL_OWNER(t0)
        lw t1, 0x84(t1)
        lw t2, 8(t1)
        lli t3, Character.id.BLITZ
        bne t2, t3, _remove // owner replaced/unloaded by Tag Team
        nop
        lw t2, 0x24(t1)
        sltiu t2, t2, Action.Idle
        bnez t2, _remove // death and respawn
        nop
        jal 0x80167FE8 // native lifetime countdown
        or a0, t0, r0
        bnez v0, _remove
        nop
        lw t0, 0x18(sp)
        lw a0, 0x84(t0)
        li t1, BlitzMovesData.ball_gravity
        lw a1, 0(t1)
        jal 0x80168088
        lw a2, 4(t1)
        // Centred geometry keeps the native attack/map sphere stable while
        // the football spins. Reflection updates lr for subsequent frames.
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lw t1, 0x18(t0)
        mtc1 t1, f4
        cvt.s.w f4, f4
        li t1, BlitzMovesData.ball_spin_step
        lwc1 f6, 0(t1)
        mul.s f4, f4, f6
        lw t0, 0x74(a0)
        lwc1 f6, 0x30(t0)
        add.s f6, f6, f4
        swc1 f6, 0x30(t0)
        b _end
        or v0, r0, r0
        _remove:
        jal hit_
        lw a0, 0x18(sp)
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope stage_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal 0x80167A58 // native swept weapon map check
        nop
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lhu t1, 0x82(t0)
        andi t1, t1, 0xC21 // floor, walls, ceiling finish the pass
        beqz t1, _continue
        nop
        jal hit_
        nop
        b _end
        nop
        _continue:
        or v0, r0, r0
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope hit_: {
        lw t0, 0x84(a0)
        lw t0, ORIGINAL_OWNER(t0)
        lw t0, 0x84(t0)
        lw t1, BlitzSpecial.ACTIVE_BALL(t0)
        bne t1, a0, _end // never clear a newer owner's football
        nop
        sw r0, BlitzSpecial.ACTIVE_BALL(t0)
        _end:
        jr ra
        lli v0, 1
    }
    scope reflect_: {
        addiu sp, sp, -0x30
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        lw t0, 0x74(a0)
        lw t1, 0x30(t0)
        sw t1, 0x1C(sp)
        lw t1, 0x34(t0)
        sw t1, 0x20(sp)
        lw t1, 0x38(t0)
        sw t1, 0x24(sp)
        jal 0x80168A14 // native owner/team/damage/velocity reflection
        nop
        lw a0, 0x18(sp)
        lw t0, 0x74(a0)
        lw t1, 0x1C(sp)
        sw t1, 0x30(t0)
        lw t1, 0x20(sp)
        sw t1, 0x34(t0)
        lw t1, 0x24(sp)
        sw t1, 0x38(t0)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x30
    }
}
