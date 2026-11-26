// Physical rising spear plus character-owned wrappers around native common grabs.
// No global capture/throw hook, profile edit, persistent joint substitution or armor.
include "./recovery_data.asm"
scope AchillesRecovery {
    constant GROUND(0xEB)
    constant AIR(0xEE)
    constant LAUNCHED(0x17C)
    constant STARTED(0x180)

    scope ground_: {
        lli a1,GROUND
        j initial_
        nop
    }
    scope air_: {
        lli a1,AIR
        j initial_
        nop
    }
    scope initial_: {
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.ACHILLES
        bne t1,t2,_return
        nop
        addiu sp,sp,-0x28
        sw ra,0x20(sp)
        sw a0,0x24(sp)
        or a2,r0,r0
        lui a3,0x3F80
        jal 0x800E6F24
        sw r0,0x10(sp)
        lw t0,0x24(sp)
        lw a0,0x84(t0)
        sw r0,LAUNCHED(a0)
        sw r0,STARTED(a0)
        li t1,cleanup_
        jal commit_jumps_
        sw t1,0xA0C(a0)
        lw ra,0x20(sp)
        addiu sp,sp,0x28
        _return:
        jr ra
        nop
    }
    // a0=GObj, v0=own current recovery FP or0. All late callbacks fail closed.
    scope active_: {
        lw v0,0x84(a0)
        lw t0,8(v0)
        lli t1,Character.id.ACHILLES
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
    // Actual native SetAir writes the jump BYTE=1. Always consume actual max after it.
    scope commit_jumps_: {
        lw t0,8(a0)
        lli t1,Character.id.ACHILLES
        bne t0,t1,_end
        nop
        lw t0,0x24(a0)
        lli t1,GROUND
        beq t0,t1,_commit
        lli t1,AIR
        bne t0,t1,_end
        nop
        _commit:
        lw t0,0x9C8(a0)
        lw t0,0x64(t0)
        sb t0,0x148(a0)
        _end:
        jr ra
        nop
    }
    scope cleanup_: {
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.ACHILLES
        bne t1,t2,_end
        nop
        sw r0,LAUNCHED(t0)
        sw r0,STARTED(t0)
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
        lwc1 f4,0x78(a0)
        mtc1 r0,f6
        c.le.s f4,f6
        nop
        bc1f _positive
        nop
        lw t0,STARTED(v0)
        bnez t0,_finish
        nop
        c.lt.s f4,f6
        nop
        bc1t _finish
        nop
        b _end // initial native/source frame0 is valid startup
        nop
        _positive:
        lli t0,1
        sw t0,STARTED(v0)
        lui t0,0x4218 //38
        mtc1 t0,f6
        c.le.s f6,f4
        nop
        bc1t _finish
        nop
        lw t0,LAUNCHED(v0)
        bnez t0,_end
        nop
        lui t0,0x40C0 //6
        mtc1 t0,f6
        c.le.s f6,f4
        nop
        bc1f _end
        nop
        lli t0,1
        sw t0,LAUNCHED(v0) // consume before native services
        jal launch_
        nop
        b _end
        nop
        _finish:
        li a1,0x3F266666 // ordinary native helpless drift .65
        or a2,r0,r0
        lli a3,1
        lli t0,1
        sw t0,0x10(sp)
        lui t0,0x3F80 // owned24tick landing, native speed1
        sw t0,0x14(sp)
        jal 0x801438F0
        sw r0,0x18(sp)
        _end:
        lw ra,0x30(sp)
        jr ra
        addiu sp,sp,0x38
    }
    scope launch_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        lw t0,0x84(a0)
        sw t0,0x18(sp)
        lw t1,0x44(t0)
        mtc1 t1,f4
        cvt.s.w f4,f4
        lui t1,0x4160 //14 horizontal
        mtc1 t1,f6
        mul.s f4,f4,f6
        swc1 f4,0x48(t0)
        lui t1,0x4270 //60 vertical
        sw t1,0x4C(t0)
        lw t1,0x14C(t0)
        bnez t1,_commit
        nop
        jal 0x800DEEC8
        or a0,t0,r0
        _commit:
        jal commit_jumps_
        lw a0,0x18(sp)
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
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
        or t0,v0,r0
        lw t0,0x14C(t0)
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
        or t0,v0,r0
        lw t0,0x14C(t0)
        bnez t0,_air
        nop
        li a1,depart_
        j 0x800DDDDC
        nop
        _air:
        li a1,land_
        j 0x800DE80C // real native landing/ledge queries
        nop
        _return:
        jr ra
        nop
    }
    scope depart_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        jal active_
        nop
        beqz v0,_end
        nop
        sw v0,0x18(sp)
        jal 0x800DEEC8
        or a0,v0,r0
        jal commit_jumps_
        lw a0,0x18(sp)
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
    }
    scope land_: {
        addiu sp,sp,-0x28
        sw ra,0x20(sp)
        sw a0,0x24(sp)
        jal active_
        nop
        beqz v0,_end
        nop
        jal 0x800DEE98
        or a0,v0,r0
        lw a0,0x24(sp)
        lli a1,Action.LandingSpecial
        or a2,r0,r0
        lui a3,0x3F80
        jal 0x800E6F24
        sw r0,0x10(sp)
        _end:
        lw ra,0x20(sp)
        jr ra
        addiu sp,sp,0x28
    }
}

Character.edit_action_parameters(ACHILLES,0xEB,File.ACHILLES_ANIM_USP_GROUND,AchillesRecoveryData.usp_ground,0x1)
Character.edit_action_parameters(ACHILLES,0xEE,File.ACHILLES_ANIM_USP_AIR,AchillesRecoveryData.usp_air,0x1)
Character.edit_action(ACHILLES,0xEB,0x12,AchillesRecovery.main_,0,AchillesRecovery.physics_,AchillesRecovery.map_)
Character.edit_action(ACHILLES,0xEE,0x12,AchillesRecovery.main_,0,AchillesRecovery.physics_,AchillesRecovery.map_)
Character.edit_action_parameters(ACHILLES,Action.FallSpecial,File.ACHILLES_ANIM_FALL_SPECIAL,AchillesRecoveryData.empty,0x1)
Character.edit_action_parameters(ACHILLES,Action.LandingSpecial,File.ACHILLES_ANIM_LANDING_SPECIAL,AchillesRecoveryData.empty,0x1)
Character.table_patch_start(ground_usp,Character.id.ACHILLES,4)
dw AchillesRecovery.ground_
OS.patch_end()
Character.table_patch_start(air_usp,Character.id.ACHILLES,4)
dw AchillesRecovery.air_
OS.patch_end()
