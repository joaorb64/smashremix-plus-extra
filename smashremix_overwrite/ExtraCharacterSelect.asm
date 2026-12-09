// Included in CharacterSelect. Model files and their real dependency lists are unchanged.
// One shared permanent model family and five ordinary slots reserve late UI space.
// Four current previews fit; concurrent changes retry without evicting live data.

pending_preview_baselines:; dw -1, -1, -1, -1
pending_preview_players:; dw 0, 1, 2, 3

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
    // Native kind structs persist across overlays; every new CSS owns fresh
    // model buffers, never the preceding match's pointers.
    li      t0, 0x80116E10
    lli     t1, Character.NUM_CHARACTERS
    _clear_main:
    lw      t2, 0(t0)
    beqz    t2, _next_main
    nop
    lw      t2, 0x28(t2)
    beqz    t2, _next_main
    nop
    sw      r0, 0(t2)
    _next_main:
    addiu   t1, t1, -1
    bnez    t1, _clear_main
    addiu   t0, t0, 4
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
    if dynamic_css.PRELOAD_COUNT > 0 {
        // Slot zero owns the permanent shared family, never a scratch buffer.
        bnez    s6, _unavailable
        nop
    }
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
    lli     s3, 4                     // Training stores human/CPU at physical controller indices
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
    jal     preview_actor_
    or      a0, s2, r0
    beqz    v0, _next_player
    nop
    lw      t0, 0x0084(v0)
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
    nop
    OS.read_byte(Global.current_screen, t0)
    addiu   t1, t0, -0x0010
    sltiu   t1, t1, 5
    beqz    t1, _return
    nop
    jal     preview_can_load_
    nop
    bnez    v0, _return
    nop
    lw      a1, 0x0014(sp)
    OS.read_byte(Global.current_screen, t0)
    lli     t1, 0x10
    beq     t0, t1, _panel_port
    lli     t1, 0x12
    beq     t0, t1, _panel_port
    nop
    lli     a1, 0
    _panel_port:
    jal     preview_panel_
    or      a0, a1, r0
    lli     t0, Character.id.NONE
    beqz    v0, _old_id
    nop
    lw      t0, 0x48(v0)
    _old_id:
    sw      t0, 0x0008(sp)
    // A blocked newer hover cancels any older queued target. It must not be
    // applied after the token has moved somewhere else.
    sltiu   t0, a1, 4
    beqz    t0, _return
    nop
    li      t0, dynamic_css.pending_ids
    sll     t1, a1, 2
    addu    t0, t0, t1
    lw      t1, 0(t0)
    lw      t2, 0x10(sp)
    beq     t1, t2, _return
    addiu   t1, r0, -1
    sw      t1, 0(t0)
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
    li      t0, dynamic_css.last_preview_frame
    sw      t1, 0(t0)
    li      t0, dynamic_css.last_preview_sync_frame
    sw      t1, 0(t0)
    li      t0, dynamic_css.dispatching_preview
    sw      r0, 0(t0)
    li      t0, dynamic_css.next_preview_port
    sw      r0, 0(t0)
    // The largest family shares its real dependencies (Kirby and J Kirby in
    // the current roster). Keep File records visible through all family loads
    // so the second Main allocates only its incremental closure.
    if dynamic_css.PRELOAD_COUNT > 0 {
        li      s0, dynamic_css.heap_slot_0
        lw      t0, 0(s0)
        li      t1, dynamic_css.alt_heap_pointer
        sw      t0, 0(t1)
        li      s1, dynamic_css.preload_steps
        lli     s2, 0
        li      t0, 0x800D62E0
        lw      s3, 0x18(t0)
        _preload:
        lw      a0, 0(s1)
        li      t0, alt_req_table
        sll     t1, a0, 2
        addu    t0, t0, t1
        lw      t0, 0(t0)
        li      t1, alt_req_list
        sw      t0, 0(t1)
        lw      t0, 4(s1)
        li      t1, alt_malloc_size
        sw      t0, 0(t1)
        jal     0x800D786C
        nop
        lw      t0, 0(s1)
        bnez    s2, _preload_alias
        nop
        b       _preload_next
        sw      t0, 4(s0)
        _preload_alias:
        addu    t1, s0, s2
        sb      t0, 7(t1)
        _preload_next:
        addiu   s2, s2, 1
        sltiu   t0, s2, dynamic_css.PRELOAD_COUNT
        bnez    t0, _preload
        addiu   s1, s1, 8
        li      t0, 0x800D62E0
        sw      s3, 0x18(t0)
        li      t0, dynamic_css.alt_heap_pointer
        sw      r0, 0(t0)
        li      t0, alt_req_list
        sw      r0, 0(t0)
        li      t0, alt_malloc_size
        sw      r0, 0(t0)
    }
    Render.register_routine(sync_slot_used_by_port, 0x001C, 0x8000)
    lli     t0, 1
    li      t1, dynamic_css.cache_ready
    sw      t0, 0(t1)
    OS.restore_registers()
    jr      ra
    nop
}

