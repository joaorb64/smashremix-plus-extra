"""CSS generator guards; compiled cache/allocator behavior is tested separately."""
from pathlib import Path
import re
import unittest
from smashremix_extra.smashremix.characterselect import patch_preview_allocator
from smashremix_extra.smashremix.preview_resources import align_sandbag_model_definition

ROOT=Path(__file__).resolve().parents[1]

class CssPreviewGenerationTests(unittest.TestCase):
    def source(self):
        # Native input includes the real Sonic dependency budget and native hooks.
        return (ROOT/'smashremix/src/CharacterSelect.asm').read_text(encoding='utf-8')

    def test_preserves_real_allocation_table_and_replaces_unsafe_preloads(self):
        source=self.source()
        result=patch_preview_allocator(source)
        table=lambda s:s.split('alt_malloc_table:',1)[1].split('alt_req_list:',1)[0]
        self.assertEqual(table(source),table(result))
        self.assertIn('constant ACTIVE_HEAP_COUNT(6)',result)
        self.assertNotIn('_forced_zero:',result)
        self.assertIn('jal     defer_unavailable_preview_',result)
        self.assertIn('include "ExtraCharacterSelect.asm"',result)
        self.assertNotIn('scope load_additional_characters_',result)

    def test_larger_added_model_controls_slot_size_without_shrinking_native_models(self):
        source=self.source().replace('    // ADD NEW CHARACTERS HERE','    dw 0x71001 + 0x200 // synthetic large preview\n    // ADD NEW CHARACTERS HERE',1)
        result=patch_preview_allocator(source)
        constants=[line.strip() for line in result.splitlines() if 'constant ' in line and 'HEAP_SIZE' in line]
        self.assertIn('constant LARGE_HEAP_SIZE(0x00072210)',constants)

    def test_rejects_unknown_allocation_expression_and_missing_native_scope(self):
        source=self.source()
        with self.assertRaises(ValueError):
            patch_preview_allocator(source.replace('alt_malloc_table:','alt_malloc_table:\n    dw UnknownSymbol'))
        with self.assertRaises(ValueError):
            patch_preview_allocator(source.replace('scope dynamically_load_character_','scope renamed_loader_'))

    def test_sandbag_publishes_its_own_model_and_rejects_unknown_definition(self):
        source=(ROOT/'smashremix/src/Character.asm').read_text(encoding='utf-8')
        result=align_sandbag_model_definition(source)
        expected=source.replace('File.SANDBAG_MAIN, 0x0EB, 0, 0x14C,',
                                'File.SANDBAG_MAIN, 0x0EB, 0, File.SANDBAG_CHARACTER,')
        self.assertEqual(result,expected)
        self.assertEqual(align_sandbag_model_definition(result),result)
        with self.assertRaises(ValueError):
            align_sandbag_model_definition(source.replace('File.SANDBAG_MAIN,','File.UNKNOWN_MAIN,'))

if __name__=='__main__':unittest.main()
