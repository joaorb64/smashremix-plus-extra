"""Real hand/flags/timing and complete prior28 preservation for native grabs."""
import copy
import json
import math
import struct
import unittest
import numpy as np

from scripts.scorpion.source_contract import PACKAGE,sha
from scripts.scorpion.verify_specials import verify,logical_bytes
from scripts.scorpion.audit_specials import joint_cloud
from scripts.scorpion.grab_data import GRABS,markers
from scripts.scorpion.grab_moves import move_data,integration_source


class ScorpionGrabSourceTests(unittest.TestCase):
    def physical(self):
        profile=json.loads((PACKAGE/'profile.json').read_text());joint=profile['joints'][12]
        points=joint_cloud((PACKAGE/'character.bin').read_bytes(),profile,12);center=np.rint((points.min(0)+points.max(0))/2)
        size=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0];radius=math.ceil(float(np.linalg.norm(points-center,axis=1).max())*size)+4
        return dict(physical_bounds={'hand.R':dict(engine_joint=joint['engine_id'],center_local_native=center.tolist(),radius_native=radius,
            default_actor_size_baked_into_radius_once=True,minimum_native_margin=float(radius-np.linalg.norm(points-center,axis=1).max()*size))})

    def test_saved_markers_flags_and_real_right_hand_coverage_are_required(self):
        clips={s:dict(loop=False,duration_ticks=r['duration'],markers=markers(s))for s,r in GRABS.items()};physical=self.physical();generated=move_data(clips,physical)
        self.assertIn(b'0x5C000002',generated);self.assertNotIn(b'0x58000001',generated)
        for failure in ('marker','loop','duration','left_hand','coverage','size_once'):
            with self.subTest(failure=failure):
                reports=copy.deepcopy(clips);geometry=copy.deepcopy(physical)
                if failure=='marker':reports['THROW_B']['markers']['RELEASE']-=1
                elif failure=='loop':reports['GRAB_PULL']['loop']=True
                elif failure=='duration':reports['GRAB']['duration_ticks']-=1
                elif failure=='left_hand':geometry['physical_bounds']['hand.R']['engine_joint']=10
                elif failure=='coverage':geometry['physical_bounds']['hand.R']['minimum_native_margin']=-1
                else:geometry['physical_bounds']['hand.R']['default_actor_size_baked_into_radius_once']=False
                with self.assertRaises(ValueError):move_data(reports,geometry)

    def test_installed_source_and_native_runtime_keep_hidden29_and_no_wait_descriptor(self):
        manifest=verify(PACKAGE)
        if not manifest.get('own_native_grabs'):self.skipTest('Reviewed native grab group not installed')
        source=json.loads((PACKAGE/'grab-source.json').read_text());runtime=integration_source()
        self.assertEqual(runtime,logical_bytes(PACKAGE/'ScorpionGrabs.asm'));self.assertEqual(source['native_action_flags'],0x10000001)
        self.assertEqual(runtime.count(b'Character.edit_action_parameters(SCORPION,'),4);self.assertNotIn(b'Character.edit_action_parameters(SCORPION,Action.GrabWait',runtime)
        self.assertIn(b'lw t1,0x928(v0)',runtime);self.assertNotIn(b'lw t1,0x910(v0)',runtime)
        self.assertEqual(len(manifest['animations']),58 if manifest.get('own_grounded_entry')else 56 if manifest.get('own_menu_presentation')else 52 if manifest.get('own_taunt')else 51 if manifest.get('own_air_motions')else 41 if manifest.get('own_major_motions')else 33 if manifest.get('own_native_dash')else 32);self.assertEqual(len(source['preserved_actions']),29)
        self.assertEqual(len(manifest['protected_full_animation_bytes']),28)
        from scripts.scorpion.special_air_contract import historical_raw_reader
        old_raw=historical_raw_reader(PACKAGE)
        for slot,value in manifest['protected_full_animation_bytes'].items():self.assertEqual(old_raw(f'animations/{slot}.bin'),value)
        self.assertEqual(source['source_native_audit']['old_source_actions_readback'],29);self.assertEqual(source['source_native_audit']['native_triangles_verified'],741)
        self.assertGreaterEqual(source['source_native_audit']['minimum_active_source_fist_boot_sphere_margin_native'],0)
        self.assertLessEqual(source['packed_grab_audit']['maximum_support_sole_difference_native'],2)
        self.assertGreaterEqual(source['packed_grab_audit']['minimum_grounded_boot_clearance_native'],-2)


if __name__=='__main__':unittest.main()
