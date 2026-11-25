// Boris's selected-weapon burst. Timings and muzzle come from authored data.
// Native references: ftmain.c, ftparam.c, objanim.c and wptypes.h in
// https://github.com/VetriTheRetri/ssb-decomp-re .
scope BorisNSP {
    if BorisWeaponsData.RECORD_SIZE != 0x50 {
        error "Boris weapon record stride must match the generated ABI"
    }
    constant GROUND_ACTION(0x00E4)
    constant AIR_ACTION(0x00E5)
    constant KNIFE_GROUND_ACTION(0x00E8)
    constant KNIFE_AIR_ACTION(0x00E9)
    constant EXTRA_GUN_ACTION_START(0x00EF)
    constant EXTRA_GUN_ACTION_COUNT(16)
    constant EVENT_CURSOR(0x017C)
    constant GUN_VISIBLE(0x0180)
    constant PREVIOUS_FORM(0x0184)
    constant KNIFE_RELEASED(PREVIOUS_FORM) // E8/E9 never invalidate hand forms
    constant FLASH_END_FRAME(0x0188)    // motion_vars.flags.flag3, owned by this move
    constant HAND_FORM_CURRENT(0x0975 + BorisNSPData.HAND_ENGINE_ID * 2)
    constant STATUS_CALLBACK(0x0A0C)
    constant SELECTED_WEAPON(0x0ADC)   // character passive state, not move scratch
    constant projectile_struct(BorisWeaponsData.projectile_rcp90)

    // Native spawn/stock initialization supplies v1 and a continuation, not a
    // normal function return. Tag Team also clears this same passive word.
    // Boris disables Captain's separate landing clear of this word. Retained
    // Up B does not use it. Native display registration precedes init.
    scope initial_script_: {
        sw      r0, SELECTED_WEAPON(v1)
        lw      t0, 0x0004(v1)         // fighter GObj, already has its renderer
        lw      t1, 0x002C(t0)
        li      t2, BorisWeaponVisuals.NATIVE_DISPLAY
        bne     t1, t2, _continue     // retain wrapper or deliberate custom renderer
        nop
        li      t1, BorisWeaponVisuals.display_
        sw      t1, 0x002C(t0)
        _continue:
        j       0x800D7F0C
        nop
    }

    // a0 = fighter GObj; v0 = immutable selected record. Clobbers t0/t1.
    // Only spawn and DSP's commit write selection. A burst owns its action
    // exclusively, so ordinary updates and transitions cannot change its gun.
    scope weapon_record_: {
        lw      t0, 0x0084(a0)
        lw      t1, SELECTED_WEAPON(t0)
        sll     t1, t1, 4
        sll     v0, t1, 2
        addu    t1, t1, v0            // index * 80; no additional scratch register
        li      v0, BorisWeaponsData.weapons
        jr      ra
        addu    v0, v0, t1
    }

    // Empty moveset prevents inherited Falcon Punch hitboxes, effects and FGM.
    // Each immutable weapon record owns its event table. Native B-button
    // item-use precedence stays intact.
    OS.align(4)
    moveset:
    dw 0

    knife_event_table:
    dw BorisKnifeData.RELEASE_FRAME, knife_release_
    dw BorisKnifeData.REARM_FRAME, knife_rearm_

    scope initial_ground_: {
        j       initial_
        lli     a1, GROUND_ACTION
    }
    scope initial_air_: {
        j       initial_
        lli     a1, AIR_ACTION
    }
    scope initial_: {
        addiu   sp, sp, -0x0028
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        // DSP also shares this initializer. Only the neutral E4/E5 entry
        // requests remap to a selected gun or throw; DSP must stay E6/E7.
        addiu   t1, a1, -GROUND_ACTION
        sltiu   t1, t1, 2
        beqz    t1, _status
        nop
        jal     weapon_record_
        nop
        addiu   t1, a1, -GROUND_ACTION
        sll     t1, t1, 1             // ground/air halfword in immutable record
        addu    v0, v0, t1
        lhu     a1, BorisWeaponsData.ACTIONS(v0)
        _status:
        or      a2, r0, r0
        lui     a3, 0x3F80
        jal     0x800E6F24             // ftMainSetStatus; reset previous move
        sw      r0, 0x0010(sp)
        lw      a0, 0x0018(sp)
        lw      t0, 0x0084(a0)
        sw      r0, EVENT_CURSOR(t0)
        sw      r0, GUN_VISIBLE(t0)
        sw      r0, PREVIOUS_FORM(t0)
        sw      r0, FLASH_END_FRAME(t0)
        li      t1, cleanup_
        sw      t1, STATUS_CALLBACK(t0)
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0028
    }

    // GObj.anim_frame advances during the animation; End makes it <= 0.
    // Consume each event before dispatch and catch up crossed thresholds.
    // Repeated frames/hitlag cannot emit another round; no float equality.
    scope main_: {
        addiu   sp, sp, -0x0028
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        jal     update_flash_
        nop
        lw      a0, 0x0018(sp)
        lwc1    f4, 0x0078(a0)
        mtc1    r0, f6
        c.le.s  f4, f6
        nop
        bc1t    _complete
        nop
        _events:
        lw      a0, 0x0018(sp)
        jal     weapon_record_
        nop
        lw      t1, EVENT_CURSOR(t0)
        lw      t3, BorisWeaponsData.FIRING_DATA(v0)
        lw      t2, 0x0004(t3)        // show + actual shots + hide
        sltu    t2, t1, t2
        beqz    t2, _duration
        nop
        sll     t2, t1, 3
        addiu   t3, t3, 0x0008
        addu    t3, t3, t2
        lw      t4, 0x0000(t3)
        mtc1    t4, f6
        cvt.s.w f6, f6
        lwc1    f4, 0x0078(a0)
        c.le.s  f6, f4
        nop
        bc1f    _duration
        nop
        addiu   t1, t1, 1
        sw      t1, EVENT_CURSOR(t0)
        lw      t9, 0x0004(t3)
        jalr    t9
        addiu   a1, t1, -2            // explicit shot ordinal 0/1/2, not cursor
        b       _events
        nop
        _duration:
        lw      a0, 0x0018(sp)
        jal     weapon_record_
        nop
        lw      t0, BorisWeaponsData.FIRING_DATA(v0)
        lw      t0, 0x0000(t0)
        mtc1    t0, f6
        cvt.s.w f6, f6
        lwc1    f4, 0x0078(a0)
        c.le.s  f6, f4
        nop
        bc1f    _end
        nop
        _complete:
        jal     hide_gun_
        lw      a0, 0x0018(sp)
        jal     0x800DEE54             // mpCommonSetFighterWaitOrFall
        lw      a0, 0x0018(sp)
        _end:
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0028
    }

    // The throw has its own authored release/rearm timeline. It does not
    // select a gun form or run either of the common burst's later shot slots.
    scope knife_main_: {
        addiu   sp, sp, -0x0020
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        lwc1    f4, 0x0078(a0)
        mtc1    r0, f6
        c.le.s  f4, f6
        nop
        bc1t    _complete
        nop
        _events:
        lw      a0, 0x0018(sp)
        lw      t0, 0x0084(a0)
        lw      t1, EVENT_CURSOR(t0)
        sltiu   t2, t1, 2
        beqz    t2, _duration
        nop
        sll     t2, t1, 3
        li      t3, knife_event_table
        addu    t3, t3, t2
        lw      t4, 0x0000(t3)
        mtc1    t4, f6
        cvt.s.w f6, f6
        lwc1    f4, 0x0078(a0)
        c.le.s  f6, f4
        nop
        bc1f    _duration
        nop
        addiu   t1, t1, 1
        sw      t1, EVENT_CURSOR(t0)   // consume first: hitlag cannot throw twice
        lw      t9, 0x0004(t3)
        jalr    t9
        nop
        b       _events
        nop
        _duration:
        lw      a0, 0x0018(sp)
        lli     t0, BorisKnifeData.DURATION
        mtc1    t0, f6
        cvt.s.w f6, f6
        lwc1    f4, 0x0078(a0)
        c.le.s  f6, f4
        nop
        bc1f    _end
        nop
        _complete:
        jal     cleanup_
        lw      a0, 0x0018(sp)
        jal     0x800DEE54
        lw      a0, 0x0018(sp)
        _end:
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0020
    }

    scope knife_release_: {
        addiu   sp, sp, -0x0020
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        jal     fire_
        or      a1, r0, r0
        beqz    v0, _end              // no object: retain the held knife
        nop
        lw      t0, 0x0018(sp)
        lw      t0, 0x0084(t0)
        lli     t1, 1
        sw      t1, KNIFE_RELEASED(t0)
        _end:
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0020
    }

    scope knife_rearm_: {
        lw      t0, 0x0084(a0)
        jr      ra
        sw      r0, KNIFE_RELEASED(t0)
    }

    // Use the native form invalidation/restoration mechanism. Contrary to an
    // old Piano comment, 800091F4 removes materials, it does not push a DL.
    // Setting form -1 marks the part dirty and makes both native detail changes
    // and forced action changes safe. The exported display is valid at both LODs.
    scope show_gun_: {
        addiu   sp, sp, -0x0028
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        lw      t0, 0x0084(a0)
        lw      t1, GUN_VISIBLE(t0)
        bnez    t1, _end
        nop
        lb      t1, HAND_FORM_CURRENT(t0)
        sw      t1, PREVIOUS_FORM(t0)
        lli     a1, BorisNSPData.HAND_ENGINE_ID
        jal     0x800E8C70             // ftParamSetModelPartID(object, hand, -1)
        addiu   a2, r0, -1
        lw      a0, 0x0018(sp)
        jal     weapon_record_
        nop
        lw      t1, BorisNSPData.HAND_STRUCT_OFFSET(t0)
        li      t2, Character.BORIS_file_4_ptr
        lw      t2, 0x0000(t2)
        lw      t3, BorisWeaponsData.GUN_DISPLAY(v0)
        addu    t2, t2, t3
        sw      t2, 0x0050(t1)
        lli     t1, 1
        sw      t1, GUN_VISIBLE(t0)
        // Explicitly mark restoration even if the previous form was hidden.
        lbu     t1, 0x018C(t0)
        ori     t1, t1, 0x0010
        sb      t1, 0x018C(t0)
        _end:
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0028
    }

    scope hide_gun_: {
        addiu   sp, sp, -0x0028
        sw      ra, 0x0014(sp)
        lw      t0, 0x0084(a0)
        sw      r0, FLASH_END_FRAME(t0)
        lw      t1, GUN_VISIBLE(t0)
        beqz    t1, _end
        nop
        sw      r0, GUN_VISIBLE(t0)
        lb      t1, HAND_FORM_CURRENT(t0)
        addiu   t2, r0, -1
        bne     t1, t2, _end           // native action reset already restored it
        nop
        lw      a2, PREVIOUS_FORM(t0)
        bne     a2, t2, _restore
        lli     a1, BorisNSPData.HAND_ENGINE_ID
        // Native SetModelPartID skips an unchanged -1. Restore a previously
        // hidden hand explicitly; no materials were attached by this display.
        lw      t1, BorisNSPData.HAND_STRUCT_OFFSET(t0)
        b       _end
        sw      r0, 0x0050(t1)
        _restore:
        jal     0x800E8C70
        nop
        _end:
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0028
    }

    // ftMainSetStatus invokes this even when the new action preserves models.
    // Damage, capture, death, respawn and Tag Team exits cancel remaining shots.
    // Existing bullets finish independently. This restores native hand state;
    // BorisWeaponVisuals still presents the selected gun on every normal draw.
    scope cleanup_: {
        addiu   sp, sp, -0x0028
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        jal     hide_gun_
        nop
        lw      a0, 0x0018(sp)
        lw      t0, 0x0084(a0)
        sw      r0, EVENT_CURSOR(t0)
        sw      r0, GUN_VISIBLE(t0)
        sw      r0, PREVIOUS_FORM(t0)
        sw      r0, FLASH_END_FRAME(t0)
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0028
    }

    scope ground_collision_: {
        li      a1, air_transition_
        j       0x800DDDDC             // platform departure, normal slide-off
        nop
    }
    scope air_collision_: {
        li      a1, ground_transition_
        j       0x800DE6E4             // landing, no ledge grab during burst
        nop
    }

    scope knife_ground_collision_: {
        li      a1, knife_air_transition_
        j       0x800DDDDC
        nop
    }
    scope knife_air_collision_: {
        li      a1, knife_ground_transition_
        j       0x800DE6E4
        nop
    }
    scope knife_ground_transition_: {
        lli     a1, KNIFE_GROUND_ACTION
        li      a2, 0x800DEE98
        j       knife_transition_
        nop
    }
    scope knife_air_transition_: {
        lli     a1, KNIFE_AIR_ACTION
        li      a2, 0x800DEEC8
        j       knife_transition_
        nop
    }
    scope knife_transition_: {
        addiu   sp, sp, -0x0030
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        sw      a1, 0x001C(sp)
        lw      t0, 0x0084(a0)
        lw      t1, EVENT_CURSOR(t0)
        sw      t1, 0x0020(sp)
        lw      t1, KNIFE_RELEASED(t0)
        sw      t1, 0x0024(sp)
        lw      t1, 0x0078(a0)
        sw      t1, 0x0028(sp)
        jalr    a2
        or      a0, t0, r0
        lw      a0, 0x0018(sp)
        lw      a1, 0x001C(sp)
        lw      a2, 0x0028(sp)
        lui     a3, 0x3F80
        jal     0x800E6F24
        sw      r0, 0x0010(sp)
        lw      a0, 0x0018(sp)
        lw      t0, 0x0084(a0)
        lw      t1, 0x0020(sp)
        sw      t1, EVENT_CURSOR(t0)
        lw      t1, 0x0024(sp)
        sw      t1, KNIFE_RELEASED(t0)
        sw      r0, GUN_VISIBLE(t0)
        sw      r0, FLASH_END_FRAME(t0)
        li      t1, cleanup_
        sw      t1, STATUS_CALLBACK(t0)
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0030
    }
    scope ground_transition_: {
        lli     a1, 0
        li      a2, 0x800DEE98         // mpCommonSetFighterGround
        j       select_transition_
        nop
    }
    scope air_transition_: {
        lli     a1, 2
        li      a2, 0x800DEEC8         // mpCommonSetFighterAir
        j       select_transition_
        nop
    }
    // Preserve the selected weapon's phase-matched ground/air clip. The
    // shared transition below retains cursor, frame and flash expiry.
    scope select_transition_: {
        addiu   sp, sp, -0x0020
        sw      ra, 0x0014(sp)
        sw      a1, 0x0018(sp)
        sw      a2, 0x001C(sp)
        jal     weapon_record_
        nop
        lw      t1, 0x0018(sp)
        addu    v0, v0, t1
        lhu     a1, BorisWeaponsData.ACTIONS(v0)
        jal     transition_
        lw      a2, 0x001C(sp)
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0020
    }
    scope transition_: {
        addiu   sp, sp, -0x0038
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        sw      a1, 0x001C(sp)
        lw      t0, 0x0084(a0)
        lw      t1, EVENT_CURSOR(t0)
        sw      t1, 0x0020(sp)
        lw      t1, GUN_VISIBLE(t0)
        sw      t1, 0x0024(sp)
        lw      t1, 0x0078(a0)
        sw      t1, 0x0028(sp)
        lw      t1, FLASH_END_FRAME(t0)
        sw      t1, 0x002C(sp)
        jalr    a2
        or      a0, t0, r0
        lw      a0, 0x0018(sp)
        lw      a1, 0x001C(sp)
        lw      a2, 0x0028(sp)
        lui     a3, 0x3F80
        jal     0x800E6F24
        sw      r0, 0x0010(sp)
        lw      a0, 0x0018(sp)
        lw      t0, 0x0084(a0)
        lw      t1, 0x0020(sp)
        sw      t1, EVENT_CURSOR(t0)   // callbacks cannot replay consumed events
        lw      t1, 0x002C(sp)
        sw      t1, FLASH_END_FRAME(t0) // keep the original expiry, never extend it
        li      t1, cleanup_
        sw      t1, STATUS_CALLBACK(t0)
        lw      t1, 0x0024(sp)
        beqz    t1, _end
        nop
        jal     show_gun_
        nop
        jal     update_flash_
        lw      a0, 0x0018(sp)
        _end:
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0038
    }

    // a1 is the shot ordinal 0..2. The event dispatcher passes it explicitly.
    // Records/descriptors remain immutable, including after an owner switches.
    // Weapon-owned timelines dispatch only actual shots. A direct unsupported
    // ordinal is rejected before muzzle, projectile, sound or flash work.
    // v0 returns the successful projectile GObj, or zero when suppressed/full.
    scope fire_: {
        addiu   sp, sp, -0x0050
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        sw      s1, 0x0034(sp)
        sw      r0, 0x0030(sp)
        jal     weapon_record_
        sw      a1, 0x003C(sp)
        sw      v0, 0x0038(sp)
        lw      t1, 0x003C(sp)
        lw      t2, BorisWeaponsData.SHOT_COUNT(v0)
        sltu    t2, t1, t2
        beqz    t2, _end
        nop
        lw      t1, BorisWeaponsData.MUZZLE + 0x0(v0)
        sw      t1, 0x0020(sp)
        lw      t1, BorisWeaponsData.MUZZLE + 0x4(v0)
        sw      t1, 0x0024(sp)
        lw      t1, BorisWeaponsData.MUZZLE + 0x8(v0)
        sw      t1, 0x0028(sp)
        lw      a0, BorisNSPData.HAND_STRUCT_OFFSET(t0)
        jal     0x800EDF24             // local muzzle -> posed world position
        addiu   a1, sp, 0x0020
        sw      r0, 0x0028(sp)         // gameplay depth convention
        lw      a0, 0x0018(sp)         // fighter ownership/team, not an item
        // Remix's shared projectile constructor hook reads its saved caller
        // s1 as a fighter pointer. Establish that ABI explicitly for this move.
        lw      s1, 0x0084(a0)
        lw      t0, 0x0038(sp)
        lw      a1, BorisWeaponsData.PROJECTILE(t0)
        addiu   a2, sp, 0x0020
        jal     0x801655C8             // wpManagerMakeWeapon
        lui     a3, 0x8000
        beqz    v0, _effects           // genuine local projectile-pool exhaustion
        sw      v0, 0x0030(sp)
        lw      t0, 0x0084(v0)
        lw      t2, 0x0038(sp)
        lw      t1, BorisWeaponsData.LIFETIME(t2)
        sw      t1, 0x0268(t0)
        lw      t1, 0x0018(t0)         // projectile facing inherited from fighter
        mtc1    t1, f4
        cvt.s.w f4, f4
        lwc1    f6, BorisWeaponsData.SPEED(t2)
        lw      t1, 0x003C(sp)
        sll     t1, t1, 3
        addu    t2, t2, t1
        lwc1    f8, BorisWeaponsData.SHOT_VECTORS + 0x0(t2)
        lwc1    f10, BorisWeaponsData.SHOT_VECTORS + 0x4(t2)
        mul.s   f14, f6, f8
        mul.s   f14, f14, f4           // facing mirrors only horizontal motion
        mul.s   f12, f6, f10
        swc1    f14, 0x0020(t0)
        swc1    f12, 0x0024(t0)
        sw      r0, 0x0028(t0)
        jal     0x8001863C             // native atan2(y,x) model Z rotation
        nop
        lw      v0, 0x0030(sp)
        lw      t0, 0x0074(v0)
        swc1    f0, 0x0038(t0)
        // Immutable family hook runs only after successful construction and
        // velocity setup. It cannot borrow fighter selection or WP scratch.
        lw      t0, 0x0038(sp)
        lw      t9, BorisWeaponsData.LAUNCH_CALLBACK(t0)
        beqz    t9, _effects
        nop
        jalr    t9
        or      a0, v0, r0
        _effects:
        jal     muzzle_flash_
        lw      a0, 0x0018(sp)
        lw      t0, 0x0038(sp)
        jal     0x800269C0
        lw      a0, BorisWeaponsData.SHOT_SOUND(t0)
        _end:
        lw      v0, 0x0030(sp)
        lw      s1, 0x0034(sp)
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0050
    }

    // a0 = fighter GObj. The authored tapered burst is part of an alternate
    // hand+gun display, so it follows the barrel's full pose and facing.
    // No particle allocation, billboard alpha state or detached world effect.
    scope muzzle_flash_: {
        lw      t0, 0x0084(a0)
        lw      t1, GUN_VISIBLE(t0)
        beqz    t1, _end
        nop
        lw      t1, SELECTED_WEAPON(t0)
        sll     t1, t1, 4
        sll     t2, t1, 2
        addu    t1, t1, t2
        li      t2, BorisWeaponsData.weapons
        addu    t2, t2, t1
        lw      t1, BorisWeaponsData.FLASH_DURATION(t2)
        mtc1    t1, f6
        cvt.s.w f6, f6
        lwc1    f4, 0x0078(a0)
        add.s   f4, f4, f6
        swc1    f4, FLASH_END_FRAME(t0)
        j       update_flash_
        nop
        _end:
        jr      ra
        nop
    }

    // Called on move updates and after either ground/air transition. Repeated
    // frames retain the same expiry; skipping frames expires on the first
    // update at or after it. Native action cleanup hides both display variants.
    scope update_flash_: {
        lw      t0, 0x0084(a0)
        lw      t1, GUN_VISIBLE(t0)
        beqz    t1, _end
        nop
        lw      t1, SELECTED_WEAPON(t0)
        sll     t1, t1, 4
        sll     t2, t1, 2
        addu    t1, t1, t2
        li      t2, BorisWeaponsData.weapons
        addu    t2, t2, t1
        lw      t1, FLASH_END_FRAME(t0)
        beqz    t1, _gun_only
        nop
        lwc1    f6, FLASH_END_FRAME(t0)
        lwc1    f4, 0x0078(a0)
        c.le.s  f6, f4
        nop
        bc1f    _flash
        nop
        _gun_only:
        sw      r0, FLASH_END_FRAME(t0)
        lw      t3, BorisWeaponsData.GUN_DISPLAY(t2)
        b       _display
        nop
        _flash:
        lw      t3, BorisWeaponsData.FLASH_DISPLAY(t2)
        _display:
        li      t2, Character.BORIS_file_4_ptr
        lw      t2, 0x0000(t2)
        addu    t2, t2, t3
        lw      t1, BorisNSPData.HAND_STRUCT_OFFSET(t0)
        sw      t2, 0x0050(t1)
        _end:
        jr      ra
        nop
    }

    scope projectile_main_: {
        j       0x80167FE8             // decrement lifetime; return true at zero
        lw      a0, 0x0084(a0)
    }
    scope projectile_stage_: {
        addiu   sp, sp, -0x0028
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        jal     0x80167C04             // swept native stage collision
        nop
        beqz    v0, _end
        nop
        jal     projectile_hit_
        lw      a0, 0x0018(sp)
        _end:
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0028
    }
    scope projectile_hit_: {
        // Keep the native hurtbox/shield feedback without adding a red burst.
        // Stage contact simply removes the small physical round.
        jr      ra
        lli     v0, 1                 // every stage/shield/hurtbox contact deletes
    }
}
