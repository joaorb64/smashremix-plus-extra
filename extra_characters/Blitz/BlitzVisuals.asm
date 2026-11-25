// A held football is drawn only between Action markers. Restore every native
// display pointer synchronously; interruptions cannot leave an attached prop.
scope BlitzVisuals {
    constant NATIVE_DISPLAY(0x800F293C)
    scope display_: {
        addiu sp, sp, -0x28
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lw t1, BlitzModelData.HAND_STRUCT_OFFSET(t0)
        sw t1, 0x1C(sp)
        lw t2, 0x50(t1)
        sw t2, 0x20(sp)
        lw t2, 0x24(t0)
        addiu t2, t2, -BlitzSpecial.NSP_GROUND
        sltiu t2, t2, 2
        beqz t2, _draw
        nop
        lli t2, BlitzMovesData.NSP_BALL_SHOW
        mtc1 t2, f6
        cvt.s.w f6, f6
        lwc1 f4, 0x78(a0)
        c.lt.s f4, f6
        nop
        bc1t _draw
        nop
        lli t2, BlitzMovesData.NSP_BALL_RELEASE
        mtc1 t2, f6
        cvt.s.w f6, f6
        c.lt.s f4, f6
        nop
        bc1f _draw
        nop
        li t2, Character.BLITZ_file_4_ptr
        lw t2, 0(t2)
        li t3, BlitzModelData.HELD_FOOTBALL_DISPLAY
        addu t2, t2, t3
        sw t2, 0x50(t1)
        _draw:
        jal NATIVE_DISPLAY
        lw a0, 0x18(sp)
        lw t1, 0x1C(sp)
        lw t2, 0x20(sp)
        sw t2, 0x50(t1)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x28
    }
}
