"""Tag Team source contract; compiled/native controls are a separate module."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'smashremix_overwrite/TagTeam.asm'


class TagTeamMatchPoolSourceTests(unittest.TestCase):
    def test_tracked_override_keeps_four_match_heaps_and_eight_history_records(self):
        source = SOURCE.read_text()
        self.assertIn('constant MATCH_HEAP_COUNT(4)', source)
        self.assertIn('constant MATCH_HEAP_SIZE(0x0004C000)', source)
        self.assertIn('lli     s2, MATCH_HEAP_COUNT', source)
        self.assertIn('lli     s2, 0x0008', source)
        self.assertIn('CharacterSelect.dynamic_css.heap_struct_3', source)
        self.assertNotIn('dynamic_css.ACTIVE_HEAP_COUNT', source)
        self.assertNotIn('bnez    t5, _heap_loop', source)

    def test_preflight_precedes_every_replacement_side_effect(self):
        source = SOURCE.read_text().split('scope load_next_char_: {', 1)[1]
        preflight = source.index('jal     find_match_heap_')
        self.assertLess(preflight, source.index('jal     CharEnvColor.reset_custom_display_lists_'))
        self.assertLess(preflight, source.index('jal     0x800D78E8'))
        self.assertLess(preflight, source.index('sb      t4, 0x0000(t9)'))
        self.assertLess(source.index('bltz    t7, _heap_unavailable'), source.index('jal     0x800D78E8'))
        unavailable = source.split('_heap_unavailable:', 1)[1].split('_update_costume:', 1)[0]
        code = '\n'.join(line.split('//', 1)[0] for line in unavailable.splitlines())
        self.assertRegex(code, r'\bb\s+_end[ \t]*\n\s*nop')
        self.assertNotRegex(code, r'\b(?:jal|sw|sb|sh)\b')

    def test_pure_search_checks_virtual_target_all_aliases_and_cached_file_roots(self):
        source = SOURCE.read_text().split('scope find_match_heap_: {', 1)[1].split('// This hijacks', 1)[0]
        code = '\n'.join(line.split('//', 1)[0] for line in source.splitlines())
        # Only the normal return slots in the helper's own stack frame are written.
        self.assertEqual(re.findall(r'^\s*sw\s+([^\n]+)', code, re.M),
                         ['v0, 0x0008(sp)', 'v1, 0x000C(sp)'])
        self.assertNotRegex(code, r'\b(?:sb|sh|jal)\b')
        self.assertIn('beq     s7, s1, _virtual_target', source)
        self.assertIn('lbu     t0, 0x0000(t3)', source)
        self.assertIn('lli     t1, 0x0028', source)
        self.assertIn('lli     t3, 0x0038', source)
        self.assertIn('sltiu   t2, t1, 0x004C', source)
        self.assertIn('sltiu   t0, s2, MATCH_HEAP_COUNT', source)
        self.assertIn('beq     t2, t1, _free_next', source)
        self.assertIn('constant P_DIFF(0x74)', (ROOT / 'src/Global.asm').read_text())
        self.assertNotRegex(code, r'\bmultu?\b')

    def test_generated_mirror_contains_the_same_helper_and_preload_api(self):
        source = SOURCE.read_text()
        generated = (ROOT / 'src/TagTeam.asm').read_text()
        begin, end = '    scope find_match_heap_: {', '    // This hijacks 0x8013CF60'
        self.assertEqual(source.split(begin, 1)[1].split(end, 1)[0],
                         generated.split(begin, 1)[1].split(end, 1)[0])
        self.assertIn('    process_preloads()', source)
        self.assertIn('    process_preloads()', generated)


if __name__ == '__main__':
    unittest.main()
