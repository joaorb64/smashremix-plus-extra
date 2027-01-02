// CSSCharacterMemory.asm (smashremix-extra)
// Memory for the characters loaded on the character select screens. The appender hooks it into
// CharacterSelect.asm.
if !{defined __CSS_CHARACTER_MEMORY__} {
define __CSS_CHARACTER_MEMORY__()
print "included CSSCharacterMemory.asm\n"

// @ Description
// Character select screens: the characters loaded while the screen is open share one area of
// SIZE bytes and each only takes its own size, as a small heap (heap_struct_N, described
// by heap_slot_N). Only the ones a fighter is using have to stay: a new one goes in the lowest
// spot clear of those (the highest if it's large, to keep the two apart) and whatever else was
// there is dropped.
// Sonic is the exception: he's far bigger than the others (0x50000, with his Classic model) and
// wouldn't fit between them reliably, so he loads into the main heap when the screen opens, before the area is reserved.
scope CSSCharacterMemory {
    constant SIZE(0x000A0000)

    start:; dw 0
    end:; dw 0

    // @ Description
    // Reserves the area, in place of Remix's fixed size slots. Called each time the screen opens.
    scope reserve_: {
        OS.routine_begin(0x20)

        // The area of the previous visit was freed with its scene, but the characters loaded in it
        // still have their main file pointer set. Forget those, so nothing treats them as loaded
        // (or touches them) once the memory is reused.
        li      t0, start
        lw      t1, 0x0000(t0)              // t1 = previous start
        beqz    t1, _stale_done             // first visit
        lw      t2, 0x0004(t0)              // t2 = previous end
        li      t3, 0x80116E10              // t3 = character struct table
        lli     t4, Character.NUM_CHARACTERS
        _stale_loop:
        lw      t5, 0x0000(t3)              // t5 = character struct
        beqz    t5, _stale_next
        nop
        lw      t6, 0x0028(t5)              // t6 = pointer to the main file pointer
        beqz    t6, _stale_next
        nop
        lw      t7, 0x0000(t6)              // t7 = main file address
        sltu    t8, t7, t1
        bnez    t8, _stale_next             // below the old area
        sltu    t8, t7, t2
        beqz    t8, _stale_next             // above it
        nop
        sw      r0, 0x0000(t6)              // was in it: not loaded
        _stale_next:
        addiu   t4, t4, -0x0001
        bnez    t4, _stale_loop
        addiu   t3, t3, 0x0004
        _stale_done:

        li      a0, SIZE
        jal     0x80004980                  // v0 = syTaskmanMalloc(size, align)
        lli     a1, 0x0010
        li      at, start
        sw      v0, 0x0000(at)
        li      a0, SIZE
        addu    a0, v0, a0
        sw      a0, 0x0004(at)              // end
        OS.routine_end(0x20)
    }

    // @ Description
    // Sets up a slot for the character being loaded
    // @ Arguments
    // s6 - pointer to the character id
    // @ Returns
    // v0 - heap slot, or 0 if the character can't fit (load it normally)
    // Every other register is kept (the hook this is called from has live ones).
    scope alloc_slot_: {
        addiu   sp, sp, -0x0080
        sw      ra, 0x0010(sp)
        sw      at, 0x0014(sp)
        sw      a0, 0x0018(sp)
        sw      a1, 0x001C(sp)
        sw      a2, 0x0020(sp)
        sw      a3, 0x0024(sp)
        sw      t0, 0x0028(sp)
        sw      t1, 0x002C(sp)
        sw      t2, 0x0030(sp)
        sw      t3, 0x0034(sp)
        sw      t4, 0x0038(sp)
        sw      t5, 0x003C(sp)
        sw      t6, 0x0040(sp)
        sw      t7, 0x0044(sp)
        sw      t8, 0x0048(sp)
        sw      t9, 0x004C(sp)
        sw      s0, 0x0050(sp)
        sw      s1, 0x0054(sp)
        sw      s2, 0x0058(sp)
        sw      s3, 0x005C(sp)
        sw      s4, 0x0060(sp)
        sw      s5, 0x0064(sp)
        sw      s7, 0x0068(sp)
        sw      v1, 0x006C(sp)

        // s0 = bytes needed: the size load_character_model_ allocates, plus a margin
        lw      s1, 0x0000(s6)              // s1 = character id
        lli     t0, Character.id.SONIC
        beq     s1, t0, _fail               // load him normally
        nop
        li      t0, CharacterSelect.alt_malloc_table
        sll     t1, s1, 0x0002
        addu    t0, t0, t1
        lw      s0, 0x0000(t0)
        addiu   s0, s0, 0x110F
        addiu   t0, r0, -0x0010
        and     s0, s0, t0

        li      t0, start
        lw      s2, 0x0000(t0)              // s2 = area start
        lw      s3, 0x0004(t0)              // s3 = area end
        beqz    s2, _fail
        subu    t0, s3, s2
        sltu    t0, t0, s0
        bnez    t0, _fail                   // bigger than the whole area
        nop

        // a3 = mask of the slots that must stay: in use by a fighter, or used by a port a moment ago
        // (the last frame may still be drawing them). t9 = the in use ones only, the fallback.
        or      t9, r0, r0
        li      s5, CharacterSelect.dynamic_css.heap_slot_0
        lli     v1, 0x0000                  // v1 = slot index
        _mask_loop:
        lw      t0, 0x0004(s5)              // t0 = slot's character
        lli     t1, Character.id.NONE
        beq     t0, t1, _mask_next
        nop
        li      t2, 0x800466FC              // fighter object list
        lw      t2, 0x0000(t2)
        _fighter_loop:
        beqz    t2, _mask_next
        nop
        lw      t3, 0x0084(t2)              // t3 = fighter struct
        beqz    t3, _fighter_next
        nop
        lw      t3, 0x0008(t3)              // t3 = its character
        bne     t3, t0, _fighter_next
        nop
        lli     t4, 0x0001
        sllv    t4, t4, v1
        b       _mask_next
        or      t9, t9, t4                  // in use
        _fighter_next:
        b       _fighter_loop
        lw      t2, 0x0004(t2)
        _mask_next:
        addiu   v1, v1, 0x0001
        sltiu   t0, v1, 0x0008
        bnez    t0, _mask_loop
        addiu   s5, s5, 0x0010

        or      a3, t9, r0
        li      t2, CharacterSelect.dynamic_css.slot_used_by_port
        lli     t3, 0x0008                  // 4 previous + 4 current
        _guard_loop:
        lbu     t5, 0x0000(t2)
        sltiu   t4, t5, 0x0008              // 0xFF = none
        beqz    t4, _guard_next
        lli     t4, 0x0001
        sllv    t4, t4, t5
        or      a3, a3, t4
        _guard_next:
        addiu   t3, t3, -0x0001
        bnez    t3, _guard_loop
        addiu   t2, t2, 0x0001

        // find a spot: at an edge of the area or next to a slot that must stay
        _search:
        or      s4, r0, r0                  // s4 = best address found
        li      t0, CharacterSelect.dynamic_css.HEAP_SIZE
        sltu    t0, t0, s0                  // t0 = 1 if large
        beqz    t0, _edge
        or      a0, s2, r0                  // low edge
        subu    a0, s3, s0                  // high edge
        _edge:
        jal     _try_
        nop

        li      s5, CharacterSelect.dynamic_css.heap_slot_0
        lli     v1, 0x0000
        _candidate_loop:
        srlv    t0, a3, v1
        andi    t0, t0, 0x0001
        beqz    t0, _candidate_next
        lw      t0, 0x0000(s5)              // t0 = heap struct
        lw      t3, 0x0004(t0)              // t3 = its start
        lw      t4, 0x0008(t0)              // t4 = its end
        li      t1, CharacterSelect.dynamic_css.HEAP_SIZE
        sltu    t1, t1, s0                  // t1 = 1 if large
        beqz    t1, _next_to
        or      a0, t4, r0                  // right after it
        subu    a0, t3, s0                  // right before it
        _next_to:
        jal     _try_
        nop
        _candidate_next:
        addiu   v1, v1, 0x0001
        sltiu   t0, v1, 0x0008
        bnez    t0, _candidate_loop
        addiu   s5, s5, 0x0010

        bnez    s4, _make_room
        nop
        beq     a3, t9, _fail               // doesn't fit even moving over the recently used ones
        nop
        b       _search
        or      a3, t9, r0

        // drop what's in the way, then find a free slot
        _make_room:
        li      s5, CharacterSelect.dynamic_css.heap_slot_0
        lli     v1, 0x0000
        or      s7, r0, r0                  // s7 = free slot
        _room_loop:
        lw      t0, 0x0004(s5)
        lli     t1, Character.id.NONE
        beq     t0, t1, _room_free
        srlv    t0, a3, v1
        andi    t0, t0, 0x0001
        bnez    t0, _room_next              // must stay (it isn't in the way)
        lw      t0, 0x0000(s5)              // t0 = heap struct
        lw      t3, 0x0004(t0)              // t3 = its start
        lw      t4, 0x0008(t0)              // t4 = its end
        sltu    t0, s4, t4
        addu    t1, s4, s0
        sltu    t1, t3, t1
        and     t0, t0, t1
        beqz    t0, _room_next              // not in the way
        nop
        jal     CharacterSelect.reset_heap_slot_
        or      a0, v1, r0
        _room_free:
        or      s7, s5, r0
        _room_next:
        addiu   v1, v1, 0x0001
        sltiu   t0, v1, 0x0008
        bnez    t0, _room_loop
        addiu   s5, s5, 0x0010

        bnez    s7, _setup
        nop
        // every slot is taken: drop any that doesn't have to stay
        lli     v1, 0x0000
        _any_loop:
        srlv    t0, a3, v1
        andi    t0, t0, 0x0001
        beqz    t0, _any_found
        addiu   v1, v1, 0x0001
        sltiu   t0, v1, 0x0008
        bnez    t0, _any_loop
        nop
        b       _fail
        nop
        _any_found:
        addiu   v1, v1, -0x0001
        jal     CharacterSelect.reset_heap_slot_
        or      a0, v1, r0
        li      s7, CharacterSelect.dynamic_css.heap_slot_0
        sll     t0, v1, 0x0004
        addu    s7, s7, t0

        // set up the slot's heap at s4
        _setup:
        lw      a0, 0x0000(s7)              // a0 = heap struct
        lw      a1, 0x0000(a0)              // a1 = debug id
        or      a2, s4, r0                  // a2 = start
        jal     0x80006D54                  // reset heap
        or      a3, s0, r0                  // a3 = size
        b       _return
        or      v0, s7, r0

        _fail:
        or      v0, r0, r0

        _return:
        lw      ra, 0x0010(sp)
        lw      at, 0x0014(sp)
        lw      a0, 0x0018(sp)
        lw      a1, 0x001C(sp)
        lw      a2, 0x0020(sp)
        lw      a3, 0x0024(sp)
        lw      t0, 0x0028(sp)
        lw      t1, 0x002C(sp)
        lw      t2, 0x0030(sp)
        lw      t3, 0x0034(sp)
        lw      t4, 0x0038(sp)
        lw      t5, 0x003C(sp)
        lw      t6, 0x0040(sp)
        lw      t7, 0x0044(sp)
        lw      t8, 0x0048(sp)
        lw      t9, 0x004C(sp)
        lw      s0, 0x0050(sp)
        lw      s1, 0x0054(sp)
        lw      s2, 0x0058(sp)
        lw      s3, 0x005C(sp)
        lw      s4, 0x0060(sp)
        lw      s5, 0x0064(sp)
        lw      s7, 0x0068(sp)
        lw      v1, 0x006C(sp)
        jr      ra
        addiu   sp, sp, 0x0080

        // a0 = candidate address: keep it in s4 if the character fits there and it's better
        _try_:
        sltu    t0, a0, s2
        bnez    t0, _try_end
        addu    t1, a0, s0                  // t1 = candidate end
        sltu    t0, s3, t1
        bnez    t0, _try_end
        nop
        li      t2, CharacterSelect.dynamic_css.heap_slot_0
        lli     t3, 0x0000
        _try_loop:
        srlv    t0, a3, t3
        andi    t0, t0, 0x0001
        beqz    t0, _try_next
        lw      t4, 0x0000(t2)              // t4 = heap struct
        lw      t5, 0x0004(t4)              // t5 = its start
        lw      t4, 0x0008(t4)              // t4 = its end
        sltu    t0, a0, t4
        sltu    t5, t5, t1
        and     t0, t0, t5
        bnez    t0, _try_end                // overlaps one that must stay
        nop
        _try_next:
        addiu   t3, t3, 0x0001
        sltiu   t0, t3, 0x0008
        bnez    t0, _try_loop
        addiu   t2, t2, 0x0010

        beqz    s4, _take
        sltu    t0, s4, a0                  // t0 = 1 if higher than the best so far
        li      t1, CharacterSelect.dynamic_css.HEAP_SIZE
        sltu    t1, t1, s0                  // t1 = 1 if large
        bne     t0, t1, _try_end
        nop
        _take:
        or      s4, a0, r0
        _try_end:
        jr      ra
        nop
    }
}

} // __CSS_CHARACTER_MEMORY__
