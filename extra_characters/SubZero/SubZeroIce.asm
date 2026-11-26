// A package-owned ice shot. Freeze.ELEMENT alone is insufficient in vanilla:
// the required existing Freeze import supplies real entry/mash/thaw/status
// handling. Do not replace that import with a tint or damage-table alias.
if Freeze.ELEMENT != SubZeroIceData.ELEMENT {
    error "Sub-Zero projectile element differs from the real Freeze import"
}
scope SubZeroIce {
    constant GROUND_ACTION(0xE4)
    constant AIR_ACTION(0xE5)
    constant RELEASED(0x17C)
    constant STARTED(0x180)
    constant OWNED(0x184)
    constant OWNED_TAG(0x535A4943)
    constant STATUS_CALLBACK(0xA0C)
    OS.align(4)
    empty_moveset:
    dw 0 // no inherited Falcon Punch hitbox/voice/effect commands

    scope initial_ground_: {
        j initial_
        lli a1, GROUND_ACTION
    }
    scope initial_air_: {
        j initial_
        lli a1, AIR_ACTION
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
        addiu sp, sp, -0x28
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        sw t0,0x1C(sp)
        or a2, r0, r0
        lui a3, 0x3F80
        jal 0x800E6F24
        sw r0, 0x10(sp)
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lw t1,0x1C(sp)
        bne t0,t1,_end
        nop
        sw r0, RELEASED(t0)
        sw r0, STARTED(t0)
        li t1,OWNED_TAG
        sw t1,OWNED(t0)
        li t1, cleanup_
        sw t1, STATUS_CALLBACK(t0)
        _end:
        lw ra, 0x14(sp)
        addiu sp, sp, 0x28
        _return:
        jr ra
        nop
    }
    // Own active cast/token only. Stale same-kind statuses are not this cast.
    scope active_: {
        lw v0,0x84(a0)
        lw t0,8(v0)
        lli t1,Character.id.SUBZERO
        bne t0,t1,_no
        nop
        lw t0,4(v0)
        bne t0,a0,_no
        nop
        lw t0,0x24(v0)
        lli t1,GROUND_ACTION
        beq t0,t1,_token
        lli t1,AIR_ACTION
        bne t0,t1,_no
        nop
        _token:
        lw t0,OWNED(v0)
        li t1,OWNED_TAG
        bne t0,t1,_no
        nop
        lw t0,STATUS_CALLBACK(v0)
        li t1,cleanup_
        beq t0,t1,_end
        nop
        _no:
        or v0,r0,r0
        _end:
        jr ra
        nop
    }
    scope main_: {
        addiu sp, sp, -0x28
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal active_
        nop
        beqz v0,_end
        nop
        lwc1 f4, 0x78(a0)
        mtc1 r0, f6
        c.le.s f4, f6
        nop
        bc1f _positive
        nop
        lw t0,STARTED(v0)
        bnez t0,_complete
        nop
        c.lt.s f4,f6
        nop
        bc1t _complete
        nop
        b _end // valid initial0; native terminal0 follows a positive callback
        nop
        _positive:
        lli t0,1
        sw t0,STARTED(v0)
        lw t0, 0x84(a0)
        lw t1, RELEASED(t0)
        bnez t1, _duration
        nop
        lli t1, SubZeroIceData.RELEASE_FRAME
        mtc1 t1, f6
        cvt.s.w f6, f6
        c.le.s f6, f4
        nop
        bc1f _duration
        nop
        lli t1, 1
        sw t1, RELEASED(t0) // consume before allocation, including pool failure
        jal fire_
        nop
        _duration:
        lw a0, 0x18(sp)
        lli t1, SubZeroIceData.DURATION
        mtc1 t1, f6
        cvt.s.w f6, f6
        lwc1 f4, 0x78(a0)
        c.le.s f6, f4
        nop
        bc1f _end
        nop
        _complete:
        jal 0x800DEE54 // native Wait/Fall and normal status cleanup
        lw a0, 0x18(sp)
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x28
    }
    scope cleanup_: {
        lw t0, 0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.SUBZERO
        bne t1,t2,_end
        nop
        lw t1,4(t0)
        bne t1,a0,_end
        nop
        lw t1,STATUS_CALLBACK(t0)
        li t2,cleanup_
        bne t1,t2,_end
        nop
        lw t1,OWNED(t0)
        li t2,OWNED_TAG
        bne t1,t2,_end
        nop
        // Actual native SetStatus writes NEW action before calling proc_status.
        // A same-kind new cast initializes itself; an old late cleanup must not
        // clear its new release latch. No resources need cleanup on cast->cast.
        lw t1,0x24(t0)
        lli t2,GROUND_ACTION
        beq t1,t2,_end
        lli t2,AIR_ACTION
        beq t1,t2,_end
        nop
        sw r0,OWNED(t0) // consume once before touching old motion fields
        sw r0, RELEASED(t0)
        sw r0, STARTED(t0)
        _end:
        jr ra
        nop
    }
    scope physics_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        jal active_
        nop
        lw ra,0x14(sp)
        addiu sp,sp,0x20
        beqz v0,_return
        nop
        or t0,v0,r0
        lw t0, 0x14C(t0)
        bnez t0, _air
        nop
        j 0x800D8BB4 // ground friction
        nop
        _air:
        j 0x800D90E0 // normal aerial gravity/drift
        nop
        _return:
        jr ra
        nop
    }
    scope collision_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        jal active_
        nop
        lw ra,0x14(sp)
        addiu sp,sp,0x20
        beqz v0,_return
        nop
        or t0,v0,r0
        lw t0, 0x14C(t0)
        bnez t0, _air
        nop
        li a1, depart_
        j 0x800DDDDC
        nop
        _air:
        li a1, land_
        j 0x800DE6E4
        nop
        _return:
        jr ra
        nop
    }
    // Retain action frame and consumed release through ground/air transitions.
    scope depart_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        jal active_
        nop
        lw ra,0x14(sp)
        addiu sp,sp,0x20
        beqz v0,_return
        nop
        j 0x800DEEC8
        or a0,v0,r0
        _return:
        jr ra
        nop
    }
    scope land_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        jal active_
        nop
        lw ra,0x14(sp)
        addiu sp,sp,0x20
        beqz v0,_return
        nop
        j 0x800DEE98
        or a0,v0,r0
        _return:
        jr ra
        nop
    }

    OS.align(16)
    projectile:
    dw 0, 1, Character.SUBZERO_file_6_ptr, 0, 0x1C000000
    dw projectile_main_, 0x80167C04, remove_, remove_, remove_, remove_
    dw 0x80168A14, remove_, 0, 0, 0

    scope fire_: {
        addiu sp, sp, -0x40
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        sw s1, 0x30(sp)
        sw r0, 0x20(sp)
        sw r0, 0x24(sp)
        sw r0, 0x28(sp)
        lw t0, 0x84(a0)
        lw a0, SubZeroIceData.HAND_STRUCT_OFFSET(t0)
        jal 0x800EDF24
        addiu a1, sp, 0x20
        sw r0, 0x28(sp) // gameplay depth
        lw a0, 0x18(sp)
        lw s1, 0x84(a0) // Remix weapon constructor's saved-caller fighter ABI
        li a1, projectile
        addiu a2, sp, 0x20
        jal 0x801655C8
        lui a3, 0x8000
        beqz v0, _end
        nop
        lw t0, 0x84(v0)
        lli t1, SubZeroIceData.PROJECTILE_LIFETIME
        sw t1, 0x268(t0)
        lw t1, 0x18(t0)
        mtc1 t1, f4
        cvt.s.w f4, f4
        li t1, SubZeroIceData.SPEED_BITS
        mtc1 t1, f6
        mul.s f4, f4, f6
        swc1 f4, 0x20(t0)
        sw r0, 0x24(t0)
        sw r0, 0x28(t0)
        _end:
        lw s1, 0x30(sp)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x40
    }
    scope projectile_main_: {
        j 0x80167FE8 // native finite lifetime; no persistent owner/target pointer
        lw a0, 0x84(a0)
    }
    scope remove_: {
        jr ra // native dispatcher destroys once; reflection/absorption stay native
        lli v0, 1
    }
}
