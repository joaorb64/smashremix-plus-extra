// DeferredLoad.asm
// Stage select: loads the preview model of the stage under the cursor in a low priority thread, so scrolling
// over the stages doesn't wait for the stage file (and its decompression) to load. While it loads, the old
// preview (wallpaper image and model) is hidden so it isn't mistaken for the stage under the cursor. The tiles
// drawn behind the wallpaper stay.
//
// mnMapsMakePreview (0x801333B4) loads the stage's file (mnMapsLoadMapFile) and then builds the wallpaper and
// the model. We take it over: the load is sent to the loader thread, and once it's done a hook at the start of
// mnMapsFuncRun (called every frame) does the rest of mnMapsMakePreview with the loaded file. The loader
// thread has a lower priority than every game thread, so it only runs while they wait.
//
// - The first preview of the screen (called from mnMapsFuncStart) and Random's preview run the original,
//   synchronous code (Random waits for a running load first).
// - If the cursor moves while a file loads, the result is dropped and the newest stage loads (gen counter).
// - Scene changes wait for the loader (syTaskmanSetLoadScene hook): the scene's heaps are freed afterwards.
// - Remix's patches use the stage under the cursor (Stages.get_stage_id_) instead of the argument; the same
//   is done here, and the loader thread's mnMapsLoadMapFile reads it too.

