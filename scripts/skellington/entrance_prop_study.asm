// UNINSTALLED buffer/lifecycle feasibility only. No hook, File slot or draw is
// installed. Caller supplies a VERIFIED resident prop base/size and a private
// 0x1028-byte actor buffer, and resets it on every native entry initialization.
// a0=GObj, a1=resident base (0 when absent), a2=bytes, a3=private buffer.
// v0=private DL or0; v1=saved entry-facing (+/-1) or0. No fighter field writes.
// Uses caller-saved t0..t9,f0..f4; a synchronous display wrapper must save those
// live registers/FPU values and restore display state after actual submission.
scope SkellingtonHillStudy {
    scope begin_: {
        sw r0, 0(a0)
        sw r0, 4(a0)
        sw r0, 8(a0)
        sw r0, 0xC(a0)
        sw r0, 0x10(a0)
        sw r0, 0x14(a0)
        sw r0, 0x18(a0)
        jr ra
        sw r0, 0x1C(a0)
    }
    scope update_: {
        or v0, r0, r0
        or v1, r0, r0
        beqz a0, _hide
        nop
        lw t0, 0x84(a0)
        beqz t0, _hide
        nop
        lw t1, 4(t0)
        bne t1, a0, _hide
        nop
        lw t1, 8(t0)
        lli t2, STUDY_KIND
        bne t1, t2, _hide
        nop
        lw t1, 0x24(t0)
        addiu t1, t1, -0xE0
        sltiu t1, t1, 2
        beqz t1, _hide
        nop
        beqz a1, _hide
        nop
        li t1, PROP_BYTES
        bne a2, t1, _hide
        nop
        lw t1, 0(a1)
        li t2, 0x48494C4C
        bne t1, t2, _hide
        nop
        lw t1, 4(a1)
        lli t2, 1
        bne t1, t2, _hide
        nop
        lw t1, 8(a1)
        addiu t2, a1, PROP_DL
        bne t1, t2, _hide
        nop
        lw t1, 0xC(a1)
        addiu t2, a1, PROP_MOTION
        bne t1, t2, _hide
        nop
        lw t1, 0xB1C(t0)
        addiu t2, t1, 1
        beqz t2, _facing_ok
        nop
        lli t2, 1
        bne t1, t2, _hide
        nop
        _facing_ok:
        lwc1 f0, 0x78(a0)
        c.eq.s f0, f0
        nop
        bc1f _hide
        nop
        mtc1 r0, f2
        c.lt.s f0, f2
        nop
        bc1t _hide
        nop
        lui t2, 0x4258 //54.0f
        mtc1 t2, f4
        c.lt.s f0, f4
        nop
        bc1f _hide
        nop
        lw t2, 0(a3)
        bne t2, t0, _new
        nop
        lw t2, 4(a3)
        bne t2, a0, _new
        nop
        c.eq.s f0, f2
        nop
        bc1f _positive
        nop
        lw t2, 0x1C(a3)
        bnez t2, _hide
        nop
        b _ready
        nop
        _new:
        sw r0, 0x1C(a3)
        _positive:
        c.lt.s f2, f0
        nop
        bc1f _ready
        nop
        lli t2, 1
        sw t2, 0x1C(a3)
        _ready:
        sw t0, 0(a3)
        sw a0, 4(a3)
        sw a1, 8(a3)
        sw t1, 0x10(a3)
        trunc.w.s f2, f0
        mfc1 t2, f2
        sw t2, 0xC(a3)
        lli t3, 1
        sw t3, 0x18(a3)
        // Copy actual immutable Vtx/DL; no changed byte touches fighter model.
        addiu t3, a1, 64
        addiu t4, a3, 0x20
        addiu t5, t3, PRIVATE_PAYLOAD
        _copy:
        lw t6, 0(t3)
        sw t6, 0(t4)
        addiu t3, t3, 4
        bne t3, t5, _copy
        addiu t4, t4, 4
        // Rewrite every cloned gsSPVertex pointer to this actor's Vtx pool.
        addiu t3, a3, PRIVATE_DL
        addiu t4, t3, DL_BYTES
        _relocate:
        lbu t5, 0(t3)
        lli t6, 1
        bne t5, t6, _next_command
        nop
        lw t5, 4(t3)
        subu t5, t5, a1
        addiu t5, t5, -64
        addiu t6, a3, 0x20
        addu t5, t5, t6
        sw t5, 4(t3)
        _next_command:
        addiu t3, t3, 8
        bne t3, t4, _relocate
        nop
        // Actual per-tick table -> x/y/z signed halfwords; color/UV unchanged.
        lli t3, MOTION_STRIDE
        multu t2, t3
        mflo t2
        lw t3, 0xC(a1)
        addu t3, t3, t2
        addiu t4, a3, 0x20
        lli t5, VERTICES
        _positions:
        lhu t6, 0(t3)
        sh t6, 0(t4)
        lhu t6, 2(t3)
        sh t6, 2(t4)
        lhu t6, 4(t3)
        sh t6, 4(t4)
        addiu t3, t3, 6
        addiu t4, t4, 16
        addiu t5, t5, -1
        bnez t5, _positions
        nop
        addiu v0, a3, PRIVATE_DL
        sw v0, 0x14(a3)
        jr ra
        lw v1, 0x10(a3)
        _hide:
        sw r0, 0x14(a3)
        jr ra
        sw r0, 0x18(a3)
    }
}
