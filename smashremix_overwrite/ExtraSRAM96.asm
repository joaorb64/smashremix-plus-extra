// Included INSIDE scope SRAM, only for explicit banked96 candidate profile.
constant CAPACITY(0x00018000)
constant NATIVE_COPY(0x80002A90)
constant NATIVE_HANDLE(0x80045048)
constant WRITE_TARGET(0x80002E10)

// Separate candidate save identity. Manufacturer byte0x3B and country0x3E remain.
pushvar origin, base
origin 0x20
db "REMIX EXTRA SRAM96"
fill 0x34 - origin(), 0x20
origin 0x3C
db "ED"
origin 0x3F
db 0x40                         // external ED convention; Pro profile enum4 is separate
pullvar base, origin

// Entire original write wrapper is56B (2DE0..2E17). Resident code only reads a
// resident target word, initially0. NO custom fetch or backend write is possible
// before the custom image and its compatibility check authorize a target.
OS.patch_start(0x39E0, 0x80002DE0)
lui     t0, 0x8000
lw      t9, 0x2E10(t0)
beqz    t9, pc() + 0x10
nop
jr      t9
nop
jr      ra
addiu   v0, r0, -1
fill 0x10
native_write_target:; dw 0
 dw 0
OS.patch_end()

OS.align(16)
write_allowed:; dw 0
save_mode:; dw -1                  // -1 incompatible,0 blank/initializing,1 compatible
OS.align(16)
metadata:; fill 0x10
scratch:; fill 0x1000

// read ABI: logical SRAM offset, RAM destination, complete byte length.
scope bank_read_: {
    or      t0, a0, r0
    or      a0, a1, r0
    or      a1, t0, r0
    b       transfer_
    lli     a3, 0
}

// write ABI is the original syDmaWriteSram ABI, reached through resident gate.
scope bank_write_: {
    b       transfer_
    lli     a3, 1
}

// Internal normalized ABI a0 RAM, a1 logical offset,a2 bytes,a3 direction.
// Validate ENTIRE request before the first DMA; never clamp or write a prefix.
// Native syDmaCopy takes handle,physical,RAM,length,direction at stack+0x10.
scope transfer_: {
    addiu   sp, sp, -0x0040
    sw      ra, 0x003C(sp)
    sw      s0, 0x0020(sp)
    sw      s1, 0x0024(sp)
    sw      s2, 0x0028(sp)
    sw      s3, 0x002C(sp)
    sw      s4, 0x0030(sp)
    sw      s5, 0x0034(sp)
    or      s0, a0, r0
    or      s1, a1, r0
    or      s2, a2, r0
    or      s3, a3, r0
    beqz    s3, _range
    nop
    OS.read_word(write_allowed, t0)
    beqz    t0, _refuse
    nop
    _range:
    li      t0, CAPACITY
    sltu    t1, t0, s1
    bnez    t1, _refuse
    subu    t0, t0, s1
    sltu    t1, t0, s2
    bnez    t1, _refuse
    nop
    beqz    s2, _success
    nop
    // Existing RDRAM contract is8MiB. Check full RAM interval/overflow too.
    lui     t0, 0x8000
    sltu    t1, s0, t0
    bnez    t1, _refuse
    addu    t2, s0, s2
    sltu    t1, t2, s0
    bnez    t1, _refuse
    lui     t0, 0x8080
    sltu    t1, t0, t2
    bnez    t1, _refuse
    or      t0, s0, s1
    or      t0, t0, s2
    andi    t0, t0, 1
    bnez    t0, _refuse             // existing SRAM DMA requires even addresses/length
    nop
    _chunk:
    andi    t0, s1, 0x7FFF
    lli     t1, 0x8000
    subu    s4, t1, t0
    sltu    t1, s2, s4
    beqz    t1, _length
    nop
    or      s4, s2, r0
    _length:
    srl     s5, s1, 15
    sll     s5, s5, 18
    or      s5, s5, t0             // (bank<<18)|within-bank offset
    li      a0, NATIVE_HANDLE
    or      a1, s5, r0
    or      a2, s0, r0
    or      a3, s4, r0
    jal     NATIVE_COPY
    sw      s3, 0x0010(sp)
    addu    s0, s0, s4
    addu    s1, s1, s4
    subu    s2, s2, s4
    bnez    s2, _chunk
    nop
    _success:
    b       _return
    or      v0, r0, r0
    _refuse:
    addiu   v0, r0, -1
    _return:
    lw      s0, 0x0020(sp)
    lw      s1, 0x0024(sp)
    lw      s2, 0x0028(sp)
    lw      s3, 0x002C(sp)
    lw      s4, 0x0030(sp)
    lw      s5, 0x0034(sp)
    lw      ra, 0x003C(sp)
    jr      ra
    addiu   sp, sp, 0x0040
}

