// Original Smash adaptations: finite grounded Slide and physical rising palm.
// No ice element, armor, persistent ECB changes or inherited Falcon effects.
include "./special_data.asm"
scope SubZeroSpecials {
    constant SLIDE(0xE6)
    constant WHIFF(0xE7)
    constant UP_GROUND(0xEB)
    constant UP_AIR(0xEE)
    constant EVENTS(0x17C)
    constant STARTED(0x180)
    constant OWNED(0x184)
    constant PHASE(0x188)
    constant TAG(0x535A5350)

    scope slide_ground_: {
        j initial_
        lli a1,SLIDE
    }
    scope slide_air_: {
        j initial_
        lli a1,WHIFF
    }
    scope up_ground_: {
        j initial_
        lli a1,UP_GROUND
    }
    scope up_air_: {
        j initial_
        lli a1,UP_AIR
    }
    scope initial_: {
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.SUBZERO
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
        lli t2,Character.id.SUBZERO
        bne t1,t2,_end
        nop
        lw t1,0x24(t0)
        lw t2,0x1C(sp)
        bne t1,t2,_end
        nop
        sw r0,EVENTS(t0)
        sw r0,STARTED(t0)
        li t1,TAG
        sw t1,OWNED(t0)
        li t1,cleanup_
        sw t1,0xA0C(t0)
        lw t1,0x24(t0)
        sw t1,PHASE(t0)
        lli t2,WHIFF
        beq t1,t2,_end
        lli t2,SLIDE
        beq t1,t2,_slide
        nop
        jal commit_jumps_
        or a0,t0,r0
        b _end
        nop
        _slide:
        sw r0,0x60(t0) // readable grounded startup; no inherited kick speed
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
        lli t1,Character.id.SUBZERO
        bne t0,t1,_no
        nop
        lw t0,4(v0)
        bne t0,a0,_no
        nop
        lw t0,OWNED(v0)
        li t1,TAG
        bne t0,t1,_no
        nop
        lw t0,0xA0C(v0)
        li t1,cleanup_
        bne t0,t1,_no
        nop
        lw t0,0x24(v0)
        lw t1,PHASE(v0)
        bne t0,t1,_no
        lli t1,SLIDE
        beq t0,t1,_yes
        lli t1,WHIFF
        beq t0,t1,_yes
        lli t1,UP_GROUND
        beq t0,t1,_yes
        lli t1,UP_AIR
        beq t0,t1,_yes
        nop
        _no:
        or v0,r0,r0
        _yes:
        jr ra
        nop
    }
    // a0=still-owned FP. Actual native SetAir resets byte148 to1, so this
    // must run AFTER that native call as well as on recovery initialization.
    scope commit_jumps_: {
        lw t0,0x9C8(a0)
        lw t0,0x64(t0)
        jr ra
        sb t0,0x148(a0)
    }
    scope cleanup_: {
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.SUBZERO
        bne t1,t2,_end
        nop
        lw t1,4(t0)
        bne t1,a0,_end
        nop
        lw t1,0xA0C(t0)
        li t2,cleanup_
        bne t1,t2,_end
        nop
        lw t1,OWNED(t0)
        li t2,TAG
        bne t1,t2,_end
        nop
        // SetStatus writes NEW status before old proc_status. A new owned
        // special initializes itself; stale same-group cleanup must not erase it.
        lw t1,0x24(t0)
        lli t2,SLIDE
        beq t1,t2,_end
        lli t2,WHIFF
        beq t1,t2,_end
        lli t2,UP_GROUND
        beq t1,t2,_end
        lli t2,UP_AIR
        beq t1,t2,_end
        nop
        sw r0,OWNED(t0)
        sw r0,EVENTS(t0)
        sw r0,STARTED(t0)
        sw r0,PHASE(t0)
        // Native incoming status owns velocities. Never erase Hurt/KO motion.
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
        b _end // source/native initial0 is valid; terminal0 follows positive
        nop
        _positive:
        lli t0,1
        sw t0,STARTED(v0)
        lw t0,PHASE(v0)
        lli t1,WHIFF
        beq t0,t1,_whiff
        lli t1,SLIDE
        beq t0,t1,_slide
        nop
        lui t1,0x4218 //38
        b _duration
        nop
        _whiff:
        lui t1,0x41A0 //20
        b _duration
        nop
        _slide:
        lui t1,0x4220 //40
        _duration:
        mtc1 t1,f6
        c.le.s f6,f4
        nop
        bc1t _finish
        nop
        lli t1,WHIFF
        beq t0,t1,_end
        nop
        lw t1,EVENTS(v0)
        andi t1,t1,1
        bnez t1,_brake
        nop
        lui t1,0x40C0 //6 launch, consumed once even with skipped callbacks
        mtc1 t1,f6
        c.le.s f6,f4
        nop
        bc1f _end
        nop
        lw t1,EVENTS(v0)
        ori t1,t1,1
        sw t1,EVENTS(v0)
        jal launch_
        nop
        lw a0,0x34(sp)
        jal active_
        nop
        beqz v0,_end
        nop
        _brake:
        lw t0,PHASE(v0)
        lli t1,SLIDE
        bne t0,t1,_end
        nop
        lwc1 f4,0x78(a0)
        lui t1,0x4190 //18 brake
        mtc1 t1,f6
        c.le.s f6,f4
        nop
        bc1f _end
        nop
        lw t1,EVENTS(v0)
        ori t1,t1,2
        sw t1,EVENTS(v0)
        sw r0,0x60(v0)
        b _end
        nop
        _finish:
        lw t0,PHASE(v0)
        lli t1,SLIDE
        beq t0,t1,_ordinary
        lli t1,WHIFF
        beq t0,t1,_ordinary
        nop
        li a1,0x3F266666 //native helpless drift .65
        or a2,r0,r0
        lli a3,1
        lli t0,1
        sw t0,0x10(sp)
        lui t0,0x3F80 //owned20tick landing at speed1
        sw t0,0x14(sp)
        jal 0x801438F0
        sw r0,0x18(sp)
        b _end
        nop
        _ordinary:
        lli t1,SLIDE
        bne t0,t1,_wait_fall
        nop
        sw r0,0x60(v0)
        _wait_fall:
        jal 0x800DEE54
        nop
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
        lw t0,PHASE(v0)
        lli t1,SLIDE
        bne t0,t1,_up
        nop
        li t0,SubZeroSpecialData.slide_speed
        lwc1 f6,0(t0)
        // Native ground velocity is facing-local. Native ground friction then
        // transfers it through lr/floor-angle exactly once into world air VX.
        swc1 f6,0x60(v0)
        b _end
        nop
        _up:
        li t0,SubZeroSpecialData.rise_velocity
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
        j 0x800D8BB4 //normal finite ground friction
        nop
        _air:
        j 0x800D90E0 //normal gravity/drift, no donor aerial kick bounce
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
        j 0x800DDDDC //actual native floor/edge/wall handling, unchanged ECB
        nop
        _air:
        lw t0,PHASE(v0)
        lli t1,WHIFF
        beq t0,t1,_whiff
        li a1,land_
        j 0x800DE80C //actual native rising landing/ledge tests
        nop
        _whiff:
        j 0x800DE6E4 //ordinary airwhiff ground test, no recovery ledge boost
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
        lw t0,PHASE(v0)
        lli t1,SLIDE
        bne t0,t1,_air
        nop
        sw r0,0x60(v0)
        sw r0,0x48(v0) //owned slide momentum ends at floor loss
        _air:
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
        lw t0,PHASE(v0)
        lli t1,SLIDE
        beq t0,t1,_whiff
        nop
        jal commit_jumps_
        or a0,v0,r0
        b _end
        nop
        _whiff:
        jal slide_air_ //finite20tick air whiff clears old Slide contact
        nop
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
        lw t0,PHASE(v0)
        lli t1,WHIFF
        beq t0,t1,_ordinary
        nop
        // The real native landing initializer also writes B18 interruptFalse;
        // direct SetStatus would leave that common status-variable word stale.
        or a1,r0,r0
        jal 0x80142E3C
        lui a2,0x3F80
        b _end
        nop
        _ordinary:
        jal 0x800DEE54
        nop
        _end:
        lw ra,0x20(sp)
        jr ra
        addiu sp,sp,0x30
    }
}

