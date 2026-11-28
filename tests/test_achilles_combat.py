"""Finite physical spear combat and native landing/charge marker contract."""
import json
from pathlib import Path
import unittest
from scripts.achilles.combat_data import COMBAT,AERIALS,markers,move_data
from scripts.achilles.signature_data import artifact_digest
from scripts.achilles.identity_build_contract import identity_branch

ROOT=Path(__file__).resolve().parents[1];PACKAGE=ROOT/'extra_characters/Achilles'


class AchillesCombatDataTests(unittest.TestCase):
    def test_source_markers_and_native_finite_hit_landing_windows_match(self):
        clips={slot:dict(report=dict(duration_ticks=row['duration'],source_fps=60,source_start=0,loop=False),markers=list(markers(slot).items())) for slot,row in COMBAT.items()}
        geometry=dict(spear=dict(hitboxes=[dict(center=(0,0,i*100),radius=70) for i in range(4)]))
        data=move_data(clips,geometry)
        self.assertEqual(len(COMBAT),15);self.assertEqual(data.count(b'Moveset.HITBOX(16,'),44)
        self.assertEqual(data.count(b'0x58000064'),5);self.assertEqual(data.count(b'0x58000000'),10)
        self.assertNotIn(b'GO_TO(',data);self.assertNotIn(b'LOOP(',data)
        for slot,row in COMBAT.items():
            for on,off in row['windows']:self.assertLess(on,off);self.assertLess(off,row['duration'])
            if slot in AERIALS:self.assertLessEqual(row['lag_on'],row['windows'][0][0]);self.assertGreaterEqual(row['lag_off'],row['windows'][-1][1])
        clips['DAIR']['markers']=[('HIT_ON',10),('HIT_OFF',17),('AUTO_CANCEL_OFF',6),('AUTO_CANCEL_ON',33)]
        with self.assertRaisesRegex(ValueError,'marker'):move_data(clips,geometry)

    def test_installed_group_preserves_all17_reviewed_clips(self):
        manifest=json.loads((PACKAGE/'source-manifest.json').read_text())
        identity=identity_branch(PACKAGE,manifest)
        if not manifest.get('own_spear_combat'):self.skipTest('Reviewed combat stage not installed')
        self.assertEqual(len(manifest['original_reviewed_animation_bytes']),17)
        self.assertEqual(len(manifest['animations']),43 if identity else 41 if manifest.get('own_recovery_throws') else 32)
        for slot,digest in manifest['original_reviewed_animation_bytes'].items():
            self.assertEqual(artifact_digest(slot+'.bin',(PACKAGE/'animations'/(slot+'.bin')).read_bytes()),digest)


if __name__=='__main__':unittest.main()
