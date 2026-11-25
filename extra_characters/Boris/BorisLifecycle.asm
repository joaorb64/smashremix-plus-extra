// Boris's authored grabs, throws, entrance and menu/result motions.
include "./lifecycle_data.asm"

scope BorisLifecycle {
    // Shared statuses keep their native identities/input/collision handling.
    // Only Boris's installed callbacks change; no shared action table edit.
    scope on_action_changed_: {
        // A hit, breakout, ledge fall or normal completion must not leave the
        // carry sample attached to later heavy-item states. Previous status
        // guarantees the model exists; no resource fallback/null guard.
        addiu t0, a2, -Action.Grab
        sltiu t0, t0, 5
        beqz t0, _status
        nop
        addiu t0, a1, -Action.Grab
        sltiu t0, t0, 5
        bnez t0, _status
        nop
        lw t0, 0x95C(a0)
        li t1, BorisLifecycleData.CARRY_REST
        lw t2, 0(t1)
        sw t2, 0x1C(t0)
        lw t2, 4(t1)
        sw t2, 0x20(t0)
        lw t2, 8(t1)
        sw t2, 0x24(t0)
        _status:
        addiu t0, a1, -Action.ThrowF
        sltiu t0, t0, 2
        beqz t0, _end
        nop
        li t0, 0x800D8BB4 // native ground friction, without Falcon's lunge
        sw t0, 0x9E0(a0)
        _end:
        jr ra
        nop
    }
    // A native capture asks for its captor's item-heavy matrix. Boris's
    // authored rig deliberately keeps that compatibility joint immutable.
    // Position its runtime DObj from exported wrist-midpoint samples just
    // before the native matrix query; ordinary items and other fighters use
    // the untouched native path. No capture state or release logic is replaced.
    OS.patch_start(0xC5030, 0x8014A5F0)
    j capture_anchor_
    nop
    OS.patch_end()
    scope capture_anchor_: {
        addiu sp, sp, -0x28
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        sw a1, 0x1C(sp)
        sw a2, 0x20(sp)
        lw t0, 0x84(a0)
        lw t0, 0x844(t0) // capture_gobj (verified FTStruct ABI)
        lw t0, 0x84(t0)
        lw t1, 0x8(t0)
        lli t2, Character.id.BORIS
        bne t1, t2, _native
        nop
        jal update_anchor_
        lw a0, 0x4(t0)
        _native:
        lw ra, 0x14(sp)
        lw a0, 0x18(sp)
        lw a1, 0x1C(sp)
        lw a2, 0x20(sp)
        addiu sp, sp, 0x28
        // Exact two displaced native prologue instructions.
        addiu sp, sp, -0x68
        j 0x8014A5F8
        sw ra, 0x14(sp)
    }

    // a0=captor GObj. Local position only: native TopN owns world movement.
    // Linear interpolation uses the same whole-tick keys as the native pose.
    scope update_anchor_: {
        lw t0, 0x84(a0)
        lw t1, 0x24(t0)
        addiu t1, t1, -Action.Grab
        sltiu t2, t1, 5
        beqz t2, _return
        nop
        sll t1, t1, 3
        li t2, BorisLifecycleData.ANCHORS
        addu t2, t2, t1
        lw t3, 0(t2)
        lw t4, 4(t2)
        lwc1 f4, 0x78(a0)
        mtc1 r0, f6
        c.lt.s f4, f6
        nop
        bc1fl _upper
        nop
        mov.s f4, f6
        _upper:
        mtc1 t4, f6
        cvt.s.w f6, f6
        c.le.s f4, f6
        nop
        bc1tl _index
        nop
        mov.s f4, f6
        _index:
        trunc.w.s f8, f4
        mfc1 t5, f8
        cvt.s.w f8, f8
        sub.s f10, f4, f8
        sltu t6, t5, t4
        sll t7, t5, 1
        addu t7, t7, t5
        sll t7, t7, 2
        addu t3, t3, t7
        sll t6, t6, 1
        sll t7, t6, 1
        addu t6, t6, t7
        sll t6, t6, 1 // 12 bytes for next sample, zero at endpoint
        addu t4, t3, t6
        lw t1, 0x95C(t0) // existing engine joint 29
        lli t2, 3
        addiu t1, t1, 0x1C
        _axis:
        lwc1 f4, 0(t3)
        lwc1 f6, 0(t4)
        sub.s f6, f6, f4
        mul.s f6, f6, f10
        add.s f4, f4, f6
        swc1 f4, 0(t1)
        addiu t1, t1, 4
        addiu t3, t3, 4
        addiu t4, t4, 4
        addiu t2, t2, -1
        bnez t2, _axis
        nop
        _return:
        jr ra
        nop
    }
}

