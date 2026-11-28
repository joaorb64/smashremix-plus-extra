"""Owned physical special timing and preserved core/source contracts."""
import hashlib
import json
from pathlib import Path
import unittest
from scripts.subzero.special_data import SPECIALS,BASELINE_MODEL,markers,move_data

ROOT=Path(__file__).resolve().parents[1];PACKAGE=ROOT/'extra_characters/SubZero'


class SubZeroSpecialDataTests(unittest.TestCase):
    def test_finite_source_markers_and_physical_contact_windows_are_exact(self):
        clips={s:dict(report=dict(duration_ticks=r['duration'],source_fps=60,source_start=0,loop=r.get('loop',False)),markers=list(markers(s).items()))for s,r in SPECIALS.items()}
        geometry={name:dict(engine_joint=j,center=(1,2,3),radius=60)for name,j in [('slide_foot',28),('rising_hand',16)]}
        data=move_data(clips,geometry)
        self.assertEqual(len(SPECIALS),6);self.assertEqual(data.count(b'Moveset.HITBOX('),3)
        self.assertNotIn(b'GO_TO(',data);self.assertNotIn(b'LOOP(',data);self.assertNotIn(b'Freeze',data)
        self.assertIn(b'1,1,10,0,0,1,35,0,80,30',data);self.assertEqual(data.count(b'1,1,9,0,0,1,25,0,90,80'),2)
        clips['USP_AIR']['markers']=[('LAUNCH',6),('HIT_ON',8),('HIT_OFF',15),('END',38)]
        with self.assertRaisesRegex(ValueError,'marker'):move_data(clips,geometry)

    def test_installed_group_preserves_actual_body_original_three_clips_and_full_source_contract(self):
        m=json.loads((PACKAGE/'export-manifest.json').read_text())
        if not m.get('own_specials'):self.skipTest('Reviewed matched specials not installed')
        if m.get('own_air_motions'):
            from scripts.subzero.air_stage import outer_guard
            outer_guard(PACKAGE)
        if m.get('own_original_menus'):
            from scripts.subzero.menu_contract import outer_guard as menu_guard, MENU
            view=menu_guard(PACKAGE)
            previous=view['historical88_manifest']
            self.assertEqual(m,view['current95_manifest'])
            self.assertEqual((len(m['files'])+1,len(m['animations']),len(previous['animations'])),(95,59,54))
            self.assertEqual(set(m['animations']),set(previous['animations'])|set(MENU))
            self.assertEqual(len(m['special_authoring']['original_native_bytes']),3)
            for slot in previous['animations']:
                self.assertEqual(hashlib.sha256((PACKAGE/'animations'/(slot+'.bin')).read_bytes()).hexdigest(),previous['files']['animations/'+slot+'.bin']['sha256'])
        else:
            self.assertEqual(len(m['animations']),54 if m.get('own_taunt') else 53 if m.get('own_air_motions')else 43 if m.get('own_motions')else 36 if m.get('own_dash')else 35 if m.get('own_grabs')else 31 if m.get('own_combat')else 16 if m.get('own_attacks')else 9)
        self.assertEqual(hashlib.sha256((PACKAGE/'character.bin').read_bytes()).hexdigest(),BASELINE_MODEL)
        for slot,digest in m['special_authoring']['original_native_bytes'].items():self.assertEqual(hashlib.sha256((PACKAGE/'animations'/(slot+'.bin')).read_bytes()).hexdigest(),digest)
        self.assertEqual(m['special_authoring']['retained_zero_user_ids'],[['materials',n]for n in ('IceEye','LinKueiBlue','NinjaBlack','Skin')])
        g=m['special_geometry'];self.assertLessEqual(g['maximum_contact_outside_native'],0);self.assertLessEqual(g['maximum_sole_height_delta_native'],2);self.assertGreaterEqual(g['minimum_body_floor_delta_native'],-2)


if __name__=='__main__':unittest.main()
