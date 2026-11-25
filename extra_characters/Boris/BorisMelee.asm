// Boris-owned compatibility for authored full-track melee. Native input and
// collision stay in place. No global fighter-ID aliases or missing-joint guards.
scope BorisMelee {
    // a0=player,a1=new status. Preserve the existing locomotion extension.
    scope on_action_changed_: {
        addiu   sp, sp, -0x20
        sw      ra, 0x14(sp)
        sw      a0, 0x18(sp)
        sw      a2, 0x10(sp) // native hook supplies the previous status
        jal     BorisLocomotion.on_action_changed_
        sw      a1, 0x1C(sp)
        lw      a0, 0x18(sp)
        lw      a2, 0x10(sp)
        jal     BorisLifecycle.on_action_changed_
        lw      a1, 0x1C(sp)
        lw      a0, 0x18(sp)
        lw      a1, 0x1C(sp)
        lli     t0, 0xBF
        bne     a1, t0, _dash
        nop
        li      t0, jab2_main_
        b       _end
        sw      t0, 0x09D4(a0)
        _dash:
        lli     t0, 0xC0
        bne     a1, t0, _ledge
        nop
        // The authored palm thrust has no native hidden translation track.
        li      t0, 0x800D8BB4
        b       _end
        sw      t0, 0x09E0(a0)
        _ledge:
        addiu   t0, a1, -0x5C
        sltiu   t0, t0, 4
        beqz    t0, _end
        nop
        li      t0, ledge_physics_
        sw      t0, 0x09E0(a0)
        // Establish the exact first native displacement before the first
        // physics update; ftMainPlayAnim no longer owns a hidden TransN.
        addiu   a2, a0, 0x019C
        or      a0, a1, r0
        or      a1, a2, r0
        jal     sample_ledge_
        mtc1    r0, f12
        _end:
        lw      ra, 0x14(sp)
        jr      ra
        addiu   sp, sp, 0x20
    }

    // Equivalent to Captain's branch in the native jab2 update, without
    // its hardcoded Captain/NCaptain ID gate. Native table-based jab3 entry
    // continues to use Boris's own resources and item-pickup precedence.
    scope jab2_main_: {
        lw      t0, 0x84(a0)
        lw      t1, 0x180(t0)
        beqz    t1, _end_anim
        nop
        lw      t1, 0xB18(t0)
        beqz    t1, _end_anim
        nop
        j       0x8014EBB4
        nop
        _end_anim:
        j       0x800D94C4
        nop
    }

    scope jab3_main_: {
        lw      t0, 0x84(a0)
        lw      t1, 0x180(t0)
        beqz    t1, _end_anim
        nop
        lw      t1, 0x18C(t0)
        // Native is_goto_attack100 is bit20 (native branch shifts by11).
        sll     t1, t1, 11
        bgez    t1, _end_anim
        nop
        j       0x8014F0F4
        nop
        _end_anim:
        j       0x800D94C4
        nop
    }

    // a0=action,a1=destination Vec3,f12=animation frame. Evaluate immutable
    // native TransN motion without changing the authored rig or model tree.
    scope sample_ledge_: {
        addiu   sp, sp, -0x28
        sw      ra, 0x14(sp)
        sw      a1, 0x18(sp)
        li      t0, BorisLedgeData.LEDGE_QUICK1_TRANSN
        lli     t1, BorisLedgeData.LEDGE_QUICK1_COUNT
        lli     t2, 0x5C
        beq     a0, t2, _select
        nop
        li      t0, BorisLedgeData.LEDGE_QUICK2_TRANSN
        lli     t1, BorisLedgeData.LEDGE_QUICK2_COUNT
        lli     t2, 0x5D
        beq     a0, t2, _select
        nop
        li      t0, BorisLedgeData.LEDGE_SLOW1_TRANSN
        lli     t1, BorisLedgeData.LEDGE_SLOW1_COUNT
        lli     t2, 0x5E
        beq     a0, t2, _select
        nop
        li      t0, BorisLedgeData.LEDGE_SLOW2_TRANSN
        lli     t1, BorisLedgeData.LEDGE_SLOW2_COUNT
        _select:
        mtc1    r0, f0
        c.lt.s  f12, f0
        nop
        bc1f    _segment
        nop
        mov.s   f12, f0
        _segment:
        lwc1    f0, 4(t0)
        c.lt.s  f12, f0
        nop
        bc1t    _evaluate
        nop
        addiu   t1, t1, -1
        beqz    t1, _clamp
        nop
        b       _segment
        addiu   t0, t0, 44
        _clamp:
        mov.s   f12, f0
        _evaluate:
        sw      t0, 0x1C(sp)
        swc1    f12, 0x20(sp)
        or      a0, t0, r0
        jal     sample_axis_
        addiu   a1, t0, 12
        lw      t0, 0x18(sp)
        sw      r0, 0(t0)
        swc1    f0, 4(t0)
        lw      a0, 0x1C(sp)
        lwc1    f12, 0x20(sp)
        jal     sample_axis_
        addiu   a1, a0, 28
        lw      t0, 0x18(sp)
        swc1    f0, 8(t0)
        lw      ra, 0x14(sp)
        jr      ra
        addiu   sp, sp, 0x28
    }

    // Native cubic operation order (gcPlayDObjAnimJoint), including stored
    // f32 reciprocal rounding. a0=segment,a1=value tuple,f12=absolute frame.
    scope sample_axis_: {
        lwc1    f2, 0(a0)
        lwc1    f4, 8(a0)
        sub.s   f12, f12, f2
        mul.s   f6, f4, f4
        mul.s   f8, f12, f12
        mul.s   f10, f4, f8
        mul.s   f14, f12, f8
        mul.s   f14, f14, f6
        lui     t1, 0x4000
        mtc1    t1, f16
        mul.s   f16, f16, f14
        mul.s   f16, f16, f4
        lui     t1, 0x4040
        mtc1    t1, f18
        mul.s   f18, f18, f8
        mul.s   f18, f18, f6
        sub.s   f2, f14, f10
        sub.s   f6, f16, f18
        lui     t1, 0x3F80
        mtc1    t1, f8
        add.s   f6, f6, f8
        lwc1    f0, 0(a1)
        mul.s   f0, f0, f6
        sub.s   f6, f18, f16
        lwc1    f8, 4(a1)
        mul.s   f8, f8, f6
        add.s   f0, f0, f8
        sub.s   f6, f2, f10
        add.s   f6, f6, f12
        lwc1    f8, 8(a1)
        mul.s   f8, f8, f6
        add.s   f0, f0, f8
        lwc1    f8, 12(a1)
        mul.s   f8, f8, f2
        jr      ra
        add.s   f0, f0, f8
    }

    // Native ledge physics uses TransN only as a displacement vector. Supply
    // that vector through a stack-local descriptor for the synchronous call,
    // then restore the exact joint pointer. Collision/moving-stage queries,
    // kinetics, facing and slope behavior remain native. Per-player anim_vel
    // holds the previous sample, preserving skipped/repeated-frame behavior.
    scope ledge_physics_: {
        addiu   sp, sp, -0x80
        sw      ra, 0x14(sp)
        sw      a0, 0x18(sp)
        lw      t0, 0x84(a0)
        sw      t0, 0x1C(sp)
        lw      t1, 0x8EC(t0)
        sw      t1, 0x20(sp)
        lwc1    f12, 0x78(a0)
        lw      a0, 0x24(t0)
        jal     sample_ledge_
        addiu   a1, sp, 0x5C
        lw      t0, 0x1C(sp)
        addiu   t1, sp, 0x40
        sw      t1, 0x8EC(t0)
        lw      t1, 0x24(t0)
        andi    t1, t1, 1
        lw      a0, 0x18(sp)
        bnez    t1, _phase2
        nop
        jal     0x80144B54
        nop
        b       _restore
        nop
        _phase2:
        jal     0x801452B4
        nop
        _restore:
        lw      t0, 0x1C(sp)
        lw      t1, 0x20(sp)
        sw      t1, 0x8EC(t0)
        lw      t1, 0x5C(sp)
        sw      t1, 0x19C(t0)
        lw      t1, 0x60(sp)
        sw      t1, 0x1A0(t0)
        lw      t1, 0x64(sp)
        sw      t1, 0x1A4(t0)
        lw      ra, 0x14(sp)
        jr      ra
        addiu   sp, sp, 0x80
    }
}
