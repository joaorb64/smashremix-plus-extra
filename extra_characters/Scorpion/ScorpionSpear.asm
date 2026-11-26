// First custom spear: native swept projectile contact and bounded hitstun drag.
// Victims stay in native damage states/physics/map collision; no teleport/grab.
// US layout anchors: WP attack_records 0x214(4*8), damage state hitstun 0xB18.
scope ScorpionSpear {
    constant OWNER(0x29C)
    constant PHASE(0x2A0) // 0 outbound,1 hurt-contact pull,2 non-damaging return
    constant VICTIM(0x2A4)
    constant VICTIM_FP(0x2A8)
    constant TIMER(0x2AC)
    constant OWNER_FP(0x2B0)
    constant CONTACT_Y(0x2B4)
    constant VICTIM_STAMP(0x2B8) //damage_count16 | damage_stat_count16
    constant WP_STATUS_BEGIN(0x29C)
    constant WP_DISPLAY_MODE(0x2BC)
    constant WP_ALLOCATION_SIZE(0x2C0)
    // Verify actual pinned US allocation and stride, rather than infer scratch
    // capacity from another character.32weapons*0x2C0 =0x5800 bytes.
    read32 scorpion_wp_alloc, "../../../smashremix/roms/original.z64", 0xDFEF8
    read32 scorpion_wp_stride, "../../../smashremix/roms/original.z64", 0xDFF10
    read32 scorpion_native_initial, "../../../smashremix/roms/original.z64", 0xAB2B0
    if scorpion_wp_alloc != 0x24045800 || scorpion_wp_stride != 0x252502C0 {
        error "Scorpion US WP allocation layout changed"
    }
    if OWNER < WP_STATUS_BEGIN || VICTIM_STAMP+4 > WP_DISPLAY_MODE || WP_DISPLAY_MODE+4 > WP_ALLOCATION_SIZE {
        error "Scorpion spear scratch exceeds native US status union"
    }
    // These words fit the32-byte native PKThunder status union. No fighter
    // passive field is stolen from the still-inherited up/down specials.
    OS.align(16)
    active_by_port:; dw 0,0,0,0
    owner_by_port:; dw 0,0,0,0
    projectile:
    dw 0x01000000, 1, ScorpionProjectileData.file_ptr, 0, 0x1C000000
    dw update_, map_, contact_, return_, return_, return_, destroy_, destroy_
    dw 0,0,0

    // Return address of this live fighter's slot; never dereference a weapon
    // handle from a fighter callback. A stale old weapon removes itself safely.
    scope slot_: {
        lw v1,0x84(a0)
        lw t0,8(v1)
        lli t1,Character.id.SCORPION
        bne t0,t1,_none
        nop
        lw t0,4(v1)
        bne t0,a0,_none
        nop
        lbu t0,0xD(v1)
        sltiu t1,t0,4
        beqz t1,_none
        sll t0,t0,2
        li v0,active_by_port
        jr ra
        addu v0,v0,t0
        _none:
        jr ra
        or v0,r0,r0
    }
    // Validate membership before dereferencing a stored GObj. Tag/KO/reuse
    // cannot turn a stale target pointer into arbitrary fighter-state writes.
    scope live_fighter_: {
        li t8,0x800466FC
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
    scope initial_script_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw v1,0x18(sp)
        jal slot_
        lw a0,4(v1)
        beqz v0,_continue
        nop
        sw r0,0(v0)
        sw a0,16(v0)
        _continue:
        lw v1,0x18(sp)
        lw ra,0x14(sp)
        addiu sp,sp,0x20
        // Retain Captain's initialization for the still-native up/down moves.
        j scorpion_native_initial
        nop
    }
    scope ground_initial_: {
        j initial_
        lli a1,0xE4
    }
    scope air_initial_: {
        j initial_
        lli a1,0xE5
    }
    scope initial_: {
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.SCORPION
        bne t1,t2,_return
        nop
        lw t1,4(t0)
        bne t1,a0,_return
        nop
        addiu sp,sp,-0x28
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        sw t0,0x1C(sp)
        sw a1,0x20(sp)
        or a2,r0,r0
        lui a3,0x3F80
        jal 0x800E6F24
        sw r0,0x10(sp)
        lw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,0x1C(sp)
        bne t0,t1,_end
        nop
        lw t1,0x24(t0)
        lw t2,0x20(sp)
        bne t1,t2,_end
        nop
        jal slot_
        nop
        beqz v0,_flags
        nop
        sw r0,0(v0)
        sw a0,16(v0)
        _flags:
        lw a0,0x18(sp)
        lw t0,0x84(a0)
        sw r0,0x17C(t0) // release consumed
        sw r0,0x180(t0) // retract notification
        sw r0,0x184(t0) // one self-transition cleanup exemption
        li t1,cleanup_
        sw t1,0xA0C(t0)
        _end:
        lw ra,0x14(sp)
        addiu sp,sp,0x28
        _return:
        jr ra
        nop
    }
    // The registered cleanup pointer is the live cast's ownership token.
    // Other statuses reuse these motion words; never inspect them first.
    scope active_: {
        lw v0,0x84(a0)
        lw t0,8(v0)
        lli t1,Character.id.SCORPION
        bne t0,t1,_none
        nop
        lw t0,4(v0)
        bne t0,a0,_none
        nop
        lw t0,0x24(v0)
        addiu t0,t0,-0xE4
        sltiu t0,t0,2
        beqz t0,_none
        nop
        lw t0,0xA0C(v0)
        li t1,cleanup_
        beq t0,t1,_end
        nop
        _none:
        or v0,r0,r0
        _end:
        jr ra
        nop
    }
    scope main_: {
        addiu sp,sp,-0x28
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        jal active_
        nop
        beqz v0,_end
        nop
        lwc1 f4,0x78(a0)
        mtc1 r0,f6
        c.le.s f4,f6
        nop
        bc1f _positive
        nop
        // 17C is 0 at startup,2 after positive playback,1 after release.
        // A valid initial0 is different from native terminal0 after playback.
        lw t1,0x17C(v0)
        bnez t1,_complete
        nop
        c.lt.s f4,f6
        nop
        bc1t _complete
        nop
        b _end
        nop
        _positive:
        lw t1,0x17C(v0)
        bnez t1,_retract
        lli t2,2
        sw t2,0x17C(v0)
        _retract:
        lw t0,0x84(a0)
        lw t1,0x180(t0)
        lli t2,1
        bne t1,t2,_release
        nop
        // Seek the same saved animation to its authored retract pose. Exempt
        // only this synchronous self-transition, then rearm interruption cleanup.
        sw t2,0x184(t0)
        lw a1,0x24(t0)
        lli t2,2
        sw t2,0x10(sp)
        li a2,0x41E00000 //28.0
        jal 0x800E6F24
        lui a3,0x3F80
        lw a0,0x18(sp)
        lw t0,0x84(a0)
        lli t1,1
        sw t1,0x17C(t0)
        lli t1,2
        sw t1,0x180(t0)
        sw r0,0x184(t0)
        li t1,cleanup_
        sw t1,0xA0C(t0)
        _release:
        lw t0,0x84(a0)
        lw t1,0x17C(t0)
        lli t2,1
        beq t1,t2,_end_check
        nop
        lwc1 f4,0x78(a0)
        lli t1,ScorpionMovesData.RELEASE
        mtc1 t1,f6
        cvt.s.w f6,f6
        c.le.s f6,f4
        nop
        bc1f _end_check
        nop
        lli t1,1
        sw t1,0x17C(t0) //consume before allocation, including pool exhaustion
        jal fire_
        nop
        _end_check:
        lw a0,0x18(sp)
        lwc1 f4,0x78(a0)
        mtc1 r0,f6
        c.le.s f4,f6
        nop
        bc1t _complete
        nop
        lli t1,ScorpionMovesData.DURATION
        mtc1 t1,f6
        cvt.s.w f6,f6
        c.le.s f6,f4
        nop
        bc1f _end
        nop
        _complete:
        jal 0x800DEE54
        nop
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x28
    }
    scope cleanup_: {
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.SCORPION
        bne t1,t2,_return
        nop
        lw t1,4(t0)
        bne t1,a0,_return
        nop
        // Native SetStatus has already written NEWstatus when it calls us.
        // Check the actual registered pointer, not the outgoing action ID.
        lw t1,0xA0C(t0)
        li t2,cleanup_
        bne t1,t2,_return
        nop
        lw t1,0x184(t0)
        lli t2,1
        bne t1,t2,_interrupt
        sw r0,0x184(t0)
        lw t1,0x24(t0)
        addiu t1,t1,-0xE4
        sltiu t1,t1,2
        beqz t1,_interrupt
        nop
        jr ra
        nop
        _interrupt:
        sw r0,0xA0C(t0) // consume ownership before clearing old motion words
        lbu t1,0xD(t0)
        sltiu t2,t1,4
        beqz t2,_end
        sll t1,t1,2
        li t2,active_by_port
        addu t2,t2,t1
        lw t3,16(t2)
        bne t3,a0,_end //late cleanup cannot clear a new TagTeam owner's spear
        nop
        sw r0,0(t2)
        _end:
        sw r0,0x17C(t0)
        sw r0,0x180(t0)
        _return:
        jr ra
        nop
    }
    scope physics_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        jal active_
        nop
        lw ra,0x14(sp)
        addiu sp,sp,0x20
        beqz v0,_return
        or t0,v0,r0
        lw t0,0x14C(t0)
        bnez t0,_air
        nop
        j 0x800D8BB4
        nop
        _air:
        j 0x800D90E0
        nop
        _return:
        jr ra
        nop
    }
    scope collision_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        jal active_
        nop
        lw ra,0x14(sp)
        addiu sp,sp,0x20
        beqz v0,_return
        or t0,v0,r0
        lw t0,0x14C(t0)
        bnez t0,_air
        nop
        li a1,depart_
        j 0x800DDDDC
        nop
        _air:
        li a1,land_
        j 0x800DE6E4
        nop
        _return:
        jr ra
        nop
    }
    scope depart_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        jal active_
        nop
        lw ra,0x14(sp)
        addiu sp,sp,0x20
        beqz v0,_return
        or a0,v0,r0
        j 0x800DEEC8
        nop
        _return:
        jr ra
        nop
    }
    scope land_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        jal active_
        nop
        lw ra,0x14(sp)
        addiu sp,sp,0x20
        beqz v0,_return
        or a0,v0,r0
        j 0x800DEE98
        nop
        _return:
        jr ra
        nop
    }
    scope fire_: {
        addiu sp,sp,-0x40
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        sw s1,0x30(sp)
        jal active_
        nop
        beqz v0,_end
        nop
        jal slot_
        nop
        beqz v0,_end
        sw v0,0x2C(sp)
        lw t0,0(v0)
        bnez t0,_end
        nop
        sw r0,0x20(sp)
        sw r0,0x24(sp)
        sw r0,0x28(sp)
        lw a0,ScorpionMovesData.HAND_STRUCT_OFFSET(v1)
        jal 0x800EDF24
        addiu a1,sp,0x20
        sw r0,0x28(sp)
        lw a0,0x18(sp)
        lw s1,0x84(a0) // Remix's saved-caller fighter constructor ABI
        li a1,projectile
        addiu a2,sp,0x20
        jal 0x801655C8
        lui a3,0x8000
        beqz v0,_end
        nop
        lw t0,0x2C(sp)
        sw v0,0(t0)
        lw t0,0x84(v0)
        lw t1,0x18(sp)
        sw t1,OWNER(t0)
        lw t1,0x84(t1)
        sw t1,OWNER_FP(t0)
        sw r0,PHASE(t0)
        sw r0,VICTIM(t0)
        lli t1,ScorpionMovesData.OUTBOUND_TICKS
        sw t1,TIMER(t0)
        li t1,destroy_
        sw t1,0x298(t0)
        lli t1,60
        sw t1,0x268(t0)
        lw t1,0x18(t0)
        mtc1 t1,f4
        cvt.s.w f4,f4
        li t1,ScorpionMovesData.outbound_speed
        lwc1 f6,0(t1)
        mul.s f6,f4,f6
        swc1 f6,0x20(t0)
        sw r0,0x24(t0)
        sw r0,0x28(t0)
        lw t1,0x74(v0)
        swc1 f4,0x40(t1)
        // A finite genuine recording, not synthesis. One call per allocation.
        jal 0x800269C0
        lli a0,Scorpion.FGM.GET_OVER_HERE
        _end:
        lw s1,0x30(sp)
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x40
    }
    scope owner_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        lw t0,0x84(a0)
        jal live_fighter_
        lw a0,OWNER(t0)
        beqz v0,_end
        nop
        lw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,OWNER_FP(t0)
        bne t1,v0,_none
        nop
        lw t1,8(v0)
        lli t2,Character.id.SCORPION
        bne t1,t2,_none
        nop
        lw t1,0x24(v0)
        addiu t1,t1,-0xE4
        sltiu t1,t1,2
        beqz t1,_none
        nop
        lbu t1,0xD(v0)
        sltiu t2,t1,4
        beqz t2,_none
        sll t1,t1,2
        li t2,active_by_port
        addu t2,t2,t1
        lw t3,16(t2)
        lw t1,OWNER(t0)
        bne t3,t1,_none
        nop
        lw t2,0(t2)
        beq t2,a0,_end
        nop
        _none:
        or v0,r0,r0
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
    }
    scope victim_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        lw t0,0x84(a0)
        jal live_fighter_
        lw a0,VICTIM(t0)
        beqz v0,_end
        nop
        lw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,VICTIM_FP(t0)
        bne t1,v0,_none
        nop
        lw t1,0x24(v0)
        addiu t1,t1,-Action.DamageHigh1
        sltiu t1,t1,Action.DamageFlyRoll-Action.DamageHigh1+1
        beqz t1,_none
        nop
        lw t1,0xB18(v0)
        beqz t1,_none
        nop
        // Attribute this exact damage event to this weapon's preserved native
        // hit stamp. A later hit (including zero/rounded damage) cancels drag.
        lw t1,0x80C(v0)
        lbu t2,0x11(t0) //WP.player byte, not the player_num word at0x14
        bne t1,t2,_none
        nop
        lw t1,0x820(v0)
        lli t2,2 //nFTHitLogObjectWeapon
        bne t1,t2,_none
        nop
        lw t1,0x824(v0)
        lw t2,0xC(t0)
        bne t1,t2,_none
        nop
        lhu t1,0x82A(v0)
        lhu t2,0x14E(t0)
        bne t1,t2,_none
        nop
        lhu t3,0x810(v0)
        sll t3,t3,16
        or t3,t3,t1
        lw t1,VICTIM_STAMP(t0)
        addiu t2,r0,-1
        bne t1,t2,_compare
        nop
        sw t3,VICTIM_STAMP(t0) //sample after native damage application
        _compare:
        lw t1,VICTIM_STAMP(t0)
        beq t1,t3,_end
        nop
        _none:
        or v0,r0,r0
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
    }
    scope contact_: {
        addiu sp,sp,-0x30
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,PHASE(t0)
        bnez t1,_end
        nop
        sw r0,0x20(sp)
        _record:
        lw t0,0x18(sp)
        lw t0,0x84(t0)
        lw t1,0x20(sp)
        sll t2,t1,3
        addu t2,t0,t2
        lw t3,0x218(t2)
        bgez t3,_next
        nop
        lw a0,0x214(t2)
        sw a0,0x24(sp)
        jal live_fighter_
        nop
        beqz v0,_next
        nop
        lw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,0x24(sp)
        lw t2,OWNER(t0)
        beq t1,t2,_next
        nop
        sw t1,VICTIM(t0)
        sw v0,VICTIM_FP(t0)
        lli t2,1
        sw t2,PHASE(t0)
        lli t2,ScorpionMovesData.PULL_TICKS
        sw t2,TIMER(t0)
        addiu t2,r0,-1
        sw t2,VICTIM_STAMP(t0)
        sw r0,0x100(t0) //hitbox off after one hurt contact
        sw r0,0x20(t0)
        sw r0,0x24(t0)
        lw t2,0x74(a0)
        lw t3,0x74(t1)
        lwc1 f4,0x20(t2)
        lwc1 f6,0x20(t3)
        sub.s f4,f4,f6
        swc1 f4,CONTACT_Y(t0)
        jal notify_retract_
        nop
        b _end
        nop
        _next:
        lw t1,0x20(sp)
        addiu t1,t1,1
        sltiu t2,t1,4
        bnez t2,_record
        sw t1,0x20(sp)
        jal return_
        lw a0,0x18(sp)
        _end:
        lw ra,0x14(sp)
        addiu sp,sp,0x30
        jr ra
        or v0,r0,r0
    }
    scope notify_retract_: {
        addiu sp,sp,-0x18
        sw ra,0x14(sp)
        jal owner_
        nop
        beqz v0,_end
        nop
        lw t1,0x180(v0)
        bnez t1,_end
        lli t1,1
        sw t1,0x180(v0)
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x18
    }
    scope release_control_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,PHASE(t0)
        lli t2,1
        bne t1,t2,_end
        nop
        jal victim_
        nop
        beqz v0,_end //never clear newer damage/capture/replaced target state
        nop
        sw r0,0x54(v0)
        sw r0,0x58(v0)
        sw r0,0x6C(v0)
        _end:
        lw a0,0x18(sp)
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
    }
    scope return_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        jal release_control_
        nop
        lw t0,0x84(a0)
        lli t1,2
        sw t1,PHASE(t0)
        lli t1,ScorpionMovesData.RETURN_TICKS
        sw t1,TIMER(t0)
        sw r0,0x100(t0)
        sw r0,0x20(t0)
        sw r0,0x24(t0)
        jal notify_retract_
        nop
        lw ra,0x14(sp)
        addiu sp,sp,0x20
        jr ra
        or v0,r0,r0
    }
    scope destroy_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        jal release_control_
        nop
        // Clear only our original owner's exact handle. We do not follow a
        // reflected owner or overwrite a newer spear in the same port slot.
        jal owner_
        lw a0,0x18(sp)
        beqz v0,_end
        nop
        lbu t1,0xD(v0)
        sll t1,t1,2
        li t2,active_by_port
        addu t2,t2,t1
        sw r0,0(t2)
        _end:
        lw ra,0x14(sp)
        addiu sp,sp,0x20
        jr ra
        lli v0,1
    }
    scope map_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,PHASE(t0)
        bnez t1,_end
        nop
        jal 0x80167A58 //native swept weapon map collision
        nop
        lw a0,0x18(sp)
        lw t0,0x84(a0)
        lhu t1,0x82(t0)
        andi t1,t1,0xC21
        beqz t1,_end
        nop
        jal return_
        nop
        _end:
        lw ra,0x14(sp)
        addiu sp,sp,0x20
        jr ra
        or v0,r0,r0
    }
    scope update_: {
        addiu sp,sp,-0x50
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        jal owner_
        nop
        beqz v0,_remove
        sw v0,0x1C(sp)
        lw a0,0x18(sp)
        lw t0,0x84(a0)
        jal 0x80167FE8
        or a0,t0,r0
        bnez v0,_remove
        nop
        lw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,TIMER(t0)
        addiu t1,t1,-1
        sw t1,TIMER(t0)
        bgtz t1,_phase
        nop
        lw t1,PHASE(t0)
        lli t2,2
        beq t1,t2,_remove
        nop
        jal return_
        nop
        _phase:
        lw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,PHASE(t0)
        lli t2,1
        bne t1,t2,_rope
        nop
        jal victim_
        nop
        beqz v0,_return
        nop
        lw t1,0x40(v0) //native hitlag: preserve actual pull ticks until motion resumes
        beqz t1,_victim_moving
        nop
        lw t0,0x18(sp)
        lw t0,0x84(t0)
        lw t1,TIMER(t0)
        addiu t1,t1,1
        sw t1,TIMER(t0)
        b _rope
        nop
        _victim_moving:
        sw v0,0x30(sp)
        lw t0,0x18(sp)
        lw t0,0x84(t0)
        lw t1,VICTIM(t0)
        lw t1,0x74(t1)
        lw t2,OWNER(t0)
        lw t2,0x74(t2)
        lwc1 f4,0x1C(t2)
        lwc1 f6,0x1C(t1)
        sub.s f4,f4,f6
        lwc1 f8,0x20(t2)
        lwc1 f10,0x20(t1)
        sub.s f8,f8,f10
        abs.s f12,f4
        abs.s f14,f8
        li t2,ScorpionMovesData.stop_distance
        lwc1 f16,0(t2)
        c.lt.s f12,f16
        nop
        bc1f _drag
        nop
        c.lt.s f14,f16
        nop
        bc1t _return
        nop
        _drag:
        li t2,ScorpionMovesData.pull_speed
        lwc1 f12,0(t2)
        abs.s f14,f4
        c.lt.s f14,f12
        nop
        bc1fl _signed_speed
        nop
        mov.s f12,f14 //min(speed,abs(dx)); exact vertical contact getszeroX
        _signed_speed:
        mtc1 r0,f16
        c.lt.s f4,f16
        nop
        bc1fl _velocity
        nop
        neg.s f12,f12
        _velocity:
        // Native hurt physics and map collision consume these damage speeds.
        // No action callback, position teleport, capture handle or input hook.
        swc1 f12,0x54(v0)
        swc1 f12,0x6C(v0)
        lui t2,0x3E00 //vertical correction1/8, limited to40units/tick
        mtc1 t2,f16
        mul.s f8,f8,f16
        lui t2,0x4220
        mtc1 t2,f16
        c.lt.s f16,f8
        nop
        bc1fl _lower
        nop
        mov.s f8,f16
        _lower:
        neg.s f16,f16
        c.lt.s f8,f16
        nop
        bc1fl _apply_y
        nop
        mov.s f8,f16
        _apply_y:
        swc1 f8,0x58(v0)
        lw a0,0x18(sp)
        lw t2,0x74(a0)
        lw t3,0x1C(t1)
        sw t3,0x1C(t2)
        lwc1 f4,0x20(t1)
        lwc1 f6,CONTACT_Y(t0)
        add.s f4,f4,f6
        swc1 f4,0x20(t2)
        b _rope
        nop
        _return:
        jal return_
        lw a0,0x18(sp)
        _rope:
        lw a0,0x18(sp)
        jal rope_
        lw a1,0x1C(sp)
        bnez v0,_remove
        nop
        b _end
        or v0,r0,r0
        _remove:
        jal destroy_
        lw a0,0x18(sp)
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x50
    }
    // The rope is a real child DObj: constant width, scaled length, live hand
    // endpoint and angle. The head stays a separate unscaled root display.
    scope rope_: {
        addiu sp,sp,-0x40
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        sw r0,0x20(sp)
        sw r0,0x24(sp)
        sw r0,0x28(sp)
        lw a0,ScorpionMovesData.HAND_STRUCT_OFFSET(a1)
        jal 0x800EDF24
        addiu a1,sp,0x20
        lw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,0x74(a0)
        lwc1 f4,0x20(sp)
        lwc1 f6,0x1C(t1)
        sub.s f4,f4,f6
        lwc1 f8,0x24(sp)
        lwc1 f10,0x20(t1)
        sub.s f8,f8,f10
        mul.s f6,f4,f4
        mul.s f10,f8,f8
        add.s f6,f6,f10
        sqrt.s f6,f6
        swc1 f6,0x2C(sp)
        swc1 f4,0x30(sp)
        swc1 f8,0x34(sp)
        lw t2,PHASE(t0)
        lli t3,2
        bne t2,t3,_draw
        nop
        li t2,ScorpionMovesData.stop_distance
        lwc1 f10,0(t2)
        c.lt.s f6,f10
        nop
        bc1t _complete
        nop
        li t2,ScorpionMovesData.return_speed
        lwc1 f10,0(t2)
        div.s f10,f10,f6
        mul.s f4,f4,f10
        mul.s f8,f8,f10
        swc1 f4,0x20(t0)
        swc1 f8,0x24(t0)
        _draw:
        lw t2,0x10(t1) //child rope DObj, guaranteed by generated nodes
        lui t3,0x42C8 //unit rope source length100
        mtc1 t3,f10
        lwc1 f6,0x2C(sp)
        div.s f6,f6,f10
        swc1 f6,0x40(t2)
        lwc1 f14,0x30(sp)
        lwc1 f12,0x34(sp)
        lwc1 f10,0x40(t1) //head facing scaleX
        mul.s f14,f14,f10
        neg.s f14,f14
        neg.s f12,f12
        jal 0x8001863C
        sw t2,0x38(sp)
        lw t2,0x38(sp)
        swc1 f0,0x38(t2) //rope rotationZ
        or v0,r0,r0
        b _end
        nop
        _complete:
        lli v0,1
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x40
    }
}
