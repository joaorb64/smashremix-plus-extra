// APL.asm
// aPLib decoders for files stored by smashremix_extra/injector/aplib_codec.py:
// start_ = "apl " (forward, file at the end of the output), start_back_ = "aplb"
// (backward, stream at the start of the output).
// Reached from the LZ4.asm hook (t0 = header buffer, t1 = first header word).

scope APL {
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
    lw      t0, 0x0030(sp)
    lw      t2, 0x003C(sp)
    lw      t3, 0x0034(sp)
    lui     t4, 0x8000                          // empty bit queue
    lui     t9, 0x0080                          // sentinel for a freshly loaded byte
    lbu     t7, 0(t0)
    addiu   t0, t0, 1
    sb      t7, 0(t2)
    addiu   t2, t2, 1
    addiu   t5, r0, 3
    or      t1, r0, r0

    _ftop:
    sltu    t7, t2, t3
    beqz    t7, _ffinish                         // output full
    nop
    _ftoken:
    bltz    t4, _br1
    sll     t4, t4, 1
    _br1_zero:
    lbu     t7, 0(t0)
    addiu   t0, t0, 1
    sb      t7, 0(t2)
    addiu   t2, t2, 1
    sltu    t7, t2, t3
    bnez    t7, _ftoken
    addiu   t5, r0, 3
    b       _ffinish
    nop

    _fnot_literal:
    bltz    t4, _br2
    sll     t4, t4, 1
    _br2_zero:
    addiu   v0, r0, 1
    _g3:
    srl     t6, t4, 31
    sll     t4, t4, 1
    beqz    t4, _gb4_fill                 // that was the sentinel
    sll     v0, v0, 1
    _gb4:
    addu    v0, v0, t6
    bltz    t4, _br6
    sll     t4, t4, 1
    _br6_zero:
    _gd5:
    subu    v0, v0, t5
    bltz    v0, _frep
    nop
    lbu     t7, 0(t0)
    addiu   t0, t0, 1
    sll     t1, v0, 8
    or      t1, t1, t7                          // offset
    addiu   v0, r0, 1
    _g7:
    srl     t6, t4, 31
    sll     t4, t4, 1
    beqz    t4, _gb8_fill                 // that was the sentinel
    sll     v0, v0, 1
    _gb8:
    addu    v0, v0, t6
    bltz    t4, _br10
    sll     t4, t4, 1
    _br10_zero:
    _gd9:
    sltiu   t7, t1, 1280
    beqz    t7, _fge1280
    nop
    sltiu   t7, t1, 128
    bnez    t7, _fplus2
    nop
    b       _fcopy                               // 128..1279: length as is
    nop
    _fge1280:
    sltiu   t7, t1, 32000
    beqz    t7, _fplus2
    nop
    b       _fcopy                               // 1280..31999: length + 1
    addiu   v0, v0, 1
    _fplus2:
    b       _fcopy                               // < 128 or >= 32000: length + 2
    addiu   v0, v0, 2

    _frep:
    addiu   v0, r0, 1
    _g11:
    srl     t6, t4, 31
    sll     t4, t4, 1
    beqz    t4, _gb12_fill                 // that was the sentinel
    sll     v0, v0, 1
    _gb12:
    addu    v0, v0, t6
    bltz    t4, _br14
    sll     t4, t4, 1
    _br14_zero:
    _gd13:
    b       _fcopy
    nop

    _fb11:
    bltz    t4, _br15
    sll     t4, t4, 1
    _br15_zero:
    lbu     v0, 0(t0)
    addiu   t0, t0, 1
    beqz    v0, _ffinish                         // end marker
    nop
    srl     t1, v0, 1
    andi    v0, v0, 1
    b       _fcopy
    addiu   v0, v0, 2

    _fb111:
    or      a0, r0, r0                          // 111: one byte, 4 bit offset
    srl     t6, t4, 31
    sll     t4, t4, 1
    beqz    t4, _gb16_fill                 // that was the sentinel
    nop
    _gb16:
    sll     a0, a0, 1
    or      a0, a0, t6
    srl     t6, t4, 31
    sll     t4, t4, 1
    beqz    t4, _gb17_fill                 // that was the sentinel
    nop
    _gb17:
    sll     a0, a0, 1
    or      a0, a0, t6
    srl     t6, t4, 31
    sll     t4, t4, 1
    beqz    t4, _gb18_fill                 // that was the sentinel
    nop
    _gb18:
    sll     a0, a0, 1
    or      a0, a0, t6
    srl     t6, t4, 31
    sll     t4, t4, 1
    beqz    t4, _gb19_fill                 // that was the sentinel
    nop
    _gb19:
    sll     a0, a0, 1
    or      a0, a0, t6
    or      t7, r0, r0
    beqz    a0, _fput1
    nop
    subu    a3, t2, a0
    lbu     t7, 0(a3)
    _fput1:
    sb      t7, 0(t2)
    addiu   t2, t2, 1
    b       _ftop
    addiu   t5, r0, 3

    _fcopy:
    sltiu   t7, v0, 4
    bnez    t7, _fcopy_loop
    sltiu   t7, t1, 4
    bnez    t7, _fcopy_loop
    addiu   t5, r0, 2
    subu    a1, t2, t1
    _fcopy_word:
    lwl     t7, 0(a1)
    lwr     t7, 3(a1)
    addiu   a1, a1, 4
    addiu   v0, v0, -4
    swl     t7, 0(t2)
    swr     t7, 3(t2)
    addiu   t2, t2, 4
    sltiu   t7, v0, 4
    beqz    t7, _fcopy_word
    nop
    beqz    v0, _ftop
    nop
    b       _fcopy_bytes
    nop
    _fcopy_loop:
    addiu   t5, r0, 2
    subu    a1, t2, t1
    _fcopy_bytes:
    lbu     t7, 0(a1)
    addiu   a1, a1, 1
    addiu   v0, v0, -1
    sb      t7, 0(t2)
    bnez    v0, _fcopy_bytes
    addiu   t2, t2, 1
    b       _ftop
    nop

    _ffinish:
    j       LZ4._done
    nop

    _br1:
    bnez    t4, _fnot_literal
    nop
    lbu     t4, 0(t0)
    addiu   t0, t0, 1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    bnez    t6, _fnot_literal
    sll     t4, t4, 1
    b       _br1_zero
    nop
    _br2:
    bnez    t4, _fb11
    nop
    lbu     t4, 0(t0)
    addiu   t0, t0, 1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    bnez    t6, _fb11
    sll     t4, t4, 1
    b       _br2_zero
    nop
    _gb4_fill:
    lbu     t4, 0(t0)
    addiu   t0, t0, 1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    b       _gb4
    sll     t4, t4, 1
    _br6:
    bnez    t4, _g3
    nop
    lbu     t4, 0(t0)
    addiu   t0, t0, 1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    bnez    t6, _g3
    sll     t4, t4, 1
    b       _br6_zero
    nop
    _gb8_fill:
    lbu     t4, 0(t0)
    addiu   t0, t0, 1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    b       _gb8
    sll     t4, t4, 1
    _br10:
    bnez    t4, _g7
    nop
    lbu     t4, 0(t0)
    addiu   t0, t0, 1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    bnez    t6, _g7
    sll     t4, t4, 1
    b       _br10_zero
    nop
    _gb12_fill:
    lbu     t4, 0(t0)
    addiu   t0, t0, 1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    b       _gb12
    sll     t4, t4, 1
    _br14:
    bnez    t4, _g11
    nop
    lbu     t4, 0(t0)
    addiu   t0, t0, 1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    bnez    t6, _g11
    sll     t4, t4, 1
    b       _br14_zero
    nop
    _br15:
    bnez    t4, _fb111
    nop
    lbu     t4, 0(t0)
    addiu   t0, t0, 1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    bnez    t6, _fb111
    sll     t4, t4, 1
    b       _br15_zero
    nop
    _gb16_fill:
    lbu     t4, 0(t0)
    addiu   t0, t0, 1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    b       _gb16
    sll     t4, t4, 1
    _gb17_fill:
    lbu     t4, 0(t0)
    addiu   t0, t0, 1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    b       _gb17
    sll     t4, t4, 1
    _gb18_fill:
    lbu     t4, 0(t0)
    addiu   t0, t0, 1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    b       _gb18
    sll     t4, t4, 1
    _gb19_fill:
    lbu     t4, 0(t0)
    addiu   t0, t0, 1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    b       _gb19
    sll     t4, t4, 1

    start_back_:
    lw      t3, 0x0004(t0)                      // decompressed size
    lw      t4, 0x0008(t0)                      // total length of the stored file
    lw      t6, 0x000C(t0)                      // stream length
    lw      a0, 0x0040(sp)                      // rom address
    lw      t2, 0x003C(sp)                      // output start
    addu    t3, t2, t3                          // output end
    sw      t3, 0x0034(sp)
    addu    t6, t2, t6
    sw      t6, 0x0030(sp)                      // stream end (read pointer start)
    addiu   a0, a0, 16
    or      a1, t2, r0
    addiu   a2, t4, -16
    jal     DeferredLoad.read_rom_              // syDmaReadRom
    nop
    lw      t0, 0x0030(sp)
    lw      t3, 0x003C(sp)                      // t3 = lower limit of the output
    lw      t2, 0x0034(sp)                      // t2 = output end, written downwards
    lui     t4, 0x8000                          // empty bit queue
    lui     t9, 0x0080                          // sentinel for a freshly loaded byte
    lbu     t7, -1(t0)
    addiu   t0, t0, -1
    addiu   t2, t2, -1
    sb      t7, 0(t2)
    addiu   t5, r0, 3
    or      t1, r0, r0

    _btop:
    sltu    t7, t3, t2
    beqz    t7, _bfinish                         // output full
    nop
    _btoken:
    bltz    t4, _br20
    sll     t4, t4, 1
    _br20_zero:
    lbu     t7, -1(t0)
    addiu   t0, t0, -1
    addiu   t2, t2, -1
    sb      t7, 0(t2)
    sltu    t7, t3, t2
    bnez    t7, _btoken
    addiu   t5, r0, 3
    b       _bfinish
    nop

    _bnot_literal:
    bltz    t4, _br21
    sll     t4, t4, 1
    _br21_zero:
    addiu   v0, r0, 1
    _g22:
    srl     t6, t4, 31
    sll     t4, t4, 1
    beqz    t4, _gb23_fill                 // that was the sentinel
    sll     v0, v0, 1
    _gb23:
    addu    v0, v0, t6
    bltz    t4, _br25
    sll     t4, t4, 1
    _br25_zero:
    _gd24:
    subu    v0, v0, t5
    bltz    v0, _brep
    nop
    lbu     t7, -1(t0)
    addiu   t0, t0, -1
    sll     t1, v0, 8
    or      t1, t1, t7                          // offset
    addiu   v0, r0, 1
    _g26:
    srl     t6, t4, 31
    sll     t4, t4, 1
    beqz    t4, _gb27_fill                 // that was the sentinel
    sll     v0, v0, 1
    _gb27:
    addu    v0, v0, t6
    bltz    t4, _br29
    sll     t4, t4, 1
    _br29_zero:
    _gd28:
    sltiu   t7, t1, 1280
    beqz    t7, _bge1280
    nop
    sltiu   t7, t1, 128
    bnez    t7, _bplus2
    nop
    b       _bcopy                               // 128..1279: length as is
    nop
    _bge1280:
    sltiu   t7, t1, 32000
    beqz    t7, _bplus2
    nop
    b       _bcopy                               // 1280..31999: length + 1
    addiu   v0, v0, 1
    _bplus2:
    b       _bcopy                               // < 128 or >= 32000: length + 2
    addiu   v0, v0, 2

    _brep:
    addiu   v0, r0, 1
    _g30:
    srl     t6, t4, 31
    sll     t4, t4, 1
    beqz    t4, _gb31_fill                 // that was the sentinel
    sll     v0, v0, 1
    _gb31:
    addu    v0, v0, t6
    bltz    t4, _br33
    sll     t4, t4, 1
    _br33_zero:
    _gd32:
    b       _bcopy
    nop

    _bb11:
    bltz    t4, _br34
    sll     t4, t4, 1
    _br34_zero:
    lbu     v0, -1(t0)
    addiu   t0, t0, -1
    beqz    v0, _bfinish                         // end marker
    nop
    srl     t1, v0, 1
    andi    v0, v0, 1
    b       _bcopy
    addiu   v0, v0, 2

    _bb111:
    or      a0, r0, r0                          // 111: one byte, 4 bit offset
    srl     t6, t4, 31
    sll     t4, t4, 1
    beqz    t4, _gb35_fill                 // that was the sentinel
    nop
    _gb35:
    sll     a0, a0, 1
    or      a0, a0, t6
    srl     t6, t4, 31
    sll     t4, t4, 1
    beqz    t4, _gb36_fill                 // that was the sentinel
    nop
    _gb36:
    sll     a0, a0, 1
    or      a0, a0, t6
    srl     t6, t4, 31
    sll     t4, t4, 1
    beqz    t4, _gb37_fill                 // that was the sentinel
    nop
    _gb37:
    sll     a0, a0, 1
    or      a0, a0, t6
    srl     t6, t4, 31
    sll     t4, t4, 1
    beqz    t4, _gb38_fill                 // that was the sentinel
    nop
    _gb38:
    sll     a0, a0, 1
    or      a0, a0, t6
    or      t7, r0, r0
    beqz    a0, _bput1
    nop
    addu    a3, t2, a0
    lbu     t7, -1(a3)
    _bput1:
    addiu   t2, t2, -1
    sb      t7, 0(t2)
    b       _btop
    addiu   t5, r0, 3

    _bcopy:
    sltiu   t7, v0, 4
    bnez    t7, _bcopy_loop
    sltiu   t7, t1, 4
    bnez    t7, _bcopy_loop
    addiu   t5, r0, 2
    addu    a1, t2, t1
    _bcopy_word:
    lwl     t7, -4(a1)
    lwr     t7, -1(a1)
    addiu   a1, a1, -4
    addiu   t2, t2, -4
    addiu   v0, v0, -4
    swl     t7, 0(t2)
    swr     t7, 3(t2)
    sltiu   t7, v0, 4
    beqz    t7, _bcopy_word
    nop
    beqz    v0, _btop
    nop
    b       _bcopy_bytes
    nop
    _bcopy_loop:
    addiu   t5, r0, 2
    addu    a1, t2, t1
    _bcopy_bytes:
    lbu     t7, -1(a1)
    addiu   a1, a1, -1
    addiu   t2, t2, -1
    addiu   v0, v0, -1
    bnez    v0, _bcopy_bytes
    sb      t7, 0(t2)
    b       _btop
    nop

    _bfinish:
    j       LZ4._done
    nop

    _br20:
    bnez    t4, _bnot_literal
    nop
    lbu     t4, -1(t0)
    addiu   t0, t0, -1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    bnez    t6, _bnot_literal
    sll     t4, t4, 1
    b       _br20_zero
    nop
    _br21:
    bnez    t4, _bb11
    nop
    lbu     t4, -1(t0)
    addiu   t0, t0, -1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    bnez    t6, _bb11
    sll     t4, t4, 1
    b       _br21_zero
    nop
    _gb23_fill:
    lbu     t4, -1(t0)
    addiu   t0, t0, -1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    b       _gb23
    sll     t4, t4, 1
    _br25:
    bnez    t4, _g22
    nop
    lbu     t4, -1(t0)
    addiu   t0, t0, -1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    bnez    t6, _g22
    sll     t4, t4, 1
    b       _br25_zero
    nop
    _gb27_fill:
    lbu     t4, -1(t0)
    addiu   t0, t0, -1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    b       _gb27
    sll     t4, t4, 1
    _br29:
    bnez    t4, _g26
    nop
    lbu     t4, -1(t0)
    addiu   t0, t0, -1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    bnez    t6, _g26
    sll     t4, t4, 1
    b       _br29_zero
    nop
    _gb31_fill:
    lbu     t4, -1(t0)
    addiu   t0, t0, -1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    b       _gb31
    sll     t4, t4, 1
    _br33:
    bnez    t4, _g30
    nop
    lbu     t4, -1(t0)
    addiu   t0, t0, -1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    bnez    t6, _g30
    sll     t4, t4, 1
    b       _br33_zero
    nop
    _br34:
    bnez    t4, _bb111
    nop
    lbu     t4, -1(t0)
    addiu   t0, t0, -1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    bnez    t6, _bb111
    sll     t4, t4, 1
    b       _br34_zero
    nop
    _gb35_fill:
    lbu     t4, -1(t0)
    addiu   t0, t0, -1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    b       _gb35
    sll     t4, t4, 1
    _gb36_fill:
    lbu     t4, -1(t0)
    addiu   t0, t0, -1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    b       _gb36
    sll     t4, t4, 1
    _gb37_fill:
    lbu     t4, -1(t0)
    addiu   t0, t0, -1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    b       _gb37
    sll     t4, t4, 1
    _gb38_fill:
    lbu     t4, -1(t0)
    addiu   t0, t0, -1
    sll     t4, t4, 24
    or      t4, t4, t9
    srl     t6, t4, 31
    b       _gb38
    sll     t4, t4, 1

}
