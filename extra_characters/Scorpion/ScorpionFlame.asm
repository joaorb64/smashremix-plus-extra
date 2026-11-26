// Actual saved tongue/core geometry, finite native weapons and swept collision.
// No unrendered fighter hitboxes; no persistent weapon handles in FTStruct.
scope ScorpionFlame {
    constant OWNER(0x29C)
    constant OWNER_FP(0x2A0)
    constant EPOCH(0x2A4)
    constant PORT(0x2A8)
    constant RADIUS(0x128)
    read32 allocation, "../../../smashremix/roms/original.z64", 0xDFEF8
    read32 stride, "../../../smashremix/roms/original.z64", 0xDFF10
    if allocation != 0x24045800 || stride != 0x252502C0 || PORT+4 > 0x2BC {
        error "Scorpion flame scratch exceeds pinned native WP status allocation"
    }
    OS.align(16)
    epochs:; dw 0,0,0,0
    projectile:
    dw 0x01000000, 0x15, ScorpionFlameData.file_ptr, 0, 0x1C000000
    dw update_, map_, destroy_, destroy_, destroy_, destroy_, destroy_, destroy_
    dw 0,0,0

    scope emit_: {
        addiu sp, sp, -0x50
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        sw s1, 0x3C(sp)
        jal ScorpionSpecial.eligible_
        lli a1, 1
        beqz v0, _end
        nop
        lbu t1, 0xD(t0)
        sltiu t2, t1, 4
        beqz t2, _end
        sw t1, 0x30(sp)
        sw t0, 0x34(sp)
        li t1, ScorpionSpecialData.muzzle
        lw t2, 0(t1)
        lw t3, 4(t1)
        lw t4, 8(t1)
        sw t2, 0x20(sp)
        sw t3, 0x24(sp)
        sw t4, 0x28(sp)
        lw a0, ScorpionSpecialData.HEAD_STRUCT_OFFSET(t0)
        beqz a0, _end
        nop
        jal 0x800EDF24 // real head joint point; local point remains unscaled
        addiu a1, sp, 0x20
        lw a0, 0x18(sp)
        lw s1, 0x84(a0) // Remix's real saved-caller fighter constructor ABI
        li a1, projectile
        addiu a2, sp, 0x20
        jal 0x801655C8 // actual native allocation/display/physics/collision object
        lui a3, 0x8000 // includes initial parent->muzzle collision projection
        beqz v0, _end // pool exhaustion is finite; cursor already claimed
        nop
        sw v0, 0x38(sp)
        lw t0, 0x84(v0)
        lw t1, 0x18(sp)
        sw t1, OWNER(t0)
        lw t1, 0x34(sp)
        sw t1, OWNER_FP(t0)
        lw t2, 0x30(sp)
        sw t2, PORT(t0)
        sll t2, t2, 2
        li t3, epochs
        addu t3, t3, t2
        lw t3, 0(t3)
        sw t3, EPOCH(t0)
        lli t3, ScorpionSpecialData.FLAME_LIFETIME
        sw t3, 0x268(t0)
        li t3, destroy_
        sw t3, 0x298(t0)
        lw t3, 0x18(t0)
        mtc1 t3, f4
        cvt.s.w f4, f4
        li t3, ScorpionSpecialData.flame_speed
        lwc1 f6, 0(t3)
        mul.s f6, f6, f4
        swc1 f6, 0x20(t0)
        sw r0, 0x24(t0)
        sw r0, 0x28(t0)
        // wpManager does not inherit FTAttributes.size. That default is baked
        // in the saved prop exactly once; only optional Size is applied here.
        li t3, Size.multiplier_table
        addu t3, t3, t2
        lwc1 f6, 0(t3)
        lw t3, 0x74(v0)
        mul.s f4, f4, f6
        swc1 f4, 0x40(t3)
        swc1 f6, 0x44(t3)
        swc1 f6, 0x48(t3)
        lwc1 f4, RADIUS(t0)
        mul.s f4, f4, f6
        swc1 f4, RADIUS(t0)
        // Scale native map bounds together with the rendered/physical cloud.
        lwc1 f4, 0x64(t0)
        mul.s f4, f4, f6
        swc1 f4, 0x64(t0)
        lwc1 f4, 0x68(t0)
        mul.s f4, f4, f6
        swc1 f4, 0x68(t0)
        lwc1 f4, 0x6C(t0)
        mul.s f4, f4, f6
        swc1 f4, 0x6C(t0)
        lwc1 f4, 0x70(t0)
        mul.s f4, f4, f6
        swc1 f4, 0x70(t0)
        _end:
        lw s1, 0x3C(sp)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x50
    }
    scope owner_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        lw t0, 0x84(a0)
        jal ScorpionSpear.live_fighter_
        lw a0, OWNER(t0)
        beqz v0, _end
        nop
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lw t1, OWNER_FP(t0)
        bne t1, v0, _none
        nop
        lw t1, 8(v0)
        lli t2, Character.id.SCORPION
        bne t1, t2, _none
        nop
        lw t1, 0x24(v0)
        addiu t1, t1, -ScorpionSpecial.DSP_GROUND
        sltiu t1, t1, 2
        beqz t1, _none
        nop
        lbu t1, 0xD(v0)
        sltiu t2, t1, 4
        beqz t2, _none
        nop
        lw t2, PORT(t0)
        bne t1, t2, _none
        sll t1, t1, 2
        li t2, epochs
        addu t2, t2, t1
        lw t2, 0(t2)
        lw t1, EPOCH(t0)
        beq t1, t2, _end
        nop
        _none:
        or v0, r0, r0
        _end:
        lw a0, 0x18(sp)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope update_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal owner_
        nop
        beqz v0, _remove
        nop
        lw a0, 0x18(sp)
        jal 0x80167FE8 // actual native lifetime decrement/check
        lw a0, 0x84(a0)
        b _end
        nop
        _remove:
        lli v0, 1
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope map_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal owner_
        nop
        beqz v0, _remove
        nop
        jal 0x80167A58 // actual swept weapon map collision, no unchecked warp
        lw a0, 0x18(sp)
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lhu t1, 0x82(t0)
        andi t1, t1, 0xC21
        sltu v0, r0, t1
        b _end
        nop
        _remove:
        lli v0, 1
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope destroy_: {
        // Hurt/shield/clang/reflect/absorb/dead all remove this finite puff.
        // No owner/target field writes, no stolen spear handle, no reflection
        // control callback retained after owner interruption/KO/swap.
        jr ra
        lli v0, 1
    }
}
