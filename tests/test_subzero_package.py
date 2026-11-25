"""Check matched baseline resource integrity independently of Blender export."""
import hashlib
import json
from pathlib import Path
import unittest

from scripts.blitz_humanoid.profile import load_profile, chain
from scripts.subzero.ice_move import OUTPUTS

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=ROOT/'extra_characters/SubZero'


@unittest.skipUnless((PACKAGE/'export-manifest.json').is_file(),'Requires Sub-Zero first export')
class SubZeroBaselineTests(unittest.TestCase):
    def test_complete_export_bytes_match_qualified_manifest(self):
        report=json.loads((PACKAGE/'export-manifest.json').read_text())
        self.assertEqual(set(report['files']),set(OUTPUTS))
        for name,entry in report['files'].items():
            data=(PACKAGE/name).read_bytes()
            self.assertEqual(len(data),entry['bytes'])
            self.assertEqual(hashlib.sha256(data).hexdigest(),entry['sha256'])
        self.assertEqual(hashlib.sha256((PACKAGE/'subzero.blend').read_bytes()).hexdigest(),report['source_blend_sha256'])

    def test_native_joint_contract_and_resource_chains_are_valid(self):
        profile=load_profile(PACKAGE/'profile.json')
        self.assertEqual(len(profile['joints']),26)
        self.assertEqual(profile['engine']['descriptor_joint_count'],26)
        for name in ('main','character'):
            data=(PACKAGE/f'{name}.bin').read_bytes()
            fields=chain(data,profile['donor'][name]['table_head'])
            self.assertEqual(len(fields),len(set(fields)))
            self.assertTrue(all(0<=field<len(data)-3 for field in fields))

    def test_proxy_and_unobserved_gameplay_are_not_misrepresented(self):
        sources=json.loads((PACKAGE/'sources.json').read_text())
        report=json.loads((PACKAGE/'export-manifest.json').read_text())
        self.assertTrue(sources['not_a_game_rip'])
        self.assertEqual(report['signature_ice_shot'],'implemented_offline_runtime_unverified')
        self.assertEqual(report['model_source_kind'],'original temporary approximation')


if __name__=='__main__':unittest.main()
