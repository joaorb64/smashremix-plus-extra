// Menu identity and simple smoke/bow entry. Gameplay physics stay native.
scope SkellingtonPresentation {
    OS.align(4)
    entry_moveset:
    Moveset.SET_FLAG(2) // native appear update shows the shadow
    Moveset.END()

    // Common appear initialization clears motion flag0. Consume it before
    // allocating the common-bank dust puff so repeated frames never duplicate.
    scope entry_main_: {
        addiu sp, sp, -0x30
        sw ra, 0x14(sp)
        sw a0, 0x18(sp)
        lw t0, 0x84(a0)
        lw t1, 0x17C(t0)
        bnez t1, _update
        nop
        lli t1, 1
        sw t1, 0x17C(t0)
        lw t0, 0x74(a0)
        lw t1, 0x1C(t0)
        sw t1, 0x20(sp)
        lw t1, 0x20(t0)
        sw t1, 0x24(sp)
        lw t1, 0x24(t0)
        sw t1, 0x28(sp)
        jal 0x800FF590 // efManagerDustExpandLargeMakeEffect(Vec3f*)
        addiu a0, sp, 0x20
        _update:
        lw a0, 0x18(sp)
        lw ra, 0x14(sp)
        addiu sp, sp, 0x30
        // Restores saved facing, spawn position and floor on completion,
        // then enters native Wait; native entry ghost/camera setup is retained.
        j 0x8013DA94
        nop
    }

    // The authored entry has no TransN travel. Anchor it to the native saved
    // spawn position directly, rather than requiring an absent TransN DObj.
    scope entry_physics_: {
        lw t0, 0x84(a0)
        lw t1, 0x8E8(t0)
        lw t2, 0x854(t0)
        sw t2, 0x1C(t1)
        lw t2, 0x858(t0)
        sw t2, 0x20(t1)
        lw t2, 0x85C(t0)
        jr ra
        sw t2, 0x24(t1)
    }
}

Character.table_patch_start(menu_zoom, Character.id.SKELLINGTON, 0x4)
float32 0.90
OS.patch_end()
Character.table_patch_start(crowd_chant_fgm, Character.id.SKELLINGTON, 0x2)
dh FGM.NONE
OS.patch_end()
