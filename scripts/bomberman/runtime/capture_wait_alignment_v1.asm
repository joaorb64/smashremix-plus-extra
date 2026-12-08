// PRIVATE PROPOSAL ONLY. Not included by the canonical Bomberman package.
// Copy under the owning Bomberman scope only after matched private build review.
// Existing Character.on_action_changed ABI: a0=FTStruct,a1=new,a2=previous.
// Native A5F0 computes rotation from the real captor DObj. Its position output
// remains private stack scratch; this wrapper never copies it to the fighter.
scope BombermanCaptureAlignmentV1 {
    scope action_changed_: {
        addiu sp,sp,-0x50
        sw ra,0x14(sp)
        sw s0,0x18(sp)
        sw s1,0x1C(sp)
        sw s2,0x20(sp)
        or s0,a0,r0
        or s1,r0,r0
        beqz s0,_ensure
        nop
        lw s1,0x4(s0)

        addiu t0,r0,0xAC // Native CaptureWait172 only.
        bne a1,t0,_ensure
        nop
        addiu t0,r0,0xAB // Previous native CapturePulled171 only.
        bne a2,t0,_ensure
        nop
        lw t0,0x24(s0)
        addiu t1,r0,0xAC
        bne t0,t1,_ensure
        nop

        // Reuse the existing bounded fighter-link inventory; not a new service.
        jal BombermanSprites.live_fighter_
        or a0,s1,r0
        bne v0,s0,_ensure
        nop
        lw t0,0x74(s1)
        beqz t0,_ensure
        nop
        lw t1,0x4(t0)
        bne t1,s1,_ensure
        nop
        lw t1,0x10(t0) // Actual native helper consumes TopN's child translation.
        beqz t1,_ensure
        nop
        lw t2,0x4(t1)
        bne t2,s1,_ensure
        nop
        sw t0,0x24(sp)

        lw s2,0x844(s0)
        beqz s2,_ensure
        nop
        jal BombermanSprites.live_fighter_
        or a0,s2,r0
        beqz v0,_ensure
        nop
        lw t0,0x4(v0)
        bne t0,s2,_ensure
        nop
        lw t0,0x840(v0)
        bne t0,s1,_ensure
        nop
        lw t1,0x9C8(v0)
        beqz t1,_ensure
        nop
        lw t2,0x334(t1)
        sltiu t3,t2,32
        beqz t3,_ensure
        nop
        sll t2,t2,2
        addu t1,v0,t2
        lw t1,0x8E8(t1)
        beqz t1,_ensure
        nop
        lw t2,0x4(t1)
        bne t2,s2,_ensure
        nop

        or a0,s1,r0
        addiu a1,sp,0x30 //12B scratch; disjoint from saves and outgoing arg area.
        lw a2,0x24(sp)
        jal 0x8014A5F0
        addiu a2,a2,0x30 // Native TopN rotate Vec3f, never a constant yaw.

        _ensure:
        // Preserve the existing callback on every path, exactly once. Running
        // after alignment also gives newly created sprite resources the native
        // aligned pose. Existing sprites retain their ordinary registered update.
        jal BombermanSprites.ensure_
        or a0,s1,r0
        lw s2,0x20(sp)
        lw s1,0x1C(sp)
        lw s0,0x18(sp)
        lw ra,0x14(sp)
        jr ra
        addiu sp,sp,0x50
    }
}
