// One physical head per original owner. Native weapon ownership/team,
// reflection, swept collision and destruction remain authoritative.
scope SkellingtonHead {
    constant ORIGINAL_OWNER(0x02A0) // unused generic WP status-vars word
    OS.align(16)
    projectile:
    dw 0, 1, Character.SKELLINGTON_file_4_ptr
    dw SkellingtonModelData.HEAD_PROJECTILE_ATTRIBUTES, 0x1C000000
    dw main_, stage_, hit_, hit_, hit_, hit_
    dw reflect_, 0, 0, 0, 0

    scope fire_: {
        addiu sp, sp, -0x40
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        sw s1, 0x30(sp)
        lw t0, 0x84(a0)
        lw t1, SkellingtonSpecial.ACTIVE_HEAD(t0)
        bnez t1, _end
        nop
        li t1, SkellingtonMovesData.head_grip
        lw t2, 0(t1)
        sw t2, 0x20(sp)
        lw t2, 4(t1)
        sw t2, 0x24(sp)
        lw t2, 8(t1)
        sw t2, 0x28(sp)
        lw a0, SkellingtonModelData.HAND_STRUCT_OFFSET(t0)
        jal 0x800EDF24
        addiu a1, sp, 0x20
        // The generated projectile DL recentres the shared skull geometry.
        // Spawn its origin/attack/map centre at the held-head world centre.
        sw r0, 0x28(sp) // native gameplay depth
        lw a0, 0x18(sp)
        lw s1, 0x84(a0) // Remix constructor's saved-caller fighter ABI
        li a1, projectile
        addiu a2, sp, 0x20
        jal 0x801655C8
        lui a3, 0x8000
        beqz v0, _end // local weapon-pool exhaustion, no shared guard
        nop
        lw t0, 0x18(sp)
        lw t1, 0x84(t0)
        sw v0, SkellingtonSpecial.ACTIVE_HEAD(t1)
        lw t1, 0x84(v0)
        sw t0, ORIGINAL_OWNER(t1)
        li t0, hit_
        sw t0, 0x298(t1) // native constructor explicitly initializes proc_dead=NULL
        lli t0, SkellingtonMovesData.HEAD_LIFETIME
        sw t0, 0x268(t1)
        lw t0, 0x18(t1)
        mtc1 t0, f4
        cvt.s.w f4, f4
        li t0, SkellingtonMovesData.head_speed
        lwc1 f6, 0(t0)
        mul.s f4, f4, f6
        swc1 f4, 0x20(t1)
        li t0, SkellingtonMovesData.head_initial_y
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
        lli t3, Character.id.SKELLINGTON
        bne t2, t3, _remove // Tag Team/owner replacement
        nop
        lw t2, 0x24(t1)
        sltiu t2, t2, Action.Idle
        bnez t2, _remove // death/respawn cannot leave a borrowed model live
        nop
        jal 0x80167FE8
        or a0, t0, r0
        bnez v0, _remove
        nop
        // Native fireball gravity. Its terminal value caps the whole velocity
        // vector; 150 leaves the ordinary 90-forward descent and hops alone.
        lw t0, 0x18(sp)
        lw a0, 0x84(t0)
        li t1, SkellingtonMovesData.head_gravity
        lw a1, 0(t1)
        jal 0x80168088
        lw a2, 4(t1)
        // A centred graphics wrapper keeps the native sphere and map bounds
        // stationary while the skull rolls. At its top, negative Z rotation
        // moves +X: subtract 30 degrees * lr for a forward roll in either facing.
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lw t1, 0x18(t0)
        mtc1 t1, f4
        cvt.s.w f4, f4
        li t1, SkellingtonMovesData.head_roll_step
        lwc1 f6, 0(t1)
        mul.s f4, f4, f6
        lw t0, 0x74(a0)
        lwc1 f6, 0x38(t0)
        sub.s f6, f6, f4
        swc1 f6, 0x38(t0)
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
        // Native fireball map sweep resolves the skull's spherical map bounds.
        // Rebound only from floors; walls and ceilings finish the projectile.
        jal 0x80167A58
        nop
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lhu t1, 0x82(t0)
        andi t1, t1, 0x421 // left wall, right wall, ceiling
        bnez t1, _remove
        nop
        lli a1, 0x800 // floor contact only
        lui a2, 0x3F80 // preserve forward speed on a flat floor
        jal 0x80167C38
        or a3, r0, r0
        beqz v0, _continue
        nop
        // A fast fall should still make a low fireball-style hop. The native
        // rebound normal handles slopes and rejects an already separating hit.
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lwc1 f4, 0x24(t0)
        li t1, SkellingtonMovesData.head_bounce_y
        lwc1 f6, 0(t1)
        c.le.s f4, f6
        nop
        bc1t _continue
        nop
        swc1 f6, 0x24(t0)
        _continue:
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
    scope hit_: {
        lw t0, 0x84(a0)
        lw t0, ORIGINAL_OWNER(t0)
        lw t0, 0x84(t0)
        lw t1, SkellingtonSpecial.ACTIVE_HEAD(t0)
        bne t1, a0, _end // never clear a newer owner's projectile
        nop
        sw r0, SkellingtonSpecial.ACTIVE_HEAD(t0)
        _end:
        jr ra
        lli v0, 1
    }
    // Native reflection owns velocity/owner/team/damage and changes lr.
    // Preserve the current spin pose without a visual snap; main_ uses the new
    // lr to reverse subsequent forward roll. Centred geometry keeps map/attack
    // collision aligned at every angle.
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
        jal 0x80168A14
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
