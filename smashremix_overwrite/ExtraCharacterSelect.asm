// Included in CharacterSelect. Model files and their real dependency lists are unchanged.
// One large-model slot and seven ordinary slots fit the full-roster CSS budget.
// Previous-frame protection can defer the fourth simultaneous change by a frame.

scope load_additional_characters_: {
    OS.patch_start(0x00139458, 0x8013B1D8)
    jal     load_additional_characters_
    nop
    OS.patch_end()
    OS.patch_start(0x00147394, 0x80137DB4)
    jal     load_additional_characters_
    nop
    OS.patch_end()
    OS.patch_start(0x00140634, 0x80138434)
    jal     load_additional_characters_._1p_btx
    nop
    OS.patch_end()
    OS.patch_start(0x0014CE08, 0x80136DD8)
    jal     load_additional_characters_._1p_btx
    nop
    OS.patch_end()

    addiu   sp, sp, -0x0008
    sw      ra, 0x0004(sp)
    li      s0, CharacterSelectDebugMenu.debug_control_object
    sw      r0, 0x0000(s0)
    li      at, custom_heap_address
    li      t0, custom_heap
    sw      t0, 0x0000(at)
    jal     initialize_dynamic_css_
    nop
    // setup_ still calls _loop for the old optional second preload pass.
    // Keep that ABI, without loading every large fighter permanently.
    _loop:
    lui     v1, 0x8014
    lui     s0, 0x8013
    lw      ra, 0x0004(sp)
    jr      ra
    addiu   sp, sp, 0x0008

    _1p_btx:
    addiu   sp, sp, -0x0010
    sw      ra, 0x0004(sp)
    sw      v1, 0x0008(sp)
    sw      s0, 0x000C(sp)
    jal     load_additional_characters_
    nop
    lui     a0, 0x8013
    lw      a0, 0x0D9C(a0)
    lw      ra, 0x0004(sp)
    lw      v1, 0x0008(sp)
    lw      s0, 0x000C(sp)
    jr      ra
    addiu   sp, sp, 0x0010
}

// a0 = requested fighter. v0 = fitting slot pointer, or 0. Pure search.
scope find_safe_preview_slot_: {
    OS.save_registers()
    li      t0, alt_malloc_table
    sll     t1, a0, 2
    addu    t0, t0, t1
    lw      t0, 0x0000(t0)
    addiu   t0, t0, 0x1000
    li      t1, dynamic_css.HEAP_SIZE
    sltu    s6, t1, t0                  // 1 if the reserved large slot is required
    li      s0, dynamic_css.heap_slot_0
    lli     s1, 0
    bnez    s6, _slot
    nop
    addiu   s0, s0, 0x0010
    lli     s1, 1                     // ordinary models never occupy the reserved slot
    _slot:
    // A renderer may still reference the previous frame's model.
    li      t0, dynamic_css.slot_used_by_port
    lli     t1, 8
    _protected:
    lbu     t2, 0x0000(t0)
    beq     t2, s1, _next
    addiu   t0, t0, 1
    addiu   t1, t1, -1
    bnez    t1, _protected
    nop

    OS.read_byte(Global.current_screen, t0)
    li      s2, CSS_PLAYER_STRUCT
    lli     s3, 4
    lli     s4, 0x00BC
    lli     t1, Global.screen.VS_CSS
    beq     t0, t1, _players
    nop
    li      s2, CSS_PLAYER_STRUCT_TRAINING
    lli     s3, 2
    lli     s4, 0x00B8
    lli     t1, Global.screen.TRAINING_CSS
    beq     t0, t1, _players
    nop
    li      s2, CSS_PLAYER_STRUCT_1P
    lli     s3, 1
    OS.read_byte(Global.current_screen, t0)
    lli     t1, 0x0011
    beq     t0, t1, _players
    nop
    li      s2, CSS_PLAYER_STRUCT_BONUS
    _players:
    lw      t0, 0x0008(s2)
    beqz    t0, _next_player
    nop
    lw      t0, 0x0084(t0)
    beqz    t0, _next_player
    nop
    jal     get_heap_slot_for_char_id_
    lw      a0, 0x0008(t0)
    beq     v0, s1, _next
    nop
    _next_player:
    addiu   s3, s3, -1
    bnez    s3, _players
    addu    s2, s2, s4
    b       _return
    sw      s0, 0x0008(sp)
    _next:
    bnez    s6, _unavailable
    nop
    addiu   s1, s1, 1
    sltiu   t0, s1, dynamic_css.ACTIVE_HEAP_COUNT
    bnez    t0, _slot
    addiu   s0, s0, 0x0010
    _unavailable:
    sw      r0, 0x0008(sp)
    _return:
    OS.restore_registers()
    jr      ra
    nop
}

