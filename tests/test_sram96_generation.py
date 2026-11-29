"""Source-only profile/identity and exact legacy preservation controls."""
from pathlib import Path
import tempfile
import unittest
from smashremix_extra.smashremix.sram import layout_record, assembly_profile

ROOT = Path(__file__).resolve().parents[1]

class Sram96GenerationTests(unittest.TestCase):
    def fixture(self, folder):
        (folder / "Character.asm").write_text("constant ADD_CHARACTERS(96)\n// actual names present\n")
        (folder / "Bonus.asm").write_text("constant NUM_BONUS_STAGES(33)\n")
        (folder / "Toggles.asm").write_text("first,second,third\n")

    def test_default_legacy_has_exact_original_module_and_no_profile_header(self):
        self.assertEqual((ROOT/'smashremix_overwrite/SRAMLegacy.asm').read_bytes(), (ROOT/'smashremix/src/SRAM.asm').read_bytes())
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); self.fixture(p); r=layout_record(p,["Mises","Rodman"])
            self.assertEqual(r['profile'],'legacy32')
            self.assertIn('EXTRA_SRAM_BANKED96(0)',assembly_profile(r))
        source=(ROOT/'smashremix_overwrite/SRAM.asm').read_text()
        self.assertIn('include "SRAMLegacy.asm"',source)

    def test_banked_opt_in_has_explicit_version_namespace_capacity_and_Pro_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);self.fixture(p);r=layout_record(p,["Mises","Rodman"],"banked96")
            self.assertIn('EXTRA_SRAM_BANKED96(1)',assembly_profile(r))
            self.assertEqual(r['banked96']['logical_capacity'],0x18000)
            self.assertEqual(r['banked96']['official_Pro_enum'],4)
            self.assertFalse(r['banked96']['Pro_automatic_ED_header_parsing_proven'])
            self.assertNotEqual(r['banked96']['candidate_ROM_title'],'REMIX EXTRA')
            self.assertEqual(len(r['identity_u64']),16)

    def test_same_count_different_roster_or_layout_cannot_reuse_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);self.fixture(p);a=layout_record(p,["Mises","Rodman"])
            b=layout_record(p,["Rodman","Mises"])
            c=layout_record(p,["Mises","Gengar"])
            self.assertEqual(len({r['identity_u64'] for r in(a,b,c)}),3)
            (p/'Bonus.asm').write_text('constant NUM_BONUS_STAGES(34)\n')
            self.assertNotEqual(a['identity_u64'],layout_record(p,["Mises","Rodman"])['identity_u64'])

    def test_unknown_profile_missing_counts_and_duplicate_roster_refuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);self.fixture(p)
            for profile,names in [('contiguous128',["Mises"]),('banked96',["Mises","Mises"])]:
                with self.assertRaises(ValueError):layout_record(p,names,profile)
            (p/'Character.asm').write_text('unrecognized source')
            with self.assertRaises(ValueError):layout_record(p,["Mises"])

if __name__=='__main__':unittest.main()
