"""Owned spear normal timing, combo and original KIT preservation contracts."""
import json
from pathlib import Path
import unittest

from scripts.achilles.attack_data import ATTACKS,markers,move_data
from scripts.achilles.signature_data import SLOTS,artifact_digest
from scripts.achilles.combat_data import COMBAT
from scripts.achilles.recovery_data import RECOVERY
from scripts.achilles.identity_data import IDENTITY
from scripts.achilles.identity_build_contract import identity_branch

ROOT=Path(__file__).resolve().parents[1];PACKAGE=ROOT/'extra_characters/Achilles'


class AchillesAttackDataTests(unittest.TestCase):
    def test_finite_owned_jab_chain_and_three_angled_tilts_have_stronger_tip(self):
        clips={slot:dict(report=dict(duration_ticks=row['duration'],source_fps=60,source_start=0,loop=False),markers=list(markers(slot).items())) for slot,row in ATTACKS.items()}
        geometry=dict(spear=dict(hitboxes=[dict(center=(0,0,i*100),radius=70) for i in range(4)]))
        data=move_data(clips,geometry)
        self.assertEqual(data.count(b'Moveset.HITBOX(16,'),28);self.assertEqual(data.count(b'0x58000001'),1)
        self.assertEqual(data.count(b'0x58000000'),2);self.assertNotIn(b'GO_TO(',data);self.assertNotIn(b'LOOP(',data)
        for row in ATTACKS.values():self.assertGreater(row['tip'],row['shaft']);self.assertLess(row['on'],row['off']);self.assertLess(row['off'],row['duration'])
        clips['JAB_1']['markers']=[('HIT_ON',4),('HIT_OFF',7),('COMBO_ON',11)]
        with self.assertRaisesRegex(ValueError,'markers'):move_data(clips,geometry)

    def test_installed_full_group_preserves_all_original_native_signatures(self):
        manifest=json.loads((PACKAGE/'source-manifest.json').read_text())
        identity=identity_branch(PACKAGE,manifest)
        if not manifest.get('own_spear_normals'):self.skipTest('Reviewed spear-A matched stage not yet installed')
        self.assertEqual(set(manifest['animations']),set(SLOTS)|set(ATTACKS)|(set(COMBAT) if manifest.get('own_spear_combat') else set())|(set(RECOVERY) if manifest.get('own_recovery_throws') else set())|(set(IDENTITY) if identity else set()))
        for name,digest in manifest['original_signature_animation_bytes'].items():
            self.assertEqual(artifact_digest(name+'.bin',(PACKAGE/'animations'/(name+'.bin')).read_bytes()),digest)
        for name,digest in manifest['generated_files'].items():self.assertEqual(artifact_digest(name,(PACKAGE/name).read_bytes()),digest,name)


if __name__=='__main__':unittest.main()