// Return the normalized selection-field base for this screen/physical port.
// Training owns four structs, even though only its human and CPU are visible.
// Story/Bonus normalize their fkind to +0x48; their actor is therefore at +0x30.
scope preview_panel_: {
    OS.save_registers()
    OS.read_byte(Global.current_screen, t0)
    li      t1, CSS_PLAYER_STRUCT
    lli     t2, 0xBC
    lli     t3, Global.screen.VS_CSS
    bne     t0, t3, _training
    sltiu   t3, a0, 4
    beqz    t3, _none
    nop
    b       _offset
    nop
    _training:
    lli     t3, Global.screen.TRAINING_CSS
    bne     t0, t3, _single
    sltiu   t3, a0, 4
    beqz    t3, _none
    nop
    li      t1, CSS_PLAYER_STRUCT_TRAINING
    lli     t2, 0xB8
    _offset:
    multu   a0, t2
    mflo    t2
    b       _found
    addu    t1, t1, t2
    _single:
    bnez    a0, _none
    nop
    li      t1, CSS_PLAYER_STRUCT_1P
    lli     t3, 0x11
    beq     t0, t3, _found
    nop
    li      t1, CSS_PLAYER_STRUCT_BONUS
    addiu   t0, t0, -0x13
    sltiu   t0, t0, 2
    beqz    t0, _none
    nop
    _found:
    b       _return
    sw      t1, 8(sp)
    _none:
    sw      r0, 8(sp)
    _return:
    OS.restore_registers()
    jr      ra
    nop
}

// a0 = normalized panel returned above. Resolve its actual native actor field.
// The normalized bases align selection fields, not the beginning of each struct.
scope preview_actor_: {
    OS.save_registers()
    OS.read_byte(Global.current_screen, t0)
    lli     t1, 0x10
    beq     t0, t1, _multiplayer
    lli     t1, 0x12
    beq     t0, t1, _multiplayer
    nop
    b       _return
    lw      t0, 0x30(a0)
    _multiplayer:
    lw      t0, 8(a0)
    _return:
    sw      t0, 8(sp)
    OS.restore_registers()
    jr      ra
    nop
}

scope get_heap_slot_for_char_id_: {
    OS.save_registers()
    addiu   t0, r0, -1
    sw      t0, 8(sp)
    sltiu   t1, a0, Character.NUM_CHARACTERS
    beqz    t1, _return
    lli     t1, Character.id.NONE
    beq     a0, t1, _return
    nop
    li      t0, dynamic_css.heap_slot_0
    lli     t1, 0
    _loop:
    lw      t2, 4(t0)
    beq     t2, a0, _found
    lbu     t2, 8(t0)
    beq     t2, a0, _found
    lbu     t2, 9(t0)
    beq     t2, a0, _found
    lbu     t2, 10(t0)
    beq     t2, a0, _found
    lbu     t2, 11(t0)
    beq     t2, a0, _found
    nop
    addiu   t1, t1, 1
    sltiu   t2, t1, dynamic_css.ACTIVE_HEAP_COUNT
    bnez    t2, _loop
    addiu   t0, t0, 16
    b       _return
    nop
    _found:
    sw      t1, 8(sp)
    _return:
    OS.restore_registers()
    jr      ra
    nop
}

// Pure availability check for callers that have already stored a desired ID.
scope preview_can_load_: {
    OS.save_registers()
    sw      r0, 8(sp)
    OS.read_word(dynamic_css.cache_ready, t0)
    beqz    t0, _return
    sltiu   t0, a0, Character.NUM_CHARACTERS
    beqz    t0, _return
    lli     t0, Character.id.NONE
    beq     a0, t0, _yes
    nop
    li      t0, 0x80116E10
    sll     t1, a0, 2
    addu    t0, t0, t1
    lw      t0, 0(t0)
    beqz    t0, _return
    nop
    lw      t0, 0x28(t0)
    beqz    t0, _return
    nop
    lw      t0, 0(t0)
    bnez    t0, _yes
    nop
    jal     find_safe_preview_slot_
    nop
    beqz    v0, _return
    nop
    _yes:
    lli     t0, 1
    sw      t0, 8(sp)
    _return:
    OS.restore_registers()
    jr      ra
    nop
}

