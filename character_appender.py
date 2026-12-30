import lineinfile
import os
import struct
import sys
import shutil
import yaml
import re
import argparse
import hashlib
from pathlib import Path

from smashremix_extra.setup_check import check_setup

# Before the other imports: some of them read Smash Remix's source when loaded
if __name__ == "__main__":
    check_setup()

from smashremix_extra.image_appender import append_image, get_image_data, ImageMode
from smashremix_extra.constants import SMASHREMIX_PATH as smashremix_path, VARIANT_TYPES
from smashremix_extra.asm_util import add_to_scope, add_to_scope_on_empty, add_to_label, add_to_label_on_empty
from smashremix_extra.rom_util import extract_files
from smashremix_extra.smashremix.kirbyshared import kirby_shared
from smashremix_extra.character.kirby_hat import kirby_hats
from smashremix_extra.logger import logger
from smashremix_extra import file_manager
from smashremix_extra import buildlog
from smashremix_extra.character.processor import CharacterProcessor
from smashremix_extra.character.bio_overflow import apply_bio_overflow_patches, write_bio_overflow_asm
from smashremix_extra.stage.processor import StageProcessor
from smashremix_extra.stage import rom_displaylists
from smashremix_extra.extra_import.processor import ExtraImportProcessor, EXTRA_IMPORTS_ASM
from smashremix_extra.item.processor import ItemProcessor, EXTRA_ITEMS_ASM
from smashremix_extra.audio.processor import AudioProcessor
from smashremix_extra.gfx.processor import GFXProcessor
from smashremix_extra.injector import ROMInjector, MODIFIED_FILES
from smashremix_extra import options
from smashremix_extra.hex_util import human_size
from smashremix_extra import cache
from smashremix_extra.character.gen_victory_image import (
    generate_blank_victory_image, remix_victory_image_ids, decode_clear_sprite,
    _build_sprite, build_clear_sprite, clear_sprite_offset, SPLASH_FILE_IDS)


# Replace Character.asm's REMIX_1P / ALLSTAR SRAM.block lines: RAM keeps 32-byte
# records, SRAM gets 16 (see rec_pack_ in BONUS_PACKED_BLOCK_ASM).
ONEP_PACKED_BLOCK_ASM = """\
    {name}_HIGH_SCORE_TABLE_BLOCK:
    dw      SRAM.address
    dw      pc() + 0xC
    dw      NUM_CHARACTERS * 0x10
    dw      0
    fill    NUM_CHARACTERS * 0x20
    SRAM.address = SRAM.address + (NUM_CHARACTERS * 0x10)"""

# Replaces Bonus.asm's REMIX_BONUS_HIGH_SCORE_TABLE_BLOCK line; see
# CharacterAppender._patch_bonus_sram_packing(). Same block header as
# SRAM.block(), but the RAM table keeps 6-byte entries while SRAM gets 5.
BONUS_PACKED_BLOCK_ASM = """\
    constant BONUS_ENTRIES(NUM_BONUS_STAGES * Character.NUM_CHARACTERS)
    constant BONUS_PACKED_SIZE(((BONUS_ENTRIES * 5 + 0xF) / 0x10) * 0x10)
    REMIX_BONUS_HIGH_SCORE_TABLE_BLOCK:
    dw      SRAM.address
    dw      pc() + 0xC
    dw      BONUS_PACKED_SIZE
    dw      0
    fill    BONUS_ENTRIES * 6
    SRAM.address = SRAM.address + BONUS_PACKED_SIZE
    OS.align(4)

    // @ Description
    // SRAM.write_ wrapper: packed tables (Remix Bonus, Remix 1P, All-Star) are packed in
    // place, written, then unpacked again; everything else is a plain write.
    // a0 - RAM source, a1 - SRAM destination, a2 - size
    scope sram_write_packed_: {
        li      t0, remix_bonus_high_score_table
        beq     a0, t0, _packed
        lli     t1, 0x0000                  // t1 = 0: Bonus layout
        li      t0, Character.REMIX_1P_HIGH_SCORE_TABLE
        beq     a0, t0, _packed
        lli     t1, 0x0001                  // t1 = 1: 1P record layout
        li      t0, Character.ALLSTAR_HIGH_SCORE_TABLE
        beq     a0, t0, _packed
        nop
        j       SRAM.write_                 // not a packed table: plain write
        nop

        _packed:
        addiu   sp, sp, -0x0020             // allocate stack space
        sw      ra, 0x0014(sp)              // save registers
        sw      a0, 0x0004(sp)              // ~
        sw      a1, 0x0008(sp)              // ~
        sw      a2, 0x000C(sp)              // ~
        jal     pack_table_                 // a0 = table, t1 = layout
        sw      t1, 0x0010(sp)              // ~
        lw      a0, 0x0004(sp)              // restore arguments
        lw      a1, 0x0008(sp)              // ~
        jal     SRAM.write_
        lw      a2, 0x000C(sp)              // ~
        lw      a0, 0x0004(sp)              // a0 = table
        jal     unpack_table_               // restore the RAM layout
        lw      t1, 0x0010(sp)              // t1 = layout
        lw      ra, 0x0014(sp)              // restore registers
        jr      ra
        addiu   sp, sp, 0x0020              // deallocate stack space
    }

    // @ Description
    // SRAM.read_ wrapper: packed tables are unpacked in place after reading.
    // a0 - SRAM source, a1 - RAM destination, a2 - size
    scope sram_read_packed_: {
        li      t0, remix_bonus_high_score_table
        beq     a1, t0, _packed
        lli     t1, 0x0000                  // t1 = 0: Bonus layout
        li      t0, Character.REMIX_1P_HIGH_SCORE_TABLE
        beq     a1, t0, _packed
        lli     t1, 0x0001                  // t1 = 1: 1P record layout
        li      t0, Character.ALLSTAR_HIGH_SCORE_TABLE
        beq     a1, t0, _packed
        nop
        j       SRAM.read_                  // not a packed table: plain read
        nop

        _packed:
        addiu   sp, sp, -0x0020             // allocate stack space
        sw      ra, 0x0014(sp)              // save registers
        sw      a1, 0x0008(sp)              // ~
        jal     SRAM.read_
        sw      t1, 0x0010(sp)              // ~
        lw      a0, 0x0008(sp)              // a0 = table
        jal     unpack_table_
        lw      t1, 0x0010(sp)              // t1 = layout
        lw      ra, 0x0014(sp)              // restore registers
        jr      ra
        addiu   sp, sp, 0x0020              // deallocate stack space
    }

    // a0 = table, t1 = layout (0 = Bonus, 1 = 1P record)
    scope pack_table_: {
        beqz    t1, bonus_pack_
        nop
        b       rec_pack_
        nop
    }

    scope unpack_table_: {
        beqz    t1, bonus_unpack_
        nop
        b       rec_unpack_
        nop
    }

    // @ Description
    // Packs Character.NUM_CHARACTERS 32-byte 1P records at a0 into 16 bytes each, front to back.
    // Only bytes 0x00-0x0C and 0x1D are ever written (vanilla's 1P record writer at 0x800D6738);
    // the rest stay 0. Keep 0x00-0x0E and carry 0x1D in the always-zero byte 0x0F.
    scope rec_pack_: {
        or      t0, a0, r0                  // t0 = 32-byte read cursor
        or      t1, a0, r0                  // t1 = 16-byte write cursor
        lli     t2, Character.NUM_CHARACTERS // t2 = records left
        _loop:
        lw      t3, 0x0000(t0)
        lw      t4, 0x0004(t0)
        lw      t5, 0x0008(t0)
        lw      t6, 0x000C(t0)
        lbu     t7, 0x001D(t0)
        srl     t6, t6, 8
        sll     t6, t6, 8
        or      t6, t6, t7                  // byte 0x0F = byte 0x1D
        sw      t3, 0x0000(t1)
        sw      t4, 0x0004(t1)
        sw      t5, 0x0008(t1)
        sw      t6, 0x000C(t1)
        addiu   t0, t0, 0x0020
        addiu   t2, t2, -0x0001
        bnez    t2, _loop
        addiu   t1, t1, 0x0010
        jr      ra
        nop
    }

    // @ Description
    // Inverse of rec_pack_, back to front so unpacked records never overwrite unread packed ones.
    scope rec_unpack_: {
        lli     t2, Character.NUM_CHARACTERS // t2 = records left
        addiu   t0, t2, -0x0001
        sll     t1, t0, 5
        addu    t1, a0, t1                  // t1 = last 32-byte record
        sll     t0, t0, 4
        addu    t0, a0, t0                  // t0 = last 16-byte record
        _loop:
        lw      t3, 0x0000(t0)
        lw      t4, 0x0004(t0)
        lw      t5, 0x0008(t0)
        lw      t6, 0x000C(t0)
        andi    t7, t6, 0x00FF              // t7 = byte 0x1D
        srl     t6, t6, 8
        sll     t6, t6, 8                   // byte 0x0F back to 0
        sw      t3, 0x0000(t1)
        sw      t4, 0x0004(t1)
        sw      t5, 0x0008(t1)
        sw      t6, 0x000C(t1)
        sw      r0, 0x0010(t1)
        sw      r0, 0x0014(t1)
        sw      r0, 0x0018(t1)
        sw      r0, 0x001C(t1)
        sb      t7, 0x001D(t1)
        addiu   t0, t0, -0x0010
        addiu   t2, t2, -0x0001
        bnez    t2, _loop
        addiu   t1, t1, -0x0020
        jr      ra
        nop
    }

    // @ Description
    // Packs each 6-byte entry (two 3-byte fields) into 5 bytes (two 20-bit fields), front to back.
    // Field: bit 19 = count flag (first byte 0x0A), bits 18-16 = first byte (time, <= 7), bits 15-0 = last two bytes.
    // Uses t0-t7 and at only (no mult/div: a caller keeps v0 in LO).
    scope bonus_pack_: {
        li      t0, remix_bonus_high_score_table // t0 = 6-byte read cursor
        or      t1, t0, r0                  // t1 = 5-byte write cursor (never passes t0)
        li      t2, BONUS_ENTRIES           // t2 = entries left

        _loop:
        // targets field -> t6
        lbu     t3, 0x0000(t0)
        lbu     t4, 0x0001(t0)
        lbu     t5, 0x0002(t0)
        sll     t4, t4, 8
        or      t4, t4, t5                  // t4 = last two bytes
        lli     at, 0x000A
        beq     t3, at, _t_flag             // count form
        sltiu   at, t3, 0x0008              // at = 1 if first byte fits in 3 bits
        bnez    at, _t_done                 // time form
        sll     t6, t3, 16                  // t6 = first byte << 16
        or      t4, r0, r0                  // out of range: store as an empty record
        _t_flag:
        lui     t6, 0x0008                  // t6 = count flag (bit 19)
        _t_done:
        or      t6, t6, t4                  // t6 = 20-bit targets value

        // platforms field -> t7
        lbu     t3, 0x0003(t0)
        lbu     t4, 0x0004(t0)
        lbu     t5, 0x0005(t0)
        sll     t4, t4, 8
        or      t4, t4, t5
        lli     at, 0x000A
        beq     t3, at, _p_flag
        sltiu   at, t3, 0x0008
        bnez    at, _p_done
        sll     t7, t3, 16
        or      t4, r0, r0
        _p_flag:
        lui     t7, 0x0008
        _p_done:
        or      t7, t7, t4                  // t7 = 20-bit platforms value

        srl     t3, t6, 12
        sb      t3, 0x0000(t1)              // targets bits 19-12
        srl     t3, t6, 4
        sb      t3, 0x0001(t1)              // targets bits 11-4
        sll     t3, t6, 4                   // targets bits 3-0 -> high nibble
        srl     t4, t7, 16                  // platforms bits 19-16 -> low nibble
        or      t3, t3, t4
        sb      t3, 0x0002(t1)
        srl     t3, t7, 8
        sb      t3, 0x0003(t1)              // platforms bits 15-8
        sb      t7, 0x0004(t1)              // platforms bits 7-0

        addiu   t0, t0, 0x0006
        addiu   t2, t2, -0x0001
        bnez    t2, _loop
        addiu   t1, t1, 0x0005
        jr      ra
        nop
    }

    // @ Description
    // Inverse of bonus_pack_, back to front so unpacked entries never overwrite unread packed ones.
    scope bonus_unpack_: {
        li      t0, remix_bonus_high_score_table + ((BONUS_ENTRIES - 1) * 5) // t0 = last packed entry
        li      t1, remix_bonus_high_score_table + ((BONUS_ENTRIES - 1) * 6) // t1 = last unpacked entry
        li      t2, BONUS_ENTRIES           // t2 = entries left

        _loop:
        lbu     t3, 0x0000(t0)
        lbu     t4, 0x0001(t0)
        lbu     t5, 0x0002(t0)
        lbu     t6, 0x0003(t0)
        lbu     t7, 0x0004(t0)
        sll     t8, t3, 12
        sll     t4, t4, 4
        or      t8, t8, t4
        srl     t4, t5, 4
        or      t8, t8, t4                  // t8 = 20-bit targets value
        andi    t5, t5, 0x000F
        sll     t9, t5, 16
        sll     t6, t6, 8
        or      t9, t9, t6
        or      t9, t9, t7                  // t9 = 20-bit platforms value

        srl     t3, t8, 16                  // t3 = first byte, or 8 if count flag
        sltiu   at, t3, 0x0008
        beqzl   at, pc() + 8                // if count flag, first byte = 0x0A
        lli     t3, 0x000A
        sb      t3, 0x0000(t1)
        srl     t3, t8, 8
        sb      t3, 0x0001(t1)
        sb      t8, 0x0002(t1)

        srl     t3, t9, 16
        sltiu   at, t3, 0x0008
        beqzl   at, pc() + 8
        lli     t3, 0x000A
        sb      t3, 0x0003(t1)
        srl     t3, t9, 8
        sb      t3, 0x0004(t1)
        sb      t9, 0x0005(t1)

        addiu   t0, t0, -0x0005
        addiu   t2, t2, -0x0001
        bnez    t2, _loop
        addiu   t1, t1, -0x0006
        jr      ra
        nop
    }"""


def check_menu_actions(char_folders):
    """A new character's menu array holds actions 0-14 and its size word comes right after: a line
    for action 15 or higher overwrites it, and the game then doesn't boot (bass doesn't complain)."""
    errors = []
    for folder in char_folders:
        for path in sorted(Path("extra_characters", folder).rglob("*.asm")):
            for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                for name, action in re.findall(r"edit_menu_action_parameters\(\s*(\w+)\s*,\s*(\w+)",
                                               line.split("//")[0]):
                    try:
                        index = int(action, 0)
                    except ValueError:
                        continue
                    if index >= 15:
                        errors.append(f"{path.as_posix()}:{number}: menu action {index} of {name} "
                                      "(only 0-14 exist)")
    if errors:
        for error in errors:
            logger.error(error)
        sys.exit("Invalid menu actions would make the ROM unbootable:\n  " + "\n  ".join(errors))


