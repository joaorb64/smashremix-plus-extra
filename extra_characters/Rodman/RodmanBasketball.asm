// Owned chest pass and rising dunk. Source sprites informed staging only;
// no NBA Hangtime 3D animation or automatic player capture is claimed.
read32 rodman_native_initial, "../../../smashremix/roms/original.z64", 0xAB2B0
scope RodmanBasketball {
    constant PASS_GROUND(0xE4)
    constant PASS_AIR(0xE5)
    constant DUNK_GROUND(0xEB)
    constant DUNK_AIR(0xEE)
    constant EVENTS(0x17C)
    constant TURN_FLAG(0x180)
    constant STARTED(0x184)
    constant STATUS_CALLBACK(0xA0C)
    constant NATIVE_DISPLAY(0x800F293C)
    OS.align(4)
    empty_moveset:; dw 0

    scope initial_script_: {
        lw t0, 4(v1)
        lw t1, 0x2C(t0)
        li t2, NATIVE_DISPLAY
        bne t1, t2, _continue
        nop
        li t1, display_
        sw t1, 0x2C(t0)
        _continue:
        j rodman_native_initial // retain initialization for native Down B/entry
        nop
    }
    scope pass_ground_: {
        j initial_
        lli a1, PASS_GROUND
    }
    scope pass_air_: {
        j initial_
        lli a1, PASS_AIR
    }
    scope dunk_ground_: {
        j initial_
        lli a1, DUNK_GROUND
    }
    scope dunk_air_: {
        j initial_
        lli a1, DUNK_AIR
    }
    scope initial_: {
        addiu sp, sp, -0x30
        sw ra, 0x20(sp)
        sw a0, 0x24(sp)
        sw a1, 0x28(sp)
        or a2, r0, r0
        lui a3, 0x3F80
        jal 0x800E6F24
        sw r0, 0x10(sp)
        lw a0, 0x24(sp)
        lw t0, 0x84(a0)
        sw r0, EVENTS(t0)
        sw r0, TURN_FLAG(t0)
        sw r0, STARTED(t0)
        li t1, cleanup_
        sw t1, STATUS_CALLBACK(t0)
        lw t1, 0x28(sp)
        sltiu t1, t1, DUNK_GROUND
        bnez t1, _end
        nop
        lw t1, 0x9C8(t0)
        lw t1, 0x64(t1)
        sb t1, 0x148(t0) // rising dunk commits remaining jumps until native landing
        _end:
        lw ra, 0x20(sp)
        jr ra
        addiu sp, sp, 0x30
    }
    scope pass_main_: {
        j main_
        or a1, r0, r0
    }
    scope dunk_main_: {
        j main_
        lli a1, 1
    }
    scope main_: {
        addiu sp, sp, -0x38
        sw ra, 0x30(sp)
        sw a0, 0x34(sp)
        sw a1, 0x2C(sp)
        lw t0, 0x84(a0)
        lw t1, 0x24(t0)
        bnez a1, _check_dunk
        lli t2, PASS_GROUND
        beq t1, t2, _active
        lli t2, PASS_AIR
        bne t1, t2, _end
        nop
        b _active
        nop
        _check_dunk:
        lli t2, DUNK_GROUND
        beq t1, t2, _active
        lli t2, DUNK_AIR
        bne t1, t2, _end // reject stale saved callbacks after capture/hurt/KO
        nop
        _active:
        lwc1 f4, 0x78(a0)
        mtc1 r0, f6
        c.le.s f4, f6
        nop
        bc1f _running
        nop
        lw t1, STARTED(t0)
        bnez t1, _complete
        nop
        c.lt.s f4, f6
        nop
        bc1t _complete
        nop
        b _end // initial0 is a valid pose; terminal0 after positive playback is End
        nop
        _running:
        lli t1, 1
        sw t1, STARTED(t0)
        lw t1, 0x2C(sp)
        beqz t1, _pass_event
        nop
        lw t1, EVENTS(t0)
        bnez t1, _dunk_release
        nop
        lli t1, RodmanMovesData.DUNK_LAUNCH
        mtc1 t1, f6
        cvt.s.w f6, f6
        c.le.s f6, f4
        nop
        bc1f _duration
        nop
        lli t1, 1
        sw t1, EVENTS(t0) // consume before launch; repeated frames cannot rise twice
        jal launch_
        nop
        _dunk_release:
        lw a0, 0x34(sp)
        lw t0, 0x84(a0)
        lw t1, EVENTS(t0)
        lli t2, 1
        bne t1, t2, _duration
        nop
        lwc1 f4, 0x78(a0)
        lli t1, RodmanMovesData.DUNK_RELEASE
        mtc1 t1, f6
        cvt.s.w f6, f6
        c.le.s f6, f4
        nop
        bc1f _duration
        nop
        lli t1, 2
        sw t1, EVENTS(t0)
        jal fire_
        lli a1, 1
        b _duration
        nop
        _pass_event:
        lw t1, EVENTS(t0)
        bnez t1, _duration
        nop
        lli t1, RodmanMovesData.PASS_RELEASE
        mtc1 t1, f6
        cvt.s.w f6, f6
        c.le.s f6, f4
        nop
        bc1f _duration
        nop
        lli t1, 1
        sw t1, EVENTS(t0)
        jal fire_
        or a1, r0, r0
        _duration:
        lw a0, 0x34(sp)
        lw t0, 0x2C(sp)
        beqz t0, _duration_compare
        lli t1, RodmanMovesData.PASS_DURATION
        lli t1, RodmanMovesData.DUNK_DURATION
        _duration_compare:
        mtc1 t1, f6
        cvt.s.w f6, f6
        lwc1 f4, 0x78(a0)
        c.le.s f6, f4
        nop
        bc1f _end
        nop
        _complete:
        lw a0, 0x34(sp)
        lw t0, 0x2C(sp)
        bnez t0, _helpless
        nop
        jal 0x800DEE54
        nop
        b _end
        nop
        _helpless:
        li t0, RodmanMovesData.fall_drift
        lw a1, 0(t0)
        or a2, r0, r0
        lli a3, 1
        lli t0, 1
        sw t0, 0x10(sp)
        li t0, RodmanMovesData.landing_speed
        lw t0, 0(t0)
        sw t0, 0x14(sp)
        jal 0x801438F0 // native helpless fall, special landing, no recovery reset
        sw r0, 0x18(sp)
        _end:
        lw ra, 0x30(sp)
        jr ra
        addiu sp, sp, 0x38
    }
    scope launch_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        lw t0, 0x84(a0)
        sw t0, 0x18(sp)
        li t1, RodmanMovesData.launch_velocity
        lwc1 f4, 0(t1)
        lwc1 f6, 4(t1)
        lw t2, 0x44(t0)
        mtc1 t2, f8
        cvt.s.w f8, f8
        mul.s f4, f4, f8
        swc1 f4, 0x48(t0)
        swc1 f6, 0x4C(t0)
        lw t1, 0x14C(t0)
        bnez t1, _commit
        nop
        jal 0x800DEEC8
        or a0, t0, r0
        _commit:
        // Native SetAir writes jumps_used=1. Recommit this actor's actual
        // remaining-jump limit afterward, including already-airborne starts.
        jal commit_dunk_jumps_
        lw a0, 0x18(sp)
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    // a0=actual fighter struct. Shared departure also serves chest passes;
    // only Rodman's active dunk consumes its own attribute-defined maximum.
    scope commit_dunk_jumps_: {
        lw t0, 8(a0)
        lli t1, Character.id.RODMAN
        bne t0, t1, _end
        nop
        lw t0, 0x24(a0)
        lli t1, DUNK_GROUND
        beq t0, t1, _commit
        lli t1, DUNK_AIR
        bne t0, t1, _end
        nop
        _commit:
        lw t0, 0x9C8(a0)
        lw t0, 0x64(t0)
        sb t0, 0x148(a0)
        _end:
        jr ra
        nop
    }
    scope cleanup_: {
        lw t0, 0x84(a0)
        sw r0, EVENTS(t0)
        sw r0, STARTED(t0)
        jr ra
        sw r0, TURN_FLAG(t0)
    }
    scope physics_: {
        lw t0, 0x84(a0)
        lw t0, 0x14C(t0)
        bnez t0, _air
        nop
        j 0x800D8BB4
        nop
        _air:
        j 0x800D90E0
        nop
    }
    scope pass_collision_: {
        lw t0, 0x84(a0)
        lw t0, 0x14C(t0)
        bnez t0, _air
        nop
        li a1, depart_
        j 0x800DDDDC
        nop
        _air:
        li a1, pass_land_
        j 0x800DE6E4
        nop
    }
    scope dunk_collision_: {
        lw t0, 0x84(a0)
        lw t0, 0x14C(t0)
        bnez t0, _air
        nop
        li a1, depart_
        j 0x800DDDDC
        nop
        _air:
        li a1, dunk_land_
        j 0x800DE80C // native landing/ledge checks
        nop
    }
    scope depart_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        lw a0, 0x84(a0)
        sw a0, 0x18(sp)
        jal 0x800DEEC8
        nop
        jal commit_dunk_jumps_
        lw a0, 0x18(sp)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope pass_land_: {
        lw a0, 0x84(a0)
        j 0x800DEE98
        nop
    }
    scope dunk_land_: {
        addiu sp, sp, -0x28
        sw ra, 0x20(sp)
        sw a0, 0x24(sp)
        jal 0x800DEE98
        lw a0, 0x84(a0)
        lw a0, 0x24(sp)
        lli a1, 0x3B
        or a2, r0, r0
        li t0, RodmanMovesData.landing_speed
        lw a3, 0(t0)
        jal 0x800E6F24
        sw r0, 0x10(sp)
        lw ra, 0x20(sp)
        jr ra
        addiu sp, sp, 0x28
    }

    OS.align(16)
    pass_projectile:
    dw 0,1,Character.RODMAN_file_6_ptr,0,0x1C000000
    dw ball_main_,0x80167C04,remove_,remove_,remove_,remove_,0x80168A14,remove_,0,0,0
    dunk_projectile:
    dw 0,1,Character.RODMAN_file_6_ptr,64,0x1C000000
    dw ball_main_,0x80167C04,remove_,remove_,remove_,remove_,0x80168A14,remove_,0,0,0
    scope fire_: {
        addiu sp, sp, -0x48
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        sw a1, 0x1C(sp)
        sw s1, 0x34(sp)
        li t1, RodmanMovesData.ball_grip
        lw t2, 0(t1)
        sw t2, 0x20(sp)
        lw t2, 4(t1)
        sw t2, 0x24(sp)
        lw t2, 8(t1)
        sw t2, 0x28(sp)
        lw t0, 0x84(a0)
        lw a0, RodmanMovesData.HAND_STRUCT_OFFSET(t0)
        jal 0x800EDF24
        addiu a1, sp, 0x20
        sw r0, 0x28(sp)
        lw a0, 0x18(sp)
        lw s1, 0x84(a0)
        lw t1, 0x1C(sp)
        li a1, pass_projectile
        beqz t1, _constructor
        nop
        li a1, dunk_projectile
        _constructor:
        addiu a2, sp, 0x20
        jal 0x801655C8
        lui a3, 0x8000
        beqz v0, _end
        nop
        lw t0, 0x84(v0)
        lli t1, RodmanMovesData.LIFETIME
        sw t1, 0x268(t0)
        lw t1, 0x1C(sp)
        li t2, RodmanMovesData.pass_velocity
        beqz t1, _velocity
        nop
        li t2, RodmanMovesData.dunk_velocity
        _velocity:
        lwc1 f4, 0(t2)
        lwc1 f6, 4(t2)
        lw t1, 0x18(t0)
        mtc1 t1, f8
        cvt.s.w f8, f8
        mul.s f4, f4, f8
        swc1 f4, 0x20(t0)
        swc1 f6, 0x24(t0)
        sw r0, 0x28(t0)
        _end:
        lw s1, 0x34(sp)
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x48
    }
    scope ball_main_: {
        addiu sp, sp, -0x20
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        jal 0x80167FE8
        lw a0, 0x84(a0)
        bnez v0, _end
        nop
        lw a0, 0x18(sp)
        lw a0, 0x84(a0)
        li t1, RodmanMovesData.gravity
        lw a1, 0(t1)
        jal 0x80168088 // native gravity/terminal velocity; no stored fighter handles
        lw a2, 4(t1)
        lw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lw t1, 0x18(t0)
        mtc1 t1, f4
        cvt.s.w f4, f4
        li t1, RodmanMovesData.spin
        lwc1 f6, 0(t1)
        mul.s f4, f4, f6
        lw t0, 0x74(a0)
        lwc1 f6, 0x38(t0)
        add.s f6, f6, f4
        swc1 f6, 0x38(t0)
        or v0, r0, r0
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x20
    }
    scope remove_: {
        jr ra
        lli v0,1
    }

    // Draw only the held phase; restore the original hand display in this call.
    // Hurt, death, interruption, costumes and other actions retain native hands.
    scope display_: {
        addiu sp, sp, -0x28
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lw t1, 8(t0)
        lli t2, Character.id.RODMAN
        bne t1, t2, _native_only // a reused TagTeam GObj must not access Rodman's hand contract
        nop
        lw t1, RodmanMovesData.HAND_STRUCT_OFFSET(t0)
        sw t1, 0x1C(sp)
        lw t2, 0x50(t1)
        sw t2, 0x20(sp)
        lw t2, 0x24(t0)
        lli t3, PASS_GROUND
        beq t2, t3, _pass
        lli t3, PASS_AIR
        beq t2, t3, _pass
        lli t3, DUNK_GROUND
        beq t2, t3, _dunk
        lli t3, DUNK_AIR
        bne t2, t3, _draw
        nop
        _dunk:
        b _visible
        lli t3, RodmanMovesData.DUNK_RELEASE
        _pass:
        lli t3, RodmanMovesData.PASS_RELEASE
        _visible:
        lli t2, RodmanMovesData.BALL_SHOW
        mtc1 t2, f6
        cvt.s.w f6, f6
        lwc1 f4, 0x78(a0)
        c.le.s f6, f4
        nop
        bc1f _draw
        nop
        mtc1 t3, f6
        cvt.s.w f6, f6
        c.lt.s f4, f6
        nop
        bc1f _draw
        nop
        li t2, Character.RODMAN_file_4_ptr
        lw t2, 0(t2)
        li t3, RodmanMovesData.HELD_BALL_DISPLAY
        addu t2, t2, t3
        sw t2, 0x50(t1)
        _draw:
        jal NATIVE_DISPLAY
        lw a0, 0x18(sp)
        lw t1, 0x1C(sp)
        lw t2, 0x20(sp)
        sw t2, 0x50(t1)
        b _end
        nop
        _native_only:
        jal NATIVE_DISPLAY
        lw a0, 0x18(sp)
        _end:
        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x28
    }
}
