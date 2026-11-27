// PREINSTALL DRAFT. One synchronous ROOT4 binding; no original package includes
// this file. Actual native draw/context tests must qualify it before install.
scope SkellingtonEntry {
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
}