class CharacterAppender:
    def __init__(self, args):
        extract_files(smashremix_path)

        default_nameplate_pixels, w, h = get_image_data(
            "extra_resources/nameplate_default.png")
        name_texture_offset = append_image(
            "scripts/0011.bin", "scripts/0011.bin",
            default_nameplate_pixels, w, h, ImageMode.IA8
        )
        self.name_texture_default = f"0x{name_texture_offset:08X} + 0x10"

        default_sp_icon_pixels, w, h = get_image_data(
            "extra_resources/1p_icon.png")
        sp_icon_offset = append_image(
            "scripts/000B.bin", "scripts/000B.bin",
            default_sp_icon_pixels, w, h, ImageMode.RGBA5551
        )
        self.sp_icon_default = f"0x{sp_icon_offset:08X} + 0x10"

        self.char_folders = [cf for cf in os.listdir("extra_characters") if os.path.isdir(
            os.path.join("extra_characters", cf)) and not cf.startswith("_")]
        self.char_folders.sort()

        if args.single_character:
            self.char_folders = [args.single_character]

        self.stage_folders = os.listdir("extra_stages")
        self.stage_folders = [
            sf for sf in self.stage_folders if not sf.startswith("_")]

        # Check for stage variants
        self.stage_variants = []
        for sf in self.stage_folders:
            for variant_type in VARIANT_TYPES:
                variant_path = f"extra_stages/{sf}/{variant_type}"
                if os.path.isdir(variant_path):
                    self.stage_variants.append(f"{sf}/{variant_type}")

        self.stage_folders.extend(self.stage_variants)

        self.stage_folders.sort()

        if args.single_character:
            self.stage_folders = []

        if args.single_stage:
            # Build with only this stage (plus its variants) and no characters.
            variants = [
                v for v in self.stage_folders
                if v.startswith(f"{args.single_stage}/")
            ]
            self.stage_folders = [args.single_stage] + variants
            self.char_folders = []

        check_menu_actions(self.char_folders)

        print(f"Extra characters: {len(self.char_folders)}")
        print(f"Extra stages: {len(self.stage_folders)}")

        self.audio_proc = AudioProcessor()

        last_sfx_id = 694  # Last vanilla SFX ID

        self.injected_file_num = 0

        # Count Remix's last FGM ID
        with open(os.path.join(smashremix_path, "src/FGM.asm"), 'r', encoding='utf-8') as file:
            for line in file:
                stripped_line = line.lstrip()
                if stripped_line.startswith('add_sound') or stripped_line.startswith('add_fgm'):
                    last_sfx_id += 1

        last_remix_sfx_id = last_sfx_id

        # Count Remix's last SwordTrail ID
        sword_trail_count = sum(
            1 for line in open(os.path.join(smashremix_path, 'src/SwordTrail.asm'), encoding='utf-8')
            if re.match(r'^\s*add_sword_trail\(', line))

        self.char_proc = CharacterProcessor(
            name_texture_default=self.name_texture_default,
            sp_icon_default=self.sp_icon_default,
            last_sfx_id=last_sfx_id,
            last_remix_sfx_id=last_remix_sfx_id,
            sword_trail_count=sword_trail_count,
            characters_exist=self.char_folders,
            stage_ids=self._collect_stage_ids(),
        )
        self.stage_proc = StageProcessor()
        self.import_proc = ExtraImportProcessor()

        # Remix's own standard items (extra items are numbered after them)
        with open(os.path.join(smashremix_path, "src/Item.asm"), encoding="utf-8") as f:
            m = re.search(r"constant NUM_STANDARD_ITEMS\((\d+)\)", f.read())
        self.item_proc = ItemProcessor(remix_standard_items=int(m.group(1)))

        # Delete the build folder if it exists and create a new one
        if os.path.exists("build"):
            shutil.rmtree("build")
        os.makedirs("build", exist_ok=True)

    def _collect_stage_ids(self) -> set:
        """Build the set of every valid Stages.id.X name: vanilla/remix
        stages (parsed from src/Stages.asm's `scope id { ... }` block)
        plus every extra stage folder we're about to add (using the same
        STAGE_<FOLDER> naming StageProcessor generates for them)."""
        stage_ids = set()

        # Read Remix's pristine source, not ./src: that's the previous
        # build's patched copy (only refreshed later in this run), which
        # still lists whatever extra stages that build included.
        stages_asm_path = os.path.join(smashremix_path, "src/Stages.asm")
        if os.path.exists(stages_asm_path):
            with open(stages_asm_path, encoding="utf-8") as f:
                content = f.read()

            start = content.find("scope id {")
            if start != -1:
                depth = 0
                end = start
                for i, ch in enumerate(content[start:], start=start):
                    if ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                        if depth == 0:
                            end = i
                            break
                block = content[start:end]
                stage_ids.update(re.findall(r"constant\s+(\w+)\s*\(", block))
        else:
            logger.warning(
                f"Could not find {stages_asm_path} to validate character singleplayer stage references against; "
                "only extra stages will be treated as valid."
            )

        for sf in self.stage_folders:
            stage_ids.add(f"STAGE_{sf.upper().replace('/', '_')}")

        return stage_ids

    def prepare_files(self):
        """Process all character and stage folders, registering files with FileManager."""
        # Extra GFX ids, needed to compile character movesets (config.yaml gfx: placeholders)
        self.gfx_proc = GFXProcessor(self.char_folders, self.stage_folders)
        self.char_proc.gfx_ids = self.gfx_proc.ids
        self.char_proc.gfx_proc = self.gfx_proc

        for character_folder in self.char_folders:
            self._process_character(character_folder)

        # Continue the FGM/SFX id sequence for stage sound imports.
        self.stage_proc.LAST_SFX_ID = self.char_proc.LAST_SFX_ID

        for stage_folder in self.stage_folders:
            self._process_stage(stage_folder)

        # Extra items (extra_items/<Name>/): files, sounds, name images.
        # Their sound ids continue after the stage sounds.
        self.item_proc.LAST_SFX_ID = self.stage_proc.LAST_SFX_ID
        self.item_proc.process_all()

        # Extra imports' files and sounds (extra_imports/<Name>/config.yaml).
        # Their sound ids continue after the extra items' sounds.
        self.import_proc.LAST_SFX_ID = self.item_proc.LAST_SFX_ID
        self.import_proc.process_all()
        print(buildlog.summary())

    def _process_character(self, character_folder):
        with buildlog.capture("extra_characters", character_folder):
            self.char_proc.process(character_folder)

    def _process_stage(self, stage_folder):
        with buildlog.capture("extra_stages", stage_folder):
            self.stage_proc.process(stage_folder)

    def inject_files_in_rom(self):
        if not self.char_folders and not self.stage_folders:
            return

        injector = ROMInjector(
            input_rom=os.path.join(smashremix_path, "roms/original.z64"),
            output_rom=os.path.join(
                smashremix_path, "roms/original_extra.z64"),
        )

        for file_id, path, tbl_off, res_off, level in MODIFIED_FILES:
            injector.modify(file_id, path, tbl_off, res_off,
                            compression_level=level)

        self._convert_remix_clear_images(injector)
        self._replace_title_logo(injector)
        if options.NO_OPENING_MOVIE:
            self._empty_opening_movie(injector)
        if options.OPTIMIZE_REMIX_STAGE_DLS or options.OPTIMIZE_VANILLA_STAGE_DLS:
            self._optimize_rom_stage_dls(injector)

        file_manager.FileManager.dedupe()
        for import_file in file_manager.FileManager.get_import_files():
            if import_file.stub:
                injector.add_stub()
                continue
            injector.add(
                file_path=import_file.path,
                tbl_offset=import_file.internal_file_table_offset,
                res_offset=import_file.internal_file_resource_offset,
                reqlist_path=import_file.reqlist_path,
                compression_level=import_file.compression_level,
            )
            # fighter animations load mid-match: their codec is chosen separately
            parts = os.path.normpath(import_file.path).split(os.sep)
            if "animations" in parts:
                injector.entries[-1].codec = options.ANIM_CODEC
                injector.entries[-1].klass = "animations"
            elif import_file.name.endswith(("_VICTORY_IMAGE_TOP", "_VICTORY_IMAGE_BOTTOM")):
                injector.entries[-1].codec = options.CLASS_CODEC["images"]
                injector.entries[-1].klass = "images"
            elif import_file.name.endswith(("_MAIN", "_CHARACTER")) and "extra_characters" in parts:
                injector.entries[-1].codec = options.CLASS_CODEC["characters"]
                injector.entries[-1].klass = "characters"
            elif import_file.name.startswith("CHARACTER_BIOS_EXTENDED_EXTRA"):
                injector.entries[-1].codec = options.CLASS_CODEC["non_vs"]
                injector.entries[-1].klass = "non_vs"
            elif "extra_stages" in parts:
                kind = "stage_headers" if import_file.name.endswith("_HEADER") else "stages"
                injector.entries[-1].codec = options.CLASS_CODEC[kind]
                injector.entries[-1].klass = kind
                self._extra_stage_files = getattr(self, "_extra_stage_files", 0) + 1

        if options.LZ4_MIN_BYTES:
            self._tag_animations(injector)
            self._tag_character_files(injector)
            self._tag_stage_files(injector)
            self._tag_character_externs(injector)
            self._tag_non_vs_files(injector)
            self._compress_raw_files(injector)

        # Kirby's character file: pointers to the extra characters' hat files

        injector.save(on_progress=print)

    def _optimize_rom_stage_dls(self, injector):
        """stage_display_lists: clean the vanilla / Remix stages' display lists."""
        totals = rom_displaylists.optimize_rom_stages(
            injector,
            os.path.join(smashremix_path, "src/File.asm"),
            os.path.join(smashremix_path, "src/Stages.asm"),
            vanilla=options.OPTIMIZE_VANILLA_STAGE_DLS,
            remix=options.OPTIMIZE_REMIX_STAGE_DLS)
        commands, vertices = totals["commands"], totals["vertices"]
        print(f"display lists: {totals['files']} vanilla / Remix stage files cleaned "
              f"({totals['failed']} left as they were) - commands {commands[0]} -> {commands[1]}, "
              f"loaded vertices {vertices[0]} -> {vertices[1]}")

    def _convert_remix_clear_images(self, injector):
        """Every 1P clear image (Remix's 80 + the splash pair) is stored as an RGBA16
        sprite instead of RGBA32 (about a third of the size once compressed; the N64
        framebuffer is 16-bit anyway). The Sprite header moves, so the game's offsets
        are patched in _patch_victory_asm. --no_clear_images blanks the Remix ones."""
        if options.RGBA32_CLEAR_IMAGES:
            if options.HALF_CLEAR_IMAGES:
                raise SystemExit("half_clear_images needs rgba16_clear_images")
            if options.STRIP_CLEAR_IMAGES:
                self._blank_remix_clear_images(injector)
            return
        os.makedirs("build", exist_ok=True)
        half = options.HALF_CLEAR_IMAGES
        ids = remix_victory_image_ids(
            os.path.join(smashremix_path, "src/File.asm"))
        blank_path = "build/blank_victory_image.bin"
        tbl_offset = generate_blank_victory_image(blank_path, half)
        for file_id in ids + list(SPLASH_FILE_IDS):
            if options.STRIP_CLEAR_IMAGES and file_id in ids:
                path = blank_path
            else:
                raw = bytes(injector.entries[file_id].extract("data"))
                path = f"build/clear_image_{file_id:X}.bin"
                data, tbl_offset = build_clear_sprite(raw, half)
                with open(path, "wb") as f:
                    f.write(data)
            injector.modify(file_id, path, tbl_offset, 0x3FFFC,
                            compression_level=2)
            injector.entries[file_id].codec = options.CLASS_CODEC["images"]
            injector.entries[file_id].klass = "images"
        what = "blanked" if options.STRIP_CLEAR_IMAGES else "converted to RGBA16"
        print(f"1P clear images: {what} {len(ids)} Remix + {len(SPLASH_FILE_IDS)} splash"
              f"{' (half size)' if half else ''}")

    def _replace_title_logo(self, injector):
        """Title screen: Smash Remix logo -> Smash Remix +Extra (.github/sr-extra.png)."""
        from smashremix_extra import title_logo
        png = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".github", "sr-extra.png")
        if not os.path.isfile(png):
            return
        os.makedirs("build", exist_ok=True)
        raw = bytes(injector.entries[title_logo.FILE_ID].extract("data"))
        path = "build/title_logo.bin"
        with open(path, "wb") as f:
            f.write(cache.memo_bytes(
                "title-logo", ("title-logo", cache.source_fingerprint(title_logo), raw,
                               cache.file_digest(png)),
                lambda: title_logo.build(raw, png)))
        injector.modify(title_logo.FILE_ID, path, title_logo.FILE_TBL_OFFSET, 0x3FFFC,
                        compression_level=2)
        lineinfile.add_line_to_file(
            filepath="src/Boot.asm",
            line=f"    dw 0x{title_logo.boot_y(png):08X} // title logo y",
            regexp=r"dw 0x[0-9A-Fa-f]{8} // (original 0x00000058 - y|title logo y)")
        print("Title screen logo: Smash Remix +Extra")

    def _blank_remix_clear_images(self, injector):
        """--no_clear_images with rgba16_clear_images off: blank sprites in the original layout."""
        os.makedirs("build", exist_ok=True)
        blank_path = "build/blank_victory_image.bin"
        tbl_offset = generate_blank_victory_image(blank_path, rgba32=True)
        ids = remix_victory_image_ids(os.path.join(smashremix_path, "src/File.asm"))
        for file_id in ids:
            injector.modify(file_id, blank_path, tbl_offset, 0x3FFFC, compression_level=2)
        print(f"--no_clear_images: blanked {len(ids)} Remix 1P clear images")

    def _patch_victory_asm(self):
        if options.RGBA32_CLEAR_IMAGES:
            return                          # the game's own offsets already match
        """The clear image sprites keep their Sprite header at a new fixed offset:
        use it for every character (vanilla ones read it from a table)."""
        path = os.path.join("src", "SinglePlayer.asm")
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        offset = clear_sprite_offset(options.HALF_CLEAR_IMAGES)
        for n in ("1", "2"):
            old = f"constant VICTORY_OFFSET_{n}(0x00020718)"
            assert old in content, old
            content = content.replace(old, f"constant VICTORY_OFFSET_{n}(0x{offset:08X})")
        # vanilla characters: offsets come from a table (0x2104 / 0x210C)
        for reg, off in (("t6", "0x2104"), ("t5", "0x210C")):
            old = f"lw      {reg}, {off}({reg})              // original line"
            assert old in content, old
            content = content.replace(
                old, f"li      {reg}, 0x{offset:08X}              // clear image sprite offset")
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

    def _empty_opening_movie(self, injector):
        """--no_opening_movie: Remix never enters the intro movie scenes
        (Boot.asm sends the N64 logo to the 1P splash), so their files are
        never loaded; keep the ids but make them 4 bytes."""
        os.makedirs("build", exist_ok=True)
        empty_path = "build/empty_file.bin"
        with open(empty_path, "wb") as f:
            f.write(b"\0\0\0\0")
        for file_id in options.OPENING_MOVIE_FILE_IDS:
            injector.modify(file_id, empty_path, 0x3FFFC, 0x3FFFC)
        print(f"--no_opening_movie: emptied {len(options.OPENING_MOVIE_FILE_IDS)} opening movie files")

    def _tag_animations(self, injector):
        """The base ROM's fighter animation files (every vanilla and Remix fighter's motion
        table) get the animations codec."""
        scripts = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts", "ssb64_model")
        original = os.path.join(smashremix_path, "roms/original.z64")
        if not os.path.exists(original):
            return
        sys.path.insert(0, scripts)
        try:
            import motions
            van = motions.Vanilla(original)
            ids = set()
            for cid in range(27):
                if not 0 < van.struct(cid) < len(van.rom):
                    continue
                ids.update(f for f, _c, _fl in van.params(cid))
        finally:
            sys.path.remove(scripts)
        n = 0
        for file_id in ids:
            if 0 < file_id < len(injector.entries):
                injector.entries[file_id].codec = options.ANIM_CODEC
                injector.entries[file_id].klass = "animations"
                n += 1
        print(f"compression: {n} vanilla / Remix fighter animation files -> {options.ANIM_CODEC}")

    def _tag_character_files(self, injector):
        """The base ROM's fighter main / model files (loaded when a character is picked or a
        match starts) get the character_files codec: the vanilla and Remix fighters' ids come
        from the fighter data structs (FTData: main, model), the Remix additions from
        File.asm (*_MAIN / *_CHARACTER). Animation files keep their own codec."""
        import re
        ids = set()
        original = os.path.join(smashremix_path, "roms/original.z64")
        scripts = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts", "ssb64_model")
        if os.path.exists(original):
            sys.path.insert(0, scripts)
            try:
                import motions
                van = motions.Vanilla(original)
                for cid in range(27):
                    s = van.struct(cid)
                    if 0 < s < len(van.rom) - 16:
                        main_id, _mm, _sm, model_id = struct.unpack_from(">4I", van.rom, s)
                        ids.update((main_id, model_id))
            finally:
                sys.path.remove(scripts)
        file_asm = os.path.join(smashremix_path, "src/File.asm")
        if os.path.exists(file_asm):
            with open(file_asm, encoding="utf-8") as f:
                for m in re.finditer(r"constant\s+\w+_(?:MAIN|CHARACTER)\s*\(\s*(0x[0-9A-Fa-f]+)\s*\)", f.read()):
                    ids.add(int(m.group(1), 16))
        n = 0
        for file_id in ids:
            if 0 < file_id < len(injector.entries) and not hasattr(injector.entries[file_id], "codec"):
                injector.entries[file_id].codec = options.CLASS_CODEC["characters"]
                injector.entries[file_id].klass = "characters"
                n += 1
        print(f"compression: {n} vanilla / Remix fighter main + model files -> {options.CLASS_CODEC['characters']}")

    def _tag_stage_files(self, injector):
        """The base ROM's stage files get the stage_files codec: the vanilla stages' header
        files (table at 0xA7D20 in the original ROM, see Stages.asm) and the Remix stages'
        File.asm constants STG_*_HEADER / _STAGE / _BG. (Anything else big falls in large_files.)"""
        headers, others = set(), set()
        original = os.path.join(smashremix_path, "roms/original.z64")
        if os.path.exists(original):
            with open(original, "rb") as f:
                rom = f.read()
            for i in range(41):                         # 0xFF..0x127: the 41 vanilla stage headers
                headers.add(struct.unpack_from(">I", rom, 0xA7D20 + 8 * i)[0])
        file_asm = os.path.join(smashremix_path, "src/File.asm")
        if os.path.exists(file_asm):
            with open(file_asm, encoding="utf-8") as f:
                for m in re.finditer(r"constant\s+STG_\w+_(HEADER|STAGE|BG)\s*\(\s*(0x[0-9A-Fa-f]+)\s*\)", f.read()):
                    (headers if m.group(1) == "HEADER" else others).add(int(m.group(2), 16))
        n = {"stage_headers": 0, "stages": 0}
        for kind, ids in (("stage_headers", headers), ("stages", others - headers)):
            for file_id in ids:
                if 0 < file_id < len(injector.entries) and not hasattr(injector.entries[file_id], "codec"):
                    injector.entries[file_id].codec = options.CLASS_CODEC[kind]
                    injector.entries[file_id].klass = kind
                    n[kind] += 1
        print(f"compression: vanilla / Remix stage headers {n['stage_headers']} -> {options.CLASS_CODEC['stage_headers']}, "
              f"other stage files {n['stages']} -> {options.CLASS_CODEC['stages']} "
              f"(+{getattr(self, '_extra_stage_files', 0)} extra stage files)")

    def _tag_character_externs(self, injector):
        """The files the fighters' main / model files pull in get aPLib: they load together on
        the character select, where the background loader can't decode VPK0 and its buffer
        doesn't hold every file, so the rest is decoded on the game thread (Shrinkler is too
        slow for that)."""
        if options.CLASS_CODEC["characters"] not in ("aplib", "shrinkler"):
            return
        todo = [i for i, e in enumerate(injector.entries) if getattr(e, "klass", None) == "characters"]
        seen = set()
        while todo:
            idx = injector.entries[todo.pop()].idx or b""
            for file_id, in struct.iter_unpack(">H", bytes(idx)):
                if file_id in seen or not 0 < file_id < len(injector.entries):
                    continue
                seen.add(file_id)
                todo.append(file_id)
                entry = injector.entries[file_id]
                if getattr(entry, "klass", None) not in (None, "characters"):
                    continue
                entry.codec = "aplib"
                entry.klass = "characters"
        print(f"compression: {len(seen)} files pulled in by fighter files -> aplib")

    def _tag_non_vs_files(self, injector):
        """The files the VS menus and matches never load (options.NON_VS_FILE_IDS) get the
        non_vs_files codec."""
        n = 0
        for file_id in options.NON_VS_FILE_IDS:
            entry = injector.entries[file_id]
            if not hasattr(entry, "codec") and bytes(entry.data[:4]) != b"vpk0":
                entry.codec = options.CLASS_CODEC["non_vs"]
                entry.klass = "non_vs"
                n += 1
        print(f"compression: {n} files not used in VS -> {options.CLASS_CODEC['non_vs']}")

    def _compress_raw_files(self, injector):
        """Compression (build_profiles/*.yaml `compression:`): the files stored raw get LZ4 or
        aPLib per group (see options.py); with aPLib or LZ4 for the other files, the VPK0 files are
        re-encoded too. Both decode in place with almost no stack, so they also work
        for the fighter animations that load mid-match."""
        for entry in injector.entries:
            if not hasattr(entry, "codec"):
                if len(entry.data) >= options.LARGE_FILE_BYTES:
                    entry.codec = options.CLASS_CODEC["large"]
                    entry.klass = "large"
                elif bytes(entry.data[:4]) == b"vpk0":
                    entry.codec = "none"        # the game's own VPK0 files stay as they are
                    entry.klass = "other (VPK0 original)"
                else:
                    entry.codec = options.OTHER_CODEC
                    entry.klass = "other (raw)"
        if os.environ.get("SIZE_REPORT"):
            injector.report_sizes(os.environ["SIZE_REPORT"])
        done = injector.lz4_raw(options.LZ4_MIN_BYTES, options.OTHER_CODEC)
        print(f"compression: {done} files of {options.LZ4_MIN_BYTES}+ bytes stored as LZ4/aPLib/Shrinkler "
              f"({getattr(injector, 'aplib_files', 0)} aPLib, {getattr(injector, 'shrinkler_files', 0)} Shrinkler)")
        print(f"compression: {injector.vpk0_raw(options.LZ4_MIN_BYTES)} raw files stored as VPK0")
        codecs = {getattr(e, "codec", None) for e in injector.entries}
        if "aplib" in codecs:
            files, saved = injector.aplib_vpk0(512)
            print(f"compression: {files} VPK0 files re-encoded as aPLib, {human_size(saved)} saved")
        if "lz4" in codecs:
            files, added = injector.lz4_vpk0()
            print(f"compression: {files} VPK0 files re-encoded as LZ4, {human_size(added)} bigger")

    def _patch_dk_rap(self):
        """--no_dk_rap: drop the DK Rap voice instrument's samples (lyrics and
        sfx). The instrument keeps its number, so the song's other instruments
        are untouched; it just plays nothing (one sample on key 127, which the
        song never uses)."""
        path = os.path.join("src", "midi.asm")
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        start = content.index("add_instrument_sample(herewego,")
        end = content.index("add_instrument(DK_Rap,")
        silent = ("add_instrument_sample(sine-1, 14000, 0x0, 7530, 0x7F, 0x7F, 0x0, 0x7F, "
                  "127, 127, 84, 0x0, 0x3F, 0x7E, OS.TRUE, 0, 948, 0xFFFFFFFF, OS.TRUE)\n    ")
        content = content[:start] + silent + content[end:]
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        print("--no_dk_rap: DK Rap voice instrument removed")

    def copy_remix_src(self):
        # Walk through all directories and files in the root folder
        print("Copying original source code into src/...")

        # Delete src/ folder if it exists
        if os.path.exists("src"):
            shutil.rmtree("src")

        os.makedirs("src", exist_ok=True)

        shutil.copytree(
            os.path.join(smashremix_path, "src"),
            "src",
            dirs_exist_ok=True,
        )

        shutil.copy(
            os.path.join(smashremix_path, "main.asm"),
            "main.asm"
        )

    def overwrite_files(self):
        # Overwrite src/ with smashremix_overwrite/. Resolved relative to this
        # file rather than CWD, since smashremix_overwrite ships alongside
        # character_appender.py and callers may run this from a different
        # working directory (e.g. a content repo that pulls this in as a
        # submodule, with its own extra_characters/build/src at CWD).
        print("Overwriting source code with custom files...")

        smashremix_overwrite_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "smashremix_overwrite")

        shutil.copytree(
            smashremix_overwrite_path,
            "src",
            dirs_exist_ok=True
        )

    def edit_src_files(self):
        original_size = os.path.getsize(os.path.join(
            smashremix_path, "roms/original_extra.z64"))
        self._patch_src_paths(original_size)
        self._patch_audio_asm(original_size)
        self._patch_character_asm()
        self._patch_stage_asm()
        self._patch_toggle_asm()
        self._patch_victory_asm()
        if options.NO_DK_RAP:
            self._patch_dk_rap()
        # Extra GFX (extra_gfx/, extra_characters/<Char>/gfx/) -> src/GFX.asm
        self.gfx_proc.patch_gfx_asm()
        self._patch_bonus_sram_packing()
        self._patch_sram_revision()

    def _patch_bonus_sram_packing(self):
        """
        Keep the save inside the cartridge's 32 KB SRAM.

        Bonus.REMIX_BONUS_HIGH_SCORE_TABLE holds NUM_BONUS_STAGES x
        NUM_CHARACTERS records of two 3-byte fields (targets, platforms), so it
        grows ~198 bytes per character and pushes the save past 0x8000 with more
        than one extra character. Data past 0x8000 is lost or written out of
        bounds by the emulator, which crashed the game on launch.

        Each field is either a count (first byte 0x0A) or a time <= 0x34BBF, so
        it fits in 20 bits: bit 19 = count flag, bits 18-16 = first byte, bits
        15-0 = last two bytes. The RAM table keeps its 6-byte layout (so none of
        the code that reads it changes); only SRAM holds the 5-byte packing,
        converted in place around SRAM.write_/read_.

        The Remix 1P and All-Star tables (32-byte vanilla-format records per
        character) get the same treatment: only bytes 0x00-0x0C and 0x1D are
        ever written to them, so SRAM keeps 16 bytes per record.
        """
        def sub_once(path, pattern, repl):
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            content, n = re.subn(pattern, lambda _: repl, content, flags=re.M)
            if n != 1:
                print(f"ERROR: expected one match for {pattern!r} in {path}, found {n}.")
                sys.exit(1)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)

        sub_once("src/Bonus.asm", r"^\s*REMIX_BONUS_HIGH_SCORE_TABLE_BLOCK:; SRAM\.block\(.*\)\s*$", BONUS_PACKED_BLOCK_ASM)
        for name in ("REMIX_1P", "ALLSTAR"):
            sub_once("src/Character.asm", rf"^\s*{name}_HIGH_SCORE_TABLE_BLOCK:; SRAM\.block\(.*\).*$",
                     ONEP_PACKED_BLOCK_ASM.format(name=name))
        sub_once("src/SRAM.asm", r"^\s*jal\s+read_\s+// read\s*$",
                 "        jal     Bonus.sram_read_packed_     // read (+EXTRA: unpacks the Remix Bonus table)")
        sub_once("src/SRAM.asm", r"^\s*jal\s+write_\s+// write\s*$",
                 "        jal     Bonus.sram_write_packed_    // write (+EXTRA: packs the Remix Bonus table)")

        # Remix's reset leaves the Remix Bonus 3 table and the toggles unwritten but marks the
        # save as valid, so the next boot would load the old save's bytes from them.
        sub_once("src/SRAM.asm", r"^\s*jal\s+SRAM\.mark_saved_\s+// mark save file present\s*$", """\
        li      a0, Bonus.REMIX_BONUS3_HIGH_SCORE_TABLE_BLOCK
        jal     SRAM.save_
        nop

        jal     Toggles.save_               // +EXTRA: write default toggles
        nop

        jal     SRAM.mark_saved_            // mark save file present""")

        # Remix only prints a warning when SRAM overflows; fail the build instead.
        with open("main.asm", "a", encoding="utf-8") as f:
            f.write(
                "\n// +EXTRA: save data must fit the cartridge's 32 KB SRAM\n"
                'print "+EXTRA: SRAM uses ", SRAM.address, " of 32768 bytes\\n"\n'
                "if SRAM.address > 0x8000 {\n"
                '    error "Save data exceeds 32 KB SRAM: remove characters, stages or music"\n'
                "}\n"
            )

    def _patch_sram_revision(self):
        """
        Derive SRAM.REVISION from the built content selection.

        src/SRAM.asm says REVISION must be incremented whenever a stage, a MIDI,
        or a toggle is added, or the toggle order changes. This build does all of
        those: menu-music toggles are appended and Toggles.asm's MAX_VALUE is
        rewritten, which resizes block_music and therefore SHIFTS the SRAM
        offsets of every block after it (block_stages, block_pokemon,
        block_tags -- see the SRAM.block chain in src/Toggles.asm).

        REVISION is what tells check_saved_() to distrust an old save. Leaving it
        at Remix's stock value means a save written by a different content
        selection is treated as valid, and the game reads toggle/tag data from
        offsets that have moved -- garbage that can crash on boot. That matches
        the observed symptom: fresh save works, second launch crashes.

        Hashing the selection (rather than incrementing) means any change to the
        roster, stages, or music automatically invalidates stale saves, and the
        same selection keeps a stable revision so saves survive rebuilds.
        """
        selection = repr([
            sorted(self.char_folders),
            sorted(self.stage_folders),
            sorted(self.audio_proc.midi_files_list),
        ]).encode("utf-8")
        # The final Toggles.asm defines the SRAM block layout (gameplay and
        # menu-music toggles included) and SRAM.asm still holds Remix's stock
        # REVISION, so a change to either must also invalidate saves.
        for path in ("src/Toggles.asm", "src/SRAM.asm"):
            with open(path, "r", encoding="utf-8") as f:  # text mode: same hash for LF and CRLF
                selection += f.read().encode("utf-8")
        # The high-score tables are sized by these counts.
        for path, name in (("src/Character.asm", "NUM_VANILLA_CHARACTERS"),
                           ("src/Character.asm", "ADD_CHARACTERS"),
                           ("src/Character.asm", "NUM_CHARACTERS"),
                           ("src/Bonus.asm", "NUM_BONUS_STAGES")):
            with open(path, "r", encoding="utf-8") as f:
                found = re.findall(rf"^\s*constant {name}\((.*)\)", f.read(), flags=re.M)
            if len(found) != 1:
                print(f"ERROR: expected one {name} in {path}, found {len(found)}.")
                sys.exit(1)
            selection += f"{name}={found[0]};".encode("utf-8")
        # ...and so must a change to how the high-score tables are packed.
        selection += (BONUS_PACKED_BLOCK_ASM + ONEP_PACKED_BLOCK_ASM).encode("utf-8")

        # REVISION is read with `lli`, a 16-bit immediate, so it must fit in
        # 0x0000-0xFFFF. Stay clear of stock values to avoid colliding with a
        # save written by upstream Remix.
        revision = 0x1000 + (int(hashlib.sha256(selection).hexdigest(), 16) % 0xF000)

        print(
            f"SRAM revision: 0x{revision:04X} "
            f"({len(self.char_folders)} characters, {len(self.stage_folders)} stages, "
            f"{len(self.audio_proc.midi_files_list)} extra MIDIs)"
        )

        lineinfile.add_line_to_file(
            filepath="src/SRAM.asm",
            line=f'    constant REVISION(0x{revision:04X})',
            regexp=r'.*constant REVISION\(.*\)'
        )

    def _patch_src_paths(self, original_size):
        # main.asm
        # In all .asm files in src/, replace paths.
        # These paths get embedded as text for the assembler (bass) to resolve
        # at assembly time, run with CWD at the content repo root - so unlike
        # smashremix_path's own (possibly absolute, __file__-anchored) value
        # used for this script's own file I/O, what we embed here must be a
        # path relative to CWD, or bass ends up trying to resolve an absolute
        # path relative to itself.
        smashremix_path_relative = os.path.relpath(
            smashremix_path, os.getcwd())
        asm_files = []

        for root, dirs, files in os.walk("src"):
            for file in files:
                if file.endswith(".asm"):
                    filepath = os.path.join(root, file)

                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()

                    content = content.replace(
                        "../build/", f"../{smashremix_path_relative}/build/")
                    content = content.replace(
                        "roms/original.z64", f"{smashremix_path_relative}/roms/original_extra.z64")

                    with open(filepath, 'w', encoding='utf-8') as f:
                        f.write(content)

        with open("main.asm", 'r', encoding='utf-8') as f:
            main_content = f.read()

        main_content = main_content.replace(
            "assembler/", f"{smashremix_path_relative}/assembler/")
        main_content = main_content.replace(
            "roms/original.z64", f"{smashremix_path_relative}/roms/original_extra.z64")

        with open("main.asm", 'w', encoding='utf-8') as f:
            f.write(main_content)

        # Insert new character asm files after Kirby / J Kirby: their Kirby actions (copy
        # abilities) then come after Remix's (Kirby.asm tells his new actions from vanilla
        # ones by id)
        lineinfile.add_line_to_file(
            filepath="main.asm",
            line="// Extra characters\n"+"\n".join(
                [f'include "build/extra_characters/{name}/main.asm"' for name in self.char_folders]),
            inserter=lineinfile.AfterFirst(r'include "src/JKirby/JKirby.asm"')
        )

        # Update internal name
        lineinfile.add_line_to_file(
            filepath="main.asm",
            line='db "SMASH REMIX EXTRA"',
            regexp=r'db\s+"SMASH REMIX"'
        )

        lineinfile.add_line_to_file(
            filepath="main.asm",
            line=f'origin 0x{original_size:08X}',
            regexp=r'origin\s+0x[0-9A-Fa-f]{8}'
        )

        # Report the code size (build.sh sizes the MIDI window from it) and stop
        # if the code reaches into the MIDI bank, which would corrupt the music.
        lineinfile.add_line_to_file(
            filepath="main.asm",
            line=("print \"LAYOUT code_start=\"; OS.print_hex(0x%08X); print \" code_end=\"; "
                  "OS.print_hex(origin()); print \" midi_bank=\"; OS.print_hex(MIDI.MIDI_BANK); print \"\\n\"\n"
                  "if origin() > MIDI.MIDI_BANK {\n"
                  "    error \"CODE_OVERRUN: code overlaps the MIDI bank (build.sh resizes the window and retries)\"\n"
                  "}\n") % original_size,
            inserter=lineinfile.BeforeFirst(r"// rom size = 64MB")
        )

        # Vanilla Remix pads its ROM to 64MB with "origin 0x3E7FFFF / db 0x00". The extra
        # ROM is larger, so that byte lands inside the MIDI bank and zeroes a music byte.
        lineinfile.add_line_to_file(
            filepath="main.asm",
            line="// (64MB size marker removed: the extra ROM is bigger than 64MB)",
            regexp=r'origin\s+0x3E7FFFF'
        )
        lineinfile.remove_lines_from_file(
            filepath="main.asm", regexp=r'^db\s+0x00\s*$')

        # Extend file table size
        lineinfile.add_line_to_file(
            filepath="main.asm",
            line="fill 0x800",
            regexp=r'fill .*',
            inserter=lineinfile.AfterLast(r"file_table:.*\n")
        )

        # Boot.asm
        original_size_str = f'{original_size:08X}'

        lineinfile.add_line_to_file(
            filepath="src/Boot.asm",
            line=f'\t\tlui\t\ta0, 0x{original_size_str[:4]}',
            regexp=r'.*load rom address.*'
        )

        # Get version string
        version_string = ""
        with open("src/Boot.asm", 'r') as f:
            for line in f:
                m = re.match(
                    r'.*string_version:; String.insert\(\"(.*)\"\)', line)
                if m:
                    version_string = m.group(1)
                    break

        version_txt_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "version.txt")
        with open(version_txt_path, 'r', encoding='utf-8') as f:
            extra_version = f.read()
        lineinfile.add_line_to_file(
            filepath="src/Boot.asm",
            line=f'\tstring_version:; String.insert("{version_string} {extra_version}")',
            regexp=r'.*string_version.*'
        )

    def _patch_audio_asm(self, original_size):
        self.audio_proc.load(self.stage_folders)
        self.audio_proc.patch_midi_asm(
            original_size,
            self.char_proc.victory_theme_strings,
            self.char_proc.midi_priority_overrides,
            self.char_proc.midi_bend_range_overrides,
            self.char_proc.midi_master_volume_overrides,
        )

    def _patch_character_asm(self):
        # File.asm
        lineinfile.add_line_to_file(
            filepath="src/File.asm",
            line="\n".join(
                [f"\tconstant {import_file.name.upper()}(0x{file_manager.FileManager.asm_id(import_file):04X})" for import_file in file_manager.FileManager.get_import_files()]),
            inserter=lineinfile.AfterLast(r"constant")
        )

        # filename_overrides.txt
        shutil.copy(
            os.path.join(smashremix_path, "roms/filename_overrides.txt"),
            os.path.join(smashremix_path, "roms/filename_overrides_extra.txt")
        )

        lineinfile.add_line_to_file(
            filepath=os.path.join(
                smashremix_path, "roms/filename_overrides_extra.txt"),
            line="\n".join(
                [f"{import_file.id:04X} {import_file.name.upper()}" for import_file in file_manager.FileManager.get_import_files()]),
            inserter=lineinfile.BeforeLast(r"^\s*$")
        )

        # Character.asm
        # Get ADD_CHARACTERS value
        add_characters_value = 0
        with open("src/Character.asm", 'r', encoding='utf-8') as f:
            for line in f:
                m = re.match(r'.*constant ADD_CHARACTERS\((.*)\)', line)
                if m:
                    add_characters_value = int(m.group(1))
                    break

        lineinfile.add_line_to_file(
            filepath="src/Character.asm",
            line=f'\tconstant ADD_CHARACTERS({
                add_characters_value+len(self.char_folders)})',
            regexp=r'.*constant ADD_CHARACTERS\(.*\)'
        )

        lineinfile.add_line_to_file(
            filepath="src/Character.asm",
            line="\t"+"\n\t".join(self.char_proc.character_defs),
            inserter=lineinfile.AfterLast(r".*ADD NEW CHARACTERS HERE")
        )

        # CharacterSelect.asm
        lineinfile.add_line_to_file(
            filepath="src/CharacterSelect.asm",
            line="\n".join(
                [f"\tdb Character.id.{name.upper()}" for name in self.char_proc.bonus_chars]),
            inserter=lineinfile.AfterFirst(r"db Character.id.PIANO")
        )

        num_bonus_chars = 0
        with open("src/CharacterSelect.asm", 'r') as f:
            for line in f:
                m = re.match(r'.*constant NUM_BONUS_CHARS\((.*)\)', line)
                if m:
                    num_bonus_chars = int(m.group(1))
                    break

        lineinfile.add_line_to_file(
            filepath="src/CharacterSelect.asm",
            line=f'\tconstant NUM_BONUS_CHARS({
                num_bonus_chars+len(self.char_proc.bonus_chars)})',
            regexp=r'.*constant NUM_BONUS_CHARS\(.*\)'
        )

        main_sizes = [
            f"dw {hex(os.path.getsize("./build/extra_characters/"+char_folder+"/character.bin"))} + 0x200 // {char_folder.upper()}" for char_folder in self.char_folders
        ]

        lineinfile.add_line_to_file(
            filepath="src/CharacterSelect.asm",
            line="\t"+"\n\t".join(main_sizes),
            inserter=lineinfile.AfterFirst(r".*ADD NEW CHARACTERS HERE")
        )

        model_req_strings = [
            f"add_alt_req_list(Character.id.{character.upper()}, ../build/extra_characters/{character}/MODEL_REQ)" for character in self.char_folders
        ]

        lineinfile.add_line_to_file(
            filepath="src/CharacterSelect.asm",
            line="\n\t// EXTRA\n\t"+"\n\t".join(model_req_strings),
            inserter=lineinfile.AfterLast(r".*add_alt_req_list\(Character.*")
        )

        lineinfile.add_line_to_file(
            filepath="src/CharacterSelect.asm",
            line="\t"+"\n\t".join(self.char_proc.add_to_css_strings),
            inserter=lineinfile.AfterLast(r".*ADD NEW CHARACTERS HERE")
        )

        # Do NOT shrink Sonic's alt_malloc_table entry: loading him also loads Classic Sonic's main
        # file and its dependencies, 0x4D650 bytes in total.

        # On the character select screens each character gets exactly its alt_malloc_table size (+
        # 0x1000), so an entry that is too small overwrites the next character. Metal Mario's request
        # list also loads Mario's file 0xCA, which the entry doesn't account for.
        with open("src/CharacterSelect.asm", 'r', encoding='utf-8') as f:
            css = f.read()
        css, count = re.subn(r"(?m)^(\s*dw\s.*?)(\s*// 0x0D - METAL)$", r"\g<1> + 0x19A0\g<2>", css)
        if count != 1:
            raise RuntimeError("CharacterSelect.asm: alt_malloc_table entry 0x0D - METAL not found")
        with open("src/CharacterSelect.asm", 'w', encoding='utf-8') as f:
            f.write(css)

        # Increase dynamic css heap size (on the CSS, only characters bigger than this are placed
        # from the top of the shared area)
        lineinfile.add_line_to_file(
            filepath="src/CharacterSelect.asm",
            line=f'\t\tconstant HEAP_SIZE(0x0001D000)',
            regexp=r'.*constant HEAP_SIZE\(.*\)'
        )

        # increase_heap_ moves the main heap through: vanilla RAM -> expansion RAM -> leftover
        # vanilla RAM. When the leftover RAM overflowed, it restarted expansion RAM from
        # custom_heap_address, where files loaded earlier live, so new files were loaded on top of
        # them. Save where expansion RAM left off and resume from there.
        # If neither region fits, the game now hangs instead of corrupting memory.
        lineinfile.add_line_to_file(
            filepath="src/CharacterSelect.asm",
            line="\t"+"\n\t".join([
                'dw 0x00000000 // initialized to 0, will be set to expansion expansion RAM end address',
                'dw 0x00000000 // expansion RAM free address to resume from, set when we leave expansion RAM'
            ]),
            regexp=r'\s*dw 0x00000000 // initialized to 0, will be set to expansion expansion RAM end address'
        )
        lineinfile.add_line_to_file(
            filepath="src/CharacterSelect.asm",
            line="\t\t"+"\n\t\t".join([
                'li      at, expansion_expansion_ram // at = expansion expansion RAM info',
                'lw      at, 0x0008(at)              // at = expansion RAM resume address, 0 if first time',
                'bnez    at, _resume_expansion       // if we were in expansion RAM before, continue from there',
                'nop',
                'OS.read_word(custom_heap_address, at) // at = free memory start',
                '_resume_expansion:'
            ]),
            regexp=r'\s*OS\.read_word\(custom_heap_address, at\) // at = free memory start'
        )
        lineinfile.add_line_to_file(
            filepath="src/CharacterSelect.asm",
            line='\t\tsw      v1, 0x0008(t9)              // save expansion RAM free address to resume from later',
            inserter=lineinfile.AfterFirst(
                r'\s*li\s+t9, expansion_expansion_ram // t9 = expansion expansion RAM info')
        )
        lineinfile.add_line_to_file(
            filepath="src/CharacterSelect.asm",
            line='\t\tsw      r0, 0x0008(at)              // clear expansion RAM resume address',
            inserter=lineinfile.AfterFirst(r'\s*sw\s+r0, 0x0000\(at\)\s+// clear start address')
        )

        # Character select screen memory. Loading characters up front or for good left too little for
        # everything else, so characters load when hovered.

        # No second loading pass (it loaded characters for good until the heap reached
        # 0x80780000). Jumping to the loader's exit keeps the registers as before.
        lineinfile.add_line_to_file(
            filepath="src/CharacterSelect.asm",
            line='\t\tjal     load_additional_characters_._end // no second loading pass',
            regexp=r'\s*jal\s+load_additional_characters_\._loop'
        )

        # Characters too big to have been loaded dynamically before are no longer loaded up front
        lineinfile.add_line_to_file(
            filepath="src/CharacterSelect.asm",
            line='\t\tb       _next                       // large characters load when first hovered',
            regexp=r'\s*b\s+_load\s+// otherwise, load this large character'
        )

        with open("src/CharacterSelect.asm", 'r', encoding='utf-8') as f:
            css = f.read()

        def replace_once(pattern, new, what):
            nonlocal css
            css, count = re.subn(pattern, lambda m: new, css, flags=re.DOTALL)
            if count != 1:
                raise RuntimeError(f"CharacterSelect.asm: {what} not found")

        # On the character select screens every character goes in the shared area (see
        # extra_imports/CSSCharacterMemory.asm); other screens load normally, the area doesn't exist there.
        # Replaces the "is the heap above 0x80780000" check.
        replace_once(
            r"lui\s+t7, 0x8078[^\n]*\n\s*li\s+t8, 0x800465E8[^\n]*\n\s*lw[^\n]*\n\s*sltu\s+t8, t7, t8[^\n]*(?=\n\s*beqz\s+t8, _normal_load)",
            "\n        ".join([
                "// only t7 and t8 are free here: the game keeps at and others live across this hook",
                "OS.read_byte(Global.current_screen, t8)",
                "addiu   t8, t8, -Global.screen.VS_CSS // VS, 1P, Training, BTT, BTP CSS are consecutive",
                "sltiu   t8, t8, 0x0005              // t8 = 1 on a character select screen"]),
            "heap threshold check")

        # a slot sized for the character, instead of one of the fixed size slots
        replace_once(
            r"jal\s+get_free_heap_slot_\s+// v0 = unassigned heap slot.*?(?=_use_alt_heap:\n)",
            "\n".join([
                "jal     CSSCharacterMemory.alloc_slot_ // v0 = slot for this character, or 0",
                "        nop",
                "        bnezl   v0, _use_alt_heap           // if we got a slot, use it",
                "        lw      t0, 0x0000(v0)              // t0 = custom heap struct",
                "        lw      v0, 0x0008(sp)              // else load normally",
                "        lw      ra, 0x0004(sp)",
                "        b       _normal_load",
                "        addiu   sp, sp, 0x0020",
                "",
                "        "]),
            "slot selection")

        # reserve the area instead of carving fixed size slots by moving the heap's free pointer
        # (which had no bounds check)
        replace_once(
            r"li\s+a0, dynamic_css\.heap_struct_0\s+lli\s+s2.*?addiu\s+a0, a0, 0x0010\s+// heap_struct\+\+\n",
            "\n".join([
                "jal     CSSCharacterMemory.reserve_",
                "        nop",
                ""]),
            "slot setup")


        if options.DEFERRED_LOADING:
            # The stock counter reads the icon from the port's fighter, which is the previous character's while
            # the new one is loading (extra_imports/DeferredLoad.asm): show nothing until then
            replace_once(
                r"lw\s+s3, 0x0048\(s2\)[^\n]*selected character_id",
                "\n".join([
                    "lw      s3, 0x0048(s2)              // s3 = selected character_id",
                    "        li      t6, DeferredLoad.pend",
                    "        sll     t7, s0, 0x0002",
                    "        addu    t6, t6, t7",
                    "        lw      t6, 0x0000(t6)              // t6 = character this port waits for, or -1",
                    "        bgezl   t6, pc() + 8",
                    "        lli     s3, Character.id.NONE"]),
                "stock counter character")

        with open("src/CharacterSelect.asm", 'w', encoding='utf-8') as f:
            f.write(css)

        # Tag Team's queue icons, for the same reason as the stock counter
        with open("src/TagTeam.asm", 'r', encoding='utf-8') as f:
            tag_team = f.read()
        if options.DEFERRED_LOADING:
            for pattern, new, what in [
                # not cached while loading, DeferredLoad calls update_slot_ again afterwards
                (r"(\n            _update_icon_cache:\n)",
                 "            li      t4, DeferredLoad.pend\n"
                 "            sll     t6, a1, 0x0002\n"
                 "            addu    t4, t4, t6\n"
                 "            lw      t4, 0x0000(t4)\n"
                 "            bgez    t4, _end\n"
                 "            nop\n", "icon cache"),
                # confirming a slot moves the queue on: finish the load first
                (r"(\n            _select_with_token:\n.*?bne\s+t0, t1, _end_select_with_token[^\n]*\n\s*nop\n)",
                 "            jal     DeferredLoad.flush_\n"
                 "            or      a0, s1, r0                  // a0 = held_port_id\n", "token select")]:
                tag_team, count = re.subn(pattern, lambda m: m.group(1) + new, tag_team, flags=re.DOTALL)
                if count != 1:
                    raise RuntimeError(f"TagTeam.asm: {what} not found")
        # Remix's character swap puts the destroyed fighter struct's "next" link back before making the new
        # fighter, which gets that struct again: the allocator then takes the old link as its next free
        # struct, even when it's in use. In time the list of structs loops on itself and whatever walks it
        # hangs. Put the link back after the new fighter is made instead.
        for pattern, new, what in [
            (r"\n\s*lw\s+t7, 0x00B4\(sp\)[^\n]*\n\s*sw\s+t7, 0x0000\(a1\)\s*// restore next player struct", "",
             "early link restore"),
            (r"(sw\s+a0, 0x00AC\(sp\)\s*// save player object\n\s*lw\s+a0, 0x00AC\(sp\)[^\n]*\n\s*lw\s+a1, 0x0084\(a0\)[^\n]*\n)",
             r"\1        lw      t7, 0x00B4(sp)              // t7 = next player struct\n"
             "        sw      t7, 0x0000(a1)              // restore it, now that the struct is in use again\n",
             "link restore")]:
            tag_team, count = re.subn(pattern, new, tag_team)
            if count != 1:
                raise RuntimeError(f"TagTeam.asm: {what} not found")
        with open("src/TagTeam.asm", 'w', encoding='utf-8') as f:
            f.write(tag_team)

        if options.DEFERRED_LOADING:
            # A port's first character loads in the background too, so it can be named before it has a fighter:
            # finish the load before code that uses the fighter
            for path, patches in [
                ("src/Costumes.asm", [
                    (r"\n        _end:\n(?=\s*lw\s+a0, 0x0008\(s0\)\s*// a0 = player object\n\s*addu\s+a1, v0, r0)",
                     "\n        _end:\n"
                     "        addiu   sp, sp, -0x0020\n"
                     "        sw      ra, 0x001C(sp)\n"
                     "        jal     DeferredLoad.flush_panel_\n"
                     "        or      a0, s0, r0                  // a0 = panel\n"
                     "        lw      ra, 0x001C(sp)\n"
                     "        addiu   sp, sp, 0x0020\n")]),
                ("src/CharacterSelectDebugMenu.asm", [
                    (r"(?=\n        or      a0, r0, t1[^\n]*\n        lw      a3, 0x0040\(a1\))",
                     "\n        jal     DeferredLoad.flush_panel_\n"
                     "        lw      a0, 0x0040(a1)              // a0 = panel struct"),
                    (r"(?=\n        lw      t0, 0x004C\(t1\)[^\n]*\n        lw      a3, 0x0040\(t1\))",
                     "\n        jal     DeferredLoad.flush_panel_\n"
                     "        lw      a0, 0x0040(t1)              // a0 = panel struct")])]:
                with open(path, 'r', encoding='utf-8') as f:
                    source = f.read()
                for pattern, new in patches:
                    source, count = re.subn(pattern, lambda m: new, source)
                    if count != 1:
                        raise RuntimeError(f"{path}: fighter use not found ({pattern})")
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(source)

        idStrings = []
        offsetStrings = []
        xyStrings = []
        dwStrings = []

        LAST_SERIES_ID = 0
        with open("src/CharacterSelect.asm", 'r', encoding='utf-8') as f:
            lines = f.readlines()

            in_scope = False
            constant = ''

            for i, line in enumerate(lines):
                if "scope series_logo" in line:  # Detect the scope
                    in_scope = True

                if in_scope and 'constant' in line:  # Detect the last constant
                    constant = line

                if in_scope and line.strip() == '':  # Update id with last constant's value if line is empty
                    match = re.search(r'(\d[0-9]*)', constant)
                    self.LAST_SERIES_ID = int(match.group(0))
                    break

        for cf, series_texture in self.char_proc.character_series_textures.items():
            self.LAST_SERIES_ID += 1
            idStrings.append(
                f'constant {cf.upper()}({self.LAST_SERIES_ID})'
            )

            offsetStrings.append(
                f'constant {cf.upper()}({series_texture.get("offset")})'
            )

            xyStrings.append(
                f'constant X_{cf.upper()}({series_texture.get("x")})'
            )

            xyStrings.append(
                f'constant Y_{cf.upper()}({series_texture.get("y")})'
            )

            dwStrings.append(
                f'dw offset.{cf.upper()}, position.X_{cf.upper()}, position.Y_{cf.upper()}'
            )

        for sf, series_texture in self.stage_proc.stage_series_textures.items():
            self.LAST_SERIES_ID += 1
            idStrings.append(
                f'constant {sf.upper()}({self.LAST_SERIES_ID})'
            )

            offsetStrings.append(
                f'constant {sf.upper()}({series_texture.get("offset")})'
            )

            xyStrings.append(
                f'constant X_{sf.upper()}({series_texture.get("x")})'
            )

            xyStrings.append(
                f'constant Y_{sf.upper()}({series_texture.get("y")})'
            )

            dwStrings.append(
                f'dw offset.{sf.upper()}, position.X_{sf.upper()}, position.Y_{sf.upper()}'
            )

        add_to_scope_on_empty("src/CharacterSelect.asm",
                              "scope series_logo", idStrings)
        add_to_scope("src/CharacterSelect.asm", "scope offset", offsetStrings)
        add_to_scope("src/CharacterSelect.asm", "scope position", xyStrings)

        lineinfile.add_line_to_file(
            filepath="src/CharacterSelect.asm",
            line="\t\t"+"\n\t\t".join(dwStrings),
            inserter=lineinfile.AfterLast(
                r"^\s*(dw offset)\.*")
        )

        add_to_scope("src/CharacterSelect.asm", "scope portrait_offsets",
                     ["// extra"] + self.char_proc.character_portrait_defs)

        offsetStrings = []
        variantStrings = []
        for cf, variant_icon in self.char_proc.css_dpad_icons.items():
            offsetStrings.append(
                f"constant {cf.upper()}(0x{variant_icon:0X} + 0x10)"
            )

            variantStrings.append(
                f"\t\tlli     t2, Character.id.{cf.upper()}\n"
                f"\t\tbeql    a1, t2, _draw_icon          // If {cf.upper()}, then draw {cf.upper()} stock icon\n"
                f"\t\taddiu   a1, at, VARIANT_ICON_OFFSET.{cf.upper()} // a1 = {cf.upper()} footer struct"
            )

        add_to_scope("src/CharacterSelect.asm",
                     "scope VARIANT_ICON_OFFSET", offsetStrings)

        lineinfile.add_line_to_file(
            filepath="src/CharacterSelect.asm",
            line="\n".join(variantStrings),
            inserter=lineinfile.AfterLast(r".*// a1 = ROY footer struct")
        )

        # CharacterDataScreen.asm
        lineinfile.add_line_to_file(
            filepath="src/CharacterDataScreen.asm",
            line="\t// Extra characters\n\t" +
            "\n\t".join(self.char_proc.character_data_screen_defs) +
            "\n\t",
            inserter=lineinfile.BeforeLast(
                r".*extend_tables\(\)")
        )

        lineinfile.add_line_to_file(
            filepath="src/CharacterDataScreen.asm",
            line="\t// Extra characters\n\t" +
            "\n\t".join(self.char_proc.character_data_screen_order),
            inserter=lineinfile.AfterLast(
                r".*set_char_order\(.*\)")
        )

        lineinfile.add_line_to_file(
            filepath="src/CharacterDataScreen.asm",
            line="\t\t" +
            "\n\t\t".join(self.char_proc.data_screen_big_border_defs),
            inserter=lineinfile.AfterLast(
                r".*// branch to use large border")
        )

        self.audio_proc.patch_bgm_asm()

        # FGM.asm - character sounds, then stage sounds, then extra import sounds
        # (matches the order LAST_SFX_ID was advanced, so the generated FGM ids stay correct).
        lineinfile.add_line_to_file(
            filepath="src/FGM.asm",
            line="\t"+"\n\t".join(
                self.char_proc.sound_add_list + self.stage_proc.sound_add_list +
                self.item_proc.sound_add_list + self.import_proc.sound_add_list),
            inserter=lineinfile.AfterLast(
                r"^\s*(add_sound|add_fgm|add_sound_advanced)\(.*")
        )

        # FGM.asm - keep the ADPCM codebooks 8-byte aligned in RAM. write_sounds()
        # moves vanilla predictor blocks + appends the new ones into the RAM
        # segment wherever the code before it ends; the RSP loads a book with
        # aLoadADPCM (DMA, low 3 address bits ignored on real HW / ares), so a
        # book at addr%8 == 4 is read 4 bytes early -> wrong coefficients ->
        # every such SFX crackles in ares (HLE mupen reads the exact address).
        # Moved blocks keep their offset-within-CTL alignment; new blocks are
        # 0xA8 each with the book at +0, so start them 16-aligned.
        lineinfile.add_line_to_file(
            filepath="src/FGM.asm",
            line="\t\tfill ((PREDICTORS - CTL_TABLE) - (pc() - CTL_TABLE_PC)) & 0xF, 0x00 // Extra: book alignment",
            inserter=lineinfile.BeforeFirst(r"^\s*predictors_moved:")
        )
        lineinfile.add_line_to_file(
            filepath="src/FGM.asm",
            line="\t\tfill (0 - pc()) & 0xF, 0x00 // Extra: book alignment",
            inserter=lineinfile.BeforeFirst(r"^\s*predictors_extended:")
        )

        # resultsscreen.asm
        lineinfile.add_line_to_file(
            filepath="src/resultsscreen.asm",
            line="\t"+"\n\t".join(self.char_proc.results_screen_defs),
            inserter=lineinfile.AfterLast(r".*ADD NEW CHARACTERS HERE")
        )

        lineinfile.add_line_to_file(
            filepath="src/resultsscreen.asm",
            line="\t\t"+"\n\t\t".join(self.char_proc.results_j_win_defs),
            inserter=lineinfile.AfterLast(r".*// a0 = offset to \"WIN!\"")
        )

        offsetStrings = []
        zoomStrings = []
        colorStrings = []

        for cf, series_model in self.char_proc.character_series_models.items():
            offsetStrings.append(
                f'constant {cf.upper()}({series_model.get("offset")})'
            )

            zoomStrings.append(
                f'constant {cf.upper()}({series_model.get("zoom")})'
            )

            colorStrings.append(
                f'constant {cf.upper()}({series_model.get("color")})'
            )

        add_to_scope("src/resultsscreen.asm", "series_logo:", offsetStrings)
        add_to_scope("src/resultsscreen.asm", "series_logo_zoom:", zoomStrings)
        add_to_scope("src/resultsscreen.asm",
                     "series_logo_color:", colorStrings)

        # yoshishared.asm
        # yoshi_jump
        lineinfile.add_line_to_file(
            filepath="src/yoshishared.asm",
            line="\t"+"\n\t".join(self.char_proc.yoshi_jump_defs),
            inserter=lineinfile.AfterLast(
                r".*beq     a0, v0, _yoshi_dj_1")
        )
        # yoshi_shield
        _shield_inserter_patterns = [
            r".*beq     t7, at, _yoshi_shield_1",
            r".*beq     t9, at, _yoshi_shield_2",
            r".*beq     t6, at, _yoshi_shield_3",
            r".*beq     t8, at, _yoshi_shield_4",
            r".*beq     t1, at, _yoshi_shield_5",
            r".*beq     t7, at, _yoshi_shield_6",
            r".*beq     v1, at, _yoshi_shield_7",
            r".*beq     t8, at, _yoshi_shield_8",
        ]
        for i, pattern in enumerate(_shield_inserter_patterns):
            lineinfile.add_line_to_file(
                filepath="src/yoshishared.asm",
                line="\t"+"\n\t".join(self.char_proc.yoshi_shield_defs[i]),
                inserter=lineinfile.AfterLast(pattern)
            )
        # yoshi_grab
        lineinfile.add_line_to_file(
            filepath="src/yoshishared.asm",
            line="\t"+"\n\t".join(self.char_proc.yoshi_grab1_defs),
            inserter=lineinfile.AfterLast(
                r".*beq     at, v0, _yoshi_grab_1")
        )
        lineinfile.add_line_to_file(
            filepath="src/yoshishared.asm",
            line="\t"+"\n\t".join(self.char_proc.yoshi_grab2_defs),
            inserter=lineinfile.AfterLast(
                r".*beq     at, v0, _yoshi_grab_2")
        )
        lineinfile.add_line_to_file(
            filepath="src/yoshishared.asm",
            line="\t"+"\n\t".join(self.char_proc.yoshi_throw1_defs),
            inserter=lineinfile.AfterLast(
                r".*beq     at, v0, _yoshi_throw_1")
        )
        # yoshi_recover
        lineinfile.add_line_to_file(
            filepath="src/yoshishared.asm",
            line="\t"+"\n\t".join(self.char_proc.yoshi_recover_defs),
            inserter=lineinfile.AfterLast(
                r".*beq     at, v0, _yoshi_recover_1")
        )
        # yoshi_upspecial
        lineinfile.add_line_to_file(
            filepath="src/yoshishared.asm",
            line="\t"+"\n\t".join(self.char_proc.yoshi_upspecial_defs),
            inserter=lineinfile.AfterLast(
                r".*li      a1, upspecial_struct_jyoshi     // JYOSHI File Pointer placed in correct location")
        )
        lineinfile.add_line_to_file(
            filepath="src/yoshishared.asm",
            line="\t"+"\n\t".join(self.char_proc.yoshi_upspecialstruct_defs),
            inserter=lineinfile.BeforeLast(
                ".*}")
        )
        # yoshi_downspecial
        lineinfile.add_line_to_file(
            filepath="src/yoshishared.asm",
            line="\t"+"\n\t".join(self.char_proc.yoshi_downspecial_defs),
            inserter=lineinfile.AfterLast(
                r".*li      a1, downspecial_struct_jyoshi   // JYOSHI File Pointer placed in correct location")
        )
        lineinfile.add_line_to_file(
            filepath="src/yoshishared.asm",
            line="\t"+"\n\t".join(self.char_proc.yoshi_downspecialstruct_defs),
            inserter=lineinfile.BeforeLast(
                ".*}")
        )

        # dkshared.asm
        # cargo_hold_fix_1
        lineinfile.add_line_to_file(
            filepath="src/dkshared.asm",
            line="\t"+"\n\t".join(self.char_proc.dk_cargo_defs_1),
            inserter=lineinfile.AfterLast(
                r".*beq\s*v0, at, _dkcargo_jump_1.*")
        )
        # cargo_hold_fix_2
        lineinfile.add_line_to_file(
            filepath="src/dkshared.asm",
            line="\t"+"\n\t".join(self.char_proc.dk_cargo_defs_2),
            inserter=lineinfile.AfterLast(
                r".*beq\s*v0, at, _dkcargo_jump_2.*")
        )
        # cargo_item_fix_1
        lineinfile.add_line_to_file(
            filepath="src/dkshared.asm",
            line="\t"+"\n\t".join(self.char_proc.dk_cargo_defs_3),
            inserter=lineinfile.AfterLast(
                r".*beq\s*v0, at, _item_jump_1.*")
        )
        # cargo_item_fix_2
        lineinfile.add_line_to_file(
            filepath="src/dkshared.asm",
            line="\t"+"\n\t".join(self.char_proc.dk_cargo_defs_4),
            inserter=lineinfile.AfterLast(
                r".*beq\s*v0, at, _item_jump_2.*")
        )
        # cargo_item_fix_3
        lineinfile.add_line_to_file(
            filepath="src/dkshared.asm",
            line="\t"+"\n\t".join(self.char_proc.dk_cargo_defs_5),
            inserter=lineinfile.AfterLast(
                r".*beq\s*v0, at, _item_jump_3.*")
        )
        # cargo_item_fix_4
        lineinfile.add_line_to_file(
            filepath="src/dkshared.asm",
            line="\t"+"\n\t".join(self.char_proc.dk_cargo_defs_6),
            inserter=lineinfile.AfterLast(
                r".*beq\s*v0, at, _item_jump_4.*")
        )
        # cargo_item_fix_5
        lineinfile.add_line_to_file(
            filepath="src/dkshared.asm",
            line="\t"+"\n\t".join(self.char_proc.dk_cargo_defs_7),
            inserter=lineinfile.AfterLast(
                r".*beq\s*v0, at, _item_jump_5.*")
        )
        # cargo_item_fix_6
        lineinfile.add_line_to_file(
            filepath="src/dkshared.asm",
            line="\t"+"\n\t".join(self.char_proc.dk_cargo_defs_8),
            inserter=lineinfile.AfterLast(
                r".*beq\s*v0, at, _item_jump_6.*")
        )
        # fully_charged_check_
        lineinfile.add_line_to_file(
            filepath="src/dkshared.asm",
            line="\t"+"\n\t".join(self.char_proc.dk_fully_charged_defs),
            inserter=lineinfile.BeforeFirst(
                r".*beq\s*v0, at, j_0x800EAC64\s*// if JDK, take DK branch.*")
        )
        # kirby_power_check_flash_
        lineinfile.add_line_to_file(
            filepath="src/dkshared.asm",
            line="\t"+"\n\t".join(self.char_proc.dk_kirby_flash_defs),
            inserter=lineinfile.BeforeFirst(
                r".*beq\s*v1, at, j_0x800E9A18\s*// if JDK, take DK branch.*")
        )
        # kirby_power_change_
        lineinfile.add_line_to_file(
            filepath="src/dkshared.asm",
            line="\t"+"\n\t".join(self.char_proc.dk_kirby_power_defs),
            inserter=lineinfile.BeforeFirst(
                r".*beq\s*v0, at, j_0x80161EF0\s*// if JDK, take DK branch.*")
        )
        # giant_punch_fix_1
        lineinfile.add_line_to_file(
            filepath="src/dkshared.asm",
            line="\t"+"\n\t".join(self.char_proc.dk_giant_punch_defs),
            inserter=lineinfile.AfterLast(
                r".*beq\s*v0, at, check_action_giant_punch_.*")
        )
        # cpu_fix_2
        lineinfile.add_line_to_file(
            filepath="src/dkshared.asm",
            line="\t"+"\n\t".join(self.char_proc.dk_cpu_fix_2_defs),
            inserter=lineinfile.AfterLast(
                r".*beq\s*v1, at, _cpu_2.*")
        )

        # Inject patches related to Kirby clones
        kirby_shared.Inject()

        # Kirby copy-ability hats / Kirby actions of extra characters
        kirby_hats.patch_src()

        # Training.asm
        nameStrings = []
        dwStrings = []
        dbStrings = []
        idStrings = []
        registerCharacterStrings = []

        for i, cf in enumerate(self.char_folders):
            nameStrings.append(
                f'string_{cf.lower().replace(" ", "_")}:; '
                f'char_Ex{i:02X}:; db "{self.char_proc.character_names[i]}", 0x00'
            )

            dwStrings.append(
                f'dw char_Ex{i:02X}'
            )

            dbStrings.append(
                f'db Character.id.{cf.upper()}'
            )

            idStrings.append(
                f'db id.{cf.upper()}'
            )

            registerCharacterStrings.append(
                f'register_character_id({cf.upper()})'
            )

        lineinfile.add_line_to_file(
            filepath="src/Training.asm",
            line="\t"+"\n\t".join(nameStrings),
            inserter=lineinfile.AfterLast(r".*string_.*0x00")
        )

        lineinfile.add_line_to_file(
            filepath="src/Training.asm",
            line="\t"+"\n\t".join(dwStrings),
            inserter=lineinfile.BeforeLast(r".*dw char_0x0D.*")
        )

        lineinfile.add_line_to_file(
            filepath="src/Training.asm",
            line="\t"+"\n\t".join(dbStrings),
            inserter=lineinfile.BeforeLast(r".*db Character\.id\.METAL.*")
        )

        lineinfile.add_line_to_file(
            filepath="src/Training.asm",
            line="\t"+"\n\t".join(idStrings),
            inserter=lineinfile.AfterLast(r".*// ADD NEW CHARACTERS.*")
        )

        lineinfile.add_line_to_file(
            filepath="src/Training.asm",
            line="\t\t"+"\n\t\t".join(registerCharacterStrings),
            inserter=lineinfile.AfterFirst(r".*// ADD BONUS CHARACTERS HERE.*")
        )

        # SwordTrail.asm
        lineinfile.add_line_to_file(
            filepath="src/SwordTrail.asm",
            line="\t"+"\n\t".join(self.char_proc.sword_trail_add_list),
            inserter=lineinfile.AfterLast(r'^\s*add_sword_trail\(')
        )

        # Costumes.asm
        costume_list = [
            f"db 0x{(self.char_proc.character_skins[n]-1):02X} // {c.upper()}" for n, c in enumerate(self.char_folders)
        ]

        lineinfile.add_line_to_file(
            filepath="src/Costumes.asm",
            line="\t\t"+"\n\t\t".join(costume_list),
            inserter=lineinfile.BeforeFirst(r'^\s*// Polygons')
        )

        # SinglePlayer.asm
        lineinfile.add_line_to_file(
            filepath="src/SinglePlayer.asm",
            line="\t\t// Extra characters\n\t\t"+
            "\n\t\t".join(self.char_proc.character_1p_name_defs),
            inserter=lineinfile.BeforeFirst(r'.*// Duo Teams')
        )

        lineinfile.add_line_to_file(
            filepath="src/SinglePlayer.asm",
            line="\n\t\t// Extra bosses\n\t\t"+
            "\n\t\t".join(self.char_proc.character_1p_boss_name_defs),
            inserter=lineinfile.BeforeFirst(r'.*// Duo Teams')
        )

        lineinfile.add_line_to_file(
            filepath="src/SinglePlayer.asm",
            line="\t"+"\n\t".join(self.char_proc.singleplayer_additions),
            inserter=lineinfile.AfterLast(r'^\s*add_to_single_player\(.*')
        )

        lineinfile.add_line_to_file(
            filepath="src/SinglePlayer.asm",
            line="\t\t" +
            "\n\t\t".join(
                self.char_proc.singleplayer_name_width_defs["normal"]),
            inserter=lineinfile.BeforeLast(
                r'.*// use normal width otherwise.*')
        )

        add_to_scope("src/SinglePlayer.asm", "name_delay",
                     ["// Extra characters"] + self.char_proc.character_1p_delay_defs)

        # SinglePlayerModes.asm
        lineinfile.add_line_to_file(
            filepath="src/SinglePlayerModes.asm",
            line="\t" +
            "\n\t".join(self.char_proc.singleplayer_remix_match_defs),
            inserter=lineinfile.BeforeLast(
                r".*// Add entry here if a new variant.type.NA character is added UPDATE.*")
        )

        lineinfile.add_line_to_file(
            filepath="src/SinglePlayerModes.asm",
            line="\t\t" +
            "\n\t\t".join(self.char_proc.singleplayer_name_width_defs["team"]),
            inserter=lineinfile.BeforeLast(r'.*b       _adjust_footer_team.*')
        )

        lineinfile.add_line_to_file(
            filepath="src/SinglePlayerModes.asm",
            line="\t\t" +
            "\n\t\t".join(
                self.char_proc.singleplayer_name_width_defs["giant"]),
            inserter=lineinfile.BeforeLast(r'.*b       _done_giant.*')
        )

        add_to_scope("src/SinglePlayerModes.asm", "progress_icon",
                     self.char_proc.character_1p_icon_defs)
        add_to_scope("src/SinglePlayerModes.asm", "progress_icon",
                     self.char_proc.character_1p_boss_icon_defs)
        add_to_label_on_empty("src/SinglePlayerModes.asm", "duo_array",
                              self.char_proc.character_1p_duo_parameter_defs)
        add_to_label_on_empty("src/SinglePlayerModes.asm", "team_array",
                              self.char_proc.character_1p_team_parameter_defs)

        # SinglePlayer.asm - 1P clear images
        if self.char_proc.ending_image_defs:
            lineinfile.add_line_to_file(
                filepath="src/SinglePlayer.asm",
                line="\t" + "\n\t".join(self.char_proc.ending_image_defs),
                inserter=lineinfile.AfterLast(
                    r".*set_ending_image\(Character\.id\..*")
            )

        self.add_gallery_entries(self.char_proc.gallery_entries)

        # TwelveCharBattle.asm
        lineinfile.add_line_to_file(
            filepath="src/TwelveCharBattle.asm",
            line="\t"+"\n\t".join(self.char_proc.character_12cb_defs),
            inserter=lineinfile.AfterLast(r".*// ADD NEW CHARACTERS HERE.*")
        )

        # TagTeam.asm
        lineinfile.add_line_to_file(
            filepath="src/TagTeam.asm",
            line="\t// Extra characters\n\t" +
            "\n\t".join(self.char_proc.character_tag_team_preloads) +
            "\n\t",
            inserter=lineinfile.BeforeLast(r".*process_preloads().*")
        )

        # CharEnvColor.asm
        for char in self.char_proc.character_cloaking_fix:
            char_fix = self.char_proc.character_cloaking_fix[char]

            lineinfile.add_line_to_file(
                filepath="src/CharEnvColor.asm",
                line="\t"+"\n\t".join(char_fix["struct_defs"])+"\n",
                inserter=lineinfile.BeforeLast(
                    r".*scope custom_display_lists_struct_*")
            )

            lineinfile.add_line_to_file(
                filepath="src/CharEnvColor.asm",
                line="\t\t"+"\n\t\t".join(char_fix["fix_defs"]),
                inserter=lineinfile.BeforeLast(
                    r".*// skip if no fixing necessary*")
            )

            lineinfile.add_line_to_file(
                filepath="src/CharEnvColor.asm",
                line="\t\t"+"\n\t\t".join(char_fix["clear_defs"]),
                inserter=lineinfile.AfterLast(
                    r".*// if JKIRBY, clear JKIRBY's custom display lists*")
            )

            lineinfile.add_line_to_file(
                filepath="src/CharEnvColor.asm",
                line="\t\t"+"\n\t\t".join(char_fix["clear_asm"]),
                inserter=lineinfile.BeforeLast(r".*_clear_kirby:*")
            )

    def add_gallery_entries(self, entries):
        """Appends characters' 1P clear images to the end of the Gallery."""
        if not entries:
            return

        with open("src/Gallery.asm", 'r', encoding='utf-8') as f:
            gallery = f.read()

        size_match = re.search(r"constant id_table\.SIZE\((\d+)\)", gallery)
        old_size = int(size_match.group(1))
        new_size = old_size + len(entries)

        gallery = gallery.replace(
            size_match.group(0), f"constant id_table.SIZE({new_size})", 1)

        # BGM arrays go after the last one (bgm_remix), before its OS.align
        bgm_arrays = ""
        for entry in entries:
            bgm_arrays += f"\n    bgm_extra_{entry['character'].lower()}:\n"
            bgm_arrays += f"    dh {len(entry['bgm'])}".ljust(44) + \
                "// number of BGM\n"
            bgm_arrays += "".join(f"    dh {bgm}\n" for bgm in entry['bgm'])
        gallery = re.sub(
            r"(\n    bgm_remix:\n(?:    dh .*\n)+)",
            lambda m: m.group(1) + bgm_arrays, gallery, count=1)

        gallery = re.sub(
            r"(\n    dw bgm_remix.*\n)",
            lambda m: m.group(1) + "".join(
                f"    dw bgm_extra_{e['character'].lower()}".ljust(44) +
                f"// {e['name']}\n" for e in entries),
            gallery, count=1)

        gallery = re.sub(
            r"(\n    id_table:\n(?:.*\n)*?    db Character\.id\.BOSS\n)",
            lambda m: m.group(1) + "".join(
                f"    db Character.id.{e['character']}\n" for e in entries),
            gallery, count=1)

        with open("src/Gallery.asm", 'w', encoding='utf-8') as f:
            f.write(gallery)

        # Toggles.asm - names and index range for "View Gallery"
        with open("src/Toggles.asm", 'r', encoding='utf-8') as f:
            toggles = f.read()

        toggles = re.sub(
            r"(\n    string_table_gallery:\n(?:    dw .*\n)+)",
            lambda m: m.group(1) + "".join(
                f"    dw gallery_extra_{e['character'].lower()}\n" for e in entries),
            toggles, count=1)

        toggles = re.sub(
            r'(\n    remix:; db "Remix", 0x00\n)',
            lambda m: m.group(1) + "".join(
                f"    gallery_extra_{e['character'].lower()}:; "
                f"db \"{e['name']}\", 0x00\n" for e in entries),
            toggles, count=1)

        toggles = toggles.replace(
            f"OS.FALSE, 0, {old_size - 1}, view_gallery,",
            f"OS.FALSE, 0, {new_size - 1}, view_gallery,", 1)

        with open("src/Toggles.asm", 'w', encoding='utf-8') as f:
            f.write(toggles)

    def _patch_extra_items(self):
        """Registers extra_items/ as standard items right after Remix's own:
        item code, add_item, item counts, default ON bits, spawn rates."""
        items = self.item_proc.items
        if not items:
            return
        remix_n = self.item_proc.remix_standard_items

        with open("src/Item.asm", encoding="utf-8") as f:
            item_asm = f.read()

        item_asm, n = re.subn(r"constant NUM_STANDARD_ITEMS\((\d+)\)",
                              f"constant NUM_STANDARD_ITEMS({remix_n + len(items)})", item_asm, count=1)
        assert n == 1, "Item.asm: NUM_STANDARD_ITEMS not found"

        # Item switch ON by default. Custom item j (0 = 0x2D) is bit 0x14 + j of the
        # vanilla mask while that fits in 32 bits (Item.MAX_NUM_STANDARD_ITEMS),
        # then bit j - MAX_NUM_STANDARD_ITEMS of the extended mask.
        max_std = int(re.search(r"constant MAX_NUM_STANDARD_ITEMS\((\d+)\)", item_asm).group(1))
        m = re.search(r"constant EXTENDED_ENABLED_BITMASK_DEFAULT\((0x[0-9A-Fa-f]+|\d+)\)", item_asm)
        default = int(m.group(1), 0)
        for j in range(remix_n, remix_n + len(items)):
            if j >= max_std:
                default |= 1 << (j - max_std)
            else:
                raise ValueError("extra item would land in the vanilla item bitmask (not supported)")
        item_asm = item_asm[:m.start(1)] + f"0x{default:08X}" + item_asm[m.end(1):]

        # Extra items can add weapons (Projectile.add_projectile), but Stages.asm
        # includes Item.asm before main.asm gets to Projectile.asm: include it first
        # (top level; it has an include guard)
        m = re.search(r"^scope Item \{", item_asm, re.M)
        if not m:
            raise RuntimeError("Item.asm: scope Item not found")
        item_asm = (item_asm[:m.start()] + 'include "Projectile.asm"         // (extra items: add_projectile)\n'
                    + item_asm[m.start():])

        # Item code (inside scope Item), before the add_item list
        marker = re.search(r"^\s*print \"=+ ITEMS =+", item_asm, re.M)
        includes = "    // Extra items (extra_items/)\n" + "\n".join(self.item_proc.item_includes()) + "\n\n"
        item_asm = item_asm[:marker.start()] + "\n" + includes + item_asm[marker.start():]

        # add_item right after the last Remix standard item (ids stay contiguous)
        m = re.search(r"^\s*add_item\(Stopwatch\).*$", item_asm, re.M)
        if not m:
            raise RuntimeError("Item.asm: add_item(Stopwatch) (last standard item) not found")
        adds = "".join(f"\n    add_item({it['name']})          // extra item" for it in items)
        item_asm = item_asm[:m.end()] + adds + item_asm[m.end():]

        with open("src/Item.asm", "w", encoding="utf-8") as f:
            f.write(item_asm)

        # Stages.asm: spawn rate on every stage (the per-stage macro writes the
        # standard items' rates in order)
        with open("src/Stages.asm", encoding="utf-8") as f:
            stages = f.read()
        m = re.search(r"^(\s*)db\s+default_item_rate\s*// stopwatch.*$", stages, re.M)
        if not m:
            raise RuntimeError("Stages.asm: stopwatch rate line not found")
        rates = "".join(f"\n{m.group(1)}db     {it['rate']}        // {it['name']} (extra item)" for it in items)
        stages = stages[:m.end()] + rates + stages[m.end():]
        with open("src/Stages.asm", "w", encoding="utf-8") as f:
            f.write(stages)

    def _patch_fighter_tint(self):
        """CharEnvColor.fighter_tint: lets a stage give each fighter its own env color (hazards.asm).

        While it's 1, a fighter's fog_color (player struct 0x0A8C, RGBA) is used instead of the stage's
        light color, if its alpha is FF. Don't set is_use_fogcolor for this: the game then skips
        Remix's env color hook, which also puts on the custom display lists of some models (Kazooie's
        wings...) at every draw. Without it those parts are left with their cut original lists."""
        path = "src/CharEnvColor.asm"
        with open(path, 'r', encoding='utf-8') as f:
            source = f.read()
        for pattern, new, what in [
            (r"(\n    scope state \{\n)",
             "\n    // smashremix-extra: 1 while the stage tints each fighter (its fog_color), see\n"
             "    // _patch_fighter_tint in character_appender.py. The stage sets it every frame.\n"
             "    fighter_tint:\n"
             "    dw 0\n"
             r"\1", "tables"),
            (r"(// t2 = moveset override value\n        beqz    t2, )_fix_parts( [^\n]*\n        nop\n)",
             r"\1_fighter_tint\2", "moveset check"),
            (r"(\n        _fix_parts:\n)",
             "\n        b       _fix_parts\n"
             "        nop\n\n"
             "        // smashremix-extra: a2 = the fighter's own tint, if the stage gives one\n"
             "        _fighter_tint:\n"
             "        li      t9, fighter_tint\n"
             "        lw      t9, 0x0000(t9)              // t9 = 1 if the stage tints fighters\n"
             "        beqz    t9, _fix_parts\n"
             "        lbu     t2, 0x0A8F(s8)              // t2 = tint alpha\n"
             "        lli     t9, 0x00FF\n"
             "        beql    t2, t9, _fix_parts          // if the fighter has a tint, use it\n"
             "        addiu   a2, s8, 0x0A8C              // a2 = its address\n"
             r"\1", "parts"),
            (r"(scope reset_custom_display_lists_: \{\n)",
             r"\1        li      a1, fighter_tint            // smashremix-extra: no tint until a stage sets it"
             "\n        sw      r0, 0x0000(a1)              // ~\n", "reset")]:
            source, count = re.subn(pattern, new, source)
            if count != 1:
                raise RuntimeError(f"{path}: fighter tint: {what} not found")
        with open(path, 'w', encoding='utf-8') as f:
            f.write(source)

    def _patch_stage_asm(self):
        self._patch_fighter_tint()
        # Item.asm
        num_items = 0

        with open("src/Item.asm", 'r', encoding='utf-8') as f:
            lines = f.readlines()

            for line in lines:
                m = re.match(r'.*constant NUM_ITEMS\((.*)\)', line)
                if m:
                    num_items = int(m.group(1), 10)

        lineinfile.add_line_to_file(
            filepath="src/Item.asm",
            line=f'\tconstant NUM_ITEMS({num_items}+{self.char_proc.items_added}+{len(self.stage_proc.item_add_list)}+{len(self.item_proc.items)})',
            regexp=r'.*constant NUM_ITEMS\(.*\)'
        )

        self._patch_extra_items()

        # Stage-registered custom items: splice the add_item(...) calls in after
        # the last one in src/Item.asm (inside scope Item, where the macro and
        # its origin constants are defined).
        if self.stage_proc.item_add_list:
            lineinfile.add_line_to_file(
                filepath="src/Item.asm",
                line="\t" + "\n\t".join(self.stage_proc.item_add_list),
                inserter=lineinfile.AfterLast(r'^\s*add_item\([A-Za-z]')
            )

        # Stages.asm
        # Get NUM_PAGES value
        num_pages = 0
        stages_per_page = 0

        with open("src/Stages.asm", 'r') as f:
            lines = f.readlines()

            for line in lines:
                m = re.match(r'.*constant NUM_PAGES\((.*)\)', line)
                if m:
                    num_pages = int(m.group(1), 16)
                m = re.match(r'.*constant NUM_ROWS\((.*)\)', line)
                if m:
                    num_rows = int(m.group(1), 16)
                m = re.match(r'.*constant NUM_COLUMNS\((.*)\)', line)
                if m:
                    num_columns = int(m.group(1), 16)

            stages_per_page = num_rows * num_columns

        # Variants ("Stage/remix", ...) don't get their own SSS slot.
        menu_stages = [s for s in self.stage_folders if "/" not in s]

        # -1 for the Random stage on the last slot of each page
        stages_per_extra_page = stages_per_page - 1
        pages_needed = -(-len(menu_stages) // stages_per_extra_page)

        num_pages += pages_needed

        lineinfile.add_line_to_file(
            filepath="src/Stages.asm",
            line=f'\tconstant NUM_PAGES(0x{num_pages:X})',
            regexp=r'.*constant NUM_PAGES\(.*\)'
        )

        max_stage_id = 0

        with open("src/Stages.asm", 'r') as f:
            for line in f:
                m = re.match(r'.*constant MAX_STAGE_ID\((.*)\)', line)
                if m:
                    max_stage_id = int(m.group(1), 16)
                    break

        stage_ids = []
        stage_background_table = []
        stage_zoom_table = []
        add_stage_strings = []
        self.REACHED_RANDOM_STAGE = False
        # We will reach random stage at this index
        self.RANDOM_STAGE_INDEX = 0xDE - max_stage_id - 1

        for i, config in enumerate(self.stage_proc.stage_configs):
            max_stage_id += 1

            # Skip 0xDE since it's the Random stage id
            if max_stage_id == 0xDE:
                max_stage_id += 1
                self.REACHED_RANDOM_STAGE = True

                stage_background_table.append(
                    "db id.PEACHS_CASTLE // RANDOM")

                stage_zoom_table.append(
                    "float32 0.5 // RANDOM")

                add_stage_strings.append(
                    "add_stage("
                    "RANDOM, "
                    '"RANDOM", '
                    "-1, "
                    "-1, "
                    "-1, "
                    "-1, "
                    "OS.FALSE, "
                    "HAZARDS_ON_MOVEMENT_ON, "
                    "OS.FALSE, "
                    "OS.FALSE, "
                    "class.BATTLE, "
                    "-1, -1, -1, -1, -1, 0x05, 0x05, 0x05, default_blue_shell_rate, default_lightning_rate, default_item_rate, default_item_rate, "
                    "SMASH, "
                    "Hazards.type.NONE, "
                    f"{900+len(add_stage_strings)})"
                )

            stage_ids.append(
                f"constant STAGE_{config['id'].upper().replace("/", "_")}(0x{max_stage_id:X})")

            stage_id = max_stage_id + 1

            series = f'{config.get("series", "SMASH")}'

            if self.stage_folders[i] in self.stage_proc.stage_series_textures:
                series = self.stage_folders[i].upper()

            name = config.get("name", config.get("id", ""))

            stage_zoom_table.append(
                f"float32 {config.get("sss_zoom", "0.5")} // {name}")

            stage_background_table.append(
                f"db id.{config.get("training_background", "PEACHS_CASTLE")} // {name}")

            music = [
                config.get('music', {}).get('main', '-1'),
                config.get('music', {}).get('occasional', '-1'),
                config.get('music', {}).get('rare', '-1'),
                config.get('music', {}).get('rare2', '-1')
            ]

            for i, track in enumerate(music):
                if str(track) != '-1':
                    music[i] = f"{{MIDI.id.{track}}}"

            add_stage_strings.append(
                f"add_stage("
                f"{config['id'].upper()}, "
                f'"{name}", '
                f"{music[0]}, "
                f"{music[1]}, "
                f"{music[2]}, "
                f"{music[3]}, "
                f"OS.TRUE, "
                f"HAZARDS_ON_MOVEMENT_ON, "
                f"OS.TRUE, "
                f"OS.TRUE, "
                f"class.BATTLE, "
                f"-1, -1, -1, "
                f'{config.get("base_stage", "-1")}, '
                f'{config.get("variant_type", "-1")}, '
                f"0x05, 0x05, 0x05, default_blue_shell_rate, default_lightning_rate, default_item_rate, default_item_rate, "
                f"{series}, "
                f"Hazards.type.{config.get('hazard_type', 'NONE')}, "
                f"{900+len(add_stage_strings)})"
            )

        # Stage ids are stored as bytes all over the engine, and 0xFF is the
        # "no variant" marker, so 0xFE is the last usable id. Anything above
        # would be truncated by `db` and alias a vanilla stage.
        if max_stage_id > 0xFE:
            first_extra_id = 0xDE - self.RANDOM_STAGE_INDEX
            max_extra = 0xFE - first_extra_id + 1
            if first_extra_id <= 0xDE:
                max_extra -= 1  # 0xDE is reserved for Random
            raise Exception(
                f"Too many extra stages: {len(self.stage_proc.stage_configs)} "
                f"stages + variants need ids up to 0x{max_stage_id:X}, but stage "
                f"ids are 1 byte (max 0xFE). At most {max_extra} extra stages "
                f"(variants included) fit, so remove "
                f"{len(self.stage_proc.stage_configs) - max_extra} of them "
                f"(prefix a folder with '_' to skip it).")

        lineinfile.add_line_to_file(
            filepath="src/Stages.asm",
            line="\t\t"+"\n\t\t".join(stage_ids),
            inserter=lineinfile.BeforeLast(r'.*constant MAX_STAGE_ID\((.*)\)')
        )

        lineinfile.add_line_to_file(
            filepath="src/Stages.asm",
            line=f'\t\tconstant MAX_STAGE_ID(0x{max_stage_id:X})',
            regexp=r'.*constant MAX_STAGE_ID\(.*\)'
        )

        lineinfile.add_line_to_file(
            filepath="src/Stages.asm",
            line="\t"+"\n\t".join(add_stage_strings),
            inserter=lineinfile.AfterLast(r'.*add_stage\(')
        )

        add_to_scope("src/Stages.asm", "header",
                     self.stage_proc.stage_headers_strings)

        # Assign stages to the menu slots
        # Any extra slots will be filled with the Random stage
        stage_slots = []
        for page in range(pages_needed):
            chunk = menu_stages[page * stages_per_extra_page:
                                (page + 1) * stages_per_extra_page]
            stage_slots.append(f"// Extra page {page + 1}")
            for stg in chunk:
                stage_slots.append(f"db id.STAGE_{stg.upper()}")
            # Pad the rest of the page (always at least the last slot) with Random
            for _ in range(stages_per_page - len(chunk)):
                stage_slots.append("db id.RANDOM")

        lineinfile.add_line_to_file(
            filepath="src/Stages.asm",
            line="\t" +
            "\n\t".join(stage_slots),
            inserter=lineinfile.BeforeLast(r'.*OS.align\(16\)')
        )

        # Add function_table entries for stages
        fun_table_entries = []
        hazards_import_strings = []

        for stg in self.stage_folders:
            # If there's a "hazards.asm" file in the stage folder, use that instead of the default CLONE function
            if os.path.isfile(f"extra_stages/{stg}/hazards.asm"):
                fun_table_entries.append(
                    f"dw Hazards.{stg.upper().replace("/", "_")}_HAZARDS.setup // {stg}")
                hazards_import_strings.append(
                    f'scope {stg.upper().replace("/", "_")}_HAZARDS {{; include "../build/extra_stages/{stg}/hazards.asm"; }}'
                )
            else:
                fun_table_entries.append(
                    f"dw function.CLONE // {stg}"
                )

        if self.REACHED_RANDOM_STAGE:
            fun_table_entries.insert(
                self.RANDOM_STAGE_INDEX, "dw function.CLONE // RANDOM")

        add_to_label("src/Stages.asm", "function_table", fun_table_entries)

        # add hazards imports inside scope Hazards in Hazards.asm
        lineinfile.add_line_to_file(
            filepath="src/Hazards.asm",
            line="\t"+"\n\t".join(hazards_import_strings)+"\n\n",
            inserter=lineinfile.BeforeFirst(r'^} // __HAZARDS__.*')
        )

        # add Character.asm include to Hazards.asm
        lineinfile.add_line_to_file(
            filepath="src/Hazards.asm",
            line="include \"Character.asm\"\n\n",
            inserter=lineinfile.BeforeFirst(r'^scope Hazards.*')
        )

        # generic helper for stage `files:` imports: fill a word with the RAM
        # address of a reqlist-loaded file. Used via resolve_stage_file(id, ptr).
        lineinfile.add_line_to_file(
            filepath="src/Hazards.asm",
            line=(
                "\n"
                "    // @ Description\n"
                "    // Fills the word at a1 with the RAM address of stage-reqlist file a0.\n"
                "    // a0 - file id     a1 - address of the destination word\n"
                "    scope resolve_stage_file_: {\n"
                "        OS.routine_begin(0x20)\n"
                "        sw      a1, 0x0018(sp)\n"
                "        jal     0x800CD698              // lbRelocFindForceStatusBufferFile(a0)\n"
                "        sw      a0, 0x001C(sp)\n"
                "        bnez    v0, _store\n"
                "        lw      a1, 0x0018(sp)\n"
                "        lw      a0, 0x001C(sp)\n"
                "        jal     Render.load_file_      // loads + writes the address into *a1\n"
                "        nop\n"
                "        lw      v0, 0x0000(a1)\n"
                "        _store:\n"
                "        sw      v0, 0x0000(a1)\n"
                "        OS.routine_end(0x20)\n"
                "    }\n"
                "\n"
                "    // @ Description\n"
                "    // resolve_stage_file(FILE_<NAME>, FILE_<NAME>_ptr) - call once in setup.\n"
                "    macro resolve_stage_file(id, ptr) {\n"
                "        lli     a0, {id}\n"
                "        li      a1, {ptr}\n"
                "        jal     Hazards.resolve_stage_file_\n"
                "        nop\n"
                "    }\n"
            ),
            inserter=lineinfile.AfterFirst(r'^scope Hazards\s*\{')
        )

        # Add icon offsets
        stage_icon_offsets = [
            f"dw {self.stage_proc.stage_icon_offsets[i]} // {stg}" for i, stg in enumerate(self.stage_folders)]

        if self.REACHED_RANDOM_STAGE:
            stage_icon_offsets.insert(
                self.RANDOM_STAGE_INDEX, "dw 0x00009BB8 // RANDOM")

        add_to_label("src/Stages.asm", "icon_offset_table", stage_icon_offsets)

        # Add stage zoom table
        add_to_label("src/Stages.asm", "zoom_table", stage_zoom_table)

        # Add stage background table
        add_to_label("src/Stages.asm",
                     "background_table", stage_background_table)

        # Add stage file table
        stage_file_table = [
            f"dw header.STAGE_{stg.upper().replace("/", "_")},\ttype.CLONE" for stg in self.stage_folders]
        if self.REACHED_RANDOM_STAGE:
            stage_file_table.insert(
                self.RANDOM_STAGE_INDEX, "dw 0x0,\ttype.CLONE")

        add_to_label("src/Stages.asm", "stage_file_table", stage_file_table)

        # Camera.asm
        lineinfile.add_line_to_file(
            filepath="src/Camera.asm",
            line="".join(
                self.stage_proc.stages_mushroom_kingdom_camera_strings),
            inserter=lineinfile.BeforeLast(
                r'.*addiu   at, r0, Stages.id.TOADSTURNPIKE')
        )

        # Spawn.asm
        # If reached random stage id, add 0,0,0,0 spawn locations for it
        if self.REACHED_RANDOM_STAGE:
            self.stage_proc.stage_spawn_location_strings["default"].insert(
                self.RANDOM_STAGE_INDEX,
                "\n\t".join([
                    "// RANDOM",
                    "float32 0, 0",
                    "float32 0, 0",
                    "float32 0, 0",
                    "float32 0, 0"
                ])
            )
            self.stage_proc.stage_spawn_location_strings["neutral"].insert(
                self.RANDOM_STAGE_INDEX,
                "\n\t".join([
                    "// RANDOM",
                    "float32 0, 0",
                    "float32 0, 0",
                    "float32 0, 0",
                    "float32 0, 0"
                ])
            )

        add_to_label(
            "src/Spawn.asm",
            "original_table",
            self.stage_proc.stage_spawn_location_strings["default"]
        )

        add_to_label(
            "src/Spawn.asm",
            "neutral_table",
            self.stage_proc.stage_spawn_location_strings["neutral"]
        )

    def _patch_toggle_asm(self):
        # Toggles.asm
        gameplay_toggles = [i.split(".")[0] for i in os.listdir(
            "./extra_toggles/gameplay/") if i.endswith(".asm")]

        gameplay_toggles_strings = []

        # get the label of the last toggle
        LAST_TOGGLE = None

        with open('src/Toggles.asm', 'r') as file:
            lines = file.readlines()

        for i, line in enumerate(lines):
            if re.search(r'evaluate num_gameplay_toggles\(', line):
                # Traverse backwards to find the previous 'entry_.*:'
                for j in range(i - 1, -1, -1):
                    match = re.search(r'(entry_\w+):', lines[j])
                    if match:
                        LAST_TOGGLE = match.group(1)
                        break
                break

        # build toggles strings
        for i, gt in enumerate(gameplay_toggles):
            config = yaml.safe_load(open(
                f"extra_toggles/gameplay/{gt}.yaml"
            ))

            next_toggle = "OS.NULL"

            if i < len(gameplay_toggles)-1:
                next_toggle = f'entry_{gameplay_toggles[i+1]}'

            if config.get("is_bool"):
                gameplay_toggles_strings.append(
                    f'entry_{gt}:;\t\t'
                    f'entry_bool("{config.get("name", gt)}", '
                    f'OS.FALSE, OS.FALSE, OS.FALSE, OS.FALSE, '
                    f'{next_toggle})'
                )

        print(f"Gameplay toggles: {gameplay_toggles}")

        if len(gameplay_toggles) > 0:
            with open('src/Toggles.asm', 'r', encoding='utf-8') as file:
                lines = file.readlines()

            # Find the line with 'evaluate num_gameplay_toggles('
            for i, line in enumerate(lines):
                if re.search(r'evaluate num_gameplay_toggles\(', line):
                    # Traverse backwards to find the previous line ending with 'OS.NULL)'
                    for j in range(i - 1, -1, -1):
                        if lines[j].strip().endswith('OS.NULL)'):
                            # Replace 'OS.NULL)' with '"mylabel"'
                            lines[j] = lines[j].replace('OS.NULL)', f'entry_{
                                gameplay_toggles[0]})')
                            break
                    break

            with open('src/Toggles.asm', 'w', encoding='utf-8') as file:
                file.writelines(lines)

            lineinfile.add_line_to_file(
                filepath="src/Toggles.asm",
                line="\t"+"\n\t".join(gameplay_toggles_strings),
                inserter=lineinfile.BeforeLast(
                    r'.*evaluate num_gameplay_toggles\(')
            )

        # Insert new toggles asm files before Kirby
        lineinfile.add_line_to_file(
            filepath="main.asm",
            line="// Extra toggles\n"+"\n".join(
                [f"include \"extra_toggles/gameplay/{gt}.asm\"" for gt in gameplay_toggles]),
            inserter=lineinfile.BeforeFirst(r"\/\/ KIRBY")
        )

        # Insert extra imports in main asm before characters start (before "// METAL MARIO").
        # An import with a data folder (extra_imports/<Name>/config.yaml) gets its
        # generated FILES/FGM scope included right before it.
        extra_import_includes = [] if options.DEFERRED_LOADING else ["define __SYNC_LOADING__()"]
        extra_import_includes += [f'include "{EXTRA_IMPORTS_ASM}"', f'include "{EXTRA_ITEMS_ASM}"']
        for ei, ei_folder in ExtraImportProcessor.list_imports().items():
            if ei in ("LZ4", "APL", "Shrinkler") and not options.LZ4_MIN_BYTES:
                continue   # compressed-file decoders: only with --lz4
            if ei in self.import_proc.generated:
                extra_import_includes.append(
                    f'include "build/extra_imports/{ei}/generated.asm"')
            ei_path = os.path.join(ei_folder, f"{ei}.asm").replace("\\", "/")
            extra_import_includes.append(f'include "{ei_path}"')

        lineinfile.add_line_to_file(
            filepath="main.asm",
            line="// Extra imports\n"+"\n".join(extra_import_includes)+"\n",
            inserter=lineinfile.BeforeFirst(r"\/\/ METAL MARIO")
        )

        # Load extra imports' files at the start of every battle
        with open("src/Render.asm", 'r', encoding='utf-8') as f:
            render = f.read()
        for label in ["_1p", "_multiman", "_vs", "_training", "_bonus"]:
            anchor = f"\n        {label}:\n"
            if anchor not in render:
                raise RuntimeError(f"Render.asm: battle setup label {label} not found")
            render = render.replace(
                anchor,
                anchor + "        jal     ExtraImports.load_files_ // load extra imports' files\n        nop\n"
                "        jal     ExtraItems.load_files_ // load extra items' files\n        nop\n", 1)
        with open("src/Render.asm", 'w', encoding='utf-8') as f:
            f.write(render)

        # Add CSS debug menu toggles
        css_toggles = [i for i in os.listdir(
            "./extra_toggles/css/") if i.endswith(".asm")]

        css_toggle_scope_strings = []

        for css_toggle in css_toggles:
            css_toggle_scope_strings.append(
                f"\tscope {css_toggle.split('.')[0]} {{\n"
                f'\t\tinclude "../extra_toggles/css/{css_toggle}"\n'
                f"\t}}"
            )

        lineinfile.add_line_to_file(
            filepath="src/CharacterSelectDebugMenu.asm",
            line="\t// Extra CSS toggles\n" +
            "\n\n".join(css_toggle_scope_strings) +
            "\n\n",
            inserter=lineinfile.BeforeLast(r".*// Add Menu Items.*")
        )

        lineinfile.add_line_to_file(
            filepath="src/CharacterSelectDebugMenu.asm",
            line="\t// Extra CSS toggles\n" +
            "\n".join([f"\tadd_menu_item({csst.split('.')[0]})" for csst in css_toggles]) +
            "\n\n",
            inserter=lineinfile.BeforeLast(r".*// Write Menu Items.*")
        )

        self.audio_proc.patch_toggle_asm()

        # lineinfile patches from custom characters
        for patch in self.char_proc.character_lineinfile_patches:
            itype = patch[2]

            if itype == "BeforeFirst":
                insert = lineinfile.BeforeFirst(patch[3])
            elif itype == "AfterFirst":
                insert = lineinfile.AfterFirst(patch[3])
            elif itype == "BeforeLast":
                insert = lineinfile.BeforeLast(patch[3])
            elif itype == "AfterLast":
                insert = lineinfile.AfterLast(patch[3])
            elif itype != "regexp":
                continue

            if itype == "regexp":
                lineinfile.add_line_to_file(
                    filepath=f"{patch[0]}",
                    line=patch[1],
                    regexp=patch[3]
                )
            else:
                lineinfile.add_line_to_file(
                    filepath=f"{patch[0]}",
                    line=patch[1],
                    inserter=insert
                )


