// SRAM.asm (read/write fround by bit)
if !{defined __SRAM__} {
define __SRAM__()
print "included SRAM.asm\n"

// @ Description
// SRAM = Static RAM. This file controls saving/loading.

scope SRAM {
    // @ Description
    // Variable to hold current SRAM address.
    // SSB only used 0x0BDC bytes out of 0x8000 available.
    // But it's really just 0x5EC repeated twice.
    // We'll reclaim the second 0x5EC block.
    // Start aligned at 16 bytes - may not be necessary.
    variable address(0x05F0)
    constant ADDRESS(0x05F0)

    // @ Description
    // Constant to hold current revision. Increment this whenever:
    //  - A new stage is added
    //  - A new MIDI is added
    //  - A new toggle is added
    //  - The order of the toggles is changed
    constant REVISION(0x00F8)

    include "ExtraSRAM96.asm"

    // @ Description
    // Struct that holds information for a block of save data.
    macro block(size) {
        evaluate s({size})
        if {s} < 0x10 {
            evaluate s(0x10)
        }
        print "\nBlocking SRAM - size: 0x"; OS.print_hex({s}); print "\n"
        dw SRAM.address
        dw pc() + 0xC
        dw {s}
        dw 0 // padding so the data is 0x10 aligned
        fill {s}
        SRAM.address = SRAM.address + {s}
        // 16 byte align the next address - may not be necessary but let's do it anyway
        while (SRAM.address % 16) {
            SRAM.address = SRAM.address + 1
        }
        if (SRAM.address > SRAM.CAPACITY) {
            error "Banked SRAM96 logical layout exceeds 0x18000"
        }
    }

    // @ Description
    // Alters the save data method to only write to the first 0x5EC block
    OS.patch_start(0x0005000C, 0x800D462C)
    nop
    OS.patch_end()

    // @ Description
    // Alters the load data method to only read from the first 0x5EC block
    OS.patch_start(0x00050050, 0x800D4670)
    b       0x800D468C
    OS.patch_end()

    // @ Description
    // Allocates space for save info.
    //  - 0x0000 = has_saved: boolean indicating if the player has saved previously.
    //  - 0x0004 = revision_number: revision number, which will help determine if we should load previously saved data.
    save_info:; block(8)

    // @ Description
    // Function to marked has_saved as true.
    scope mark_saved_: {
        OS.read_word(write_allowed, t0)
        bnez    t0, _allowed
        nop
        jr      ra
        addiu   v0, r0, -1
        _allowed:
        addiu   sp, sp,-0x0018              // allocate stack space
        sw      a0, 0x0004(sp)              // ~
        sw      a1, 0x0008(sp)              // ~
        sw      a2, 0x000C(sp)              // ~
        sw      ra, 0x0014(sp)              // save registers

        li      a0, true                    // a0 - RAM source
        li      a1, ADDRESS                 // a1 - SRAM destination
        lli     a2, 0x0010                  // a2 - size
        jal     write_                      // write true to has_saved
        nop
        bnez    v0, _restore
        nop
        li      t0, save_mode
        lli     t1, 1
        sw      t1, 0(t0)
        _restore:
        lw      a0, 0x0004(sp)              // ~
        lw      a1, 0x0008(sp)              // ~
        lw      a2, 0x000C(sp)              // ~
        lw      ra, 0x0014(sp)              // restore registers
        addiu   sp, sp, 0x0018              // deallocate stack space
        jr      ra                          // return
        nop

        // Reading/writing only 0x8 bytes didn't work properly on console, so we do 0x10 instead
        true:
        dw OS.TRUE
        dw REVISION
        dw EXTRA_SRAM_LAYOUT_HI
        dw EXTRA_SRAM_LAYOUT_LO
    }

    // @ Description
    // Function to check if the user has saved
    // @ Returns
    // v0 - bool has_saved
    scope check_saved_: {
        j       check_compatible_
        nop
    }


    // @ Description
    // Read from SRAM (load)
    // @ Arguments
    // a0 - SRAM source
    // a1 - RAM destination
    // a2 - size
    constant read_(bank_read_)

    // @ Description
    // Read from SRAM wrapper
    // @ Arguments
    // a0 - address of block
    scope load_: {
        OS.read_word(write_allowed, t0)
        bnez    t0, _allowed
        nop
        jr      ra                         // keep compiled defaults on incompatible saves
        nop
        _allowed:
        addiu   sp, sp,-0x0018              // allocate stack space
        sw      a0, 0x0004(sp)              // ~
        sw      a1, 0x0008(sp)              // ~
        sw      a2, 0x000C(sp)              // ~
        sw      ra, 0x0010(sp)              // save registers

        lw      a1, 0x0004(a0)              // a1 - RAM destination
        lw      a2, 0x0008(a0)              // a2 - size
        lw      a0, 0x0000(a0)              // a0 = SRAM source
        jal     read_                       // read
        nop

        lw      a0, 0x0004(sp)              // ~
        lw      a1, 0x0008(sp)              // ~
        lw      a2, 0x000C(sp)              // ~
        lw      ra, 0x0010(sp)              // restore registers
        addiu   sp, sp, 0x0018              // deallocate stack space
        jr      ra                          // return
        nop
    }

    // @ Description
    // Write to SRAM (save)
    // @ Arguments
    // a0 - RAM source
    // a1 - SRAM destination
    // a2 - size
    constant write_(0x80002DE0)

    // @ Description
    // Save to SRAM wrapper
    // @ Arguments
    // a0 - address of block
    scope save_: {
        addiu   sp, sp,-0x0018              // allocate stack space
        sw      a0, 0x0004(sp)              // ~
        sw      a1, 0x0008(sp)              // ~
        sw      a2, 0x000C(sp)              // ~
        sw      ra, 0x0010(sp)              // save registers

        lw      a1, 0x0000(a0)              // a1 = SRAM destination
        lw      a2, 0x0008(a0)              // a2 - size
        lw      a0, 0x0004(a0)              // a0 - RAM source
        jal     write_                      // write
        nop

        lw      a0, 0x0004(sp)              // ~
        lw      a1, 0x0008(sp)              // ~
        lw      a2, 0x000C(sp)              // ~
        lw      ra, 0x0010(sp)              // restore registers
        addiu   sp, sp, 0x0018              // deallocate stack space
        jr      ra                          // return
        nop
    }

    // @ Description
    // Initializes SRAM
    scope initialize_: {
        addiu   sp, sp, -0x0010             // allocate stack space
        sw      a0, 0x0004(sp)              // save registers
        sw      ra, 0x0008(sp)              // ~

        li      a0, Character.EXTENDED_HIGH_SCORE_TABLE_BLOCK
        jal     SRAM.save_
        nop

        li      a0, Character.MULTIMAN_HIGH_SCORE_TABLE_BLOCK
        jal     SRAM.save_
        nop

        li      a0, Character.CRUEL_HIGH_SCORE_TABLE_BLOCK
        jal     SRAM.save_
        nop

        li      a0, Character.BONUS3_HIGH_SCORE_TABLE_BLOCK
        jal     SRAM.save_
        nop

        li      a0, Character.REMIX_1P_HIGH_SCORE_TABLE_BLOCK
        jal     SRAM.save_
        nop

        li      a0, Character.ALLSTAR_HIGH_SCORE_TABLE_BLOCK
        jal     SRAM.save_
        nop

        li      a0, Character.HRC_HIGH_SCORE_TABLE_BLOCK
        jal     SRAM.save_
        nop

        li      a0, Bonus.REMIX_BONUS_HIGH_SCORE_TABLE_BLOCK
        jal     SRAM.save_
        nop

        li      a0, Bonus.REMIX_BONUS3_HIGH_SCORE_TABLE_BLOCK
        jal     SRAM.save_
        nop

        jal     Toggles.save_               // export and persist all six toggle blocks
        nop

        jal     SRAM.mark_saved_            // commit identity only after every block
        nop

        lw      a0, 0x0004(sp)              // restore registers
        lw      ra, 0x0008(sp)              // ~
        jr      ra                          // return
        addiu   sp, sp, 0x0010              // deallocate stack space
    }
}

} // __SRAM__