if !{defined __DEFERRED_LOAD__} {
define __DEFERRED_LOAD__()
print "included DeferredLoad.asm\n"

scope DeferredLoad {
    // libultra
    constant OS_SEND_MESG(0x80030000)
    constant OS_RECV_MESG(0x80030210)
    constant OS_CREATE_MESG_QUEUE(0x80034480)
    constant OS_CREATE_THREAD(0x80031E20)
    constant OS_START_THREAD(0x80039190)
    constant OS_SET_THREAD_PRI(0x80034790)
    constant OS_YIELD_THREAD(0x80036310)
    constant OS_RUNNING_THREAD(0x8003D3C0)  // pointer to the running OSThread (priority at 0x4)

    // stage select (mnmaps.c)
    constant LOAD_MAP_FILE(0x80132B84)      // (gkind, heap)
    constant MAKE_WALLPAPER(0x80132D2C)     // (gkind) -> GObj
    constant MAKE_MODEL(0x801331AC)         // (gkind, ground info, heap id)
    constant DESTROY_PREVIEW(0x801332DC)    // (heap id)
    constant SET_CAMERA_POSITION(0x8013390C) // (cobj, gkind)
    constant FUNC_START(0x80134304)
    constant FUNC_START_END(0x8013446C)
    constant HEAP_ID(0x80134C20)
    constant GROUND_INFO(0x80134C10)
    constant PREVIEW_COBJ(0x80134C14)
    constant WALLPAPER_0(0x80134BE4)
    constant WALLPAPER_1(0x80134BE8)
    constant LAYERS_0(0x80134BF0)           // GObj*[4], the model's layers
    constant LAYERS_1(0x80134C00)           // GObj*[4]
    constant MODEL_HEAP_0(0x80134E24)
    constant MODEL_HEAP_1(0x80134E28)

    constant THREAD_ID(0x00A5)
    constant THREAD_PRI(10)                 // game threads are 50 and up, idle is 0
    constant WAIT_PRI(5)                    // priority of a thread waiting for the loader
    constant STACK_SIZE(0x3000)

    // @ Description
    // State: busy = a request is queued or loading, ready = a finished load waits to be used (busy is 0 then),
    // gen = number of preview requests, ld_gen = gen when the load started, want = newest stage id
    OS.align(16)
    thread:
    fill 0x1B0
    OS.align(8)
    req_queue:
    fill 0x18
    req_msgs:
    dw 0
    msg_out:
    dw 0
    created:
    dw 0
    busy:
    dw 0
    ready:
    dw 0
    gen:
    dw 0
    ld_gen:
    dw 0
    ld_gkind:
    dw 0
    ld_heap:
    dw 0
    want:
    dw 0
    OS.align(16)
    stack:
    fill STACK_SIZE
    stack_top:

    // @ Description
    // The loader thread: waits for a request, loads the stage file, clears busy
    thread_main_:
    addiu   sp, sp, -0x0030
    sw      ra, 0x002C(sp)
    _loop:
    li      a0, req_queue
    li      a1, msg_out
    jal     OS_RECV_MESG                    // wait for a request
    lli     a2, 0x0001                      // OS_MESG_BLOCK
    li      t0, ld_gkind
    lw      a0, 0x0000(t0)
    li      t0, ld_heap
    lw      a1, 0x0000(t0)
    jal     LOAD_MAP_FILE
    nop

    li      t0, ready
    lli     t1, 0x0001
    sw      t1, 0x0000(t0)                  // ready first, then not busy
    li      t0, busy
    sw      r0, 0x0000(t0)
    b       _loop
    nop

    // @ Description
    // Creates the loader thread the first time
    create_thread_: {
        li      t0, created
        lw      t1, 0x0000(t0)
        bnez    t1, _return
        nop
        lli     t1, 0x0001
        sw      t1, 0x0000(t0)

        addiu   sp, sp, -0x0028
        sw      ra, 0x0024(sp)
        li      a0, req_queue
        li      a1, req_msgs
        jal     OS_CREATE_MESG_QUEUE
        lli     a2, 0x0001
        li      a0, thread
        lli     a1, THREAD_ID
        li      a2, thread_main_
        or      a3, r0, r0
        li      t0, stack_top - 0x10
        sw      t0, 0x0010(sp)              // stack
        lli     t0, THREAD_PRI
        jal     OS_CREATE_THREAD
        sw      t0, 0x0014(sp)              // priority
        li      a0, thread
        jal     OS_START_THREAD
        nop
        lw      ra, 0x0024(sp)
        addiu   sp, sp, 0x0028
        _return:
        jr      ra
        nop
    }

    // @ Description
    // Sends a request for the stage id in a0 to the loader thread (it must not be busy)
    start_load_: {
        addiu   sp, sp, -0x0020
        sw      ra, 0x001C(sp)
        li      t0, ld_gkind
        sw      a0, 0x0000(t0)
        li      t0, gen
        lw      t1, 0x0000(t0)
        li      t0, ld_gen
        sw      t1, 0x0000(t0)
        li      t0, ready
        sw      r0, 0x0000(t0)
        li      t0, busy
        lli     t1, 0x0001
        sw      t1, 0x0000(t0)

        li      t0, HEAP_ID
        lw      t0, 0x0000(t0)              // the heap not showing the current preview
        li      t1, MODEL_HEAP_1
        beqz    t0, _heap_picked
        nop
        li      t1, MODEL_HEAP_0
        _heap_picked:
        lw      t1, 0x0000(t1)
        li      t0, ld_heap
        sw      t1, 0x0000(t0)

        li      a0, req_queue
        or      a1, r0, r0
        jal     OS_SEND_MESG
        or      a2, r0, r0                  // OS_MESG_NOBLOCK
        lw      ra, 0x001C(sp)
        addiu   sp, sp, 0x0020
        jr      ra
        nop
    }

    // @ Description
    // Waits until the loader is idle and drops its result. The waiter's priority is lowered under the loader's
    // so it gets to run.
    wait_idle_: {
        addiu   sp, sp, -0x0020
        sw      ra, 0x001C(sp)
        sw      s0, 0x0018(sp)
        li      t0, OS_RUNNING_THREAD
        lw      t0, 0x0000(t0)
        li      t1, thread
        beq     t0, t1, _done               // the loader itself
        nop
        li      t0, busy
        lw      t0, 0x0000(t0)
        beqz    t0, _done
        nop
        li      t0, OS_RUNNING_THREAD
        lw      t0, 0x0000(t0)
        lw      s0, 0x0004(t0)              // s0 = our priority
        or      a0, r0, r0
        jal     OS_SET_THREAD_PRI
        lli     a1, WAIT_PRI
        _spin:
        li      t0, busy
        lw      t0, 0x0000(t0)
        beqz    t0, _restore
        nop
        jal     OS_YIELD_THREAD
        nop
        b       _spin
        nop
        _restore:
        or      a0, r0, r0
        jal     OS_SET_THREAD_PRI
        or      a1, s0, r0
        _done:
        lw      s0, 0x0018(sp)
        lw      ra, 0x001C(sp)
        addiu   sp, sp, 0x0020
        jr      ra
        nop
    }

    // @ Description
    // The rest of mnMapsMakePreview for the stage id in a0, once its file is loaded
    finish_preview_: {
        addiu   sp, sp, -0x0020
        sw      ra, 0x001C(sp)
        sw      s0, 0x0018(sp)
        or      s0, a0, r0
        jal     MAKE_WALLPAPER
        or      a0, s0, r0
        li      t0, HEAP_ID
        lw      t0, 0x0000(t0)
        li      t1, WALLPAPER_1
        beqz    t0, _wall_picked
        nop
        li      t1, WALLPAPER_0
        _wall_picked:
        sw      v0, 0x0000(t1)

        lli     at, 0x00DE
        beq     s0, at, _destroy            // Random has no model
        nop
        or      a0, s0, r0
        li      a1, GROUND_INFO
        lw      a1, 0x0000(a1)
        li      a2, HEAP_ID
        jal     MAKE_MODEL
        lw      a2, 0x0000(a2)
        li      a0, PREVIEW_COBJ
        lw      a0, 0x0000(a0)
        or      a1, s0, r0
        sltiu   at, s0, Stages.id.MUSHROOM_KINGDOM + 1
        beqzl   at, pc() + 8                // as Remix's random_fix_2_: non vanilla stages use Peach's Castle
        lli     a1, Stages.id.PEACHS_CASTLE
        jal     SET_CAMERA_POSITION
        nop

        _destroy:
        li      s0, HEAP_ID
        jal     DESTROY_PREVIEW
        lw      a0, 0x0000(s0)
        lw      t0, 0x0000(s0)
        xori    t0, t0, 0x0001
        sw      t0, 0x0000(s0)
        lw      s0, 0x0018(sp)
        lw      ra, 0x001C(sp)
        addiu   sp, sp, 0x0020
        jr      ra
        nop
    }


    // @ Description
    // Hides the preview on screen (wallpaper image and model). It's destroyed as usual once the new one is made.
    scope hide_preview_: {
        li      t0, HEAP_ID
        lw      t0, 0x0000(t0)              // the heap mnMapsDestroyPreview is called with next
        li      t1, LAYERS_0
        li      t4, WALLPAPER_0
        beqz    t0, _picked
        nop
        li      t1, LAYERS_1
        li      t4, WALLPAPER_1
        _picked:
        addiu   t2, t1, 0x0010              // end of the array
        lli     t3, 0x0001                  // GOBJ_FLAG_HIDDEN
        lw      t0, 0x0000(t4)
        beqz    t0, _loop                   // no wallpaper
        nop
        lw      t0, 0x0074(t0)              // gobj->obj: the first SObj (tiles), the image is the last one
        _find_image:
        lw      t4, 0x0008(t0)              // sobj->next
        bnezl   t4, _find_image
        or      t0, t4, r0
        lhu     t4, 0x0024(t0)              // sobj->sprite.attr
        ori     t4, t4, 0x0004              // SP_HIDDEN
        sh      t4, 0x0024(t0)
        _loop:
        lw      t0, 0x0000(t1)
        beqz    t0, _next                   // no layer
        addiu   t1, t1, 0x0004
        sw      t3, 0x007C(t0)              // gobj->flags
        _next:
        bne     t1, t2, _loop
        nop
        jr      ra
        nop
    }

    // @ Description
    // mnMapsMakePreview
    scope make_preview_: {
        OS.patch_start(0x0014EF24, 0x801333B4)
        j       make_preview_
        nop
        OS.patch_end()

        // (the patch replaced addiu sp, sp, -0x20 ; sw s0, 0x18(sp))
        li      t0, FUNC_START
        sltu    t1, ra, t0                  // t1 = 1 if ra < mnMapsFuncStart
        bnez    t1, _async                  // called from mnMapsFuncRun
        nop
        li      t0, FUNC_START_END
        sltu    t1, ra, t0                  // t1 = 1 if ra inside mnMapsFuncStart
        bnez    t1, _sync                   // the first preview of the screen
        nop

        _async:
        addiu   sp, sp, -0x0028
        sw      ra, 0x0024(sp)
        sw      a0, 0x0020(sp)
        jal     Stages.get_stage_id_        // v0 = stage id under the cursor
        nop
        lli     at, 0x00DE
        beq     v0, at, _random
        nop
        sw      v0, 0x001C(sp)
        jal     hide_preview_
        nop
        jal     create_thread_
        nop
        li      t0, gen
        lw      t1, 0x0000(t0)
        addiu   t1, t1, 0x0001
        sw      t1, 0x0000(t0)
        lw      v0, 0x001C(sp)
        li      t0, want
        sw      v0, 0x0000(t0)
        li      t0, busy
        lw      t0, 0x0000(t0)
        bnez    t0, _return                 // loading: the result is dropped and this stage loads after it
        nop
        jal     start_load_
        or      a0, v0, r0
        _return:
        lw      ra, 0x0024(sp)
        addiu   sp, sp, 0x0028
        jr      ra
        nop

        _random:
        jal     wait_idle_
        nop
        li      t0, ready
        sw      r0, 0x0000(t0)              // drop the result
        lw      ra, 0x0024(sp)
        lw      a0, 0x0020(sp)
        addiu   sp, sp, 0x0028

        _sync:
        li      t0, ready
        sw      r0, 0x0000(t0)
        addiu   sp, sp, -0x0020             // original line 1
        sw      s0, 0x0018(sp)              // original line 2
        j       0x801333BC                  // original line 3 is Remix's random_fix_1_
        nop
    }

    // @ Description
    // Start of mnMapsFuncRun (every frame): uses a finished load, or starts the newest one if the cursor moved
    scope poll_: {
        OS.patch_start(0x0014F8F0, 0x80133D80)
        j       poll_
        nop
        OS.patch_end()

        // (the patch replaced lui v1, 0x8013 ; addiu v1, v1, 0x4C24)
        li      t0, busy
        lw      t1, 0x0000(t0)
        bnez    t1, _original
        nop
        li      t0, ready
        lw      t1, 0x0000(t0)
        beqz    t1, _original
        nop
        addiu   sp, sp, -0x0020
        sw      ra, 0x001C(sp)
        sw      a0, 0x0018(sp)
        sw      r0, 0x0000(t0)              // ready = 0
        li      t0, gen
        lw      t0, 0x0000(t0)
        li      t1, ld_gen
        lw      t1, 0x0000(t1)
        bne     t0, t1, _stale
        nop
        li      t0, ld_gkind
        jal     finish_preview_
        lw      a0, 0x0000(t0)
        b       _restore
        nop
        _stale:
        li      t0, want
        jal     start_load_
        lw      a0, 0x0000(t0)
        _restore:
        lw      a0, 0x0018(sp)
        lw      ra, 0x001C(sp)
        addiu   sp, sp, 0x0020

        _original:
        lui     v1, 0x8013                  // original line 1
        addiu   v1, v1, 0x4C24              // original line 2
        j       0x80133D88
        nop
    }

    // @ Description
    // syTaskmanSetLoadScene: the scene's heaps are freed after this, so the loader has to be done
    scope load_scene_: {
        OS.patch_start(0x00006874, 0x80005C74)
        j       load_scene_
        nop
        OS.patch_end()

        // (the patch replaced addiu t6, r0, 1 ; lui at, 0x8004)
        addiu   sp, sp, -0x0018
        sw      ra, 0x0014(sp)
        jal     wait_idle_
        nop
        li      t0, ready
        sw      r0, 0x0000(t0)
        lw      ra, 0x0014(sp)
        addiu   sp, sp, 0x0018

        _original:
        addiu   t6, r0, 0x0001              // original line 1
        lui     at, 0x8004                  // original line 2
        j       0x80005C7C
        nop
    }
}

}
