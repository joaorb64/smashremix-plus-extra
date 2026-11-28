// Physical native weapon. Attr/model are derived from the packed held spear
// at release including the actual default TopN size, not a borrowed effect.
scope CuSpecials {
    OS.align(16)
    spear_projectile:
    dw 0,1,Character.CUCHULAINN_file_6_ptr,0,0x1C000000
    dw spear_projectile_main_,0x80167C04,remove_,remove_,remove_,remove_,spear_reflect_,remove_,0,0,0
    scope fire_spear_: {
        lw t0, 0x84(a0)
        lw t1, 8(t0)
        lli t2, Character.id.CUCHULAINN
        bne t1, t2, _return
        nop
        lw t1, 0x24(t0)
        lli t2, SPEAR_GROUND
        beq t1, t2, _begin
        lli t2, SPEAR_AIR
        bne t1, t2, _return
        nop
        _begin:
        addiu sp, sp, -0x50
        sw ra, 0x30(sp)
        sw s1, 0x34(sp)
        sw a0, 0x38(sp)
        li t1, CuMovesData.spear_grip
        lw t2, 0(t1)
        sw t2, 0x20(sp)
        lw t2, 4(t1)
        sw t2, 0x24(sp)
        lw t2, 8(t1)
        sw t2, 0x28(sp)
        lw t0, 0x84(a0)
        lw a0, CuMovesData.HAND_STRUCT_OFFSET(t0)
        jal 0x800EDF24
        addiu a1, sp, 0x20 // unscaled hand-local grip; native world lookup scales once
        lw a0, 0x38(sp)
        lw s1, 0x84(a0)
        li a1, spear_projectile
        addiu a2, sp, 0x20
        jal 0x801655C8
        lui a3, 0x8000
        beqz v0, _end
        nop
        sw v0, 0x3C(sp)
        lw t0, 0x84(v0)
        lli t1, CuMovesData.LIFETIME
        sw t1, 0x268(t0)
        li t1, CuMovesData.spear_velocity
        lwc1 f4, 0(t1)
        lwc1 f6, 4(t1)
        lw t1, 0x18(t0)
        mtc1 t1, f8
        cvt.s.w f8, f8
        mul.s f4, f4, f8
        swc1 f4, 0x20(t0)
        swc1 f6, 0x24(t0)
        sw r0, 0x28(t0)
        // wpManager does NOT inherit actor scale. Geometry bakes default
        // size; these dimension ratios preserve actual grow/shrink scale.
        lw t1, 0x38(sp)
        lw t1, 0x74(t1)
        lw t2, 0x74(v0)
        li t3, CuMovesData.default_actor_scale
        lwc1 f8, 0(t3)
        lwc1 f4, 0x48(t1) // actor forward Z becomes weapon X
        div.s f4, f4, f8
        swc1 f4, 0x40(t2)
        lwc1 f4, 0x44(t1)
        div.s f4, f4, f8
        swc1 f4, 0x44(t2)
        lwc1 f4, 0x40(t1) // actor lateral X becomes weapon Z
        div.s f4, f4, f8
        swc1 f4, 0x48(t2)
        jal scale_spear_collision_
        or a0, v0, r0
        lw a0, 0x3C(sp)
        jal spear_facing_
        nop
        jal refresh_spear_positions_
        lw a0, 0x3C(sp)
        _end:
        lw s1, 0x34(sp)
        lw ra, 0x30(sp)
        jr ra
        addiu sp, sp, 0x50
        _return:
        jr ra
        nop
    }
    scope spear_projectile_main_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal 0x80167FE8 // real native finite-lifetime decrement
        lw a0, 0x84(a0)
        bnez v0, _end
        nop
        jal spear_facing_
        lw a0, 0x18(sp)
        or v0, r0, r0
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope spear_facing_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal 0x80167F68 // actual velocity -> lr, including reflected travel
        nop
        lw t0, 0x18(sp)
        lw t1, 0x84(t0)
        or t2, t1, r0
        lw t1, 0x18(t1)
        lw t0, 0x74(t0)
        // Native UpdateHitOffsets scalesX/Y and rotatesZ ONLY; rotateY is
        // visual. Write facing from constants, never repeatedly negate data.
        li t3, CuMovesData.spear_attack_offset
        mtc1 t1, f8
        cvt.s.w f8, f8
        lwc1 f4, 0(t3)
        mul.s f4, f4, f8
        swc1 f4, 0x110(t2)
        swc1 f4, 0x11C(t2)
        lw t4, 4(t3)
        sw t4, 0x114(t2)
        sw t4, 0x120(t2)
        lwc1 f4, 8(t3)
        lwc1 f6, 0x48(t0) // native offset helper does not scaleZ either
        mul.s f4, f4, f6
        mul.s f4, f4, f8
        swc1 f4, 0x118(t2)
        swc1 f4, 0x124(t2)
        sw r0, 0x30(t0)
        sw r0, 0x38(t0)
        sw r0, 0x34(t0)
        bgez t1, _end
        nop
        li t1, CuMovesData.half_turn
        lw t1, 0(t1)
        sw t1, 0x34(t0) // Y half-turn preserves held blade roll and vertical axis
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope spear_reflect_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        lw a0, 0x84(a0)
        lw a1, 8(a0) // current native WP owner_gobj; reflect collision sets ownership
        jal 0x801680EC // actual reflector-facing velocity rule, no old fighter cache
        lw a1, 0x84(a1)
        jal spear_facing_
        lw a0, 0x18(sp)
        jal refresh_spear_positions_
        lw a0, 0x18(sp)
        or v0, r0, r0 // no Fox glow or scale.x reset
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope scale_spear_collision_: {
        lw t0, 0x84(a0)
        lw t1, 0x74(a0)
        lwc1 f4, 0x40(t1)
        lwc1 f6, 0x44(t1)
        lwc1 f8, 0x48(t1)
        mov.s f10, f4
        c.lt.s f10, f6
        nop
        bc1f _z
        nop
        mov.s f10, f6
        _z:
        c.lt.s f10, f8
        nop
        bc1f _radius
        nop
        mov.s f10, f8
        _radius:
        li t2, CuMovesData.spear_attack_radius
        lwc1 f12, 0(t2)
        mul.s f12, f12, f10
        swc1 f12, 0x128(t0) // verified real WPAttackColl.size offset
        li t2, CuMovesData.spear_map_bounds
        lwc1 f10, 0(t2)
        mul.s f10, f10, f6
        swc1 f10, 0x64(t0)
        lwc1 f10, 4(t2)
        mul.s f10, f10, f6
        swc1 f10, 0x68(t0)
        lwc1 f10, 8(t2)
        mul.s f10, f10, f6
        swc1 f10, 0x6C(t0)
        lwc1 f10, 12(t2)
        mul.s f10, f10, f4
        jr ra
        swc1 f10, 0x70(t0)
    }
    scope refresh_spear_positions_: {
        lw t0, 0x84(a0)
        lli t1, 1
        sw t1, 0x100(t0) // New: avoid a phantom sweep from constructor's old facing
        j 0x80165F60 // execute actual native offsets/positions after scale/facing
        nop
    }
    scope remove_: {
        jr ra
        lli v0, 1
    }
}
