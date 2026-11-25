// Native capture ownership/victim physics stay authoritative. Blitz's throws
// use the posed wrapping hand because his authored actions exclude the native
// hidden heavy-item joint. No shared attribute or joint table is changed.
scope BlitzThrow {
    scope attachment_: {
        OS.patch_start(0xC506C, 0x8014A62C)
        j attachment_
        sw a3, 0x68(sp)
        _return:
        OS.patch_end()
        lw a1, 0x8E8(t2)
        lw t3, 0x8(v0)
        lli t4, Character.id.BLITZ
        bne t3, t4, _end
        nop
        lw t3, 0x24(v0)
        addiu t3, t3, -Action.ThrowF
        sltiu t3, t3, 2
        beqz t3, _end
        nop
        lw a1, BlitzModelData.HAND_STRUCT_OFFSET(v0)
        _end:
        j _return
        nop
    }
}
