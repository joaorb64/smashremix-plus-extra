// Real native common capture -> held native Thrown2 -> landed throw release.
// No damage-contact pull, teleports, shared joint patch or external owner cache.
// ABI research: ssb-decomp-re572a747d8171137718fad472c5d7473dc7309ffd.
scope ZangiefSPD {
    constant START_GROUND(0xE4)
    constant AIR_WHIFF(0xE5)
    constant EVENTS(0x17C)
    constant STARTED(0x184)
    constant STATUS_CALLBACK(0xA0C)
    constant VICTIM_OWNER(0x17C)
    constant VICTIM_OWNER_FP(0x180)

    // A pointer is never dereferenced until it is a member of the current
    // bounded native fighter list. Return its actual FP or zero.
    scope live_: {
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
    // Incoming victim -> live owner FP(v0)/GObj(v1), only while the exact
    // stamped native reciprocal pair is still in this fighter's held action.
    scope pair_: {
        addiu sp,sp,-0x28
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        jal live_
        nop
        beqz v0,_none
        nop
        lw t0,0x844(v0)
        lw t1,VICTIM_OWNER(v0)
        bne t0,t1,_none
        sw v0,0x20(sp)
        beqz t0,_none
        sw t0,0x1C(sp)
        jal live_
        or a0,t0,r0
        beqz v0,_none
        nop
        lw t0,0x20(sp)
        lw t1,VICTIM_OWNER_FP(t0)
        bne t1,v0,_none
        nop
        lw t1,8(v0)
        lli t2,Character.id.ZANGIEF
        bne t1,t2,_none
        nop
        lw t1,0x24(v0)
        lli t2,Action.ZANGIEF_SPD_HOLD
        bne t1,t2,_none
        nop
        lw t1,0x840(v0)
        lw t2,0x18(sp)
        bne t1,t2,_none
        nop
        b _end
        lw v1,0x1C(sp)
        _none:
        or v0,r0,r0
        or v1,r0,r0
        _end:
        lw a0,0x18(sp)
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x28
    }
    // Incoming owner -> victim GObj(v0)/FP(v1). Cleanup may run after the
    // owner status changed, so check identity, stamp, physics and reciprocity
    // rather than requiring the old owner status ID.
    scope owned_victim_: {
        addiu sp,sp,-0x28
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        jal live_
        nop
        beqz v0,_none
        nop
        lw t0,8(v0)
        lli t1,Character.id.ZANGIEF
        bne t0,t1,_none
        sw v0,0x20(sp)
        lw a0,0x840(v0)
        beqz a0,_none
        sw a0,0x1C(sp)
        jal live_
        nop
        beqz v0,_none
        nop
        lw t0,0x18(sp)
        lw t1,0x844(v0)
        bne t0,t1,_none
        nop
        lw t1,VICTIM_OWNER(v0)
        bne t0,t1,_none
        nop
        lw t0,0x20(sp)
        lw t1,VICTIM_OWNER_FP(v0)
        bne t0,t1,_none
        nop
        lw t0,0x9E0(v0)
        li t1,victim_physics_
        bne t0,t1,_none
        nop
        or v1,v0,r0
        b _end
        lw v0,0x1C(sp)
        _none:
        or v0,r0,r0
        or v1,r0,r0
        _end:
        lw a0,0x18(sp)
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x28
    }

    scope initial_ground_: {
        addiu sp,sp,-0x28
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.ZANGIEF
        bne t1,t2,_end
        nop
        lw t1,0x840(t0)
        lw t2,0x844(t0)
        or t1,t1,t2
        bnez t1,_end // never replace an existing native capture relationship
        nop
        jal 0x80149BA8 // native common Catch initialization: flags/vars/no shield-catch penalty
        nop
        lw a0,0x18(sp)
        lli a1,START_GROUND
        or a2,r0,r0
        lui a3,0x3F80
        jal 0x800E6F24
        sw r0,0x10(sp)
        lw a0,0x18(sp)
        lw a0,0x84(a0)
        lli a1,0x10 // real common catch mask, respects native immunity/team/hurt tests
        li a2,catch_
        li a3,capture_
        jal 0x800E80A4
        nop
        jal arm_owner_
        lw a0,0x18(sp)
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x28
    }
    scope initial_air_: {
        addiu sp,sp,-0x28
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.ZANGIEF
        bne t1,t2,_end
        nop
        lw t1,0x840(t0)
        lw t2,0x844(t0)
        or t1,t1,t2
        bnez t1,_end
        nop
        lli a1,AIR_WHIFF // classic SPD is grounded; this is an honest air whiff
        or a2,r0,r0
        lui a3,0x3F80
        jal 0x800E6F24
        sw r0,0x10(sp)
        jal arm_owner_
        lw a0,0x18(sp)
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x28
    }
    scope arm_owner_: {
        lw t0,0x84(a0)
        sw r0,EVENTS(t0)
        sw r0,STARTED(t0)
        li t1,owner_cleanup_
        jr ra
        sw t1,STATUS_CALLBACK(t0)
    }
    scope start_main_: {
        addiu sp,sp,-0x28
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.ZANGIEF
        bne t1,t2,_end
        nop
        lw t1,0x24(t0)
        lli t2,START_GROUND
        beq t1,t2,_active
        lli t2,AIR_WHIFF
        beq t1,t2,_active
        lli t2,Action.ZANGIEF_SPD_RECOVERY
        bne t1,t2,_end
        nop
        _active:
        lwc1 f4,0x78(a0)
        mtc1 r0,f6
        c.le.s f4,f6
        nop
        bc1f _running
        nop
        lw t1,STARTED(t0)
        bnez t1,_complete
        nop
        c.lt.s f4,f6
        nop
        bc1t _complete
        nop
        b _end
        nop
        _running:
        lli t1,1
        sw t1,STARTED(t0)
        lli t1,ZangiefMovesData.START_DURATION
        lw t2,0x24(t0)
        lli t3,Action.ZANGIEF_SPD_RECOVERY
        bne t2,t3,_compare_duration
        nop
        lli t1,20
        _compare_duration:
        mtc1 t1,f6
        cvt.s.w f6,f6
        c.le.s f6,f4
        nop
        bc1f _end
        nop
        _complete:
        jal 0x800DEE54
        lw a0,0x18(sp)
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x28
    }
    // Native capture search invokes attacker first, victim second. Keep its
    // search pointer intact; the victim callback independently revalidates.
    scope catch_: {
        addiu sp,sp,-0x30
        sw ra,0x20(sp)
        sw a0,0x24(sp)
        jal live_
        nop
        beqz v0,_end
        nop
        lw t0,8(v0)
        lli t1,Character.id.ZANGIEF
        bne t0,t1,_end
        nop
        lw t0,0x24(v0)
        lli t1,START_GROUND
        bne t0,t1,_end
        nop
        lw t0,0x14C(v0)
        bnez t0,_end
        nop
        lw a0,0x830(v0)
        beqz a0,_end
        nop
        jal live_
        nop
        beqz v0,_end
        nop
        lw t0,0x14C(v0)
        bnez t0,_end
        nop
        jal 0x80149F04 // real CatchPull link/flag/immunity setup
        lw a0,0x24(sp)
        lw a0,0x24(sp)
        lli a1,Action.ZANGIEF_SPD_HOLD
        or a2,r0,r0
        lui a3,0x3F80
        jal 0x800E6F24
        sw r0,0x10(sp)
        jal arm_owner_
        lw a0,0x24(sp)
        jal 0x800D9444 // native ftPhysicsStopVelAll
        lw a0,0x24(sp)
        _end:
        lw ra,0x20(sp)
        jr ra
        addiu sp,sp,0x30
    }
    scope capture_: {
        addiu sp,sp,-0x30
        sw ra,0x20(sp)
        sw a0,0x24(sp)
        sw a1,0x28(sp)
        jal live_
        or a0,a1,r0
        beqz v0,_end
        nop
        lw t0,8(v0)
        lli t1,Character.id.ZANGIEF
        bne t0,t1,_end
        nop
        lw t0,0x24(v0)
        lli t1,Action.ZANGIEF_SPD_HOLD
        bne t0,t1,_end
        nop
        lw t0,0x840(v0)
        lw a0,0x24(sp)
        bne t0,a0,_end
        sw v0,0x2C(sp)
        jal live_
        nop
        beqz v0,_end
        nop
        lw a0,0x24(sp)
        jal 0x8014A860 // native CapturePulled: real victim link/item drop/capture flags
        lw a1,0x28(sp)
        lw a0,0x24(sp)
        lw t0,0x84(a0)
        lw t1,0x844(t0)
        lw t2,0x28(sp)
        bne t1,t2,_end // native transition may already have handed it to another captor
        nop
        sw t2,VICTIM_OWNER(t0)
        lw t2,0x2C(sp)
        sw t2,VICTIM_OWNER_FP(t0)
        jal pair_
        nop
        beqz v0,_orphan
        nop
        jal 0x8014ACB4 // actual native Thrown2, not a fake damage or freeze status
        lli a1,Action.Thrown2
        lw a0,0x24(sp)
        lw t0,0x84(a0)
        // SetStatus need not preserve motion flags; rearm the exact pair stamp.
        lw t1,0x28(sp)
        sw t1,VICTIM_OWNER(t0)
        lw t1,0x2C(sp)
        sw t1,VICTIM_OWNER_FP(t0)
        // Thrown2 uses the victim's native skeletal pose. Its inherited event
        // stream is not part of this owned hold: deferred character flags
        // must never overwrite the exact-pair motion-var stamps above.
        // FTStruct.motion_scripts[2][2].p_script; next native SetStatus
        // reinstalls its own streams. Bone animation is independent.
        sw r0,0x86C(t0)
        sw r0,0x88C(t0)
        sw r0,0x8AC(t0)
        sw r0,0x8CC(t0)
        li t1,victim_update_
        sw t1,0x9D4(t0)
        li t1,victim_physics_
        sw t1,0x9E0(t0)
        sw r0,0x9DC(t0)
        sw r0,0x9E4(t0)
        li t1,victim_cleanup_
        sw t1,STATUS_CALLBACK(t0)
        jal victim_physics_
        nop
        b _end
        nop
        _orphan:
        jal orphan_release_
        lw a0,0x24(sp)
        _end:
        lw ra,0x20(sp)
        jr ra
        addiu sp,sp,0x30
    }

    scope victim_update_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,0x9D4(t0)
        li t2,victim_update_
        bne t1,t2,_end
        nop
        jal pair_
        nop
        bnez v0,_end
        nop
        jal orphan_release_
        lw a0,0x18(sp)
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
    }
    scope victim_physics_: {
        addiu sp,sp,-0x30
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,0x9E0(t0)
        li t2,victim_physics_
        bne t1,t2,_end
        nop
        jal pair_
        nop
        beqz v0,_orphan
        nop
        lw t0,0x9C8(v0)
        lw t0,0x334(t0)
        lli t1,29
        bne t0,t1,_orphan
        nop
        lw t0,ZangiefMovesData.HAND_STRUCT_OFFSET(v0)
        beqz t0,_orphan
        nop
        addiu t1,v0,ZangiefMovesData.HEAVY_STRUCT_OFFSET
        sw t1,0x20(sp)
        lw t2,0(t1)
        sw t2,0x24(sp)
        sw t0,0(t1)
        // Entire substitution is synchronous. No branch or callback returns
        // without restoring the original native heavy-joint pointer.
        jal 0x8014AB64 // actual native Thrown physics + CapturePulledRotateScale
        lw a0,0x18(sp)
        lw t1,0x20(sp)
        lw t2,0x24(sp)
        sw t2,0(t1)
        b _end
        nop
        _orphan:
        jal orphan_release_
        lw a0,0x18(sp)
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x30
    }
    // A missing owner permits self-release. If the old GObj now names another
    // fighter/FP, its relationship is foreign, even when that GObj address
    // happens to match. No writes precede this live identity check.
    scope orphan_release_: {
        addiu sp,sp,-0x28
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,VICTIM_OWNER(t0)
        beqz t1,_end
        nop
        lw t2,0x844(t0)
        bne t1,t2,_end
        nop
        jal live_
        or a0,t1,r0
        beqz v0,_clear_self
        nop
        lw t1,8(v0)
        lli t2,Character.id.ZANGIEF
        bne t1,t2,_end
        nop
        lw t0,0x18(sp)
        lw t0,0x84(t0)
        lw t1,VICTIM_OWNER_FP(t0)
        bne t1,v0,_end
        nop
        _clear_self:
        lw t0,0x18(sp)
        lw t0,0x84(t0)
        sw r0,0x844(t0)
        sw r0,VICTIM_OWNER(t0)
        sw r0,VICTIM_OWNER_FP(t0)
        sw r0,STATUS_CALLBACK(t0)
        or a1,r0,r0
        jal 0x800E8098
        or a0,t0,r0
        jal 0x8014B5B4 // native zero-damage release, independent of a missing captor
        lw a0,0x18(sp)
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x28
    }
    scope victim_cleanup_: {
        addiu sp,sp,-0x28
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,VICTIM_OWNER(t0)
        beqz t1,_end
        nop
        lw t2,0x844(t0)
        bne t1,t2,_end // another native captor may have installed its link before SetStatus
        nop
        jal live_
        or a0,t1,r0
        beqz v0,_clear_self
        nop
        lw t1,8(v0)
        lli t2,Character.id.ZANGIEF
        bne t1,t2,_end // a replacement character's newly assigned capture link is foreign
        nop
        lw t0,0x18(sp)
        lw t1,0x84(t0)
        lw t1,VICTIM_OWNER_FP(t1)
        bne t1,v0,_end // a reused GObj with another FP must retain its new relationship
        nop
        lw t1,0x840(v0)
        bne t0,t1,_clear_self
        nop
        sw r0,0x840(v0)
        _clear_self:
        lw t0,0x18(sp)
        lw t0,0x84(t0)
        sw r0,0x844(t0)
        sw r0,VICTIM_OWNER(t0)
        sw r0,VICTIM_OWNER_FP(t0)
        or a1,r0,r0
        jal 0x800E8098
        or a0,t0,r0
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x28
    }

    // Returns1 only for an actual reciprocal held victim, consumed before
    // native callbacks. No damage is applied by this code on an abort.
    scope abort_: {
        addiu sp,sp,-0x28
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        jal owned_victim_
        nop
        beqz v0,_none
        nop
        sw v0,0x1C(sp)
        lw t0,0x18(sp)
        lw t0,0x84(t0)
        sw r0,0x840(t0)
        sw r0,0x844(v1)
        sw r0,VICTIM_OWNER(v1)
        sw r0,VICTIM_OWNER_FP(v1)
        sw r0,STATUS_CALLBACK(v1)
        or a0,v1,r0
        jal 0x800E8098
        or a1,r0,r0
        jal 0x8014B5B4
        lw a0,0x1C(sp)
        b _end
        lli v0,1
        _none:
        or v0,r0,r0
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x28
    }
    scope landed_release_: {
        addiu sp,sp,-0x28
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        jal owned_victim_
        nop
        beqz v0,_end
        nop
        sw v0,0x1C(sp)
        sw v1,0x20(sp)
        // Native release reads capture_gobj and the owner's throw_desc until
        // damage/stats commit. Clear our stamps/status callback, keep that real
        // native link intact until the native function itself clears it.
        sw r0,VICTIM_OWNER(v1)
        sw r0,VICTIM_OWNER_FP(v1)
        sw r0,STATUS_CALLBACK(v1)
        or a0,v0,r0
        lw t0,0x18(sp)
        lw t0,0x84(t0)
        lw a1,0x44(t0)
        or a2,r0,r0
        jal 0x8014AFD0 // real native thrown damage, knockback, stale/credit and victim release
        lli a3,1
        lw a0,0x20(sp)
        jal 0x800E8098
        or a1,r0,r0
        lw t0,0x18(sp)
        lw t0,0x84(t0)
        sw r0,0x840(t0)
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x28
    }
    scope owner_cleanup_: {
        addiu sp,sp,-0x28
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        jal abort_
        nop
        jal live_
        lw a0,0x18(sp)
        beqz v0,_end
        nop
        lw t0,8(v0)
        lli t1,Character.id.ZANGIEF
        bne t0,t1,_end
        nop
        sw r0,0x840(v0) // clear only this live owner's stale side of any ended relationship
        sw r0,EVENTS(v0)
        sw r0,STARTED(v0)
        or a0,v0,r0
        jal 0x800E8098
        or a1,r0,r0
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x28
    }

    scope hold_main_: {
        addiu sp,sp,-0x28
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.ZANGIEF
        bne t1,t2,_end
        nop
        lw t1,0x24(t0)
        lli t2,Action.ZANGIEF_SPD_HOLD
        bne t1,t2,_end
        nop
        jal owned_victim_
        nop
        beqz v0,_abort
        nop
        lw a0,0x18(sp)
        lw t0,0x84(a0)
        lwc1 f4,0x78(a0)
        mtc1 r0,f6
        c.le.s f4,f6
        nop
        bc1f _running
        nop
        lw t1,STARTED(t0)
        bnez t1,_abort
        nop
        c.lt.s f4,f6
        nop
        bc1t _abort
        nop
        b _end
        nop
        _running:
        lli t1,1
        sw t1,STARTED(t0)
        lw t1,EVENTS(t0)
        bnez t1,_drop
        nop
        lli t1,ZangiefMovesData.LIFT
        mtc1 t1,f6
        cvt.s.w f6,f6
        c.le.s f6,f4
        nop
        bc1f _deadline
        nop
        lli t1,1
        sw t1,EVENTS(t0)
        jal lift_
        nop
        _drop:
        lw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,EVENTS(t0)
        lli t2,1
        bne t1,t2,_deadline
        nop
        lli t1,ZangiefMovesData.DROP
        mtc1 t1,f6
        cvt.s.w f6,f6
        lwc1 f4,0x78(a0)
        c.le.s f6,f4
        nop
        bc1f _deadline
        nop
        lli t1,2
        sw t1,EVENTS(t0)
        li t1,ZangiefMovesData.spd_drop
        lw t1,0(t1)
        sw t1,0x4C(t0) // genuine downward velocity, no position teleport
        _deadline:
        lli t1,ZangiefMovesData.HOLD_DURATION
        mtc1 t1,f6
        cvt.s.w f6,f6
        lw a0,0x18(sp)
        lwc1 f4,0x78(a0)
        c.le.s f6,f4
        nop
        bc1f _end
        nop
        _abort:
        jal abort_
        lw a0,0x18(sp)
        jal recover_
        lw a0,0x18(sp)
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x28
    }
    scope lift_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        lw t0,0x84(a0)
        sw r0,0x48(t0)
        li t1,ZangiefMovesData.spd_lift
        lw t1,4(t1)
        sw t1,0x4C(t0)
        jal 0x800DEEC8
        or a0,t0,r0
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
    }
    scope recover_: {
        addiu sp,sp,-0x28
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        lli a1,Action.ZANGIEF_SPD_RECOVERY
        or a2,r0,r0
        lui a3,0x3F80
        jal 0x800E6F24
        sw r0,0x10(sp)
        jal arm_owner_
        lw a0,0x18(sp)
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x28
    }
    scope physics_: {
        lw t0,0x84(a0)
        lw t0,0x14C(t0)
        bnez t0,_air
        nop
        j 0x800D8BB4
        nop
        _air:
        j 0x800D90E0
        nop
    }
    scope start_collision_: {
        lw t0,0x84(a0)
        lw t0,0x14C(t0)
        bnez t0,_air
        nop
        li a1,whiff_depart_
        j 0x800DDDDC
        nop
        _air:
        li a1,plain_land_
        j 0x800DE6E4
        nop
    }
    scope hold_collision_: {
        lw t0,0x84(a0)
        lw t0,0x14C(t0)
        bnez t0,_air
        nop
        li a1,hold_depart_
        j 0x800DDDDC
        nop
        _air:
        li a1,land_
        j 0x800DE6E4 // no cliff attachment while carrying; floor contact is authoritative
        nop
    }
    scope whiff_depart_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        jal 0x800DEEC8
        lw a0,0x84(a0)
        jal 0x800DEE54
        lw a0,0x18(sp)
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
    }
    scope hold_depart_: {
        addiu sp,sp,-0x20
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        jal 0x800DEEC8
        lw a0,0x84(a0)
        jal abort_
        lw a0,0x18(sp)
        jal recover_
        lw a0,0x18(sp)
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x20
    }
    scope plain_land_: {
        lw a0,0x84(a0)
        j 0x800DEE98
        nop
    }
    scope land_: {
        addiu sp,sp,-0x28
        sw ra,0x14(sp)
        sw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.ZANGIEF
        bne t1,t2,_end
        nop
        lw t1,0x24(t0)
        lli t2,Action.ZANGIEF_SPD_HOLD
        bne t1,t2,_end
        nop
        jal 0x800DEE98
        or a0,t0,r0
        lw a0,0x18(sp)
        lw t0,0x84(a0)
        lw t1,EVENTS(t0)
        lli t2,2
        bne t1,t2,_early
        nop
        lli t1,ZangiefMovesData.LANDED_MIN
        mtc1 t1,f6
        cvt.s.w f6,f6
        lwc1 f4,0x78(a0)
        c.le.s f6,f4
        nop
        bc1f _early
        nop
        lli t1,3
        sw t1,EVENTS(t0) // consume actual landed throw before any native release callback
        jal landed_release_
        nop
        b _recover
        nop
        _early:
        jal abort_
        lw a0,0x18(sp)
        _recover:
        jal recover_
        lw a0,0x18(sp)
        _end:
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x28
    }
}