// Must run after Global DMA loads the custom image. Returns1 compatible,0
// genuinely blank whole96K,-1 incompatible. Unknown data NEVER triggers reset.
scope check_compatible_: {
    OS.save_registers()
    li      t0, WRITE_TARGET
    sw      r0, 0(t0)
    li      t0, write_allowed
    sw      r0, 0(t0)
    li      t0, save_mode
    addiu   t1, r0, -1
    sw      t1, 0(t0)
    li      t0, metadata
    sw      r0, 0(t0)
    sw      r0, 4(t0)
    sw      r0, 8(t0)
    sw      r0, 12(t0)
    li      a0, ADDRESS
    li      a1, metadata
    jal     bank_read_
    lli     a2, 0x10
    bnez    v0, _reject
    nop
    li      s0, metadata
    li      s1, mark_saved_.true
    lli     s2, 4
    _identity:
    lw      t0, 0(s0)
    lw      t1, 0(s1)
    bne     t0, t1, _check_blank
    addiu   s0, s0, 4
    addiu   s2, s2, -1
    bnez    s2, _identity
    addiu   s1, s1, 4
    b       _authorize
    lli     s6, 1
    _check_blank:
    li      s0, metadata
    lbu     s4, 0(s0)
    beqz    s4, _blank_header
    lli     t0, 0xFF
    beq     s4, t0, _blank_header
    lli     t0, 0xAA
    bne     s4, t0, _reject
    nop
    _blank_header:
    lli     s2, 0x10
    _header_byte:
    lbu     t0, 0(s0)
    bne     t0, s4, _reject
    addiu   s0, s0, 1
    addiu   s2, s2, -1
    bnez    s2, _header_byte
    nop
    // Uniform full-save blank detection, including native first0x5EC and both
    // extra banks. Prefill allows an absent/short emulator file to remain blank;
    // any actual differing byte is preserved and refuses all subsequent writes.
    or      s5, s4, r0
    sll     t0, s5, 8
    or      s5, s5, t0
    sll     t0, s5, 16
    or      s5, s5, t0
    or      s0, r0, r0
    _scan_chunk:
    li      t0, scratch
    lli     t1, 0x400
    _prefill:
    sw      s5, 0(t0)
    addiu   t1, t1, -1
    bnez    t1, _prefill
    addiu   t0, t0, 4
    or      a0, s0, r0
    li      a1, scratch
    jal     bank_read_
    lli     a2, 0x1000
    bnez    v0, _reject
    nop
    li      t0, scratch
    lli     t1, 0x1000
    _scan_byte:
    lbu     t2, 0(t0)
    bne     t2, s4, _reject
    addiu   t0, t0, 1
    addiu   t1, t1, -1
    bnez    t1, _scan_byte
    nop
    addiu   s0, s0, 0x1000
    li      t0, CAPACITY
    bne     s0, t0, _scan_chunk
    nop
    lli     s6, 0
    _authorize:
    li      t0, save_mode
    sw      s6, 0(t0)
    li      t0, write_allowed
    lli     t1, 1
    sw      t1, 0(t0)
    li      t0, WRITE_TARGET
    li      t1, bank_write_
    sw      t1, 0(t0)              // DATA update only; dispatcher instructions never change
    b       _return
    sw      s6, 8(sp)
    _reject:
    addiu   t0, r0, -1
    sw      t0, 8(sp)
    _return:
    OS.restore_registers()
    jr      ra
    nop
}
