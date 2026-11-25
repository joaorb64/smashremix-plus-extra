// Included inside scope Gengar. File 6 is a separate, immutable GPR1 resource.
// No per-port/global material state: actor-owned DObj links select each table.
scope Presentation {
    constant ATTRIBUTES_DEPENDENCY(0x0348)
    constant JOINT_COUNT(14)
    constant EXPRESSION_STRIDE(14 * 4)
    constant COSTUME_STRIDE(4 * 14 * 4)

    // a0 = fighter struct. Caller may destroy v0/v1/a0-a3/t0-t9/at.
    // ra, s0-s8, floating-point registers and stack are preserved.
    // Read through the main dependency, rather than a global file-6 pointer:
    // menus load main.bin too, and Tag Team/respawns get the correct residency.
    scope update_: {
        beqz    a0, _return
        nop
        lw      t0, 0x0008(a0)
        lli     at, Character.id.GENGAR
        bne     t0, at, _return
        nop
        lw      t0, 0x09C8(a0)                  // FTAttributes
        beqz    t0, _return
        nop
        lw      t0, ATTRIBUTES_DEPENDENCY(t0)    // relocated presentation header
        andi    at, t0, 3
        bnez    at, _return
        nop
        lui     at, 0x8000
        sltu    t1, t0, at
        bnez    t1, _return
        nop
        li      at, 0x807FFFE0                  // room to read the fixed header
        sltu    t1, at, t0
        bnez    t1, _return
        nop
        lw      t1, 0x0000(t0)
        li      at, 0x47505231                   // GPR1: refuse unrelated resources
        bne     t1, at, _return
        nop
        lw      t1, 0x0008(t0)
        lli     at, 1                           // version
        bne     t1, at, _return
        nop
        lw      t1, 0x000C(t0)
        lli     at, 8                           // costume count
        bne     t1, at, _return
        nop
        lw      t1, 0x0010(t0)
        lli     at, 4                           // expression count
        bne     t1, at, _return
        nop
        lw      t1, 0x0014(t0)
        lli     at, JOINT_COUNT
        bne     t1, at, _return
        nop
        lw      t1, 0x0004(t0)
        addiu   at, t0, 0x0040                  // relocated table is in this resource
        bne     t1, at, _return
        nop
        lw      t1, 0x0018(t0)                  // resource bytes include all streams
        sltiu   at, t1, 0x0740                  // minimum header + table size
        bnez    at, _return
        nop
        li      at, 0x0003FFFC
        sltu    at, t1, at
        beqz    at, _return
        nop
        addu    t2, t0, t1
        lui     at, 0x8080
        sltu    at, at, t2                      // full resource must fit RDRAM
        bnez    at, _return
        nop
        lw      t0, 0x0004(t0)                  // relocated variants table
        lbu     t1, 0x0010(a0)                  // costume is per fighter
        sltiu   at, t1, 8
        bnez    at, _costume_valid
        nop
        or      t1, r0, r0
        _costume_valid:
        // 224 bytes per costume: 256 - 32.
        sll     t2, t1, 8
        sll     t1, t1, 5
        subu    t2, t2, t1
        addu    t0, t0, t2
        lw      t1, 0x0024(a0)                  // current action (menus included)
        lli     t2, 0                           // default grin/reset
        lli     at, Action.Taunt
        beq     t1, at, _laugh
        nop
        sltiu   at, t1, Action.DamageHigh1
        bnez    at, _check_focused
        nop
        sltiu   at, t1, Action.Tumble + 1
        bnez    at, _hurt
        nop
        lli     at, Action.ShieldStun
        beq     t1, at, _hurt
        nop
        sltiu   at, t1, Action.ShieldBreak
        bnez    at, _check_focused
        nop
        sltiu   at, t1, Action.Sleep + 1
        bnez    at, _hurt
        nop
        _check_focused:
        sltiu   at, t1, Action.Jab1
        bnez    at, _selected
        nop
        lli     at, 0x00DC                      // shadow-emergence entry, facing 1
        beq     t1, at, _selected                // entry keeps the mischievous grin
        nop
        lli     at, 0x00DD                      // shadow-emergence entry, facing 2
        beq     t1, at, _selected
        nop
        // Normal attacks, aerials, rapid jab and Gengar's special states.
        sltiu   at, t1, 0x00F0
        beqz    at, _selected
        nop
        b       _selected
        lli     t2, 1
        _laugh:
        b       _selected
        lli     t2, 2
        _hurt:
        lli     t2, 3
        _selected:
        // 56 bytes per expression: 64 - 8.
        sll     t3, t2, 6
        sll     t2, t2, 3
        subu    t3, t3, t2
        addu    t0, t0, t3
        li      t4, joint_offsets
        lli     t5, JOINT_COUNT
        _loop:
        lhu     t6, 0x0000(t4)                  // per-fighter DObj pointer offset
        addu    t6, a0, t6
        lw      t6, 0x0000(t6)
        beqz    t6, _next
        nop
        lw      t6, 0x0050(t6)                  // DObjDLLink
        beqz    t6, _next
        nop
        lw      t7, 0x0000(t0)                  // immutable selected Gfx pointer
        // Tongue keeps its hidden-list/+8-visible contract. Reveal FAIR, or
        // the lick's authored extension/retraction window; reset all others.
        lli     at, 7                           // tongue's table index
        lli     t8, JOINT_COUNT
        subu    t8, t8, t5
        bne     t8, at, _install
        nop
        lw      t8, 0x0024(a0)
        lli     at, Action.AttackAirF
        beq     t8, at, _tongue_visible
        nop
        lli     at, 0x00E5                      // ground lick
        beq     t8, at, _lick_window
        nop
        lli     at, 0x00E6                      // air lick
        bne     t8, at, _install
        nop
        _lick_window:
        lw      t8, 0x0004(a0)                  // owning GObj
        beqz    t8, _install
        nop
        lw      t8, 0x0078(t8)                  // current animation frame, float
        // Unsigned IEEE754 comparisons are ordered for positive floats.
        // This avoids touching the renderer's FPU state (6 <= frame < 26).
        lui     at, 0x40C0                      // 6.0f
        sltu    at, t8, at
        bnez    at, _install
        nop
        lui     at, 0x41D0                      // 26.0f
        sltu    at, t8, at
        beqz    at, _install
        nop
        _tongue_visible:
        addiu   t7, t7, 8
        _install:
        sw      t7, 0x0004(t6)                  // only mutate this actor's link
        _next:
        addiu   t0, t0, 4
        addiu   t4, t4, 2
        addiu   t5, t5, -1
        bnez    t5, _loop
        nop
        _return:
        jr      ra
        nop
    }

    // Costume caller ABI: v1 = FP; a0 = previous costume. Tail call keeps ra.
    scope costume_update_: {
        j       update_
        or      a0, v1, r0
    }

    // CharEnvColor's battle/menu hook has s8=FP, t1=continuation. Preserve
    // every caller-visible register touched by update_, including a2 (selected
    // environment color address), t1 and t6 (cloaking/alpha state).
    scope render_update_: {
        addiu   sp, sp, -0x0050
        sw      ra, 0x0000(sp)
        sw      at, 0x0004(sp)
        sw      v0, 0x0008(sp)
        sw      v1, 0x000C(sp)
        sw      a0, 0x0010(sp)
        sw      a1, 0x0014(sp)
        sw      a2, 0x0018(sp)
        sw      a3, 0x001C(sp)
        sw      t0, 0x0020(sp)
        sw      t1, 0x0024(sp)
        sw      t2, 0x0028(sp)
        sw      t3, 0x002C(sp)
        sw      t4, 0x0030(sp)
        sw      t5, 0x0034(sp)
        sw      t6, 0x0038(sp)
        sw      t7, 0x003C(sp)
        sw      t8, 0x0040(sp)
        sw      t9, 0x0044(sp)
        jal     update_
        or      a0, s8, r0
        lw      ra, 0x0000(sp)
        lw      at, 0x0004(sp)
        lw      v0, 0x0008(sp)
        lw      v1, 0x000C(sp)
        lw      a0, 0x0010(sp)
        lw      a1, 0x0014(sp)
        lw      a2, 0x0018(sp)
        lw      a3, 0x001C(sp)
        lw      t0, 0x0020(sp)
        lw      t1, 0x0024(sp)
        lw      t2, 0x0028(sp)
        lw      t3, 0x002C(sp)
        lw      t4, 0x0030(sp)
        lw      t5, 0x0034(sp)
        lw      t6, 0x0038(sp)
        lw      t7, 0x003C(sp)
        lw      t8, 0x0040(sp)
        lw      t9, 0x0044(sp)
        addiu   sp, sp, 0x0050
        j       CharEnvColor.override_env_color_._return
        nop
    }

    OS.align(4)
    joint_offsets:
    dh (0x08E8 + ((1 + 4) * 4)), (0x08E8 + ((3 + 4) * 4)), (0x08E8 + ((4 + 4) * 4)), (0x08E8 + ((5 + 4) * 4))
    dh (0x08E8 + ((11 + 4) * 4)), (0x08E8 + ((12 + 4) * 4)), (0x08E8 + ((13 + 4) * 4)), (0x08E8 + ((15 + 4) * 4))
    dh (0x08E8 + ((19 + 4) * 4)), (0x08E8 + ((20 + 4) * 4)), (0x08E8 + ((21 + 4) * 4))
    dh (0x08E8 + ((25 + 4) * 4)), (0x08E8 + ((26 + 4) * 4)), (0x08E8 + ((27 + 4) * 4))
    OS.align(4)
}
