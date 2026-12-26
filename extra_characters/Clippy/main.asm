// Clippy: MARIO's moves and animations until edited (ssb64_model import writes its own here)
scope Clippy {
    // ---- Down-B tornado (ground 0xE3 / air 0xE4): Mario's scripts with the Hyrule Castle
    // tornado's sounds; dspecial_tornado (model swap, eyes) runs beside them.
    TORNADO_GROUND:
    Moveset.CONCURRENT_STREAM(dspecial_tornado)
    dw 0xC403C007
    dw 0xBC000004
    dw 0x60000001
    dw 0x3800011B
    dw 0x0C000030, 0x008C0000, 0x012C0096, 0x2D000007, 0x00222300
    dw 0x0C800030, 0x008C0000, 0x012CFF6A, 0x2D000007, 0x00222300
    dw 0x0D000030, 0x00DC0000, 0x00000000, 0x16800007, 0x00220500
    dw 0x04000004
    dw 0x8000000D
    dw 0x0C000030, 0x00A00000, 0x01180096, 0x2D000007, 0x00222300
    dw 0x0C800030, 0x00A00000, 0x0118FF6A, 0x2D000007, 0x00222300
    dw 0x04000001
    dw 0x18000000
    dw 0x04000002
    dw 0x84000000
    dw 0xBC000003
    dw 0x0C000030, 0x00C80000, 0x012C0096, 0x16800007, 0x00423C00
    dw 0x0C800030, 0x00C80000, 0x012CFF6A, 0x16800007, 0x00423C00
    dw 0x58000001
    dw 0x60000000
    dw 0x04000002
    dw 0x18000000
    dw 0x00000000
    TORNADO_AIR:
    Moveset.CONCURRENT_STREAM(dspecial_tornado)
    dw 0xC403C007
    dw 0x60000001
    dw 0x3800011B
    dw 0x0C000030, 0x008C0000, 0x012C0096, 0x2D000007, 0x00222300
    dw 0x0C800030, 0x008C0000, 0x012CFF6A, 0x2D000007, 0x00222300
    dw 0x0D000030, 0x00B40000, 0x00000000, 0x16800007, 0x00220500
    dw 0x04000004
    dw 0x8000000D
    dw 0x0C000030, 0x008C0000, 0x01040096, 0x2D000007, 0x00222300
    dw 0x0C800030, 0x008C0000, 0x0104FF6A, 0x2D000007, 0x00222300
    dw 0x0D000030, 0x00A00000, 0x00500000, 0xE9800007, 0x00220500
    dw 0x0D800030, 0x00640000, 0x01A40000, 0xE9800007, 0x00222300
    dw 0x04000001
    dw 0x18000000
    dw 0x04000002
    dw 0x84000000
    dw 0x0C000030, 0x00C80000, 0x012C0096, 0x16800007, 0x00423C00
    dw 0x0C800030, 0x00C80000, 0x012CFF6A, 0x16800007, 0x00423C00
    dw 0x0D000030, 0x00DC0000, 0x00500000, 0xE9800007, 0x00423C00
    dw 0x0D800030, 0x005A0000, 0x01A40000, 0xE9800007, 0x00423C00
    dw 0x58000001
    dw 0x60000000
    dw 0x5C000001
    dw 0x04000004
    dw 0x18000000
    dw 0x00000000

    // Tornado hits make the Hyrule tornado's "trapped" sound. Wraps Remix's hook on the hit-sound
    // call (Japan.japanese_sfx_ at 0x800DF86C; s1 = the attacking player, a0 = the sound).
    scope tornado_hit_sfx_: {
        OS.patch_start(0x0005B06C, 0x800DF86C)
        jal     tornado_hit_sfx_
        sw      t7, 0x0004(s0)                 // original line 1
        OS.patch_end()

        addiu   sp, sp, -0x0010
        sw      ra, 0x0004(sp)
        jal     Japan.japanese_sfx_            // Remix's own handling first (a0 = the sound)
        nop
        lw      ra, 0x0004(sp)
        addiu   sp, sp, 0x0010
        lbu     t7, 0x000B(s1)                 // t7 = attacker's character
        lli     at, Character.id.CLIPPY
        bne     t7, at, _end
        lw      t7, 0x0024(s1)                 // (delay slot) t7 = attacker's action
        lli     at, 0x00E3                     // MarioTornado
        beq     t7, at, _tornado
        lli     at, 0x00E4                     // MarioTornadoAir
        bne     t7, at, _end
        nop
        _tornado:
        lli     a0, 0x011C                   // nSYAudioFGMHyruleTwisterTrapped
        _end:
        lw      t7, 0x0004(s0)                 // restore t7 / v1 as japanese_sfx_ leaves them
        jr      ra
        addiu   v1, t7, -0x0004
    }

    NSPECIAL_GROUND:
    dw 0xBC000003
    dw 0xAC000004
    dw 0x08000010
    dw 0x54000001
    Moveset.SFX(FGM.PAPERTHROW)
    dw 0xC4000006
    dw 0x0800001E
    dw 0xAC000000
    dw 0x00000000
    NSPECIAL_AIR:
    dw 0xAC000004
    dw 0x08000010
    dw 0x54000001
    Moveset.SFX(FGM.PAPERTHROW)
    dw 0xC4000006
    dw 0x0800001E
    dw 0xAC000000
    dw 0x00000000
    FSMASH_FSMASHHIGH:
    dw 0xBC000003                          // feet follow slopes (Mario's)
    Moveset.AFTER(6)
    dw 0xA0300005, 0xAC000004           // the checkmark, brows up
    Moveset.SFX(0x9E)
    Moveset.AFTER(13)
    Moveset.SFX(0x43)
    Moveset.AFTER(16)
    Moveset.HITBOX(6, 0, 0, 0, 250, 125, 110, 1, 1, 17, 0, 0, 1, 30, 0, 100, 40, 0, 2)
    Moveset.HITBOX(6, 1, 0, 0, 100, 60, 100, 1, 1, 13, 0, 0, 1, 25, 0, 95, 361, 0, 1)
    dw 0x98004C00, 0x00000000, 0xFF6A0000, 0x00000000   // Mario's dust kick-up behind
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.AFTER(40)
    dw 0xA0300000, 0xAC000000
    Moveset.END()
    FSMASH_FSMASHMIDHIGH:
    dw 0xBC000003                          // feet follow slopes (Mario's)
    Moveset.AFTER(6)
    dw 0xA0300005, 0xAC000004           // the checkmark, brows up
    Moveset.SFX(0x9E)
    Moveset.AFTER(13)
    Moveset.SFX(0x43)
    Moveset.AFTER(16)
    Moveset.HITBOX(6, 0, 0, 0, 250, 125, 110, 1, 1, 17, 0, 0, 1, 30, 0, 100, 40, 0, 2)
    Moveset.HITBOX(6, 1, 0, 0, 100, 60, 100, 1, 1, 13, 0, 0, 1, 25, 0, 95, 361, 0, 1)
    dw 0x98004C00, 0x00000000, 0xFF6A0000, 0x00000000   // Mario's dust kick-up behind
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.AFTER(40)
    dw 0xA0300000, 0xAC000000
    Moveset.END()
    FSMASH_FSMASH:
    dw 0xBC000003                          // feet follow slopes (Mario's)
    Moveset.AFTER(6)
    dw 0xA0300005, 0xAC000004           // the checkmark, brows up
    Moveset.SFX(0x9E)
    Moveset.AFTER(13)
    Moveset.SFX(0x43)
    Moveset.AFTER(16)
    Moveset.HITBOX(6, 0, 0, 0, 250, 125, 110, 1, 1, 16, 0, 0, 1, 30, 0, 100, 40, 0, 2)
    Moveset.HITBOX(6, 1, 0, 0, 100, 60, 100, 1, 1, 12, 0, 0, 1, 25, 0, 95, 361, 0, 1)
    dw 0x98004C00, 0x00000000, 0xFF6A0000, 0x00000000   // Mario's dust kick-up behind
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.AFTER(40)
    dw 0xA0300000, 0xAC000000
    Moveset.END()
    FSMASH_FSMASHMIDLOW:
    dw 0xBC000003                          // feet follow slopes (Mario's)
    Moveset.AFTER(6)
    dw 0xA0300005, 0xAC000004           // the checkmark, brows up
    Moveset.SFX(0x9E)
    Moveset.AFTER(13)
    Moveset.SFX(0x43)
    Moveset.AFTER(16)
    Moveset.HITBOX(6, 0, 0, 0, 250, 125, 110, 1, 1, 15, 0, 0, 1, 30, 0, 100, 40, 0, 2)
    Moveset.HITBOX(6, 1, 0, 0, 100, 60, 100, 1, 1, 11, 0, 0, 1, 25, 0, 95, 361, 0, 1)
    dw 0x98004C00, 0x00000000, 0xFF6A0000, 0x00000000   // Mario's dust kick-up behind
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.AFTER(40)
    dw 0xA0300000, 0xAC000000
    Moveset.END()
    FSMASH_FSMASHLOW:
    dw 0xBC000003                          // feet follow slopes (Mario's)
    Moveset.AFTER(6)
    dw 0xA0300005, 0xAC000004           // the checkmark, brows up
    Moveset.SFX(0x9E)
    Moveset.AFTER(13)
    Moveset.SFX(0x43)
    Moveset.AFTER(16)
    Moveset.HITBOX(6, 0, 0, 0, 250, 125, 110, 1, 1, 15, 0, 0, 1, 30, 0, 100, 40, 0, 2)
    Moveset.HITBOX(6, 1, 0, 0, 100, 60, 100, 1, 1, 11, 0, 0, 1, 25, 0, 95, 361, 0, 1)
    dw 0x98004C00, 0x00000000, 0xFF6A0000, 0x00000000   // Mario's dust kick-up behind
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.AFTER(40)
    dw 0xA0300000, 0xAC000000
    Moveset.END()
    DAIR_SHOVEL:
    Moveset.AFTER(2)
    dw 0xA0300006, 0xAC000004           // the shovel, brows up
    Moveset.AFTER(9)
    Moveset.SFX(0x2A)
    Moveset.HITBOX(6, 0, 0, 0, -50, 0, 100, 1, 1, 14, 0, 0, 1, 20, 0, 90, 275, 1, 2)
    Moveset.HITBOX(6, 1, 0, 0, -90, 6, 80, 1, 1, 14, 0, 0, 1, 20, 0, 90, 275, 1, 2)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.HITBOX(6, 0, 0, 0, 40, 0, 90, 1, 1, 9, 0, 0, 1, 20, 0, 80, 45, 1, 1)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.AFTER(30)
    dw 0xA0300000, 0xAC000000
    Moveset.END()
    DTILT_WIRE:
    dw 0xBC000002                          // Mario's slope contour
    Moveset.AFTER(3)
    dw 0xA0300009, 0xAC000004           // unbent wire, brows up
    Moveset.AFTER(5)
    dw 0x4C00002A                          // swing (Mario's)
    Moveset.HITBOX(6, 0, 0, 0, -128, 110, 70, 1, 1, 8, 0, 0, 1, 30, 0, 70, 80, 1, 1)
    Moveset.HITBOX(6, 1, 0, 0, -128, 290, 80, 1, 1, 10, 0, 0, 1, 30, 0, 85, 30, 1, 1)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.AFTER(22)
    dw 0xA0300000, 0xAC000000
    Moveset.END()
    DSMASH_BIKE:
    dw 0xBC000004                          // Mario's slope contour
    Moveset.AFTER(2)
    dw 0xA030000A, 0xAC000006           // the bicycle
    Moveset.SFX(0x9E)
    Moveset.AFTER(8)
    dw 0x4C00002A                          // swing (Mario's)
    Moveset.HITBOX(6, 0, 0, 0, -99, 82, 95, 1, 1, 16, 0, 0, 1, 25, 0, 95, 361, 1, 2)
    Moveset.HITBOX(6, 1, 0, 0, -60, 20, 80, 1, 1, 13, 0, 0, 1, 25, 0, 90, 361, 1, 1)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.AFTER(15)
    dw 0x4C00002A
    Moveset.HITBOX(6, 0, 0, 0, -99, -82, 95, 1, 1, 14, 0, 0, 1, 25, 0, 95, 361, 1, 2)
    Moveset.HITBOX(6, 1, 0, 0, -60, -20, 80, 1, 1, 12, 0, 0, 1, 25, 0, 90, 361, 1, 1)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.AFTER(36)
    dw 0xA0300000, 0xAC000000
    Moveset.END()
    UPB_ROPE:
    dw 0xA0300007, 0xAC000004           // the rope
    dw 0xC4000009
    dw 0x08000002
    dw 0x74000003
    Moveset.HITBOX(6, 0, 0, 0, 220, 0, 110, 1, 1, 5, 0, 0, 1, 0, 110, 100, 70, 0, 1)
    Moveset.HITBOX(6, 1, 0, 0, 422, 0, 130, 1, 1, 5, 0, 0, 1, 0, 110, 100, 90, 0, 1)
    dw 0x98004C00, 0x00000000, 0xFF6A0000, 0x00000000
    dw 0x04000001
    dw 0x38000044
    dw 0x08000006
    dw 0x74000001
    dw 0x68000000
    dw 0x58000001
    dw 0x5C000001
    dw 0x80000008
    Moveset.HITBOX(6, 0, 0, 0, 220, 0, 110, 1, 1, 1, 0, 0, 1, 0, 100, 100, 75, 0, 1)
    Moveset.HITBOX(6, 1, 0, 0, 422, 0, 130, 1, 1, 1, 0, 0, 1, 0, 100, 100, 80, 0, 1)
    dw 0x04000002
    dw 0x18000000
    dw 0x84000000
    Moveset.HITBOX(6, 0, 0, 0, 220, 0, 110, 1, 1, 3, 0, 0, 1, 0, 0, 170, 50, 0, 2)
    Moveset.HITBOX(6, 1, 0, 0, 422, 0, 130, 1, 1, 3, 0, 0, 1, 0, 0, 170, 50, 0, 2)
    dw 0x04000002
    dw 0x18000000
    dw 0x00000000
    NOTE_FLOAT:
    dw 0xA0300008, 0xAC000002           // on the note
    Moveset.LOOP(250)
    Moveset.HITBOX(6, 0, 0, 0, -140, -10, 120, 1, 1, 5, 0, 0, 0, 30, 0, 60, 361, 0, 0)
    Moveset.WAIT(10)
    Moveset.END_HITBOXES()
    Moveset.WAIT(2)
    Moveset.END_LOOP()
    Moveset.END()
    JAB1_KNOCK:
    Moveset.AFTER(2)
    Moveset.HITBOX(6, 0, 0, 0, 60, 80, 80, 1, 1, 3, 0, 0, 1, 0, 0, 100, 80, 0, 0)
    Moveset.HITBOX(6, 1, 0, 0, 20, 40, 70, 1, 1, 3, 0, 0, 1, 0, 0, 100, 80, 0, 0)
    dw 0x4C00002B
    Moveset.WAIT(2)
    Moveset.END_HITBOXES()
    Moveset.AFTER(10)
    dw 0x58000001                          // Mario's: the next jab can follow
    Moveset.END()
    JAB2_KNOCK:
    Moveset.AFTER(3)
    Moveset.HITBOX(6, 0, 0, 0, 60, 85, 80, 1, 1, 3, 0, 0, 1, 0, 0, 100, 80, 0, 0)
    Moveset.HITBOX(6, 1, 0, 0, 20, 45, 70, 1, 1, 3, 0, 0, 1, 0, 0, 100, 80, 0, 0)
    dw 0x4C00002B
    Moveset.WAIT(3)
    Moveset.END_HITBOXES()
    Moveset.AFTER(8)
    dw 0x58000001                          // Mario's: the next jab can follow
    Moveset.END()
    JAB3_EYES:
    Moveset.AFTER(2)
    dw 0xA0300002, 0xAC000005      // his eyes zoom out at them
    Moveset.AFTER(3)
    Moveset.HITBOX(6, 0, 0, 0, 112, 70, 110, 1, 1, 5, 0, 0, 1, 25, 0, 100, 361, 0, 1)
    Moveset.HITBOX(6, 1, 0, 0, 40, 40, 80, 1, 1, 4, 0, 0, 1, 20, 0, 100, 361, 0, 1)
    dw 0x4C00002A                          // swing (Mario's)
    Moveset.WAIT(4)
    Moveset.END_HITBOXES()
    Moveset.AFTER(16)
    dw 0xA0300000, 0xAC000000                // paperclip again
    Moveset.END()
    DASH_BIKE:
    dw 0xBC000004                          // Mario's slope contour
    Moveset.AFTER(2)
    dw 0xA030000A, 0xAC000006      // the bicycle
    Moveset.SFX(0x9E)
    Moveset.AFTER(6)
    Moveset.HITBOX(6, 0, 0, 0, -99, 82, 95, 1, 1, 9, 0, 0, 1, 30, 0, 70, 60, 1, 1)
    Moveset.HITBOX(6, 1, 0, 0, -60, 10, 90, 1, 1, 8, 0, 0, 1, 30, 0, 70, 60, 1, 1)
    dw 0x4C00002A                          // swing (Mario's)
    Moveset.WAIT(5)
    Moveset.HITBOX(6, 0, 0, 0, -99, 82, 85, 1, 1, 6, 0, 0, 1, 20, 0, 60, 60, 1, 1)
    Moveset.HITBOX(6, 1, 0, 0, -60, 10, 80, 1, 1, 5, 0, 0, 1, 20, 0, 60, 60, 1, 1)
    Moveset.WAIT(10)
    Moveset.END_HITBOXES()
    Moveset.AFTER(32)
    dw 0xA0300000, 0xAC000000                // paperclip again
    Moveset.END()
    FTILT_SCOPE:
    Moveset.AFTER(3)
    dw 0xA030000B, 0xAC000004      // the telescope
    Moveset.AFTER(8)
    Moveset.HITBOX(6, 0, 0, 0, 70, 250, 85, 1, 1, 11, 0, 0, 1, 10, 0, 100, 361, 1, 1)
    Moveset.HITBOX(6, 1, 0, 0, 70, 120, 75, 1, 1, 8, 0, 0, 1, 10, 0, 90, 361, 1, 1)
    dw 0x4C00002A                          // swing (Mario's)
    Moveset.WAIT(6)
    Moveset.END_HITBOXES()
    Moveset.AFTER(30)
    dw 0xA0300000, 0xAC000000                // paperclip again
    Moveset.END()
    UTILT_WIRE:
    Moveset.AFTER(3)
    dw 0xA0300009, 0xAC000004      // unbent wire
    Moveset.AFTER(5)
    Moveset.HITBOX(6, 0, 0, 0, -128, 290, 85, 1, 1, 9, 0, 0, 1, 30, 0, 100, 85, 1, 1)
    Moveset.HITBOX(6, 1, 0, 0, -128, 130, 75, 1, 1, 7, 0, 0, 1, 30, 0, 90, 95, 1, 1)
    dw 0x4C00002A                          // swing (Mario's)
    Moveset.WAIT(8)
    Moveset.END_HITBOXES()
    Moveset.AFTER(26)
    dw 0xA0300000, 0xAC000000                // paperclip again
    Moveset.END()
    USMASH_SPRING:
    Moveset.AFTER(3)
    dw 0xA030000E, 0xAC000004      // the coil spring
    Moveset.AFTER(8)
    Moveset.SFX(0x9E)
    Moveset.HITBOX(6, 0, 0, 0, 270, 0, 135, 1, 1, 17, 0, 0, 1, 30, 0, 100, 88, 1, 2)
    Moveset.HITBOX(6, 1, 0, 0, 120, 0, 110, 1, 1, 14, 0, 0, 1, 30, 0, 95, 80, 1, 1)
    dw 0x4C00002A                          // swing (Mario's)
    Moveset.WAIT(5)
    Moveset.HITBOX(6, 0, 0, 0, 270, 0, 120, 1, 1, 11, 0, 0, 1, 20, 0, 90, 85, 1, 1)
    Moveset.WAIT(5)
    Moveset.END_HITBOXES()
    Moveset.AFTER(40)
    dw 0xA0300000, 0xAC000000                // paperclip again
    Moveset.END()
    NAIR_ATOM:
    Moveset.AFTER(2)
    dw 0xA0300001, 0xAC000006      // the atom
    Moveset.AFTER(3)
    dw 0x58000032                          // landing lag 50% (Mario's)
    Moveset.HITBOX(6, 0, 0, 0, 86, 0, 150, 1, 1, 10, 0, 0, 1, 10, 0, 100, 361, 1, 1)
    dw 0x4C00002A                          // swing (Mario's)
    Moveset.WAIT(8)
    Moveset.HITBOX(6, 0, 0, 0, 86, 0, 140, 1, 1, 6, 0, 0, 1, 10, 0, 90, 361, 1, 1)
    Moveset.WAIT(26)
    dw 0x58000000                          // landing lag 0% (Mario's)
    Moveset.END_HITBOXES()
    Moveset.AFTER(42)
    dw 0xA0300000, 0xAC000000                // paperclip again
    Moveset.END()
    FAIR_CHECK:
    Moveset.AFTER(3)
    dw 0xA0300005, 0xAC000004      // the checkmark
    Moveset.AFTER(11)
    dw 0x58000001                          // landing lag 1% (Mario's)
    Moveset.SFX(0x43)
    Moveset.HITBOX(6, 0, 0, 0, 250, 125, 105, 1, 1, 12, 0, 0, 1, 20, 0, 100, 45, 1, 2)
    Moveset.HITBOX(6, 1, 0, 0, 100, 60, 90, 1, 1, 9, 0, 0, 1, 20, 0, 90, 45, 1, 1)
    Moveset.WAIT(4)
    Moveset.HITBOX(6, 0, 0, 0, 250, 125, 95, 1, 1, 8, 0, 0, 1, 10, 0, 90, 45, 1, 1)
    Moveset.HITBOX(6, 1, 0, 0, 100, 60, 85, 1, 1, 6, 0, 0, 1, 10, 0, 90, 45, 1, 1)
    Moveset.WAIT(8)
    dw 0x58000000                          // landing lag 0% (Mario's)
    Moveset.END_HITBOXES()
    Moveset.AFTER(28)
    dw 0xA0300000, 0xAC000000                // paperclip again
    Moveset.END()
    BAIR_WIRE:
    Moveset.AFTER(3)
    dw 0xA0300009, 0xAC000004      // unbent wire
    Moveset.AFTER(10)
    dw 0x58000001                          // landing lag 1% (Mario's)
    Moveset.HITBOX(6, 0, 0, 0, -128, 290, 90, 1, 1, 13, 0, 0, 1, 15, 0, 100, 361, 1, 2)
    Moveset.HITBOX(6, 1, 0, 0, -128, 130, 80, 1, 1, 10, 0, 0, 1, 15, 0, 95, 361, 1, 1)
    dw 0x4C00002A                          // swing (Mario's)
    Moveset.WAIT(4)
    Moveset.HITBOX(6, 0, 0, 0, -128, 290, 80, 1, 1, 8, 0, 0, 1, 10, 0, 90, 361, 1, 1)
    Moveset.HITBOX(6, 1, 0, 0, -128, 130, 75, 1, 1, 6, 0, 0, 1, 10, 0, 90, 361, 1, 1)
    Moveset.WAIT(6)
    dw 0x58000000                          // landing lag 0% (Mario's)
    Moveset.END_HITBOXES()
    Moveset.AFTER(28)
    dw 0xA0300000, 0xAC000000                // paperclip again
    Moveset.END()
    UAIR_SCOPE:
    Moveset.AFTER(2)
    dw 0xA030000B, 0xAC000004      // the telescope, pointed up
    Moveset.AFTER(4)
    dw 0x58000014                          // landing lag 20% (Mario's)
    dw 0x4C00002A
    Moveset.HITBOX(6, 0, 0, 0, 70, 250, 95, 1, 1, 11, 0, 0, 1, 20, 0, 100, 85, 1, 2)
    Moveset.HITBOX(6, 1, 0, 0, 70, 120, 80, 1, 1, 8, 0, 0, 1, 20, 0, 90, 85, 1, 1)
    Moveset.WAIT(3)
    Moveset.HITBOX(6, 0, 0, 0, 70, 250, 85, 1, 1, 7, 0, 0, 1, 10, 0, 90, 85, 1, 1)
    Moveset.WAIT(7)
    dw 0x58000000                          // landing lag 0% (Mario's)
    Moveset.END_HITBOXES()
    Moveset.AFTER(26)
    dw 0xA0300000, 0xAC000000                // paperclip again
    Moveset.END()
    THROWF_ENVELOPE:
    Moveset.CONCURRENT_STREAM(throwf_sent)
    dw 0xA030000C, 0xAC000004      // the envelope
    Moveset.GO_TO_FILE(0xC68)
    throwf_sent:
    Moveset.AFTER(18)
    Moveset.SFX(0x9E)                 // sent: ding
    Moveset.END()
    THROWB_TORNADO:
    dw 0xA0300004, 0xAC000006      // the whirl
    Moveset.GO_TO_FILE(0xCFC)
    ENTRY_HELLO:
    dw 0xA0300000, 0xAC000000
    Moveset.AFTER(2)
    dw 0x5C000001
    Moveset.AFTER(8)
    Moveset.SFX(0x9E)                 // pop
    Moveset.AFTER(34)
    dw 0xA0300002, 0xAC000005      // GetAttention: eyes zoom up
    Moveset.AFTER(84)
    dw 0xA0300000, 0xAC000000
    Moveset.AFTER(100)
    dw 0xAC000004
    Moveset.AFTER(112)
    dw 0xAC000000
    Moveset.END()
    // Appear1 (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.MARIO.Appear1, File.CLIPPY_ANIM_APPEAR1, ENTRY_HELLO, 0x40000000)
    // Appear2 (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.MARIO.Appear2, File.CLIPPY_ANIM_APPEAR2, ENTRY_HELLO, 0x40000000)
    // AttackAirB (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.AttackAirB, File.CLIPPY_ANIM_ATTACKAIRB, BAIR_WIRE, 0x00000000)
    // AttackAirD (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.AttackAirD, File.CLIPPY_ANIM_ATTACKAIRD, DAIR_SHOVEL, 0x80000000)
    // AttackAirF (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.AttackAirF, File.CLIPPY_ANIM_ATTACKAIRF, FAIR_CHECK, 0x00000000)
    // AttackAirN (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.AttackAirN, File.CLIPPY_ANIM_ATTACKAIRN, NAIR_ATOM, 0x00000000)
    // AttackAirU (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.AttackAirU, File.CLIPPY_ANIM_ATTACKAIRU, UAIR_SCOPE, 0x00000000)
    // Dash (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.Dash, File.CLIPPY_ANIM_DASH, -1, 0x00000000)
    // DashAttack (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.DashAttack, File.CLIPPY_ANIM_DASHATTACK, DASH_BIKE, 0x40000000)
    // DSmash (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.DSmash, File.CLIPPY_ANIM_DSMASH, DSMASH_BIKE, 0x00000000)
    // DTilt (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.DTilt, File.CLIPPY_ANIM_DTILT, DTILT_WIRE, 0x40000000)
    // FallSpecial (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.FallSpecial, File.CLIPPY_ANIM_FALLSPECIAL, NOTE_FLOAT, 0x00000000)
    // Fireball (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.MARIO.Fireball, File.CLIPPY_ANIM_FIREBALL, NSPECIAL_GROUND, 0x00000000)
    // FireballAir (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.MARIO.FireballAir, File.CLIPPY_ANIM_FIREBALLAIR, NSPECIAL_AIR, 0x00000000)
    // FSmash (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.FSmash, File.CLIPPY_ANIM_FSMASH, FSMASH_FSMASH, 0x00000000)
    // FSmashHigh (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.FSmashHigh, File.CLIPPY_ANIM_FSMASHHIGH, FSMASH_FSMASHHIGH, 0x00000000)
    // FSmashLow (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.FSmashLow, File.CLIPPY_ANIM_FSMASHLOW, FSMASH_FSMASHLOW, 0x00000000)
    // FSmashMidHigh (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.FSmashMidHigh, File.CLIPPY_ANIM_FSMASHMIDHIGH, FSMASH_FSMASHMIDHIGH, 0x00000000)
    // FSmashMidLow (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.FSmashMidLow, File.CLIPPY_ANIM_FSMASHMIDLOW, FSMASH_FSMASHMIDLOW, 0x00000000)
    // FTilt (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.FTilt, File.CLIPPY_ANIM_FTILT, FTILT_SCOPE, 0x00000000)
    // FTiltHigh (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.FTiltHigh, File.CLIPPY_ANIM_FTILTHIGH, FTILT_SCOPE, 0x00000000)
    // FTiltLow (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.FTiltLow, File.CLIPPY_ANIM_FTILTLOW, FTILT_SCOPE, 0x00000000)
    // Grab (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.Grab, File.CLIPPY_ANIM_GRAB, -1, 0x10000000)
    // Jab1 (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.Jab1, File.CLIPPY_ANIM_JAB1, JAB1_KNOCK, 0x00000000)
    // Jab2 (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.Jab2, File.CLIPPY_ANIM_JAB2, JAB2_KNOCK, 0x00000000)
    // Jab3 (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.MARIO.Jab3, File.CLIPPY_ANIM_JAB3, JAB3_EYES, 0x00000000)
    // MarioTornado (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.MARIO.MarioTornado, File.CLIPPY_ANIM_MARIOTORNADO, TORNADO_GROUND, 0x00000000)
    // MarioTornadoAir (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.MARIO.MarioTornadoAir, File.CLIPPY_ANIM_MARIOTORNADOAIR, TORNADO_AIR, 0x00000000)
    // Menu 1 (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_menu_action_parameters(CLIPPY, 1, File.CLIPPY_ANIM_MENU1, win_atom, 0x00000000)
    // Menu 12 (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_menu_action_parameters(CLIPPY, 12, File.CLIPPY_ANIM_MENU12, menu_look, 0x00000000)
    // Menu 13 (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_menu_action_parameters(CLIPPY, 13, File.CLIPPY_ANIM_MENU13, menu_look, 0x00000000)
    // Menu 14 (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_menu_action_parameters(CLIPPY, 14, File.CLIPPY_ANIM_MENU14, menu_look, 0x00000000)
    // Menu 2 (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_menu_action_parameters(CLIPPY, 2, File.CLIPPY_ANIM_MENU2, win_atom, 0x00000000)
    // Menu 3 (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_menu_action_parameters(CLIPPY, 3, File.CLIPPY_ANIM_MENU3, win_atom, 0x00000000)
    // Menu 4 (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_menu_action_parameters(CLIPPY, 4, File.CLIPPY_ANIM_MENU4, css_attention, 0x00000000)
    // Menu 5 (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_menu_action_parameters(CLIPPY, 5, File.CLIPPY_ANIM_MENU5, menu_look, 0x00000000)
    // ReviveWait | Entry | Action_006 | Idle | EggLay | Menu 0 (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.ReviveWait, File.CLIPPY_ANIM_REVIVEWAIT, -1, 0x00000000)
    Character.edit_action_parameters(CLIPPY, Action.Entry, File.CLIPPY_ANIM_REVIVEWAIT, -1, 0x00000000)
    Character.edit_action_parameters(CLIPPY, 0x006, File.CLIPPY_ANIM_REVIVEWAIT, -1, 0x00000000)
    Character.edit_action_parameters(CLIPPY, Action.Idle, File.CLIPPY_ANIM_REVIVEWAIT, -1, 0x00000000)
    Character.edit_action_parameters(CLIPPY, Action.EggLay, File.CLIPPY_ANIM_REVIVEWAIT, -1, 0x00000000)
    Character.edit_menu_action_parameters(CLIPPY, 0, File.CLIPPY_ANIM_MENU5, menu_look, 0x00000000)
    // Run | Menu 6 (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.Run, File.CLIPPY_ANIM_RUN, -1, 0x00000000)
    Character.edit_menu_action_parameters(CLIPPY, 6, File.CLIPPY_ANIM_RUN, -1, 0x00000000)
    // RunBrake (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.RunBrake, File.CLIPPY_ANIM_RUNBRAKE, -1, 0x00000000)
    // SuperJumpPunch | SuperJumpPunchAir (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.MARIO.SuperJumpPunch, File.CLIPPY_ANIM_SUPERJUMPPUNCH, UPB_ROPE, 0x40000000)
    Character.edit_action_parameters(CLIPPY, Action.MARIO.SuperJumpPunchAir, File.CLIPPY_ANIM_SUPERJUMPPUNCH, UPB_ROPE, 0x40000000)
    // Taunt (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.Taunt, File.CLIPPY_ANIM_TAUNT, taunt_phones, 0x00000000)
    // ThrowB (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.ThrowB, File.CLIPPY_ANIM_THROWB, THROWB_TORNADO, 0x10000000)
    // ThrowF (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.ThrowF, File.CLIPPY_ANIM_THROWF, THROWF_ENVELOPE, 0x10000000)
    // USmash (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.USmash, File.CLIPPY_ANIM_USMASH, USMASH_SPRING, 0x00000000)
    // UTilt (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.UTilt, File.CLIPPY_ANIM_UTILT, UTILT_WIRE, 0x40000000)
    // Walk1 (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.Walk1, File.CLIPPY_ANIM_WALK1, -1, 0x00000000)
    // Walk2 (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.Walk2, File.CLIPPY_ANIM_WALK2, -1, 0x00000000)
    // Walk3 (MARIO) (edited in Blender: ssb64_model import)
    Character.edit_action_parameters(CLIPPY, Action.Walk3, File.CLIPPY_ANIM_WALK3, -1, 0x00000000)

    // ---- Neutral-B paper airplane: Mario's fireball code with its own struct (decomp
    // wpmariofireball.c): launched at speed 75 (Mario's fireball: 50), 0.5 deg up on the ground,
    // level in the air; gravity 0.02, so it barely sinks; lifetime 300 frames (it leaves the stage
    // long before); destroyed when it lands (speed under 30 after the 0.2 rebound); no spin.
    // NB the "max speed" field caps the whole speed (wpMainApplyGravityClampTVel: |velocity|), not
    // just the fall: it must be at least the launch speed (the 0.6 .. 7 of earlier versions held
    // the airplane nearly still).
    constant FIREBALL_BASE(Fireball.FIREBALL_BASE)     // the macros name it unqualified
    global evaluate patch_num(900)                     // add_to_character's patch counter
    Fireball.struct(struct_airplane, 0, 300, 80.0, 30.0, 0.02, 0.2, 0, 0.00872665, 0.0, 75.0, Character.CLIPPY_file_6_ptr, 0)
    Fireball.add_to_character(Character.id.CLIPPY, struct_airplane)

    // Its hits make only the fan's sound (its WPAttributes sfx): skip the fireball's explosion
    // sound that Remix's Fireball.hit_effect_ plays (that hook is at 0x801686CC; v1 = the weapon).
    scope airplane_hit_fgm_: {
        OS.patch_start(0xE310C, 0x801686CC)
        j       airplane_hit_fgm_
        nop
        OS.patch_end()

        lw      t0, 0x0008(v1)                 // t0 = owner's GObj
        beqz    t0, _remix
        nop
        lw      t0, 0x0084(t0)                 // t0 = owner's player struct
        lbu     t1, 0x000B(t0)                 // t1 = owner's character
        lli     at, Character.id.KIRBY
        beq     t1, at, _kirby
        lli     at, Character.id.JKIRBY
        bne     t1, at, _check
        nop
        _kirby:
        lw      t1, 0x0ADC(t0)                 // Kirby: his copied power's character
        _check:
        lli     at, Character.id.CLIPPY
        bne     t1, at, _remix
        nop
        j       0x801686D4                     // a paper airplane (Clippy's or Kirby's copy): past the explosion sound
        nop
        _remix:
        j       Fireball.hit_effect_           // everyone else: Remix's handling
        nop
    }

    // ---- Entry: no pipe. Skip Mario's entry effect the way Remix's Polygon fighters do (their
    // entry_script entry: 0x8013DD68, past ftCommonAppearSetStatus's per-character effects); his
    // Appear1 / Appear2 actions pop him in, then GetAttention (ENTRY_HELLO). On the way it sets up the
    // dialog boxes for the match (dialog_entry_).
    Character.table_patch_start(entry_script, Character.id.CLIPPY, 0x4)
    dw      dialog_entry_
    OS.patch_end()

    // ---- Team battles: his red / blue / green wire costumes (build_clippy.py WIRE_COLORS:
    // 0 silver, 1 orange-gold, 2 blue, 3 red, 4 green); C-button picks 0-3.
    Character.set_default_costumes(Character.id.CLIPPY, 0, 1, 2, 3, 3, 2, 4)


    // ---- Office Assistant dialog bubble. A tooltip-yellow square bubble standing behind him in his
    // paper's plane (model part 1 on joint 7 = build_clippy.py joint_03, a child of the clip's joint,
    // so it moves with his body and every player is drawn over it; part 0, the default, is an
    // invisible speck, so menus never show it). Shown for DIALOG_FRAMES when a Clippy starts one of
    // the actions in dialog_table (each Clippy's action is watched every frame: player struct +0x24);
    // tips wait DIALOG_COOLDOWN after the last bubble, urgent ones (greeting, KO, respawn) don't.
    // The message is written into the bubble's 64x64 CI4 texture at run time (dialog_write_, font and
    // pre-wrapped messages from scripts/dialog_text.py). The per-frame routine is a Render routine
    // object in its own GObj link (0x1D), made once per match when the first Clippy enters.
    constant DIALOG_GROUP(0x1D)
    constant DIALOG_FRAMES(180)
    constant DIALOG_COOLDOWN(240)
    constant URGENT(1)
    constant BUBBLE_JOINT(7)                   // game joint (joints[7]: player struct +0x904)
    constant BUBBLE_STATUS(0x0982)             // its model part status: base, current (+0x983)

    dialog_owner:; dw 0                        // player struct of the Clippy it's talking for
    dialog_timer:; dw 0
    dialog_cooldown:; dw 0
    dialog_last_action:; dw -1, -1, -1, -1

    // in ftCommonAppearSetStatus (s0 = player struct, s1 = fighter GObj, its frame on sp): set up,
    // then where the Polygon fighters' entry goes
    scope dialog_entry_: {
        OS.save_registers()
        li      t0, Render.GROUP_TABLE + (DIALOG_GROUP * 4)
        lw      t0, 0x0000(t0)                 // anything in the link: set up already this match
        bnez    t0, _done
        nop
        jal     dialog_setup_
        nop
        _done:
        OS.restore_registers()
        lw      t0, 0x0B1C(s0)                 // the entry's facing (status vars: entry.lr)
        sw      t0, 0x0044(s0)                 // keep it: the entry clears it (lr 0 = turned to the
                                               // screen, which shows his edge / back and the bubble's)
        j       0x8013DD68
        nop
    }

    scope dialog_setup_: {
        addiu   sp, sp, -0x0020
        sw      ra, 0x0014(sp)
        li      t0, dialog_owner
        sw      r0, 0x0000(t0)                 // no owner, timer, cooldown
        sw      r0, 0x0004(t0)
        sw      r0, 0x0008(t0)
        addiu   t1, r0, -1
        sw      t1, 0x000C(t0)                 // last actions: none seen
        sw      t1, 0x0010(t0)
        sw      t1, 0x0014(t0)
        sw      t1, 0x0018(t0)
        li      t0, kirby_airplane_out
        sw      r0, 0x0000(t0)                 // no Kirby's paper airplane out (all ports)
        Render.register_routine(dialog_run_, DIALOG_GROUP, 0x8000)
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0020
    }

    // Shows (a1 = 1) or hides (a1 = 0) the bubble on a Clippy. The base is set too, so the game's
    // reset of model parts on action changes (ftParamResetModelPartAll) keeps it.
    // a0 = player struct
    scope dialog_show_: {
        addiu   sp, sp, -0x0020
        sw      ra, 0x0014(sp)
        sb      a1, BUBBLE_STATUS(a0)          // base
        or      a2, a1, r0
        lw      a0, 0x0004(a0)                 // fighter GObj
        jal     0x800E8C70                     // ftParamSetModelPartID(gobj, joint, part)
        lli     a1, BUBBLE_JOINT
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0020
    }

    // Writes a message into the bubble's texture (shown on this Clippy, so joints[7]'s display
    // list is the bubble's: its CI texture is the first SETTIMG of format CI). Rows are stored
    // bottom up; background = the first texel's colour index, ink = the last texel's (the sentinel,
    // never overwritten). Written through KSEG1 (uncached) so the RDP sees it: the CPU never caches
    // this memory.
    // a0 = player struct, a1 = message (dialog_text.py format)
    scope dialog_write_: {
        lw      t0, 0x0904(a0)                 // joints[7]
        beqz    t0, _end
        nop
        lw      t1, 0x0050(t0)                 // its display list
        beqz    t1, _end
        lli     t9, 200                        // commands to look through
        _scan:
        lw      t2, 0x0000(t1)
        srl     t3, t2, 24
        lli     at, 0xDF                       // end of the list: not found
        beq     t3, at, _end
        lli     at, 0xFD                       // (delay)
        bne     t3, at, _scan_next
        srl     t3, t2, 21                     // (delay)
        andi    t3, t3, 0x0007                 // format
        lli     at, 2                          // CI
        beq     t3, at, _found
        nop
        _scan_next:
        addiu   t9, t9, -1
        bnez    t9, _scan
        addiu   t1, t1, 0x0008
        b       _end
        nop

        _found:
        lw      t0, 0x0004(t1)                 // t0 = image
        lui     at, 0x1FFF
        ori     at, at, 0xFFFF
        and     t0, t0, at
        lui     at, 0xA000
        or      t0, t0, at                     // uncached
        lbu     t2, 0x0000(t0)
        andi    t2, t2, 0x000F                 // t2 = background index
        lbu     t3, 0x001F(t0)
        andi    t3, t3, 0x000F                 // t3 = ink index
        sll     t4, t2, 4
        or      t4, t4, t2                     // t4 = two background texels
        lli     t5, 0                          // clear (all but the sentinel byte, 31)
        _clear:
        lli     at, 31
        beq     t5, at, _clear_next
        addu    t6, t0, t5                     // (delay)
        sb      t4, 0x0000(t6)
        _clear_next:
        addiu   t5, t5, 1
        slti    at, t5, 2048
        bnez    at, _clear
        nop

        li      t9, dialog_font
        _line:
        lbu     t5, 0x0000(a1)                 // t5 = x
        lli     at, 0xFE
        beq     t5, at, _end                   // end of the message
        nop
        lbu     t6, 0x0001(a1)                 // t6 = y (top row)
        addiu   a1, a1, 2
        _char:
        lbu     t7, 0x0000(a1)
        addiu   a1, a1, 1
        lli     at, 0xFF
        beq     t7, at, _line                  // end of the line
        sll     t7, t7, 1                      // (delay)
        addu    t7, t9, t7
        lhu     t7, 0x0000(t7)                 // t7 = glyph: 15 bits, rows top down, 3 wide
        lli     t8, 14                         // bit number
        lli     a2, 0                          // row
        _row:
        lli     a3, 0                          // column
        _col:
        srlv    v0, t7, t8
        andi    v0, v0, 1
        beqz    v0, _col_next
        nop
        // plot (x + col, y + row)
        addu    v0, t5, a3                     // px
        addu    v1, t6, a2                     // py
        lli     at, 63
        subu    v1, at, v1                     // memory row (stored bottom up)
        sll     v1, v1, 5                      // * 32 bytes
        addu    v1, v1, t0
        srl     at, v0, 1
        addu    v1, v1, at                     // byte
        lbu     at, 0x0000(v1)
        andi    v0, v0, 1
        bnez    v0, _odd
        nop
        andi    at, at, 0x000F                 // even px: high nibble
        sll     v0, t3, 4
        or      at, at, v0
        b       _plotted
        sb      at, 0x0000(v1)
        _odd:
        andi    at, at, 0x00F0                 // odd px: low nibble
        or      at, at, t3
        sb      at, 0x0000(v1)
        _plotted:
        _col_next:
        addiu   t8, t8, -1
        addiu   a3, a3, 1
        slti    at, a3, 3
        bnez    at, _col
        nop
        addiu   a2, a2, 1
        slti    at, a2, 5
        bnez    at, _row
        nop
        b       _char
        addiu   t5, t5, 4                      // (delay) next character
        _end:
        jr      ra
        nop
    }

    // every frame (a Render routine object)
    scope dialog_run_: {
        OS.save_registers()
        li      s0, dialog_timer
        lw      t0, 0x0004(s0)                 // cooldown
        beqz    t0, _timer
        addiu   t0, t0, -1
        sw      t0, 0x0004(s0)
        _timer:
        lw      t0, 0x0000(s0)                 // timer: bubble showing while > 0
        beqz    t0, _scan
        addiu   t0, t0, -1
        bnez    t0, _scan
        sw      t0, 0x0000(s0)                 // (delay) store it
        lw      a0, -0x0004(s0)                // just ran out: hide it
        beqz    a0, _scan
        nop
        jal     dialog_show_
        lli     a1, 0

        _scan:
        li      s1, 0x800466FC                 // fighter GObjs
        lw      s1, 0x0000(s1)
        _fighter:
        beqz    s1, _end
        nop
        lw      s2, 0x0084(s1)                 // s2 = player struct
        lw      t0, 0x0008(s2)                 // character
        lli     at, Character.id.CLIPPY
        bne     t0, at, _next
        lbu     t1, 0x000D(s2)                 // (delay) port
        andi    t1, t1, 0x0003
        sll     t1, t1, 2
        addu    t1, s0, t1                     // t1 = his last-action slot - 8
        lw      t2, 0x0024(s2)                 // t2 = action now
        lw      t3, 0x0008(t1)                 // t3 = last action seen
        beq     t2, t3, _next
        sw      t2, 0x0008(t1)                 // (delay) remember it
        li      t4, dialog_table
        _find:
        lw      t5, 0x0000(t4)
        addiu   at, r0, -1
        beq     t5, at, _next                  // end of the table: nothing to say
        nop
        beq     t5, t2, _found
        nop
        b       _find
        addiu   t4, t4, 0x0010
        _found:
        lw      t5, 0x0004(t4)                 // urgent?
        bnez    t5, _show
        lw      t5, 0x0000(s0)                 // (delay) a tip: not over another bubble,
        bnez    t5, _next
        lw      t5, 0x0004(s0)                 // (delay) nor during the cooldown
        bnez    t5, _next
        nop
        _show:
        or      s3, t4, r0                     // s3 = the table entry
        lw      a0, -0x0004(s0)                // another Clippy's bubble showing: hide it
        beqz    a0, _new
        nop
        beq     a0, s2, _new
        nop
        lw      t5, 0x0000(s0)
        beqz    t5, _new
        nop
        jal     dialog_show_
        lli     a1, 0
        _new:
        sw      s2, -0x0004(s0)                // it talks for this Clippy
        or      a0, s2, r0
        jal     dialog_show_
        lli     a1, 1
        or      a0, s2, r0
        jal     dialog_write_
        lw      a1, 0x0008(s3)                 // (delay) the message
        lli     t5, DIALOG_FRAMES
        sw      t5, 0x0000(s0)
        lli     t5, DIALOG_FRAMES + DIALOG_COOLDOWN
        sw      t5, 0x0004(s0)
        _next:
        b       _fighter
        lw      s1, 0x0004(s1)                 // (delay) next fighter
        _end:
        OS.restore_registers()
        jr      ra
        nop
    }

    // action, urgent, message, (unused)
    dialog_table:
    dw Action.MARIO.Appear1, URGENT, msg_hi, 0
    dw Action.MARIO.Appear2, URGENT, msg_hi, 0
    dw Action.DeadD, URGENT, msg_ko, 0
    dw Action.DeadS, URGENT, msg_ko, 0
    dw Action.DeadU, URGENT, msg_ko, 0
    dw Action.ScreenKO, URGENT, msg_screen, 0
    dw Action.Revive1, URGENT, msg_back, 0
    dw Action.MARIO.Fireball, 0, msg_letter, 0
    dw Action.MARIO.FireballAir, 0, msg_letter, 0
    dw Action.MARIO.MarioTornado, 0, msg_mess, 0
    dw Action.MARIO.MarioTornadoAir, 0, msg_mess, 0
    dw Action.MARIO.SuperJumpPunch, 0, msg_recover, 0
    dw Action.MARIO.SuperJumpPunchAir, 0, msg_recover, 0
    dw Action.Taunt, 0, msg_tip, 0
    dw Action.ShieldBreak, URGENT, msg_shield, 0
    dw Action.Teeter, 0, msg_teeter, 0
    dw Action.CliffCatch, 0, msg_ledge, 0
    dw Action.DamageFlyTop, 0, msg_fly, 0
    dw Action.DamageFlyHigh, 0, msg_fly, 0
    dw Action.GrabWait, 0, msg_hug, 0
    dw Action.ThrowF, 0, msg_mail, 0
    dw -1

    dialog_font:
    dh 0x2BED    // 'A'
    dh 0x6BAE    // 'B'
    dh 0x3923    // 'C'
    dh 0x6B6E    // 'D'
    dh 0x79A7    // 'E'
    dh 0x79A4    // 'F'
    dh 0x396B    // 'G'
    dh 0x5BED    // 'H'
    dh 0x7497    // 'I'
    dh 0x126A    // 'J'
    dh 0x5BAD    // 'K'
    dh 0x4927    // 'L'
    dh 0x5F6D    // 'M'
    dh 0x6B6D    // 'N'
    dh 0x2B6A    // 'O'
    dh 0x6BA4    // 'P'
    dh 0x2B73    // 'Q'
    dh 0x6BAD    // 'R'
    dh 0x388E    // 'S'
    dh 0x7492    // 'T'
    dh 0x5B6F    // 'U'
    dh 0x5B6A    // 'V'
    dh 0x5B7D    // 'W'
    dh 0x5AAD    // 'X'
    dh 0x5A92    // 'Y'
    dh 0x72A7    // 'Z'
    dh 0x2B6A    // '0'
    dh 0x2C97    // '1'
    dh 0x62A7    // '2'
    dh 0x628E    // '3'
    dh 0x5BC9    // '4'
    dh 0x798E    // '5'
    dh 0x39AA    // '6'
    dh 0x7292    // '7'
    dh 0x2AAA    // '8'
    dh 0x2ACE    // '9'
    dh 0x0000    // ' '
    dh 0x0002    // '.'
    dh 0x0014    // ','
    dh 0x2482    // '!'
    dh 0x6282    // '?'
    dh 0x2400    // "'"
    dh 0x1491    // '('
    dh 0x4494    // ')'
    dh 0x05D0    // '+'
    dh 0x0410    // ':'
    dh 0x01C0    // '-'
    dh 0x12A4    // '/'
    msg_hi:  // HI! I'M CLIPPY. / IT LOOKS LIKE / YOU WANT TO / FIGHT!
    db 0x02, 0x13, 0x07, 0x08, 0x27, 0x24, 0x08, 0x29, 0x0C, 0x24, 0x02, 0x0B, 0x08, 0x0F, 0x0F, 0x18, 0x25, 0xFF, 0x06, 0x1A, 0x08, 0x13, 0x24, 0x0B, 0x0E, 0x0E, 0x0A, 0x12, 0x24, 0x0B, 0x08, 0x0A, 0x04, 0xFF, 0x0A, 0x21, 0x18, 0x0E, 0x14, 0x24, 0x16, 0x00, 0x0D, 0x13, 0x24, 0x13, 0x0E, 0xFF, 0x14, 0x28, 0x05, 0x08, 0x06, 0x07, 0x13, 0x27, 0xFF, 0xFE
    msg_ko:  // IT LOOKS LIKE / YOU LEFT THE / STAGE. UNDO? / (CTRL+Z)
    db 0x06, 0x13, 0x08, 0x13, 0x24, 0x0B, 0x0E, 0x0E, 0x0A, 0x12, 0x24, 0x0B, 0x08, 0x0A, 0x04, 0xFF, 0x08, 0x1A, 0x18, 0x0E, 0x14, 0x24, 0x0B, 0x04, 0x05, 0x13, 0x24, 0x13, 0x07, 0x04, 0xFF, 0x08, 0x21, 0x12, 0x13, 0x00, 0x06, 0x04, 0x25, 0x24, 0x14, 0x0D, 0x03, 0x0E, 0x28, 0xFF, 0x10, 0x28, 0x2A, 0x02, 0x13, 0x11, 0x0B, 0x2C, 0x19, 0x2B, 0xFF, 0xFE
    msg_screen:  // IT LOOKS LIKE / YOU HIT THE / SCREEN. TRY / CLEANING YOUR / MONITOR.
    db 0x06, 0x0F, 0x08, 0x13, 0x24, 0x0B, 0x0E, 0x0E, 0x0A, 0x12, 0x24, 0x0B, 0x08, 0x0A, 0x04, 0xFF, 0x0A, 0x16, 0x18, 0x0E, 0x14, 0x24, 0x07, 0x08, 0x13, 0x24, 0x13, 0x07, 0x04, 0xFF, 0x0A, 0x1D, 0x12, 0x02, 0x11, 0x04, 0x04, 0x0D, 0x25, 0x24, 0x13, 0x11, 0x18, 0xFF, 0x06, 0x24, 0x02, 0x0B, 0x04, 0x00, 0x0D, 0x08, 0x0D, 0x06, 0x24, 0x18, 0x0E, 0x14, 0x11, 0xFF, 0x10, 0x2B, 0x0C, 0x0E, 0x0D, 0x08, 0x13, 0x0E, 0x11, 0x25, 0xFF, 0xFE
    msg_back:  // WELCOME BACK! / DID YOU / REMEMBER TO / SAVE?
    db 0x06, 0x13, 0x16, 0x04, 0x0B, 0x02, 0x0E, 0x0C, 0x04, 0x24, 0x01, 0x00, 0x02, 0x0A, 0x27, 0xFF, 0x12, 0x1A, 0x03, 0x08, 0x03, 0x24, 0x18, 0x0E, 0x14, 0xFF, 0x0A, 0x21, 0x11, 0x04, 0x0C, 0x04, 0x0C, 0x01, 0x04, 0x11, 0x24, 0x13, 0x0E, 0xFF, 0x16, 0x28, 0x12, 0x00, 0x15, 0x04, 0x28, 0xFF, 0xFE
    msg_letter:  // IT LOOKS LIKE / YOU'RE WRITING / A LETTER. WOULD / YOU LIKE HELP?
    db 0x06, 0x13, 0x08, 0x13, 0x24, 0x0B, 0x0E, 0x0E, 0x0A, 0x12, 0x24, 0x0B, 0x08, 0x0A, 0x04, 0xFF, 0x04, 0x1A, 0x18, 0x0E, 0x14, 0x29, 0x11, 0x04, 0x24, 0x16, 0x11, 0x08, 0x13, 0x08, 0x0D, 0x06, 0xFF, 0x02, 0x21, 0x00, 0x24, 0x0B, 0x04, 0x13, 0x13, 0x04, 0x11, 0x25, 0x24, 0x16, 0x0E, 0x14, 0x0B, 0x03, 0xFF, 0x04, 0x28, 0x18, 0x0E, 0x14, 0x24, 0x0B, 0x08, 0x0A, 0x04, 0x24, 0x07, 0x04, 0x0B, 0x0F, 0x28, 0xFF, 0xFE
    msg_mess:  // IT LOOKS LIKE / YOU'RE MAKING A / MESS. WANT ME / TO TIDY UP?
    db 0x06, 0x13, 0x08, 0x13, 0x24, 0x0B, 0x0E, 0x0E, 0x0A, 0x12, 0x24, 0x0B, 0x08, 0x0A, 0x04, 0xFF, 0x02, 0x1A, 0x18, 0x0E, 0x14, 0x29, 0x11, 0x04, 0x24, 0x0C, 0x00, 0x0A, 0x08, 0x0D, 0x06, 0x24, 0x00, 0xFF, 0x06, 0x21, 0x0C, 0x04, 0x12, 0x12, 0x25, 0x24, 0x16, 0x00, 0x0D, 0x13, 0x24, 0x0C, 0x04, 0xFF, 0x0A, 0x28, 0x13, 0x0E, 0x24, 0x13, 0x08, 0x03, 0x18, 0x24, 0x14, 0x0F, 0x28, 0xFF, 0xFE
    msg_recover:  // IT LOOKS LIKE / YOU'RE TRYING / TO RECOVER. / NEED A HAND?
    db 0x06, 0x13, 0x08, 0x13, 0x24, 0x0B, 0x0E, 0x0E, 0x0A, 0x12, 0x24, 0x0B, 0x08, 0x0A, 0x04, 0xFF, 0x06, 0x1A, 0x18, 0x0E, 0x14, 0x29, 0x11, 0x04, 0x24, 0x13, 0x11, 0x18, 0x08, 0x0D, 0x06, 0xFF, 0x0A, 0x21, 0x13, 0x0E, 0x24, 0x11, 0x04, 0x02, 0x0E, 0x15, 0x04, 0x11, 0x25, 0xFF, 0x08, 0x28, 0x0D, 0x04, 0x04, 0x03, 0x24, 0x00, 0x24, 0x07, 0x00, 0x0D, 0x03, 0x28, 0xFF, 0xFE
    msg_tip:  // TIP OF THE DAY: / CLICKING ME / DOES NOTHING.
    db 0x02, 0x16, 0x13, 0x08, 0x0F, 0x24, 0x0E, 0x05, 0x24, 0x13, 0x07, 0x04, 0x24, 0x03, 0x00, 0x18, 0x2D, 0xFF, 0x0A, 0x1D, 0x02, 0x0B, 0x08, 0x02, 0x0A, 0x08, 0x0D, 0x06, 0x24, 0x0C, 0x04, 0xFF, 0x06, 0x24, 0x03, 0x0E, 0x04, 0x12, 0x24, 0x0D, 0x0E, 0x13, 0x07, 0x08, 0x0D, 0x06, 0x25, 0xFF, 0xFE
    msg_shield:  // YOUR SHIELD IS / NOT RESPONDING. / WAIT FOR IT?
    db 0x04, 0x16, 0x18, 0x0E, 0x14, 0x11, 0x24, 0x12, 0x07, 0x08, 0x04, 0x0B, 0x03, 0x24, 0x08, 0x12, 0xFF, 0x02, 0x1D, 0x0D, 0x0E, 0x13, 0x24, 0x11, 0x04, 0x12, 0x0F, 0x0E, 0x0D, 0x03, 0x08, 0x0D, 0x06, 0x25, 0xFF, 0x08, 0x24, 0x16, 0x00, 0x08, 0x13, 0x24, 0x05, 0x0E, 0x11, 0x24, 0x08, 0x13, 0x28, 0xFF, 0xFE
    msg_teeter:  // IT LOOKS LIKE / YOU'RE ABOUT TO / FALL. WOULD YOU / LIKE HELP?
    db 0x06, 0x13, 0x08, 0x13, 0x24, 0x0B, 0x0E, 0x0E, 0x0A, 0x12, 0x24, 0x0B, 0x08, 0x0A, 0x04, 0xFF, 0x02, 0x1A, 0x18, 0x0E, 0x14, 0x29, 0x11, 0x04, 0x24, 0x00, 0x01, 0x0E, 0x14, 0x13, 0x24, 0x13, 0x0E, 0xFF, 0x02, 0x21, 0x05, 0x00, 0x0B, 0x0B, 0x25, 0x24, 0x16, 0x0E, 0x14, 0x0B, 0x03, 0x24, 0x18, 0x0E, 0x14, 0xFF, 0x0C, 0x28, 0x0B, 0x08, 0x0A, 0x04, 0x24, 0x07, 0x04, 0x0B, 0x0F, 0x28, 0xFF, 0xFE
    msg_ledge:  // IT LOOKS LIKE / YOU'RE HANGING / ON. WOULD YOU / LIKE HELP?
    db 0x06, 0x13, 0x08, 0x13, 0x24, 0x0B, 0x0E, 0x0E, 0x0A, 0x12, 0x24, 0x0B, 0x08, 0x0A, 0x04, 0xFF, 0x04, 0x1A, 0x18, 0x0E, 0x14, 0x29, 0x11, 0x04, 0x24, 0x07, 0x00, 0x0D, 0x06, 0x08, 0x0D, 0x06, 0xFF, 0x06, 0x21, 0x0E, 0x0D, 0x25, 0x24, 0x16, 0x0E, 0x14, 0x0B, 0x03, 0x24, 0x18, 0x0E, 0x14, 0xFF, 0x0C, 0x28, 0x0B, 0x08, 0x0A, 0x04, 0x24, 0x07, 0x04, 0x0B, 0x0F, 0x28, 0xFF, 0xFE
    msg_fly:  // IT LOOKS LIKE / YOU'RE FLYING. / TURN ON / AUTOCORRECT?
    db 0x06, 0x13, 0x08, 0x13, 0x24, 0x0B, 0x0E, 0x0E, 0x0A, 0x12, 0x24, 0x0B, 0x08, 0x0A, 0x04, 0xFF, 0x04, 0x1A, 0x18, 0x0E, 0x14, 0x29, 0x11, 0x04, 0x24, 0x05, 0x0B, 0x18, 0x08, 0x0D, 0x06, 0x25, 0xFF, 0x12, 0x21, 0x13, 0x14, 0x11, 0x0D, 0x24, 0x0E, 0x0D, 0xFF, 0x08, 0x28, 0x00, 0x14, 0x13, 0x0E, 0x02, 0x0E, 0x11, 0x11, 0x04, 0x02, 0x13, 0x28, 0xFF, 0xFE
    msg_hug:  // IT LOOKS LIKE / YOU'RE GIVING / SOMEONE A HUG. / NEED HELP?
    db 0x06, 0x13, 0x08, 0x13, 0x24, 0x0B, 0x0E, 0x0E, 0x0A, 0x12, 0x24, 0x0B, 0x08, 0x0A, 0x04, 0xFF, 0x06, 0x1A, 0x18, 0x0E, 0x14, 0x29, 0x11, 0x04, 0x24, 0x06, 0x08, 0x15, 0x08, 0x0D, 0x06, 0xFF, 0x04, 0x21, 0x12, 0x0E, 0x0C, 0x04, 0x0E, 0x0D, 0x04, 0x24, 0x00, 0x24, 0x07, 0x14, 0x06, 0x25, 0xFF, 0x0C, 0x28, 0x0D, 0x04, 0x04, 0x03, 0x24, 0x07, 0x04, 0x0B, 0x0F, 0x28, 0xFF, 0xFE
    msg_mail:  // YOUR MESSAGE / HAS BEEN SENT. / RETURN RECEIPT / REQUESTED.
    db 0x08, 0x13, 0x18, 0x0E, 0x14, 0x11, 0x24, 0x0C, 0x04, 0x12, 0x12, 0x00, 0x06, 0x04, 0xFF, 0x04, 0x1A, 0x07, 0x00, 0x12, 0x24, 0x01, 0x04, 0x04, 0x0D, 0x24, 0x12, 0x04, 0x0D, 0x13, 0x25, 0xFF, 0x04, 0x21, 0x11, 0x04, 0x13, 0x14, 0x11, 0x0D, 0x24, 0x11, 0x04, 0x02, 0x04, 0x08, 0x0F, 0x13, 0xFF, 0x0C, 0x28, 0x11, 0x04, 0x10, 0x14, 0x04, 0x12, 0x13, 0x04, 0x03, 0x25, 0xFF, 0xFE
    OS.align(4)

    // ---- The notepad sheet becomes the paper airplane. While his airplane is out he's drawn without
    // the sheet: joint 2 shows model part 13 (the bare clip) wherever it would show the clip (part 0).
    // The "airplane out" flag is texture part 1's base and current image (player struct +0x9C0 /
    // +0x9C1: zeroed when the fighter is made; Clippy has no texture part 1 and the two are kept
    // equal, so the game never acts on them). Set when his airplane is made, cleared when it's
    // destroyed (any way: hit, landing, timeout, blast zone, reflected or not). No sheet, no airplane:
    // neutral-B while one is out throws nothing. The airplane keeps its thrower's GObj and a tag in
    // its weapon struct's free space (fireball vars: +0x29C struct index, +0x2A0 Remix's).
    constant AIRPLANE_OWNER(0x02A4)
    constant AIRPLANE_TAG(0x02A8)
    constant AIRPLANE_MAGIC(0x7FC1C1FF)                // a NaN: no position / pointer / count looks like it
    constant CLIP_JOINT(6)                             // joint_02 in the fighter's joint list
    constant BARE_CLIP(13)                             // build_clippy.py build_bare

    // Mario's neutral-B makes its fireball here (ftMarioSpecialNProcAccessory: a0 fighter GObj,
    // a1 position, a2 fireball struct index; the fireball table routes Clippy's to struct_airplane).
    scope airplane_spawn_: {
        OS.patch_start(0xD092C, 0x80155EEC)
        jal     airplane_spawn_                // was jal 0x801687A0 (wpMarioFireballMakeWeapon)
        OS.patch_end()

        li      at, struct_airplane_id
        bne     a2, at, _fireball              // not the airplane: the game's own call
        lw      t0, 0x0084(a0)                 // (delay) t0 = player struct
        lbu     t1, 0x09C0(t0)                 // t1 = 1: an airplane is out
        bnez    t1, _end                       // no sheet, no airplane
        nop
        addiu   sp, sp, -0x0020
        sw      ra, 0x0014(sp)
        jal     0x801687A0                     // wpMarioFireballMakeWeapon
        sw      a0, 0x0018(sp)
        beqz    v0, _done                      // none made (weapon limit): the sheet stays
        lw      a0, 0x0018(sp)                 // (delay) a0 = his GObj
        lw      t0, 0x0084(v0)                 // t0 = weapon struct
        sw      a0, AIRPLANE_OWNER(t0)
        li      t1, AIRPLANE_MAGIC
        sw      t1, AIRPLANE_TAG(t0)
        lw      t0, 0x0084(a0)
        lli     t1, 0x0001
        sb      t1, 0x09C0(t0)                 // airplane out
        jal     sheet_reapply_                 // the bare clip now
        sb      t1, 0x09C1(t0)
        _done:
        lw      ra, 0x0014(sp)
        addiu   sp, sp, 0x0020
        _end:
        jr      ra
        nop
        _fireball:
        j       0x801687A0
        nop
    }

    // Every weapon is destroyed through wpMainDestroyWeapon (0x8016800C, a0 = weapon GObj).
    scope airplane_destroy_: {
        OS.patch_start(0xE2A4C, 0x8016800C)
        j       airplane_destroy_
        nop
        OS.patch_end()

        lw      t0, 0x0084(a0)                 // t0 = weapon struct
        lw      t1, 0x029C(t0)                 // t1 = fireball struct index (other weapons: anything)
        li      at, struct_airplane_id
        bne     t1, at, _original
        lw      t1, AIRPLANE_TAG(t0)           // (delay)
        li      at, AIRPLANE_MAGIC
        bne     t1, at, _kirby                 // not one of his: Kirby's copy?
        nop
        sw      r0, AIRPLANE_TAG(t0)           // its memory gets reused
        addiu   sp, sp, -0x0020
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        lw      a0, AIRPLANE_OWNER(t0)         // a0 = Clippy's GObj
        lw      t0, 0x0084(a0)
        sb      r0, 0x09C0(t0)                 // the sheet is back
        sb      r0, 0x09C1(t0)
        lb      t1, 0x0981(t0)                 // joint 2's model part now
        lli     at, BARE_CLIP
        bne     t1, at, _restored              // a move's own model: the action change restores it
        lli     a1, CLIP_JOINT
        jal     sheet_set_modelpart_._original // the clip with its sheet
        or      a2, r0, r0
        _restored:
        lw      a0, 0x0018(sp)
        lw      ra, 0x0014(sp)
        addiu   sp, sp, 0x0020
        b       _original
        nop

        _kirby:                                // Kirby's copied airplane: his paper is back
        li      at, KIRBY_AIRPLANE_MAGIC
        bne     t1, at, _original
        nop
        sw      r0, AIRPLANE_TAG(t0)
        addiu   sp, sp, -0x0020
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        lw      a0, AIRPLANE_OWNER(t0)         // a0 = Kirby's GObj
        lw      t0, 0x0084(a0)
        lbu     t1, 0x000D(t0)                 // his port
        li      at, kirby_airplane_out
        addu    at, at, t1
        sb      r0, 0x0000(at)
        lb      t1, 0x0981(t0)                 // joint 6's model part now (his hat)
        lli     at, KirbyHats.CLIPPY_HAT_1
        bne     t1, at, _restored              // not the crown without paper (another power now)
        lli     a1, KIRBY_HAT_JOINT
        jal     sheet_set_modelpart_._original // the crown with its paper
        lli     a2, KirbyHats.CLIPPY_HAT
        b       _restored
        nop

        _original:
        addiu   sp, sp, -0x0020                // the two instructions the patch replaced
        j       0x80168014
        sw      ra, 0x0014(sp)
    }

    // After any model part change (moveset events: ftParamSetModelPartID; action changes:
    // ftParamResetModelPartAll), while his airplane is out: the clip (part 0) -> the bare clip.
    // joint 2's model part status: player struct +0x980 base / +0x981 current.
    scope sheet_reapply_: {                    // a0 = fighter GObj
        lw      t0, 0x0084(a0)                 // t0 = player struct
        lw      t1, 0x0008(t0)                 // t1 = character
        lli     at, Character.id.CLIPPY
        bne     t1, at, _kirby
        lbu     t1, 0x09C0(t0)                 // (delay) airplane out?
        beqz    t1, _end
        lb      t1, 0x0981(t0)                 // (delay) joint 2's model part now
        bnez    t1, _end                       // not the clip: a move's own model, or hidden
        lli     a1, CLIP_JOINT
        j       sheet_set_modelpart_._original // ftParamSetModelPartID(him, 6, 13); returns to our caller
        lli     a2, BARE_CLIP

        _kirby:                                // Kirby / J Kirby with his copied airplane out:
        lw      t1, 0x0008(t0)                 // the crown without its paper (extra hat 1)
        lli     at, Character.id.KIRBY
        beq     t1, at, _kirby_check
        lli     at, Character.id.JKIRBY
        bne     t1, at, _end
        nop
        _kirby_check:
        lbu     t1, 0x000D(t0)                 // his port
        li      at, kirby_airplane_out
        addu    at, at, t1
        lbu     t1, 0x0000(at)
        beqz    t1, _end
        lb      t1, 0x0981(t0)                 // (delay) joint 6's model part (his hat)
        lli     at, KirbyHats.CLIPPY_HAT
        bne     t1, at, _end
        lli     a1, KIRBY_HAT_JOINT
        j       sheet_set_modelpart_._original
        lli     a2, KirbyHats.CLIPPY_HAT_1
        _end:
        jr      ra
        nop
    }

    scope sheet_set_modelpart_: {
        OS.patch_start(0x64470, 0x800E8C70)    // ftParamSetModelPartID
        j       sheet_set_modelpart_
        nop
        OS.patch_end()

        addiu   sp, sp, -0x0020
        sw      ra, 0x0014(sp)
        jal     _original
        sw      a0, 0x0018(sp)
        jal     sheet_reapply_
        lw      a0, 0x0018(sp)
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0020

        _original:                             // the two instructions the patch replaced
        addiu   sp, sp, -0x0060
        j       0x800E8C78
        sw      ra, 0x0024(sp)
    }

    scope sheet_reset_modelparts_: {
        OS.patch_start(0x646CC, 0x800E8ECC)    // ftParamResetModelPartAll
        j       sheet_reset_modelparts_
        nop
        OS.patch_end()

        addiu   sp, sp, -0x0020
        sw      ra, 0x0014(sp)
        jal     _original
        sw      a0, 0x0018(sp)
        jal     sheet_reapply_
        lw      a0, 0x0018(sp)
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0020

        _original:                             // the two instructions the patch replaced
        addiu   sp, sp, -0x0048
        j       0x800E8ED4
        sw      ra, 0x0044(sp)
    }

    // ---- Up-B note float: after Clippy's rope he floats down slowly on the note. Wraps the special
    // fall physics (decomp ftCommonFallSpecialProcPhysics, 0x80143750): only for Clippy, and only
    // for the up-B's special fall (it sets "go to landing" and no fall acceleration; Remix's air
    // dodge sets the opposite: status vars +0xB20 / +0xB2C). The game's own physics run first (drift,
    // fast fall); then, unless he's fast falling (holding down), his fall is softened: gravity 0.02,
    // falling no faster than 0.45 (his normal fall: gravity 2.0, up to 38): a feather-light drift.
    scope note_float_: {
        OS.patch_start(0xBE190, 0x80143750)
        j       note_float_
        nop
        OS.patch_end()

        lw      t0, 0x0084(a0)                 // t0 = player struct
        lw      t1, 0x0008(t0)                 // t1 = character
        lli     at, Character.id.CLIPPY
        bne     t1, at, _original
        lw      t1, 0x0B20(t0)                 // (delay) t1 = is_goto_landing
        beqz    t1, _original
        lw      t1, 0x0B2C(t0)                 // (delay) t1 = is_fall_accelerate
        bnez    t1, _original
        nop

        addiu   sp, sp, -0x0020
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        lwc1    f4, 0x004C(t0)                 // y velocity before
        jal     _original                      // the game's physics
        swc1    f4, 0x001C(sp)
        lw      a0, 0x0018(sp)
        lw      t0, 0x0084(a0)
        lwc1    f6, 0x004C(t0)                 // y velocity after
        lui     at, 0xC220                     // -40: lower means fast falling
        mtc1    at, f8
        c.lt.s  f6, f8
        nop
        bc1t    _done                          // fast falling: leave it
        lwc1    f4, 0x001C(sp)                 // (delay) f4 = y velocity before
        lui     at, 0x3CA3                     // 0.02 (gravity while floating)
        ori     at, at, 0xD70A
        mtc1    at, f6
        sub.s   f4, f4, f6
        lui     at, 0xBEE6                     // -0.45 (fastest fall while floating)
        ori     at, at, 0x6666
        mtc1    at, f8
        c.lt.s  f4, f8
        nop
        bc1t    _clamp
        nop
        b       _store
        nop
        _clamp:
        mov.s   f4, f8
        _store:
        swc1    f4, 0x004C(t0)
        _done:
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0020

        _original:                             // the two instructions the patch replaced
        addiu   sp, sp, -0x0020
        j       0x80143758
        sw      ra, 0x001C(sp)
    }

    // ---- Kirby's / J Kirby's copy of the paper airplane: Kirby's Mario-copy throw, item-throw sound
    KIRBY_NSPECIAL:
    dw 0x08000010
    dw 0x54000001
    Moveset.SFX(FGM.PAPERTHROW)
    dw 0xC4000006
    dw 0x00000000
    OS.align(4)

    // While Kirby's copied airplane is out his crown has no paper (extra hat 1, build_kirby_hat.py),
    // like Clippy's sheet; no paper, no airplane. Flag by port (cleared at match setup,
    // dialog_setup_, and when the airplane is destroyed); sheet_reapply_ keeps the hat swapped
    // across his model part resets. Kirby's copy of Mario's neutral-B makes its fireball here.
    constant KIRBY_AIRPLANE_MAGIC(0x7FC1C1FE)
    constant KIRBY_HAT_JOINT(6)
    kirby_airplane_out:
    db 0, 0, 0, 0
    scope kirby_airplane_spawn_: {
        OS.patch_start(0xD149C, 0x80156A5C)
        jal     kirby_airplane_spawn_          // was jal 0x801687A0 (wpMarioFireballMakeWeapon)
        OS.patch_end()

        li      at, struct_airplane_id
        bne     a2, at, _fireball              // not the airplane: the game's own call
        lw      t0, 0x0084(a0)                 // (delay) t0 = player struct
        lbu     t1, 0x000D(t0)                 // t1 = port
        li      t2, kirby_airplane_out
        addu    t2, t2, t1
        lbu     t3, 0x0000(t2)
        bnez    t3, _none                      // no paper, no airplane
        nop
        addiu   sp, sp, -0x0020
        sw      ra, 0x0014(sp)
        sw      a0, 0x0018(sp)
        jal     0x801687A0                     // wpMarioFireballMakeWeapon
        sw      t2, 0x001C(sp)
        beqz    v0, _done                      // none made (weapon limit): the paper stays
        lw      a0, 0x0018(sp)                 // (delay) a0 = Kirby's GObj
        lw      t0, 0x0084(v0)                 // t0 = weapon struct
        sw      a0, AIRPLANE_OWNER(t0)
        li      t1, KIRBY_AIRPLANE_MAGIC
        sw      t1, AIRPLANE_TAG(t0)
        lw      t2, 0x001C(sp)
        lli     t1, 0x0001
        sb      t1, 0x0000(t2)                 // airplane out
        jal     sheet_reapply_                 // the crown without its paper now
        sw      v0, 0x0010(sp)
        lw      v0, 0x0010(sp)
        _done:
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0020
        _none:
        jr      ra
        or      v0, r0, r0
        _fireball:
        j       0x801687A0
        nop
    }
    OS.align(4)
    scope KirbyCopy {
        Character.add_new_action_params(KIRBY, PaperAirplane, Action.KIRBY.MarioFireball, -1, Clippy.KIRBY_NSPECIAL, -1)
        Character.add_new_action_params(KIRBY, PaperAirplaneAir, Action.KIRBY.MarioFireballAir, -1, Clippy.KIRBY_NSPECIAL, -1)
        Character.add_new_action(KIRBY, PaperAirplane, Action.KIRBY.MarioFireball, ActionParams.PaperAirplane, -1, -1, -1, -1, -1)
        Character.add_new_action(KIRBY, PaperAirplaneAir, Action.KIRBY.MarioFireballAir, ActionParams.PaperAirplaneAir, -1, -1, -1, -1, -1)
    }
    scope JKirbyCopy {
        Character.add_new_action_params(JKIRBY, PaperAirplane, Action.KIRBY.MarioFireball, -1, Clippy.KIRBY_NSPECIAL, -1)
        Character.add_new_action_params(JKIRBY, PaperAirplaneAir, Action.KIRBY.MarioFireballAir, -1, Clippy.KIRBY_NSPECIAL, -1)
        Character.add_new_action(JKIRBY, PaperAirplane, Action.KIRBY.MarioFireball, ActionParams.PaperAirplane, -1, -1, -1, -1, -1)
        Character.add_new_action(JKIRBY, PaperAirplaneAir, Action.KIRBY.MarioFireballAir, ActionParams.PaperAirplaneAir, -1, -1, -1, -1, -1)
    }
    KirbyCopy.status_overrides(CLIPPY)
    dh Action.KIRBY.MarioFireball, Clippy.KirbyCopy.Action.PaperAirplane, Clippy.JKirbyCopy.Action.PaperAirplane
    dh Action.KIRBY.MarioFireballAir, Clippy.KirbyCopy.Action.PaperAirplaneAir, Clippy.JKirbyCopy.Action.PaperAirplaneAir
    // Kirby's copy code picks the Mario statuses only when his power is Mario himself; for any
    // other power (Clippy) it sets the LUIGI fireball statuses: those run the airplane too
    dh Action.KIRBY.LuigiFireball, Clippy.KirbyCopy.Action.PaperAirplane, Clippy.JKirbyCopy.Action.PaperAirplane
    dh Action.KIRBY.LuigiFireballAir, Clippy.KirbyCopy.Action.PaperAirplaneAir, Clippy.JKirbyCopy.Action.PaperAirplaneAir
    KirbyCopy.status_overrides_end()

    // Crowd chant: his own (the table entry copied from Mario would chant "Mario!")
    Character.table_patch_start(crowd_chant_fgm, Character.id.CLIPPY, 0x2)
    dh FGM.CHANT
    OS.patch_end()
}
