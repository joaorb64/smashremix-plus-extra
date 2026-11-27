"""Original finite basketball kit runtime, generated only for reviewed stages.

Queue markers describe fresh-input request windows, not immediate pose cuts.
Jab transitions wait for an owned terminal event at the exact neutral source
endpoint. No shared engine code, old pass/dunk implementation or physics is
rewritten. This module has not itself established native acceptance.
"""


def runtime_source():
    return r'''// Original Smash basketball acting; no extracted Hangtime motion.
// Character.on_action_changed: a0=FP,a1=new action,a2=previous action.
// Captured callback ABI: main9D4, accessory9D8, interrupt9DC, physics9E0,map9E4.
scope RodmanKit {
    constant QUEUED(0x17C)
    constant END_READY(0x180)
    constant STARTED(0x184)

    // Preserve the old initializer and custom foreign draw hooks. Installing
    // this outer delegate first lets the old native-only replacement leave it.
    scope initial_script_: {
        lw t0,4(v1)
        beqz t0,_continue
        nop
        lw t1,0x84(t0)
        bne t1,v1,_continue
        nop
        lw t1,8(v1)
        lli t2,Character.id.RODMAN
        bne t1,t2,_continue
        nop
        lw t1,0x2C(t0)
        li t2,0x800F293C
        beq t1,t2,_install
        li t2,RodmanBasketball.display_
        bne t1,t2,_continue
        nop
        _install:
        li t1,display_
        sw t1,0x2C(t0)
        _continue:
        j RodmanBasketball.initial_script_
        nop
    }

    // No persistent pointers/caches. Check reciprocal identity before writes.
    scope actor_: {
        lw v0,0x84(a0)
        beqz v0,_no
        nop
        lw t0,4(v0)
        bne t0,a0,_no
        nop
        lw t0,8(v0)
        lli t1,Character.id.RODMAN
        bne t0,t1,_no
        nop
        jr ra
        nop
        _no:
        jr ra
        or v0,r0,r0
    }

    // v0=1 only for the five actual owned states; no range includes pass/dunk.
    scope is_active_: {
        lli t0,0xBE
        beq a1,t0,_yes
        lli t0,0xBF
        beq a1,t0,_yes
        lli t0,0xDC
        beq a1,t0,_yes
        lli t0,0xE6
        beq a1,t0,_yes
        lli t0,0xE9
        beq a1,t0,_yes
        nop
        jr ra
        or v0,r0,r0
        _yes:
        jr ra
        lli v0,1
    }

    scope on_action_changed_: {
        addiu sp,sp,-0x28
        sw ra,0x24(sp)
        sw a0,0x18(sp)
        sw a1,0x1C(sp)
        sw a2,0x20(sp)
        lw t0,8(a0)
        lli t1,Character.id.RODMAN
        bne t0,t1,_end
        nop
        lw t0,4(a0)
        beqz t0,_end
        nop
        lw t1,0x84(t0)
        bne t1,a0,_end
        nop
        // Unrelated new statuses own their freshly loaded motion flags.
        // No late cleanup writes are made through the old status here.
        jal is_active_
        lw a1,0x1C(sp)
        beqz v0,_end
        lw a0,0x18(sp)
        sw r0,QUEUED(a0)
        sw r0,STARTED(a0)
        sw r0,END_READY(a0)
        li t0,main_
        sw t0,0x9D4(a0)
        lw t1,0x1C(sp)
        sltiu t2,t1,0xE0
        beqz t2,_box
        nop
        li t0,queue_interrupt_
        sw t0,0x9DC(a0)
        li t0,0x800D8BB4
        sw t0,0x9E0(a0)
        li t0,0x800DDF44
        b _end
        sw t0,0x9E4(a0)
        _box:
        sw r0,0x9DC(a0)
        li t0,box_physics_
        sw t0,0x9E0(a0)
        li t0,box_collision_
        sw t0,0x9E4(a0)
        _end:
        lw ra,0x24(sp)
        jr ra
        addiu sp,sp,0x28
    }

    scope box_ground_: {
        j initial_
        lli a1,0xE6
    }
    scope box_air_: {
        j initial_
        lli a1,0xE9
    }
    // The ordinary native setter/body loader is authoritative. No second
    // manual frame-zero parser call, SetAir impulse or jump-byte write.
    scope initial_: {
        addiu sp,sp,-0x28
        sw ra,0x24(sp)
        sw a0,0x18(sp)
        sw a1,0x1C(sp)
        jal actor_
        nop
        beqz v0,_end
        nop
        lw a0,0x18(sp)
        lw a1,0x1C(sp)
        or a2,r0,r0
        lui a3,0x3F80
        jal 0x800E6F24
        sw r0,0x10(sp)
        _end:
        lw ra,0x24(sp)
        jr ra
        addiu sp,sp,0x28
    }

    // ftMainProcUpdateInterrupt executes main BEFORE interrupt. A request
    // made at17/21 is retained for main18/22; a new press at18/22 is too late.
    scope queue_interrupt_: {
        addiu sp,sp,-0x28
        sw ra,0x24(sp)
        sw a0,0x18(sp)
        jal actor_
        nop
        beqz v0,_end
        sw v0,0x1C(sp)
        lw t0,0x24(v0)
        lli t1,0xBE
        bne t0,t1,_second
        lli t1,0xBF
        // Retain Jab1's measured independent interrupt provider. If it takes
        // a status, its old/new owner must be checked again before queuing.
        jal 0x80149E24
        nop
        bnez v0,_end
        nop
        lw a0,0x18(sp)
        jal actor_
        nop
        lw t0,0x1C(sp)
        bne v0,t0,_end
        nop
        beqz v0,_end
        nop
        lw t0,0x24(v0)
        lli t1,0xBE
        bne t0,t1,_end
        lli t2,9
        b _window
        lli t3,17
        _second:
        bne t0,t1,_end
        lli t2,11
        lli t3,21
        _window:
        lw t0,0x14C(v0)
        bnez t0,_end
        nop
        lw a0,0x18(sp)
        lwc1 f4,0x78(a0)
        mtc1 t2,f6
        cvt.s.w f6,f6
        c.le.s f6,f4
        nop
        bc1f _end
        nop
        mtc1 t3,f6
        cvt.s.w f6,f6
        c.le.s f4,f6
        nop
        bc1f _end
        nop
        lhu t0,0x1BE(v0) // actual fresh-press bits, never held-only bits
        lhu t1,0x1B4(v0) // actual native per-player A mask
        and t0,t0,t1
        beqz t0,_end
        nop
        lli t0,1
        sw t0,QUEUED(v0)
        _end:
        lw ra,0x24(sp)
        or v0,r0,r0
        jr ra
        addiu sp,sp,0x28
    }

    scope main_: {
        addiu sp,sp,-0x28
        sw ra,0x24(sp)
        sw a0,0x18(sp)
        jal actor_
        nop
        beqz v0,_end
        sw v0,0x1C(sp)
        lw a1,0x24(v0)
        jal is_active_
        nop
        beqz v0,_end
        lw t4,0x1C(sp)
        lw t0,END_READY(t4)
        bnez t0,_complete
        nop
        lw a0,0x18(sp)
        lwc1 f4,0x78(a0)
        mtc1 r0,f6
        c.lt.s f6,f4
        nop
        bc1f _not_positive
        nop
        lli t0,1
        b _end
        sw t0,STARTED(t4)
        _not_positive:
        c.lt.s f4,f6
        nop
        bc1t _fallback
        nop
        lw t0,STARTED(t4)
        beqz t0,_end // initial0 is a valid pose, not terminal completion
        nop
        b _fallback // malformed missing terminal event: finish, never chain
        nop
        _complete:
        lw t0,QUEUED(t4)
        beqz t0,_fallback
        nop
        lw t0,0x14C(t4)
        bnez t0,_fallback
        nop
        lw t0,0x24(t4)
        lli t1,0xBE
        beq t0,t1,_next
        lli a1,0xBF
        lli t1,0xBF
        bne t0,t1,_fallback
        lli a1,0xDC
        _next:
        sw r0,QUEUED(t4) // consume before native service/repeated callbacks
        lw a0,0x18(sp)
        or a2,r0,r0
        lui a3,0x3F80
        jal 0x800E6F24
        sw r0,0x10(sp)
        b _end // do not write through a stale FP after native SetStatus
        nop
        _fallback:
        lw a0,0x18(sp)
        // Choose the two measured native finite helpers explicitly by GA.
        jal finish_
        nop
        _end:
        lw ra,0x24(sp)
        jr ra
        addiu sp,sp,0x28
    }

    // All inherited rapid/FalconKick reserved rows get harmless parameters
    // and this guarded ordinary finish, so stale direct entries cannot kick.
    scope inactive_main_: {
        addiu sp,sp,-0x18
        sw ra,0x14(sp)
        jal actor_
        nop
        beqz v0,_end
        nop
        lw t0,0x24(v0)
        addiu t1,t0,-0xDD
        sltiu t1,t1,3
        bnez t1,_finish
        lli t1,0xE7
        beq t0,t1,_finish
        lli t1,0xE8
        beq t0,t1,_finish
        lli t1,0xEA
        bne t0,t1,_end
        nop
        _finish:
        lw t0,0x14C(v0)
        bnez t0,_air
        nop
        jal 0x8013E1C8 // defensive reserved row leaves immediately, not after44
        nop
        b _end
        nop
        _air:
        jal 0x8013F9E0
        nop
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x18
    }

    scope finish_: {
        lw t0,0x84(a0)
        lw t0,0x14C(t0)
        bnez t0,_air
        nop
        j 0x800D94C4 // native finite predicate -> actual Wait8013E1C8
        nop
        _air:
        j 0x800D94E8 // native finite predicate -> actual Fall8013F9E0
        nop
    }

    scope box_collision_: {
        addiu sp,sp,-0x20
        sw ra,0x1C(sp)
        sw a0,0x18(sp)
        jal box_actor_
        nop
        beqz v0,_end
        nop
        lw t0,0x14C(v0)
        bnez t0,_air
        nop
        li a1,box_depart_
        lw a0,0x18(sp)
        lw ra,0x1C(sp)
        addiu sp,sp,0x20
        j 0x800DDDDC
        nop
        _air:
        li a1,box_land_
        lw a0,0x18(sp)
        lw ra,0x1C(sp)
        addiu sp,sp,0x20
        j 0x800DE6E4
        nop
        _end:
        lw ra,0x1C(sp)
        jr ra
        addiu sp,sp,0x20
    }

    scope box_actor_: {
        addiu sp,sp,-0x18
        sw ra,0x14(sp)
        jal actor_
        nop
        beqz v0,_end
        nop
        lw t0,0x24(v0)
        lli t1,0xE6
        beq t0,t1,_end
        lli t1,0xE9
        beq t0,t1,_end
        nop
        or v0,r0,r0
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x18
    }

    scope box_physics_: {
        addiu sp,sp,-0x20
        sw ra,0x1C(sp)
        sw a0,0x18(sp)
        jal box_actor_
        nop
        beqz v0,_end
        nop
        lw a0,0x18(sp)
        lw ra,0x1C(sp)
        addiu sp,sp,0x20
        j RodmanBasketball.physics_
        nop
        _end:
        lw ra,0x1C(sp)
        jr ra
        addiu sp,sp,0x20
    }

    scope box_land_: {
        addiu sp,sp,-0x18
        sw ra,0x14(sp)
        jal box_actor_
        nop
        beqz v0,_end
        nop
        or a0,v0,r0
        lw ra,0x14(sp)
        addiu sp,sp,0x18
        j 0x800DEE98 // real ordinary landing; only native byte148 reset
        nop
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x18
    }

    // Ordinary SetAir writes jump byte1. Preserve any already consumed count
    // above1 after this actual service; do not refund a second used jump.
    // Genuine ground/ledge service remains allowed to reset the jump byte.
    scope box_depart_: {
        addiu sp,sp,-0x28
        sw ra,0x24(sp)
        sw a0,0x18(sp)
        jal actor_
        nop
        beqz v0,_end
        sw v0,0x1C(sp)
        lw t0,0x24(v0)
        lli t1,0xE6
        beq t0,t1,_active
        lli t1,0xE9
        bne t0,t1,_end
        nop
        _active:
        lbu t0,0x148(v0)
        sw t0,0x20(sp)
        jal 0x800DEEC8
        or a0,v0,r0
        lw a0,0x18(sp)
        jal actor_
        nop
        lw t0,0x1C(sp)
        bne v0,t0,_end
        nop
        beqz v0,_end
        nop
        lw t0,0x24(v0)
        lli t1,0xE6
        beq t0,t1,_restore
        lli t1,0xE9
        bne t0,t1,_end
        nop
        _restore:
        lw t0,0x14C(v0)
        beqz t0,_end
        nop
        lbu t0,0x148(v0)
        lw t1,0x20(sp)
        sltu t0,t0,t1
        beqz t0,_end
        nop
        sb t1,0x148(v0)
        _end:
        lw ra,0x24(sp)
        jr ra
        addiu sp,sp,0x28
    }

    // Synchronous phase-only held-ball substitution. All old pass/dunk draws
    // delegate unchanged; this layer never creates/releases a projectile.
    scope display_: {
        addiu sp,sp,-0x38
        sw ra,0x34(sp)
        sw a0,0x18(sp)
        jal actor_
        nop
        beqz v0,_native
        sw v0,0x1C(sp)
        lw t0,0x24(v0)
        lli t1,0xE6
        beq t0,t1,_box
        lli t1,0xE9
        bne t0,t1,_old
        nop
        _box:
        lwc1 f4,0x78(a0)
        lli t0,2
        mtc1 t0,f6
        cvt.s.w f6,f6
        c.le.s f6,f4
        nop
        bc1f _native
        lli t0,30
        mtc1 t0,f6
        cvt.s.w f6,f6
        c.lt.s f4,f6
        nop
        bc1f _native
        nop
        lw t0,0x928(v0)
        beqz t0,_native
        nop
        li t1,Character.RODMAN_file_4_ptr
        lw t1,0(t1)
        beqz t1,_native
        nop
        li t2,RodmanMovesData.HELD_BALL_DISPLAY
        addu t1,t1,t2
        sw t0,0x20(sp)
        lw t2,0x50(t0)
        sw t2,0x24(sp)
        sw t1,0x28(sp)
        sw t1,0x50(t0)
        jal 0x800F293C
        lw a0,0x18(sp)
        lw a0,0x18(sp)
        jal actor_
        nop
        lw t0,0x1C(sp)
        bne v0,t0,_end
        nop
        beqz v0,_end
        nop
        lw t0,0x20(sp)
        lw t1,0x928(v0)
        bne t0,t1,_end
        nop
        lw t1,0x50(t0)
        lw t2,0x28(sp)
        bne t1,t2,_end
        nop
        lw t1,0x24(sp)
        b _end
        sw t1,0x50(t0)
        _old:
        jal RodmanBasketball.display_
        lw a0,0x18(sp)
        b _end
        nop
        _native:
        jal 0x800F293C
        lw a0,0x18(sp)
        _end:
        lw ra,0x34(sp)
        jr ra
        addiu sp,sp,0x38
    }
}
'''.encode('ascii')
