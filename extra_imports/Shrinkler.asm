// Shrinkler.asm
// In-game decoder for "shr " files (smashremix_extra/injector/shrinkler_codec.py). Reached
// from the LZ4.asm hook (t0 = header buffer). The range decoder follows libdragon's
// shrinkler_dec_fast.S (parity context 1), reworked to decode in place like the other
// codecs here (the whole stored file is read to the end of the output buffer) and to copy
// matches byte by byte (a longer store would write over input that is not read yet).
//
// SLOW (hundreds of cycles per byte) and it keeps the 2 KB of context probabilities on the
// stack: only for files that are loaded from threads with a big stack (1P clear images,
// victory images, ...), never for fighter animations.
//
// Registers:  a0 input   a2 output   t2 interval size   t3 interval value (64 bit)
//             t4 bits left   t5 match offset   t6 previous was a match (sign bit)
//             t7 match length / number length   t8 context address
//             v1 parity context   a1 literal context base / return address of number
//             t0 t1 t9 temporaries   v0 value being decoded

if !{defined __SHRINKLER__} {
define __SHRINKLER__()
print "included Shrinkler.asm\n"

scope SHR {
    constant FRAME(0x0810)                      // 1025 probabilities, 16 bit each, rounded up to 8
    constant CONTEXT_KIND(1)
    constant CONTEXT_GROUP_OFFSET((2 << 8) + 1)
    constant CONTEXT_GROUP_LENGTH((3 << 8) + 1)

    start_:
    lw      t3, 0x0004(t0)                      // decompressed size
    lw      t4, 0x0008(t0)                      // total length of the stored file
    lw      t6, 0x000C(t0)                      // offset of the stream
    lw      a0, 0x0040(sp)                      // rom address
    lw      t2, 0x003C(sp)                      // output
    addu    t3, t2, t3                          // output end
    sw      t3, 0x0034(sp)
    addiu   t5, t3, 0x0007
    addiu   t7, r0, -0x0008
    and     t5, t5, t7                          // output end rounded up to 8
    subu    t5, t5, t4                          // the file goes to the end of the output
    addu    t6, t5, t6
    sw      t6, 0x0030(sp)                      // stream start
    or      a1, t5, r0
    or      a2, t4, r0
    jal     DeferredLoad.read_rom_              // syDmaReadRom
    nop
    lw      a0, 0x0030(sp)                      // a0 = stream
    lw      a2, 0x003C(sp)                      // a2 = output

    addiu   sp, sp, -FRAME
    lui     t2, 0x8000
    ori     t2, t2, 0x8000                      // two probabilities of 0.5
    or      t0, sp, r0
    addiu   t1, sp, FRAME - 8
    _init:
    sw      t2, 0x0000(t0)
    sw      t2, 0x0004(t0)
    bne     t0, t1, _init
    addiu   t0, t0, 0x0008

    lwu     t3, 0x0000(a0)
    addiu   a0, a0, 4
    dsll    t3, t3, 31
    lli     t4, 1
    lli     t2, 0x8000
    lli     v1, CONTEXT_KIND * 2
    b       _literal
    lli     v0, 1

    _loop:
    lli     v0, 0
    jal     _decode
    addu    t8, v1, sp                          // kind: literal or match
    bnez    v0, _match
    xori    v0, v0, 1

    _literal:
    lli     t6, 0                               // previous was not a match
    addu    a1, v1, sp                          // literal contexts
    // 8 bits, _decode inlined (this is where most of the time goes)
    _literal_loop:
    sll     v0, v0, 1
    sll     t2, t2, 16
    bltz    t2, _literal_prob
    addu    t8, a1, v0
    _literal_renorm:
    bnez    t4, _literal_bit
    addiu   t4, t4, -1
    lwu     t9, 0x0000(a0)
    addiu   a0, a0, 4
    or      t3, t3, t9
    lli     t4, 31
    _literal_bit:
    sll     t2, t2, 1
    bgez    t2, _literal_renorm
    dsll    t3, t3, 1
    _literal_prob:
    lhu     t0, 0x0000(t8)
    dsrl32  t9, t3, 16                          // top 16 bits of the value
    multu   t2, t0
    srl     t2, t2, 16
    srl     t1, t0, 4
    subu    t0, t0, t1                          // probability decayed
    mfhi    t1
    subu    t9, t9, t1
    bgez    t9, _literal_0
    sltiu   t7, v0, 0x0100                      // more bits after this one?
    or      t2, t1, r0                          // bit 1
    addiu   t0, t0, 0x0FFF
    sh      t0, 0x0000(t8)
    bnez    t7, _literal_loop
    ori     v0, v0, 1
    b       _literal_end
    nop
    _literal_0:
    subu    t2, t2, t1
    dsll32  t1, t1, 16
    sh      t0, 0x0000(t8)
    bnez    t7, _literal_loop
    dsubu   t3, t3, t1
    _literal_end:
    xori    v1, v1, 0x0200
    sb      v0, 0x0000(a2)
    b       _loop
    addiu   a2, a2, 1

    _match:
    bltz    t6, _match_1                        // after a match there is no repeat flag
    addiu   t8, sp, 0                           // repeat context
    jal     _decode
    nop
    _match_1:
    sll     v0, v0, 31
    addiu   t8, sp, CONTEXT_GROUP_OFFSET * 2
    bltz    v0, _match_2                        // repeat: keep the offset
    addiu   v0, t5, 2
    jal     _number
    nop
    _match_2:
    addiu   v0, v0, -2
    beqz    v0, _end                            // offset 0: end of the stream
    or      t5, v0, r0
    jal     _number
    addiu   t8, sp, CONTEXT_GROUP_LENGTH * 2
    or      t7, v0, r0                          // match length
    andi    t0, t7, 1
    sll     t0, t0, 9
    xor     v1, v1, t0
    lui     t6, 0x8000                          // previous was a match
    sltiu   t0, t5, 4
    bnez    t0, _copy_bytes
    subu    v0, a2, t5                          // match source
    sltiu   t0, t7, 4
    bnez    t0, _copy_bytes
    nop
    _copy_word:                                 // offset >= 4; exactly t7 bytes are written
    lwl     t0, 0x0000(v0)
    lwr     t0, 0x0003(v0)
    addiu   v0, v0, 4
    addiu   t7, t7, -4
    swl     t0, 0x0000(a2)
    swr     t0, 0x0003(a2)
    sltiu   t0, t7, 4
    beqz    t0, _copy_word
    addiu   a2, a2, 4
    beqz    t7, _loop
    nop
    _copy_bytes:
    lbu     t0, 0x0000(v0)
    addiu   v0, v0, 1
    sb      t0, 0x0000(a2)
    addiu   t7, t7, -1
    bgtz    t7, _copy_bytes
    addiu   a2, a2, 1
    b       _loop
    nop

    _end:
    addiu   sp, sp, FRAME
    j       LZ4._done
    nop

    // v0 = variable length number (t8 = first context)
    _number:
    or      a1, ra, r0
    lli     t7, 0
    _number_len:
    lli     v0, 0
    jal     _decode
    addiu   t8, t8, 4
    bnez    v0, _number_len
    addiu   t7, t7, 1
    lli     v0, 1
    addiu   t8, t8, -2
    _number_value:
    sll     v0, v0, 1
    jal     _decode
    addiu   t7, t7, -1
    bnez    t7, _number_value
    addiu   t8, t8, -4
    jr      a1
    nop

    // decode one bit with the probability at t8: v0 |= bit
    _decode:
    sll     t2, t2, 16
    bltz    t2, _prob
    lhu     t0, 0x0000(t8)
    _renorm:
    bnez    t4, _next_bit
    addiu   t4, t4, -1
    lwu     t9, 0x0000(a0)
    addiu   a0, a0, 4
    or      t3, t3, t9
    lli     t4, 31
    _next_bit:
    sll     t2, t2, 1
    bgez    t2, _renorm
    dsll    t3, t3, 1
    _prob:
    dsrl32  t9, t3, 16                          // top 16 bits of the value
    multu   t2, t0
    srl     t2, t2, 16
    srl     t1, t0, 4
    subu    t0, t0, t1                          // probability decayed
    mfhi    t1
    subu    t9, t9, t1
    bgez    t9, _bit_0
    nop
    or      t2, t1, r0                          // bit 1
    addiu   t0, t0, 0x0FFF
    sh      t0, 0x0000(t8)
    jr      ra
    ori     v0, v0, 1
    _bit_0:
    subu    t2, t2, t1
    dsll32  t1, t1, 16
    dsubu   t3, t3, t1
    jr      ra
    sh      t0, 0x0000(t8)
}

}
