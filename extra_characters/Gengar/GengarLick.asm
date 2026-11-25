// Included inside scope Gengar. Ground/air tongue Lick replaces Disable while
// retaining the existing E5/E6 action slots and ordinary native end behavior.
scope Lick {
    constant GROUND_ACTION(0x00E5)
    constant AIR_ACTION(0x00E6)
    insert MOVESET, "moveset/LICK.bin"
    align(4)

    scope ground_initial_: {
        lli     a1, GROUND_ACTION
        b       initial_
        nop
    }

    scope air_initial_: {
        lli     a1, AIR_ACTION
        b       initial_
        nop
    }

    // a0 = fighter GObj; a1 = selected action. Do not call SetFighterAir on
    // aerial initiation: it would refill jumps_used to 1. Do not zero Y speed.
    scope initial_: {
        addiu   sp, sp, -0x0020
        sw      ra, 0x001C(sp)
        sw      a0, 0x0018(sp)
        or      a2, r0, r0                    // frame 0.0
        lui     a3, 0x3F80                    // animation speed 1.0
        jal     0x800E6F24                    // ftMainSetStatus
        sw      r0, 0x0010(sp)                // new attack, preserve flags 0
        jal     0x800E0830                    // ftMainPlayAnimEventsAll
        lw      a0, 0x0018(sp)
        lw      ra, 0x001C(sp)
        addiu   sp, sp, 0x0020
        jr      ra
        nop
    }

    scope ground_collision_: {
        addiu   sp, sp, -0x0018
        sw      ra, 0x0014(sp)
        li      a1, air_transition_
        jal     0x800DDE84                    // on-edge floor check, no slide-off
        nop
        lw      ra, 0x0014(sp)
        addiu   sp, sp, 0x0018
        jr      ra
        nop
    }

    scope air_collision_: {
        addiu   sp, sp, -0x0018
        sw      ra, 0x0014(sp)
        li      a1, ground_transition_
        jal     0x800DE6E4                    // landing check, no cliff grab
        nop
        lw      ra, 0x0014(sp)
        addiu   sp, sp, 0x0018
        jr      ra
        nop
    }

    // Genuine landing resets the normal jump counter and transfers air-X to
    // ground-X. Continue the same frame and hit records, never restart Lick.
    scope ground_transition_: {
        addiu   sp, sp, -0x0028
        sw      ra, 0x0024(sp)
        sw      a0, 0x0020(sp)
        jal     0x800DEE98                    // mpCommonSetFighterGround
        lw      a0, 0x0084(a0)
        lw      a0, 0x0020(sp)
        lli     a1, GROUND_ACTION
        lw      a2, 0x0078(a0)                // exact current animation frame
        lui     a3, 0x3F80
        lli     t0, 1                        // FTSTATUS_PRESERVE_HIT
        jal     0x800E6F24
        sw      t0, 0x0010(sp)
        lw      ra, 0x0024(sp)
        addiu   sp, sp, 0x0028
        jr      ra
        nop
    }

    // Floor loss is a real ground-to-air transition, so native SetFighterAir
    // establishes the walk-off counter. This helper is not used on air input.
    scope air_transition_: {
        addiu   sp, sp, -0x0028
        sw      ra, 0x0024(sp)
        sw      a0, 0x0020(sp)
        jal     0x800DEEC8                    // mpCommonSetFighterAir
        lw      a0, 0x0084(a0)
        lw      a0, 0x0020(sp)
        lli     a1, AIR_ACTION
        lw      a2, 0x0078(a0)
        lui     a3, 0x3F80
        lli     t0, 1                        // FTSTATUS_PRESERVE_HIT
        jal     0x800E6F24
        sw      t0, 0x0010(sp)
        lw      a0, 0x0020(sp)
        jal     0x800D8EB8                    // clamp air-X to normal maximum
        lw      a0, 0x0084(a0)
        lw      ra, 0x0024(sp)
        addiu   sp, sp, 0x0028
        jr      ra
        nop
    }
}
