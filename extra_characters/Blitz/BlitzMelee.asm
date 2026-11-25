// Full-track attacks retain native input/collision. Only Captain's ID-gated
// jab continuation and hidden-translation dash/throw physics need overrides.
scope BlitzMelee {
    scope on_action_changed_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal BlitzLocomotion.on_action_changed_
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
        bne a1, t0, _throw
        nop
        li t0, dash_physics_
        b _end
        sw t0, 0x09E0(a0)
        _throw:
        addiu t0, a1, -Action.ThrowF
        sltiu t0, t0, 2
        beqz t0, _end
        nop
        // Shared actions below0xDC cannot use Character.edit_action. Native
        // SetStatus has just restored this player's callbacks; override only
        // these authored throws, whose 0x1 tracks exclude hidden TransN.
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
    // The visible shoulder charge has no hidden TransN. During its marker
    // window it drives a facing-relative grounded velocity, then friction
    // removes that travel during the authored recovery.
    scope dash_physics_: {
        lwc1 f4, 0x78(a0)
        lli t0, BlitzMovesData.DASH_ATTACK_HIT_1_ON
        mtc1 t0, f6
        cvt.s.w f6, f6
        c.lt.s f4, f6
        nop
        bc1t _ordinary
        nop
        lli t0, BlitzMovesData.DASH_ATTACK_HIT_1_OFF
        mtc1 t0, f6
        cvt.s.w f6, f6
        c.lt.s f4, f6
        nop
        bc1f _ordinary
        nop
        lw t0, 0x84(a0)
        li t1, BlitzMovesData.dash_charge_speed
        lw t1, 0(t1)
        sw t1, 0x60(t0)
        j 0x800D87D0
        nop
        _ordinary:
        j 0x800D8BB4
        nop
    }
}
