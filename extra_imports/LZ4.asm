// LZ4.asm
// Decodes LZ4 files (see smashremix_extra/injector/lz4.py). The game only
// decompresses VPK0, which is too slow for the fighter animations that load
// mid-match; LZ4 is plain byte copies.
//
// lbRelocLoadAndRelocFile (lbreloc.c) calls syDmaReadVpk0(rom_offset, ram_dst)
// for every file flagged compressed, and nothing else calls it. We take over
// its first two instructions (addiu sp, sp, -0x418 ; sw ra, 0x14(sp)).
//
// Stack: fighter animations are loaded from game object threads with very
// little stack, so this must stay tiny (0x48 bytes) and never keep a stream
// buffer. Instead the whole file is read into the END of the destination and
// decoded forwards in place (the output stays behind the unread input; the
// encoder checks this, see in_place_ok in lz4.py). Only temporaries are used, so no
// saved registers are needed.
//
// File: "lz4 ", decompressed size, total length, block offset, padding, LZ4 block
// (the block ends exactly at the end of the stored file).
//
// If the file is not LZ4 the original function runs: its first two
// instructions are redone here and we continue at its third.

if !{defined __LZ4__} {
define __LZ4__()
print "included LZ4.asm\n"

scope LZ4 {
    constant SY_DMA_READ_VPK0_BODY(0x80003698) // third instruction of syDmaReadVpk0
    constant MAGIC(0x6C7A3420)              // "lz4 "
    constant FRAME(0x48)
    // frame: 0x10..0x2F = room for a 16 byte aligned header buffer
    //        0x30 dma destination  0x34 output end  0x38 header buffer ptr
    //        0x3C ram_dst (a1)     0x40 rom_src (a0)  0x44 ra

    OS.patch_start(0x00004290, 0x80003690)      // syDmaReadVpk0
    j       LZ4.hook_
    nop
    // (the patch replaces the first two instructions: addiu sp, sp, -0x418 and
    // sw ra, 0x14(sp); _not_lz4 redoes them)
    OS.patch_end()

    // a0 = ROM address, a1 = RAM destination
    hook_:
    addiu   sp, sp, -FRAME
    sw      ra, 0x0044(sp)
    sw      a0, 0x0040(sp)
    sw      a1, 0x003C(sp)

    jal     DeferredLoad.take_staged_           // decompressed ahead of time (character select)?
    nop
    bnez    v0, _done
    nop
    lw      a0, 0x0040(sp)
    lw      a1, 0x003C(sp)

    addiu   t0, sp, 0x001F
    addiu   t1, r0, -0x0010
    and     t0, t0, t1                          // t0 = 16 byte aligned buffer inside the frame
    sw      t0, 0x0038(sp)
    or      a1, t0, r0
    lli     a2, 0x0010
    jal     DeferredLoad.read_rom_                     // read the header
    nop
    lw      t0, 0x0038(sp)
    lw      t1, 0x0000(t0)
    li      t2, MAGIC
    beq     t1, t2, _lz4
    nop
    li      t2, 0x73687220                      // "shr " (Shrinkler)
    bne     t1, t2, _not_shr
    nop
    j       SHR.start_                          // t0 = header buffer
    nop
    _not_shr:
    li      t2, 0x61706C20                      // "apl "
    bne     t1, t2, _not_apl
    nop
    j       APL.start_                          // t0 = header buffer
    nop
    _not_apl:
    li      t2, 0x61706C62                      // "aplb" (backward)
    bne     t1, t2, _not_aplb
    nop
    j       APL.start_back_
    nop
    _not_aplb:
    j       _not_lz4                            // anything else is VPK0
    nop

    _lz4:

    lw      t3, 0x0004(t0)                      // decompressed size
    lw      t4, 0x0008(t0)                      // total length of the stored file (multiple of 8)
    lw      t6, 0x000C(t0)                      // offset of the block in the file
    lw      a0, 0x0040(sp)                      // rom address
    lw      t2, 0x003C(sp)                      // output
    addu    t3, t2, t3                          // t3 = output end
    sw      t3, 0x0034(sp)
    addiu   t5, t3, 0x0007
    addiu   t7, r0, -0x0008
    and     t5, t5, t7                          // t5 = output end rounded up to 8 (allocation padding)
    subu    t5, t5, t4                          // t5 = where the file goes: its last byte is at the end
    addu    t6, t5, t6
    sw      t6, 0x0030(sp)                      // block start
    or      a1, t5, r0
    or      a2, t4, r0
    jal     DeferredLoad.read_rom_                     // whole file to the end of the output buffer
    nop

    lw      t0, 0x0030(sp)                      // t0 = input (block)
    lw      t2, 0x003C(sp)                      // t2 = output
    lw      t3, 0x0034(sp)                      // t3 = output end

    // Copies use 8 / 4 byte unaligned loads and stores but never write past the
    // end of the literals or the match: in place, the next byte of output room
    // can still be unread input.
    lbu     t4, 0x0000(t0)                      // token
    _sequence:
    addiu   t0, t0, 0x0001
    srl     t5, t4, 4                           // t5 = literal length
    beqz    t5, _after_literals
    andi    t4, t4, 0x000F                      // t4 = match length - 4
    sltiu   t7, t5, 0x000F
    bnez    t7, _literals
    lli     t7, 0x00FF
    _literal_extra:
    lbu     t8, 0x0000(t0)
    addiu   t0, t0, 0x0001
    beq     t8, t7, _literal_extra
    addu    t5, t5, t8

    _literals:                                  // output is never ahead of input here
    sltiu   t7, t5, 0x0008
    bnez    t7, _literal_tail
    andi    t7, t5, 0x0004
    _literal_8:
    ldl     t8, 0x0000(t0)
    ldr     t8, 0x0007(t0)
    addiu   t0, t0, 0x0008
    addiu   t5, t5, -0x0008
    sdl     t8, 0x0000(t2)
    sdr     t8, 0x0007(t2)
    sltiu   t7, t5, 0x0008
    beqz    t7, _literal_8
    addiu   t2, t2, 0x0008
    andi    t7, t5, 0x0004
    _literal_tail:                              // 0..7 left
    beqz    t7, _literal_bytes
    andi    t5, t5, 0x0003
    lwl     t8, 0x0000(t0)
    lwr     t8, 0x0003(t0)
    addiu   t0, t0, 0x0004
    swl     t8, 0x0000(t2)
    swr     t8, 0x0003(t2)
    addiu   t2, t2, 0x0004
    _literal_bytes:
    beqz    t5, _after_literals
    nop
    _literal_loop:
    lbu     t8, 0x0000(t0)
    addiu   t0, t0, 0x0001
    addiu   t5, t5, -0x0001
    sb      t8, 0x0000(t2)
    bnez    t5, _literal_loop
    addiu   t2, t2, 0x0001

    _after_literals:
    sltu    t7, t2, t3
    beqz    t7, _done                           // last sequence has no match
    lbu     t6, 0x0000(t0)                      // offset, little endian
    lbu     t8, 0x0001(t0)
    addiu   t0, t0, 0x0002
    sll     t8, t8, 8
    or      t6, t6, t8                          // t6 = offset
    lli     t7, 0x000F
    bne     t4, t7, _match_length_done
    addiu   t4, t4, 0x0004                      // t4 = match length
    lli     t7, 0x00FF
    _match_extra:
    lbu     t8, 0x0000(t0)
    addiu   t0, t0, 0x0001
    beq     t8, t7, _match_extra
    addu    t4, t4, t8

    _match_length_done:
    sltiu   t7, t6, 0x0008
    bnez    t7, _match_near
    subu    t6, t2, t6                          // t6 = match source (may overlap the output)
    sltiu   t7, t4, 0x0008
    bnez    t7, _match_tail
    andi    t7, t4, 0x0004
    _match_8:                                   // offset >= 8
    ldl     t8, 0x0000(t6)
    ldr     t8, 0x0007(t6)
    addiu   t6, t6, 0x0008
    addiu   t4, t4, -0x0008
    sdl     t8, 0x0000(t2)
    sdr     t8, 0x0007(t2)
    sltiu   t7, t4, 0x0008
    beqz    t7, _match_8
    addiu   t2, t2, 0x0008
    andi    t7, t4, 0x0004
    _match_tail:                                // 0..7 left, offset >= 4 if a word is copied
    beqz    t7, _match_bytes
    andi    t4, t4, 0x0003
    _match_word:
    lwl     t8, 0x0000(t6)
    lwr     t8, 0x0003(t6)
    addiu   t6, t6, 0x0004
    swl     t8, 0x0000(t2)
    swr     t8, 0x0003(t2)
    addiu   t2, t2, 0x0004
    _match_bytes:
    beqz    t4, _match_done
    nop
    _match_loop:
    lbu     t8, 0x0000(t6)
    addiu   t6, t6, 0x0001
    addiu   t4, t4, -0x0001
    sb      t8, 0x0000(t2)
    bnez    t4, _match_loop
    addiu   t2, t2, 0x0001
    _match_done:
    sltu    t7, t2, t3
    bnez    t7, _sequence
    lbu     t4, 0x0000(t0)                      // token
    b       _done
    nop

    _match_near:                                // offset < 8: words while offset >= 4, else bytes
    subu    t7, t2, t6
    sltiu   t7, t7, 0x0004
    bnez    t7, _match_loop                     // length is always >= 4
    nop
    _match_near_4:
    lwl     t8, 0x0000(t6)
    lwr     t8, 0x0003(t6)
    addiu   t6, t6, 0x0004
    addiu   t4, t4, -0x0004
    swl     t8, 0x0000(t2)
    swr     t8, 0x0003(t2)
    sltiu   t7, t4, 0x0004
    beqz    t7, _match_near_4
    addiu   t2, t2, 0x0004
    b       _match_bytes
    nop

    _done:
    lw      ra, 0x0044(sp)
    addiu   sp, sp, FRAME
    jr      ra
    nop

    _not_lz4:                                   // VPK0: run the original function
    lw      ra, 0x0044(sp)
    lw      a0, 0x0040(sp)
    lw      a1, 0x003C(sp)
    addiu   sp, sp, FRAME
    addiu   sp, sp, -0x0418                     // original first instruction
    sw      ra, 0x0014(sp)                      // original second instruction
    j       SY_DMA_READ_VPK0_BODY
    nop
}


}
