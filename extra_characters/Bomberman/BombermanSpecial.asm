// Bomberman owned Hero round fireball prototype; matched resource/layout required.
include "./bomb_fx_layout.asm"
// File6 must be bomb.bin (ITAttributes at0x40, own relocated DObj tree).
// Own movesets raise motion flag0 at throw8 / drop9 / jet8. No saved GObj.
// Offline draft: final ROM callbacks, packed model and live play need validation.

scope BombermanBomb {
    constant SPAWN_ITEM(spawn_)
    constant SHOW_GFX_WHEN_SPAWNED(OS.FALSE)
    constant PICKUP_ITEM_MAIN(0)
    constant PICKUP_ITEM_INIT(0)
    constant DROP_ITEM(begin_air_)
    constant THROW_ITEM(begin_air_)
    constant PLAYER_COLLISION(0)
    constant FOOTER(0x40)
    constant FUSE_TICKS(180)
    constant GROUNDED_SCALE_HI(0x3FA8) // 1.3125; seats the sphere on its first latitude ring
    constant BLAST_TICKS(3)
    constant OWNER_CAP(3)
    constant ITEM_ATTR(0x2D4)
    constant ITEM_UPDATE(0x378)

    OS.align(16)
    item_info_array:
    constant ITEM_INFO_ARRAY_ORIGIN(origin())
    dw 0 // assigned by Item.add_item
    dw Character.BOMBERMAN_file_6_ptr
    dw FOOTER
    dw 0x1C000000 // nGCMatrixKindTraRotRpyRSca
    dw 0 // flight has no active attack
    dw main_, map_, explode_, explode_, 0, 0, 0, 0

    // The state table starts at own flight state0; blast1 is finite and quiet.
    states:
    dw main_, map_, explode_, explode_, 0, 0, 0, 0
    dw blast_main_, 0, 0, 0, 0, 0, 0, 0

    // Validate the actual item descriptor before looking at its owner/status.
    // a0 live Item GObj; v0 own bomb bool, t0 valid ITStruct on success.
    scope eligible_: {
        or v0, r0, r0
        beqz a0, _end
        nop
        lw t0, 0x84(a0)
        beqz t0, _end
        nop
        lw t1, 0x0C(t0)
        lli t2, id
        bne t1, t2, _end
        nop
        li t1, Character.BOMBERMAN_file_6_ptr
        lw t1, 0(t1)
        beqz t1, _end
        nop
        addiu t1, t1, FOOTER
        lw t2, ITEM_ATTR(t0)
        bne t1, t2, _end
        nop
        lli v0, 1
        _end:
        jr ra
        nop
    }

    // Native ABI: (parent GObj, ITDesc*, pos*, vel*, flags@sp+10) -> GObj.
    // This wrapper never attaches the bomb to a fighter's item slot.
    scope spawn_: {
        addiu sp, sp, -0x28
        sw ra, 0x24(sp)
        sw a0, 0x18(sp)
        jal 0x8016E174
        sw r0, 0x10(sp)
        beqz v0, _end
        sw v0, 0x1C(sp)
        lw t0, 0x84(v0)
        lli t1, FUSE_TICKS
        sw t1, 0x2C0(t0)
        sw r0, 0x350(t0) // blast phase0
        sw r0, 0x354(t0) // creator FT identity stamp; compare only, never deref
        sw r0, 0x358(t0) // impact mode is armed only by Neutral B
        sw r0, 0x248(t0) // no bomb hurtbox/chain reactions in first pass
        sw r0, 0x10C(t0) // flight is a timed hazard, not contact damage
        // Keep native team/port ownership without retaining a creator pointer.
        lw t1, 0x18(sp)
        beqz t1, _end // registered Item factory also admits neutral stage spawns
        nop
        lw t2, 0(t1)
        lli t3, 0x03E8 // native fighter GObj kind
        bne t2, t3, _end
        nop
        lw t2, 0x84(t1)
        beqz t2, _end
        nop
        lw t3, 8(t2)
        lli t4, Character.id.BOMBERMAN
        bne t3, t4, _end
        nop
        sw t1, 8(t0)
        sw t2, 0x354(t0)
        or t1, t2, r0
        lbu t2, 0x0C(t1)
        sb t2, 0x14(t0)
        lbu t2, 0x0D(t1)
        sb t2, 0x15(t0)
        lw t2, 0x44(t1)
        sw t2, 0x24(t0)
        // Non-pickup was initialized false by itManagerMakeItem. Leave it so.
        _end:
        jal fuse_visual_
        lw a0, 0x1C(sp)
        lw v0, 0x1C(sp)
        lw ra, 0x24(sp)
        jr ra
        addiu sp, sp, 0x28
    }

    // Native Item scheduler moves by velocity after this callback, then maps.
    scope main_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        nop
        beqz v0, _quiet
        nop
        lw t1, 0x74(a0)
        bnez t1, _visual_ready
        nop
        sw r0, 0x10C(t0)
        lli v0, 1 // native dispatcher must retire before DObj physics
        b _return
        nop
        _visual_ready:
        lw t1, 0x350(t0)
        bnez t1, _quiet
        nop
        jal fuse_visual_
        nop
        lw t1, 0x2C0(t0)
        blez t1, _explode
        nop
        addiu t1, t1, -1
        sw t1, 0x2C0(t0)
        beqz t1, _explode
        nop
        lw t1, 0x108(t0)
        beqz t1, _ground
        nop
        or a0, t0, r0
        lui a1, 0x3FC0 // gravity1.5
        lui a2, 0x4210 // native total-speed cap36 for timed/drop bombs
        lw t1, 0x358(t0)
        beqz t1, _gravity
        nop
        lui a2, 0x4260 // cap56 preserves the deliberate Neutral B lob
        _gravity:
        jal 0x80172558
        nop
        b _quiet
        nop
        _ground:
        lwc1 f4, 0x2C(t0)
        li t1, 0x3F7DF3B6 // .992 friction; kick travels visibly
        mtc1 t1, f6
        mul.s f4, f4, f6
        abs.s f8, f4
        lui t1, 0x3F80
        mtc1 t1, f6
        c.lt.s f8, f6
        nop
        bc1fl _store
        nop
        mtc1 r0, f4
        _store:
        swc1 f4, 0x2C(t0)
        sw r0, 0x30(t0)
        b _quiet
        nop
        _explode:
        jal explode_
        lw a0, 0x18(sp)
        b _return
        nop
        _quiet:
        or v0, r0, r0
        _return:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }

    scope begin_air_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        lw a0, 0x84(a0)
        jal 0x80173F78 // itMapSetAir(ITStruct*)
        nop
        lw a0, 0x18(sp)
        li a1, states
        jal 0x80172EC8
        or a2, r0, r0
        or v0, r0, r0
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }

    scope map_: {
        addiu sp, sp, -0x28
        sw ra, 0x24(sp)
        sw a0, 0x18(sp)
        jal eligible_
        nop
        beqz v0, _end
        nop
        lw t1, 0x350(t0)
        bnez t1, _end
        nop
        lw t1, 0x108(t0)
        bnez t1, _air
        nop
        li a1, begin_air_
        jal 0x801735A0 // grounded wall/floor solve, fall callback at edge
        lw a0, 0x18(sp)
        lw t0, 0x18(sp)
        lw t0, 0x84(t0)
        lw t1, 0x108(t0)
        bnez t1, _end
        nop
        lhu t1, 0x8E(t0) // mask_curr = coll_data+56
        andi t1, t1, 0x21
        beqz t1, _end
        nop
        sw r0, 0x2C(t0) // stop at walls; no tunnelling or forced teleport
        b _end
        nop
        _air:
        lw a0, 0x18(sp)
        jal 0x801737B8 // itMapTestAllCollisionFlag(GObj*,mask)
        lli a1, 0x0C21
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lw t2, 0x358(t0)
        beqz t2, _timed_map
        lhu t1, 0x8E(t0)
        andi t1, t1, 0x0C21
        beqz t1, _end
        nop
        jal explode_
        nop
        b _end
        nop
        _timed_map:
        andi t1, t1, 0x0800
        bnez t1, _land
        nop
        // Native rebound handles walls/ceiling against solved normal.
        lli a1, 0x0421
        lui a2, 0x3F00
        jal 0x801737EC
        or a3, r0, r0
        b _end
        nop
        _land:
        sw r0, 0x30(t0)
        jal 0x80173F54
        or a0, t0, r0
        lw t0, 0x18(sp)
        lw t2, 0x74(t0)
        lui t3, GROUNDED_SCALE_HI
        sw t3, 0x40(t2)
        sw t3, 0x44(t2)
        sw t3, 0x48(t2)
        _end:
        or v0, r0, r0
        lw ra, 0x24(sp)
        jr ra
        addiu sp, sp, 0x28
    }

    // Fuse detonates exactly once. No hardcoded Link states/scales/events.
    scope explode_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        nop
        beqz v0, _end
        nop
        lw t1, 0x74(a0)
        bnez t1, _visual_ready
        nop
        sw r0, 0x10C(t0)
        lli v0, 1
        b _return // before native refresh's unconditional DObj read
        nop
        _visual_ready:
        lw t1, 0x350(t0)
        bnez t1, _end
        nop
        lw t2, 0x74(a0)
        lui t3, 0x3FA0 // 1.25x round blast, independently of fuse pulsing
        sw t3, 0x40(t2)
        sw t3, 0x44(t2)
        sw t3, 0x48(t2)
        sw r0, 0x38(t2)
        lli t1, 1
        sw t1, 0x350(t0) // consume before calls/particles
        sw r0, 0x2C(t0)
        sw r0, 0x30(t0)
        sw r0, 0x34(t0)
        sw r0, 0x248(t0)
        lli t1, BombermanBombFX.VISUAL_TICKS
        sw t1, 0x2C0(t0)
        jal 0x8017279C // clear owner + team; Link-like blast hits creator too
        lw a0, 0x18(sp)
        lw a0, 0x18(sp)
        li a1, states
        jal 0x80172EC8
        lli a2, 1
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lli t1, 12
        sw t1, 0x110(t0)
        lui t1, 0x3F80
        sw t1, 0x114(t0)
        sw t1, 0x118(t0)
        lli t1, Damage.id.FIRE
        sw t1, 0x11C(t0)
        li t1, 0x43898000 // radius275, matching the 1.25x visible fireball
        sw t1, 0x138(t0)
        lli t1, 65
        sw t1, 0x13C(t0)
        lli t1, 80
        sw t1, 0x140(t0)
        sw r0, 0x144(t0)
        lli t1, 35
        sw t1, 0x148(t0)
        sw r0, 0x14C(t0)
        lli t1, 1
        sw t1, 0x160(t0) // one hitbox
        lli t1, 2 // can_shield only: no rehit, reflect, hop or setoff
        sb t1, 0x158(t0)
        lli t1, 1 // fighters only; no accidental item chain mechanic
        sb t1, 0x154(t0)
        lli t1, 0x02B7
        sh t1, 0x156(t0)
        jal 0x8017275C // refresh records + NEW stationary attack positions
        nop
        lw a0, 0x18(sp)
        jal set_phase_dl_
        nop
        bnez v0, _sound
        nop
        // A missing visual resource/DObj must not leave invisible damage.
        lw t0, 0x84(a0)
        sw r0, 0x10C(t0)
        lli t1, 1
        b _end
        sw t1, 0x2C0(t0)
        _sound:
        jal 0x800269C0
        lli a0, Bomberman.FGM.HERO_NORMAL_EXPLOSION_29 // Hero normal explosion, explicit stock16k derivative
        _end:
        or v0, r0, r0
        _return:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }

    // Per-object DL only; shared File vertices and all source pixels are immutable.
    // a0=Item GObj preserved; v0=success; clobbers t0..t6 only.
    scope set_phase_dl_: {
        or v0, r0, r0
        beqz a0, _return
        nop
        lw t0, 0x84(a0)
        beqz t0, _return
        nop
        li t4, Character.BOMBERMAN_file_6_ptr
        lw t4, 0(t4)
        beqz t4, _return
        nop
        lw t5, ITEM_ATTR(t0)
        addiu t6, t4, FOOTER
        bne t5, t6, _return
        nop
        lw t5, 0x350(t0)
        lli t6, 1
        bne t5, t6, _return
        nop
        lw t1, 0x2C0(t0)
        blez t1, _return
        nop
        sltiu t5, t1, BombermanBombFX.VISUAL_TICKS + 1
        beqz t5, _return
        nop
        lw t2, 0x74(a0)
        beqz t2, _return
        nop
        lli t3, BombermanBombFX.PHASE0_DL
        slti t5, t1, 16
        beqz t5, _commit
        nop
        lli t3, BombermanBombFX.PHASE1_DL
        slti t5, t1, 11
        beqz t5, _commit
        nop
        lli t3, BombermanBombFX.PHASE2_DL
        slti t5, t1, 6
        beqz t5, _commit
        nop
        lli t3, BombermanBombFX.PHASE3_DL
        slti t5, t1, 3
        beqz t5, _commit
        nop
        lli t3, BombermanBombFX.PHASE4_DL
        slti t5, t1, 2
        beqz t5, _commit
        nop
        lli t3, BombermanBombFX.PHASE5_DL
        _commit:
        addu t3, t4, t3
        lbu t5, 0x54(t2)
        andi t5, t5, 0xFD
        sw t3, 0x50(t2)
        sb t5, 0x54(t2)
        lli v0, 1
        _return:
        jr ra
        nop
    }

    scope blast_main_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        nop
        beqz v0, _quiet
        nop
        lw t1, 0x350(t0)
        lli t2, 1
        bne t1, t2, _quiet
        nop
        lw t1, 0x2C0(t0)
        addiu t1, t1, -1
        sw t1, 0x2C0(t0)
        slti t2, t1, BombermanBombFX.VISUAL_TICKS - BombermanBombFX.DAMAGE_TICKS + 1
        beqz t2, _attack_checked
        nop
        sw r0, 0x10C(t0) // OFF before native attack positions/records processing
        _attack_checked:
        slti v0, t1, 1
        bnez v0, _end // native scheduler destroys before further processing
        nop
        lw a0, 0x18(sp)
        jal set_phase_dl_
        nop
        xori v0, v0, 1 // missing visual => retire this Item immediately
        b _end
        nop
        _quiet:
        or v0, r0, r0
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }

    // Instance-local transforms only; no File/DL mutation or new effect GObj.
    fuse_scales:; dw 0x3FA3D70A, 0x3FA9B7D0, 0x3FAEB37F, 0x3FB207E2, 0x3FB33333, 0x3FB207E2, 0x3FAEB37F, 0x3FA9B7D0, 0x3FA3D70A, 0x3F9DF644, 0x3F98FA95, 0x3F95A633, 0x3F947AE1, 0x3F95A633, 0x3F98FA95, 0x3F9DF644
    scope fuse_visual_: {
        OS.save_registers()
        jal eligible_
        nop
        beqz v0, _return
        nop
        lw t1, 0x350(t0)
        bnez t1, _return
        nop
        lw t2, 0x74(a0)
        beqz t2, _return
        nop
        lw t1, 0x2C0(t0)
        slti t3, t1, 60
        beqz t3, _index
        or t4, t1, r0
        sll t4, t4, 1
        _index:
        andi t4, t4, 15
        sll t4, t4, 2
        li t3, fuse_scales
        addu t3, t3, t4
        lw t3, 0(t3)
        lw t4, 0x108(t0)
        bnez t4, _commit_scale
        nop
        lui t3, GROUNDED_SCALE_HI
        _commit_scale:
        sw t3, 0x40(t2)
        sw t3, 0x44(t2)
        sw t3, 0x48(t2)
        andi t3, t1, 31
        bnez t3, _return
        nop
        jal 0x800269C0
        lli a0, Bomberman.FGM.FUSE_SIZZLE
        _return:
        OS.restore_registers()
        jr ra
        nop
    }

    scope arm_impact_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        nop
        beqz v0, _return
        nop
        lli t1, 1
        sw t1, 0x358(t0)
        sw t1, 0x110(t0) // light impact, followed by the existing 12-damage blast
        sw t1, 0x160(t0)
        lui t1, 0x3F80
        sw t1, 0x114(t0)
        sw t1, 0x118(t0)
        sw r0, 0x11C(t0)
        lui t1, 0x42C0 // radius96: twice R6's visible bomb body
        sw t1, 0x138(t0)
        lli t1, 45
        sw t1, 0x13C(t0)
        sw r0, 0x140(t0)
        sw r0, 0x144(t0)
        sw r0, 0x148(t0)
        sw r0, 0x14C(t0)
        lli t1, 2
        sb t1, 0x158(t0) // shieldable; no reflector, hop, rehit or setoff
        lli t1, 1
        sb t1, 0x154(t0) // fighters only
        sh r0, 0x156(t0)
        jal 0x8017275C
        lw a0, 0x18(sp)
        _return:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }

    // a0 fighter GObj, a1 mode0throw /1place /2dry kick scan /3kick only.
    // Dry scan and kick-only NEVER allocate. A vanished target stays a whiff.
    // Return bool1 for eligible/kicked, created GObj for spawn, or0 for none.
    // Walk live items, descriptor check FIRST, then compare (never deref) owner.
    scope release_: {
        addiu sp, sp, -0x68
        sw ra, 0x64(sp)
        sw s0, 0x50(sp)
        sw s1, 0x54(sp)
        sw s2, 0x58(sp)
        sw s3, 0x5C(sp)
        or s0, a0, r0
        or s1, a1, r0
        or s2, r0, r0 // own count
        sw r0, 0x4C(sp) // explicit result; no borrowed persistent Item pointer
        lw t0, 0x84(s0)
        lw t0, 0x78(t0) // current stage position pointer
        lw t1, 0(t0)
        sw t1, 0x20(sp)
        lw t1, 4(t0)
        sw t1, 0x24(sp)
        sw r0, 0x28(sp)
        li t0, 0x80046700
        lw s3, 0(t0)
        lli t0, 64
        sw t0, 0x48(sp) // bounded live traversal
        _scan:
        beqz s3, _make
        nop
        lw t0, 0x48(sp)
        beqz t0, _end // malformed/unexpected huge list: no extra allocation
        addiu t0, t0, -1
        sw t0, 0x48(sp)
        jal eligible_
        or a0, s3, r0
        beqz v0, _next
        nop
        lw t1, ITEM_UPDATE(t0)
        li t2, main_
        bne t1, t2, _next
        nop
        lw t1, 8(t0)
        bne t1, s0, _next
        nop
        lw t1, 0x354(t0)
        lw t2, 0x84(s0)
        bne t1, t2, _next // reused GObj with a new FT allocation is not creator
        nop
        addiu s2, s2, 1
        sltiu t1, s1, 2
        bnez t1, _next // ordinary place and throw do not change nearby bombs
        nop
        lw t1, 0x84(s0)
        lw t1, 0x14C(t1)
        bnez t1, _next // aerial DownB never kicks a grounded bomb
        nop
        lw t1, 0x108(t0)
        bnez t1, _next
        nop
        lw t1, 0x74(s3)
        lwc1 f4, 0x1C(t1)
        lwc1 f6, 0x20(sp)
        sub.s f4, f4, f6
        abs.s f8, f4
        lui t2, 0x42FA // within125 horizontal
        mtc1 t2, f10
        c.le.s f8, f10
        nop
        bc1f _next
        nop
        lwc1 f6, 0x20(t1)
        lwc1 f8, 0x24(sp)
        sub.s f6, f6, f8
        abs.s f6, f6
        lui t2, 0x4302 // within130 vertical for the doubled grounded body
        mtc1 t2, f10
        c.le.s f6, f10
        nop
        bc1f _next
        nop
        // Kick follows facing; only a bomb in the facing half-plane qualifies.
        lw t1, 0x84(s0)
        lw t1, 0x44(t1)
        mtc1 t1, f6
        cvt.s.w f6, f6
        mul.s f4, f4, f6
        mtc1 r0, f8
        c.lt.s f4, f8
        nop
        bc1t _next
        nop
        lli t2, 2
        beq s1, t2, _kick_success // predicate reads only, including fuse/pose
        nop
        lui t2, 0x4230 //44 units/tick, unchanged fuse
        mtc1 t2, f4
        mul.s f4, f4, f6
        swc1 f4, 0x2C(t0)
        sw t1, 0x24(t0)
        jal arm_impact_
        or a0, s3, r0
        lw t0, 0x84(s3)
        sw r0, 0x358(t0) // kicked bombs keep timed terrain behavior
        _kick_success:
        lli t1, 1
        sw t1, 0x4C(sp)
        b _end
        nop
        _next:
        b _scan
        lw s3, 4(s3)
        _make:
        sltiu t0, s1, 2
        beqz t0, _end // dry scan/kick-only cannot become a placement
        nop
        sltiu t0, s2, OWNER_CAP
        beqz t0, _end
        nop
        lw t0, 0x84(s0)
        lw t1, 0x44(t0)
        mtc1 t1, f4
        cvt.s.w f4, f4
        lui t1, 0x42AA // forward85
        mtc1 t1, f6
        mul.s f6, f6, f4
        lwc1 f8, 0x20(sp)
        add.s f8, f8, f6
        swc1 f8, 0x20(sp)
        lui t1, 0x4325 // throw165 high
        bnez s1, _drop
        nop
        mtc1 t1, f6
        lwc1 f8, 0x24(sp)
        add.s f8, f8, f6
        swc1 f8, 0x24(sp)
        lui t1, 0x41D0 //26 horizontal: deliberate lob
        mtc1 t1, f6
        mul.s f4, f4, f6
        swc1 f4, 0x30(sp)
        lui t1, 0x4230 //44 vertical: visible rising arc
        sw t1, 0x34(sp)
        b _spawn
        nop
        _drop:
        lw t2, 0x84(s0)
        lw t2, 0x14C(t2)
        bnez t2, _drop_height
        lui t1, 0x430C // airborne placement retains its 140-unit offset
        lui t1, 0x4290 // grounded placement starts two units above the 70-unit bottom
        _drop_height:
        mtc1 t1, f6
        lwc1 f8, 0x24(sp)
        add.s f8, f8, f6
        swc1 f8, 0x24(sp)
        sw r0, 0x30(sp)
        lui t1, 0xC100 // downward8, both ground/air resolve normally
        sw t1, 0x34(sp)
        _spawn:
        sw r0, 0x38(sp)
        or a0, s0, r0
        li a1, item_info_array
        addiu a2, sp, 0x20
        jal spawn_
        addiu a3, sp, 0x30
        sw v0, 0x4C(sp)
        beqz v0, _end
        nop
        bnez s1, _end // Down B remains timed and kickable
        nop
        jal arm_impact_
        or a0, v0, r0
        _end:
        lw v0, 0x4C(sp)
        lw s0, 0x50(sp)
        lw s1, 0x54(sp)
        lw s2, 0x58(sp)
        lw s3, 0x5C(sp)
        lw ra, 0x64(sp)
        jr ra
        addiu sp, sp, 0x68
    }
}
Item.add_item(BombermanBomb)

