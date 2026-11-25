// Native capture physics obtains its transform from the captor's heavy-item
// joint. The immutable compatibility joint has no authored spin. For this
// fighter's forward/back wrapping throws, use the actual hand's posed matrix.
// No joint table, shared attribute or skeleton/rest transform is modified.
scope SkellingtonThrow {
    scope attachment_: {
        // ftCommonCapturePulledRotateScale, original US native instructions:
        // lw a1,0x8E8(t2); sw a3,0x68(sp). v0 is the captor FTStruct and
        // t2 already incorporates its ordinary heavy-item joint index.
        OS.patch_start(0xC506C, 0x8014A62C)
        j attachment_
        sw a3, 0x68(sp)
        _return:
        OS.patch_end()

        lw a1, 0x8E8(t2)
        lw t3, 0x8(v0)
        lli t4, Character.id.SKELLINGTON
        bne t3, t4, _end
        nop
        lw t3, 0x24(v0)
        lli t4, Action.ThrowF
        beq t3, t4, _hand
        lli t4, Action.ThrowB
        bne t3, t4, _end
        nop
        _hand:
        lw a1, SkellingtonModelData.HAND_STRUCT_OFFSET(v0)
        _end:
        j _return
        nop
    }
}
