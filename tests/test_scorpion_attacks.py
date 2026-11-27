"""Actual geometry/default-size and saved timing contracts for the A group."""
import copy
import json
import math
from pathlib import Path
import struct
import unittest
import numpy as np

from scripts.scorpion.attack_data import ATTACKS,markers,move_data
from scripts.scorpion.source_contract import PACKAGE
from scripts.scorpion.audit_specials import joint_cloud
from scripts.scorpion.verify_specials import verify
from scripts.scorpion.specials_data import ALL_SLOTS
from scripts.scorpion.combat_data import COMBAT
from scripts.scorpion.grab_data import GRABS
from scripts.scorpion.motion_data import MOTIONS
from scripts.scorpion.air_data import AIR_MOTIONS
from scripts.scorpion.menu_data import MENU
from scripts.scorpion.entrance_data import ENTRY


class ScorpionAttackSourceTests(unittest.TestCase):
    def geometry(self):
        profile=json.loads((PACKAGE/'profile.json').read_text());model=(PACKAGE/'character.bin').read_bytes()
        size=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0];boxes={}
        for name in {r['limb'] for r in ATTACKS.values()}:
            joint=next(j for j in profile['joints'] if j['name']==name);points=joint_cloud(model,profile,joint['index']);center=np.rint((points.min(0)+points.max(0))/2)
            radius=math.ceil(float(np.linalg.norm(points-center,axis=1).max())*size)+4
            boxes[name]=dict(center_local_native=center.tolist(),radius_native=radius,engine_joint=joint['engine_id'],
                default_actor_size_baked_into_radius_once=True,minimum_native_margin=float(radius-np.linalg.norm(points-center,axis=1).max()*size))
        return dict(physical_bounds=boxes)

    def test_rejects_saved_marker_loop_and_undercovered_actual_geometry(self):
        reports={n:dict(loop=False,duration_ticks=r['duration'],markers=markers(n)) for n,r in ATTACKS.items()};geometry=self.geometry()
        move_data(reports,geometry)
        for failure in ('marker','loop','physical_coverage'):
            with self.subTest(failure=failure):
                clips=copy.deepcopy(reports);physical=copy.deepcopy(geometry)
                if failure=='marker':clips['JAB_1']['markers']['COMBO_ON']=11
                elif failure=='loop':clips['DTILT']['loop']=True
                else:physical['physical_bounds']['foot.R']['minimum_native_margin']=-1
                with self.assertRaises(ValueError):move_data(clips,physical)

    def test_installed_group_preserves_eight_specials_and_actual_limb_spheres(self):
        manifest=verify(PACKAGE)
        if not manifest.get('own_mk_normals'):self.skipTest('Reviewed original A group not installed yet')
        source=json.loads((PACKAGE/'attack-source.json').read_text());boxes=source['packed_attack_audit']['physical_bounds'];actual=self.geometry()['physical_bounds']
        expected=(*ALL_SLOTS,*ATTACKS,*(COMBAT if manifest.get('own_mk_power_and_air')else ()),*(GRABS if manifest.get('own_native_grabs')else ()),*(('DASH_ATTACK',)if manifest.get('own_native_dash')else ()),*(MOTIONS if manifest.get('own_major_motions')else ()),*(AIR_MOTIONS if manifest.get('own_air_motions')else ()),*(('TAUNT',)if manifest.get('own_taunt')else ()))
        self.assertEqual(set(manifest['animations']),set(expected)|set(MENU if manifest.get('own_menu_presentation')else ())|set(ENTRY if manifest.get('own_grounded_entry')else ()))
        for name,box in actual.items():
            for field in box:self.assertEqual(box[field],boxes[name][field],(name,field))
        self.assertLessEqual(source['packed_attack_audit']['maximum_support_sole_difference_native'],2)
        self.assertGreaterEqual(source['packed_attack_audit']['minimum_any_boot_clearance_from_existing_stance_native'],-2)
        self.assertTrue(source['source_native_audit']['source_poses_evaluated_directly'])
        self.assertEqual(source['source_native_audit']['native_triangles_verified'],741)
        self.assertGreaterEqual(source['source_native_audit']['minimum_active_source_fist_boot_sphere_margin_native'],0)


if __name__=='__main__':unittest.main()
