// Boris's locomotion presentation and compatibility with native turn physics.
// Native callbacks retain input, facing flips and ground contact. The running
// turn's hidden TransN displacement is evaluated without adding a rig joint,
// scaled by Boris's run speed so pivots follow his own movement tuning.
scope BorisLocomotion {
    constant TURN_PREVIOUS_Z(0x017C) // unused motion flag0 in native TurnRun

    if BorisLocomotionData.RUN_STEP_LEFT < 0 || BorisLocomotionData.RUN_STEP_RIGHT <= BorisLocomotionData.RUN_STEP_LEFT || BorisLocomotionData.RUN_DURATION <= BorisLocomotionData.RUN_STEP_RIGHT {
        error "Boris run foot contacts must be ordered within its animation loop"
    }

    align(4)
    run_moveset:
    Moveset.SLOPE_CONTOUR(3)
    run_cycle:
    if BorisLocomotionData.RUN_STEP_LEFT > 0 {
        Moveset.WAIT(BorisLocomotionData.RUN_STEP_LEFT)
    }
    Moveset.SFX(0x006A)
    // Match the native running dust effect and its ground-relative offset.
    Moveset.CREATE_GFX(0, 0x0B, 0, 0, 60, 0, 0, 0)
    Moveset.WAIT(BorisLocomotionData.RUN_STEP_RIGHT - BorisLocomotionData.RUN_STEP_LEFT)
    Moveset.SFX(0x006A)
    Moveset.CREATE_GFX(0, 0x0B, 0, 0, 60, 0, 0, 0)
    // Native pause-script event waits for the animation's actual loop reset.
    // It follows exported duration even when a later edit retimes the cycle.
    dw 0x94000000
    Moveset.GO_TO(run_cycle)

    // Existing per-character post-status hook: a0=player, a1=new action.
    // Native SetStatus installs the original callbacks before this runs and
    // restores them on every subsequent action. No shared status is patched.
    scope on_action_changed_: {
        lli     t0, Action.TurnRun
        bne     a1, t0, _return
        nop
        sw      r0, TURN_PREVIOUS_Z(a0)
        li      t0, turn_run_physics_
        sw      t0, 0x09E0(a0)
        _return:
        jr      ra
        nop
    }

    // Native Captain TurnRun (resource 0x5F1) TransN track, decoded exactly:
    // Z targets 0,272,330.75,0 at frames 0,7,21,28; endpoint derivatives
    // 0,394/32,-3/32,0. X/Y stay zero. Records are start,end,1/length,
    // value_base,value_target,rate_base,rate_target. These are gameplay
    // displacement values, independent of the authored visible pivot pose.
    align(4)
    turn_run_curve:
    float32 0.0, 7.0, 0.14285714285714285, 0.0, 272.0, 0.0, 12.3125
    float32 7.0, 21.0, 0.07142857142857143, 272.0, 330.75, 12.3125, -0.09375
    float32 21.0, 28.0, 0.14285714285714285, 330.75, 0.0, -0.09375, 0.0

    // f12=animation frame, f0=native TransN Z. Uses the native cubic operation
    // order from gcPlayDObjAnimJoint, including f32 reciprocals/rounding.
    // Callee-saved integer and floating registers remain untouched.
    scope turn_run_position_: {
        mtc1    r0, f0
        c.le.s  f12, f0
        nop
        bc1t    _return
        nop
        lui     t0, 0x41E0               // 28
        mtc1    t0, f2
        c.le.s  f2, f12
        nop
        bc1t    _return
        nop
        li      t0, turn_run_curve
        lwc1    f2, 0x0004(t0)
        c.lt.s  f12, f2
        nop
        bc1t    _segment
        nop
        addiu   t0, t0, 0x001C
        lwc1    f2, 0x0004(t0)
        c.lt.s  f12, f2
        nop
        bc1t    _segment
        nop
        addiu   t0, t0, 0x001C
        _segment:
        lwc1    f2, 0x0000(t0)
        lwc1    f4, 0x0008(t0)
        sub.s   f12, f12, f2             // local segment time
        mul.s   f6, f4, f4               // reciprocal squared
        mul.s   f8, f12, f12             // time squared
        mul.s   f10, f4, f8
        mul.s   f14, f12, f8
        mul.s   f14, f14, f6
        lui     t1, 0x4000               // 2
        mtc1    t1, f16
        mul.s   f16, f16, f14
        mul.s   f16, f16, f4
        lui     t1, 0x4040               // 3
        mtc1    t1, f18
        mul.s   f18, f18, f8
        mul.s   f18, f18, f6
        sub.s   f2, f14, f10
        sub.s   f6, f16, f18
        lui     t1, 0x3F80               // 1
        mtc1    t1, f8
        add.s   f6, f6, f8
        lwc1    f0, 0x000C(t0)
        mul.s   f0, f0, f6
        sub.s   f6, f18, f16
        lwc1    f8, 0x0010(t0)
        mul.s   f8, f8, f6
        add.s   f0, f0, f8
        sub.s   f6, f2, f10
        add.s   f6, f6, f12
        lwc1    f8, 0x0014(t0)
        mul.s   f8, f8, f6
        add.s   f0, f0, f8
        lwc1    f8, 0x0018(t0)
        mul.s   f8, f8, f2
        add.s   f0, f0, f8
        _return:
        jr      ra
        nop
    }

    // Reproduce ftPhysicsApplyGroundVelTransN without dereferencing the absent
    // hidden joint, then scale travel by configured run_speed / Falcon's 75.
    // The per-action previous sample handles repeated/skipped or
    // fractional animation frames; native TurnRun uses neither this flag nor
    // any private state outside flag1/flag2. Initialization belongs to the
    // action-change hook, so re-entry and interruption cannot retain a sample.
    scope turn_run_physics_: {
        addiu   sp, sp, -0x0020
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        jal     turn_run_position_
        lwc1    f12, 0x0078(a0)
        lw      a0, 0x0018(sp)
        lw      t0, 0x0084(a0)
        lw      t1, 0x0074(a0)
        lwc1    f2, TURN_PREVIOUS_Z(t0)
        swc1    f0, TURN_PREVIOUS_Z(t0)
        sub.s   f0, f0, f2
        lwc1    f2, 0x0048(t1)           // native TopN scale.z
        mul.s   f0, f0, f2
        lw      t3, 0x09C8(t0)           // fighter attributes
        lwc1    f2, 0x0030(t3)           // configured run speed
        lui     t3, 0x4296               // Falcon baseline: 75.0
        mtc1    t3, f4
        div.s   f2, f2, f4
        mul.s   f0, f0, f2
        lw      t2, 0x0044(t0)           // current gameplay facing
        mtc1    t2, f4
        cvt.s.w f4, f4
        lwc1    f2, 0x0034(t1)           // TopN retains entry-facing yaw
        mul.s   f4, f4, f2
        mtc1    r0, f6
        c.lt.s  f4, f6
        nop
        bc1f    _store
        nop
        neg.s   f0, f0
        _store:
        swc1    f0, 0x0060(t0)
        sw      r0, 0x0068(t0)           // native TransN X is always zero
        jal     0x800D87D0               // native ground-to-air transfer
        nop
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0020
    }
}
