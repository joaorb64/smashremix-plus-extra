// PRIVATE Boris-only trial. No shared hooks/processes or source motion edits.
// Snapshot state exists only during synchronous wrapper -> SetStatus -> hook.
scope BorisJabBlend {
    constant EMPTY(0)
    constant ARMED(1)
    constant CAPTURED(2)
    constant STRIDE(0x430)

    // Basic actual actor/FP identity before any eligibility dereference.
    scope actor_: {
        andi t0, a0, 3
        bnez t0, _no
        nop
        lui t0, 0x8000
        sltu t1, a0, t0
        bnez t1, _no
        nop
        lui t0, 0x807F
        ori t0, t0, 0xF000
        sltu t1, a0, t0
        beqz t1, _no
        nop
        lw v0, 0x84(a0)
        andi t0, v0, 3
        bnez t0, _no
        nop
        lui t0, 0x8000
        sltu t1, v0, t0
        bnez t1, _no
        nop
        lui t0, 0x807F
        ori t0, t0, 0xF000
        sltu t1, v0, t0
        beqz t1, _no
        nop
        lw t0, 4(v0)
        bne t0, a0, _no
        nop
        lw t0, 8(v0)
        lli t1, Character.id.BORIS
        bne t0, t1, _no
        nop
        jr ra
        nop
        _no:
        jr ra
        or v0, r0, r0
    }

    // Returns the port-owned record; no actor field is written here.
    scope record_: {
        andi t0, a0, 3
        bnez t0, _no
        nop
        lui t0, 0x8000
        sltu t1, a0, t0
        bnez t1, _no
        nop
        lui t0, 0x807F
        ori t0, t0, 0xF000
        sltu t1, a0, t0
        beqz t1, _no
        nop
        lw t0, 8(a0)
        lli t1, Character.id.BORIS
        bne t0, t1, _no
        nop
        lbu t0, 0xD(a0)
        sltiu t1, t0, 4
        beqz t1, _no
        nop
        sll t1, t0, 10
        sll t2, t0, 5
        addu t1, t1, t2
        sll t2, t0, 4
        addu t1, t1, t2
        li v0, records
        jr ra
        addu v0, v0, t1
        _no:
        jr ra
        or v0, r0, r0
    }

    // Scrub every pointer/pose, retaining only the inert transaction epoch.
    scope clear_: {
        or t0, a0, r0
        addiu t1, a0, STRIDE
        _loop:
        addiu t2, a0, 0x2C
        beq t0, t2, _next
        nop
        sw r0, 0(t0)
        _next:
        addiu t0, t0, 4
        bne t0, t1, _loop
        nop
        jr ra
        nop
    }

    // Native synchronous owner frame: cookie/actor live in the arming frame.
    // The fixed callback/SetStatus/hook frame sum is below0x400 bytes.
    scope transaction_: {
        lw t0, 0x24(a0)
        andi t1, t0, 3
        bnez t1, _no
        nop
        sltu t1, sp, t0
        beqz t1, _no
        nop
        addiu t2, sp, 0x400
        sltu t1, t2, t0
        bnez t1, _no
        nop
        lw t1, 0x20(t0)
        lw t2, 0x2C(a0)
        bne t1, t2, _no
        nop
        lw t1, 0x24(t0)
        lw t2, 4(a0)
        bne t1, t2, _no
        nop
        li t0, 0x80046A60
        lw t1, 0(t0)
        lw t2, 0x20(a0)
        bne t1, t2, _no
        nop
        lli v0, 1
        jr ra
        nop
        _no:
        jr ra
        or v0, r0, r0
    }

    // a0 actor, a1 FP, a2 record or0, a3 compare-saved-pointers flag.
    // Complete fixed25 tree + finite/native16-envelope T/R + exact unit S.
    scope validate_: {
        addiu sp, sp, -0x50
        sw s0, 0x2C(sp)
        sw s1, 0x30(sp)
        sw s2, 0x34(sp)
        sw s3, 0x38(sp)
        sw s4, 0x3C(sp)
        sw s5, 0x40(sp)
        sw s6, 0x44(sp)
        sw s7, 0x48(sp)
        sw ra, 0x4C(sp)
        or s0, a0, r0
        or s1, a1, r0
        or s2, a2, r0
        or s3, a3, r0
        lui t0, 0x8000
        sltu t1, s0, t0
        bnez t1, _fail
        nop
        sltu t1, s1, t0
        bnez t1, _fail
        nop
        lui t0, 0x807F
        ori t0, t0, 0xF000
        sltu t1, s0, t0
        beqz t1, _fail
        nop
        sltu t1, s1, t0
        beqz t1, _fail
        nop
        or t0, s0, s1
        andi t0, t0, 3
        bnez t0, _fail
        nop
        lw t0, 0x84(s0)
        bne t0, s1, _fail
        nop
        lw t0, 4(s1)
        bne t0, s0, _fail
        nop
        lw t0, 8(s1)
        lli t1, Character.id.BORIS
        bne t0, t1, _fail
        nop
        lw t0, 0x198(s1)
        lli t1, 1
        bne t0, t1, _fail
        nop
        lbu t0, 0xD(s1)
        sltiu t0, t0, 4
        beqz t0, _fail
        nop
        lw t0, 0x8EC(s1)
        bnez t0, _fail
        nop
        lw t0, 0x8F0(s1)
        bnez t0, _fail
        nop
        lw t0, 0x8F4(s1)
        bnez t0, _fail
        nop
        lw t0, 0x95C(s1)
        bnez t0, _fail
        nop
        lw t0, 0x74(s0)
        beqz t0, _fail
        nop
        lui t1, 0x8000
        sltu t2, t0, t1
        bnez t2, _fail
        nop
        lui t1, 0x807F
        ori t1, t1, 0xFF00
        sltu t2, t0, t1
        beqz t2, _fail
        nop
        andi t1, t0, 3
        bnez t1, _fail
        nop
        lw t1, 0x10(t0)
        lw t2, 0x8F8(s1)
        bne t1, t2, _fail
        nop
        or s4, r0, r0
        addiu s5, s1, 0x8F8
        li s6, BorisJabBlendData.TREE
        _node:
        lw s7, 0(s5)
        lui t0, 0x8000
        sltu t1, s7, t0
        bnez t1, _fail
        nop
        lui t0, 0x807F
        ori t0, t0, 0xFF00
        sltu t1, s7, t0
        beqz t1, _fail
        nop
        andi t0, s7, 3
        bnez t0, _fail
        nop
        lw t0, 4(s7)
        bne t0, s0, _fail
        nop
        beqz s3, _duplicate
        sll t0, s4, 2
        addu t0, s2, t0
        lw t0, 0x40(t0)
        bne s7, t0, _fail
        nop
        _duplicate:
        addiu t0, s1, 0x8F8
        _duploop:
        beq t0, s5, _links
        nop
        lw t1, 0(t0)
        beq t1, s7, _fail
        nop
        addiu t0, t0, 4
        b _duploop
        nop
        _links:
        lw t0, 0(s6)
        bnez t0, _parent
        lw t1, 0x74(s0)
        b _parentcheck
        nop
        _parent:
        addu t0, s1, t0
        lw t1, 0(t0)
        _parentcheck:
        lw t2, 0x14(s7)
        bne t1, t2, _fail
        nop
        // Remaining expected links: child,next,previous.
        li t3, BorisJabBlendData.LINK_OFFSETS
        addiu t4, s6, 4
        lli t5, 3
        _link:
        lw t0, 0(t4)
        beqz t0, _null_link
        or t1, r0, r0
        addu t0, s1, t0
        lw t1, 0(t0)
        _null_link:
        lw t0, 0(t3)
        addu t0, s7, t0
        lw t2, 0(t0)
        bne t1, t2, _fail
        nop
        addiu t4, t4, 4
        addiu t3, t3, 4
        addiu t5, t5, -1
        bnez t5, _link
        nop
        li t3, BorisJabBlendData.TRS_OFFSETS
        or t4, r0, r0
        _axis:
        lw t0, 0(t3)
        addu t0, s7, t0
        lw t1, 0(t0)
        lui t2, 0x7F80
        and t5, t1, t2
        beq t5, t2, _fail
        nop
        lui t2, 0x7FFF
        ori t2, t2, 0xFFFF
        and t1, t1, t2
        sltiu t0, t4, 3
        bnez t0, _rotation
        sltiu t0, t4, 6
        bnez t0, _translation
        lui t2, 0x3F80
        lw t0, 0(t3)
        addu t0, s7, t0
        lw t1, 0(t0)
        bne t1, t2, _fail
        nop
        b _axisnext
        nop
        _rotation:
        lui t2, 0x4280 // abs<=64 radians, native16 envelope
        b _bounded
        nop
        _translation:
        lui t2, 0x4600 // abs<=8192 native units
        _bounded:
        sltu t0, t2, t1
        bnez t0, _fail
        nop
        _axisnext:
        addiu t3, t3, 4
        addiu t4, t4, 1
        sltiu t0, t4, 9
        bnez t0, _axis
        nop
        addiu s4, s4, 1
        addiu s5, s5, 4
        addiu s6, s6, 16
        sltiu t0, s4, 25
        bnez t0, _node
        nop
        lli v0, 1
        b _return
        nop
        _fail:
        or v0, r0, r0
        _return:
        lw s0, 0x2C(sp)
        lw s1, 0x30(sp)
        lw s2, 0x34(sp)
        lw s3, 0x38(sp)
        lw s4, 0x3C(sp)
        lw s5, 0x40(sp)
        lw s6, 0x44(sp)
        lw s7, 0x48(sp)
        lw ra, 0x4C(sp)
        jr ra
        addiu sp, sp, 0x50
    }

    // Callback wrappers preserve the exact existing return value.
    scope jab1_update_: {
        li a1, 0x8014E7B0
        j invoke_
        lli a2, 0xBF
    }
    scope jab1_interrupt_: {
        li a1, 0x8014E91C
        j invoke_
        lli a2, 0xBF
    }
    scope jab2_update_: {
        li a1, BorisMelee.jab2_main_
        j invoke_
        lli a2, 0xDC
    }
    scope jab2_interrupt_: {
        li a1, 0x8014E9B4
        j invoke_
        lli a2, 0xDC
    }
    scope jab3_update_: {
        li a1, BorisMelee.jab3_main_
        j invoke_
        or a2, r0, r0
    }

    scope invoke_: {
        addiu sp, sp, -0x50
        sw ra, 0x4C(sp)
        sw s0, 0x30(sp)
        sw s1, 0x34(sp)
        sw s2, 0x38(sp)
        sw s3, 0x3C(sp)
        sw s4, 0x40(sp)
        sw s5, 0x44(sp)
        or s0, a0, r0
        or s1, a1, r0
        or s2, a2, r0
        or s3, r0, r0
        or s4, r0, r0
        jal prime_
        nop
        beqz s2, _call
        nop
        jal actor_
        or a0, s0, r0
        beqz v0, _call
        nop
        or s5, v0, r0
        jal record_
        or a0, s5, r0
        beqz v0, _call
        nop
        or s3, v0, r0
        lw t0, 0(s3)
        bnez t0, _call // busy transaction belongs to another wrapper
        nop
        lw t0, 0xA0C(s5)
        bnez t0, _call // preserve unknown nonzero callback exactly
        nop
        lw t0, 0x24(s5)
        lli t1, 0xBF
        beq s2, t1, _from_jab1
        lli t1, 0xBF
        bne t0, t1, _call
        nop
        b _process
        nop
        _from_jab1:
        lli t1, 0xBE
        bne t0, t1, _call
        nop
        _process:
        li t0, 0x80046A60
        lw t0, 0(t0)
        beqz t0, _call
        nop
        lw t1, 0x18(t0)
        bne t1, s0, _call
        nop
        lw t0, 0x74(s0)
        lw t0, 0x78(t0)
        lui t1, 0x3F80
        bne t0, t1, _call
        nop
        or a0, s0, r0
        or a1, s5, r0
        or a2, r0, r0
        jal validate_
        or a3, r0, r0
        beqz v0, _call
        nop
        addiu t2, s5, 0x8F8
        lli t3, 25
        lui t1, 0x3F80
        _arm_rates:
        lw t4, 0(t2)
        lw t4, 0x78(t4)
        bne t4, t1, _call
        nop
        addiu t2, t2, 4
        addiu t3, t3, -1
        bnez t3, _arm_rates
        nop
        lw t0, 0x2C(s3)
        addiu s4, t0, 1
        bnez s4, _tag
        nop
        lli s4, 1
        _tag:
        sw s4, 0x2C(s3)
        lli t0, ARMED
        sw t0, 0(s3)
        sw s0, 4(s3)
        sw s5, 8(s3)
        lbu t0, 0xD(s5)
        sw t0, 0xC(s3)
        lw t0, 0x24(s5)
        sw t0, 0x10(s3)
        sw s2, 0x14(s3)
        lw t0, 0x78(s0)
        sw t0, 0x18(s3)
        lw t0, 0x1C(s5)
        sw t0, 0x1C(s3)
        li t0, 0x80046A60
        lw t0, 0(t0)
        sw t0, 0x20(s3)
        sw sp, 0x24(s3)
        sw s4, 0x20(sp)
        sw s0, 0x24(sp)
        sw r0, 0x28(s3)
        lw t0, 0x74(s0)
        sw t0, 0x30(s3)
        lw t0, 0x9C8(s5)
        sw t0, 0x34(s3)
        lhu t0, 0xE(s5)
        sw t0, 0x38(s3)
        lw t0, 0x198(s5)
        sw t0, 0x3C(s3)
        li t0, capture_
        sw t0, 0xA0C(s5)
        _call:
        jalr s1
        or a0, s0, r0
        sw v0, 0x28(sp)
        beqz s4, _return
        nop
        lw t0, 0x2C(s3)
        bne t0, s4, _return
        nop
        // Only the transaction which armed this row may clean it up.
        li t0, capture_
        lw t1, 0xA0C(s5)
        bne t0, t1, _clear
        nop
        sw r0, 0xA0C(s5)
        _clear:
        jal clear_
        or a0, s3, r0
        _return:
        lw v0, 0x28(sp)
        lw s0, 0x30(sp)
        lw s1, 0x34(sp)
        lw s2, 0x38(sp)
        lw s3, 0x3C(sp)
        lw s4, 0x40(sp)
        lw s5, 0x44(sp)
        lw ra, 0x4C(sp)
        jr ra
        addiu sp, sp, 0x50
    }

    // One-shot native FP+A0C callback: old body still exists here.
    scope capture_: {
        addiu sp, sp, -0x40
        sw ra, 0x3C(sp)
        sw s0, 0x28(sp)
        sw s1, 0x2C(sp)
        sw s2, 0x30(sp)
        sw s3, 0x34(sp)
        or s0, a0, r0
        jal actor_
        nop
        beqz v0, _end
        nop
        or s1, v0, r0
        jal record_
        or a0, s1, r0
        beqz v0, _end
        nop
        or s2, v0, r0
        lw t0, 0(s2)
        lli t1, ARMED
        bne t0, t1, _end
        nop
        lw t0, 4(s2)
        bne t0, s0, _end
        nop
        lw t0, 8(s2)
        bne t0, s1, _end
        nop
        lw t0, 0x24(s1)
        lw t1, 0x14(s2)
        bne t0, t1, _end
        nop
        lw t0, 0x78(s0)
        lw t1, 0x18(s2)
        bne t0, t1, _end
        nop
        li t0, 0x80046A60
        lw t0, 0(t0)
        lw t1, 0x20(s2)
        bne t0, t1, _end
        nop
        lw t0, 0x24(s2)
        sltu t1, sp, t0
        beqz t1, _end
        nop
        jal transaction_
        or a0, s2, r0
        beqz v0, _end
        nop
        or a0, s0, r0
        or a1, s1, r0
        or a2, r0, r0
        jal validate_
        or a3, r0, r0
        beqz v0, _end
        nop
        addiu t0, s1, 0x8F8
        addiu t1, s2, 0x40
        addiu t2, s2, 0xA4
        lli t3, 25
        _copy_node:
        lw t4, 0(t0)
        sw t4, 0(t1)
        li t5, BorisJabBlendData.TRS_OFFSETS
        lli t6, 9
        _copy_axis:
        lw t7, 0(t5)
        addu t7, t4, t7
        lw t8, 0(t7)
        sw t8, 0(t2)
        addiu t5, t5, 4
        addiu t2, t2, 4
        addiu t6, t6, -1
        bnez t6, _copy_axis
        nop
        addiu t0, t0, 4
        addiu t1, t1, 4
        addiu t3, t3, -1
        bnez t3, _copy_node
        nop
        lli t0, CAPTURED // publish only after the entire valid pose is stored
        sw t0, 0(s2)
        _end:
        lw s0, 0x28(sp)
        lw s1, 0x2C(sp)
        lw s2, 0x30(sp)
        lw s3, 0x34(sp)
        lw ra, 0x3C(sp)
        jr ra
        addiu sp, sp, 0x40
    }

    // Appended to the existing owned late hook; existing lifecycle stays first.
    scope on_status_: {
        addiu sp, sp, -0x40
        sw ra, 0x3C(sp)
        sw s0, 0x28(sp)
        sw s1, 0x2C(sp)
        sw s2, 0x30(sp)
        sw s3, 0x34(sp)
        or s0, a0, r0 // FP
        or s1, a1, r0 // new status
        or s2, a2, r0 // native previous status
        jal record_
        nop
        beqz v0, _end
        nop
        or s3, v0, r0
        lw a0, 4(s0)
        jal actor_
        nop
        bne v0, s0, _end
        nop
        lw t0, 0(s3)
        lli t1, CAPTURED
        bne t0, t1, _callbacks
        nop
        lw t0, 8(s3)
        bne t0, s0, _callbacks // never clear another actor's transaction
        nop
        lw t0, 4(s3)
        lw a0, 4(s0)
        bne t0, a0, _callbacks
        nop
        lw t0, 0x10(s3)
        bne t0, s2, _cancel
        nop
        lw t0, 0x14(s3)
        bne t0, s1, _cancel
        nop
        lli t0, 0xBF
        beq s1, t0, _check_from1
        lli t0, 0xDC
        bne s1, t0, _cancel
        nop
        lli t0, 0xBF
        bne s2, t0, _cancel
        nop
        b _transition_valid
        nop
        _check_from1:
        lli t0, 0xBE
        bne s2, t0, _cancel
        nop
        _transition_valid:
        jal transaction_
        or a0, s3, r0
        beqz v0, _cancel
        nop
        lw a0, 4(s0)
        lw t0, 0x74(a0)
        lw t1, 0x30(s3)
        bne t0, t1, _cancel
        nop
        lw t0, 0x9C8(s0)
        lw t1, 0x34(s3)
        bne t0, t1, _cancel
        nop
        lhu t0, 0xE(s0)
        lw t1, 0x38(s3)
        bne t0, t1, _cancel
        nop
        li t0, 0x80046A60
        lw t0, 0(t0)
        lw t1, 0x20(s3)
        bne t0, t1, _cancel
        nop
        or a1, s0, r0
        or a2, s3, r0
        jal validate_
        lli a3, 1
        beqz v0, _cancel
        nop
        // Stored words are revalidated in full before any body restoration.
        addiu t0, s3, 0xA4
        lli t1, 25
        _saved_node:
        lli t2, 0
        _saved_axis:
        lw t3, 0(t0)
        lui t4, 0x7F80
        and t5, t3, t4
        beq t5, t4, _cancel
        nop
        lui t4, 0x7FFF
        ori t4, t4, 0xFFFF
        and t3, t3, t4
        sltiu t4, t2, 3
        bnez t4, _saved_rot
        sltiu t4, t2, 6
        bnez t4, _saved_trans
        lui t4, 0x3F80
        lw t3, 0(t0)
        bne t3, t4, _cancel
        nop
        b _saved_next
        nop
        _saved_rot:
        lui t4, 0x4280
        b _saved_bound
        nop
        _saved_trans:
        lui t4, 0x4600
        _saved_bound:
        sltu t5, t4, t3
        bnez t5, _cancel
        nop
        _saved_next:
        addiu t0, t0, 4
        addiu t2, t2, 1
        sltiu t4, t2, 9
        bnez t4, _saved_axis
        nop
        addiu t1, t1, -1
        bnez t1, _saved_node
        nop
        lw a0, 4(s0)
        or a1, s3, r0
        jal install_
        or a2, s1, r0
        _cancel:
        lw t0, 0(s3)
        lli t1, CAPTURED
        bne t0, t1, _callbacks
        nop
        lw t0, 8(s3)
        bne t0, s0, _callbacks
        nop
        lw t0, 4(s3)
        lw t1, 4(s0)
        bne t0, t1, _callbacks
        nop
        jal transaction_
        or a0, s3, r0
        beqz v0, _callbacks
        nop
        jal clear_
        or a0, s3, r0
        _callbacks:
        lli t0, 0xBE
        beq s1, t0, _jab1
        lli t0, 0xBF
        beq s1, t0, _jab2
        lli t0, 0xDC
        beq s1, t0, _jab3
        nop
        b _end
        nop
        _jab1:
        li t0, jab1_update_
        sw t0, 0x9D4(s0)
        li t0, jab1_interrupt_
        b _end
        nop
        sw t0, 0x9DC(s0)
        _jab2:
        li t0, jab2_update_
        sw t0, 0x9D4(s0)
        li t0, jab2_interrupt_
        b _end
        nop
        sw t0, 0x9DC(s0)
        _jab3:
        li t0, jab3_update_
        sw t0, 0x9D4(s0)
        _end:
        lw s0, 0x28(sp)
        lw s1, 0x2C(sp)
        lw s2, 0x30(sp)
        lw s3, 0x34(sp)
        lw ra, 0x3C(sp)
        jr ra
        addiu sp, sp, 0x40
    }

    scope install_: {
        addiu sp, sp, -0x50
        sw ra, 0x4C(sp)
        sw s0, 0x30(sp)
        sw s1, 0x34(sp)
        sw s2, 0x38(sp)
        sw s3, 0x3C(sp)
        sw s4, 0x40(sp)
        sw s5, 0x44(sp)
        or s0, a0, r0
        or s1, a1, r0
        lw s2, 0x84(s0)
        lli t0, 0xBF
        bne a2, t0, _jab3
        nop
        li s3, BorisJabBlendData.JAB2_TARGET
        lui s4, 0x4080 // fixed4
        b _remove
        nop
        _jab3:
        li s3, BorisJabBlendData.JAB3_TARGET
        lui s4, 0x40A0 // fixed5
        _remove:
        addiu s5, s2, 0x8F8
        sw s5, 0x24(sp)
        lli t0, 25
        sw t0, 0x28(sp)
        _remove_loop:
        jal 0x80008EE4
        lw a0, 0(s5)
        lw t0, 0x28(sp)
        addiu t0, t0, -1
        sw t0, 0x28(sp)
        addiu s5, s5, 4
        bnez t0, _remove_loop
        nop
        lw s5, 0x24(sp)
        addiu t0, s1, 0xA4
        lli t1, 25
        _restore_node:
        lw t2, 0(s5)
        li t3, BorisJabBlendData.TRS_OFFSETS
        lli t4, 9
        _restore_axis:
        lw t5, 0(t3)
        addu t5, t2, t5
        lw t6, 0(t0)
        sw t6, 0(t5)
        addiu t0, t0, 4
        addiu t3, t3, 4
        addiu t4, t4, -1
        bnez t4, _restore_axis
        nop
        addiu s5, s5, 4
        addiu t1, t1, -1
        bnez t1, _restore_node
        nop
        lw s5, 0x24(sp)
        lli t0, 25
        sw t0, 0x28(sp)
        _tween:
        sw r0, 0x10(sp)
        sw s4, 0x14(sp)
        sw r0, 0x18(sp)
        sw r0, 0x1C(sp)
        sw r0, 0x20(sp)
        lw a0, 0(s5)
        or a1, r0, r0
        or a2, r0, r0
        jal 0x8000E8A8
        or a3, s3, r0
        lw t0, 0x28(sp)
        addiu t0, t0, -1
        sw t0, 0x28(sp)
        addiu s5, s5, 4
        bnez t0, _tween
        addiu s3, s3, 44
        // Apply0 only; original setter still performs its normal player/events1.
        jal 0x800E07D4
        or a0, s0, r0
        lw s0, 0x30(sp)
        lw s1, 0x34(sp)
        lw s2, 0x38(sp)
        lw s3, 0x3C(sp)
        lw s4, 0x40(sp)
        lw s5, 0x44(sp)
        lw ra, 0x4C(sp)
        jr ra
        addiu sp, sp, 0x50
    }

    // Recognize only the actual25 NULL-cursor descriptor-tween signature.
    // Abnormal rate/missed-clock branches are private negative/public blockers.
    scope prime_: {
        addiu sp, sp, -0x40
        sw ra, 0x3C(sp)
        sw s0, 0x28(sp)
        sw s1, 0x2C(sp)
        sw s2, 0x30(sp)
        sw s3, 0x34(sp)
        or s0, a0, r0
        jal actor_
        nop
        beqz v0, _end
        nop
        or s1, v0, r0
        lw t0, 0x24(s1)
        lli t1, 0xBF
        beq t0, t1, _jab2
        lli t1, 0xDC
        bne t0, t1, _end
        nop
        lui s2, 0x4080 // precontact4 forJAB3
        b _recognize
        nop
        _jab2:
        lui s2, 0x4040 // precontact3 forJAB2
        _recognize:
        or a0, s0, r0
        or a1, s1, r0
        or a2, r0, r0
        jal validate_
        or a3, r0, r0
        beqz v0, _end
        nop
        lw t0, 0x8F8(s1)
        lw t0, 0x70(t0)
        bnez t0, _end // validated ordinary baseline packet is untouched
        nop
        lw s3, 0x78(s0)
        li t0, 0x7F800000
        and t1, s3, t0
        beq t1, t0, _end
        nop
        bltz s3, _end
        nop
        addiu t0, s1, 0x8F8
        lli t1, 25
        or t8, r0, r0
        or t9, r0, r0
        _signature:
        lw t2, 0(t0)
        lw t3, 0x70(t2)
        bnez t3, _end
        nop
        lw t3, 0x7C(t2)
        beq t3, s3, _frame_ok
        nop
        lli t9, 1
        _frame_ok:
        lw t3, 0x78(t2)
        lui t4, 0x3F80
        beq t3, t4, _rate_ok
        nop
        lli t8, 1
        _rate_ok:
        bne s3, s2, _wait_ok
        lw t3, 0x74(t2)
        beq t3, t4, _wait_ok
        nop
        lli t9, 1
        _wait_ok:
        nop
        addiu t0, t0, 4
        addiu t1, t1, -1
        bnez t1, _signature
        nop
        bnez t8, _rate_fallback
        nop
        bnez t9, _missed_fallback
        nop
        lw t0, 0x74(s0)
        lw t0, 0x78(t0)
        lui t1, 0x3F80
        bne t0, t1, _rate_fallback
        nop
        sltu t0, s3, s2
        bnez t0, _end
        nop
        bne s3, s2, _missed_fallback
        nop
        b _handoff
        nop
        _rate_fallback:
        // Same actual clock handback only; this is not proof of rate equivalence.
        b _handoff
        nop
        _missed_fallback:
        // No clock repair: a missed NULL EOF stays a qualification negative.
        _handoff:
        or a0, s0, r0
        jal handoff_
        or a1, s3, r0
        _end:
        lw s0, 0x28(sp)
        lw s1, 0x2C(sp)
        lw s2, 0x30(sp)
        lw s3, 0x34(sp)
        lw ra, 0x3C(sp)
        jr ra
        addiu sp, sp, 0x40
    }

    // a0 actor,a1 actual SAME clock bits. Parse but never apply here.
    scope handoff_: {
        addiu sp, sp, -0x40
        sw ra, 0x3C(sp)
        sw s0, 0x28(sp)
        sw s1, 0x2C(sp)
        sw s2, 0x30(sp)
        sw s3, 0x34(sp)
        or s0, a0, r0
        or s3, a1, r0
        lw s1, 0x84(s0)
        lw t0, 0x9CC(s1)
        lw t1, 0x9D0(s1)
        bne t0, t1, _end
        nop
        lw t2, 0x24(s1)
        lli t3, 0xBF
        bne t2, t3, _br3
        lli t4, BorisJabBlendData.JAB2_BYTES
        b _ptrs
        nop
        _br3:
        lli t4, BorisJabBlendData.JAB3_BYTES
        _ptrs:
        lw t5, 0x9C4(s1)
        beqz t5, _end
        nop
        lw t5, 0x74(t5)
        sltu t6, t5, t4
        bnez t6, _end
        nop
        addu t4, t0, t4 // exact target payload end
        lui t5, 0x8000
        sltu t6, t0, t5
        bnez t6, _end
        nop
        lui t5, 0x8080
        sltu t6, t5, t4
        bnez t6, _end
        nop
        andi t6, t0, 3
        bnez t6, _end
        nop
        addiu t2, t0, 104
        lw t3, 0(t0)
        bne t2, t3, _end
        nop
        lli t5, 26
        or t6, t0, r0
        _ptrloop:
        lw t3, 0(t6)
        sltu t7, t3, t2
        bnez t7, _end
        nop
        sltu t7, t3, t4
        beqz t7, _end
        nop
        andi t7, t3, 3
        bnez t7, _end
        nop
        addiu t2, t3, 4
        addiu t6, t6, 4
        addiu t5, t5, -1
        bnez t5, _ptrloop
        nop
        addiu s2, s1, 0x8F8
        lli t0, 25
        sw t0, 0x20(sp)
        _remove:
        jal 0x80008EE4
        lw a0, 0(s2)
        lw t0, 0x20(sp)
        addiu t0, t0, -1
        sw t0, 0x20(sp)
        addiu s2, s2, 4
        bnez t0, _remove
        nop
        lw a0, 0x8F8(s1)
        lw a1, 0x9CC(s1)
        jal 0x800C87F4
        or a2, s3, r0
        addiu s2, s1, 0x8F8
        lli t0, 25
        sw t0, 0x20(sp)
        _parse:
        jal 0x800EC238
        lw a0, 0(s2)
        lw t0, 0x20(sp)
        addiu t0, t0, -1
        sw t0, 0x20(sp)
        addiu s2, s2, 4
        bnez t0, _parse
        nop
        _end:
        lw s0, 0x28(sp)
        lw s1, 0x2C(sp)
        lw s2, 0x30(sp)
        lw s3, 0x34(sp)
        lw ra, 0x3C(sp)
        jr ra
        addiu sp, sp, 0x40
    }

    align(16)
    records:
    fill STRIDE * 4, 0
    records_end:
}
