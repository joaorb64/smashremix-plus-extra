// Weapon/Slapper presentation, scoped to Boris's fighter display callback.
// Native model forms and LOD remain authoritative outside the synchronous draw.
// ftManagerMakeFighter registers proc_display before Boris's initial_script.
scope BorisWeaponVisuals {
    constant NATIVE_DISPLAY(0x800F293C)

    // a0 = fighter GObj. Replace hand DLs only for this render traversal,
    // then restore exactly what the native action/model code had selected.
    // No permanent form invalidation, per-frame move callback or new bone.
    scope display_: {
        addiu   sp, sp, -0x0030
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        sw      r0, 0x0024(sp)          // no left-hand override by default
        jal     BorisNSP.weapon_record_
        nop
        lw      t1, BorisNSPData.HAND_STRUCT_OFFSET(t0)
        sw      t1, 0x001C(sp)
        lw      t2, 0x0050(t1)
        sw      t2, 0x0020(sp)
        lw      t3, BorisWeaponsData.GUN_DISPLAY(v0)

        // Derive the whole-action presentation anew on every draw. No frame
        // markers or persistent size flags can survive interruptions, hitlag,
        // skips, landing, death, or a different fighter's render. The table
        // includes dedicated aerial landing and recovery-attack actions.
        lw      t4, 0x0024(t0)
        lui     t5, 0x0001
        subu    t5, t4, t5
        sltiu   t5, t5, 0x000F
        bnez    t5, _taunt
        nop
        // Grabs/throws and the stage entrance use ordinary bare hands.
        addiu   t5, t4, -Action.Grab
        sltiu   t5, t5, 5
        bnez    t5, _taunt
        nop
        lli     t5, Action.Entry
        beq     t4, t5, _taunt
        nop
        addiu   t5, t4, -0xE0
        sltiu   t5, t5, 2
        bnez    t5, _taunt
        nop
        lli     t5, Action.Taunt
        beq     t4, t5, _taunt
        nop
        lli     t5, BorisUSP.GROUND_ACTION
        beq     t4, t5, _keyboard
        nop
        lli     t5, BorisUSP.AIR_ACTION
        beq     t4, t5, _keyboard
        nop
        sltiu   t5, t4, 0x0100
        beqz    t5, _weapon
        nop
        li      t5, BorisMeleeData.ACTION_SIZE_TABLE
        addu    t5, t5, t4
        lbu     t4, 0x0000(t5)
        beqz    t4, _weapon
        nop
        lw      t6, BorisMeleeData.LEFT_HAND_STRUCT_OFFSET(t0)
        sw      t6, 0x0024(sp)
        lw      t7, 0x0050(t6)
        sw      t7, 0x0028(sp)
        lli     t5, 2
        li      t3, BorisMeleeData.RIGHT_2X_DISPLAY
        li      t7, BorisMeleeData.LEFT_2X_DISPLAY
        beq     t4, t5, _melee
        nop
        li      t3, BorisMeleeData.RIGHT_4X_DISPLAY
        li      t7, BorisMeleeData.LEFT_4X_DISPLAY
        _melee:
        li      t2, Character.BORIS_file_4_ptr
        lw      t2, 0x0000(t2)
        addu    t2, t2, t7
        sw      t2, 0x0050(t6)
        b       _draw
        nop

        // The entire taunt uses the original, unscaled bare hands. Deriving
        // this from action identity preserves selection and restores normal
        // weapon presentation immediately after any interruption.
        // The keyboard replaces the selected weapon for the whole Up B,
        // derived from action identity on every draw: completion or any
        // interruption immediately restores normal weapon presentation.
        _keyboard:
        li      t3, BorisUSPData.KEYBOARD_DISPLAY
        b       _draw
        nop

        _taunt:
        lw      t6, BorisMeleeData.LEFT_HAND_STRUCT_OFFSET(t0)
        sw      t6, 0x0024(sp)
        lw      t7, 0x0050(t6)
        sw      t7, 0x0028(sp)
        li      t3, BorisTauntData.RIGHT_HAND_DISPLAY
        li      t7, BorisTauntData.LEFT_HAND_DISPLAY
        b       _melee
        nop

        // Only the dedicated throw owns KNIFE_RELEASED. Show the authored
        // bare hand between a successful release and rearm; even a hidden
        // native hand form remains visible here, and its pointer is restored
        // unchanged after this synchronous traversal.
        _weapon:
        lw      t4, BorisNSP.SELECTED_WEAPON(t0)
        lli     t5, BorisKnifeData.WEAPON_ID
        bne     t4, t5, _gun_action
        nop
        lw      t4, 0x0024(t0)
        lli     t5, BorisNSP.KNIFE_GROUND_ACTION
        beq     t4, t5, _knife
        lli     t5, BorisNSP.KNIFE_AIR_ACTION
        bne     t4, t5, _gun_action
        nop
        _knife:
        lw      t4, BorisNSP.KNIFE_RELEASED(t0)
        beqz    t4, _draw
        nop
        li      t3, BorisKnifeData.HAND_DISPLAY_OFFSET
        b       _draw
        nop

        // Native moves reuse motion flags. They cannot request a stale muzzle
        // flash: both action identity and the current burst window must match.
        _gun_action:
        lw      t4, 0x0024(t0)
        addiu   t5, t4, -BorisNSP.GROUND_ACTION
        sltiu   t5, t5, 2
        bnez    t5, _burst
        nop
        addiu   t5, t4, -BorisNSP.EXTRA_GUN_ACTION_START
        sltiu   t5, t5, BorisNSP.EXTRA_GUN_ACTION_COUNT
        beqz    t5, _draw
        nop
        _burst:
        lw      t4, BorisNSP.GUN_VISIBLE(t0)
        beqz    t4, _draw
        nop
        lw      t4, BorisNSP.FLASH_END_FRAME(t0)
        beqz    t4, _draw
        nop
        lwc1    f4, BorisNSP.FLASH_END_FRAME(t0)
        lwc1    f6, 0x0078(a0)
        c.le.s  f4, f6
        nop
        bc1t    _draw
        nop
        lw      t3, BorisWeaponsData.FLASH_DISPLAY(v0)
        _draw:
        li      t2, Character.BORIS_file_4_ptr
        lw      t2, 0x0000(t2)
        addu    t2, t2, t3
        jal     NATIVE_DISPLAY
        sw      t2, 0x0050(t1)
        lw      t1, 0x001C(sp)
        lw      t2, 0x0020(sp)
        sw      t2, 0x0050(t1)
        lw      t1, 0x0024(sp)
        beqz    t1, _return
        nop
        lw      t2, 0x0028(sp)
        sw      t2, 0x0050(t1)
        _return:
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0030
    }
}