// Prepare ALL native preview setters, including costume, Random, 12CB and
// direct callers. When blocked, preserve the old object and retry next frame.
scope preview_setter_prepare_: {
    OS.save_registers()
    sw      r0, 8(sp)
    or      s7, a0, r0
    OS.read_byte(Global.current_screen, t0)
    lli     t1, 0x10
    beq     t0, t1, _panel
    lli     t1, 0x12
    beq     t0, t1, _panel
    nop
    lli     s7, 0
    _panel:
    jal     preview_panel_
    or      a0, s7, r0
    beqz    v0, _return
    nop
    or      s0, v0, r0
    lw      s1, 0x48(s0)
    // Cursor/costume callbacks publish requests. Only the frame dispatcher
    // performs native destruction/reconstruction, one successful request per
    // frame, so simultaneous input follows a defined sequential lifecycle.
    OS.read_word(dynamic_css.dispatching_preview, t0)
    beqz    t0, _queue
    nop
    lli     t0, Character.id.NONE
    bne     s1, t0, _check_load
    nop
    jal     preview_actor_
    or      a0, s0, r0
    bnez    v0, _check_load
    nop
    // Native single-player setters dereference player even for NONE.
    b       _clear_pending
    nop
    _check_load:
    jal     preview_can_load_
    or      a0, s1, r0
    li      t0, dynamic_css.pending_ids
    sll     t1, s7, 2
    addu    t0, t0, t1
    beqz    v0, _pending
    addiu   t1, r0, -1
    sw      t1, 0(t0)
    b       _return
    sw      v0, 8(sp)
    _pending:
    sw      s1, 0(t0)
    OS.read_byte(Global.current_screen, t0)
    li      t1, dynamic_css.pending_screens
    addu    t1, t1, s7
    sb      t0, 0(t1)
    OS.read_word(dynamic_css.dispatching_preview, t0)
    beqz    t0, _return
    nop
    li      t0, pending_preview_baselines
    sll     t1, s7, 2
    addu    t0, t0, t1
    lw      t0, 0(t0)
    sw      t0, 0x48(s0)
    b       _return
    nop
    _queue:
    li      t0, dynamic_css.pending_ids
    sll     t1, s7, 2
    addu    t0, t0, t1
    // Single-player panel zero can belong to any physical controller.
    li      t2, pending_preview_players
    addu    t2, t2, t1
    lw      t3, 0x10(sp)
    sw      t3, 0(t2)
    // Leave the published selection consistent with the live actor until the
    // transaction can run. Costume/confirm callbacks must not see new ID with
    // an old fighter's descriptor or model.
    lli     t2, Character.id.NONE
    jal     preview_actor_
    or      a0, s0, r0
    beqz    v0, _baseline
    nop
    lw      t3, 0x84(v0)
    beqz    t3, _baseline
    nop
    lw      t2, 8(t3)
    _baseline:
    li      t3, pending_preview_baselines
    addu    t3, t3, t1
    sw      t2, 0(t3)
    sw      t2, 0x48(s0)
    b       _pending
    nop
    _clear_pending:
    li      t0, dynamic_css.pending_ids
    sll     t1, s7, 2
    addu    t0, t0, t1
    addiu   t1, r0, -1
    sw      t1, 0(t0)
    _return:
    OS.restore_registers()
    jr      ra
    nop
}

scope preview_setter_guards_ {
    macro guard(name, rom, vram, first, second) {
        OS.patch_start({rom}, {vram})
        j       {name}
        nop
        resume_{name}:
        OS.patch_end()
        scope {name}: {
            OS.save_registers()
            jal     preview_setter_prepare_
            nop
            bnez    v0, _ready
            nop
            OS.restore_registers()
            jr      ra
            nop
            _ready:
            OS.restore_registers()
            dw {first}
            j       preview_setter_guards_.resume_{name}
            dw {second}
        }
    }
    guard(vs,       0x1343A8, 0x80136128, 0x00047080, 0x01C47023)
    guard(single,   0x13DA04, 0x80135804, 0x27BDFFE0, 0xAFB00018)
    guard(training, 0x143410, 0x80133E30, 0x00047080, 0x01C47023)
    guard(bonus,    0x14A79C, 0x8013476C, 0x27BDFFE0, 0xAFB00018)
}

