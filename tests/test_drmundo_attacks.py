"""Finite original A timings and preservation of the full classic checkpoint."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from scripts.drmundo.attack_data import ATTACKS,markers,move_data,bindings
from scripts.drmundo.attacks_stage import guard


class MundoAttackDataTests(unittest.TestCase):
    def test_physical_fist_chop_windows_and_finite_two_jab_chain(self):
        clips={s:dict(report=dict(duration_ticks=r['duration'],source_fps=60,source_start=0,loop=False),markers=list(markers(s).items()))for s,r in ATTACKS.items()}
        geometry={n:dict(engine_joint=j,center=(1,2,3),radius=200)for n,j in [('fist_left',10),('cleaver',16)]};data=move_data(clips,geometry)
        self.assertEqual(data.count(b'Moveset.HITBOX('),7);self.assertEqual(data.count(b'0x58000001'),1);self.assertEqual(data.count(b'0x58000000'),2)
        self.assertNotIn(b'GO_TO(',data);self.assertNotIn(b'LOOP(',data);self.assertIn(b'jab_3.DISABLED',bindings());self.assertIn(b'rapid_jab.DISABLED',bindings())
        self.assertEqual((ATTACKS['JAB_1']['sound'],ATTACKS['JAB_2']['sound']),(0,5))
        for r in ATTACKS.values():self.assertLess(r['on'],r['off']);self.assertLess(r['off'],r['duration'])
        clips['JAB_1']['markers']=[('HIT_ON',6),('HIT_OFF',9),('COMBO_ON',13),('END',24),('FIST_CONTACT',6)]
        with self.assertRaisesRegex(ValueError,'marker'):move_data(clips,geometry)

    def test_installed_A_group_preserves197_baseline_and_native_geometry(self):
        package=Path(__file__).resolve().parents[1]/'extra_characters/DrMundo';m=json.loads((package/'source-manifest.json').read_text())
        if not m.get('own_attacks'):self.skipTest('Reviewed A matched stage not installed')
        if m.get('own_air_motions'):
            from scripts.drmundo.air_stage import outer_guard
            outer_guard(package,m)
        self.assertEqual(len(m['generated_files'])+1,265 if m.get('own_original_arrival')else 261 if m.get('own_menu_acting')else 255 if m.get('own_source_hud')else 253 if m.get('own_taunt')else 250 if m.get('own_air_motions')else 239 if m.get('own_major_motions')else 231 if m.get('own_dash')else 229 if m.get('own_grabs')else 223 if m.get('own_combat')else 206);self.assertEqual(len(m['animations']),60 if m.get('own_original_arrival')else 58 if m.get('own_menu_acting')else 54 if m.get('own_taunt')else 53 if m.get('own_air_motions')else 43 if m.get('own_major_motions')else 36 if m.get('own_dash')else 35 if m.get('own_grabs')else 31 if m.get('own_combat')else 16);guard(package,m)
        self.assertEqual(len(m['attack_authoring']['original_pose_markers']),10);self.assertTrue(m['attack_authoring']['original_ten_actions_and_art_exact'])

    def test_enabling_inherited_third_jab_rejects_the_matched_A_stage(self):
        package=Path(__file__).resolve().parents[1]/'extra_characters/DrMundo';m=json.loads((package/'source-manifest.json').read_text())
        if not m.get('own_attacks'):self.skipTest('Reviewed A matched stage not installed')
        with tempfile.TemporaryDirectory()as temporary:
            stage=Path(temporary)/'package';shutil.copytree(package,stage);path=stage/'DrMundoAttacks.asm'
            path.write_bytes(path.read_bytes().replace(b'jab_3.DISABLED',b'jab_3.ENABLED',1))
            with self.assertRaisesRegex(ValueError,'generated bindings'):guard(stage,m)


if __name__=='__main__':unittest.main()
