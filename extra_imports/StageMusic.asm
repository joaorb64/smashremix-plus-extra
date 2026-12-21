// StageMusic.asm (smashremix-extra)
// The game asks for the stage's music while it's still setting the match up, so the song got going
// before there was anything to see. It now starts once the match is on screen.
if !{defined __STAGE_MUSIC__} {
define __STAGE_MUSIC__()
print "included StageMusic.asm\n"

scope StageMusic {
    constant PLAY_BGM(0x80020AB4)           // syAudioPlayBGM(player, id)
    constant MAKE_GOBJ(0x80009968)          // (id, routine, link, order)
    constant EJECT_GOBJ(0x80009A84)
    constant FRAMES_DRAWN(0x8003B6E8)
    constant WAIT_FRAMES(2)

    bgm_id:; dw 0
    seen:; dw 0                             // frames drawn when last looked
    count:; dw 0                            // times it changed

    // @ Description
    // Replaces the syAudioPlayBGM call in mpCollisionSetPlayBGM
    scope hold_: {
        OS.patch_start(0x00077C08, 0x800FC408)
        jal     hold_
        OS.patch_end()

        li      t0, bgm_id
        sw      a1, 0x0000(t0)
        li      t0, FRAMES_DRAWN
        lw      t0, 0x0000(t0)
        li      t1, seen
        sw      t0, 0x0000(t1)
        li      t1, count
        sw      r0, 0x0000(t1)

        addiu   sp, sp, -0x0020
        sw      ra, 0x001C(sp)
        lli     a0, 0x0400                  // custom object id
        li      a1, wait_
        lli     a2, 0x0001                  // group
        jal     MAKE_GOBJ
        lui     a3, 0x8000                  // order
        lw      ra, 0x001C(sp)
        jr      ra
        addiu   sp, sp, 0x0020
    }

    // @ Description
    // Every update until WAIT_FRAMES frames have been drawn
    // a0 - this object
    scope wait_: {
        li      t0, FRAMES_DRAWN
        lw      t0, 0x0000(t0)
        li      t1, seen
        lw      t2, 0x0000(t1)
        beq     t0, t2, _end
        nop
        sw      t0, 0x0000(t1)
        li      t1, count
        lw      t2, 0x0000(t1)
        addiu   t2, t2, 0x0001
        sw      t2, 0x0000(t1)
        sltiu   t0, t2, WAIT_FRAMES
        bnez    t0, _end
        nop

        addiu   sp, sp, -0x0020
        sw      ra, 0x001C(sp)
        jal     EJECT_GOBJ                  // a0 = this object
        nop
        li      a1, bgm_id
        lw      a1, 0x0000(a1)
        jal     PLAY_BGM
        lli     a0, 0x0000
        lw      ra, 0x001C(sp)
        addiu   sp, sp, 0x0020

        _end:
        jr      ra
        nop
    }
}

}
