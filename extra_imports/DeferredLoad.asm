// DeferredLoad.asm
// VS character select: a character that isn't loaded yet is fetched and decompressed into a buffer by the loader
// thread while the old preview is hidden. Then the preview fighter is made as usual, and the game's own load copies
// those files from the buffer instead of decompressing them (see "VS character select" below).
//
// The training, 1P game and bonus (BTT/BTP) character selects do the same with their own slots and functions.
//
// Stage select: loads the preview model of the stage under the cursor in a low priority thread, so scrolling
// over the stages doesn't wait for the stage file (and its decompression) to load. While it loads, the old
// preview (wallpaper image and model) is hidden so it isn't mistaken for the stage under the cursor, and the
// stage's icon is shown in its place. The tiles drawn behind the wallpaper stay.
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

// With the deferred_loading build option off, main.asm defines __SYNC_LOADING__: no hooks are installed (the
// screens load as in Remix) and only the routines the decoders call are left.

if {defined __SYNC_LOADING__} {
define __DEFERRED_LOAD__()              // skips the rest of this file
print "included DeferredLoad.asm (deferred loading off)\n"

scope DeferredLoad {
    // syDmaReadRom
    scope read_rom_: {
        j       0x80002CA0
        nop
    }

    // v0 = 0: no file is ever decompressed ahead of time
    scope take_staged_: {
        jr      ra
        or      v0, r0, r0
    }
}
}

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
    li      t0, css_state
    lw      t0, 0x0000(t0)
    lli     t1, 0x0001
    bne     t0, t1, _stage
    nop
    jal     css_job_
    nop
    li      t0, css_state
    lli     t1, 0x0002
    sw      t1, 0x0000(t0)                  // done
    li      t0, busy
    sw      r0, 0x0000(t0)
    b       _loop
    nop
    _stage:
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
        li      a0, dma_queue
        li      a1, dma_msgs
        jal     OS_CREATE_MESG_QUEUE
        lli     a2, 0x0001
        li      a0, slice_queue
        li      a1, slice_msgs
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
    // Hides the preview on screen (wallpaper image and model) and shows the icon of the stage under the cursor
    // in its place. It's all destroyed as usual once the new preview is made.
    scope hide_preview_: {
        constant TEXTURE_INIT(0x800CCFDC)   // (GObj, sprite) -> new SObj
        constant ICON_SCALE(0x4000)         // 2.0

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
        _loop:
        lw      t0, 0x0000(t1)
        beqz    t0, _next                   // no layer
        addiu   t1, t1, 0x0004
        sw      t3, 0x007C(t0)              // gobj->flags
        _next:
        bne     t1, t2, _loop
        nop

        lw      t1, 0x0000(t4)              // t1 = wallpaper GObj
        beqz    t1, _return                 // no wallpaper
        nop
        lw      t0, 0x0074(t1)              // gobj->obj: the first SObj (tiles), then the image, then our icon
        or      t5, r0, r0                  // t5 = previous SObj
        _find_last:
        lw      t4, 0x0008(t0)              // sobj->next
        beqz    t4, _found_last
        nop
        or      t5, t0, r0
        b       _find_last
        or      t0, t4, r0
        _found_last:
        or      t6, r0, r0                  // t6 = icon SObj (0 = not made yet)
        beqz    t5, _hide_image
        nop
        lhu     t4, 0x0024(t5)              // sobj->sprite.attr
        andi    t4, t4, 0x0004              // SP_HIDDEN: only the image is hidden, so the last one is our icon
        beqz    t4, _hide_image
        nop
        or      t6, t0, r0
        or      t0, t5, r0                  // t0 = image SObj
        _hide_image:
        lhu     t4, 0x0024(t0)
        ori     t4, t4, 0x0004              // SP_HIDDEN
        sh      t4, 0x0024(t0)

        addiu   sp, sp, -0x0050
        sw      ra, 0x0044(sp)
        sw      t0, 0x0040(sp)              // image SObj
        sw      t6, 0x003C(sp)              // icon SObj
        sw      t1, 0x0038(sp)              // wallpaper GObj

        jal     Stages.get_index_           // v0 = cursor position on the page
        nop
        li      t0, Stages.image_table_pointer
        lw      t0, 0x0000(t0)
        sll     v0, v0, 0x0002
        addu    t0, t0, v0
        lw      a1, 0x0000(t0)              // a1 = the stage's icon sprite
        beqz    a1, _done
        lw      v0, 0x003C(sp)              // v0 = icon SObj
        beqz    v0, _make
        nop

        // the cursor moved again: give the icon SObj the new sprite
        addiu   t0, v0, 0x0010              // sobj->sprite
        addiu   t1, a1, 0x0044              // end of the Sprite struct
        _copy:
        lw      t2, 0x0000(a1)
        addiu   a1, a1, 0x0004
        sw      t2, 0x0000(t0)
        bne     a1, t1, _copy
        addiu   t0, t0, 0x0004
        b       _place
        nop

        _make:
        jal     TEXTURE_INIT
        lw      a0, 0x0038(sp)

        _place:
        lli     t0, 0x0201                  // SP_TRANSPARENT | SP_TEXSHUF
        sh      t0, 0x0024(v0)              // attr
        addiu   t0, r0, -0x0001
        sw      t0, 0x0028(v0)              // color
        lui     t0, ICON_SCALE
        sw      t0, 0x0018(v0)              // scale x
        sw      t0, 0x001C(v0)              // scale y

        // center it where the image was
        lw      t1, 0x0040(sp)              // image SObj
        mtc1    t0, f16                     // icon scale
        lui     t0, 0x3F00
        mtc1    t0, f18                     // 0.5

        lh      t0, 0x0014(t1)              // image width
        mtc1    t0, f4
        cvt.s.w f4, f4
        lwc1    f6, 0x0018(t1)              // image scale x
        mul.s   f4, f4, f6
        lh      t0, 0x0014(v0)              // icon width
        mtc1    t0, f8
        cvt.s.w f8, f8
        mul.s   f8, f8, f16
        sub.s   f4, f4, f8
        mul.s   f4, f4, f18
        lwc1    f6, 0x0058(t1)              // image x
        add.s   f4, f4, f6
        swc1    f4, 0x0058(v0)

        lh      t0, 0x0016(t1)              // image height
        mtc1    t0, f4
        cvt.s.w f4, f4
        lwc1    f6, 0x001C(t1)              // image scale y
        mul.s   f4, f4, f6
        lh      t0, 0x0016(v0)              // icon height
        mtc1    t0, f8
        cvt.s.w f8, f8
        mul.s   f8, f8, f16
        sub.s   f4, f4, f8
        mul.s   f4, f4, f18
        lwc1    f6, 0x005C(t1)              // image y
        add.s   f4, f4, f6
        swc1    f4, 0x005C(v0)

        _done:
        lw      ra, 0x0044(sp)
        addiu   sp, sp, 0x0050
        _return:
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
        li      t0, css_cancel
        lli     t1, 0x0001
        sw      t1, 0x0000(t0)              // don't load the rest of a character
        jal     wait_idle_
        nop
        li      t0, ready
        sw      r0, 0x0000(t0)
        // the buffer is freed with the scene
        li      t0, css_state
        sw      r0, 0x0000(t0)
        li      t0, css_count
        sw      r0, 0x0000(t0)
        li      t0, css_buffer
        sw      r0, 0x0000(t0)
        li      t0, pend
        addiu   t1, r0, -0x0001
        sw      t1, 0x0000(t0)
        sw      t1, 0x0004(t0)
        sw      t1, 0x0008(t0)
        sw      t1, 0x000C(t0)
        lw      ra, 0x0014(sp)
        addiu   sp, sp, 0x0018

        _original:
        addiu   t6, r0, 0x0001              // original line 1
        lui     at, 0x8004                  // original line 2
        j       0x80005C7C
        nop
    }

    // ------------------------------------------------------------------------------------------------------------
    // Character selects
    //
    // The loader thread only reads and decompresses: it uses its own DMA message queue, never allocates and never
    // writes the game's file loading state. mnPlayersVSMakeFighter, mnPlayersVSFuncRun and the rest stay on the
    // game's thread.
    // - mnPlayersVSMakeFighter, called for a character that isn't loaded: the port is marked pending instead.
    // - Each frame: once the character's files are in the buffer, make the fighter.
    // - Building a fighter takes a few frames' worth of time even when it's loaded, so at most one is built per
    //   frame: the other ports stay pending until their turn.
    // - While a port is pending, its old (hidden) fighter isn't updated or given the new character's costume.
    // - The game thread can be busy for the whole frame on this screen, so while a load runs it also sleeps for
    //   LOAD_SLICE each frame, which is when the loader is sure to run.

    constant SY_DMA_READ_ROM(0x80002CA0)
    constant SY_DMA_READ_VPK0(0x80003690)
    constant OS_EPI_START_DMA(0x80034300)
    constant OS_INVAL_DCACHE(0x80034530)
    constant ROM_HANDLE(0x80045040)
    constant SY_TASKMAN_MALLOC(0x80004980)
    constant LB(0x800D62E0)                 // lbReloc: 0x0 table, 0x8 data, 0x18 loaded count, 0x20 loaded list
    constant FT_DATA(0x80116E10)
    constant VS_UPDATE_FIGHTER(0x80136128)
    constant VS_UPDATE_FIGHTER_END(0x801361F8)
    constant INIT_ALL_PARTS(0x800E9248)     // ftParamInitAllParts(gobj, costume, shade)
    constant BONUS_GET_COSTUME(0x80133F5C)  // mnPlayers1PBonusGetCostume(fkind, button)
    constant MAKE_STOCK_1P(0x8013419C)      // mnPlayers1PGameMakeStock(stocks, fkind)
    constant STOCKS_1P(0x80138FB8)
    constant STOCK_GOBJ_1P(0x80138FC0)
    constant STAGE_SIZE(0x00020000)         // files of one character; what doesn't fit loads as usual
    constant MAX_STAGED(16)
    constant MAX_IDS(64)
    constant OS_SET_TIMER(0x80037D10)       // (timer, pad, countdown hi, lo, interval hi, lo, queue, message)
    constant LOAD_SLICE(140625)              // 3 ms in CPU count cycles

    // What each screen needs: player slots, slot size (0: one slot, whatever the port), fkind offset
    // (costume follows it, the fighter is always at 0x8), pkind offset (-1: none), make fighter function
    screen_vs:; dw 0x8013BA88, 0xBC, 0x48, 0x84, 0x80134A8C
    screen_training:; dw 0x80138558, 0xB8, 0x48, 0x80, 0x801337BC
    screen_1p:; dw 0x80138EE8, 0, 0x20, -1, 0x80135060
    screen_bonus:; dw 0x80137648, 0, 0x20, -1, 0x80134108
    screen:; dw screen_vs                   // the one the pending ports belong to, set when one is deferred

    made:; dw 0                             // a fighter was built this frame
    keep:; dw 0                             // a port is waiting its turn for the files in the buffer

    OS.align(8)
    slice_timer:; fill 0x20
    slice_queue:; fill 0x18
    slice_msgs:; dw 0

    css_state:; dw 0                        // 0 idle, 1 loading, 2 loaded
    css_fkind:; dw 0                        // the character being loaded
    css_cancel:; dw 0
    css_count:; dw 0                        // entries in staged
    css_used:; dw 0                         // bytes used in the buffer
    css_buffer:; dw 0
    css_ids_count:; dw 0
    pend:; dw -1, -1, -1, -1                // character each port waits for
    staged:; fill MAX_STAGED * 0x10         // ROM address, RAM address, size
    css_ids:; fill MAX_IDS * 4
    dma_queue:; fill 0x18
    dma_msgs:; dw 0
    OS.align(16)
    entry_buffer:; fill 0x20                // two file table entries
    header_buffer:; fill 0x10

    // @ Description
    // syDmaReadRom for the decoders (LZ4.asm, APL.asm, Shrinkler.asm): the loader thread can't share the game's
    // message queue, so it has its own. Small pieces, so the game's reads (audio) don't wait long.
    // a0 = ROM address, a1 = RAM address, a2 = size
    scope read_rom_: {
        li      t0, OS_RUNNING_THREAD
        lw      t0, 0x0000(t0)
        li      t1, thread
        beq     t0, t1, _loader
        nop
        j       SY_DMA_READ_ROM
        nop

        _loader:
        addiu   sp, sp, -0x0050
        sw      ra, 0x001C(sp)
        sw      s0, 0x0040(sp)
        sw      s1, 0x0044(sp)
        sw      s2, 0x0048(sp)
        or      s0, a0, r0                  // s0 = ROM
        or      s1, a1, r0                  // s1 = RAM
        or      s2, a2, r0                  // s2 = size left
        or      a0, a1, r0
        jal     OS_INVAL_DCACHE
        or      a1, a2, r0
        _loop:
        blez    s2, _end
        sltiu   t0, s2, 0x1001
        bnez    t0, _size                   // the rest
        or      t1, s2, r0
        lli     t1, 0x1000
        _size:
        sw      r0, 0x0020(sp)              // OSIoMesg: type, priority, status
        li      t0, dma_queue
        sw      t0, 0x0024(sp)              // return queue
        sw      s1, 0x0028(sp)              // RAM
        sw      s0, 0x002C(sp)              // ROM
        sw      t1, 0x0030(sp)              // size
        sw      r0, 0x0034(sp)
        addu    s0, s0, t1
        addu    s1, s1, t1
        subu    s2, s2, t1
        li      a0, ROM_HANDLE
        lw      a0, 0x0000(a0)
        addiu   a1, sp, 0x0020
        jal     OS_EPI_START_DMA
        or      a2, r0, r0                  // OS_READ
        li      a0, dma_queue
        or      a1, r0, r0
        jal     OS_RECV_MESG
        lli     a2, 0x0001                  // OS_MESG_BLOCK
        b       _loop
        nop
        _end:
        lw      s2, 0x0048(sp)
        lw      s1, 0x0044(sp)
        lw      s0, 0x0040(sp)
        lw      ra, 0x001C(sp)
        jr      ra
        addiu   sp, sp, 0x0050
    }

    // @ Description
    // Called by the decompression hook (LZ4.asm): if the file is in the buffer, copy it out.
    // a0 = ROM address, a1 = destination. Returns v0 = 1 if copied. Uses no stack (animation threads).
    scope take_staged_: {
        li      t0, css_count
        lw      t0, 0x0000(t0)
        beqz    t0, _none
        nop
        li      t1, OS_RUNNING_THREAD
        lw      t1, 0x0000(t1)
        li      t2, thread
        beq     t1, t2, _none
        nop
        li      t1, staged
        _loop:
        lw      t2, 0x0000(t1)
        beq     t2, a0, _found
        addiu   t0, t0, -0x0001
        bnez    t0, _loop
        addiu   t1, t1, 0x0010
        _none:
        jr      ra
        or      v0, r0, r0
        _found:
        lw      t2, 0x0004(t1)              // source
        lw      t3, 0x0008(t1)              // size
        addu    t3, t2, t3                  // end
        or      t4, a1, r0
        _copy:
        lw      t5, 0x0000(t2)
        lw      t6, 0x0004(t2)
        lw      t7, 0x0008(t2)
        lw      t8, 0x000C(t2)
        addiu   t2, t2, 0x0010
        sw      t5, 0x0000(t4)
        sw      t6, 0x0004(t4)
        sw      t7, 0x0008(t4)
        sw      t8, 0x000C(t4)
        sltu    t5, t2, t3
        bnez    t5, _copy
        addiu   t4, t4, 0x0010
        jr      ra
        lli     v0, 0x0001
    }

    // @ Description
    // Loader thread: reads and decompresses the files of character css_fkind into the buffer: its main file and
    // everything it references that isn't loaded, like lbRelocLoadAndRelocFile does.
    scope css_job_: {
        // s0 = next id index, s1 = file's address in the buffer, s2 = extern reloc offset,
        // s3 = ROM address of the next extern id, s4 = file data ROM address, s5 = file size
        addiu   sp, sp, -0x0038
        sw      ra, 0x0034(sp)
        sw      s0, 0x0010(sp)
        sw      s1, 0x0014(sp)
        sw      s2, 0x0018(sp)
        sw      s3, 0x001C(sp)
        sw      s4, 0x0020(sp)
        sw      s5, 0x0024(sp)

        li      t0, css_fkind
        lw      t0, 0x0000(t0)
        sll     t0, t0, 0x0002
        li      t1, FT_DATA
        addu    t1, t1, t0
        lw      t1, 0x0000(t1)
        lw      t1, 0x0000(t1)              // main file id
        li      t2, css_ids
        sw      t1, 0x0000(t2)
        li      t2, css_ids_count
        lli     t1, 0x0001
        sw      t1, 0x0000(t2)
        or      s0, r0, r0

        _file:
        li      t0, css_cancel
        lw      t0, 0x0000(t0)
        bnez    t0, _end
        nop
        li      t0, css_ids_count
        lw      t0, 0x0000(t0)
        sltu    t0, s0, t0
        beqz    t0, _end
        sll     t0, s0, 0x0002
        li      t1, css_ids
        addu    t1, t1, t0
        lw      t1, 0x0000(t1)              // t1 = file id
        addiu   s0, s0, 0x0001

        // skip if already loaded
        li      t0, LB
        lw      t2, 0x0018(t0)              // count
        lw      t3, 0x0020(t0)              // list of (id, address)
        _loaded_loop:
        blez    t2, _not_loaded
        nop
        lw      t4, 0x0000(t3)
        beq     t4, t1, _file
        addiu   t2, t2, -0x0001
        b       _loaded_loop
        addiu   t3, t3, 0x0008
        _not_loaded:

        // its table entry, and the next one
        sll     t2, t1, 0x0001
        addu    t2, t2, t1
        sll     t2, t2, 0x0002              // id * 12
        lw      a0, 0x0000(t0)
        addu    a0, a0, t2
        li      a1, entry_buffer
        jal     read_rom_
        lli     a2, 0x0018
        li      t0, entry_buffer
        lw      t1, 0x0000(t0)
        sll     s4, t1, 0x0001
        srl     s4, s4, 0x0001              // data offset
        li      t2, LB
        lw      t2, 0x0008(t2)
        addu    s4, s4, t2                  // data ROM address
        lhu     t3, 0x0006(t0)
        sll     t3, t3, 0x0002
        addu    s3, s4, t3                  // extern ids follow the data
        lhu     s2, 0x0008(t0)
        lhu     s5, 0x000A(t0)
        sll     s5, s5, 0x0002              // size

        // the character select reads the main file's extern ids from another list
        lli     t3, 0x0001
        bne     s0, t3, _size
        nop
        li      t3, css_fkind
        lw      t3, 0x0000(t3)
        sll     t3, t3, 0x0002
        li      t4, CharacterSelect.alt_req_table
        addu    t4, t4, t3
        lw      t4, 0x0000(t4)
        bnezl   t4, _size
        or      s3, t4, r0

        _size:
        li      t0, css_used
        lw      t0, 0x0000(t0)
        addiu   t2, s5, 0x000F
        srl     t2, t2, 0x0004
        sll     t2, t2, 0x0004
        addu    t2, t0, t2                  // used after this file
        li      t3, STAGE_SIZE
        sltu    t3, t3, t2
        bnez    t3, _file                   // doesn't fit
        nop
        li      t3, css_buffer
        lw      s1, 0x0000(t3)
        addu    s1, s1, t0

        li      t0, entry_buffer
        lw      t0, 0x0000(t0)
        bltz    t0, _compressed
        nop
        // stored raw: read it only to see what it references (the game reads it again itself)
        li      t0, 0xFFFF
        beq     s2, t0, _file
        or      a0, s4, r0
        or      a1, s1, r0
        jal     read_rom_
        or      a2, s5, r0
        b       _externs
        nop

        _compressed:
        li      t0, css_count
        lw      t0, 0x0000(t0)
        sltiu   t0, t0, MAX_STAGED
        beqz    t0, _file
        or      a0, s4, r0
        li      a1, header_buffer
        jal     read_rom_
        lli     a2, 0x0010
        li      t0, header_buffer
        lw      t0, 0x0000(t0)
        li      t1, 0x6C7A3420              // "lz4 "
        beq     t0, t1, _decode
        nop
        li      t1, 0x73687220              // "shr "
        beq     t0, t1, _decode
        nop
        li      t1, 0x61706C20              // "apl "
        beq     t0, t1, _decode
        nop
        li      t1, 0x61706C62              // "aplb"
        bne     t0, t1, _file               // VPK0: its decoder uses globals, leave it to the game
        nop
        _decode:
        or      a0, s4, r0
        jal     SY_DMA_READ_VPK0
        or      a1, s1, r0

        li      t0, css_count
        lw      t1, 0x0000(t0)
        sll     t2, t1, 0x0004
        li      t3, staged
        addu    t3, t3, t2
        sw      s4, 0x0000(t3)
        sw      s1, 0x0004(t3)
        sw      s5, 0x0008(t3)
        addiu   t1, t1, 0x0001
        sw      t1, 0x0000(t0)              // count last
        li      t0, css_used
        lw      t1, 0x0000(t0)
        addiu   t2, s5, 0x000F
        srl     t2, t2, 0x0004
        sll     t2, t2, 0x0004
        addu    t1, t1, t2
        sw      t1, 0x0000(t0)

        // queue the files it references
        _externs:
        li      t0, 0xFFFF
        beq     s2, t0, _file
        sll     t0, s2, 0x0002
        addu    t0, s1, t0
        lhu     s2, 0x0000(t0)              // next in the chain
        or      a0, s3, r0
        li      a1, header_buffer
        jal     read_rom_
        lli     a2, 0x0002
        addiu   s3, s3, 0x0002
        li      t0, header_buffer
        lhu     t0, 0x0000(t0)              // referenced id
        li      t1, css_ids
        li      t2, css_ids_count
        lw      t3, 0x0000(t2)
        _search:
        beqz    t3, _add
        nop
        lw      t4, 0x0000(t1)
        beq     t4, t0, _externs            // already queued
        addiu   t3, t3, -0x0001
        b       _search
        addiu   t1, t1, 0x0004
        _add:
        lw      t3, 0x0000(t2)
        sltiu   t4, t3, MAX_IDS
        beqz    t4, _externs
        nop
        sw      t0, 0x0000(t1)
        addiu   t3, t3, 0x0001
        b       _externs
        sw      t3, 0x0000(t2)

        _end:
        lw      s5, 0x0024(sp)
        lw      s4, 0x0020(sp)
        lw      s3, 0x001C(sp)
        lw      s2, 0x0018(sp)
        lw      s1, 0x0014(sp)
        lw      s0, 0x0010(sp)
        lw      ra, 0x0034(sp)
        jr      ra
        addiu   sp, sp, 0x0038
    }

    // @ Description
    // v0 = 1 if character a0's files are loaded (or there's nothing to wait for). Uses t0 only.
    scope is_loaded_: {
        sll     t0, a0, 0x0002
        lui     v0, 0x8011
        addu    t0, v0, t0
        lw      t0, 0x6E10(t0)
        beqz    t0, _yes
        nop
        lw      t0, 0x0028(t0)
        beqz    t0, _yes
        nop
        lw      t0, 0x0000(t0)
        jr      ra
        sltu    v0, r0, t0
        _yes:
        jr      ra
        lli     v0, 0x0001
    }

    // @ Description
    // Start of mnPlayersVSMakeFighter(gobj, port, fkind, costume)
    scope make_fighter_: {
        OS.patch_start(0x00132D0C, 0x80134A8C)
        j       make_fighter_
        nop
        OS.patch_end()

        // only defer calls from mnPlayersVSUpdateFighter (the screen's first fighters load right away)
        li      t0, VS_UPDATE_FIGHTER
        sltu    t1, ra, t0
        bnez    t1, _original
        nop
        li      t0, VS_UPDATE_FIGHTER_END
        sltu    t1, ra, t0
        beqz    t1, _original
        lli     t0, Character.id.NONE
        beq     a2, t0, _original
        nop

        addiu   sp, sp, -0x0020
        sw      ra, 0x001C(sp)
        sw      a0, 0x0010(sp)
        jal     is_loaded_
        or      a0, a2, r0
        lw      a0, 0x0010(sp)
        li      t0, pend
        sll     t1, a1, 0x0002
        addu    t0, t0, t1
        beqz    v0, _defer                  // not loaded
        nop
        li      t1, made
        lw      t1, 0x0000(t1)
        bnez    t1, _defer                  // loaded, but another was built this frame
        nop
        _now:
        li      t1, made
        lli     t2, 0x0001
        sw      t2, 0x0000(t1)
        addiu   t1, r0, -0x0001
        sw      t1, 0x0000(t0)              // not pending
        lw      a0, 0x0010(sp)
        lw      ra, 0x001C(sp)
        b       _original
        addiu   sp, sp, 0x0020

        _defer:
        li      t1, screen
        li      t2, screen_vs
        sw      t2, 0x0000(t1)
        jal     defer_
        nop
        lw      ra, 0x001C(sp)
        jr      ra
        addiu   sp, sp, 0x0020

        _original:
        addiu   sp, sp, -0x0068             // original line 1
        lui     t7, 0x8011                  // original line 2
        j       0x80134A94
        nop
    }

    // @ Description
    // Marks port a1 as waiting for character a2 with costume a3, and hides its old fighter a0.
    // t0 = address of the port's pend entry. Uses t0 - t2.
    scope defer_: {
        sw      a2, 0x0000(t0)
        li      t2, screen
        lw      t2, 0x0000(t2)
        lw      t0, 0x0004(t2)              // slot size
        multu   a1, t0
        mflo    t0
        lw      t1, 0x0000(t2)
        addu    t1, t1, t0                  // t1 = slot
        lw      t2, 0x0008(t2)
        addu    t1, t1, t2                  // t1 = &slot.fkind
        sw      a3, 0x0004(t1)              // costume, as the make function would
        lli     t1, 0x0001                  // GOBJ_FLAG_HIDDEN
        bnezl   a0, pc() + 8                // the port may not have a fighter yet
        sw      t1, 0x007C(a0)
        jr      ra
        nop
    }

    // @ Description
    // Start of mnPlayers1PTrainingMakeFighter(gobj, port, fkind, ...), as make_fighter_
    scope training_make_fighter_: {
        OS.patch_start(0x00142D9C, 0x801337BC)
        j       training_make_fighter_
        nop
        OS.patch_end()

        // only defer calls from the screen's UpdateFighter
        li      t0, 0x80133E30
        sltu    t1, ra, t0
        bnez    t1, _original
        nop
        li      t0, 0x80133ED8
        sltu    t1, ra, t0
        beqz    t1, _original
        lli     t0, Character.id.NONE
        beq     a2, t0, _original
        nop

        addiu   sp, sp, -0x0028
        sw      ra, 0x0024(sp)
        sw      a0, 0x0010(sp)
        jal     is_loaded_
        or      a0, a2, r0
        lw      a0, 0x0010(sp)
        li      t0, pend
        sll     t1, a1, 0x0002
        addu    t0, t0, t1
        beqz    v0, _defer                  // not loaded
        nop
        li      t1, made
        lw      t1, 0x0000(t1)
        bnez    t1, _defer                  // loaded, but another was built this frame
        nop
        li      t1, made
        lli     t2, 0x0001
        sw      t2, 0x0000(t1)
        addiu   t1, r0, -0x0001
        sw      t1, 0x0000(t0)              // not pending
        lw      ra, 0x0024(sp)
        b       _original
        addiu   sp, sp, 0x0028

        _defer:
        li      t1, screen
        li      t2, screen_training
        sw      t2, 0x0000(t1)
        jal     defer_
        nop
        lw      ra, 0x0024(sp)
        jr      ra
        addiu   sp, sp, 0x0028

        _original:
        OS.copy_segment(0x00142D9C, 0x8)    // the two replaced instructions
        j       0x801337BC + 0x8
        nop
    }

    // @ Description
    // Start of mnPlayers1PGameMakeFighter(gobj, port, fkind, ...), as make_fighter_
    scope game_1p_make_fighter_: {
        OS.patch_start(0x0013D260, 0x80135060)
        j       game_1p_make_fighter_
        nop
        OS.patch_end()

        // only defer calls from the screen's UpdateFighter
        li      t0, game_1p_update_fighter_
        sltu    t1, ra, t0
        bnez    t1, _original
        nop
        li      t0, game_1p_update_end
        sltu    t1, ra, t0
        beqz    t1, _original
        lli     t0, Character.id.NONE
        beq     a2, t0, _original
        nop

        addiu   sp, sp, -0x0028
        sw      ra, 0x0024(sp)
        sw      a0, 0x0010(sp)
        jal     is_loaded_
        or      a0, a2, r0
        lw      a0, 0x0010(sp)
        li      t0, pend
        sll     t1, a1, 0x0002
        addu    t0, t0, t1
        beqz    v0, _defer                  // not loaded
        nop
        li      t1, made
        lw      t1, 0x0000(t1)
        bnez    t1, _defer                  // loaded, but another was built this frame
        nop
        li      t1, made
        lli     t2, 0x0001
        sw      t2, 0x0000(t1)
        addiu   t1, r0, -0x0001
        sw      t1, 0x0000(t0)              // not pending
        lw      ra, 0x0024(sp)
        b       _original
        addiu   sp, sp, 0x0028

        _defer:
        li      t1, screen
        li      t2, screen_1p
        sw      t2, 0x0000(t1)
        jal     defer_
        nop
        lw      ra, 0x0024(sp)
        jr      ra
        addiu   sp, sp, 0x0028

        _original:
        OS.copy_segment(0x0013D260, 0x8)    // the two replaced instructions
        j       0x80135060 + 0x8
        nop
    }

    // @ Description
    // Start of mnPlayers1PBonusMakeFighter(gobj, port, fkind, ...), as make_fighter_
    scope bonus_make_fighter_: {
        OS.patch_start(0x0014A138, 0x80134108)
        j       bonus_make_fighter_
        nop
        OS.patch_end()

        // only defer calls from the screen's UpdateFighter
        li      t0, bonus_update_fighter_
        sltu    t1, ra, t0
        bnez    t1, _original
        nop
        li      t0, bonus_update_end
        sltu    t1, ra, t0
        beqz    t1, _original
        lli     t0, Character.id.NONE
        beq     a2, t0, _original
        nop

        addiu   sp, sp, -0x0028
        sw      ra, 0x0024(sp)
        sw      a0, 0x0010(sp)
        jal     is_loaded_
        or      a0, a2, r0
        lw      a0, 0x0010(sp)
        li      t0, pend
        sll     t1, a1, 0x0002
        addu    t0, t0, t1
        beqz    v0, _defer                  // not loaded
        nop
        li      t1, made
        lw      t1, 0x0000(t1)
        bnez    t1, _defer                  // loaded, but another was built this frame
        nop
        li      t1, made
        lli     t2, 0x0001
        sw      t2, 0x0000(t1)
        addiu   t1, r0, -0x0001
        sw      t1, 0x0000(t0)              // not pending
        lw      ra, 0x0024(sp)
        b       _original
        addiu   sp, sp, 0x0028

        _defer:
        li      t1, screen
        li      t2, screen_bonus
        sw      t2, 0x0000(t1)
        // the bonus make function has no costume argument: defer_ stores the default one
        sw      a1, 0x0014(sp)
        sw      a2, 0x0018(sp)
        sw      t0, 0x0020(sp)
        or      a0, a2, r0
        jal     BONUS_GET_COSTUME
        or      a1, r0, r0
        or      a3, v0, r0
        lw      t0, 0x0020(sp)
        lw      a2, 0x0018(sp)
        lw      a1, 0x0014(sp)
        lw      a0, 0x0010(sp)
        jal     defer_
        nop
        lw      ra, 0x0024(sp)
        jr      ra
        addiu   sp, sp, 0x0028

        _original:
        OS.copy_segment(0x0014A138, 0x8)    // the two replaced instructions
        j       0x80134108 + 0x8
        nop
    }

    // @ Description
    // mnPlayers1PGameUpdateFighter(port), replaced: the original uses the fighter right after making it, but a
    // port's first one may still be loading
    scope game_1p_update_fighter_: {
        OS.patch_start(0x0013DA04, 0x80135804)
        j       game_1p_update_fighter_
        nop
        OS.patch_end()

        addiu   sp, sp, -0x0020
        sw      ra, 0x001C(sp)
        sw      a0, 0x0018(sp)              // port
        li      t0, 0x80138EE8              // t0 = slot
        lw      t1, 0x0020(t0)              // fkind
        lli     t2, Character.id.NONE
        bne     t1, t2, _make
        lw      t1, 0x002C(t0)              // is_selected
        bnez    t1, _make
        lw      t1, 0x0008(t0)              // fighter
        lli     t2, 0x0001                  // GOBJ_FLAG_HIDDEN
        bnezl   t1, pc() + 8
        sw      t2, 0x007C(t1)
        OS.read_word(STOCKS_1P, a0)
        li      t0, 0x80138EE8
        jal     MAKE_STOCK_1P
        lw      a1, 0x0020(t0)
        jal     0x80134B3C                  // mnPlayers1PGameMakeFighterRecord
        nop
        b       _end
        nop

        _make:
        li      t0, 0x80138EE8
        lw      a0, 0x0020(t0)
        jal     0x80134EC0                  // mnPlayers1PGameGetFreeCostume(fkind, port 0)
        or      a1, r0, r0
        or      a3, v0, r0
        li      t0, 0x80138EE8
        lw      a2, 0x0020(t0)              // fkind
        lw      a0, 0x0008(t0)              // fighter, 0 if none yet
        jal     0x80135060
        lw      a1, 0x0018(sp)              // port
        OS.read_word(STOCKS_1P, a0)
        li      t0, 0x80138EE8
        jal     MAKE_STOCK_1P
        lw      a1, 0x0020(t0)
        jal     0x80134B3C                  // mnPlayers1PGameMakeFighterRecord
        nop
        lw      t0, 0x0018(sp)
        sll     t0, t0, 0x0002
        li      t1, pend
        addu    t1, t1, t0
        lw      t1, 0x0000(t1)
        li      t0, 0x80138EE8
        bgez    t1, _status                 // still loading: stays hidden
        lw      t1, 0x0008(t0)
        bnezl   t1, pc() + 8
        sw      r0, 0x007C(t1)              // shown
        _status:
        sw      r0, 0x005C(t0)              // is_status_selected

        _end:
        lw      ra, 0x001C(sp)
        jr      ra
        addiu   sp, sp, 0x0020
    }
    game_1p_update_end:

    // @ Description
    // mnPlayers1PBonusUpdateFighter(port), replaced: the original uses the fighter right after making it, but a
    // port's first one may still be loading
    scope bonus_update_fighter_: {
        OS.patch_start(0x0014A79C, 0x8013476C)
        j       bonus_update_fighter_
        nop
        OS.patch_end()

        addiu   sp, sp, -0x0020
        sw      ra, 0x001C(sp)
        sw      a0, 0x0018(sp)              // port
        li      t0, 0x80137648              // t0 = slot
        lw      t1, 0x0020(t0)              // fkind
        lli     t2, Character.id.NONE
        bne     t1, t2, _make
        lw      t1, 0x002C(t0)              // is_selected
        bnez    t1, _make
        lw      t1, 0x0008(t0)              // fighter
        lli     t2, 0x0001                  // GOBJ_FLAG_HIDDEN
        bnezl   t1, pc() + 8
        sw      t2, 0x007C(t1)
        jal     0x80133BCC                  // mnPlayers1PBonusMakeHiScore
        nop
        b       _end
        nop

        _make:
        li      t0, 0x80137648
        lw      a2, 0x0020(t0)              // fkind
        lw      a0, 0x0008(t0)              // fighter, 0 if none yet
        jal     0x80134108
        lw      a1, 0x0018(sp)              // port
        jal     0x80133BCC                  // mnPlayers1PBonusMakeHiScore
        nop
        lw      t0, 0x0018(sp)
        sll     t0, t0, 0x0002
        li      t1, pend
        addu    t1, t1, t0
        lw      t1, 0x0000(t1)
        li      t0, 0x80137648
        bgez    t1, _status                 // still loading: stays hidden
        lw      t1, 0x0008(t0)
        bnezl   t1, pc() + 8
        sw      r0, 0x007C(t1)              // shown
        _status:
        sw      r0, 0x005C(t0)              // is_status_selected

        _end:
        lw      ra, 0x001C(sp)
        jr      ra
        addiu   sp, sp, 0x0020
    }
    bonus_update_end:

    // @ Description
    // mnPlayers1PGameMakeStock(stocks, fkind) reads the fighter: generic icons while there is none
    scope game_1p_make_stock_: {
        OS.patch_start(0x0013C39C, 0x8013419C)
        j       game_1p_make_stock_
        nop
        OS.patch_end()

        OS.read_word(0x80138EF0, t0)        // t0 = fighter
        bnez    t0, _original
        nop
        lli     a1, Character.id.NONE
        _original:
        OS.copy_segment(0x0013C39C, 0x8)    // the two replaced instructions
        j       MAKE_STOCK_1P + 0x8
        nop
    }

    // @ Description
    // Start of mnPlayersVSFuncRun (every frame)
    scope css_poll_: {
        OS.patch_start(0x00138BA0, 0x8013A920)
        j       css_poll_
        nop
        OS.patch_end()

        addiu   sp, sp, -0x0018
        sw      ra, 0x0014(sp)
        jal     css_frame_
        nop
        lw      ra, 0x0014(sp)
        addiu   sp, sp, 0x0018

        addiu   sp, sp, -0x0020             // original line 1
        sw      s0, 0x0018(sp)              // original line 2
        j       0x8013A928
        nop
    }

    // @ Description
    // Start of mnPlayers1PTrainingFuncRun (every frame)
    scope training_poll_: {
        OS.patch_start(0x00146CE0, 0x80137700)
        j       training_poll_
        nop
        OS.patch_end()

        addiu   sp, sp, -0x0018
        sw      ra, 0x0014(sp)
        jal     css_frame_
        nop
        lw      ra, 0x0014(sp)
        addiu   sp, sp, 0x0018

        OS.copy_segment(0x00146CE0, 0x8)    // the two replaced instructions
        j       0x80137700 + 0x8
        nop
    }

    // @ Description
    // Start of mnPlayers1PGameFuncRun (every frame)
    scope game_1p_poll_: {
        OS.patch_start(0x001401CC, 0x80137FCC)
        j       game_1p_poll_
        nop
        OS.patch_end()

        addiu   sp, sp, -0x0018
        sw      ra, 0x0014(sp)
        jal     css_frame_
        nop
        lw      ra, 0x0014(sp)
        addiu   sp, sp, 0x0018

        OS.copy_segment(0x001401CC, 0x8)    // the two replaced instructions
        j       0x80137FCC + 0x8
        nop
    }

    // @ Description
    // Start of mnPlayers1PBonusFuncRun (every frame)
    scope bonus_poll_: {
        OS.patch_start(0x0014CA00, 0x801369D0)
        j       bonus_poll_
        nop
        OS.patch_end()

        addiu   sp, sp, -0x0018
        sw      ra, 0x0014(sp)
        jal     css_frame_
        nop
        lw      ra, 0x0014(sp)
        addiu   sp, sp, 0x0018

        OS.copy_segment(0x0014CA00, 0x8)    // the two replaced instructions
        j       0x801369D0 + 0x8
        nop
    }

    // @ Description
    // Every frame: builds pending fighters and runs the loads. Keeps a0.
    scope css_frame_: {
        addiu   sp, sp, -0x0030
        sw      ra, 0x002C(sp)
        sw      a0, 0x0028(sp)
        sw      s0, 0x0024(sp)
        sw      s1, 0x0020(sp)
        sw      s2, 0x001C(sp)

        // make one fighter that can be made, forget ports that moved on
        li      t0, made
        sw      r0, 0x0000(t0)
        li      t0, keep
        sw      r0, 0x0000(t0)
        or      s0, r0, r0                  // port
        _port_loop:
        li      t0, pend
        sll     t1, s0, 0x0002
        addu    t0, t0, t1
        lw      s2, 0x0000(t0)              // s2 = awaited character
        bltz    s2, _port_next
        li      t3, screen
        lw      t3, 0x0000(t3)
        lw      t0, 0x0004(t3)              // slot size
        multu   s0, t0
        mflo    t0
        lw      s1, 0x0000(t3)
        addu    s1, s1, t0                  // s1 = slot
        lw      t0, 0x0008(t3)
        addu    t0, s1, t0
        lw      t1, 0x0000(t0)              // fkind
        bne     t1, s2, _drop
        lw      t0, 0x000C(t3)              // pkind offset
        bltz    t0, _hide
        addu    t0, s1, t0
        lw      t1, 0x0000(t0)              // pkind
        lli     t2, 0x0002                  // none
        beq     t1, t2, _drop
        nop
        _hide:
        lw      t0, 0x0008(s1)              // old fighter: keep it hidden (some callers show it again)
        lli     t1, 0x0001                  // GOBJ_FLAG_HIDDEN
        bnezl   t0, pc() + 8
        sw      t1, 0x007C(t0)
        // 1P's stock icons are still the old fighter's: hidden until build_ redoes them
        li      t0, screen_1p
        bne     t3, t0, _stock_done
        nop
        OS.read_word(STOCK_GOBJ_1P, t0)
        bnezl   t0, pc() + 8
        sw      t1, 0x007C(t0)
        _stock_done:
        li      t0, css_state
        lw      t0, 0x0000(t0)
        lli     t1, 0x0002
        bne     t0, t1, _check
        nop
        li      t0, css_fkind
        lw      t0, 0x0000(t0)
        beq     t0, s2, _make
        _check:
        nop
        jal     is_loaded_
        or      a0, s2, r0
        beqz    v0, _port_next
        nop
        _make:
        li      t0, made
        lw      t0, 0x0000(t0)
        beqz    t0, _turn
        nop
        li      t0, css_fkind
        lw      t0, 0x0000(t0)
        bne     t0, s2, _port_next          // next frame
        nop
        li      t0, keep
        lli     t1, 0x0001
        b       _port_next
        sw      t1, 0x0000(t0)
        _turn:
        or      a0, s0, r0
        jal     build_
        nop
        // Tag Team cached the queue slot's stock icon from the fighter: skipped until now
        li      t0, screen
        lw      t0, 0x0000(t0)
        li      t1, screen_vs
        bne     t0, t1, _port_next
        nop
        OS.read_word(VsRemixMenu.vs_mode_flag, t0)
        lli     t1, VsRemixMenu.mode.TAG_TEAM
        bne     t0, t1, _port_next
        nop
        or      a0, s1, r0                  // port's panel
        jal     TagTeam.css.update_slot_
        or      a1, s0, r0                  // port
        b       _port_next
        nop
        _drop:
        li      t0, pend
        sll     t1, s0, 0x0002
        addu    t0, t0, t1
        addiu   t1, r0, -0x0001
        sw      t1, 0x0000(t0)
        _port_next:
        addiu   s0, s0, 0x0001
        sltiu   t0, s0, 0x0004
        bnez    t0, _port_loop
        nop

        // the loaded files have been used
        li      t0, css_state
        lw      t1, 0x0000(t0)
        lli     t2, 0x0002
        bne     t1, t2, _start
        nop
        li      t1, keep
        lw      t1, 0x0000(t1)
        bnez    t1, _start                  // still needed
        nop
        sw      r0, 0x0000(t0)
        li      t0, css_count
        sw      r0, 0x0000(t0)

        // start the next load, or cancel one nobody waits for
        _start:
        li      t0, pend
        lli     t1, 0x0004
        addiu   s2, r0, -0x0001             // s2 = first awaited character
        lli     s0, 0x0000                  // s0 = 1 if the one loading is awaited
        li      t4, css_fkind
        lw      t4, 0x0000(t4)
        _find:
        lw      t2, 0x0000(t0)
        bltz    t2, _find_next
        nop
        bltzl   s2, _same
        or      s2, t2, r0
        _same:
        beql    t2, t4, _find_next
        lli     s0, 0x0001
        _find_next:
        addiu   t1, t1, -0x0001
        bnez    t1, _find
        addiu   t0, t0, 0x0004

        li      t0, css_state
        lw      t0, 0x0000(t0)
        beqz    t0, _idle
        nop
        li      t0, css_cancel
        xori    t1, s0, 0x0001
        b       _end
        sw      t1, 0x0000(t0)

        _idle:
        bltz    s2, _end
        nop
        li      t0, busy
        lw      t0, 0x0000(t0)
        bnez    t0, _end
        nop
        li      t0, css_buffer
        lw      t1, 0x0000(t0)
        bnez    t1, _send
        nop
        li      a0, STAGE_SIZE
        jal     SY_TASKMAN_MALLOC
        lli     a1, 0x0010
        li      t0, css_buffer
        sw      v0, 0x0000(t0)
        _send:
        jal     create_thread_
        nop
        li      t0, css_fkind
        sw      s2, 0x0000(t0)
        li      t0, css_used
        sw      r0, 0x0000(t0)
        li      t0, css_count
        sw      r0, 0x0000(t0)
        li      t0, css_cancel
        sw      r0, 0x0000(t0)
        lli     t1, 0x0001
        li      t0, css_state
        sw      t1, 0x0000(t0)
        li      t0, busy
        sw      t1, 0x0000(t0)
        li      a0, req_queue
        or      a1, r0, r0
        jal     OS_SEND_MESG
        or      a2, r0, r0                  // OS_MESG_NOBLOCK

        _end:
        // give the loader its time
        li      t0, css_state
        lw      t0, 0x0000(t0)
        lli     t1, 0x0001
        bne     t0, t1, _restore
        nop
        addiu   sp, sp, -0x0020
        sw      r0, 0x0010(sp)              // interval (none)
        sw      r0, 0x0014(sp)
        li      t0, slice_queue
        sw      t0, 0x0018(sp)
        sw      r0, 0x001C(sp)              // message
        li      a0, slice_timer
        or      a2, r0, r0                  // countdown, high word
        li      a3, LOAD_SLICE
        jal     OS_SET_TIMER
        nop
        addiu   sp, sp, 0x0020
        li      a0, slice_queue
        or      a1, r0, r0
        jal     OS_RECV_MESG
        lli     a2, 0x0001                  // OS_MESG_BLOCK

        _restore:
        lw      s2, 0x001C(sp)
        lw      s1, 0x0020(sp)
        lw      s0, 0x0024(sp)
        lw      a0, 0x0028(sp)
        lw      ra, 0x002C(sp)
        addiu   sp, sp, 0x0030
        jr      ra
        nop
    }

    // @ Description
    // Makes the fighter port a0 is waiting for. Uses only temporary registers.
    scope build_: {
        addiu   sp, sp, -0x0030
        sw      ra, 0x001C(sp)
        sw      s0, 0x0020(sp)
        sw      s1, 0x0024(sp)
        sw      s2, 0x0028(sp)

        li      t0, pend
        sll     t1, a0, 0x0002
        addu    t0, t0, t1
        lw      a2, 0x0000(t0)              // a2 = character
        addiu   t1, r0, -0x0001
        sw      t1, 0x0000(t0)              // not pending
        li      t0, screen
        lw      t0, 0x0000(t0)
        lw      t1, 0x0004(t0)              // slot size
        multu   a0, t1
        mflo    t1
        lw      s0, 0x0000(t0)
        addu    s0, s0, t1                  // s0 = slot
        lw      s1, 0x0008(t0)
        addu    s1, s0, s1                  // s1 = &slot.fkind
        lw      s2, 0x0004(s1)              // s2 = costume
        or      a1, a0, r0                  // port
        lw      a0, 0x0008(s0)              // old fighter
        lw      t0, 0x0010(t0)              // make function
        jalr    t0
        or      a3, s2, r0

        // the bonus screen's make function sets the default costume: put the chosen one back
        lw      t0, 0x0004(s1)
        beq     t0, s2, _costume_done
        nop
        sw      s2, 0x0004(s1)
        lw      a0, 0x0008(s0)
        or      a1, s2, r0
        jal     INIT_ALL_PARTS
        or      a2, r0, r0
        _costume_done:

        // 1P's stock icons come from the fighter: redo them
        li      t0, screen
        lw      t0, 0x0000(t0)
        li      t1, screen_1p
        bne     t0, t1, _end
        nop
        OS.read_word(STOCKS_1P, a0)
        jal     MAKE_STOCK_1P
        lw      a1, 0x0000(s1)

        _end:
        lw      s2, 0x0028(sp)
        lw      s1, 0x0024(sp)
        lw      s0, 0x0020(sp)
        lw      ra, 0x001C(sp)
        jr      ra
        addiu   sp, sp, 0x0030
    }

    // @ Description
    // Makes port a0's fighter now if it's pending (Tag Team, before the queue moves to its next slot)
    scope flush_: {
        li      t0, pend
        sll     t1, a0, 0x0002
        addu    t0, t0, t1
        lw      t0, 0x0000(t0)
        bltz    t0, _end
        nop
        j       build_
        nop
        _end:
        jr      ra
        nop
    }

    // @ Description
    // flush_ for code that is about to use the fighter of the panel in a0. Nothing happens if a0 is not a
    // player slot. Keeps every register but ra.
    scope flush_panel_: {
        addiu   sp, sp, -0x0060
        sw      ra, 0x001C(sp)
        sw      at, 0x0020(sp)
        sw      v0, 0x0024(sp)
        sw      v1, 0x0028(sp)
        sw      a0, 0x002C(sp)
        sw      a1, 0x0030(sp)
        sw      a2, 0x0034(sp)
        sw      a3, 0x0038(sp)
        sw      t0, 0x003C(sp)
        sw      t1, 0x0040(sp)
        sw      t2, 0x0044(sp)
        sw      t3, 0x0048(sp)
        sw      t4, 0x004C(sp)
        sw      t5, 0x0050(sp)
        sw      t6, 0x0054(sp)
        sw      t7, 0x0058(sp)
        sw      t8, 0x005C(sp)
        sw      t9, 0x0018(sp)

        sw      s0, 0x0000(sp)
        sw      s1, 0x0004(sp)
        or      s0, a0, r0                  // s0 = panel
        or      s1, r0, r0                  // s1 = port
        _find:
        li      t0, screen
        lw      t0, 0x0000(t0)
        lw      t1, 0x0004(t0)              // slot size
        multu   s1, t1
        mflo    t1
        lw      t0, 0x0000(t0)
        addu    t0, t0, t1                  // t0 = port's slot (the same for all on 1P and bonus)
        beq     s0, t0, _hit
        addiu   t1, s0, 0x0028              // 1P and bonus panels start 0x28 before the slot
        bne     t1, t0, _next
        nop
        _hit:
        jal     flush_
        or      a0, s1, r0
        _next:
        addiu   s1, s1, 0x0001
        sltiu   t0, s1, 0x0004
        bnez    t0, _find
        nop
        lw      s0, 0x0000(sp)
        lw      s1, 0x0004(sp)

        _end:
        lw      t9, 0x0018(sp)
        lw      at, 0x0020(sp)
        lw      v0, 0x0024(sp)
        lw      v1, 0x0028(sp)
        lw      a0, 0x002C(sp)
        lw      a1, 0x0030(sp)
        lw      a2, 0x0034(sp)
        lw      a3, 0x0038(sp)
        lw      t0, 0x003C(sp)
        lw      t1, 0x0040(sp)
        lw      t2, 0x0044(sp)
        lw      t3, 0x0048(sp)
        lw      t4, 0x004C(sp)
        lw      t5, 0x0050(sp)
        lw      t6, 0x0054(sp)
        lw      t7, 0x0058(sp)
        lw      t8, 0x005C(sp)
        lw      ra, 0x001C(sp)
        jr      ra
        addiu   sp, sp, 0x0060
    }

    // @ Description
    // mnPlayersVSFighterProcUpdate: a pending port's old fighter is left alone
    scope fighter_proc_: {
        OS.patch_start(0x00132BCC, 0x8013494C)
        j       fighter_proc_
        nop
        OS.patch_end()

        lw      t0, 0x0084(a0)              // fighter struct
        lbu     t0, 0x000D(t0)              // port
        sll     t0, t0, 0x0002
        li      t1, pend
        addu    t1, t1, t0
        lw      t1, 0x0000(t1)
        bltz    t1, _original
        nop
        jr      ra
        nop
        _original:
        addiu   sp, sp, -0x0020             // original line 1
        sw      ra, 0x001C(sp)              // original line 2
        j       0x80134954
        nop
    }

    // @ Description
    // mnPlayers1PTrainingFighterProcUpdate, as fighter_proc_
    scope training_fighter_proc_: {
        OS.patch_start(0x00142C5C, 0x8013367C)
        j       training_fighter_proc_
        nop
        OS.patch_end()

        lw      t0, 0x0084(a0)              // fighter struct
        lbu     t0, 0x000D(t0)              // port
        sll     t0, t0, 0x0002
        li      t1, pend
        addu    t1, t1, t0
        lw      t1, 0x0000(t1)
        bltz    t1, _original
        nop
        jr      ra
        nop
        _original:
        OS.copy_segment(0x00142C5C, 0x8)    // the two replaced instructions
        j       0x8013367C + 0x8
        nop
    }

    // @ Description
    // mnPlayers1PGameFighterProcUpdate, as fighter_proc_
    scope game_1p_fighter_proc_: {
        OS.patch_start(0x0013D140, 0x80134F40)
        j       game_1p_fighter_proc_
        nop
        OS.patch_end()

        lw      t0, 0x0084(a0)              // fighter struct
        lbu     t0, 0x000D(t0)              // port
        sll     t0, t0, 0x0002
        li      t1, pend
        addu    t1, t1, t0
        lw      t1, 0x0000(t1)
        bltz    t1, _original
        nop
        jr      ra
        nop
        _original:
        OS.copy_segment(0x0013D140, 0x8)    // the two replaced instructions
        j       0x80134F40 + 0x8
        nop
    }

    // @ Description
    // mnPlayers1PBonusFighterProcUpdate, as fighter_proc_
    scope bonus_fighter_proc_: {
        OS.patch_start(0x0014A018, 0x80133FE8)
        j       bonus_fighter_proc_
        nop
        OS.patch_end()

        lw      t0, 0x0084(a0)              // fighter struct
        lbu     t0, 0x000D(t0)              // port
        sll     t0, t0, 0x0002
        li      t1, pend
        addu    t1, t1, t0
        lw      t1, 0x0000(t1)
        bltz    t1, _original
        nop
        jr      ra
        nop
        _original:
        OS.copy_segment(0x0014A018, 0x8)    // the two replaced instructions
        j       0x80133FE8 + 0x8
        nop
    }

    // @ Description
    // ftParamInitAllParts(gobj, costume, shade): not for a pending port's old fighter, the costume is meant for the
    // character being loaded (pending is only ever set on the character selects)
    scope init_parts_: {
        OS.patch_start(0x00064A48, 0x800E9248)
        j       init_parts_
        nop
        OS.patch_end()

        li      t0, pend
        li      t1, screen
        lw      t1, 0x0000(t1)
        lw      t4, 0x0004(t1)              // slot size
        lw      t1, 0x0000(t1)              // slots
        lli     t2, 0x0004
        _loop:
        lw      t3, 0x0000(t0)
        bltz    t3, _next
        nop
        lw      t3, 0x0008(t1)
        bne     t3, a0, _next
        nop
        jr      ra
        nop
        _next:
        addiu   t2, t2, -0x0001
        addiu   t0, t0, 0x0004
        bnez    t2, _loop
        addu    t1, t1, t4
        addiu   sp, sp, -0x0058             // original line 1
        sw      ra, 0x004C(sp)              // original line 2
        j       0x800E9250
        nop
    }
}

}
