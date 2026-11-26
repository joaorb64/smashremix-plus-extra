// Original Smash adaptations of MK4's named Teleport Punch / Flame Breath.
// Finite collision-resolved velocity transport; never writes a destination.
scope ScorpionSpecial {
    constant DSP_GROUND(0xE6)
    constant DSP_AIR(0xE7)
    constant USP_GROUND(0xEB)
    constant USP_AIR(0xEE)
    constant LANDING_ACTION(0x3B)
    constant EVENT_CURSOR(0x17C)
    constant TURN_FLAG(0x180)
    constant STARTED(0x184)
    constant STATUS_CALLBACK(0xA0C)
    constant KINETICS(0x14C)
    constant FACING(0x44)
    constant VEL_X(0x48)
    constant VEL_Y(0x4C)
    constant MOVE_X(0xB18)
    constant MOVE_Y(0xB1C)
    constant HIDDEN_OWNED(0xB20)
    constant SAVED_HIDE(0xB24)
    constant SAVED_HURT(0xB28)
    constant BLOCKED(0xB2C)

    // a1 mask: 0=own actor, 1=Down, 2=Up, 3=either special.
    // v0 bool; t0 player when valid. Never touch foreign actor scratch.
    scope eligible_: {
        or v0, r0, r0
        beqz a0, _end
        nop
        lw t0, 0x84(a0)
        beqz t0, _end
        nop
        lw t1, 8(t0)
        lli t2, Character.id.SCORPION
        bne t1, t2, _end
        nop
        beqz a1, _yes
        nop
        lw t1, 0x24(t0)
        addiu t2, t1, -DSP_GROUND
        sltiu t2, t2, 2
        beqz t2, _up
        nop
        andi t2, a1, 1
        bnez t2, _yes
        nop
        _up:
        andi t2, a1, 2
        beqz t2, _end
        nop
        lli t2, USP_GROUND
        beq t1, t2, _yes
        nop
        lli t2, USP_AIR
        bne t1, t2, _end
        nop
        _yes:
        lli v0, 1
        _end:
        jr ra
        nop
    }
    scope initial_dsp_ground_: {
        j initial_
        lli a1, DSP_GROUND
    }
    scope initial_dsp_air_: {
        j initial_
        lli a1, DSP_AIR
    }
    scope initial_usp_ground_: {
        j initial_usp_
        lli a1, USP_GROUND
    }
    scope initial_usp_air_: {
        j initial_usp_
        lli a1, USP_AIR
    }
    scope initial_: {
        addiu sp, sp, -0x28
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        sw a1, 0x1C(sp)
        jal eligible_
        or a1, r0, r0
        beqz v0, _end
        nop
        lw a1, 0x1C(sp)
        or a2, r0, r0
        lui a3, 0x3F80
        jal 0x800E6F24
        sw r0, 0x10(sp)
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        sw r0, EVENT_CURSOR(t0)
        sw r0, TURN_FLAG(t0)
        sw r0, STARTED(t0)
        sw r0, MOVE_X(t0)
        sw r0, MOVE_Y(t0)
        sw r0, HIDDEN_OWNED(t0)
        sw r0, BLOCKED(t0)
        jal bump_epoch_
        nop
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        li t1, cleanup_
        sw t1, STATUS_CALLBACK(t0)
        _end:
        lw a0, 0x18(sp)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x28
    }
    scope initial_usp_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        jal initial_
        sw a0, 0x18(sp)
        jal eligible_
        lli a1, 2
        beqz v0, _end
        nop
        jal consume_jumps_
        nop
        _end:
        lw a0, 0x18(sp)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope consume_jumps_: {
        beqz a0, _end
        nop
        lw t0, 0x84(a0)
        beqz t0, _end
        nop
        lw t1, 8(t0)
        lli t2, Character.id.SCORPION
        bne t1, t2, _end
        nop
        lw t1, 0x9C8(t0)
        lw t1, 0x64(t1)
        sb t1, 0x148(t0)
        _end:
        jr ra
        nop
    }
    scope dsp_main_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        lli a1, 1
        beqz v0, _end
        nop
        lwc1 f4, 0x78(a0)
        mtc1 r0, f6
        c.lt.s f4, f6
        nop
        bc1t _complete
        nop
        c.eq.s f4, f6
        nop
        bc1f _positive
        nop
        lw t1, STARTED(t0)
        beqz t1, _end // initial frame zero is a valid pose
        nop
        b _complete // terminal zero after positive playback
        nop
        _positive:
        lli t1, 1
        sw t1, STARTED(t0)
        lli t1, ScorpionSpecialData.DSP_DURATION
        mtc1 t1, f6
        cvt.s.w f6, f6
        c.le.s f6, f4
        nop
        bc1f _emit
        nop
        _complete:
        jal 0x800DEE54
        lw a0, 0x18(sp)
        b _end
        nop
        _emit:
        jal emit_ready_
        lw a0, 0x18(sp)
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope usp_main_: {
        addiu sp, sp, -0x28
        sw ra, 0x20(sp)
        sw a0, 0x24(sp)
        jal eligible_
        lli a1, 2
        beqz v0, _end
        nop
        lwc1 f4, 0x78(a0)
        mtc1 r0, f6
        c.lt.s f4, f6
        nop
        bc1t _complete
        nop
        c.eq.s f4, f6
        nop
        bc1f _positive
        nop
        lw t1, STARTED(t0)
        beqz t1, _end
        nop
        b _complete
        nop
        _positive:
        lli t1, 1
        sw t1, STARTED(t0)
        lli t1, ScorpionSpecialData.USP_DURATION
        mtc1 t1, f6
        cvt.s.w f6, f6
        c.le.s f6, f4
        nop
        bc1t _complete
        nop
        lli t1, ScorpionSpecialData.USP_REAPPEAR
        mtc1 t1, f6
        cvt.s.w f6, f6
        c.le.s f6, f4
        nop
        bc1f _begin_check
        nop
        jal reappear_
        lw a0, 0x24(sp)
        b _end
        nop
        _begin_check:
        lw t1, EVENT_CURSOR(t0)
        bnez t1, _end
        nop
        lli t1, ScorpionSpecialData.USP_VANISH
        mtc1 t1, f6
        cvt.s.w f6, f6
        c.le.s f6, f4
        nop
        bc1f _end
        nop
        lli t1, 1
        sw t1, EVENT_CURSOR(t0) // claimed before dispatch
        jal launch_
        nop
        b _end
        nop
        _complete:
        lw a0, 0x24(sp)
        li t0, ScorpionSpecialData.fall_drift
        lw a1, 0(t0)
        or a2, r0, r0
        lli a3, 1
        lli t0, 1
        sw t0, 0x10(sp)
        li t0, ScorpionSpecialData.landing_speed
        lw t0, 0(t0)
        sw t0, 0x14(sp)
        jal 0x801438F0 // native helpless, special landing, no interrupt
        sw r0, 0x18(sp)
        jal consume_jumps_
        lw a0, 0x24(sp)
        _end:
        lw ra, 0x20(sp)
        jr ra
        addiu sp, sp, 0x28
    }
    scope launch_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        lli a1, 2
        beqz v0, _end
        nop
        lw t1, EVENT_CURSOR(t0)
        lli t2, 1
        bne t1, t2, _end
        nop
        lw t1, KINETICS(t0)
        bnez t1, _impulse
        nop
        jal 0x800DEEC8
        or a0, t0, r0
        _impulse:
        lw a0, 0x18(sp)
        jal consume_jumps_ // SetAir resets jumps to one; consume max AFTER it
        nop
        lw t0, 0x84(a0)
        lli t1, 2
        sw t1, EVENT_CURSOR(t0) // committed; private launch cannot fire twice
        sw r0, BLOCKED(t0)
        // Lock a finite world-space input direction. Dead zone defaults up;
        // horizontal aim turns the visible reappearance punch to that side.
        lb t1, 0x1C2(t0)
        lb t2, 0x1C3(t0)
        mult t1, t1
        mflo t3
        mult t2, t2
        mflo t4
        addu t3, t3, t4
        slti t4, t3, 121
        beqz t4, _aim
        nop
        lli t2, 1
        or t1, r0, r0
        lli t3, 1
        _aim:
        mtc1 t3, f8
        cvt.s.w f8, f8
        sqrt.s f8, f8
        li t3, ScorpionSpecialData.teleport_speed
        lwc1 f10, 0(t3)
        div.s f10, f10, f8
        mtc1 t1, f4
        mtc1 t2, f6
        cvt.s.w f4, f4
        cvt.s.w f6, f6
        mul.s f4, f4, f10
        mul.s f6, f6, f10
        swc1 f4, MOVE_X(t0)
        swc1 f6, MOVE_Y(t0)
        swc1 f4, VEL_X(t0)
        swc1 f6, VEL_Y(t0)
        slti t3, t1, 11
        beqz t3, _right
        nop
        slti t3, t1, -10
        beqz t3, _hide
        nop
        addiu t3, r0, -1
        b _turn
        nop
        _right:
        lli t3, 1
        _turn:
        sw t3, FACING(t0)
        _hide:
        lbu t1, 0x18D(t0)
        andi t2, t1, 1
        sw t2, SAVED_HIDE(t0)
        ori t1, t1, 1
        sb t1, 0x18D(t0)
        lbu t1, 0x5BB(t0)
        sw t1, SAVED_HURT(t0)
        lli t1, 3
        sb t1, 0x5BB(t0)
        lli t1, 1
        sw t1, HIDDEN_OWNED(t0)
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope physics_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        lli a1, 3
        beqz v0, _end
        nop
        // The ordinary map pass resolves this velocity against stage lines,
        // as in native Mewtwo transport. No TopN position/ECB writes occur.
        lw t1, 0x24(t0)
        lli t2, USP_GROUND
        beq t1, t2, _transport
        nop
        lli t2, USP_AIR
        bne t1, t2, _normal
        nop
        _transport:
        lw t1, HIDDEN_OWNED(t0)
        beqz t1, _normal
        nop
        lw t1, BLOCKED(t0)
        bnez t1, _stop
        nop
        lw t1, MOVE_X(t0)
        lw t2, MOVE_Y(t0)
        sw t1, VEL_X(t0)
        sw t2, VEL_Y(t0)
        b _end
        nop
        _stop:
        sw r0, VEL_X(t0)
        sw r0, VEL_Y(t0)
        b _end
        nop
        _normal:
        lw t1, KINETICS(t0)
        bnez t1, _air
        nop
        li t9, 0x800D8BB4
        b _dispatch
        nop
        _air:
        li t9, 0x800D90E0
        _dispatch:
        lw a0, 0x18(sp)
        lw ra, 0x14(sp)
        addiu sp, sp, 0x20
        jr t9
        nop
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope dsp_collision_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        lli a1, 1
        beqz v0, _end
        nop
        lw t1, KINETICS(t0)
        bnez t1, _air
        nop
        li a1, depart_
        li t9, 0x800DDDDC
        b _dispatch
        nop
        _air:
        li a1, dsp_land_
        li t9, 0x800DE6E4
        _dispatch:
        lw a0, 0x18(sp)
        lw ra, 0x14(sp)
        addiu sp, sp, 0x20
        jr t9
        nop
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope usp_collision_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        lli a1, 2
        beqz v0, _end
        nop
        lw t1, KINETICS(t0)
        bnez t1, _air
        nop
        li a1, depart_
        li t9, 0x800DDDDC
        b _dispatch
        nop
        _air:
        li a1, usp_land_
        li t9, 0x800DE80C
        _dispatch:
        lw a0, 0x18(sp)
        jalr ra, t9
        nop
        lw a0, 0x18(sp)
        jal eligible_
        lli a1, 2
        beqz v0, _end
        nop
        // Native MPCollData starts+0x78; mask_curr at+0x56 => FT+0xCE.
        // Stop further transport at wall/ceiling. Floor/ledge use native
        // status transitions above, which invoke owned cleanup immediately.
        lhu t1, 0xCE(t0)
        andi t1, t1, 0xC20
        beqz t1, _end
        nop
        lli t1, 1
        sw t1, BLOCKED(t0)
        sw r0, VEL_X(t0)
        sw r0, VEL_Y(t0)
        nop
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope depart_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        lli a1, 3
        beqz v0, _end
        nop
        jal 0x800DEEC8
        or a0, t0, r0
        lw a0, 0x18(sp)
        jal eligible_
        lli a1, 2
        beqz v0, _end
        nop
        jal consume_jumps_ // Up startup walked off: SetAir also resets jumps
        nop
        _end:
        lw a0, 0x18(sp)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope dsp_land_: {
        // Kinetics only: do not reset commands or single-hit victim records.
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        jal eligible_
        lli a1, 1
        beqz v0, _end
        nop
        jal 0x800DEE98
        or a0, t0, r0
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope usp_land_: {
        addiu sp, sp, -0x28
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        lli a1, 2
        beqz v0, _end
        nop
        jal 0x800DEE98
        or a0, t0, r0
        lw a0, 0x18(sp)
        lli a1, LANDING_ACTION
        or a2, r0, r0
        lui a3, 0x3F80
        jal 0x800E6F24
        sw r0, 0x10(sp)
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x28
    }
    scope cleanup_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        beqz a0, _end
        nop
        lw t0, 0x84(a0)
        beqz t0, _end
        nop
        lw t1, 8(t0)
        lli t2, Character.id.SCORPION
        bne t1, t2, _end
        nop
        // Native SetStatus has already written the NEW status ID, but calls
        // proc_status before clearing this pointer. A late old callback must
        // not reinterpret the new status union as our visibility ownership.
        lw t1, STATUS_CALLBACK(t0)
        li t2, cleanup_
        bne t1, t2, _end
        nop
        jal show_
        nop
        jal bump_epoch_
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        sw r0, EVENT_CURSOR(t0)
        sw r0, TURN_FLAG(t0)
        sw r0, STARTED(t0)
        _end:
        lw a0, 0x18(sp)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }

    // Restore only the invisibility bit owned by this move, preserving all
    // other fastfall/render flags. A new higher-priority hurt state survives.
    // a0 own live GObj, t0 own FTStruct; called only after identity validation.
    scope show_: {
        lw t1, HIDDEN_OWNED(t0)
        beqz t1, _end
        nop
        lbu t1, 0x18D(t0)
        andi t1, t1, 0xFFFE
        lw t2, SAVED_HIDE(t0)
        or t1, t1, t2
        sb t1, 0x18D(t0)
        lbu t1, 0x5BB(t0)
        lli t2, 3
        bne t1, t2, _clear
        nop
        lw t1, SAVED_HURT(t0)
        sb t1, 0x5BB(t0)
        _clear:
        sw r0, HIDDEN_OWNED(t0)
        _end:
        jr ra
        nop
    }
    scope reappear_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        jal eligible_
        lli a1, 2
        beqz v0, _end
        nop
        lw t1, EVENT_CURSOR(t0)
        lli t2, 3
        beq t1, t2, _end
        nop
        sw t2, EVENT_CURSOR(t0)
        jal show_
        nop
        sw r0, VEL_X(t0)
        sw r0, VEL_Y(t0)
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    // Never store or follow a weapon pointer from fighter cleanup. Increment
    // a per-port epoch; each real flame validates live owner+ID+action+epoch.
    scope bump_epoch_: {
        beqz a0, _end
        nop
        lw t0, 0x84(a0)
        beqz t0, _end
        nop
        lw t1, 8(t0)
        lli t2, Character.id.SCORPION
        bne t1, t2, _end
        nop
        lbu t1, 0xD(t0)
        sltiu t2, t1, 4
        beqz t2, _end
        sll t1, t1, 2
        li t2, ScorpionFlame.epochs
        addu t2, t2, t1
        lw t1, 0(t2)
        addiu t1, t1, 1
        bnez t1, _store
        nop
        lli t1, 1
        _store:
        sw t1, 0(t2)
        _end:
        jr ra
        nop
    }
    scope initial_script_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw v1, 0x18(sp)
        jal bump_epoch_
        lw a0, 4(v1)
        lw v1, 0x18(sp)
        lw ra, 0x14(sp)
        addiu sp, sp, 0x20
        // Preserve all existing spear/rope slot and native initialization.
        j ScorpionSpear.initial_script_
        nop
    }
    scope emit_ready_: {
        addiu sp, sp, -0x28
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        _next:
        jal eligible_
        lli a1, 1
        beqz v0, _end
        nop
        lw t1, EVENT_CURSOR(t0)
        sltiu t2, t1, 3
        beqz t2, _end
        nop
        sll t1, t1, 2
        li t2, ScorpionSpecialData.flame_emissions
        addu t2, t2, t1
        lwc1 f6, 0(t2)
        lwc1 f4, 0x78(a0)
        c.le.s f6, f4
        nop
        bc1f _end
        nop
        li t2, ScorpionSpecialData.flame_end
        lwc1 f6, 0(t2)
        c.le.s f6, f4
        nop
        bc1t _expired
        nop
        lw t1, EVENT_CURSOR(t0)
        addiu t1, t1, 1
        sw t1, EVENT_CURSOR(t0) // claim before allocation; failure never loops
        jal ScorpionFlame.emit_
        lw a0, 0x18(sp)
        lw a0, 0x18(sp)
        b _next
        nop
        _expired:
        lli t1, 3
        sw t1, EVENT_CURSOR(t0)
        _end:
        lw a0, 0x18(sp)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x28
    }
}