Character.edit_action_parameters(SUBZERO,0xE6,File.SUBZERO_ANIM_SLIDE_GROUND,SubZeroSpecialData.slide_ground,0x1)
Character.edit_action_parameters(SUBZERO,0xE7,File.SUBZERO_ANIM_SLIDE_AIR_WHIFF,SubZeroSpecialData.slide_air_whiff,0x1)
Character.edit_action_parameters(SUBZERO,0xEB,File.SUBZERO_ANIM_USP_GROUND,SubZeroSpecialData.usp_ground,0x1)
Character.edit_action_parameters(SUBZERO,0xEE,File.SUBZERO_ANIM_USP_AIR,SubZeroSpecialData.usp_air,0x1)
Character.edit_action(SUBZERO,0xE6,-1,SubZeroSpecials.main_,0,SubZeroSpecials.physics_,SubZeroSpecials.map_)
Character.edit_action(SUBZERO,0xE7,-1,SubZeroSpecials.main_,0,SubZeroSpecials.physics_,SubZeroSpecials.map_)
Character.edit_action(SUBZERO,0xEB,-1,SubZeroSpecials.main_,0,SubZeroSpecials.physics_,SubZeroSpecials.map_)
Character.edit_action(SUBZERO,0xEE,-1,SubZeroSpecials.main_,0,SubZeroSpecials.physics_,SubZeroSpecials.map_)
Character.edit_action_parameters(SUBZERO,Action.FallSpecial,File.SUBZERO_ANIM_FALL_SPECIAL,SubZeroSpecialData.fall_special,0x1)
Character.edit_action_parameters(SUBZERO,Action.LandingSpecial,File.SUBZERO_ANIM_LANDING_SPECIAL,SubZeroSpecialData.landing_special,0x1)
Character.table_patch_start(ground_dsp,Character.id.SUBZERO,4)
dw SubZeroSpecials.slide_ground_
OS.patch_end()
Character.table_patch_start(air_dsp,Character.id.SUBZERO,4)
dw SubZeroSpecials.slide_air_
OS.patch_end()
Character.table_patch_start(ground_usp,Character.id.SUBZERO,4)
dw SubZeroSpecials.up_ground_
OS.patch_end()
Character.table_patch_start(air_usp,Character.id.SUBZERO,4)
dw SubZeroSpecials.up_air_
OS.patch_end()
