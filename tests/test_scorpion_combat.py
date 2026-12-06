"""Owned power/flying attack timing, real limbs and complete old-set protection."""
import copy
import json
import math
import struct
import unittest
import numpy as np

from scripts.scorpion.spear_damage_contract import real_predecessor
from scripts.scorpion.source_contract import PACKAGE,content_sha,sha
from scripts.scorpion.audit_specials import joint_cloud
from scripts.scorpion.specials_data import ALL_SLOTS
from scripts.scorpion.attack_data import ATTACKS
from scripts.scorpion.combat_data import COMBAT,markers
from scripts.scorpion.grab_data import GRABS
from scripts.scorpion.motion_data import MOTIONS
from scripts.scorpion.air_data import AIR_MOTIONS
from scripts.scorpion.menu_data import MENU
from scripts.scorpion.entrance_data import ENTRY
from scripts.scorpion.combat_moves import move_data,integration_source
from scripts.scorpion.verify_specials import verify,PROTECTED_NORMAL_FILES


class ScorpionCombatSourceTests(unittest.TestCase):
    def geometry(self):
        profile=json.loads((PACKAGE/'profile.json').read_text());model=(PACKAGE/'character.bin').read_bytes()
        size=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0];boxes={}
        for name in ('foot.L','foot.R','hand.L','hand.R'):
            joint=next(j for j in profile['joints']if j['name']==name);points=joint_cloud(model,profile,joint['index']);center=np.rint((points.min(0)+points.max(0))/2)
            radius=math.ceil(float(np.linalg.norm(points-center,axis=1).max())*size)+4
            boxes[name]=dict(center_local_native=center.tolist(),radius_native=radius,engine_joint=joint['engine_id'],
                default_actor_size_baked_into_radius_once=True,minimum_native_margin=float(radius-np.linalg.norm(points-center,axis=1).max()*size))
        return dict(physical_bounds=boxes)

    def test_rejects_saved_lag_window_loop_and_actual_geometry_undercoverage(self):
        reports={n:dict(loop=False,duration_ticks=r['duration'],markers=markers(n))for n,r in COMBAT.items()};geometry=self.geometry()
        move_data(reports,geometry)
        for failure in ('marker','loop','duration','size_once','coverage'):
            with self.subTest(failure=failure):
                clips=copy.deepcopy(reports);physical=copy.deepcopy(geometry)
                if failure=='marker':clips['NAIR']['markers']['AUTO_CANCEL_ON']-=1
                elif failure=='loop':clips['LANDING_DAIR']['loop']=True
                elif failure=='duration':clips['USMASH']['duration_ticks']+=1
                elif failure=='size_once':physical['physical_bounds']['foot.L']['default_actor_size_baked_into_radius_once']=False
                else:physical['physical_bounds']['hand.R']['minimum_native_margin']=-1
                with self.assertRaises(ValueError):move_data(clips,physical)

    def test_integration_uses_native_charge_and_existing_common_actions(self):
        text=integration_source().decode()
        self.assertLess(text.index('charge_frames:'),text.index('ChargeSmashAttacks.set_charged_smash_attacks'))
        self.assertIn('db 10,8,8,0',text)
        self.assertEqual(text.count('Character.edit_action_parameters('),17)
        self.assertNotIn('Character.edit_action(',text)

    def test_installed_full_group_protects_every_prior_clip_runtime_and_real_sphere(self):
        manifest=verify(PACKAGE)
        if not manifest.get('own_mk_power_and_air'):self.skipTest('Reviewed power/air group not installed yet')
        expected=(*ALL_SLOTS,*ATTACKS,*COMBAT,*(GRABS if manifest.get('own_native_grabs')else ()),*(('DASH_ATTACK',)if manifest.get('own_native_dash')else ()),*(MOTIONS if manifest.get('own_major_motions')else ()),*(AIR_MOTIONS if manifest.get('own_air_motions')else ()),*(('TAUNT',)if manifest.get('own_taunt')else ()))
        self.assertEqual(set(manifest['animations']),set(expected)|set(MENU if manifest.get('own_menu_presentation')else ())|set(ENTRY if manifest.get('own_grounded_entry')else ()))
        from scripts.scorpion.special_air_contract import historical_raw_reader
        old_raw=historical_raw_reader(PACKAGE)
        for slot in (*ALL_SLOTS,*ATTACKS):self.assertEqual(old_raw(f'animations/{slot}.bin'),manifest['protected_prior_animation_bytes'][slot])
        for name in PROTECTED_NORMAL_FILES:self.assertEqual(content_sha(real_predecessor(PACKAGE)/name),manifest['protected_normal_files'][name])
        source=json.loads((PACKAGE/'combat-source.json').read_text());packed=source['packed_combat_audit']
        self.assertLessEqual(packed['maximum_support_sole_difference_native'],2)
        self.assertGreaterEqual(packed['minimum_grounded_boot_clearance_native'],-2)
        self.assertTrue(source['source_native_audit']['pass_all']);self.assertEqual(source['source_native_audit']['old_source_actions_readback'],16)
        for limb,actual in self.geometry()['physical_bounds'].items():
            for field,value in actual.items():self.assertEqual(packed['physical_bounds'][limb][field],value,(limb,field))


if __name__=='__main__':unittest.main()
