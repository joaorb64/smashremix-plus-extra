// Original finite hurley acting; prospective native proof required.
scope CuHurley {
    constant HAND_HURL(0x3c678)
    constant STAMP_OFFSET(0x3c118)
    constant HIGH_HAND_FIELD(0x3df4)
    constant HIGH_HAND_DL(0x1c6a8)
    constant LOW_HAND_FIELD(0x7b14)
    constant LOW_HAND_DL(0x1c6a8)
    constant STAMP0(0x1efffa)
    constant STAMP1(0xffff0000)
    constant STAMP2(0x0)
    constant STAMP3(0x945718ff)

    scope actor_: {
        lw v0,0x84(a0)
        beqz v0,_no
        nop
        lw t0,4(v0)
        bne t0,a0,_no
        nop
        lw t0,8(v0)
        lli t1,Character.id.CUCHULAINN
        bne t0,t1,_no
        nop
        jr ra
        nop
        _no:
        jr ra
        or v0,r0,r0
    }

    // All five aliases, no inherited smash/DownA or old B states.
    scope forward_: {
        lw t0,0x24(v0)
        addiu t0,t0,-0xC1
        sltiu t0,t0,5
        jr ra
        nop
    }

    // a0=owned GObj. v0=FP,v1=current model,t8=root,t9=right hand.
    // Verify actual high AND low resolved descriptor pointers, actual static
    // appended vertex words, both joint owners and the current native DLs.
    // Accept an already borrowed hurley for recursive drawing; caller decides
    // whether it owns a new borrow. Null/foreign default DLs never get changed.
    scope model_: {
        addiu sp,sp,-0x18
        sw ra,0x14(sp)
        jal actor_
        nop
        beqz v0,_no
        nop
        li t0,Character.CUCHULAINN_file_4_ptr
        lw v1,0(t0)
        beqz v1,_no
        nop
        andi t0,v1,3
        bnez t0,_no
        nop
        lw t8,0x8F8(v0)
        lw t9,0x928(v0)
        beqz t8,_no
        nop
        beqz t9,_no
        nop
        lw t0,4(t8)
        bne t0,a0,_no
        nop
        lw t0,4(t9)
        bne t0,a0,_no
        nop
        lw t0,0x50(t8)
        bnez t0,_no
        nop
        li t0,HIGH_HAND_FIELD
        addu t0,v1,t0
        lw t0,0(t0)
        li t1,HIGH_HAND_DL
        addu t1,v1,t1
        bne t0,t1,_no
        nop
        li t0,LOW_HAND_FIELD
        addu t0,v1,t0
        lw t0,0(t0)
        li t2,LOW_HAND_DL
        addu t2,v1,t2
        bne t0,t2,_no
        nop
        lw t0,0x50(t9)
        beq t0,t1,_stamp
        nop
        beq t0,t2,_stamp
        nop
        li t1,HAND_HURL
        addu t1,v1,t1
        bne t0,t1,_no
        nop
        _stamp:
        li t0,STAMP_OFFSET
        addu t0,v1,t0
        lw t1,0(t0)
        li t2,STAMP0
        bne t1,t2,_no
        nop
        lw t1,4(t0)
        li t2,STAMP1
        bne t1,t2,_no
        nop
        lw t1,8(t0)
        li t2,STAMP2
        bne t1,t2,_no
        nop
        lw t1,12(t0)
        li t2,STAMP3
        bne t1,t2,_no
        nop
        b _end
        nop
        _no:
        or v0,r0,r0
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x18
    }

    // Install outer hook before the retained initializer, whose native-only
    // replacement then leaves this wrapper in place. Foreign callbacks survive.
    scope initial_script_: {
        lw t0,4(v1)
        beqz t0,_old
        nop
        lw t1,0x84(t0)
        bne t1,v1,_old
        nop
        lw t1,8(v1)
        lli t2,Character.id.CUCHULAINN
        bne t1,t2,_old
        nop
        lw t1,0x2C(t0)
        li t2,0x800F293C
        beq t1,t2,_install
        li t2,CuSpecials.display_
        bne t1,t2,_old
        nop
        _install:
        li t1,display_
        sw t1,0x2C(t0)
        _old:
        j CuSpecials.initial_script_
        nop
    }

    // a0=already validated FP. Clear our descriptor only; all foreign pointers
    // and every flag except is_reflect stay unchanged.
    scope clear_owned_fp_: {
        lw t0,0x850(a0)
        li t1,CuHurleyData.head_reflector
        bne t0,t1,_end
        nop
        sw r0,0x850(a0)
        lw t0,0x18C(a0)
        li t1,0xFBFFFFFF
        and t0,t0,t1
        sw t0,0x18C(a0)
        _end:
        jr ra
        nop
    }

    // Two explicit predecessor callbacks, no mutable pointer cache. A foreign
    // callback cannot be replaced; it therefore cannot activate our reflector.
    scope cleanup_empty_: {
        addiu sp,sp,-0x18
        sw ra,0x14(sp)
        jal actor_
        nop
        beqz v0,_end
        nop
        li t0,cleanup_empty_
        lw t1,0xA0C(v0)
        bne t0,t1,_end
        nop
        sw r0,0xA0C(v0)
        jal clear_owned_fp_
        or a0,v0,r0
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x18
    }
    scope cleanup_old_: {
        addiu sp,sp,-0x20
        sw ra,0x1C(sp)
        sw a0,0x18(sp)
        jal actor_
        nop
        beqz v0,_end
        nop
        li t0,cleanup_old_
        lw t1,0xA0C(v0)
        bne t0,t1,_end
        nop
        li t0,CuSpecials.cleanup_
        sw t0,0xA0C(v0)
        jal clear_owned_fp_
        or a0,v0,r0
        jal CuSpecials.cleanup_
        lw a0,0x18(sp)
        _end:
        lw ra,0x1C(sp)
        jr ra
        addiu sp,sp,0x20
    }

    scope main_: {
        addiu sp,sp,-0x28
        sw ra,0x24(sp)
        sw a0,0x18(sp)
        jal actor_
        nop
        beqz v0,_end
        sw v0,0x1C(sp)
        jal forward_
        nop
        beqz t0,_end
        nop
        lw t0,0xA0C(v0)
        beqz t0,_empty
        li t1,CuSpecials.cleanup_
        beq t0,t1,_prior_old
        nop
        b _native
        nop
        _empty:
        li t0,cleanup_empty_
        b _store
        nop
        _prior_old:
        li t0,cleanup_old_
        _store:
        sw t0,0xA0C(v0)
        _native:
        jal 0x800D94C4
        lw a0,0x18(sp)
        lw a0,0x18(sp)
        jal actor_
        nop
        lw t0,0x1C(sp)
        bne t0,v0,_end
        nop
        beqz v0,_end
        nop
        jal forward_
        nop
        beqz t0,_end
        nop
        // Suppress stale owned state if display anatomy/model no longer fits.
        jal model_
        nop
        beqz v0,_clear_if_same
        nop
        lw t0,0xA0C(v0)
        li t1,cleanup_empty_
        beq t0,t1,_phase
        li t1,cleanup_old_
        bne t0,t1,_clear
        nop
        _phase:
        lwc1 f4,0x78(a0)
        lli t0,CuHurleyData.REFLECT_ON
        mtc1 t0,f6
        cvt.s.w f6,f6
        c.le.s f6,f4
        nop
        bc1f _clear
        lli t0,CuHurleyData.REFLECT_OFF
        mtc1 t0,f6
        cvt.s.w f6,f6
        c.lt.s f4,f6
        nop
        bc1f _clear
        nop
        lw t0,0x850(v0)
        li t1,CuHurleyData.head_reflector
        beqz t0,_activate
        nop
        bne t0,t1,_end
        nop
        _activate:
        sw t1,0x850(v0)
        lw t0,0x18C(v0)
        lui t1,0x0400
        or t0,t0,t1
        b _end
        sw t0,0x18C(v0)
        _clear_if_same:
        lw a0,0x18(sp)
        jal actor_
        nop
        lw t0,0x1C(sp)
        bne t0,v0,_end
        nop
        beqz v0,_end
        nop
        _clear:
        jal clear_owned_fp_
        or a0,v0,r0
        _end:
        lw ra,0x24(sp)
        jr ra
        addiu sp,sp,0x28
    }

    scope display_: {
        addiu sp,sp,-0x48
        sw ra,0x44(sp)
        sw a0,0x18(sp)
        jal actor_
        nop
        beqz v0,_native
        nop
        jal forward_
        nop
        beqz t0,_old
        nop
        // Never enter the old unconditional restore while in an owned forward
        // state, including outside visibility or a failed ownership guard.
        lwc1 f4,0x78(a0)
        lli t0,CuHurleyData.SHOW
        mtc1 t0,f6
        cvt.s.w f6,f6
        c.le.s f6,f4
        nop
        bc1f _native
        lli t0,CuHurleyData.HIDE
        mtc1 t0,f6
        cvt.s.w f6,f6
        c.lt.s f4,f6
        nop
        bc1f _native
        nop
        jal model_
        nop
        beqz v0,_native
        nop
        lw t0,0x50(t9)
        li t1,HAND_HURL
        addu t1,v1,t1
        beq t0,t1,_native // recursive borrow draws but does not restore another borrow
        nop
        sw v0,0x1C(sp)
        sw v1,0x20(sp)
        sw t8,0x24(sp)
        sw t9,0x28(sp)
        sw t0,0x2C(sp)
        sw t1,0x30(sp)
        sw t1,0x50(t9)
        jal 0x800F293C
        lw a0,0x18(sp)
        lw a0,0x18(sp)
        jal model_
        nop
        beqz v0,_end
        nop
        lw t0,0x1C(sp)
        bne v0,t0,_end
        nop
        lw t0,0x20(sp)
        bne v1,t0,_end
        nop
        lw t0,0x24(sp)
        bne t8,t0,_end
        nop
        lw t0,0x28(sp)
        bne t9,t0,_end
        nop
        lw t0,0x50(t9)
        lw t1,0x30(sp)
        bne t0,t1,_end
        nop
        // Even if native draw changed status, restore a still-owned borrow;
        // model/anatomy/owner/DL checks, rather than status alone, decide this.
        lw t0,0x2C(sp)
        b _end
        sw t0,0x50(t9)
        _old:
        jal CuSpecials.display_
        lw a0,0x18(sp)
        b _end
        nop
        _native:
        jal 0x800F293C
        lw a0,0x18(sp)
        _end:
        lw ra,0x44(sp)
        jr ra
        addiu sp,sp,0x48
    }
}
