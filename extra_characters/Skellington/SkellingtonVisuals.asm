// Synchronous display substitutions only: every native pointer is restored
// immediately after drawing. No headless/scary state survives an interruption.
scope SkellingtonVisuals {
    constant NATIVE_DISPLAY(0x800F293C)
    scope display_: {
        addiu sp, sp, -0x38
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lw t1, SkellingtonModelData.HEAD_STRUCT_OFFSET(t0)
        lw t2, SkellingtonModelData.HAND_STRUCT_OFFSET(t0)
        sw t1, 0x1C(sp)
        sw t2, 0x20(sp)
        lw t3, 0x50(t1)
        lw t4, 0x50(t2)
        sw t3, 0x24(sp)
        sw t4, 0x28(sp)
        lw t3, 0x24(t0)
        addiu t4, t3, -SkellingtonSpecial.NSP_GROUND
        sltiu t4, t4, 2
        bnez t4, _toss
        nop
        lli t4, Action.Taunt
        beq t3, t4, _taunt
        nop
        addiu t4, t3, -SkellingtonSpecial.DSP_GROUND
        sltiu t4, t4, 2
        beqz t4, _draw
        nop
        lli t4, SkellingtonMovesData.DSP_SCARE_ON
        mtc1 t4, f6
        cvt.s.w f6, f6
        lwc1 f4, 0x78(a0)
        c.lt.s f4, f6
        nop
        bc1t _draw
        nop
        lli t4, SkellingtonMovesData.DSP_SCARE_OFF
        mtc1 t4, f6
        cvt.s.w f6, f6
        c.lt.s f4, f6
        nop
        bc1f _draw
        nop
        li t4, Character.SKELLINGTON_file_4_ptr
        lw t4, 0(t4)
        li t5, SkellingtonModelData.SCARE_HEAD_DISPLAY
        addu t4, t4, t5
        b _draw
        sw t4, 0x50(t1)
        _toss:
        lli t4, SkellingtonMovesData.NSP_HEAD_TAKE
        lli t5, SkellingtonMovesData.NSP_HEAD_RETURN
        b _head_window
        lli t6, SkellingtonMovesData.NSP_HEAD_RELEASE
        _taunt:
        // This is presentation only. The taunt never runs Head.fire_ or the
        // neutral-special callback; RELEASE=RETURN is a valid hand-back event.
        lli t4, SkellingtonMovesData.TAUNT_HEAD_TAKE
        lli t5, SkellingtonMovesData.TAUNT_HEAD_RETURN
        lli t6, SkellingtonMovesData.TAUNT_HEAD_RELEASE
        _head_window:
        mtc1 t4, f6
        cvt.s.w f6, f6
        lwc1 f4, 0x78(a0)
        c.lt.s f4, f6
        nop
        bc1t _draw
        nop
        mtc1 t5, f6
        cvt.s.w f6, f6
        c.lt.s f4, f6
        nop
        bc1f _draw
        nop
        li t4, Character.SKELLINGTON_file_4_ptr
        lw t4, 0(t4)
        li t5, SkellingtonModelData.EMPTY_DISPLAY
        addu t5, t4, t5
        sw t5, 0x50(t1)
        mtc1 t6, f6
        cvt.s.w f6, f6
        c.lt.s f4, f6
        nop
        bc1f _draw
        nop
        li t5, SkellingtonModelData.HELD_HEAD_DISPLAY
        addu t4, t4, t5
        sw t4, 0x50(t2)
        _draw:
        jal NATIVE_DISPLAY
        lw a0, 0x18(sp)
        lw t1, 0x1C(sp)
        lw t2, 0x20(sp)
        lw t3, 0x24(sp)
        lw t4, 0x28(sp)
        sw t3, 0x50(t1)
        sw t4, 0x50(t2)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x38
    }
}