scope BombermanSpecial {
    constant FLAG(0x17C)
    constant PHASE(0x180)
    constant STARTED(0x184)
    constant CLEANUP(0xA0C)

    // a1 exact expected slot, or0 for any owned special. t0 FTStruct on success.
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
        bnez a1, _exact
        nop
        addiu t1, t1, -0xDF
        sltiu v0, t1, 7 // DF..E5, including owned kick
        jr ra
        nop
        _exact:
        xor t1, t1, a1
        sltiu v0, t1, 1
        _end:
        jr ra
        nop
    }

    scope initial_: {
        addiu sp, sp, -0x28
        sw ra, 0x24(sp)
        sw a0, 0x18(sp)
        sw a1, 0x1C(sp)
        beqz a0, _end
        nop
        lw t0, 0x84(a0)
        beqz t0, _end
        nop
        lw t1, 8(t0)
        lli t2, Character.id.BOMBERMAN
        bne t1, t2, _end
        nop
        or a2, r0, r0
        lui a3, 0x3F80
        jal 0x800E6F24
        sw r0, 0x10(sp)
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        sw r0, FLAG(t0)
        sw r0, PHASE(t0)
        sw r0, STARTED(t0)
        li t1, cleanup_
        sw t1, CLEANUP(t0)
        // Commit remaining jumps on either UpB start, including walk-off.
        lw t1, 0x1C(sp)
        addiu t1, t1, -0xE1
        sltiu t1, t1, 2
        beqz t1, _end
        nop
        jal consume_jumps_
        nop
        _end:
        lw a0, 0x18(sp)
        lw ra, 0x24(sp)
        jr ra
        addiu sp, sp, 0x28
    }

    scope consume_jumps_: {
        lw t0, 0x84(a0)
        lw t1, 0x9C8(t0)
        lw t1, 0x64(t1)
        jr ra
        sb t1, 0x148(t0)
    }

    // a1 slot from the wrapper. flag0 triggers exactly one release, consumed
    // BEFORE spawn/kick calls. Empty item pool still consumes that attempt.
    scope bomb_main_: {
        addiu sp, sp, -0x28
        sw ra, 0x24(sp)
        sw a0, 0x18(sp)
        sw a1, 0x1C(sp)
        jal eligible_
        nop
        beqz v0, _end
        nop
        lw t1, FLAG(t0)
        beqz t1, _clock
        nop
        sw r0, FLAG(t0)
        lw t1, PHASE(t0)
        bnez t1, _clock
        nop
        lli t1, 1
        sw t1, PHASE(t0)
        lw t1, 0x1C(sp)
        lli t2, 0xE5
        beq t1, t2, _kick_mode
        nop
        sltiu a1, t1, 0xE3
        xori a1, a1, 1 //drop forE3/E4
        b _release
        nop
        _kick_mode:
        lli a1, 3
        _release:
        jal BombermanBomb.release_
        lw a0, 0x18(sp)
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        _clock:
        lwc1 f4, 0x78(a0)
        mtc1 r0, f6
        c.le.s f4, f6
        nop
        bc1f _positive
        nop
        lw t1, STARTED(t0)
        beqz t1, _end //frame0 is valid until animation advances
        nop
        b _complete
        nop
        _positive:
        lli t1, 1
        sw t1, STARTED(t0)
        lw t1, 0x1C(sp)
        sltiu t1, t1, 0xE3
        beqz t1, _drop_duration
        lli t1, 28
        b _duration
        nop
        _drop_duration:
        lli t1, 26
        _duration:
        mtc1 t1, f6
        cvt.s.w f6, f6
        c.le.s f6, f4
        nop
        bc1f _end
        nop
        _complete:
        jal 0x800DEE54 //ground Wait or ordinary Fall by current kinetics
        lw a0, 0x18(sp)
        _end:
        lw ra, 0x24(sp)
        jr ra
        addiu sp, sp, 0x28
    }

    scope jet_main_: {
        addiu sp, sp, -0x28
        sw ra, 0x24(sp)
        sw a0, 0x18(sp)
        jal eligible_
        nop
        beqz v0, _end
        nop
        lw t1, FLAG(t0)
        beqz t1, _clock
        nop
        sw r0, FLAG(t0)
        lw t1, PHASE(t0)
        bnez t1, _clock
        nop
        lli t1, 1
        sw t1, PHASE(t0)
        lw t1, 0x14C(t0)
        bnez t1, _airborne
        nop
        jal 0x800DEEC8
        or a0, t0, r0
        _airborne:
        jal consume_jumps_
        lw a0, 0x18(sp)
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        _clock:
        lwc1 f4, 0x78(a0)
        mtc1 r0, f6
        c.le.s f4, f6
        nop
        bc1f _positive
        nop
        lw t1, STARTED(t0)
        beqz t1, _end
        nop
        b _complete
        nop
        _positive:
        lli t1, 1
        sw t1, STARTED(t0)
        lli t1, 35
        mtc1 t1, f6
        cvt.s.w f6, f6
        c.le.s f6, f4
        nop
        bc1f _duration
        nop
        lli t1, 2
        sw t1, PHASE(t0)
        _duration:
        lli t1, 52
        mtc1 t1, f6
        cvt.s.w f6, f6
        c.le.s f6, f4
        nop
        bc1f _end
        nop
        _complete:
        lw a0, 0x18(sp)
        lui a1, 0x3F40 //75% ordinary max drift
        or a2, r0, r0
        lli a3, 1 //gravity
        lli t1, 1
        sw t1, 0x10(sp) //special landing
        lui t1, 0x4190 //18 ticks landing lag
        sw t1, 0x14(sp)
        jal 0x801438F0
        sw r0, 0x18(sp) //no interrupt; saved GObj no longer used
        _end:
        lw ra, 0x24(sp)
        jr ra
        addiu sp, sp, 0x28
    }

    scope physics_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        or a1, r0, r0
        beqz v0, _end
        nop
        lw t1, 0x24(t0)
        addiu t1, t1, -0xE1
        sltiu t1, t1, 2
        beqz t1, _normal
        nop
        lw t1, PHASE(t0)
        lli t2, 1
        bne t1, t2, _normal
        nop
        lb t1, 0x1C2(t0)
        slti t2, t1, 81
        bnez t2, _min
        nop
        lli t1, 80
        _min:
        slti t2, t1, -80
        beqz t2, _steer
        nop
        addiu t1, r0, -80
        _steer:
        mtc1 t1, f4
        cvt.s.w f4, f4
        li t1, 0x3EA3D70A //.32: max25.6
        mtc1 t1, f6
        mul.s f4, f4, f6
        swc1 f4, 0x48(t0)
        lui t1, 0x4200 //fixed32 thrust, bounded by clip35
        sw t1, 0x4C(t0)
        b _end
        nop
        _normal:
        lw t1, 0x14C(t0)
        bnez t1, _air
        nop
        li t9, 0x800D8BB4
        b _tail
        nop
        _air:
        li t9, 0x800D90E0
        _tail:
        lw a0, 0x18(sp)
        lw ra, 0x14(sp)
        addiu sp, sp, 0x20
        jr t9
        nop
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }

    scope collision_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        or a1, r0, r0
        beqz v0, _end
        nop
        lw t1, 0x14C(t0)
        bnez t1, _air
        nop
        li a1, depart_
        jal 0x800DDDDC
        lw a0, 0x18(sp)
        b _end
        nop
        _air:
        lw t1, 0x24(t0)
        addiu t1, t1, -0xE1
        sltiu t1, t1, 2
        beqz t1, _bomb
        nop
        li a1, jet_land_
        jal 0x800DE80C //native ledge and landing handling
        lw a0, 0x18(sp)
        lw a0, 0x18(sp)
        jal eligible_
        or a1, r0, r0
        beqz v0, _end
        nop
        lhu t1, 0xCE(t0)
        andi t1, t1, 0x0421 //ceiling or wall aborts further thrust
        beqz t1, _end
        nop
        lli t1, 3
        sw t1, PHASE(t0)
        sw r0, 0x48(t0)
        sw r0, 0x4C(t0)
        b _end
        nop
        _bomb:
        li a1, bomb_land_
        jal 0x800DE6E4
        lw a0, 0x18(sp)
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }

    scope depart_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        or a1, r0, r0
        beqz v0, _end
        nop
        jal 0x800DEEC8
        or a0, t0, r0
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lw t1, 0x24(t0)
        addiu t1, t1, -0xE1
        sltiu t1, t1, 2
        beqz t1, _end
        nop
        jal consume_jumps_
        nop
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }

    scope bomb_land_: {
        // Kinetics-only transition preserves the original release marker.
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        jal eligible_
        or a1, r0, r0
        beqz v0, _end
        nop
        or a0, t0, r0
        lw ra, 0x14(sp)
        addiu sp, sp, 0x20
        j 0x800DEE98
        nop
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope jet_land_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal eligible_
        or a1, r0, r0
        beqz v0, _end
        nop
        lw t1, 0x24(t0)
        addiu t1, t1, -0xE1
        sltiu t1, t1, 2
        beqz t1, _end
        nop
        jal 0x800DEE98
        or a0, t0, r0
        lw a0, 0x18(sp)
        lli a1, 0x3B
        or a2, r0, r0
        lui a3, 0x3F80 //18-frame own animation /18lag =rate1
        jal 0x800E6F24
        sw r0, 0x10(sp)
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope cleanup_: {
        beqz a0, _end
        nop
        lw t0, 0x84(a0)
        beqz t0, _end
        nop
        lw t1, CLEANUP(t0)
        li t2, cleanup_
        bne t1, t2, _end
        nop
        lw t1, 8(t0)
        lli t2, Character.id.BOMBERMAN
        bne t1, t2, _end
        nop
        sw r0, FLAG(t0)
        sw r0, PHASE(t0)
        sw r0, STARTED(t0)
        // Native ftParamSetModelPartID(GObj*,game jointID,variant).
        // Torso is descriptor2/game6; restore the normal body even on a
        // preserving interruption/KO, after validating our registered cleanup.
        lli a1, 6
        j 0x800E8C70
        or a2, r0, r0
        _end:
        jr ra
        nop
    }
}

