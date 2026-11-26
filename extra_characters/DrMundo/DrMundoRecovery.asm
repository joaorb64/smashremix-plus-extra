// Original physical cleaver-leading Smash leap; no League jump/armor claim.
include "./recovery_data.asm"
scope DrMundoRecovery {
    constant GROUND(0xEB)
    constant AIR(0xEE)
    // Old signatures own17C/180/184. Their unchanged cleanup cannot erase this
    // independent tagged state: bit0 positive playback, bit1 launch consumed.
    constant STATE(0x188)
    constant TAG(0x4D520000)
    scope ground_: {
        j initial_
        lli a1,GROUND
    }
    scope air_: {
        j initial_
        lli a1,AIR
    }
    scope initial_: {
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.DRMUNDO
        bne t1,t2,_return
        nop
        lw t1,4(t0)
        bne t1,a0,_return
        nop
        addiu sp,sp,-0x30
        sw ra,0x20(sp)
        sw a0,0x24(sp)
        sw t0,0x28(sp)
        sw a1,0x1C(sp)
        or a2,r0,r0
        lui a3,0x3F80
        jal 0x800E6F24
        sw r0,0x10(sp)
        lw a0,0x24(sp)
        lw t0,0x84(a0)
        lw t1,0x28(sp)
        bne t0,t1,_end
        nop
        lw t1,4(t0)
        bne t1,a0,_end
        nop
        lw t1,8(t0)
        lli t2,Character.id.DRMUNDO
        bne t1,t2,_end
        nop
        lw t1,0x24(t0)
        lw t2,0x1C(sp)
        bne t1,t2,_end
        nop
        li t1,TAG
        sw t1,STATE(t0)
        li t1,cleanup_
        sw t1,0xA0C(t0)
        lw t1,0x14C(t0)
        bnez t1,_commit
        nop
        sw r0,0x60(t0) // planted, vulnerable grounded windup
        _commit:
        jal commit_jumps_
        or a0,t0,r0
        _end:
        lw ra,0x20(sp)
        addiu sp,sp,0x30
        _return:
        jr ra
        nop
    }
    scope active_: {
        lw v0,0x84(a0)
        lw t0,8(v0)
        lli t1,Character.id.DRMUNDO
        bne t0,t1,_no
        nop
        lw t0,4(v0)
        bne t0,a0,_no
        nop
        lw t0,0xA0C(v0)
        li t1,cleanup_
        bne t0,t1,_no
        nop
        lw t0,STATE(v0)
        lui t1,0xFFFF
        and t0,t0,t1
        li t1,TAG
        bne t0,t1,_no
        nop
        lw t0,0x24(v0)
        lli t1,GROUND
        beq t0,t1,_yes
        lli t1,AIR
        beq t0,t1,_yes
        nop
        _no:
        or v0,r0,r0
        _yes:
        jr ra
        nop
    }
    scope commit_jumps_: {
        lw t0,0x9C8(a0)
        lw t0,0x64(t0)
        jr ra
        sb t0,0x148(a0) // actual byte AFTER native SetAir resets it to1
    }
    scope cleanup_: {
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.DRMUNDO
        bne t1,t2,_end
        nop
        lw t1,4(t0)
        bne t1,a0,_end
        nop
        lw t1,0xA0C(t0)
        li t2,cleanup_
        bne t1,t2,_end
        nop
        lw t1,STATE(t0)
        lui t2,0xFFFF
        and t1,t1,t2
        li t2,TAG
        bne t1,t2,_end
        nop
        // Native SetStatus writes NEW status before old proc_status. New owned
        // recovery entry initializes itself; a late old cleanup leaves it alone.
        lw t1,0x24(t0)
        lli t2,GROUND
        beq t1,t2,_end
        lli t2,AIR
        beq t1,t2,_end
        nop
        sw r0,STATE(t0)
        // Incoming Hurt/KO status owns all velocities and legacy motion flags.
        _end:
        jr ra
        nop
    }
    scope main_: {
        addiu sp,sp,-0x38
        sw ra,0x30(sp)
        sw a0,0x34(sp)
        jal active_
        nop
        beqz v0,_end
        nop
        sw v0,0x2C(sp)
        lwc1 f4,0x78(a0)
        mtc1 r0,f6
        c.le.s f4,f6
        nop
        bc1f _positive
        nop
        lw t0,STATE(v0)
        andi t0,t0,1
        bnez t0,_finish
        nop
        c.lt.s f4,f6
        nop
        bc1t _finish
        nop
        b _end // valid initial0, distinct from terminal0 after positive playback
        nop
        _positive:
        lw t0,STATE(v0)
        ori t0,t0,1
        sw t0,STATE(v0)
        lui t0,0x4220 //40tick duration
        mtc1 t0,f6
        c.le.s f6,f4
        nop
        bc1t _finish
        nop
        lw t0,STATE(v0)
        andi t0,t0,2
        bnez t0,_end
        nop
        lui t0,0x40E0 //launch7, consume once before native services
        mtc1 t0,f6
        c.le.s f6,f4
        nop
        bc1f _end
        nop
        lw t0,STATE(v0)
        ori t0,t0,2
        sw t0,STATE(v0)
        jal launch_
        nop
        b _end // no actor/status writes after a service may replace ownership
        nop
        _finish:
        li a1,0x3F0CCCCD //native helpless drift .55
        or a2,r0,r0
        lli a3,1
        lli t0,1
        sw t0,0x10(sp)
        lui t0,0x3F80 //owned22tick landing at native speed1
        sw t0,0x14(sp)
        jal 0x801438F0
        sw r0,0x18(sp)
        _end:
        lw ra,0x30(sp)
        jr ra
        addiu sp,sp,0x38
    }
    scope launch_: {
        addiu sp,sp,-0x28
        sw ra,0x20(sp)
        sw a0,0x24(sp)
        jal active_
        nop
        beqz v0,_end
        nop
        sw v0,0x1C(sp)
        lw t0,0x44(v0)
        mtc1 t0,f4
        cvt.s.w f4,f4
        li t0,DrMundoRecoveryData.rise_velocity
        lwc1 f6,0(t0)
        mul.s f4,f4,f6
        swc1 f4,0x48(v0)
        lw t1,4(t0)
        sw t1,0x4C(v0)
        lw t0,0x14C(v0)
        bnez t0,_commit
        nop
        jal 0x800DEEC8
        or a0,v0,r0
        _commit:
        lw a0,0x24(sp)
        jal active_
        nop
        beqz v0,_end
        nop
        lw t0,0x1C(sp)
        bne v0,t0,_end
        nop
        jal commit_jumps_
        or a0,v0,r0
        _end:
        lw ra,0x20(sp)
        jr ra
        addiu sp,sp,0x28
    }
    scope physics_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        jal active_
        nop
        lw ra,0x14(sp)
        lw a0,0x18(sp)
        addiu sp,sp,0x20
        beqz v0,_return
        nop
        lw t0,0x14C(v0)
        bnez t0,_air
        nop
        j 0x800D8BB4
        nop
        _air:
        j 0x800D90E0
        nop
        _return:
        jr ra
        nop
    }
    scope map_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        jal active_
        nop
        lw ra,0x14(sp)
        lw a0,0x18(sp)
        addiu sp,sp,0x20
        beqz v0,_return
        nop
        lw t0,0x14C(v0)
        bnez t0,_air
        nop
        li a1,depart_
        j 0x800DDDDC //real native floor/wall/edge handling, unchanged ECB
        nop
        _air:
        li a1,land_
        j 0x800DE80C //real native landing versus cliff queries
        nop
        _return:
        jr ra
        nop
    }
    scope depart_: {
        addiu sp,sp,-0x28
        sw ra,0x20(sp)
        sw a0,0x24(sp)
        jal active_
        nop
        beqz v0,_end
        nop
        sw v0,0x1C(sp)
        jal 0x800DEEC8
        or a0,v0,r0
        lw a0,0x24(sp)
        jal active_
        nop
        beqz v0,_end
        nop
        lw t0,0x1C(sp)
        bne v0,t0,_end
        nop
        jal commit_jumps_
        or a0,v0,r0
        _end:
        lw ra,0x20(sp)
        jr ra
        addiu sp,sp,0x28
    }
    scope land_: {
        addiu sp,sp,-0x30
        sw ra,0x20(sp)
        sw a0,0x24(sp)
        jal active_
        nop
        beqz v0,_end
        nop
        sw v0,0x28(sp)
        jal 0x800DEE98
        or a0,v0,r0
        lw a0,0x24(sp)
        jal active_
        nop
        beqz v0,_end
        nop
        lw t0,0x28(sp)
        bne v0,t0,_end
        nop
        or a1,r0,r0
        jal 0x80142E3C //real native landing initializer, interruptFalse/B18=0
        lui a2,0x3F80
        _end:
        lw ra,0x20(sp)
        jr ra
        addiu sp,sp,0x30
    }
}
Character.edit_action_parameters(DRMUNDO,0xEB,File.DRMUNDO_ANIM_USP_GROUND,DrMundoRecoveryData.usp_ground,0x1)
Character.edit_action_parameters(DRMUNDO,0xEE,File.DRMUNDO_ANIM_USP_AIR,DrMundoRecoveryData.usp_air,0x1)
Character.edit_action(DRMUNDO,0xEB,-1,DrMundoRecovery.main_,0,DrMundoRecovery.physics_,DrMundoRecovery.map_)
Character.edit_action(DRMUNDO,0xEE,-1,DrMundoRecovery.main_,0,DrMundoRecovery.physics_,DrMundoRecovery.map_)
Character.edit_action_parameters(DRMUNDO,Action.FallSpecial,File.DRMUNDO_ANIM_FALL_SPECIAL,DrMundoRecoveryData.fall_special,0x1)
Character.edit_action_parameters(DRMUNDO,Action.LandingSpecial,File.DRMUNDO_ANIM_LANDING_SPECIAL,DrMundoRecoveryData.landing_special,0x1)
Character.table_patch_start(ground_usp,Character.id.DRMUNDO,4)
dw DrMundoRecovery.ground_
OS.patch_end()
Character.table_patch_start(air_usp,Character.id.DRMUNDO,4)
dw DrMundoRecovery.air_
OS.patch_end()
