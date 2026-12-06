// Draft for package adoption after coordinator's compiled native checks.
// Three original source quads, each in one native attached drawing GObj.
// No persistent global handles, fighter scratch, or new skeleton/figatree rows.
// Native US: gcMakeGObjSPAfter=80009968, gcAddDObjForGObj=800092D0,
// gcAddXObjForDObjFixed=80008CC0, gcEjectGObj=80009A84.
scope BombermanSprites {
    constant MAGIC(0x424D5350)
    constant OWNED_LINK_HEAD(0x80046724) // native GObj link13, not a private list
    constant FIGHTER_LINK_HEAD(0x800466FC)
    constant JOINT_ARRAY(0x8E8)
    constant HEADER_BYTES(0x70)
    constant ROW_BYTES(0x20)

    // a0 is only compared to live native list members before dereference.
    // v0 live FTStruct, or zero. Bounded list traversal never follows owner.
    scope live_fighter_: {
        li t8,FIGHTER_LINK_HEAD
        lw t8,0(t8)
        lli t9,16
        _scan:
        beqz t8,_none
        nop
        beq t8,a0,_found
        addiu t9,t9,-1
        beqz t9,_none
        nop
        b _scan
        lw t8,4(t8)
        _found:
        jr ra
        lw v0,0x84(t8)
        _none:
        jr ra
        or v0,r0,r0
    }

    // Only our already-owned native GObj may call this. v0=valid actor,
    // v1=live owner FTStruct. Reacquire all fighter joints on every call.
    // On invalid input this performs no allocation, destruction or owner write.
    scope refresh_: {
        addiu sp,sp,-0x30
        sw ra,0x14(sp)
        sw s0,0x18(sp)
        sw s1,0x1C(sp)
        sw s2,0x20(sp)
        or s0,a0,r0
        lw t0,0(s0)
        li t1,MAGIC
        subu t0,t0,t1
        sltiu t1,t0,3
        beqz t1,_invalid
        sw t0,0x24(sp)
        jal live_fighter_
        lw a0,0x84(s0)
        beqz v0,_invalid
        or s1,v0,r0
        lw t0,4(s1)
        lw t1,0x84(s0)
        bne t0,t1,_invalid
        nop
        lw t0,8(s1)
        lli t1,Character.id.BOMBERMAN
        bne t0,t1,_invalid
        nop
        lw s2,0x74(s0)
        beqz s2,_invalid
        nop
        lw t0,4(s2)
        bne t0,s0,_invalid
        nop
        lw t0,0x7C(s2) // raw FTStruct identity in own unanimated DObj.anim_frame
        bne t0,s1,_invalid
        nop
        lw t0,0x14(s2)
        lli t1,1
        bne t0,t1,_invalid
        nop
        lbu t0,0x56(s2)
        lli t1,3
        bne t0,t1,_invalid
        nop
        lw t0,0x58(s2)
        beqz t0,_invalid
        nop
        lbu t0,4(t0)
        lli t1,0x4F
        bne t0,t1,_invalid
        nop
        lw t0,0x5C(s2)
        beqz t0,_invalid
        nop
        lbu t0,4(t0)
        lli t1,0x12
        bne t0,t1,_invalid
        nop
        lw t0,0x60(s2)
        beqz t0,_invalid
        nop
        lbu t0,4(t0)
        lli t1,0x2C
        bne t0,t1,_invalid
        nop
        li t0,Character.BOMBERMAN_file_7_ptr
        lw t0,0(t0)
        beqz t0,_invalid
        nop
        lw t1,0(t0)
        li t2,MAGIC
        bne t1,t2,_invalid
        nop
        lw t1,4(t0)
        lli t2,3
        bne t1,t2,_invalid
        nop
        lw t1,8(t0)
        sltiu t2,t1,HEADER_BYTES
        bnez t2,_invalid
        nop
        lui t2,1
        sltu t2,t1,t2
        beqz t2,_invalid
        addu t1,t1,t0
        lw t2,0x24(sp)
        sll t2,t2,5
        addu t2,t2,t0
        addiu t2,t2,0x10
        lw t3,4(t2)
        addiu t4,t0,HEADER_BYTES
        sltu t4,t3,t4
        bnez t4,_invalid
        addiu t4,t3,8
        sltu t4,t1,t4
        bnez t4,_invalid
        andi t4,t3,7
        bnez t4,_invalid
        nop
        lw t4,0(t2)
        sltiu t5,t4,37
        beqz t5,_invalid
        sll t4,t4,2
        addu t4,t4,s1
        lw t4,JOINT_ARRAY(t4)
        beqz t4,_invalid
        nop
        sw t4,0x84(s2) // reacquired live attachment
        sw t3,0x50(s2) // reacquired current loaded resource DL
        lw t3,8(t2)
        sw t3,0x1C(s2)
        lw t3,12(t2)
        sw t3,0x20(s2)
        lw t3,16(t2)
        sw t3,0x24(s2)
        // Source circular sprites are hidden with the owner or attachment.
        // Cloak hides them completely rather than leaving opaque pink circles.
        lw t0,0x84(s0)
        lw t0,0x7C(t0)
        andi t0,t0,1
        bnez t0,_hide
        nop
        lbu t0,0x18D(s1)
        andi t0,t0,1
        bnez t0,_hide
        nop
        lw t0,0xB4C(s1)
        bnez t0,_hide // debugger collision/electric-only display modes
        nop
        lbu t0,0x54(t4)
        andi t0,t0,3
        bnez t0,_hide
        nop
        // Check every live parent, so hidden torso/head hides descendants too.
        or t0,t4,r0
        lli t1,37
        _parents:
        lbu t3,0x54(t0)
        andi t3,t3,2
        bnez t3,_hide
        nop
        lw t0,0x14(t0)
        lli t3,1
        beq t0,t3,_cloak
        addiu t1,t1,-1
        beqz t0,_hide
        nop
        bnez t1,_parents
        nop
        b _hide
        nop
        _cloak:
        lbu t0,0xD(s1)
        sltiu t1,t0,4
        beqz t1,_show
        nop
        li t1,Item.CloakingDevice.cloaked_players
        addu t1,t1,t0
        lbu t1,0(t1)
        bnez t1,_hide
        nop
        _show:
        sb r0,0x54(s2)
        b _valid
        nop
        _hide:
        lli t0,2
        sb t0,0x54(s2)
        _valid:
        lli v0,1
        b _end
        or v1,s1,r0
        _invalid:
        or v0,r0,r0
        or v1,r0,r0
        _end:
        or a0,s0,r0
        lw ra,0x14(sp)
        lw s0,0x18(sp)
        lw s1,0x1C(sp)
        lw s2,0x20(sp)
        jr ra
        addiu sp,sp,0x30
    }

    scope update_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        jal refresh_
        nop
        bnez v0,_end
        nop
        jal 0x80009A84 // only our callback's owned native GObj
        nop
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
    }

    scope display_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        jal refresh_
        nop
        beqz v0,_end // no destruction during a camera traversal
        nop
        lw t0,0x74(a0)
        lbu t0,0x54(t0)
        bnez t0,_end
        nop
        jal 0x80013E68 // native root-DObj renderer and camera-aware matrix cache
        nop
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
    }

    // Call from a balanced initial-script wrapper before tail-jumping to
    // Mario's original internal switch label; also from on_action_changed.
    // a0=fighter GObj. Native link membership and source identity precede writes.
    scope ensure_: {
        addiu sp,sp,-0x50
        sw ra,0x14(sp)
        sw s0,0x18(sp)
        sw s1,0x1C(sp)
        sw s2,0x20(sp)
        sw s3,0x24(sp)
        sw s4,0x28(sp)
        sw s5,0x2C(sp)
        or s0,a0,r0
        jal live_fighter_
        nop
        beqz v0,_end
        or s1,v0,r0
        lw t0,8(s1)
        lli t1,Character.id.BOMBERMAN
        bne t0,t1,_end
        nop
        li t0,Character.BOMBERMAN_file_7_ptr
        lw t0,0(t0)
        beqz t0,_end
        nop
        lw t1,0(t0)
        li t2,MAGIC
        bne t1,t2,_end
        nop
        or s2,r0,r0
        _part:
        li s3,MAGIC
        addu s3,s3,s2
        li t0,OWNED_LINK_HEAD
        lw t0,0(t0)
        lli t1,256
        _scan:
        beqz t0,_create
        nop
        lw t2,0(t0)
        bne t2,s3,_next
        nop
        lw t2,0x84(t0)
        bne t2,s0,_next
        nop
        lw t2,0x74(t0)
        beqz t2,_next
        nop
        lw t2,0x7C(t2)
        beq t2,s1,_advance
        nop
        _next:
        addiu t1,t1,-1
        beqz t1,_end // refuse duplicate creation if bounded inventory is incomplete
        nop
        b _scan
        lw t0,4(t0)
        _create:
        or a0,s3,r0
        li a1,update_
        lli a2,13
        jal 0x80009968
        lui a3,0x8000
        beqz v0,_end
        or s4,v0,r0
        sw s0,0x84(s4)
        or a0,s4,r0
        jal 0x800092D0
        or a1,r0,r0
        beqz v0,_partial
        or s5,v0,r0
        sw s1,0x7C(s5)
        or a0,s5,r0
        lli a1,0x4F
        jal 0x80008CC0
        or a2,r0,r0
        beqz v0,_partial
        nop
        or a0,s5,r0
        lli a1,0x12
        jal 0x80008CC0
        or a2,r0,r0
        beqz v0,_partial
        nop
        or a0,s5,r0
        lli a1,0x2C
        jal 0x80008CC0
        or a2,r0,r0
        beqz v0,_partial
        nop
        or a0,s4,r0
        jal refresh_
        nop
        beqz v0,_partial
        nop
        or a0,s4,r0
        li a1,display_
        lbu a2,0xD(s0) // same native camera/DL link as owning fighter
        lui a3,0x8000
        addiu t0,r0,-1
        jal 0x80009DF4
        sw t0,0x10(sp)
        b _advance
        nop
        _partial:
        jal 0x80009A84
        or a0,s4,r0
        _advance:
        addiu s2,s2,1
        sltiu t0,s2,3
        bnez t0,_part
        nop
        _end:
        lw ra,0x14(sp)
        lw s0,0x18(sp)
        lw s1,0x1C(sp)
        lw s2,0x20(sp)
        lw s3,0x24(sp)
        lw s4,0x28(sp)
        lw s5,0x2C(sp)
        jr ra
        addiu sp,sp,0x50
    }

    // a0=FTStruct under Character.on_action_changed's existing convention.
    scope on_action_changed_: {
        j ensure_
        lw a0,4(a0)
    }
}