// Exact-slot wrappers; the animator retains six independent editable Actions.
scope BombermanThrowGround {
    scope initial_: {
        j BombermanSpecial.initial_
        lli a1, 0xDF
    }
    scope main_: {
        j BombermanSpecial.bomb_main_
        lli a1, 0xDF
    }
    scope physics_: {
        j BombermanSpecial.physics_
        nop
    }
    scope collision_: {
        j BombermanSpecial.collision_
        nop
    }
}
scope BombermanThrowAir {
    scope initial_: {
        j BombermanSpecial.initial_
        lli a1, 0xE0
    }
    scope main_: {
        j BombermanSpecial.bomb_main_
        lli a1, 0xE0
    }
    scope physics_: {
        j BombermanSpecial.physics_
        nop
    }
    scope collision_: {
        j BombermanSpecial.collision_
        nop
    }
}
scope BombermanDropGround {
    // Decide animation before SetStatus, without retaining the scanned Item.
    scope initial_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        beqz a0, _end
        nop
        lw t0, 0x84(a0)
        beqz t0, _end
        nop
        lw t1, 8(t0)
        lli t2, Character.id.BOMBERMAN
        bne t1, t2, _end
        nop
        jal BombermanBomb.release_
        lli a1, 2
        beqz v0, _select
        lli a1, 0xE3
        lli a1, 0xE5
        _select:
        jal BombermanSpecial.initial_
        lw a0, 0x18(sp)
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope main_: {
        j BombermanSpecial.bomb_main_
        lli a1, 0xE3
    }
    scope physics_: {
        j BombermanSpecial.physics_
        nop
    }
    scope collision_: {
        j BombermanSpecial.collision_
        nop
    }
}
scope BombermanDropAir {
    scope initial_: {
        j BombermanSpecial.initial_
        lli a1, 0xE4
    }
    scope main_: {
        j BombermanSpecial.bomb_main_
        lli a1, 0xE4
    }
    scope physics_: {
        j BombermanSpecial.physics_
        nop
    }
    scope collision_: {
        j BombermanSpecial.collision_
        nop
    }
}
scope BombermanJetGround {
    scope initial_: {
        j BombermanSpecial.initial_
        lli a1, 0xE1
    }
    scope main_: {
        j BombermanSpecial.jet_main_
        lli a1, 0xE1
    }
    scope physics_: {
        j BombermanSpecial.physics_
        nop
    }
    scope collision_: {
        j BombermanSpecial.collision_
        nop
    }
}
scope BombermanJetAir {
    scope initial_: {
        j BombermanSpecial.initial_
        lli a1, 0xE2
    }
    scope main_: {
        j BombermanSpecial.jet_main_
        lli a1, 0xE2
    }
    scope physics_: {
        j BombermanSpecial.physics_
        nop
    }
    scope collision_: {
        j BombermanSpecial.collision_
        nop
    }
}
scope BombermanKickGround {
    scope initial_: {
        j BombermanSpecial.initial_
        lli a1, 0xE5
    }
    scope main_: {
        j BombermanSpecial.bomb_main_
        lli a1, 0xE5
    }
    scope physics_: {
        j BombermanSpecial.physics_
        nop
    }
    scope collision_: {
        j BombermanSpecial.collision_
        nop
    }
}