Character.edit_action_parameters(BORIS, Action.Grab, File.BORIS_ANIM_GRAB, BorisLifecycleData.GRAB_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, Action.GrabPull, File.BORIS_ANIM_GRAB_PULL, BorisLifecycleData.empty_moveset, 0x00000001)
// GrabWait natively holds the terminal GrabPull pose; it has no descriptor.
Character.edit_action_parameters(BORIS, Action.ThrowF, File.BORIS_ANIM_THROW_F, BorisLifecycleData.THROW_F_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, Action.ThrowB, File.BORIS_ANIM_THROW_B, BorisLifecycleData.THROW_B_moveset, 0x00000001)

// The generic Entry/EntryNull descriptor aliases Idle and cannot own a clip.
// Reuse Boris's two existing, dedicated Falcon entry slots with his own pose
// and the ordinary native appear completion. Remove the vehicle effect.
Character.table_patch_start(entry_action, Character.id.BORIS, 0x8)
dw 0xE0, 0xE1
OS.patch_end()
Character.table_patch_start(entry_script, Character.id.BORIS, 0x4)
dw 0x8013DD68
OS.patch_end()
scope BorisLifecycle {
    entry_moveset:
    Moveset.WAIT(1)
    Moveset.SET_FLAG(2) // native appear update reveals the shadow
    Moveset.END()
}
Character.edit_action_parameters(BORIS, 0xE0, File.BORIS_ANIM_ENTRY, BorisLifecycle.entry_moveset, 0x00000001)
Character.edit_action_parameters(BORIS, 0xE1, File.BORIS_ANIM_ENTRY, BorisLifecycle.entry_moveset, 0x00000001)
Character.edit_action(BORIS, 0xE0, -1, 0x8013DA94, 0, 0, 0)
Character.edit_action(BORIS, 0xE1, -1, 0x8013DA94, 0, 0, 0)

Character.edit_menu_action_parameters(BORIS, 0, File.BORIS_ANIM_IDLE, BorisLifecycleData.empty_moveset, 0x00000001)
Character.edit_menu_action_parameters(BORIS, 1, File.BORIS_ANIM_VICTORY_1, BorisLifecycleData.empty_moveset, 0x00000001)
Character.edit_menu_action_parameters(BORIS, 2, File.BORIS_ANIM_VICTORY_2, BorisLifecycleData.empty_moveset, 0x00000001)
Character.edit_menu_action_parameters(BORIS, 3, File.BORIS_ANIM_VICTORY_3, BorisLifecycleData.empty_moveset, 0x00000001)
Character.edit_menu_action_parameters(BORIS, 4, File.BORIS_ANIM_SELECTED, BorisLifecycleData.empty_moveset, 0x00000001)
Character.edit_menu_action_parameters(BORIS, 5, File.BORIS_ANIM_CLAP, BorisLifecycleData.empty_moveset, 0x00000001)
Character.edit_menu_action_parameters(BORIS, 0xD, File.BORIS_ANIM_SELECTED, BorisLifecycleData.empty_moveset, 0x00000001)
Character.edit_menu_action_parameters(BORIS, 0xE, File.BORIS_ANIM_SELECTED, BorisLifecycleData.empty_moveset, 0x00000001)
