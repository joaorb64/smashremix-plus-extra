// Projectile-owned family behavior. Every callback takes the weapon GObj.
// Native WPAttackColl flags are at WP+148, NOT the unrelated +158 field:
// setoff/rehit-item/rehit-fighter/rehit-shield/hop/reflect/absorb/not-heal
// occupy bits 7..0. Shieldability is bit 7 of the NEXT byte (+149).
scope BorisProjectiles {
    constant BLAST_UPDATE(0x80168F00)
    constant BLAST_RADIUS(0x43340000) // 180.0; fixed, never expanding
    constant BLAST_TICKS(4)
    constant EXPLOSION_SOUND(0x0000) // native nSYAudioFGMExplodeS

    // The small knife's broad face stays in the gameplay XY plane. Its
    // authored handle-up/blade-down pose is angle zero for either facing;
    // visual rotation is independent of its straight horizontal velocity.
    scope knife_launch_: {
        lw      t0, 0x0074(a0)
        jr      ra
        sw      r0, 0x0038(t0)
    }

    scope knife_main_: {
        addiu   sp, sp, -0x0020
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        jal     0x80167FE8             // native duration/removal contract
        lw      a0, 0x0084(a0)
        bnez    v0, _end
        nop
        lw      t0, 0x0018(sp)
        lw      t0, 0x0074(t0)
        lwc1    f4, 0x0038(t0)
        li      t1, 0x3F060A92         // pi/6: clockwise 30 degrees each tick
        mtc1    t1, f6
        sub.s   f4, f4, f6
        li      t1, 0x40C90FDB         // two pi, keep phase in [-2pi, 0]
        mtc1    t1, f6
        neg.s   f8, f6
        c.lt.s  f4, f8
        nop
        bc1f    _store
        nop
        add.s   f4, f4, f6
        _store:
        swc1    f4, 0x0038(t0)
        _end:
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0020
    }

    // Native reflection owns velocity, model facing, damage and owner/team
    // transfer. Preserve only the knife's independent visual spin phase.
    scope knife_reflect_: {
        addiu   sp, sp, -0x0028
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        lw      t0, 0x0074(a0)
        lw      t1, 0x0038(t0)
        sw      t1, 0x001C(sp)
        jal     0x80168A14
        nop
        lw      t0, 0x0018(sp)
        lw      t0, 0x0074(t0)
        lw      t1, 0x001C(sp)
        sw      t1, 0x0038(t0)
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0028
    }

    // Smoke's actual native ABI is Vec3f* -> LBParticle*. The Hazards caller
    // passes a1, but 800FF590 ignores it and writes a fixed scale. Set the
    // returned, successfully initialized transform to the requested 0.5.
    // Local allocation failure is harmless; no shared resource guard is used.
    scope smoke_: {
        addiu   sp, sp, -0x0018
        sw      ra, 0x0014(sp)
        jal     0x800FF590
        lui     a1, 0x3F00
        beqz    v0, _end
        nop
        lw      t0, 0x005C(v0)         // LBParticle.xf; nonnull on success
        lui     t1, 0x3F00
        sw      t1, 0x001C(t0)
        sw      t1, 0x0020(t0)
        sw      t1, 0x0024(t0)
        _end:
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0018
    }

    scope rocket_launch_: {
        lw      a0, 0x0074(a0)
        j       smoke_
        addiu   a0, a0, 0x001C
    }

    scope rocket_main_: {
        addiu   sp, sp, -0x0030
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        lw      t0, 0x0084(a0)
        lw      t1, 0x0278(t0)
        li      t2, BLAST_UPDATE
        beq     t1, t2, _end          // stale flight calls never restart a blast
        nop
        jal     0x80167FE8
        or      a0, t0, r0
        beqz    v0, _trail
        nop
        jal     rocket_detonate_
        lw      a0, 0x0018(sp)
        b       _end
        nop
        _trail:
        lw      a0, 0x0018(sp)
        lw      t0, 0x0084(a0)
        lw      t1, 0x0268(t0)
        andi    t1, t1, 3            // every four remaining flight ticks
        bnez    t1, _end
        nop
        lw      t1, 0x0074(a0)
        lwc1    f4, 0x001C(t1)
        // Native Fox reflection rotates velocity/model but leaves WP.lr
        // unchanged. Use current velocity sign for the actual flight rear.
        lwc1    f8, 0x0020(t0)
        mtc1    r0, f10
        c.lt.s  f8, f10
        lui     t2, 0x4248            // 50 units behind the rocket center
        mtc1    t2, f6
        bc1f    _rear
        nop
        neg.s   f6, f6
        _rear:
        sub.s   f4, f4, f6
        swc1    f4, 0x0020(sp)
        lw      t2, 0x0020(t1)
        sw      t2, 0x0024(sp)
        lw      t2, 0x0024(t1)
        sw      t2, 0x0028(sp)
        jal     smoke_
        addiu   a0, sp, 0x0020
        _end:
        or      v0, r0, r0
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0030
    }

    scope rocket_stage_: {
        addiu   sp, sp, -0x0020
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        jal     0x80167C04             // native swept stage collision
        nop
        beqz    v0, _end
        nop
        jal     rocket_detonate_
        lw      a0, 0x0018(sp)
        _end:
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0020
    }

    scope rocket_detonate_: {
        lw      t0, 0x0084(a0)
        lw      t1, 0x0278(t0)
        li      t2, BLAST_UPDATE
        beq     t1, t2, _already
        nop
        addiu   sp, sp, -0x0020
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        jal     0x80168F2C             // native in-place bomb explosion helper
        nop
        lw      a0, 0x0018(sp)
        lw      t0, 0x0084(a0)
        li      t1, BLAST_RADIUS
        sw      t1, 0x0128(t0)
        lli     t1, BLAST_TICKS
        sw      t1, 0x0268(t0)
        lli     t1, 1
        sw      t1, 0x0100(t0)         // stationary NEW hitbox, no old swept segment
        lbu     t1, 0x0148(t0)
        andi    t1, t1, 0x0081         // retain setoff/not-heal only; +149 untouched
        sb      t1, 0x0148(t0)
        // A contact pass may already have queued reflection/absorption along
        // with the hurt/shield hit. Prevent that pending flight interaction
        // from modifying the new blast after the dispatcher rereads callbacks.
        sw      r0, 0x0254(t0)
        sw      r0, 0x025C(t0)
        lw      a0, 0x0074(a0)
        jal     0x801005C8             // common particle bank, script 22
        addiu   a0, a0, 0x001C
        jal     0x800269C0
        lli     a0, EXPLOSION_SOUND
        lw      ra, 0x0014(sp)
        addiu   sp, sp, 0x0020
        _already:
        jr      ra
        or      v0, r0, r0
    }

    scope laser_stage_: {
        addiu   sp, sp, -0x0020
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        jal     0x80167C04
        nop
        beqz    v0, _end
        nop
        jal     laser_hit_
        lw      a0, 0x0018(sp)
        _end:
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0020
    }

    // A two-update compact blue/white spark reuses the bolt's own immutable
    // geometry. It has no active attack, no movement and no family FX resource.
    // Native absorption instead binds BorisNSP.projectile_hit_ (delete now).
    scope laser_hit_: {
        lw      t0, 0x0084(a0)
        lw      t1, 0x0278(t0)
        li      t2, laser_end_
        beq     t1, t2, _end
        nop
        sw      t2, 0x0278(t0)
        sw      r0, 0x027C(t0)
        sw      r0, 0x0280(t0)
        sw      r0, 0x0284(t0)
        sw      r0, 0x0288(t0)
        sw      r0, 0x028C(t0)
        sw      r0, 0x0290(t0)
        sw      r0, 0x0294(t0)
        sw      r0, 0x0254(t0)
        sw      r0, 0x025C(t0)
        sw      r0, 0x0100(t0)
        sb      r0, 0x0148(t0)
        sw      r0, 0x0020(t0)
        sw      r0, 0x0024(t0)
        sw      r0, 0x0028(t0)
        lli     t1, 2
        sw      t1, 0x0268(t0)
        lw      t0, 0x0074(a0)
        lui     t1, 0x3E00            // one eighth length, full blue width
        sw      t1, 0x0040(t0)
        _end:
        jr      ra
        or      v0, r0, r0
    }

    scope laser_end_: {
        j       0x80167FE8
        lw      a0, 0x0084(a0)
    }
}
