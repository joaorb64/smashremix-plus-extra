"""Original finite A timing and full-source/runtime preservation guard."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from scripts.subzero.attack_data import ATTACKS,markers,move_data,bindings
from scripts.subzero.attacks_stage import guard,digest

PACKAGE=Path(__file__).resolve().parents[1]/'extra_characters/SubZero'


class SubZeroAttackDataTests(unittest.TestCase):
    def test_finite_physical_punch_kick_chain_uses_exact_source_events(self):
        clips={s:dict(report=dict(duration_ticks=r['duration'],source_fps=60,source_start=0,loop=False),markers=list(markers(s).items()))for s,r in ATTACKS.items()}
        geometry={n:dict(engine_joint=j,center=(1,2,3),radius=60)for n,j in [('hand.L',10),('hand.R',16),('foot.R',28)]};data=move_data(clips,geometry)
        self.assertEqual(data.count(b'Moveset.HITBOX('),7);self.assertEqual(data.count(b'0x58000001'),1);self.assertEqual(data.count(b'0x58000000'),2)
        self.assertNotIn(b'GO_TO(',data);self.assertNotIn(b'LOOP(',data);self.assertNotIn(b'Freeze',data);self.assertIn(b'jab_3.DISABLED',bindings());self.assertIn(b'rapid_jab.DISABLED',bindings())
        for r in ATTACKS.values():self.assertLess(r['on'],r['off']);self.assertLess(r['off'],r['duration']);self.assertIn(r['sound'],(0,1))
        clips['JAB_1']['markers']=[('HIT_ON',4),('HIT_OFF',7),('END',22),('PUNCH_CONTACT',4),('COMBO_ON',10)]
        with self.assertRaisesRegex(ValueError,'marker'):move_data(clips,geometry)

    def installed(self):
        m=json.loads((PACKAGE/'export-manifest.json').read_text())
        if not m.get('own_attacks'):self.skipTest('Reviewed A matched source not installed')
        if m.get('own_air_motions'):
            from scripts.subzero.air_stage import outer_guard
            outer_guard(PACKAGE)
        r=dict(m);r['files']=dict(m['files'],**{'export-manifest.json':dict(bytes=(PACKAGE/'export-manifest.json').stat().st_size,sha256=digest(PACKAGE/'export-manifest.json'))});return r

    def test_installed_full39ledger_preserves_nine_clips_and_actual_source_geometry(self):
        r=self.installed();self.assertEqual(len(r['files']),95 if r.get('own_original_menus') else 88 if r.get('own_source_head_UI') else 87 if r.get('own_taunt') else 84 if r.get('own_air_motions')else 72 if r.get('own_motions')else 64 if r.get('own_dash')else 62 if r.get('own_grabs')else 56 if r.get('own_combat')else 39);self.assertEqual(len(r['animations']),59 if r.get('own_original_menus') else 54 if r.get('own_taunt') else 53 if r.get('own_air_motions')else 43 if r.get('own_motions')else 36 if r.get('own_dash')else 35 if r.get('own_grabs')else 31 if r.get('own_combat')else 16);guard(PACKAGE,r)
        self.assertEqual(len(r['attack_authoring']['original_native_clips']),9);self.assertEqual(len(r['attack_authoring']['original_pose_markers']),9)

    def test_replaced_ice_runtime_is_rejected_by_A_source_ledger(self):
        r=self.installed()
        with tempfile.TemporaryDirectory()as temporary:
            stage=Path(temporary)/'package';shutil.copytree(PACKAGE,stage);path=stage/'SubZeroIce.asm';path.write_bytes(path.read_bytes()+b'\n// unrelated mutation\n')
            with self.assertRaisesRegex(ValueError, 'Actual current95 physical file differs: SubZeroIce.asm' if r.get('own_original_menus') else 'Current physical88 file changed: SubZeroIce.asm' if r.get('own_source_head_UI') else 'Current physical taunt-managed bytes differ: SubZeroIce.asm' if r.get('own_taunt') else 'Current physical matched air file differs: SubZeroIce.asm' if r.get('own_air_motions') else 'Protected original source/runtime'):guard(stage,r)


if __name__=='__main__':unittest.main()
