"""
Character portraits beyond one file.

A file can only address 0x3FFFC bytes (its pointer chain stores 16-bit word
offsets), so once 0A05.bin is full the portraits go into as many extra files
as needed. A portrait offset then carries its file in the upper bits:

    offset = (bank << 18) | offset_in_file      (bank 0 = 0A05.bin)

The screens that draw portraits load every extra file along with 0A05 and
turn an offset into an address with CharacterSelect.resolve_portrait_.
"""

BANK_SHIFT = 18

_ROUTINES = """\
    // @ Description
    // Portrait offset -> RAM address (see portrait_overflow.py).
    // v0 - portrait offset, v1 - base address of the file bank 0 offsets are in
    // Returns v0 = address. Clobbers v1 and at.
    scope resolve_portrait_: {
        srl     at, v0, __SHIFT__                  // at = bank
        beqz    at, _end                    // bank 0: v1 is already the base
        sll     at, at, 0x0002              // ~
        li      v1, portrait_bank_pointers - 4
        addu    v1, v1, at                  // ~
        lw      v1, 0x0000(v1)              // v1 = base address of the bank's file
        sll     v0, v0, 32 - __SHIFT__             // v0 = offset within the file
        srl     v0, v0, 32 - __SHIFT__             // ~
        _end:
        jr      ra
        addu    v0, v1, v0                  // v0 = address
    }

    // @ Description
    // Loads the extra portrait files. Call after loading File.CHARACTER_PORTRAITS.
    scope load_portrait_banks_: {
        addiu   sp, sp, -0x0020             // allocate stack space
        sw      ra, 0x0014(sp)              // save registers
        sw      s0, 0x0010(sp)              // ~

        lli     s0, 0x0000                  // s0 = offset in the tables
        _loop:
        li      a1, portrait_bank_ids
        addu    a1, a1, s0                  // ~
        lw      a0, 0x0000(a1)              // a0 = file id
        beqz    a0, _end                    // 0 terminates the list
        nop
        li      a1, portrait_bank_pointers
        jal     Render.load_file_
        addu    a1, a1, s0                  // a1 = where to store the file's address
        b       _loop
        addiu   s0, s0, 0x0004

        _end:
        lw      ra, 0x0014(sp)              // restore registers
        lw      s0, 0x0010(sp)              // ~
        jr      ra
        addiu   sp, sp, 0x0020              // deallocate stack space
    }

    portrait_bank_ids:
__IDS__
    dw 0x00000000                           // terminator
    portrait_bank_pointers:
__POINTERS__

"""

_LOAD = "Render.load_file(File.CHARACTER_PORTRAITS, Render.file_pointer_1)"


def _replace(path, old, new, comment=""):
    """Replace the one line holding `old` (matched on its code, plus a piece
    of its comment when the code alone is not unique) with the lines `new`."""
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    hits = [i for i, line in enumerate(lines)
            if line.split("//")[0].split() == old.split() and comment in line]
    if len(hits) != 1:
        raise ValueError(f"portrait overflow: expected one '{old}' in {path}, "
                         f"found {len(hits)}")
    indent = lines[hits[0]][:len(lines[hits[0]]) - len(lines[hits[0]].lstrip())]
    lines[hits[0]:hits[0] + 1] = [indent + line for line in new]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def _resolve(result, offset, base):
    return [f"or      v1, {base}, r0",
            "jal     CharacterSelect.resolve_portrait_",
            f"or      v0, {offset}, r0",
            f"or      {result}, v0, r0              // portrait address"]


def _load(line):
    return [line, "jal     CharacterSelect.load_portrait_banks_", "nop"]


def _patch_white_flash(path):
    """CharacterSelect.set_white_flash_texture is written over the game's own code,
    so it must not grow: the portrait offset is loaded in the jal's delay slot and
    the address stays in v0 until the next call."""
    _replace(path, "lw      t2, 0x0000(t2)", [], comment="t2 = portrait offset")
    _replace(path, "OS.read_word(Render.file_pointer_1, a1)",
             ["OS.read_word(Render.file_pointer_1, v1) // v1 = base address of character portraits file"],
             comment="character portraits file")
    _replace(path, "or      a1, t1, r0", ["or      v1, t1, r0              // v1 = base address of character images file"])
    _replace(path, "addu    a1, a1, t2", ["jal     CharacterSelect.resolve_portrait_",
                                          "lw      v0, 0x0000(t2)          // v0 = portrait offset"])
    _replace(path, "addiu   a1, a1, 0x0C60 - 0x0860", ["addiu   v0, v0, 0x0C60 - 0x0860"])
    _replace(path, "addiu   a1, a1, 0x0860", ["addiu   a1, v0, 0x0860          // a1 = flash portrait image footer address"])


def apply_portrait_overflow_patches(names):
    """names: File.<NAME> of the extra portrait files, in bank order."""
    select = "src/CharacterSelect.asm"
    routines = (_ROUTINES
                .replace("__SHIFT__", str(BANK_SHIFT))
                .replace("__IDS__", "\n".join(f"    dw File.{n}" for n in names))
                .replace("__POINTERS__", "\n".join("    dw 0x00000000" for _ in names)))
    anchor = "scope portrait_offsets: {"
    _replace(select, anchor, routines.split("\n") + [anchor])

    # character select: portraits, white flash
    _replace(select, "addu    a2, s3, a2", _resolve("a2", "a2", "s3"))
    _patch_white_flash(select)
    _replace(select, _LOAD, _load(_LOAD))

    # 12 character battle: load, portrait refresh
    twelve = "src/TwelveCharBattle.asm"
    _replace(twelve, "addu    t1, t2, t1", _resolve("t1", "t1", "t2"),
             comment="portrait image footer")
    _replace(twelve, _LOAD, _load(_LOAD))

    # All-Star rest area
    single = "src/SinglePlayerModes.asm"
    _replace(single, "addu    a2, a2, t3", _resolve("a2", "t3", "a2"))
    with open(single, encoding="utf-8") as f:
        text = f.read()
    head = "scope rest_area_setup: {"
    start = text.index(head)
    at = text.index("sw      ra, 0x0014(sp)", start)
    end = text.index("\n", at) + 1
    text = (text[:end] + "        jal     CharacterSelect.load_portrait_banks_\n"
            "        nop\n" + text[end:])
    with open(single, "w", encoding="utf-8") as f:
        f.write(text)
