// Double Lariat's spin/strikes are canonical identity. Rising recovery and
// these hit/landing numbers are reversible Smash adaptations; no armor is added.
scope ZangiefLariat {
    constant GROUND_ACTION(0xEB)
    constant AIR_ACTION(0xEE)
    constant LAUNCHED(0x17C)
    constant STARTED(0x184)
    scope ground_: {
        j initial_
        lli a1,GROUND_ACTION
    }
    scope air_: {
        j initial_
        lli a1,AIR_ACTION
    }
    scope initial_: {
        addiu sp,sp,-0x28
        sw ra,0x20(sp)
        sw a0,0x24(sp)
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.ZANGIEF
        bne t1,t2,_end
        nop
        or a2,r0,r0
        lui a3,0x3F80
        jal 0x800E6F24
        sw r0,0x10(sp)
        lw a0,0x24(sp)
        lw t0,0x84(a0)
        sw r0,LAUNCHED(t0)
        sw r0,0x180(t0)
        sw r0,STARTED(t0)
        lw t1,0x9C8(t0)
        lw t1,0x64(t1)
        sb t1,0x148(t0)
        li t1,cleanup_
        sw t1,0xA0C(t0)
        _end:
        lw ra,0x20(sp)
        jr ra
        addiu sp,sp,0x28
    }
    scope main_: {
        addiu sp,sp,-0x28
        sw ra,0x20(sp)
        sw a0,0x24(sp)
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.ZANGIEF
        bne t1,t2,_end
        nop
        lw t1,0x24(t0)
        lli t2,GROUND_ACTION
        beq t1,t2,_active
        lli t2,AIR_ACTION
        bne t1,t2,_end
        nop
        _active:
        lwc1 f4,0x78(a0)
        mtc1 r0,f6
        c.le.s f4,f6
        nop
        bc1f _running
        nop
        lw t1,STARTED(t0)
        bnez t1,_complete
        nop
        c.lt.s f4,f6
        nop
        bc1t _complete
        nop
        b _end
        nop
        _running:
        lli t1,1
        sw t1,STARTED(t0)
        lw t1,LAUNCHED(t0)
        bnez t1,_duration
        nop
        lli t1,ZangiefMovesData.LARIAT_LAUNCH
        mtc1 t1,f6
        cvt.s.w f6,f6
        c.le.s f6,f4
        nop
        bc1f _duration
        nop
        lli t1,1
        sw t1,LAUNCHED(t0)
        jal launch_
        nop
        _duration:
        lw a0,0x24(sp)
        lli t1,ZangiefMovesData.LARIAT_DURATION
        mtc1 t1,f6
        cvt.s.w f6,f6
        lwc1 f4,0x78(a0)
        c.le.s f6,f4
        nop
        bc1f _end
        nop
        _complete:
        li t0,ZangiefMovesData.fall_drift
        lw a1,0(t0)
        or a2,r0,r0
        lli a3,1
        lli t0,1
        sw t0,0x10(sp)
        li t0,ZangiefMovesData.landing_speed
        lw t0,0(t0)
        sw t0,0x14(sp)
        sw r0,0x18(sp)
        jal 0x801438F0
        lw a0,0x24(sp)
        _end:
        lw ra,0x20(sp)
        jr ra
        addiu sp,sp,0x28
    }
    scope launch_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        lw t0,0x84(a0)
        li t1,ZangiefMovesData.lariat_lift
        lwc1 f4,0(t1)
        lwc1 f6,4(t1)
        lw t2,0x44(t0)
        mtc1 t2,f8
        cvt.s.w f8,f8
        mul.s f4,f4,f8
        swc1 f4,0x48(t0)
        swc1 f6,0x4C(t0)
        jal 0x800DEEC8
        or a0,t0,r0
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
    }
    scope cleanup_: {
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.ZANGIEF
        bne t1,t2,_end
        nop
        sw r0,LAUNCHED(t0)
        sw r0,0x180(t0)
        jr ra
        sw r0,STARTED(t0)
        _end:
        jr ra
        nop
    }
    scope collision_: {
        lw t0,0x84(a0)
        lw t0,0x14C(t0)
        bnez t0,_air
        nop
        li a1,depart_
        j 0x800DDDDC
        nop
        _air:
        li a1,land_
        j 0x800DE80C
        nop
    }
    scope depart_: {
        lw a0,0x84(a0)
        j 0x800DEEC8
        nop
    }
    scope land_: {
        addiu sp,sp,-0x28
        sw ra,0x20(sp)
        sw a0,0x24(sp)
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.ZANGIEF
        bne t1,t2,_end
        nop
        lw t1,0x24(t0)
        lli t2,GROUND_ACTION
        beq t1,t2,_active
        lli t2,AIR_ACTION
        bne t1,t2,_end
        nop
        _active:
        jal 0x800DEE98
        lw a0,0x84(a0)
        lw a0,0x24(sp)
        lli a1,0x3B
        or a2,r0,r0
        li t0,ZangiefMovesData.landing_speed
        lw a3,0(t0)
        jal 0x800E6F24
        sw r0,0x10(sp)
        _end:
        lw ra,0x20(sp)
        jr ra
        addiu sp,sp,0x28
    }
}
