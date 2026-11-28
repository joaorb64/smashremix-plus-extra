"""Finite physical combat, native charge/landing markers and39file preservation."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from scripts.subzero.combat_data import COMBAT,AERIALS,markers,move_data,bindings
from scripts.subzero.combat_stage import guard,digest

PACKAGE=Path(__file__).resolve().parents[1]/'extra_characters/SubZero'


class SubZeroCombatDataTests(unittest.TestCase):
    def test_finite_punch_kick_windows_and_native_charge_autocancel(self):
        clips={s:dict(report=dict(duration_ticks=r['duration'],source_fps=60,source_start=0,loop=False),markers=list(markers(s).items()))for s,r in COMBAT.items()}
        geometry={n:dict(engine_joint=j,center=(1,2,3),radius=60)for n,j in [('hand.L',10),('hand.R',16),('foot.L',23),('foot.R',28)]};data=move_data(clips,geometry)
        self.assertEqual(len(COMBAT),15);self.assertEqual(data.count(b'Moveset.HITBOX('),15);self.assertEqual(data.count(b'0x58000064'),5);self.assertEqual(data.count(b'0x58000000'),10)
        self.assertIn(b'db 9,7,8,0',data);self.assertIn(b'set_charged_smash_attacks',bindings());self.assertNotIn(b'LOOP(',data);self.assertNotIn(b'GO_TO(',data)
        for s in AERIALS:self.assertLess(COMBAT[s]['lag_on'],COMBAT[s]['lag_off']);self.assertLess(COMBAT[s]['lag_off'],COMBAT[s]['duration'])
        clips['DSMASH']['markers']=[(n,t+1 if n=='HIT_2_OFF'else t)for n,t in clips['DSMASH']['markers']]
        with self.assertRaisesRegex(ValueError,'marker'):move_data(clips,geometry)

    def installed(self):
        m=json.loads((PACKAGE/'export-manifest.json').read_text())
        if not m.get('own_combat'):self.skipTest('Reviewed combat matched source not installed')
        if m.get('own_air_motions'):
            from scripts.subzero.air_stage import outer_guard
            outer_guard(PACKAGE)
        r=dict(m);r['files']=dict(m['files'],**{'export-manifest.json':dict(bytes=(PACKAGE/'export-manifest.json').stat().st_size,sha256=digest(PACKAGE/'export-manifest.json'))});return r

    def test_installed_full56ledger_preserves_all_sixteen_clips_actual_body_and_runtime(self):
        r=self.installed();self.assertEqual(len(r['files']),95 if r.get('own_original_menus') else 88 if r.get('own_source_head_UI') else 87 if r.get('own_taunt') else 84 if r.get('own_air_motions')else 72 if r.get('own_motions')else 64 if r.get('own_dash')else 62 if r.get('own_grabs')else 56);self.assertEqual(len(r['animations']),59 if r.get('own_original_menus') else 54 if r.get('own_taunt') else 53 if r.get('own_air_motions')else 43 if r.get('own_motions')else 36 if r.get('own_dash')else 35 if r.get('own_grabs')else 31);guard(PACKAGE,r)
        self.assertEqual(len(r['combat_authoring']['original_native_clips']),16);self.assertEqual(len(r['combat_authoring']['original_pose_markers']),16)

    def test_unrelated_A_runtime_mutation_cannot_rebase_combat_source(self):
        r=self.installed()
        with tempfile.TemporaryDirectory()as temporary:
            stage=Path(temporary)/'candidate';shutil.copytree(PACKAGE,stage);path=stage/'SubZeroAttacks.asm';path.write_bytes(path.read_bytes()+b'\n// unrelated A mutation\n')
            with self.assertRaisesRegex(ValueError, 'Actual current95 physical file differs: SubZeroAttacks.asm' if r.get('own_original_menus') else 'Current physical88 file changed: SubZeroAttacks.asm' if r.get('own_source_head_UI') else 'Current physical taunt-managed bytes differ: SubZeroAttacks.asm' if r.get('own_taunt') else 'Current physical matched air file differs: SubZeroAttacks.asm' if r.get('own_air_motions') else 'Protected original source/runtime'):guard(stage,r)


if __name__=='__main__':unittest.main()
