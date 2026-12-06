"""Finite physical cleaver events, preserved206 ledger and charge markers."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from scripts.drmundo.combat_data import COMBAT,AERIALS,markers,move_data,bindings
from scripts.drmundo.combat_stage import guard

PACKAGE=Path(__file__).resolve().parents[1]/'extra_characters/DrMundo'


class MundoCombatDataTests(unittest.TestCase):
    def test_finite_physical_cleaver_fist_body_native_charge_and_landing(self):
        clips={s:dict(report=dict(duration_ticks=r['duration'],source_fps=60,source_start=0,loop=False),markers=list(markers(s).items()))for s,r in COMBAT.items()}
        geometry={n:dict(engine_joint=j,center=(1,2,3),radius=200)for n,j in [('cleaver',16),('fist_left',10),('torso',6)]};data=move_data(clips,geometry)
        self.assertEqual(len(COMBAT),15);self.assertEqual(data.count(b'Moveset.HITBOX('),12);self.assertEqual(data.count(b'0x58000064'),5);self.assertEqual(data.count(b'0x58000000'),10)
        self.assertNotIn(b'LOOP(',data);self.assertNotIn(b'GO_TO(',data);self.assertIn(b'db 11,8,10,0',data);self.assertIn(b'set_charged_smash_attacks',bindings())
        for s in AERIALS:self.assertLess(COMBAT[s]['lag_on'],COMBAT[s]['lag_off']);self.assertLess(COMBAT[s]['lag_off'],COMBAT[s]['duration'])
        clips['DSMASH']['markers']=[(n,t+1 if n=='HIT_2_OFF'else t)for n,t in clips['DSMASH']['markers']]
        with self.assertRaisesRegex(ValueError,'marker'):move_data(clips,geometry)

    def installed(self):
        m=json.loads((PACKAGE/'source-manifest.json').read_text())
        if not m.get('own_combat'):self.skipTest('Reviewed combat source not installed')
        return m

    def test_installed223_preserves206_art_kit_bank_and_all_sixteen_clips(self):
        m=self.installed()
        if m.get('own_air_motions'):
            from scripts.drmundo.air_stage import outer_guard
            outer_guard(PACKAGE,m)
        self.assertEqual(len(m['generated_files'])+1,265 if m.get('own_original_arrival')else 261 if m.get('own_menu_acting')else 255 if m.get('own_source_hud')else 253 if m.get('own_taunt')else 250 if m.get('own_air_motions')else 239 if m.get('own_major_motions')else 231 if m.get('own_dash')else 229 if m.get('own_grabs')else 223);self.assertEqual(len(m['animations']),60 if m.get('own_original_arrival')else 58 if m.get('own_menu_acting')else 54 if m.get('own_taunt')else 53 if m.get('own_air_motions')else 43 if m.get('own_major_motions')else 36 if m.get('own_dash')else 35 if m.get('own_grabs')else 31);guard(PACKAGE,m)
        self.assertEqual(len(m['combat_authoring']['original_native_clips']),16);self.assertEqual(len(m['combat_authoring']['original_pose_markers']),17)

    def test_unrelated_existing_A_runtime_cannot_rebase_the_combat_ledger(self):
        m=self.installed()
        with tempfile.TemporaryDirectory()as temporary:
            stage=Path(temporary)/'package';shutil.copytree(PACKAGE,stage);path=stage/'DrMundoAttacks.asm';path.write_bytes(path.read_bytes()+b'\n// unreviewed A change\n')
            with self.assertRaisesRegex(ValueError,'protected206'):guard(stage,m)


if __name__=='__main__':unittest.main()
