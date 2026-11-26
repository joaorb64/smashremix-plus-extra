scope CuSpecials {
    constant LAST_PROBE_OFFSET((CuMovesData.PROBE_COUNT - 1) * 4)
    // Actual current model footprint plus one frame of native world speed.
    // Native wall-segment / project-floor queries write only stack outputs.
    // Rider's normal native map callback remains authoritative. No ECB edit.
    scope terrain_clear_: {
        addiu sp, sp, -0x80
        sw ra, 0x70(sp)
        sw a0, 0x74(sp)
        sw a1, 0x78(sp)
        lw t0, 0x84(a0)
        lhu t1, 0xCE(t0)
        andi t1, t1, 0x21
        bnez t1, _blocked
        nop
        sw r0, 0x6C(sp)
        _floor_loop:
        lw t1, 0x6C(sp)
        sll t1, t1, 2
        li t2, CuMovesData.probe_distances
        addu t2, t2, t1
        lwc1 f4, 0(t2)
        lw t0, 0x74(sp)
        lw t1, 0x84(t0)
        lw t0, 0x74(t0)
        lwc1 f6, 0x48(t0)
        mul.s f4, f4, f6
        lwc1 f6, 0x78(sp)
        add.s f4, f4, f6
        lw t1, 0x44(t1)
        mtc1 t1, f6
        cvt.s.w f6, f6
        mul.s f4, f4, f6
        lwc1 f6, 0x1C(t0)
        add.s f4, f4, f6
        swc1 f4, 0x20(sp)
        li t1, CuMovesData.probe_floor_origin
        lwc1 f4, 0(t1)
        lwc1 f6, 0x44(t0)
        mul.s f4, f4, f6
        lwc1 f6, 0x20(t0)
        add.s f4, f4, f6
        swc1 f4, 0x24(sp)
        lw t1, 0x24(t0)
        sw t1, 0x28(sp)
        addiu a0, sp, 0x20
        or a1, r0, r0
        addiu a2, sp, 0x38
        or a3, r0, r0
        jal 0x800F9348 // native all-floor projection, supports adjacent/moving lines
        sw r0, 0x10(sp)
        beqz v0, _blocked
        nop
        lw t0, 0x74(sp)
        lw t0, 0x74(t0)
        li t1, CuMovesData.probe_floor_limit
        lwc1 f4, 0(t1)
        lwc1 f6, 0x44(t0)
        mul.s f6, f4, f6
        lwc1 f4, 0x38(sp)
        abs.s f4, f4
        c.le.s f4, f6
        nop
        bc1f _blocked // at most40native units step up/down at scale1
        nop
        lw t1, 0x6C(sp)
        addiu t1, t1, 1
        sw t1, 0x6C(sp)
        sltiu t1, t1, CuMovesData.PROBE_COUNT
        bnez t1, _floor_loop
        nop
        sw r0, 0x6C(sp)
        _wall_loop:
        lw t0, 0x74(sp)
        lw t1, 0x84(t0)
        lw t0, 0x74(t0)
        lw t1, 0x44(t1)
        mtc1 t1, f8
        cvt.s.w f8, f8
        li t1, CuMovesData.probe_distances
        lwc1 f4, 0(t1) // actual rear extreme, not only the rider's collision diamond
        lwc1 f6, 0x48(t0)
        mul.s f4, f4, f6
        mul.s f4, f4, f8
        lwc1 f6, 0x1C(t0)
        add.s f4, f4, f6
        swc1 f4, 0x20(sp)
        li t1, CuMovesData.probe_distances
        lwc1 f4, LAST_PROBE_OFFSET(t1)
        lwc1 f6, 0x48(t0)
        mul.s f4, f4, f6
        lwc1 f6, 0x78(sp)
        add.s f4, f4, f6
        mul.s f4, f4, f8
        lwc1 f6, 0x1C(t0)
        add.s f4, f4, f6
        swc1 f4, 0x2C(sp)
        lw t1, 0x6C(sp)
        sll t1, t1, 2
        li t2, CuMovesData.probe_heights
        addu t2, t2, t1
        lwc1 f4, 0(t2)
        lwc1 f6, 0x44(t0)
        mul.s f4, f4, f6
        lwc1 f6, 0x20(t0)
        add.s f4, f4, f6
        swc1 f4, 0x24(sp)
        swc1 f4, 0x30(sp)
        lw t1, 0x24(t0)
        sw t1, 0x28(sp)
        sw t1, 0x34(sp)
        addiu a0, sp, 0x20
        addiu a1, sp, 0x2C
        or a2, r0, r0
        or a3, r0, r0
        sw r0, 0x10(sp)
        jal 0x800F7F00 // actual LWall segment query; all optional outputs null
        sw r0, 0x14(sp)
        bnez v0, _blocked
        nop
        addiu a0, sp, 0x20
        addiu a1, sp, 0x2C
        or a2, r0, r0
        or a3, r0, r0
        sw r0, 0x10(sp)
        jal 0x800F6B58 // actual RWall query, so either facing is covered
        sw r0, 0x14(sp)
        bnez v0, _blocked
        nop
        lw t1, 0x6C(sp)
        addiu t1, t1, 1
        sw t1, 0x6C(sp)
        sltiu t1, t1, CuMovesData.PROBE_HEIGHT_COUNT
        bnez t1, _wall_loop
        nop
        b _end
        lli v0, 1
        _blocked:
        or v0, r0, r0
        _end:
        lw ra, 0x70(sp)
        jr ra
        addiu sp, sp, 0x80
    }

    OS.align(4)
    vehicle_displays:
    dw CuMovesData.VEHICLE_DISPLAY_0,CuMovesData.VEHICLE_DISPLAY_1,CuMovesData.VEHICLE_DISPLAY_2
    scope display_: {
        addiu sp, sp, -0x40
        sw ra, 0x20(sp)
        sw a0, 0x24(sp)
        lw t0, 0x84(a0)
        lw t1, 8(t0)
        lli t2, Character.id.CUCHULAINN
        bne t1, t2, _native_only // reused TagTeam GObj must not read Cu's joint contract
        nop
        lw t1, CuMovesData.ROOT_STRUCT_OFFSET(t0)
        lw t2, CuMovesData.HAND_STRUCT_OFFSET(t0)
        beqz t1, _native_only
        nop
        beqz t2, _native_only
        nop
        sw t1, 0x28(sp)
        sw t2, 0x2C(sp)
        lw t3, 0x50(t1)
        sw t3, 0x30(sp)
        lw t3, 0x50(t2)
        sw t3, 0x34(sp)
        li t3, Character.CUCHULAINN_file_4_ptr
        lw t3, 0(t3)
        beqz t3, _draw
        nop
        sw t3, 0x38(sp)
        lw t4, 0x24(t0)
        lli t5, SWORD_GROUND
        beq t4, t5, _sword
        lli t5, SWORD_AIR
        beq t4, t5, _sword
        lli t5, SPEAR_GROUND
        beq t4, t5, _spear
        lli t5, SPEAR_AIR
        bne t4, t5, _vehicle
        nop
        _spear:
        lli t5, CuMovesData.SPEAR_RELEASE
        mtc1 t5, f6
        cvt.s.w f6, f6
        lwc1 f4, 0x78(a0)
        c.le.s f6, f4
        nop
        bc1f _draw
        nop
        li t5, CuMovesData.HAND_EMPTY_DISPLAY
        b _hand
        nop
        _sword:
        li t5, CuMovesData.HAND_SWORD_DISPLAY
        _hand:
        addu t5, t5, t3
        sw t5, 0x50(t2)
        b _draw
        nop
        _vehicle:
        // Charge-only longer lance is present during the gather as well as
        // the mounted window. Baseline spear geometry stays untouched.
        lli t5, MOUNT_START
        beq t4, t5, _lance
        lli t5, Action.CUCHULAINN_MOUNT_RUN
        beq t4, t5, _lance
        lli t5, Action.CUCHULAINN_MOUNT_END
        bne t4, t5, _vehicle_visibility
        nop
        lwc1 f4, 0x78(a0)
        lli t5, CuMovesData.MOUNT_HIDE
        mtc1 t5, f6
        cvt.s.w f6, f6
        c.lt.s f4, f6
        nop
        bc1f _vehicle_visibility
        nop
        _lance:
        li t5, CuMovesData.HAND_LANCE_DISPLAY
        addu t5, t5, t3
        sw t5, 0x50(t2)
        _vehicle_visibility:
        lw t5, HURT_ACTIVE(t0)
        beqz t5, _draw // never show an unvalidated startup footprint
        nop
        lli t5, MOUNT_START
        beq t4, t5, _start
        lli t5, Action.CUCHULAINN_MOUNT_RUN
        beq t4, t5, _visible
        lli t5, Action.CUCHULAINN_MOUNT_END
        bne t4, t5, _draw
        nop
        lwc1 f4, 0x78(a0)
        lli t5, CuMovesData.MOUNT_HIDE
        mtc1 t5, f6
        cvt.s.w f6, f6
        c.lt.s f4, f6
        nop
        bc1f _draw
        nop
        b _visible
        nop
        _start:
        lwc1 f4, 0x78(a0)
        lli t5, CuMovesData.MOUNT_SHOW
        mtc1 t5, f6
        cvt.s.w f6, f6
        c.le.s f6, f4
        nop
        bc1f _draw
        nop
        _visible:
        lwc1 f4, 0x78(a0)
        mtc1 r0, f6
        c.lt.s f4, f6
        nop
        bc1t _draw
        nop
        trunc.w.s f4, f4
        mfc1 t4, f4
        srl t4, t4, 2 // retimed actual Run phases every4 ticks; cycle12
        _phase:
        sltiu t5, t4, 3
        bnez t5, _phase_ready
        nop
        b _phase
        addiu t4, t4, -3
        _phase_ready:
        sll t4, t4, 2
        li t5, vehicle_displays
        addu t5, t5, t4
        lw t5, 0(t5)
        addu t5, t5, t3
        sw t5, 0x50(t1)
        _draw:
        jal NATIVE_DISPLAY
        lw a0, 0x24(sp)
        lw t1, 0x28(sp)
        lw t2, 0x30(sp)
        sw t2, 0x50(t1)
        lw t1, 0x2C(sp)
        lw t2, 0x34(sp)
        sw t2, 0x50(t1)
        b _end
        nop
        _native_only:
        jal NATIVE_DISPLAY
        lw a0, 0x24(sp)
        _end:
        lw ra, 0x20(sp)
        jr ra
        addiu sp, sp, 0x40
    }
}
