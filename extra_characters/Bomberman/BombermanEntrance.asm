// Quiet45-tick arrival on Mario's DD/DE status slots.
// entry_script is a native jump-table CONTINUATION, not a callable GObj hook.
// s0=FTStruct,s1=GObj, saved native return/stack stay owned by the caller.
// Skip all donor effects at8013DD68; native entry setup/completion still own
// ghost/camera/tag bookkeeping, initial position, facing and saved floor line.
scope BombermanEntrance {
    scope begin_: {
        lw t0, 0x84(s1)
        bne t0, s0, _continue
        nop
        lw t0, 4(s0)
        bne t0, s1, _continue
        nop
        lw t0, 8(s0)
        lli t1, Character.id.BOMBERMAN
        bne t0, t1, _continue
        nop
        lw t0, 0xB1C(s0) // native entry.lr saved before the effect switch
        lli t1, 1
        beq t0, t1, _own
        addiu t2, r0, -1
        bne t0, t2, _continue
        nop
        _own:
        sw t0, 0x44(s0)
        sw r0, 0xB24(s0) // native entry.is_rotate
        sw r0, 0x17C(s0)
        _continue:
        j 0x8013DD68 // effect-free common continuation, before SetAir/SetStatus
        nop
    }

    scope eligible_: {
        or v0, r0, r0
        beqz a0, _end
        nop
        lw t0, 0x84(a0)
        beqz t0, _end
        nop
        lw t1, 8(t0)
        lli t2, Character.id.BOMBERMAN
        bne t1, t2, _end
        nop
        lw t1, 0x24(t0)
        addiu t1, t1, -0xDD
        sltiu v0, t1, 2
        _end:
        jr ra
        nop
    }

    scope main_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        nop
        beqz v0, _end
        nop
        lwc1 f4, 0x78(a0)
        mtc1 r0, f6
        c.le.s f4, f6
        nop
        bc1f _positive
        nop
        lw t1, 0x17C(t0)
        beqz t1, _end // valid first frame0; no premature completion
        nop
        b _complete
        nop
        _positive:
        lli t1, 1
        sw t1, 0x17C(t0)
        lli t1, 45
        mtc1 t1, f6
        cvt.s.w f6, f6
        c.le.s f6, f4
        nop
        bc1f _end
        nop
        _complete:
        // Native generic completion restores saved entry_pos/floor/lr and
        // transitions through actual Wait. No donor file/effect is consulted.
        sw r0, 0x78(a0)
        sw r0, 0x17C(t0)
        lw ra, 0x14(sp)
        addiu sp, sp, 0x20
        j 0x8013DA94
        nop
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }

    scope physics_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        jal eligible_
        nop
        beqz v0, _end
        nop
        // Stage translation stays at the spawn while the body performs the
        // authored gesture. No TransN, gravity, donor pipe, or extra movement.
        sw r0, 0x48(t0)
        sw r0, 0x4C(t0)
        sw r0, 0x50(t0)
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope collision_: {
        jr ra
        nop
    }
    OS.align(4)
    moveset:
    Moveset.END()
}