def main(args):
    ca = CharacterAppender(args)
    ca.copy_remix_src()
    ca.overwrite_files()
    ca.prepare_files()
    apply_bio_overflow_patches()
    write_bio_overflow_asm(ca.char_proc.bio_overflow_names)
    ca.inject_files_in_rom()
    ca.edit_src_files()


DEFAULT_PROFILE = "emulator"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Appends extra files to Remix and prepare a base rom and source code for building."
    )
    parser.add_argument(
        "--single_character",
        nargs="?",
        help="Build with only a single character added, nothing else. Intended for faster character development."
    )
    parser.add_argument(
        "--single_stage",
        nargs="?",
        help="Build with only a single stage (and its variants) added, no characters. Intended for faster stage development."
    )
    parser.add_argument(
        "--no_clear_images",
        action="store_true",
        help="Smaller ROM: blank every 1P clear image (vanilla, Remix's and the extra characters'), "
             "about 5.4 MB."
    )
    parser.add_argument(
        "--rgba16_clear_images",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Store the 1P clear images as RGBA16 (default, 3 MB smaller, no visible difference); "
             "--no-rgba16_clear_images keeps the original RGBA32."
    )
    parser.add_argument(
        "--half_clear_images",
        action="store_true",
        help="Smaller ROM: store the 1P clear images at half width/height (drawn at 2x scale), "
             "another ~1.5 MB on top of the RGBA16 conversion; slightly softer."
    )
    parser.add_argument(
        "--no_dk_rap",
        action="store_true",
        help="Smaller ROM: remove the DK Rap voice instrument (1.2 MB); the rest of the song stays."
    )
    parser.add_argument(
        "--no_opening_movie",
        action="store_true",
        help="Smaller ROM: empty the intro movie files (0.7 MB). Remix doesn't play the movie."
    )
    parser.add_argument(
        "--profile",
        default=DEFAULT_PROFILE,
        help="Build profile: the options in build_profiles/<name>.yaml. console = fully compressed, "
             "under 64 MiB, deferred loading; emulator (default) = bigger ROM, what VS loads is not compressed except the animations, "
             "no deferred loading."
    )
    parser.add_argument(
        "--deferred_loading",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Load the character and stage select previews in a background thread (default); "
             "--no-deferred_loading loads them the moment the cursor moves."
    )
    codec_help = ("none (VPK0 stays, raw stays raw) | vpk0 (raw files only) | lz4 (fast decode, ~35%% smaller) | shrinkler (~15%% smaller than aplib, very slow decode, 2 KB stack) | aplib (~25 cycles/byte like VPK0, ~48%% smaller; "
                  "compiles tools/apultra with the system C compiler on first use)")
    for name, what in (("animations", "fighter animations (vanilla, Remix, extra; they load mid-match)"),
                       ("image_files", "the 1P clear / victory images (Shrinkler fits: slowest to decode, smallest)"),
                       ("character_files", "every character's main / model files (vanilla, Remix, extra; loaded on the character select: use a fast codec)"),
                       ("stage_header_files", "every stage's header file (vanilla, Remix, extra): the stage select reloads it on each hover, use a fast codec"),
                       ("stage_files", "every other stage file (vanilla, Remix, extra)"),
                       ("non_vs_files", "files the VS menus and matches never load (1P icons and nameplates, data screen, credits, title logo)"),
                       ("large_files", "other files whose stored size is at least large_file_bytes (stage backgrounds, ...)"),
                       ("other_files", "the other files of 1 KB or more that get smaller (models, textures, effects...; "
                                       "with aplib or lz4 the VPK0 files are re-encoded too)")):
        parser.add_argument("--" + name, choices=options.CODECS, default="none", help=f"Compress {what}: {codec_help}")
    # legacy shortcuts: every group the same codec
    for group, default, what in (
            ("extra", True, "the extra stages"),
            ("remix", True, "Smash Remix's stages"),
            ("vanilla", True, "the vanilla stages (little to gain)")):
        parser.add_argument(
            f"--optimize_{group}_stage_dls", action=argparse.BooleanOptionalAction, default=default,
            help=f"Lossless display list cleanup of {what} (stage_display_lists in the profile)")
    parser.add_argument("--large_file_bytes", type=int, default=131072,
                        help="Stored size from which a file counts as large_files")
    parser.add_argument("--lz4", action="store_true", help="Same as every compression group = lz4")
    parser.add_argument("--aplib", action="store_true", help="Same as every compression group = aplib")
    # appender/build_profiles/<profile>.yaml sets the same options without typing flags; flags
    # given on the command line add to it.
    profiles_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_profiles")
    config_path = os.path.join(profiles_dir, parser.parse_known_args()[0].profile + ".yaml")
    if not os.path.isfile(config_path):
        parser.error("unknown profile, choose from: "
                     + ", ".join(sorted(f[:-5] for f in os.listdir(profiles_dir) if f.endswith(".yaml"))))
    with open(config_path, encoding="utf-8") as f:
        raw_config = yaml.safe_load(f) or {}
    # options are grouped in sections (compression, clear_images, ...)
    config = {}
    for key, value in raw_config.items():
        if isinstance(value, dict):
            config.update(value)
        else:
            config[key] = value
    known = {a.dest for a in parser._actions}
    unknown = sorted(set(config) - known)
    if unknown:
        raise SystemExit(f"{os.path.relpath(config_path)}: unknown option(s): {', '.join(unknown)}")
    parser.set_defaults(**{k: (v if v is not None else False) for k, v in config.items()})
    print(f"Build options from {os.path.relpath(config_path)}: "
          + ", ".join(f"{k}={v}" for k, v in config.items() if v))
    args = parser.parse_args()
    if args.lz4 or args.aplib:
        for group in ("animations", "other_files",
                      "image_files", "character_files", "stage_header_files", "stage_files", "non_vs_files", "large_files"):
            setattr(args, group, "aplib" if args.aplib else "lz4")
    options.set_flags(args.no_clear_images, args.no_dk_rap, args.no_opening_movie,
                      args.half_clear_images, not args.rgba16_clear_images,
                      args.animations,
                      args.other_files, args.image_files, args.character_files, args.stage_files, args.stage_header_files,
                      args.large_files, args.large_file_bytes, args.deferred_loading,
                      args.non_vs_files, args.optimize_extra_stage_dls,
                      args.optimize_remix_stage_dls, args.optimize_vanilla_stage_dls)
    main(args)
