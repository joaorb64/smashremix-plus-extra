// Owned finite charged spear and real native shield reflector. No armor/effects.
if (Reflect.extend_reflect_types.achilles_recoil_route & 3) != 0 {
    error "Missing/misaligned Achilles native reflector reaction addition"
}
scope AchillesSpecials {
    constant WIND_GROUND(0xE4)
    constant WIND_AIR(0xE5)
    constant SHIELD_GROUND(0xE6)
    constant SHIELD_AIR(0xE7)
    constant CHARGE(0x17C)
    constant RELEASE_REQUESTED(0x180)
    constant STARTED(0x184)
    constant LAST_TICK(0x188)
    constant STATUS_CALLBACK(0xA0C)

    scope spear_ground_: {
        lli a1,WIND_GROUND
        j phase_
        or a2,r0,r0
    }
    scope spear_air_: {
        lli a1,WIND_AIR
        j phase_
        or a2,r0,r0
    }
    scope shield_ground_: {
        lli a1,SHIELD_GROUND
        j phase_
        or a2,r0,r0
    }
    scope shield_air_: {
        lli a1,SHIELD_AIR
        j phase_
        or a2,r0,r0
    }
    // a2 says preserve charge across an owned phase change; native frameBegin0.
    scope phase_: {
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.ACHILLES
        beq t1,t2,_begin
        nop
        jr ra
        nop
        _begin:
        addiu sp,sp,-0x30
        sw ra,0x20(sp)
        sw a0,0x24(sp)
        sw r0,0x28(sp)
        beqz a2,_status
        nop
        lw t1,CHARGE(t0)
        sw t1,0x28(sp)
        _status:
        or a2,r0,r0
        lui a3,0x3F80
        jal 0x800E6F24
        sw r0,0x10(sp)
        lw t0,0x24(sp)
        lw t0,0x84(t0)
        lw t1,0x28(sp)
        sw t1,CHARGE(t0)
        sw r0,RELEASE_REQUESTED(t0)
        sw r0,STARTED(t0)
        addiu t1,r0,-1
        sw t1,LAST_TICK(t0)
        li t1,cleanup_
        sw t1,STATUS_CALLBACK(t0)
        lw ra,0x20(sp)
        jr ra
        addiu sp,sp,0x30
    }
    scope cleanup_: {
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.ACHILLES
        bne t1,t2,_end
        nop
        sw r0,CHARGE(t0)
        sw r0,RELEASE_REQUESTED(t0)
        sw r0,STARTED(t0)
        sw r0,LAST_TICK(t0)
        lw t1,0x850(t0)
        li t2,AchillesMovesData.shield_reflector
        bne t1,t2,_end // never clear an independently installed native descriptor
        nop
        sw r0,0x850(t0)
        lw t1,0x18C(t0)
        lui t2,0xFBFF
        ori t2,t2,0xFFFF
        and t1,t1,t2
        sw t1,0x18C(t0)
        _end:
        jr ra
        nop
    }
    scope ended_: {
        lw t0,0x84(a0)
        lwc1 f4,0x78(a0)
        mtc1 r0,f6
        c.le.s f4,f6
        nop
        bc1f _positive
        nop
        lw v0,STARTED(t0)
        bnez v0,_end
        nop
        c.lt.s f4,f6
        nop
        bc1f _end
        nop
        jr ra
        lli v0,1
        _positive:
        lli t1,1
        sw t1,STARTED(t0)
        mtc1 a1,f6
        cvt.s.w f6,f6
        c.le.s f6,f4
        nop
        bc1f _not
        nop
        jr ra
        lli v0,1
        _not:
        or v0,r0,r0
        _end:
        jr ra
        nop
    }
    scope wind_main_: {
        addiu sp,sp,-0x28
        sw ra,0x20(sp)
        sw a0,0x24(sp)
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.ACHILLES
        bne t1,t2,_end
        nop
        lw t1,0x24(t0)
        lli t2,WIND_GROUND
        beq t1,t2,_active
        lli t2,WIND_AIR
        bne t1,t2,_end
        nop
        _active:
        lhu t1,0x1BC(t0)
        lhu t2,0x1B6(t0) // actual remapped B-button mask, verified native Fox ABI
        and t1,t1,t2
        bnez t1,_duration
        nop
        lli t1,1
        sw t1,RELEASE_REQUESTED(t0)
        _duration:
        jal ended_
        lli a1,AchillesMovesData.WIND_DURATION
        beqz v0,_end
        nop
        lw a0,0x24(sp)
        lw t0,0x84(a0)
        lw t1,RELEASE_REQUESTED(t0)
        bnez t1,_release
        nop
        lw t1,0x14C(t0)
        lli a1,Action.ACHILLES_SPEAR_HOLD_GROUND
        beqz t1,_hold
        nop
        lli a1,Action.ACHILLES_SPEAR_HOLD_AIR
        _hold:
        jal phase_
        lli a2,1
        b _end
        nop
        _release:
        jal release_
        nop
        _end:
        lw ra,0x20(sp)
        jr ra
        addiu sp,sp,0x28
    }
    scope hold_main_: {
        addiu sp,sp,-0x28
        sw ra,0x20(sp)
        sw a0,0x24(sp)
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.ACHILLES
        bne t1,t2,_end
        nop
        lw t1,0x24(t0)
        lli t2,Action.ACHILLES_SPEAR_HOLD_GROUND
        beq t1,t2,_active
        lli t2,Action.ACHILLES_SPEAR_HOLD_AIR
        bne t1,t2,_end
        nop
        _active:
        lhu t1,0x1BC(t0)
        lhu t2,0x1B6(t0)
        and t1,t1,t2
        beqz t1,_release
        nop
        lw t1,0x1C(t0) // native action tick, independent of looping FigaTree clock
        lw t2,LAST_TICK(t0)
        beq t1,t2,_end // repeated callback cannot charge twice in one tick
        nop
        sw t1,LAST_TICK(t0)
        lw t1,CHARGE(t0)
        sltiu t2,t1,AchillesMovesData.MAX_CHARGE
        beqz t2,_release
        nop
        addiu t1,t1,1
        sw t1,CHARGE(t0)
        sltiu t2,t1,AchillesMovesData.MAX_CHARGE
        bnez t2,_end
        nop
        _release:
        jal release_
        lw a0,0x24(sp)
        _end:
        lw ra,0x20(sp)
        jr ra
        addiu sp,sp,0x28
    }
    OS.align(4)
    release_actions:
    dw Action.ACHILLES_SPEAR_LOW_GROUND,Action.ACHILLES_SPEAR_LOW_AIR
    dw Action.ACHILLES_SPEAR_MIDDLE_GROUND,Action.ACHILLES_SPEAR_MIDDLE_AIR
    dw Action.ACHILLES_SPEAR_FULL_GROUND,Action.ACHILLES_SPEAR_FULL_AIR
    scope release_: {
        lw t0,0x84(a0)
        lw t1,CHARGE(t0)
        or t2,r0,r0
        sltiu t3,t1,AchillesMovesData.CHARGE_MIDDLE
        bnez t3,_kinetics
        nop
        lli t2,1
        sltiu t3,t1,AchillesMovesData.CHARGE_FULL
        bnez t3,_kinetics
        nop
        lli t2,2
        _kinetics:
        lw t1,0x14C(t0)
        sltu t1,r0,t1
        sll t2,t2,1
        addu t2,t2,t1
        sll t2,t2,2
        li t1,release_actions
        addu t1,t1,t2
        lw a1,0(t1)
        j phase_
        lli a2,1
    }
    scope release_main_: {
        addiu sp,sp,-0x28
        sw ra,0x20(sp)
        sw a0,0x24(sp)
        jal active_release_
        nop
        beqz v0,_end
        nop
        jal ended_
        lli a1,AchillesMovesData.RELEASE_DURATION
        beqz v0,_end
        nop
        jal 0x800DEE54
        lw a0,0x24(sp)
        _end:
        lw ra,0x20(sp)
        jr ra
        addiu sp,sp,0x28
    }
    scope active_release_: {
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.ACHILLES
        bne t1,t2,_not
        nop
        lw t1,0x24(t0)
        lli t2,Action.ACHILLES_SPEAR_LOW_GROUND
        beq t1,t2,_yes
        lli t2,Action.ACHILLES_SPEAR_LOW_AIR
        beq t1,t2,_yes
        lli t2,Action.ACHILLES_SPEAR_MIDDLE_GROUND
        beq t1,t2,_yes
        lli t2,Action.ACHILLES_SPEAR_MIDDLE_AIR
        beq t1,t2,_yes
        lli t2,Action.ACHILLES_SPEAR_FULL_GROUND
        beq t1,t2,_yes
        lli t2,Action.ACHILLES_SPEAR_FULL_AIR
        beq t1,t2,_yes
        nop
        _not:
        jr ra
        or v0,r0,r0
        _yes:
        jr ra
        lli v0,1
    }
    scope shield_main_: {
        addiu sp,sp,-0x30
        sw ra,0x20(sp)
        sw a0,0x24(sp)
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.ACHILLES
        bne t1,t2,_end
        nop
        lw t1,0x24(t0)
        lli t2,SHIELD_GROUND
        beq t1,t2,_brace
        lli t2,SHIELD_AIR
        beq t1,t2,_brace
        lli t2,Action.ACHILLES_SHIELD_REACT_GROUND
        beq t1,t2,_recoil
        lli t2,Action.ACHILLES_SHIELD_REACT_AIR
        bne t1,t2,_end
        nop
        _recoil:
        lli t1,0
        lli t2,AchillesMovesData.REACT_OFF
        b _reflect_window
        lli t3,AchillesMovesData.REACT_DURATION
        _brace:
        lli t1,AchillesMovesData.REFLECT_ON
        lli t2,AchillesMovesData.REFLECT_OFF
        lli t3,AchillesMovesData.SHIELD_DURATION
        _reflect_window:
        sw t3,0x28(sp)
        lwc1 f4,0x78(a0)
        mtc1 t1,f6
        cvt.s.w f6,f6
        c.le.s f6,f4
        nop
        bc1f _off
        nop
        mtc1 t2,f6
        cvt.s.w f6,f6
        c.lt.s f4,f6
        nop
        bc1f _off
        nop
        li t1,AchillesMovesData.shield_reflector
        sw t1,0x850(t0)
        lw t1,0x18C(t0)
        lui t2,0x0400
        or t1,t1,t2
        sw t1,0x18C(t0)
        b _duration
        nop
        _off:
        lw t1,0x850(t0)
        li t2,AchillesMovesData.shield_reflector
        bne t1,t2,_duration
        nop
        sw r0,0x850(t0)
        lw t1,0x18C(t0)
        lui t2,0xFBFF
        ori t2,t2,0xFFFF
        and t1,t1,t2
        sw t1,0x18C(t0)
        _duration:
        jal ended_
        lw a1,0x28(sp)
        beqz v0,_end
        nop
        jal 0x800DEE54
        lw a0,0x24(sp)
        _end:
        lw ra,0x20(sp)
        jr ra
        addiu sp,sp,0x30
    }
    // Called at the real native NONE-type reflector reaction boundary.
    // One reaction per brace; further contacts cannot restart/extend this clip.
    scope reflect_react_: {
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.ACHILLES
        bne t1,t2,_return
        nop
        lw t1,0x850(t0)
        li t2,AchillesMovesData.shield_reflector
        bne t1,t2,_return
        nop
        lw t1,0x7D8(t0) // actual native reflect_damage: failed/overloaded reflects do not recoil
        bnez t1,_return
        nop
        lw t1,0x24(t0)
        lli t2,SHIELD_GROUND
        beq t1,t2,_brace
        lli t2,SHIELD_AIR
        bne t1,t2,_return
        nop
        _brace:
        lwc1 f4,0x78(a0)
        lli t1,AchillesMovesData.REFLECT_ON
        mtc1 t1,f6
        cvt.s.w f6,f6
        c.le.s f6,f4
        nop
        bc1f _return
        nop
        lli t1,AchillesMovesData.REFLECT_OFF
        mtc1 t1,f6
        cvt.s.w f6,f6
        c.lt.s f4,f6
        nop
        bc1f _return
        nop
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        lw t1,0x14C(t0)
        lli a1,Action.ACHILLES_SHIELD_REACT_GROUND
        beqz t1,_status
        nop
        lli a1,Action.ACHILLES_SHIELD_REACT_AIR
        _status:
        jal phase_
        or a2,r0,r0
        jal shield_main_
        lw a0,0x18(sp)
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
        _return:
        jr ra
        nop
    }
    scope active_: {
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.ACHILLES
        bne t1,t2,_not
        nop
        lw t1,0x24(t0)
        lli t2,WIND_GROUND
        beq t1,t2,_yes
        lli t2,WIND_AIR
        beq t1,t2,_yes
        lli t2,SHIELD_GROUND
        beq t1,t2,_yes
        lli t2,SHIELD_AIR
        beq t1,t2,_yes
        lli t2,Action.ACHILLES_SPEAR_HOLD_GROUND
        beq t1,t2,_yes
        lli t2,Action.ACHILLES_SPEAR_HOLD_AIR
        beq t1,t2,_yes
        lli t2,Action.ACHILLES_SHIELD_REACT_GROUND
        beq t1,t2,_yes
        lli t2,Action.ACHILLES_SHIELD_REACT_AIR
        beq t1,t2,_yes
        nop
        j active_release_
        nop
        _not:
        jr ra
        or v0,r0,r0
        _yes:
        jr ra
        lli v0,1
    }
    scope physics_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        jal active_
        nop
        beqz v0,_end
        nop
        lw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t0,0x14C(t0)
        bnez t0,_air
        nop
        jal 0x800D8BB4
        nop
        b _end
        nop
        _air:
        jal 0x800D90E0
        nop
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
    }
    scope collision_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        jal active_
        nop
        beqz v0,_end
        nop
        lw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t0,0x14C(t0)
        bnez t0,_air
        nop
        li a1,depart_
        jal 0x800DDDDC
        nop
        b _end
        nop
        _air:
        li a1,land_
        jal 0x800DE6E4
        nop
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
    }
    scope depart_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        jal active_
        nop
        beqz v0,_end
        nop
        lw t0,0x18(sp)
        jal 0x800DEEC8
        lw a0,0x84(t0)
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
    }
    scope land_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        jal active_
        nop
        beqz v0,_end
        nop
        lw t0,0x18(sp)
        jal 0x800DEE98
        lw a0,0x84(t0)
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
    }
}
