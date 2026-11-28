include "./grabs_data.asm"
// UNINSTALLED DrMundo candidate: qualified common-grab ABI adapted to classic LEFT palm.
// Position follows actual free LEFT-hand10; orientation remains genuine helper29.
// Character-only common grab callbacks. Profile/hidden29 contract stays exact.
// Only native victim physics runs with a temporary left-palm attachment; all
// release/status/death/terrain loaders see the genuine original helper29.
scope DrMundoGrabs {
    OS.align(16)
    // Four private unrendered DObj/FTParts caches, one synchronous anchor per
    // port. DObj90 +FTPartsE0 +owner/busy10 =180 bytes per port,600 total.
    anchor_cache:; fill 0x600
    // a0=captor GObj,a1=genuine29,a2=actual left10 ->v0=private anchor or0.
    // The real native29 basis is normalized by800C9A38. Only its world point
    // is replaced, using real800EDF24 on10, so wrist roll cannot invert victim.
    scope prepare_anchor_: {
        addiu sp,sp,-0x48
        sw ra,0x44(sp)
        sw a0,0x40(sp)
        sw a1,0x3C(sp)
        sw a2,0x38(sp)
        sw r0,0x30(sp)
        beqz a1,_no
        nop
        beqz a2,_no
        nop
        lw t0,0x84(a0)
        beqz t0,_no
        nop
        sw t0,0x34(sp)
        lbu t1,0xD(t0)
        sltiu t2,t1,4
        beqz t2,_no
        nop
        sll t2,t1,8
        sll t1,t1,7
        addu t1,t1,t2
        li t2,anchor_cache
        addu t1,t1,t2
        lw t2,0x170(t1)
        bnez t2,_no // nested same-port service cannot steal this private slot
        nop
        sw t1,0x30(sp)
        lli t2,1
        sw t2,0x170(t1)
        sw t0,0x174(t1)
        sw a0,0x178(t1)
        lw t0,0x24(t0)
        sw t0,0x17C(t1)
        sw a0,4(t1)
        sw t2,0x14(t1) // native DOBJ_PARENT_NULL=1 selects cached world path
        addiu t0,t1,0x90
        sw t0,0x84(t1)
        sw t2,0(t0)
        sb t2,5(t0) // native FTParts full-world cache is valid
        sw a0,0xDC(t0)
        addiu t0,t1,0xE0
        addiu t2,t0,0x40
        _zero:
        sw r0,0(t0)
        addiu t0,t0,4
        bne t0,t2,_zero
        nop
        lui t0,0x3F80
        sw t0,0x11C(t1) // homogeneous1, remaining unused terms0
        addiu a0,t1,0xE0
        jal 0x800C9A38 // actual original29 native orientation, not wrist basis
        lw a1,0x3C(sp)
        jal anchor_token_
        addiu a0,sp,0x30
        beqz v0,_fail
        nop
        lw t0,0x30(sp)
        // Measured actual261face palm center in unscaled hand-local units.
        // The native joint point applies actor TopN/default/optional Size once.
        lui t1,0x428C //70.0
        sw t1,0x110(t0)
        lui t1,0xC180 //-16.0
        sw t1,0x114(t0)
        lui t1,0xC130 //-11.0
        sw t1,0x118(t0)
        addiu a1,t0,0x110
        jal 0x800EDF24 // actual left10 measured palm-local point ->world translation
        lw a0,0x38(sp)
        jal anchor_token_
        addiu a0,sp,0x30
        beqz v0,_fail
        nop
        b _end
        lw v0,0x30(sp)
        _fail:
        lw a0,0x30(sp)
        jal release_anchor_
        lw a1,0x34(sp)
        _no:
        or v0,r0,r0
        _end:
        lw ra,0x44(sp)
        jr ra
        addiu sp,sp,0x48
    }
    // a0=prepare stack+30; exact owner/node/state tokens after each service.
    scope anchor_token_: {
        lw t0,0x10(a0) // original GObj
        lw t1,4(a0) // original FP
        lw t2,0x84(t0)
        bne t2,t1,_no
        nop
        lw t2,4(t1)
        bne t2,t0,_no
        nop
        lw t2,8(t1)
        lli t3,Character.id.DRMUNDO
        bne t2,t3,_no
        nop
        lw t2,0(a0) // private cache
        lw t3,0x170(t2)
        beqz t3,_no
        nop
        lw t3,0x174(t2)
        bne t3,t1,_no
        nop
        lw t3,0x178(t2)
        bne t3,t0,_no
        nop
        lw t3,0x17C(t2)
        lw t2,0x24(t1)
        bne t2,t3,_no
        nop
        lw t2,0x95C(t1)
        lw t3,0xC(a0)
        bne t2,t3,_no
        nop
        lw t2,0x910(t1)
        lw t3,8(a0)
        bne t2,t3,_no
        nop
        jr ra
        lli v0,1
        _no:
        jr ra
        or v0,r0,r0
    }
    // Only the synchronous owner may free the private slot; no actor writes.
    scope release_anchor_: {
        beqz a0,_end
        nop
        lw t0,0x174(a0)
        bne t0,a1,_end
        nop
        sw r0,0x170(a0)
        sw r0,0x174(a0)
        sw r0,0x178(a0)
        sw r0,0x17C(a0)
        _end:
        jr ra
        nop
    }
    // a0=FP, a1=new status. Existing per-character hook, no global code patch.
    scope on_action_changed_: {
        lw t0,8(a0)
        lli t1,Character.id.DRMUNDO
        bne t0,t1,_end
        nop
        lw t0,4(a0)
        beqz t0,_end
        nop
        lw t1,0x84(t0)
        bne t1,a0,_end
        nop
        lli t0,Action.Grab
        bne a1,t0,_pull
        nop
        li t0,grab_main_
        sw t0,0x9D4(a0)
        b _ground
        nop
        _pull:
        lli t0,Action.GrabPull
        bne a1,t0,_wait
        nop
        li t0,pull_main_
        sw t0,0x9D4(a0)
        b _ground
        nop
        _wait:
        lli t0,Action.GrabWait
        bne a1,t0,_throw
        nop
        li t0,wait_interrupt_
        sw t0,0x9D8(a0)
        b _ground
        nop
        _throw:
        addiu t0,a1,-Action.ThrowF
        sltiu t0,t0,2
        beqz t0,_end
        nop
        li t0,throw_main_
        sw t0,0x9D4(a0)
        sw r0,0x17C(a0) // own unused flag0: distinguish valid initial0 from terminal0
        _ground:
        li t0,0x800D8BB4 // authored stationary feet, no inherited Falcon lunge
        sw t0,0x9E0(a0)
        _end:
        jr ra
        nop
    }
    // a0=GObj,a1=expected status, v0=own FP or0. Called before native callbacks.
    scope actor_: {
        lw v0,0x84(a0)
        beqz v0,_no
        nop
        lw t0,4(v0)
        bne t0,a0,_no
        nop
        lw t0,8(v0)
        lli t1,Character.id.DRMUNDO
        bne t0,t1,_no
        nop
        lw t0,0x24(v0)
        beq t0,a1,_end
        nop
        _no:
        or v0,r0,r0
        _end:
        jr ra
        nop
    }
    // a0=GObj. Bounded actual live-list membership before dereferencing actor FP.
    scope live_: {
        lui t0,0x8004
        lw t0,0x66FC(t0)
        lli t1,16
        _loop:
        beqz t0,_no
        nop
        beq t0,a0,_found
        nop
        addiu t1,t1,-1
        beqz t1,_no
        nop
        b _loop
        lw t0,4(t0)
        _found:
        lw t1,0(t0)
        lli t2,0x3E8
        bne t1,t2,_no
        nop
        lw v0,0x84(t0)
        beqz v0,_no
        nop
        lw t1,4(v0)
        beq t1,a0,_end
        nop
        _no:
        or v0,r0,r0
        _end:
        jr ra
        nop
    }
    // a0=victim GObj ->v0=captor FP,v1=victim FP, or0. No writes.
    scope pair_: {
        addiu sp,sp,-0x28
        sw ra,0x20(sp)
        sw a0,0x24(sp)
        jal live_
        nop
        beqz v0,_no
        nop
        sw v0,0x18(sp)
        lw a0,0x844(v0)
        beqz a0,_no
        nop
        jal live_
        nop
        beqz v0,_no
        nop
        lw t0,8(v0)
        lli t1,Character.id.DRMUNDO
        bne t0,t1,_no
        nop
        lw t0,0x24(v0)
        addiu t0,t0,-Action.GrabPull
        sltiu t0,t0,4
        beqz t0,_no
        nop
        lw t0,0x840(v0)
        lw t1,0x24(sp)
        bne t0,t1,_no
        nop
        lw v1,0x18(sp)
        lw t0,0x24(v1)
        addiu t1,t0,-Action.CapturePulled
        sltiu t1,t1,2
        bnez t1,_end
        nop
        addiu t0,t0,-Action.Thrown1
        sltiu t0,t0,3
        bnez t0,_end
        nop
        _no:
        or v0,r0,r0
        or v1,r0,r0
        _end:
        lw a0,0x24(sp)
        lw ra,0x20(sp)
        jr ra
        addiu sp,sp,0x28
    }
    // a0=valid victim. Temporary slot replacement is synchronous and conditional
    // on reciprocal live ownership. Restore only the still-owned temporary slot.
    scope victim_physics_: {
        addiu sp,sp,-0x38
        sw ra,0x30(sp)
        sw a0,0x34(sp)
        sw r0,0x2C(sp)
        jal pair_
        nop
        beqz v0,_end
        nop
        sw v0,0x20(sp)
        lw t0,4(v0)
        sw t0,0x24(sp)
        lw t0,0x95C(v0)
        sw t0,0x28(sp)
        lw t1,0x910(v0)
        beqz t1,_end
        nop
        sw v1,0x1C(sp) // original victim-FP token across synchronous physics
        or a2,t1,r0
        or a1,t0,r0
        jal prepare_anchor_
        lw a0,0x24(sp)
        beqz v0,_end
        nop
        sw v0,0x2C(sp)
        jal pair_
        lw a0,0x34(sp)
        lw t0,0x20(sp)
        bne v0,t0,_release
        nop
        lw t0,0x1C(sp)
        bne v1,t0,_release
        nop
        lw t1,0x2C(sp)
        sw t1,0x95C(v0)
        lw t0,0x24(v1)
        sltiu t0,t0,Action.Thrown1
        beqz t0,_thrown
        nop
        jal 0x8014A6B4 // actual pulled physics, including native CaptureWait transition
        nop
        b _restore
        nop
        _thrown:
        jal 0x8014AB64 // actual matrix/Euler/full world-position native path
        nop
        _restore:
        lw t0,0x20(sp)
        lw t1,0x24(sp)
        lw t2,0x84(t1)
        bne t2,t0,_release
        nop
        lw t2,4(t0)
        bne t2,t1,_release
        nop
        lw t1,0x95C(t0)
        lw t2,0x2C(sp)
        bne t1,t2,_release
        nop
        lw t1,0x28(sp)
        sw t1,0x95C(t0)
        lw t1,0x34(sp)
        lw t1,0x84(t1)
        lw t2,0x1C(sp)
        bne t1,t2,_release // original29 is restored, but never bind a replacement victim
        nop
        jal install_victim_
        lw a0,0x34(sp)
        _release:
        lw a0,0x2C(sp)
        jal release_anchor_
        lw a1,0x20(sp)
        _end:
        lw ra,0x30(sp)
        jr ra
        addiu sp,sp,0x38
    }
    scope install_victim_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        jal pair_
        nop
        beqz v0,_end
        nop
        li t0,victim_physics_
        sw t0,0x9E0(v1)
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
    }
    // Own grab update precedes active10..13 search. Native init may install its
    // defaults after frame0 hook; refresh only this actor's capture callback.
    scope grab_main_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        jal actor_
        lli a1,Action.Grab
        beqz v0,_end
        nop
        li t0,capture_
        sw t0,0x83C(v0)
        jal 0x80149A10 // actual native catch flag/window/end update
        nop
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
    }
    // a0=victim,a1=captor. Native entry runs first using the real enabled29;
    // then the exact held position is updated through the owned hand wrapper.
    scope capture_: {
        addiu sp,sp,-0x30
        sw ra,0x28(sp)
        sw a0,0x2C(sp)
        sw a1,0x24(sp)
        jal live_
        nop
        beqz v0,_end
        nop
        sw v0,0x20(sp) // original victim FP before native capture service
        jal live_
        lw a0,0x24(sp)
        beqz v0,_end
        nop
        sw v0,0x1C(sp) // original captor FP before native capture service
        lw t0,8(v0)
        lli t1,Character.id.DRMUNDO
        bne t0,t1,_end
        nop
        lw t0,0x24(v0)
        lli t1,Action.GrabPull
        bne t0,t1,_end
        nop
        lw t0,0x840(v0)
        lw a0,0x2C(sp)
        bne t0,a0,_end
        nop
        lw t0,0x95C(v0)
        beqz t0,_end
        nop
        jal 0x8014A860 // real native takeover/release, capture ownership/status entry
        lw a1,0x24(sp)
        lw a0,0x24(sp)
        jal actor_token_
        lw a1,0x1C(sp)
        beqz v0,_end
        nop
        lw a0,0x2C(sp)
        lw t0,0x84(a0)
        lw t1,0x20(sp)
        bne t0,t1,_end
        nop
        jal victim_physics_
        nop
        _end:
        lw ra,0x28(sp)
        jr ra
        addiu sp,sp,0x30
    }
    scope pull_main_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        jal actor_
        lli a1,Action.GrabPull
        beqz v0,_end
        nop
        sw v0,0x1C(sp)
        lw a0,0x840(v0)
        jal pair_
        nop
        beqz v0,_abort
        nop
        jal 0x80149EC0 // native pull completion, held wait and victim goto-wait flag
        lw a0,0x18(sp)
        b _end
        nop
        _abort:
        lw a1,0x1C(sp)
        jal abort_actor_
        lw a0,0x18(sp)
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
    }
    scope wait_interrupt_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        jal actor_
        lli a1,Action.GrabWait
        beqz v0,_end
        nop
        sw v0,0x1C(sp)
        lw a0,0x840(v0)
        jal pair_
        nop
        beqz v0,_abort
        nop
        jal 0x80149FCC // actual native wait timer and ordinary F/B input selection
        lw a0,0x18(sp)
        lw a0,0x18(sp)
        jal actor_token_
        lw a1,0x1C(sp)
        beqz v0,_end
        nop
        jal install_victim_
        lw a0,0x840(v0)
        b _end
        nop
        _abort:
        lw a1,0x1C(sp)
        jal abort_actor_
        lw a0,0x18(sp)
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
    }
    // Consume native flag2 exactly once. Attachment physics is finished and29
    // restored before real damage/release/status code, including terminal clocks.
    scope throw_main_: {
        addiu sp,sp,-0x38
        sw ra,0x30(sp)
        sw a0,0x34(sp)
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.DRMUNDO
        bne t1,t2,_end
        nop
        lw t1,0x24(t0)
        addiu t1,t1,-Action.ThrowF
        sltiu t1,t1,2
        beqz t1,_end
        nop
        sw t0,0x24(sp) // original actor-FP token, never replace with a later owner
        jal throw_clock_
        nop
        sw v0,0x1C(sp)
        lw a0,0x34(sp)
        lw t0,0x84(a0)
        lw t1,0x840(t0)
        beqz t1,_no_victim
        nop
        jal pair_
        or a0,t1,r0
        beqz v0,_abort
        nop
        lw t0,0x184(v0)
        beqz t0,_native
        nop
        sw t0,0x28(sp)
        sw a0,0x2C(sp)
        // Native flag1 is unused by our scripts; retain its exact optional flip
        // before deriving the same native release direction.
        lw t0,0x180(v0)
        beqz t0,_physics
        nop
        sw r0,0x180(v0)
        lw t0,0x44(v0)
        subu t0,r0,t0
        sw t0,0x44(v0)
        lwc1 f4,0x60(v0)
        neg.s f4,f4
        swc1 f4,0x60(v0)
        _physics:
        jal victim_physics_
        nop
        lw a0,0x2C(sp)
        jal pair_ // synchronous service must still leave the exact pair owned
        nop
        beqz v0,_abort
        nop
        lw t0,0x24(sp)
        bne v0,t0,_end // a new same-kind FP is also a replacement, not our token
        nop
        lw t0,0x28(sp)
        lli t1,1
        lw a1,0x44(v0)
        bne t0,t1,_direction
        nop
        subu a1,r0,a1
        _direction:
        lw a2,0x24(v0)
        addiu a2,a2,-Action.ThrowB
        sltiu a2,a2,1
        lli a3,1
        jal 0x8014AFD0 // actual native thrown damage, stale/anger, credit and release
        nop
        lw a0,0x34(sp)
        jal actor_token_
        lw a1,0x24(sp)
        beqz v0,_end
        nop
        or t0,v0,r0
        sw r0,0x184(t0)
        sw r0,0x840(t0)
        or a0,t0,r0
        jal 0x800E8098 // native capture-immunity cleanup, not armor
        or a1,r0,r0
        b _native
        nop
        _no_victim:
        lw t1,0x184(t0)
        bnez t1,_abort // real native takeover may clear catch without changing old status
        nop
        _native:
        lw a0,0x34(sp)
        jal actor_token_
        lw a1,0x24(sp)
        beqz v0,_end
        nop
        lw t0,0x1C(sp)
        bltz t0,_end // no release event at initial0: valid startup
        nop
        bnez t0,_finish
        nop
        jal 0x8014A0C0 // native flag/animation exit with release already consumed
        lw a0,0x34(sp)
        b _end
        nop
        _finish:
        lw a0,0x34(sp)
        lw t0,0x84(a0)
        lw t0,0x840(t0)
        beqz t0,_wait
        nop
        jal 0x8014AF2C // true native no-damage pair separation if event never arrived
        nop
        b _end
        nop
        _wait:
        jal 0x800DEE54
        nop
        b _end
        nop
        _abort:
        lw a1,0x24(sp)
        jal abort_actor_
        lw a0,0x34(sp)
        _end:
        lw ra,0x30(sp)
        jr ra
        addiu sp,sp,0x38
    }
    // v0=-1 initial0,0 active,1 finite/terminal. Only our current throw calls it.
    scope throw_clock_: {
        lw t0,0x84(a0)
        lwc1 f4,0x78(a0)
        mtc1 r0,f6
        c.lt.s f4,f6
        nop
        bc1t _ended
        nop
        c.eq.s f4,f6
        nop
        bc1f _positive
        nop
        lw t1,0x17C(t0)
        bnez t1,_ended
        nop
        jr ra
        addiu v0,r0,-1
        _positive:
        lli t1,1
        sw t1,0x17C(t0)
        lw t1,0x24(t0)
        lli t2,Action.ThrowF
        lui t3,0x4230 // authored forward throw44
        beq t1,t2,_compare
        nop
        lui t3,0x4240 // authored back throw48
        _compare:
        mtc1 t3,f6
        c.le.s f6,f4
        nop
        bc1t _ended
        nop
        jr ra
        or v0,r0,r0
        _ended:
        jr ra
        lli v0,1
    }
    // a0=original GObj,a1=original FP token. No writes or native calls on loss.
    scope actor_token_: {
        lw t0,0x84(a0)
        bne t0,a1,_no
        nop
        lw t0,4(a1)
        bne t0,a0,_no
        nop
        lw t0,8(a1)
        lli t1,Character.id.DRMUNDO
        bne t0,t1,_no
        nop
        lw t0,0x24(a1)
        addiu t0,t0,-Action.GrabPull
        sltiu t0,t0,4
        beqz t0,_no
        nop
        jr ra
        or v0,a1,r0
        _no:
        jr ra
        or v0,r0,r0
    }
    // Only this actor's stale latch/link is cleared. Never release a victim now
    // owned by another captor; native takeover/death/map already handles it.
    scope abort_actor_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        sw a1,0x1C(sp)
        jal actor_token_
        nop
        beqz v0,_end
        nop
        or a0,v0,r0
        sw r0,0x184(a0)
        sw r0,0x840(a0)
        jal 0x800E8098
        or a1,r0,r0
        lw a0,0x18(sp)
        jal actor_token_
        lw a1,0x1C(sp)
        beqz v0,_end
        nop
        jal 0x800DEE54
        lw a0,0x18(sp)
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
    }
}
// Fourth native hidden flag explicitly enables existing root29, parent4.
// GrabWait has no descriptor and holds the exact terminal Pull pose.
Character.edit_action_parameters(DRMUNDO,Action.Grab,File.DRMUNDO_ANIM_GRAB,DrMundoGrabsData.grab,0x10000001)
Character.edit_action_parameters(DRMUNDO,Action.GrabPull,File.DRMUNDO_ANIM_GRAB_PULL,DrMundoGrabsData.grab_pull,0x10000001)
Character.edit_action_parameters(DRMUNDO,Action.ThrowF,File.DRMUNDO_ANIM_THROW_F,DrMundoGrabsData.throw_f,0x10000001)
Character.edit_action_parameters(DRMUNDO,Action.ThrowB,File.DRMUNDO_ANIM_THROW_B,DrMundoGrabsData.throw_b,0x10000001)
Character.table_patch_start(on_action_changed,Character.id.DRMUNDO,4)
dw DrMundoGrabs.on_action_changed_
OS.patch_end()