// Native cursor callers refreshed labels before a queued model change committed.
// Refresh from the committed panel so names/emblems cannot lag one selection.
scope refresh_preview_name_: {
    OS.save_registers()
    or      s6, a0, r0
    jal     preview_panel_
    nop
    beqz    v0, _return
    nop
    OS.read_byte(Global.current_screen, t0)
    lli     t1, 0x10
    beq     t0, t1, _multiple
    lli     t1, 0x12
    beq     t0, t1, _multiple
    nop
    lw      t1, 0x34(v0)                 // single-player name/emblem GObj
    beqz    t1, _return                  // startup may precede label creation
    nop
    li      t1, pending_preview_players
    sll     t2, s6, 2
    addu    t1, t1, t2
    lw      a0, 0(t1)                    // preserve the physical controller
    lli     t1, 0x11
    beq     t0, t1, _single
    nop
    jal     0x801347F8                  // Bonus: update name and emblem
    nop
    b       _return
    nop
    _single:
    jal     0x801358C4                  // Story: update name and emblem
    nop
    b       _return
    nop
    _multiple:
    lw      t1, 0x10(v0)
    beqz    t1, _return
    or      a0, s6, r0
    lli     t1, 0x10
    beq     t0, t1, _vs
    nop
    jal     0x80133EE0                  // Training: update name and emblem
    nop
    b       _return
    nop
    _vs:
    jal     0x80136300                  // VS: update name and emblem
    nop
    _return:
    OS.restore_registers()
    jr      ra
    nop
}

scope sync_slot_used_by_port: {
    OS.save_registers()
    OS.read_word(Global.frame_counter, s4)
    li      t0, dynamic_css.last_preview_sync_frame
    lw      t1, 0(t0)
    beq     s4, t1, _done
    nop
    sw      s4, 0(t0)
    li      s0, dynamic_css.slot_used_by_port
    lw      t0, 4(s0)
    sw      t0, 0(s0)
    lli     s1, 0
    _owners:
    addiu   t0, r0, -1
    addu    t1, s0, s1
    sb      t0, 4(t1)
    jal     preview_panel_
    or      a0, s1, r0
    beqz    v0, _next_owner
    nop
    jal     preview_actor_
    or      a0, v0, r0
    beqz    v0, _next_owner
    nop
    lw      t0, 0x84(v0)
    beqz    t0, _next_owner
    nop
    jal     get_heap_slot_for_char_id_
    lw      a0, 8(t0)
    addu    t1, s0, s1
    sb      v0, 4(t1)
    _next_owner:
    addiu   s1, s1, 1
    sltiu   t0, s1, 4
    bnez    t0, _owners
    nop

    OS.read_word(Global.frame_counter, s4)
    OS.read_word(dynamic_css.last_preview_frame, t0)
    beq     s4, t0, _done
    nop
    OS.read_word(dynamic_css.next_preview_port, s1)
    lli     s5, 4
    _pending:
    li      s0, dynamic_css.pending_ids
    sll     t0, s1, 2
    addu    s0, s0, t0
    lw      s2, 0(s0)
    addiu   t0, r0, -1
    beq     s2, t0, _next_pending
    nop
    OS.read_byte(Global.current_screen, s3)
    li      t0, dynamic_css.pending_screens
    addu    t0, t0, s1
    lbu     t0, 0(t0)
    bne     t0, s3, _cancel
    nop
    jal     preview_panel_
    or      a0, s1, r0
    beqz    v0, _cancel
    nop
    lw      t0, 0x48(v0)
    li      t1, pending_preview_baselines
    sll     t2, s1, 2
    addu    t1, t1, t2
    lw      t1, 0(t1)
    bne     t0, t1, _cancel
    nop
    sw      s2, 0x48(v0)
    li      t0, dynamic_css.dispatching_preview
    lli     t1, 1
    sw      t1, 0(t0)
    li      t0, pending_preview_players
    sll     t1, s1, 2
    addu    t0, t0, t1
    lw      a0, 0(t0)
    lli     t0, 0x10
    beq     s3, t0, _vs
    lli     t0, 0x12
    beq     s3, t0, _training
    lli     t0, 0x11
    beq     s3, t0, _single
    nop
    jal     0x8013476C
    nop
    b       _after_dispatch
    nop
    _vs:
    jal     0x80136128
    nop
    b       _after_dispatch
    nop
    _training:
    jal     0x80133E30
    nop
    b       _after_dispatch
    nop
    _single:
    jal     0x80135804
    nop
    b       _after_dispatch
    nop
    _after_dispatch:
    li      t0, dynamic_css.dispatching_preview
    sw      r0, 0(t0)
    lw      t0, 0(s0)
    addiu   t1, r0, -1
    bne     t0, t1, _next_pending
    nop
    jal     refresh_preview_name_
    or      a0, s1, r0
    li      t0, dynamic_css.last_preview_frame
    sw      s4, 0(t0)
    addiu   t1, s1, 1
    andi    t1, t1, 3
    li      t0, dynamic_css.next_preview_port
    b       _done
    sw      t1, 0(t0)
    _cancel:
    addiu   t0, r0, -1
    sw      t0, 0(s0)
    _next_pending:
    addiu   s1, s1, 1
    andi    s1, s1, 3
    addiu   s5, s5, -1
    bnez    s5, _pending
    nop
    _done:
    OS.restore_registers()
    jr      ra
    nop
}

