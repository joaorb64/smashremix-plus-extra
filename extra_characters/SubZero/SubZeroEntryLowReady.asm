// Owned quiet ordinary-body entry. No car, audio or dust submission.
scope SubZeroEntryLowReady {
    OS.align(4)
    entry_moveset:
    // Common initialization clears its load0 flags; reveal on logical1.
    Moveset.WAIT(1)
    Moveset.SET_FLAG(2)
    Moveset.END()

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