scope clear_first_obsolete_heap_slot_: {
    OS.save_registers()
    jal     find_safe_preview_slot_
    nop
    beqz    v0, _return
    sw      v0, 0x0008(sp)
    lw      t0, 0x0004(v0)
    lli     t1, Character.id.NONE
    beq     t0, t1, _return
    nop
    li      a0, dynamic_css.heap_slot_0
    subu    a0, v0, a0
    jal     reset_heap_slot_
    srl     a0, a0, 4
    sw      v0, 0x0008(sp)
    _return:
    OS.restore_registers()
    jr      ra
    nop
}

// a0 proposed fighter ID, a1 port. Return the old ID on exhaustion, so the
// normal token comparison retries next frame without destroying its preview.
scope defer_unavailable_preview_: {
    OS.save_registers()
    sw      a0, 0x0008(sp)
    lli     t0, Character.id.NONE
    beq     a0, t0, _return
    lli     t0, Character.id.PLACEHOLDER
    beq     a0, t0, _return
    nop
    OS.read_byte(Global.current_screen, t0)
    addiu   t1, t0, -0x0010
    sltiu   t1, t1, 5
    beqz    t1, _return
    nop
    li      t1, 0x80116E10
    sll     t2, a0, 2
    addu    t1, t1, t2
    lw      t1, 0x0000(t1)
    lw      t1, 0x0028(t1)
    lw      t1, 0x0000(t1)
    bnez    t1, _return
    nop
    jal     find_safe_preview_slot_
    nop
    bnez    v0, _return
    nop
    lw      a1, 0x0014(sp)
    OS.read_byte(Global.current_screen, t0)
    li      t1, CSS_PLAYER_STRUCT
    lli     t2, 0x00BC
    lli     t3, Global.screen.VS_CSS
    beq     t0, t3, _port
    nop
    li      t1, CSS_PLAYER_STRUCT_TRAINING
    lli     t2, 0x00B8
    lli     t3, Global.screen.TRAINING_CSS
    beq     t0, t3, _port
    nop
    li      t1, CSS_PLAYER_STRUCT_1P
    lli     t3, 0x0011
    beq     t0, t3, _old_id
    nop
    li      t1, CSS_PLAYER_STRUCT_BONUS
    b       _old_id
    nop
    _port:
    multu   a1, t2
    mflo    t2
    addu    t1, t1, t2
    _old_id:
    lw      t0, 0x0048(t1)
    sw      t0, 0x0008(sp)
    _return:
    OS.restore_registers()
    jr      ra
    nop
}

scope initialize_dynamic_css_: {
    OS.save_registers()
    li      at, dynamic_css.alt_heap_pointer
    sw      r0, 0x0000(at)
    li      s0, dynamic_css.heap_struct_0
    lli     s2, dynamic_css.ACTIVE_HEAP_COUNT
    _allocate:
    // Native malloc observes both heap ceilings and the expansion-RAM hook.
    li      s1, dynamic_css.HEAP_SIZE
    lli     t0, dynamic_css.ACTIVE_HEAP_COUNT
    bne     s2, t0, _size_ready
    nop
    li      s1, dynamic_css.LARGE_HEAP_SIZE
    _size_ready:
    or      a0, s1, r0
    jal     0x80004980
    lli     a1, 0x0010
    or      a2, v0, r0
    or      a0, s0, r0
    lw      a1, 0x0000(s0)
    or      a3, s1, r0
    jal     0x80006D54
    nop
    addiu   s2, s2, -1
    bnez    s2, _allocate
    addiu   s0, s0, 0x0010

    li      t0, dynamic_css.heap_slot_0
    lli     t1, dynamic_css.ACTIVE_HEAP_COUNT
    lli     t2, Character.id.NONE
    _clear:
    sw      t2, 0x0004(t0)
    sb      t2, 0x0008(t0)
    sb      t2, 0x0009(t0)
    sb      t2, 0x000A(t0)
    sb      t2, 0x000B(t0)
    sw      r0, 0x000C(t0)
    addiu   t1, t1, -1
    bnez    t1, _clear
    addiu   t0, t0, 0x0010
    li      t0, dynamic_css.slot_used_by_port
    addiu   t1, r0, -1
    sw      t1, 0x0000(t0)
    sw      t1, 0x0004(t0)
    Render.register_routine(sync_slot_used_by_port, 0x001C, 0x8000)
    OS.restore_registers()
    jr      ra
    nop
}
