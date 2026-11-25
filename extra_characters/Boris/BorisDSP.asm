// Boris's ground/air weapon presentation. No inherited kick script, velocity,
// hitboxes, effects or recovery reset. Native physics retain friction/gravity.
scope BorisDSP {
    constant GROUND_ACTION(0x00E6)
    constant AIR_ACTION(0x00E7)
    constant SWITCH_SOUND(0x04C3)       // existing GoldenEye empty-gun click

    OS.align(4)
    moveset:
    dw 0

    event_table:
    dw BorisDSPData.SWITCH_FRAME, switch_weapon_
    dw BorisDSPData.HIDE_FRAME, BorisNSP.hide_gun_

    scope initial_ground_: {
        j       BorisNSP.initial_
        lli     a1, GROUND_ACTION
    }
    scope initial_air_: {
        j       BorisNSP.initial_
        lli     a1, AIR_ACTION
    }

    // Consume before dispatch. Repeated frames, held B and ground/air changes
    // cannot commit twice; a skipped marker is consumed on the next update.
    scope main_: {
        addiu   sp, sp, -0x0028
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
        lw      t1, BorisNSP.EVENT_CURSOR(t0)
        sltiu   t2, t1, 2
        beqz    t2, _duration
        nop
        sll     t2, t1, 3
        li      t3, event_table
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
        sw      t1, BorisNSP.EVENT_CURSOR(t0)
        lw      t9, 0x0004(t3)
        jalr    t9
        nop
        b       _events
        nop
        _duration:
        lw      a0, 0x0018(sp)
        lli     t0, BorisDSPData.DURATION
        mtc1    t0, f6
        cvt.s.w f6, f6
        lwc1    f4, 0x0078(a0)
        c.le.s  f6, f4
        nop
        bc1f    _end
        nop
        _complete:
        jal     BorisNSP.hide_gun_
        lw      a0, 0x0018(sp)
        jal     0x800DEE54             // native wait/fall; normal end cleanup
        lw      a0, 0x0018(sp)
        _end:
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0028
    }

    scope switch_weapon_: {
        addiu   sp, sp, -0x0028
        sw      ra, 0x0014(sp)
        lw      t0, 0x0084(a0)
        lw      t1, BorisNSP.SELECTED_WEAPON(t0)
        addiu   t1, t1, 1
        sltiu   t2, t1, BorisWeaponsData.COUNT
        bnez    t2, _commit
        nop
        or      t1, r0, r0
        _commit:
        sw      t1, BorisNSP.SELECTED_WEAPON(t0)
        jal     BorisNSP.show_gun_
        nop
        jal     0x800269C0
        lli     a0, SWITCH_SOUND
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0028
    }

    scope ground_collision_: {
        li      a1, air_transition_
        j       0x800DDDDC             // normal platform departure
        nop
    }
    scope air_collision_: {
        li      a1, ground_transition_
        j       0x800DE6E4             // normal landing, retain event cursor
        nop
    }
    scope ground_transition_: {
        lli     a1, GROUND_ACTION
        li      a2, 0x800DEE98
        j       BorisNSP.transition_
        nop
    }
    scope air_transition_: {
        lli     a1, AIR_ACTION
        li      a2, 0x800DEEC8
        j       BorisNSP.transition_
        nop
    }
}
