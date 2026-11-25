// Full-track attacks retain native input/collision. Only Captain's ID-gated
// jab continuation and hidden-translation dash physics need local overrides.
scope SkellingtonMelee {
    scope on_action_changed_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal SkellingtonLocomotion.on_action_changed_
        sw a1, 0x1C(sp)
        lw a0, 0x18(sp)
        lw a1, 0x1C(sp)
        lli t0, 0xBF
        bne a1, t0, _dash
        nop
        li t0, jab2_main_
        b _end
        sw t0, 0x09D4(a0)
        _dash:
        lli t0, 0xC0
        bne a1, t0, _end
        nop
        li t0, 0x800D8BB4
        sw t0, 0x09E0(a0)
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope jab2_main_: {
        lw t0, 0x84(a0)
        lw t1, 0x180(t0)
        beqz t1, _end_anim
        nop
        lw t1, 0xB18(t0)
        beqz t1, _end_anim
        nop
        j 0x8014EBB4
        nop
        _end_anim:
        j 0x800D94C4
        nop
    }
}