// General-heap resets separate scenes. Invalidate ONLY pointers owned by the
// old cache, including variant aliases; never erase a battle's unrelated load.
scope reset_preview_cache_: {
    OS.save_registers()
    li      s0, dynamic_css.heap_slot_0
    lli     s1, 8
    _slot:
    lw      t0, 0(s0)
    lw      s2, 4(t0)
    lw      s3, 8(t0)
    lw      a0, 4(s0)
    jal     _clear_owned
    nop
    lli     s4, 8
    _alias:
    addu    t0, s0, s4
    jal     _clear_owned
    lbu     a0, 0(t0)
    addiu   s4, s4, 1
    sltiu   t0, s4, 12
    bnez    t0, _alias
    nop
    lli     t0, Character.id.NONE
    sw      t0, 4(s0)
    sb      t0, 8(s0)
    sb      t0, 9(s0)
    sb      t0, 10(s0)
    sb      t0, 11(s0)
    sw      r0, 12(s0)
    lw      t0, 0(s0)
    sw      r0, 4(t0)
    sw      r0, 8(t0)
    sw      r0, 12(t0)
    addiu   s1, s1, -1
    bnez    s1, _slot
    addiu   s0, s0, 16
    li      t0, dynamic_css.cache_ready
    sw      r0, 0(t0)
    li      t0, dynamic_css.dispatching_preview
    sw      r0, 0(t0)
    li      t0, dynamic_css.next_preview_port
    sw      r0, 0(t0)
    li      t0, dynamic_css.last_preview_frame
    addiu   t1, r0, -1
    sw      t1, 0(t0)
    li      t0, dynamic_css.last_preview_sync_frame
    sw      t1, 0(t0)
    li      t0, dynamic_css.alt_heap_pointer
    sw      r0, 0(t0)
    li      t0, alt_req_list
    sw      r0, 0(t0)
    li      t0, alt_malloc_size
    sw      r0, 0(t0)
    // A match-only File-cache policy must not survive an arena/scene reset.
    li      t0, TagTeam.load_all_files_.always_load
    sw      r0, 0(t0)
    li      t0, dynamic_css.slot_used_by_port
    addiu   t1, r0, -1
    sw      t1, 0(t0)
    sw      t1, 4(t0)
    li      t0, dynamic_css.pending_ids
    sw      t1, 0(t0)
    sw      t1, 4(t0)
    sw      t1, 8(t0)
    sw      t1, 12(t0)
    li      t0, dynamic_css.pending_screens
    sw      t1, 0(t0)
    li      t0, pending_preview_baselines
    sw      t1, 0(t0)
    sw      t1, 4(t0)
    sw      t1, 8(t0)
    sw      t1, 12(t0)
    OS.restore_registers()
    jr      ra
    nop
    _clear_owned:
    lli     t0, Character.id.NONE
    beq     a0, t0, _keep
    sltiu   t0, a0, Character.NUM_CHARACTERS
    beqz    t0, _keep
    nop
    li      t0, 0x80116E10
    sll     t1, a0, 2
    addu    t0, t0, t1
    lw      t0, 0(t0)
    beqz    t0, _keep
    nop
    lw      t0, 0x28(t0)
    beqz    t0, _keep
    nop
    lw      t1, 0(t0)
    sltu    t2, t1, s2
    bnez    t2, _keep
    sltu    t2, t1, s3
    beqz    t2, _keep
    nop
    sw      r0, 0(t0)
    _keep:
    jr      ra
    nop
}

scope clear_expansion_expansion_ram_: {
    OS.patch_start(0x5570, 0x80004970)
    j       clear_expansion_expansion_ram_
    lw      ra, 0x14(sp)
    _return:
    jr      ra
    addiu   sp, sp, 0x18
    OS.patch_end()
    OS.save_registers()
    jal     reset_preview_cache_
    nop
    li      t0, expansion_expansion_ram
    sw      r0, 0(t0)
    sw      r0, 4(t0)
    sw      r0, 8(t0)
    OS.restore_registers()
    j       _return
    nop
}
