// SRAMPacking.asm
if !{defined __SRAM_PACKING__} {
define __SRAM_PACKING__()
print "included SRAMPacking.asm\n"

include "Hook.asm"

// @ Description
// Packs the high scores and player tags when they are saved. With +Extra's characters, they take more than
// the 0x8000 bytes of SRAM otherwise, and the stage editor needs room too.
// Code that uses the data doesn't notice: SRAM.save_ and SRAM.load_ convert it.
//
// Remix's SRAM blocks (see SRAM.block) start with a header: SRAM address, RAM address, size and an unused word,
// which is now the format routine, or 0 if the block isn't packed. This file gives the blocks new addresses and
// sizes in SRAM. They stay where they are in RAM.

scope SRAMPacking {
    // @ Description
    // Number of characters that can have high scores. PLACEHOLDER, NONE and SANDBAG can't be selected, so they
    // aren't saved (see skip_character). BOSS can be, with a full list of player tags.
    constant NUM_RECORDS(Character.NUM_CHARACTERS - 3)
    constant TAGS_SIZE({Toggles.MAX_TAGS} * 20) // 20 characters per tag

    // // // // // // // // // // // //
    //            PACKING            //
    // // // // // // // // // // // //

    // Records are stored as a stream of bits in which every value only takes up as much as it can need.
    // A format routine goes through a table and passes each value to bits_, which stores it when saving and
    // returns the stored one when loading. As the same routine does both, the two can't get out of step.
    //
    // Registers during packing:
    // s0 - address of the current byte in the buffer
    // s1 - number of unused bits in it
    // s2 - end of the buffer
    // s3 - TRUE if loading, FALSE if saving
    // s4 - next SRAM address
    // s5 - number of bytes left to transfer
    // s6 - address in the table (format routine)
    // s7 - character id (format routine)
    // s8 - free for the format routine
    //
    // Don't use mult or div: load_extended_high_score_table_ keeps a value in LO during loading.

    // @ Description
    // Size of each transfer
    constant PACK_BUFFER_SIZE(0x400)

    // @ Description
    // Default time, one hour. Better times are saved as they are, and if there is none, the number of targets
    // or platforms (up to 15) is added to this.
    constant NO_TIME(0x00034BC0)

    // @ Description
    // Number of bits per value. What doesn't fit is saved as the highest value that does.
    constant BITS_BTX(18)                   // NO_TIME + 15
    constant BITS_SCORE(27)                 // 134217727, 8 digits are displayed
    constant BITS_BONUSES(11)               // 2047, each of up to 14 stages has 64
    constant BITS_DIFFICULTY(3)             // 0 - 5
    constant BITS_COMPLETE(1)
    constant BITS_KOS(17)                   // 131071, 5 digits are displayed
    constant BITS_FEET(24)                  // 16777215, 7 digits are displayed
    constant BITS_RTTF(19)                  // 145 minutes, 2 digits are displayed
    constant BITS_TAG_CHAR(7)

    // @ Description
    // Number of bits per 1P record
    constant BITS_1P(BITS_SCORE + BITS_BONUSES + BITS_DIFFICULTY + BITS_COMPLETE)
    constant BITS_1P_EXTENDED(BITS_1P + BITS_BTX + BITS_BTX)

    // @ Description
    // Goes to the given label if the character in s7 can't have records, see NUM_RECORDS
    macro skip_character(label) {
        lli     at, Character.id.PLACEHOLDER
        beq     s7, at, {label}
        lli     at, Character.id.NONE
        beq     s7, at, {label}
        lli     at, Character.id.SANDBAG
        beq     s7, at, {label}
        nop
    }

    // @ Description
    // Saves or loads a packed block
    // @ Arguments
    // a0 - address of block
    // a1 - TRUE to load, FALSE to save
    // Preserves the temporary registers it uses, as some callers restore theirs before they save.
    scope pack_: {
        addiu   sp, sp,-0x0058              // allocate stack space
        sw      s0, 0x0010(sp)              // ~
        sw      s1, 0x0014(sp)              // ~
        sw      s2, 0x0018(sp)              // ~
        sw      s3, 0x001C(sp)              // ~
        sw      s4, 0x0020(sp)              // ~
        sw      s5, 0x0024(sp)              // ~
        sw      s6, 0x0028(sp)              // ~
        sw      s7, 0x002C(sp)              // ~
        sw      s8, 0x0030(sp)              // ~
        sw      ra, 0x0034(sp)              // ~
        sw      t0, 0x003C(sp)              // ~
        sw      t1, 0x0040(sp)              // ~
        sw      t2, 0x0044(sp)              // ~
        sw      t3, 0x0048(sp)              // ~
        sw      v0, 0x004C(sp)              // ~
        sw      v1, 0x0050(sp)              // save registers

        lw      s4, 0x0000(a0)              // s4 = SRAM address
        lw      s6, 0x0004(a0)              // s6 = RAM address
        lw      s5, 0x0008(a0)              // s5 = size in SRAM
        lw      t0, 0x000C(a0)              // ~
        sw      t0, 0x0038(sp)              // save format routine
        or      s3, a1, r0                  // s3 = TRUE if loading
        li      s2, pack_buffer + PACK_BUFFER_SIZE // s2 = end of buffer

        bnez    s3, _format                 // if loading, make it look like the buffer has been read to the end
        addiu   s0, s2, -0x0001             // so that the first value fetches some data

        jal     clear_buffer_               // if saving, start with an empty buffer
        nop

        _format:
        lw      t0, 0x0038(sp)              // t0 = format routine
        sltiu   s1, s3, 0x0001              // s1 = 1 if saving, 0 if loading
        jalr    t0                          // save or load everything
        sll     s1, s1, 0x0003              // s1 = 8 if saving, 0 if loading

        bnez    s3, _end                    // if loading, done
        nop
        beqz    s5, _end                    // if saving, write what is left
        nop
        jal     next_buffer_
        nop

        _end:
        lw      s0, 0x0010(sp)              // ~
        lw      s1, 0x0014(sp)              // ~
        lw      s2, 0x0018(sp)              // ~
        lw      s3, 0x001C(sp)              // ~
        lw      s4, 0x0020(sp)              // ~
        lw      s5, 0x0024(sp)              // ~
        lw      s6, 0x0028(sp)              // ~
        lw      s7, 0x002C(sp)              // ~
        lw      s8, 0x0030(sp)              // ~
        lw      ra, 0x0034(sp)              // ~
        lw      t0, 0x003C(sp)              // ~
        lw      t1, 0x0040(sp)              // ~
        lw      t2, 0x0044(sp)              // ~
        lw      t3, 0x0048(sp)              // ~
        lw      v0, 0x004C(sp)              // ~
        lw      v1, 0x0050(sp)              // restore registers
        jr      ra                          // return
        addiu   sp, sp, 0x0058              // deallocate stack space
    }

    // @ Description
    // Zeroes the buffer and goes back to its start
    scope clear_buffer_: {
        addiu   s0, s2, -PACK_BUFFER_SIZE   // s0 = start of buffer
        or      t0, s0, r0                  // t0 = address to clear
        _loop:
        sw      r0, 0x0000(t0)              // ~
        sw      r0, 0x0004(t0)              // clear
        addiu   t0, t0, 0x0008              // increment address
        bne     t0, s2, _loop               // loop until the end
        nop
        jr      ra                          // return
        nop
    }

    // @ Description
    // Writes the buffer when saving, fills it when loading
    // Preserves a0, a1, v0 and v1.
    scope next_buffer_: {
        addiu   sp, sp,-0x0028              // allocate stack space
        sw      a0, 0x0010(sp)              // ~
        sw      a1, 0x0014(sp)              // ~
        sw      v0, 0x0018(sp)              // ~
        sw      v1, 0x001C(sp)              // ~
        sw      ra, 0x0020(sp)              // save registers

        // never go past the end of the block
        lli     a2, PACK_BUFFER_SIZE        // a2 - size
        sltu    at, s5, a2                  // ~
        bnezl   at, pc() + 8                // if less than that is left, use what is left
        or      a2, s5, r0                  // ~
        beqz    a2, _clear                  // if nothing is left, skip
        subu    s5, s5, a2                  // s5 = bytes left after this

        bnez    s3, _load
        nop

        addiu   a0, s2, -PACK_BUFFER_SIZE   // a0 - RAM source
        or      a1, s4, r0                  // a1 - SRAM destination
        jal     SRAM.write_                      // write buffer
        addu    s4, s4, a2                  // s4 = next SRAM address

        _clear:
        jal     clear_buffer_
        nop
        b       _end
        nop

        _load:
        or      a0, s4, r0                  // a0 - SRAM source
        addiu   a1, s2, -PACK_BUFFER_SIZE   // a1 - RAM destination
        jal     SRAM.read_                       // fill buffer
        addu    s4, s4, a2                  // s4 = next SRAM address
        addiu   s0, s2, -PACK_BUFFER_SIZE   // s0 = start of buffer

        _end:
        lw      a0, 0x0010(sp)              // ~
        lw      a1, 0x0014(sp)              // ~
        lw      v0, 0x0018(sp)              // ~
        lw      v1, 0x001C(sp)              // ~
        lw      ra, 0x0020(sp)              // restore registers
        jr      ra                          // return
        addiu   sp, sp, 0x0028              // deallocate stack space
    }

    // @ Description
    // Saves or loads one value. Preserves a0.
    // @ Arguments
    // v0 - value to save, ignored when loading
    // a1 - number of bits, up to 31
    // @ Returns
    // v0 - value as saved or loaded
    scope bits_: {
        addiu   sp, sp,-0x0018              // allocate stack space
        sw      ra, 0x0010(sp)              // save registers

        bnez    s3, _loop                   // if loading, skip
        or      v1, r0, r0                  // v1 = value loaded so far

        lli     t0, 0x0001                  // ~
        sllv    t0, t0, a1                  // ~
        addiu   t0, t0, -0x0001             // t0 = highest value that fits
        sltu    at, t0, v0                  // ~
        bnezl   at, pc() + 8                // if the value is higher, use the highest
        or      v0, t0, r0                  // ~

        _loop:
        bnez    s1, _part                   // if there are unused bits in this byte, use them
        nop
        addiu   s0, s0, 0x0001              // s0 = next byte
        bne     s0, s2, _part               // if at the end of the buffer, get the next one
        lli     s1, 0x0008                  // s1 = 8 unused bits
        jal     next_buffer_
        nop

        _part:
        // each time, transfer the bits that fit in the current byte, highest first
        sltu    at, s1, a1                  // ~
        or      t0, a1, r0                  // ~
        bnezl   at, pc() + 8                // ~
        or      t0, s1, r0                  // t0 = bits this time = min(bits left, unused bits)
        subu    a1, a1, t0                  // a1 = bits left after this
        subu    s1, s1, t0                  // s1 = unused bits after this
        lli     t1, 0x0001                  // ~
        sllv    t1, t1, t0                  // ~
        addiu   t1, t1, -0x0001             // t1 = mask
        bnez    s3, _load
        lbu     t2, 0x0000(s0)              // t2 = current byte

        srlv    t3, v0, a1                  // ~
        and     t3, t3, t1                  // t3 = part of value
        sllv    t3, t3, s1                  // ~
        or      t2, t2, t3                  // ~
        b       _next
        sb      t2, 0x0000(s0)              // update byte

        _load:
        srlv    t2, t2, s1                  // ~
        and     t2, t2, t1                  // t2 = part of value
        sllv    v1, v1, t0                  // ~
        or      v1, v1, t2                  // v1 = value loaded so far

        _next:
        bnez    a1, _loop                   // loop if there are bits left
        nop

        bnezl   s3, pc() + 8                // if loading, return loaded value
        or      v0, v1, r0                  // ~

        lw      ra, 0x0010(sp)              // restore registers
        jr      ra                          // return
        addiu   sp, sp, 0x0018              // deallocate stack space
    }

    // @ Description
    // Saves or loads the score, number of bonuses, difficulty and completion of a 1P record at s6.
    // The number of continues at 0x0004 is written by the game but never read, so it isn't kept.
    scope record_1p_: {
        addiu   sp, sp,-0x0018              // allocate stack space
        sw      ra, 0x0010(sp)              // save registers

        lw      v0, 0x0000(s6)              // v0 = high score
        jal     bits_
        lli     a1, BITS_SCORE              // a1 = bits
        sw      v0, 0x0000(s6)              // update high score

        lw      v0, 0x0008(s6)              // v0 = number of bonuses
        jal     bits_
        lli     a1, BITS_BONUSES            // a1 = bits
        sw      v0, 0x0008(s6)              // update number of bonuses

        lbu     v0, 0x000C(s6)              // v0 = difficulty
        jal     bits_
        lli     a1, BITS_DIFFICULTY         // a1 = bits
        sb      v0, 0x000C(s6)              // update difficulty

        lbu     v0, 0x001D(s6)              // v0 = TRUE if completed
        jal     bits_
        lli     a1, BITS_COMPLETE           // a1 = bits
        sb      v0, 0x001D(s6)              // update completion

        lw      ra, 0x0010(sp)              // restore registers
        jr      ra                          // return
        addiu   sp, sp, 0x0018              // deallocate stack space
    }

    // @ Description
    // Saves or loads the best time and count for targets or platforms in a 1P record
    // @ Arguments
    // a0 - address of time, followed by count
    scope record_btx_: {
        addiu   sp, sp,-0x0018              // allocate stack space
        sw      ra, 0x0010(sp)              // save registers

        lw      v0, 0x0000(a0)              // v0 = time
        li      t0, NO_TIME                 // t0 = default time
        beqz    v0, _count                  // if the time was never initialized, there is none
        sltu    at, v0, t0                  // at = 1 if there is a time
        bnez    at, _bits                   // if there is a time, all were hit, so save only that
        nop
        _count:
        lbu     v0, 0x0004(a0)              // v0 = count
        addu    v0, v0, t0                  // otherwise save the count

        _bits:
        jal     bits_
        lli     a1, BITS_BTX                // a1 = bits

        li      t0, NO_TIME                 // t0 = default time
        sltu    at, v0, t0                  // at = 1 if there is a time
        bnez    at, _end                    // if so, all were hit
        lli     t1, 0x000A                  // t1 = 10
        subu    t1, v0, t0                  // otherwise, t1 = count
        or      v0, t0, r0                  // v0 = default time

        _end:
        sw      v0, 0x0000(a0)              // update time
        sb      t1, 0x0004(a0)              // update count

        lw      ra, 0x0010(sp)              // restore registers
        jr      ra                          // return
        addiu   sp, sp, 0x0018              // deallocate stack space
    }

    // @ Description
    // Format of the 1P high scores of characters after the original twelve
    scope format_1p_extended_: {
        addiu   sp, sp,-0x0018              // allocate stack space
        sw      ra, 0x0010(sp)              // save registers
        lli     s7, Character.id.BOSS       // s7 = first character

        _loop:
        skip_character(_next)
        jal     record_1p_
        nop
        jal     record_btx_                 // targets
        addiu   a0, s6, 0x0010              // a0 = address of time
        jal     record_btx_                 // platforms
        addiu   a0, s6, 0x0018              // a0 = address of time

        _next:
        addiu   s7, s7, 0x0001              // s7 = next character
        sltiu   at, s7, Character.NUM_CHARACTERS
        bnez    at, _loop                   // loop over all characters
        addiu   s6, s6, 0x0020              // s6 = next record

        lw      ra, 0x0010(sp)              // restore registers
        jr      ra                          // return
        addiu   sp, sp, 0x0018              // deallocate stack space
    }

    // @ Description
    // Format of the Remix 1P and All-Star high scores, which have no targets and platforms
    scope format_1p_: {
        addiu   sp, sp,-0x0018              // allocate stack space
        sw      ra, 0x0010(sp)              // save registers
        lli     s7, 0x0000                  // s7 = first character

        _loop:
        skip_character(_next)
        jal     record_1p_
        nop

        _next:
        addiu   s7, s7, 0x0001              // s7 = next character
        sltiu   at, s7, Character.NUM_CHARACTERS
        bnez    at, _loop                   // loop over all characters
        addiu   s6, s6, 0x0020              // s6 = next record

        lw      ra, 0x0010(sp)              // restore registers
        jr      ra                          // return
        addiu   sp, sp, 0x0018              // deallocate stack space
    }

    // @ Description
    // Formats of tables with a word per character
    scope format_words_: {
        kos:
        b       _begin
        lli     s8, BITS_KOS                // s8 = bits
        feet:
        b       _begin
        lli     s8, BITS_FEET               // s8 = bits
        rttf:
        lli     s8, BITS_RTTF               // s8 = bits

        _begin:
        addiu   sp, sp,-0x0018              // allocate stack space
        sw      ra, 0x0010(sp)              // save registers
        lli     s7, 0x0000                  // s7 = first character

        _loop:
        skip_character(_next)
        lw      v0, 0x0000(s6)              // v0 = value
        jal     bits_
        or      a1, s8, r0                  // a1 = bits
        sw      v0, 0x0000(s6)              // update value

        _next:
        addiu   s7, s7, 0x0001              // s7 = next character
        sltiu   at, s7, Character.NUM_CHARACTERS
        bnez    at, _loop                   // loop over all characters
        addiu   s6, s6, 0x0004              // s6 = next value

        lw      ra, 0x0010(sp)              // restore registers
        jr      ra                          // return
        addiu   sp, sp, 0x0018              // deallocate stack space
    }

    // @ Description
    // Format of the Remix bonus stage high scores (see Bonus.remix_bonus_high_score_table)
    scope format_bonus_: {
        addiu   sp, sp,-0x0018              // allocate stack space
        sw      ra, 0x0010(sp)              // save registers
        lli     s8, Bonus.NUM_BONUS_STAGES  // s8 = stages left

        _stage_loop:
        lli     s7, 0x0000                  // s7 = first character

        _loop:
        skip_character(_next)
        jal     record_remix_btx_           // targets
        or      a0, s6, r0                  // a0 = address of record
        jal     record_remix_btx_           // platforms
        addiu   a0, s6, 0x0003              // a0 = address of record

        _next:
        addiu   s7, s7, 0x0001              // s7 = next character
        sltiu   at, s7, Character.NUM_CHARACTERS
        bnez    at, _loop                   // loop over all characters
        addiu   s6, s6, 0x0006              // s6 = next records

        addiu   s8, s8, -0x0001             // s8 = stages left
        bnez    s8, _stage_loop             // loop over all stages
        nop

        lw      ra, 0x0010(sp)              // restore registers
        jr      ra                          // return
        addiu   sp, sp, 0x0018              // deallocate stack space
    }

    // @ Description
    // Saves or loads one of the 3 byte records of Bonus.remix_bonus_high_score_table:
    // either a time, or 0x0A and the count
    // @ Arguments
    // a0 - address of record
    scope record_remix_btx_: {
        addiu   sp, sp,-0x0018              // allocate stack space
        sw      ra, 0x0010(sp)              // save registers

        lbu     v0, 0x0000(a0)              // v0 = first byte
        lbu     t1, 0x0001(a0)              // t1 = second byte, count if there is no time
        lbu     t2, 0x0002(a0)              // t2 = third byte
        lli     at, 0x000A                  // at = first byte if there is no time
        li      t0, NO_TIME                 // t0 = default time
        beql    v0, at, _bits               // if there is no time, save the count
        addu    v0, t0, t1                  // v0 = default time + count

        sll     v0, v0, 0x0010              // ~
        sll     t1, t1, 0x0008              // ~
        or      v0, v0, t1                  // ~
        or      v0, v0, t2                  // v0 = time

        _bits:
        jal     bits_
        lli     a1, BITS_BTX                // a1 = bits

        li      t0, NO_TIME                 // t0 = default time
        sltu    at, v0, t0                  // at = 1 if there is a time
        bnez    at, _time
        nop

        subu    v0, v0, t0                  // v0 = count
        sll     v0, v0, 0x0008              // v0 = second byte = count, third byte = 0
        lui     at, 0x000A                  // ~
        or      v0, v0, at                  // first byte = 0x0A

        _time:
        sb      v0, 0x0002(a0)              // update third byte
        srl     v0, v0, 0x0008              // ~
        sb      v0, 0x0001(a0)              // update second byte
        srl     v0, v0, 0x0008              // ~
        sb      v0, 0x0000(a0)              // update first byte

        lw      ra, 0x0010(sp)              // restore registers
        jr      ra                          // return
        addiu   sp, sp, 0x0018              // deallocate stack space
    }

    // @ Description
    // Format of the player tags. Their characters go from 0x20 to 0x80, saved as 1 to 0x61, and 0 is the end.
    scope format_tags_: {
        addiu   sp, sp,-0x0018              // allocate stack space
        sw      ra, 0x0010(sp)              // save registers
        addiu   s7, s6, TAGS_SIZE   // s7 = end of tags

        _loop:
        lbu     v0, 0x0000(s6)              // v0 = character
        bnezl   v0, pc() + 8                // ~
        addiu   v0, v0, -0x001F             // v0 = character as saved
        jal     bits_
        lli     a1, BITS_TAG_CHAR           // a1 = bits
        bnezl   v0, pc() + 8                // ~
        addiu   v0, v0, 0x001F              // v0 = character
        sb      v0, 0x0000(s6)              // update character
        addiu   s6, s6, 0x0001              // s6 = next character
        bne     s6, s7, _loop               // loop over all characters of all tags
        nop

        lw      ra, 0x0010(sp)              // restore registers
        jr      ra                          // return
        addiu   sp, sp, 0x0018              // deallocate stack space
    }

    // @ Description
    // Packed data on its way to or from SRAM. Aligned to cache lines, which the transfer needs.
    OS.align(16)
    pack_buffer:
    fill PACK_BUFFER_SIZE

    // // // // // // // // // // // //
    //            BLOCKS             //
    // // // // // // // // // // // //

    // Where Remix put the first block that gets packed, after SRAM.save_info and the toggles
    variable old_address(0x05F0 + 0x10 + (Toggles.block_tags - Toggles.block_remix) - (5 * 0x10))
    variable address(old_address)

    // @ Description
    // Packs a block. Must be called for all blocks from the first packed one on, in order
    // @ Arguments
    // block - address of the block
    // size - size in RAM
    // bits - size in SRAM, in bits. Must be what the format routine goes through
    // format - format routine
    macro pack_block(block, size, bits, format) {
        evaluate s((({bits}) + 127) / 128 * 16)
        Hook.start({block})
        dw SRAMPacking.address
        dw {block} + 0x10
        dw {s}
        dw {format}
        OS.patch_end()
        SRAMPacking.address = SRAMPacking.address + {s}
        SRAMPacking.old_address = SRAMPacking.old_address + ((({size}) + 15) / 16 * 16)
    }

    pack_block(Toggles.block_tags, TAGS_SIZE, TAGS_SIZE * BITS_TAG_CHAR, format_tags_)
    pack_block(Character.EXTENDED_HIGH_SCORE_TABLE_BLOCK, (Character.NUM_CHARACTERS - 12) * 0x20, (NUM_RECORDS - 12) * BITS_1P_EXTENDED, format_1p_extended_)
    pack_block(Character.REMIX_1P_HIGH_SCORE_TABLE_BLOCK, Character.NUM_CHARACTERS * 0x20, NUM_RECORDS * BITS_1P, format_1p_)
    pack_block(Character.ALLSTAR_HIGH_SCORE_TABLE_BLOCK, Character.NUM_CHARACTERS * 0x20, NUM_RECORDS * BITS_1P, format_1p_)
    pack_block(Character.MULTIMAN_HIGH_SCORE_TABLE_BLOCK, Character.NUM_CHARACTERS * 0x4, NUM_RECORDS * BITS_KOS, format_words_.kos)
    pack_block(Character.CRUEL_HIGH_SCORE_TABLE_BLOCK, Character.NUM_CHARACTERS * 0x4, NUM_RECORDS * BITS_KOS, format_words_.kos)
    pack_block(Character.BONUS3_HIGH_SCORE_TABLE_BLOCK, Character.NUM_CHARACTERS * 0x4, NUM_RECORDS * BITS_RTTF, format_words_.rttf)
    pack_block(Character.HRC_HIGH_SCORE_TABLE_BLOCK, Character.NUM_CHARACTERS * 0x4, NUM_RECORDS * BITS_FEET, format_words_.feet)
    pack_block(Bonus.REMIX_BONUS_HIGH_SCORE_TABLE_BLOCK, Bonus.NUM_BONUS_STAGES * Character.NUM_CHARACTERS * 0x6, Bonus.NUM_BONUS_STAGES * NUM_RECORDS * 2 * BITS_BTX, format_bonus_)
    pack_block(Bonus.REMIX_BONUS3_HIGH_SCORE_TABLE_BLOCK, Character.NUM_CHARACTERS * 0x4, NUM_RECORDS * BITS_RTTF, format_words_.rttf)

    // the blocks above must be all there are, or the others would be overwritten
    if old_address != SRAM.address {
        error "SRAMPacking: the SRAM blocks aren't the ones listed here. Add the new ones"
    }
    SRAM.address = address
    print "SRAMPacking: packed 0x"; OS.print_hex(old_address); print " bytes of SRAM to 0x"; OS.print_hex(address); print "\n"
    if address > 0x8000 {
        error "SRAMPacking: not enough SRAM, even packed"
    }

    // // // // // // // // // // // //
    //             HOOKS             //
    // // // // // // // // // // // //

    // @ Description
    // Marks the layout of the save as a whole. It keeps saves apart from those of builds from before the high
    // scores were packed, whatever their revision. Raise it when a format above changes.
    constant LAYOUT(0x0100)
    // The records' positions depend on the content, so the revision does too: a save from a build with other
    // characters, bonus stages, tags or settings is reset instead of being read at the wrong places
    constant REVISION((SRAM.REVISION ^ LAYOUT ^ (Character.NUM_CHARACTERS * 0x09E5) ^ (Bonus.NUM_BONUS_STAGES * 0x3B1) ^ (old_address * 7) ^ address) & 0xFFFF)
    Hook.start(SRAM.mark_saved_.true + 0x4)
    dw      REVISION
    OS.patch_end()
    Hook.expect(SRAM.check_saved_, SRAM.check_saved_._end, 0x54)
    Hook.start(SRAM.check_saved_ + 0x3C)
    lli     a0, REVISION
    OS.patch_end()

    // @ Description
    // Body of load_ and save_
    // @ Arguments
    // routine - SRAM.read_ or SRAM.write_
    // source, destination - offsets in the block's header
    // loading - OS.TRUE or OS.FALSE
    macro transfer(routine, destination, source, loading) {
        addiu   sp, sp,-0x0028              // allocate stack space
        sw      a0, 0x0014(sp)              // ~
        sw      a1, 0x0018(sp)              // ~
        sw      a2, 0x001C(sp)              // ~
        sw      ra, 0x0020(sp)              // save registers

        lw      a1, 0x000C(a0)              // a1 = format routine, 0 if not packed
        beqz    a1, _direct                 // if not packed, transfer directly
        nop
        jal     pack_                       // otherwise, pack or unpack
        lli     a1, {loading}               // a1 = loading
        b       _end
        nop

        _direct:
        lw      a1, {destination}(a0)       // a1 - destination
        lw      a2, 0x0008(a0)              // a2 - size
        jal     {routine}
        lw      a0, {source}(a0)            // a0 - source

        _end:
        lw      a0, 0x0014(sp)              // ~
        lw      a1, 0x0018(sp)              // ~
        lw      a2, 0x001C(sp)              // ~
        lw      ra, 0x0020(sp)              // restore registers
        jr      ra                          // return
        addiu   sp, sp, 0x0028              // deallocate stack space
    }

    // @ Description
    // Replaces SRAM.load_
    // @ Arguments
    // a0 - address of block
    Hook.start(SRAM.load_)
    j       load_
    nop
    OS.patch_end()
    scope load_: {
        transfer(SRAM.read_, 0x0004, 0x0000, OS.TRUE)
    }

    // @ Description
    // Replaces SRAM.save_
    // @ Arguments
    // a0 - address of block
    Hook.start(SRAM.save_)
    j       save_
    nop
    OS.patch_end()
    scope save_: {
        transfer(SRAM.write_, 0x0000, 0x0004, OS.FALSE)
    }

    // @ Description
    // Saves a block that Remix's SRAM.initialize_ forgets. Packed or not, it has to have valid contents
    scope initialize_: {
        Hook.expect(SRAM.save_, SRAM.initialize_, 0x44)
        Hook.start(SRAM.initialize_ + 0x8C)
        jal     initialize_
        OS.patch_end()

        addiu   sp, sp, -0x0018             // allocate stack space
        sw      ra, 0x0014(sp)              // save registers
        li      a0, Bonus.REMIX_BONUS3_HIGH_SCORE_TABLE_BLOCK
        jal     SRAM.save_
        nop
        jal     SRAM.mark_saved_            // original line 1: mark save file present
        nop
        lw      ra, 0x0014(sp)              // restore registers
        jr      ra                          // return
        addiu   sp, sp, 0x0018              // deallocate stack space
    }
}

} // __SRAM_PACKING__
