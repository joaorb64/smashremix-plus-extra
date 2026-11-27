// PREINSTALL DRAFT. One synchronous ROOT4 binding; no original package includes
// this file. Actual native draw/context tests must qualify it before install.
scope SkellingtonEntry {
    constant OWN_KIND(Character.id.SKELLINGTON)
    constant RESOURCE_BYTES(251216)
    constant INVERSE_OFFSET(320)
    constant POSE_STRIDE(4112)
    constant POSE0_DL(3328)
    constant GEOMETRY_RESTORE_MASK(131072)

    OS.align(16)
    cache:; fill 4*0x20

    // a0=GObj,a1=verified resident HIL2,a2=actual bytes,a3=32-byte caller context.
    // Context: GObj,FP,ROOT4,oldDL,newDL,patched,reason,cachePointer.
    scope prepare_: {
        sw r0, 0x14(a3)
        sw r0, 0x18(a3)
        or v0, r0, r0
        beqz a0, _return
        nop
        lw t0, 0x84(a0)
        beqz t0, _return
        nop
        lw t5, 4(t0)
        bne t5, a0, _return
        nop
        lw t5, 8(t0)
        lli t6, OWN_KIND
        bne t5, t6, _return
        nop
        lw t5, 0x24(t0)
        addiu t5, t5, -0xE0
        sltiu t5, t5, 2
        beqz t5, _return
        nop
        lbu t5, 0xD(t0)
        sltiu t6, t5, 4
        beqz t6, _return
        nop
        sll t5, t5, 5
        li t1, cache
        addu t1, t1, t5
        sw t1, 0x1C(a3)
        lw t5, 0(t1)
        bne t5, t0, _new_owner
        nop
        lw t5, 4(t1)
        beq t5, a0, _clock
        nop
        _new_owner:
        sw t0, 0(t1)
        sw a0, 4(t1)
        sw r0, 8(t1)
        _clock:
        lwc1 f0, 0x78(a0)
        c.eq.s f0, f0
        nop
        bc1f _return
        nop
        mtc1 r0, f2
        c.lt.s f0, f2
        nop
        bc1t _return
        nop
        lui t5, 0x4258 //54.0
        mtc1 t5, f4
        c.lt.s f0, f4
        nop
        bc1f _return
        nop
        c.eq.s f0, f2
        nop
        bc1f _positive
        nop
        lw t5, 8(t1)
        bnez t5, _return
        nop
        b _select
        nop
        _positive:
        lli t5, 1
        sw t5, 8(t1)
        _select:
        // Measured nearest pose; actor interpolation is never modified.
        lui t5, 0x3F00
        mtc1 t5, f2
        add.s f4, f0, f2
        trunc.w.s f4, f4
        mfc1 t3, f4
        beqz a1, _return
        nop
        li t5, RESOURCE_BYTES
        bne a2, t5, _return
        nop
        lw t5, 0(a1)
        li t6, 0x48494C32
        bne t5, t6, _return
        nop
        lw t5, 4(a1)
        lli t6, 2
        bne t5, t6, _return
        nop
        lw t5, 40(a1)
        bne t5, a2, _return
        nop
        lw t5, 8(a1)
        addiu t6, a1, 64
        bne t5, t6, _return
        nop
        lw t5, 12(a1)
        addiu t6, a1, INVERSE_OFFSET
        bne t5, t6, _return
        nop
        lw t2, 0x8F8(t0)
        beqz t2, _return
        nop
        lw t5, 4(t2)
        bne t5, a0, _return
        nop
        lw t5, 0x50(t2)
        bnez t5, _busy
        nop
        // This qualified ROOT4 is immutable translation-only. Its actual
        // packed444.75 offset, not unquantized bind444.7287, is in the resource.
        lw t5, 0x1C(t2)
        lw t6, 48(a1)
        bne t5, t6, _return
        nop
        lw t5, 0x20(t2)
        lw t6, 52(a1)
        bne t5, t6, _return
        nop
        lw t5, 0x24(t2)
        lw t6, 56(a1)
        bne t5, t6, _return
        nop
        lw t5, 0x30(t2)
        lw t6, 0x34(t2)
        or t5, t5, t6
        lw t6, 0x38(t2)
        or t5, t5, t6
        sll t5, t5, 1
        bnez t5, _return
        nop
        lui t6, 0x3F80
        lw t5, 0x40(t2)
        bne t5, t6, _return
        nop
        lw t5, 0x44(t2)
        bne t5, t6, _return
        nop
        lw t5, 0x48(t2)
        bne t5, t6, _return
        nop
        sll t5, t3, 2
        lw t6, 8(a1)
        addu t6, t6, t5
        lw t4, 0(t6)
        lli t5, POSE_STRIDE
        multu t3, t5
        mflo t5
        addiu t5, t5, POSE0_DL
        addu t5, t5, a1
        bne t4, t5, _return
        nop
        // Real per-task graphics arena, not the persistent/general malloc.
        li t5, 0x800465D8
        lw t6, 12(t5)
        lw t7, 4(t5)
        sltu t8, t6, t7
        bnez t8, _heap_fail
        nop
        addiu t6, t6, 15
        sltu t8, t6, t7
        bnez t8, _heap_fail
        nop
        li t7, -16
        and t6, t6, t7
        addiu t7, t6, 64
        sltu t8, t7, t6
        bnez t8, _heap_fail
        nop
        lw t9, 8(t5)
        sltu t8, t9, t7
        bnez t8, _heap_fail
        nop
        sw t7, 12(t5)
        li t7, 0xDA380000 //modelview MUL+PUSH, as existing head centering
        sw t7, 0(t6)
        lw t7, 12(a1)
        sw t7, 4(t6)
        li t7, 0xDE000000
        sw t7, 8(t6)
        sw t4, 12(t6)
        li t7, 0xD8380002
        sw t7, 16(t6)
        lli t7, 0x40
        sw t7, 20(t6)
        lui t7, 0xE700
        sw t7, 24(t6)
        sw r0, 28(t6)
        li t7, 0xD9FFFFFF
        sw t7, 32(t6)
        li t7, GEOMETRY_RESTORE_MASK //qualified actual native Master bits
        sw t7, 36(t6)
        lui t7, 0xDF00
        sw t7, 40(t6)
        sw r0, 44(t6)
        sw a0, 0(a3)
        sw t0, 4(a3)
        sw t2, 8(a3)
        sw r0, 12(a3)
        sw t6, 16(a3)
        lli v0, 1
        sw v0, 20(a3)
        jr ra
        sw t6, 0x50(t2)
        _busy:
        lli t5, 1
        jr ra
        sw t5, 24(a3)
        _heap_fail:
        lli t5, 2
        sw t5, 24(a3)
        _return:
        jr ra
        nop
    }

    scope restore_: {
        lw t0, 20(a1)
        beqz t0, _return
        nop
        sw r0, 20(a1)
        lw t0, 0(a1)
        bne t0, a0, _return
        nop
        lw t0, 0x84(a0)
        lw t1, 4(a1)
        bne t0, t1, _return
        nop
        lw t1, 4(t0)
        bne t1, a0, _return
        nop
        lw t1, 8(t0)
        lli t2, OWN_KIND
        bne t1, t2, _return
        nop
        lw t1, 0x8F8(t0)
        lw t2, 8(a1)
        bne t1, t2, _return
        nop
        lw t0, 0x50(t1)
        lw t2, 16(a1)
        bne t0, t2, _return
        nop
        lw t0, 12(a1)
        sw t0, 0x50(t1)
        _return:
        jr ra
        nop
    }

    scope initial_script_: {
        lw t0, 4(v1)
        lw t1, 8(v1)
        lli t2, OWN_KIND
        bne t1, t2, _original
        nop
        lw t1, 0x84(t0)
        bne t1, v1, _original
        nop
        lw t1, 0x2C(t0)
        li t2, SkellingtonVisuals.NATIVE_DISPLAY
        beq t1, t2, _install
        nop
        li t2, SkellingtonVisuals.display_
        bne t1, t2, _original
        nop
        _install:
        li t1, display_
        sw t1, 0x2C(t0)
        _original:
        j SkellingtonSpecial.initial_script_
        nop
    }

    // entry_script points into the native initializer, not a callable routine.
    // Preserve its exact original stack, a/v/s registers and FPU before rejoin.
    scope entry_begin_: {
        addiu sp, sp, -0x30
        sw t0, 0x0(sp)
        sw t1, 0x4(sp)
        sw t2, 0x8(sp)
        sw t3, 0xc(sp)
        sw t4, 0x10(sp)
        sw t5, 0x14(sp)
        sw t6, 0x18(sp)
        sw t7, 0x1c(sp)
        lw t0, 8(s0)
        lli t1, OWN_KIND
        bne t0, t1, _return
        nop
        lw t0, 4(s0)
        bne t0, s1, _return
        nop
        lw t0, 0x84(s1)
        bne t0, s0, _return
        nop
        lbu t0, 0xD(s0)
        sltiu t1, t0, 4
        beqz t1, _return
        nop
        sll t0, t0, 5
        li t1, cache
        addu t1, t1, t0
        sw s0, 0(t1)
        sw s1, 4(t1)
        sw r0, 8(t1)
        _return:
        lw t0, 0x0(sp)
        lw t1, 0x4(sp)
        lw t2, 0x8(sp)
        lw t3, 0xc(sp)
        lw t4, 0x10(sp)
        lw t5, 0x14(sp)
        lw t6, 0x18(sp)
        lw t7, 0x1c(sp)
        addiu sp, sp, 0x30
        j 0x8013DD68
        nop
    }

    scope display_: {
        addiu sp, sp, -0x130
        sw ra, 0x14(sp)
        sw a0, 0x120(sp)
        sw r0, 0x114(sp)
        sw v0, 0x20(sp)
        sw v1, 0x24(sp)
        sw a0, 0x28(sp)
        sw a1, 0x2c(sp)
        sw a2, 0x30(sp)
        sw a3, 0x34(sp)
        sw t0, 0x38(sp)
        sw t1, 0x3c(sp)
        sw t2, 0x40(sp)
        sw t3, 0x44(sp)
        sw t4, 0x48(sp)
        sw t5, 0x4c(sp)
        sw t6, 0x50(sp)
        sw t7, 0x54(sp)
        sw t8, 0x58(sp)
        sw t9, 0x5c(sp)
        swc1 f0, 0x60(sp)
        swc1 f1, 0x64(sp)
        swc1 f2, 0x68(sp)
        swc1 f3, 0x6c(sp)
        swc1 f4, 0x70(sp)
        swc1 f5, 0x74(sp)
        swc1 f6, 0x78(sp)
        swc1 f7, 0x7c(sp)
        swc1 f8, 0x80(sp)
        swc1 f9, 0x84(sp)
        swc1 f10, 0x88(sp)
        swc1 f11, 0x8c(sp)
        swc1 f12, 0x90(sp)
        swc1 f13, 0x94(sp)
        swc1 f14, 0x98(sp)
        swc1 f15, 0x9c(sp)
        swc1 f16, 0xa0(sp)
        swc1 f17, 0xa4(sp)
        swc1 f18, 0xa8(sp)
        swc1 f19, 0xac(sp)
        swc1 f20, 0xb0(sp)
        swc1 f21, 0xb4(sp)
        swc1 f22, 0xb8(sp)
        swc1 f23, 0xbc(sp)
        swc1 f24, 0xc0(sp)
        swc1 f25, 0xc4(sp)
        swc1 f26, 0xc8(sp)
        swc1 f27, 0xcc(sp)
        swc1 f28, 0xd0(sp)
        swc1 f29, 0xd4(sp)
        swc1 f30, 0xd8(sp)
        swc1 f31, 0xdc(sp)
        mfhi t8
        sw t8, 0xE0(sp)
        mflo t8
        sw t8, 0xE4(sp)
        cfc1 t8, f31
        sw t8, 0xE8(sp)
        beqz a0, _no_actor
        nop
        lw t0, 0x84(a0)
        beqz t0, _no_actor
        nop
        lw t1, 8(t0)
        lli t2, OWN_KIND
        bne t1, t2, _native_only
        nop
        lw t1, 4(t0)
        bne t1, a0, _native_only
        nop
        li a1, Character.SKELLINGTON_file_6_ptr
        lw a1, 0(a1)
        li a2, RESOURCE_BYTES
        jal prepare_
        addiu a3, sp, 0x100
        lw t8, 0xE0(sp)
        mthi t8
        lw t8, 0xE4(sp)
        mtlo t8
        lw t8, 0xE8(sp)
        ctc1 t8, f31
        lwc1 f0, 0x60(sp)
        lwc1 f1, 0x64(sp)
        lwc1 f2, 0x68(sp)
        lwc1 f3, 0x6c(sp)
        lwc1 f4, 0x70(sp)
        lwc1 f5, 0x74(sp)
        lwc1 f6, 0x78(sp)
        lwc1 f7, 0x7c(sp)
        lwc1 f8, 0x80(sp)
        lwc1 f9, 0x84(sp)
        lwc1 f10, 0x88(sp)
        lwc1 f11, 0x8c(sp)
        lwc1 f12, 0x90(sp)
        lwc1 f13, 0x94(sp)
        lwc1 f14, 0x98(sp)
        lwc1 f15, 0x9c(sp)
        lwc1 f16, 0xa0(sp)
        lwc1 f17, 0xa4(sp)
        lwc1 f18, 0xa8(sp)
        lwc1 f19, 0xac(sp)
        lwc1 f20, 0xb0(sp)
        lwc1 f21, 0xb4(sp)
        lwc1 f22, 0xb8(sp)
        lwc1 f23, 0xbc(sp)
        lwc1 f24, 0xc0(sp)
        lwc1 f25, 0xc4(sp)
        lwc1 f26, 0xc8(sp)
        lwc1 f27, 0xcc(sp)
        lwc1 f28, 0xd0(sp)
        lwc1 f29, 0xd4(sp)
        lwc1 f30, 0xd8(sp)
        lwc1 f31, 0xdc(sp)
        lw v0, 0x20(sp)
        lw v1, 0x24(sp)
        lw a0, 0x28(sp)
        lw a1, 0x2c(sp)
        lw a2, 0x30(sp)
        lw a3, 0x34(sp)
        lw t0, 0x38(sp)
        lw t1, 0x3c(sp)
        lw t2, 0x40(sp)
        lw t3, 0x44(sp)
        lw t4, 0x48(sp)
        lw t5, 0x4c(sp)
        lw t6, 0x50(sp)
        lw t7, 0x54(sp)
        lw t8, 0x58(sp)
        lw t9, 0x5c(sp)
        jal SkellingtonVisuals.display_
        nop
        b _cleanup
        nop
        _native_only:
        lw t8, 0xE0(sp)
        mthi t8
        lw t8, 0xE4(sp)
        mtlo t8
        lw t8, 0xE8(sp)
        ctc1 t8, f31
        lwc1 f0, 0x60(sp)
        lwc1 f1, 0x64(sp)
        lwc1 f2, 0x68(sp)
        lwc1 f3, 0x6c(sp)
        lwc1 f4, 0x70(sp)
        lwc1 f5, 0x74(sp)
        lwc1 f6, 0x78(sp)
        lwc1 f7, 0x7c(sp)
        lwc1 f8, 0x80(sp)
        lwc1 f9, 0x84(sp)
        lwc1 f10, 0x88(sp)
        lwc1 f11, 0x8c(sp)
        lwc1 f12, 0x90(sp)
        lwc1 f13, 0x94(sp)
        lwc1 f14, 0x98(sp)
        lwc1 f15, 0x9c(sp)
        lwc1 f16, 0xa0(sp)
        lwc1 f17, 0xa4(sp)
        lwc1 f18, 0xa8(sp)
        lwc1 f19, 0xac(sp)
        lwc1 f20, 0xb0(sp)
        lwc1 f21, 0xb4(sp)
        lwc1 f22, 0xb8(sp)
        lwc1 f23, 0xbc(sp)
        lwc1 f24, 0xc0(sp)
        lwc1 f25, 0xc4(sp)
        lwc1 f26, 0xc8(sp)
        lwc1 f27, 0xcc(sp)
        lwc1 f28, 0xd0(sp)
        lwc1 f29, 0xd4(sp)
        lwc1 f30, 0xd8(sp)
        lwc1 f31, 0xdc(sp)
        lw v0, 0x20(sp)
        lw v1, 0x24(sp)
        lw a0, 0x28(sp)
        lw a1, 0x2c(sp)
        lw a2, 0x30(sp)
        lw a3, 0x34(sp)
        lw t0, 0x38(sp)
        lw t1, 0x3c(sp)
        lw t2, 0x40(sp)
        lw t3, 0x44(sp)
        lw t4, 0x48(sp)
        lw t5, 0x4c(sp)
        lw t6, 0x50(sp)
        lw t7, 0x54(sp)
        lw t8, 0x58(sp)
        lw t9, 0x5c(sp)
        jal SkellingtonVisuals.NATIVE_DISPLAY
        nop
        _cleanup:
        sw v0, 0x20(sp)
        sw v1, 0x24(sp)
        sw a0, 0x28(sp)
        sw a1, 0x2c(sp)
        sw a2, 0x30(sp)
        sw a3, 0x34(sp)
        sw t0, 0x38(sp)
        sw t1, 0x3c(sp)
        sw t2, 0x40(sp)
        sw t3, 0x44(sp)
        sw t4, 0x48(sp)
        sw t5, 0x4c(sp)
        sw t6, 0x50(sp)
        sw t7, 0x54(sp)
        sw t8, 0x58(sp)
        sw t9, 0x5c(sp)
        swc1 f0, 0x60(sp)
        swc1 f1, 0x64(sp)
        swc1 f2, 0x68(sp)
        swc1 f3, 0x6c(sp)
        swc1 f4, 0x70(sp)
        swc1 f5, 0x74(sp)
        swc1 f6, 0x78(sp)
        swc1 f7, 0x7c(sp)
        swc1 f8, 0x80(sp)
        swc1 f9, 0x84(sp)
        swc1 f10, 0x88(sp)
        swc1 f11, 0x8c(sp)
        swc1 f12, 0x90(sp)
        swc1 f13, 0x94(sp)
        swc1 f14, 0x98(sp)
        swc1 f15, 0x9c(sp)
        swc1 f16, 0xa0(sp)
        swc1 f17, 0xa4(sp)
        swc1 f18, 0xa8(sp)
        swc1 f19, 0xac(sp)
        swc1 f20, 0xb0(sp)
        swc1 f21, 0xb4(sp)
        swc1 f22, 0xb8(sp)
        swc1 f23, 0xbc(sp)
        swc1 f24, 0xc0(sp)
        swc1 f25, 0xc4(sp)
        swc1 f26, 0xc8(sp)
        swc1 f27, 0xcc(sp)
        swc1 f28, 0xd0(sp)
        swc1 f29, 0xd4(sp)
        swc1 f30, 0xd8(sp)
        swc1 f31, 0xdc(sp)
        mfhi t8
        sw t8, 0xE0(sp)
        mflo t8
        sw t8, 0xE4(sp)
        cfc1 t8, f31
        sw t8, 0xE8(sp)
        lw a0, 0x120(sp)
        jal restore_
        addiu a1, sp, 0x100
        _no_actor:
        lw t8, 0xE0(sp)
        mthi t8
        lw t8, 0xE4(sp)
        mtlo t8
        lw t8, 0xE8(sp)
        ctc1 t8, f31
        lwc1 f0, 0x60(sp)
        lwc1 f1, 0x64(sp)
        lwc1 f2, 0x68(sp)
        lwc1 f3, 0x6c(sp)
        lwc1 f4, 0x70(sp)
        lwc1 f5, 0x74(sp)
        lwc1 f6, 0x78(sp)
        lwc1 f7, 0x7c(sp)
        lwc1 f8, 0x80(sp)
        lwc1 f9, 0x84(sp)
        lwc1 f10, 0x88(sp)
        lwc1 f11, 0x8c(sp)
        lwc1 f12, 0x90(sp)
        lwc1 f13, 0x94(sp)
        lwc1 f14, 0x98(sp)
        lwc1 f15, 0x9c(sp)
        lwc1 f16, 0xa0(sp)
        lwc1 f17, 0xa4(sp)
        lwc1 f18, 0xa8(sp)
        lwc1 f19, 0xac(sp)
        lwc1 f20, 0xb0(sp)
        lwc1 f21, 0xb4(sp)
        lwc1 f22, 0xb8(sp)
        lwc1 f23, 0xbc(sp)
        lwc1 f24, 0xc0(sp)
        lwc1 f25, 0xc4(sp)
        lwc1 f26, 0xc8(sp)
        lwc1 f27, 0xcc(sp)
        lwc1 f28, 0xd0(sp)
        lwc1 f29, 0xd4(sp)
        lwc1 f30, 0xd8(sp)
        lwc1 f31, 0xdc(sp)
        lw v0, 0x20(sp)
        lw v1, 0x24(sp)
        lw a0, 0x28(sp)
        lw a1, 0x2c(sp)
        lw a2, 0x30(sp)
        lw a3, 0x34(sp)
        lw t0, 0x38(sp)
        lw t1, 0x3c(sp)
        lw t2, 0x40(sp)
        lw t3, 0x44(sp)
        lw t4, 0x48(sp)
        lw t5, 0x4c(sp)
        lw t6, 0x50(sp)
        lw t7, 0x54(sp)
        lw t8, 0x58(sp)
        lw t9, 0x5c(sp)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x130
    }
}
