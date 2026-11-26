// Damage-linked outgoing strength and transient per-actor native red overlay.
// Original gamekorp texture bytes and every shared/costume palette stay intact.
read32 achilles_stale_entry_0, "../../../smashremix/roms/original.z64", 0x65D4C
read32 achilles_stale_entry_1, "../../../smashremix/roms/original.z64", 0x65D50
read32 achilles_native_initial, "../../../smashremix/roms/original.z64", 0xAB2B0
read32 achilles_native_color_rgba, "../../../smashremix/roms/original.z64", 0x6D000
read32 achilles_native_color_flags, "../../../smashremix/roms/original.z64", 0x6E604
if achilles_stale_entry_0 != 0x27BDFFE8 {
    error "Unknown native stale-damage prologue0"
}
if achilles_stale_entry_1 != 0xAFA5001C {
    error "Unknown native stale-damage prologue1"
}
if achilles_native_color_rgba != 0x90820A68 {
    error "Unknown native per-fighter color1 RGBA ABI"
}
if achilles_native_color_flags != 0x8FD80A88 {
    error "Unknown native per-fighter colanim flags ABI"
}
scope AchillesStrength {
    OS.patch_start(0x65D4C,0x800EA54C)
    j stale_damage_
    nop
    OS.patch_end()

    // Native a0=attacking port,a1=raw damage,a2=attack ID,a3=motion count.
    // Native stale processing then scales this once for a direct hit or throw.
    // No incoming damage multiplier, global cached attacker or actor palette.
    scope stale_damage_: {
        addiu sp,sp,-0x50
        sw t0,0x10(sp)
        sw t1,0x14(sp)
        sw t2,0x18(sp)
        sw t3,0x1C(sp)
        sw t4,0x20(sp)
        sw t5,0x24(sp)
        sw t6,0x28(sp)
        sw t7,0x2C(sp)
        swc1 f4,0x30(sp)
        swc1 f6,0x34(sp)
        swc1 f8,0x38(sp)
        sltiu t0,a0,4
        beqz t0,_restore
        nop
        blez a1,_restore
        nop
        lui t0,0x8004
        lw t0,0x66FC(t0) // actual native live fighter GObj list
        lli t1,16
        or t2,r0,r0 // number of valid live actors sharing this port
        or t3,r0,r0 // unique candidate, never cached beyond this synchronous call
        _loop:
        beqz t0,_complete
        nop
        beqz t1,_restore // cyclic/overlong list is ambiguous: preserve native input
        nop
        addiu t1,t1,-1
        lw t4,0(t0)
        lli t5,0x3E8
        bne t4,t5,_next
        nop
        lw t4,0x84(t0)
        beqz t4,_next
        nop
        andi t5,t4,3
        bnez t5,_restore
        nop
        lw t5,4(t4)
        bne t5,t0,_restore // replaced/stale reciprocal ownership fails closed
        nop
        lbu t5,0xD(t4)
        bne t5,a0,_next
        nop
        addiu t2,t2,1
        sltiu t5,t2,2
        beqz t5,_restore // even another character on that port is ambiguity
        nop
        or t3,t4,r0
        _next:
        b _loop
        lw t0,4(t0)
        _complete:
        lli t4,1
        bne t2,t4,_restore
        nop
        lw t4,8(t3)
        lli t5,Character.id.ACHILLES
        bne t4,t5,_restore
        nop
        lw t4,0x2C(t3)
        slti t5,t4,AchillesMovesData.ANGER_FIRST
        bnez t5,_restore
        nop
        lli t6,1
        slti t5,t4,AchillesMovesData.ANGER_SECOND
        bnez t5,_scale
        nop
        lli t6,2
        slti t5,t4,AchillesMovesData.ANGER_THIRD
        bnez t5,_scale
        nop
        lli t6,3
        _scale:
        sll t6,t6,2
        li t7,AchillesMovesData.multipliers
        addu t7,t7,t6
        lwc1 f6,0(t7)
        mtc1 a1,f4
        cvt.s.w f4,f4
        mul.s f4,f4,f6
        li t7,0x3F7FBE77 // native-style ceil bias0.999; no repeated hitbox mutation
        mtc1 t7,f8
        add.s f4,f4,f8
        trunc.w.s f4,f4
        mfc1 a1,f4
        _restore:
        lwc1 f4,0x30(sp)
        lwc1 f6,0x34(sp)
        lwc1 f8,0x38(sp)
        lw t0,0x10(sp)
        lw t1,0x14(sp)
        lw t2,0x18(sp)
        lw t3,0x1C(sp)
        lw t4,0x20(sp)
        lw t5,0x24(sp)
        lw t6,0x28(sp)
        lw t7,0x2C(sp)
        addiu sp,sp,0x50
        addiu sp,sp,-0x18 // displaced native prologue, both words preserved
        j 0x800EA554
        sw a1,0x1C(sp)
    }
    scope tier_: {
        slti t0,a0,AchillesMovesData.ANGER_FIRST
        bnez t0,_end
        or v0,r0,r0
        slti t0,a0,AchillesMovesData.ANGER_SECOND
        bnez t0,_end
        lli v0,1
        slti t0,a0,AchillesMovesData.ANGER_THIRD
        bnez t0,_end
        lli v0,2
        lli v0,3
        _end:
        jr ra
        nop
    }
    scope initial_script_: {
        lw t0,4(v1)
        lw t1,0x2C(t0)
        li t2,0x800F293C
        bne t1,t2,_continue
        nop
        li t1,display_
        sw t1,0x2C(t0)
        _continue:
        j achilles_native_initial
        nop
    }
    scope display_: {
        addiu sp,sp,-0x30
        sw ra,0x20(sp)
        sw a0,0x24(sp)
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.ACHILLES
        bne t1,t2,_native
        nop
        lbu t1,0xA88(t0) // actual GMColAnim.is_use_color1
        andi t2,t1,0x80
        bnez t2,_native // native damage/invincibility overlays keep priority
        nop
        sw t0,0x18(sp)
        sw t1,0x1C(sp)
        jal tier_
        lw a0,0x2C(t0)
        beqz v0,_native
        nop
        lw t0,0x18(sp)
        lw t1,0xA68(t0) // actual per-fighter native color1 RGBA
        sw t1,0x28(sp)
        sll t1,v0,2
        li t2,AchillesMovesData.anger_colors
        addu t2,t2,t1
        lw t2,0(t2)
        sw t2,0xA68(t0)
        lbu t1,0xA88(t0)
        ori t1,t1,0x80
        sb t1,0xA88(t0)
        jal 0x800F293C
        lw a0,0x24(sp)
        lw t0,0x18(sp)
        lw t1,0x28(sp)
        sw t1,0xA68(t0)
        lw t1,0x1C(sp)
        sb t1,0xA88(t0)
        b _end
        nop
        _native:
        jal 0x800F293C
        lw a0,0x24(sp)
        _end:
        lw ra,0x20(sp)
        jr ra
        addiu sp,sp,0x30
    }
}
