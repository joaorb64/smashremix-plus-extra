"""Dash-only role/layout/finite contact and historical preservation controls."""
import copy
import hashlib
import json
import math
from pathlib import Path
import shutil
import tempfile
import unittest
import numpy as np
from scripts.scorpion.source_contract import PACKAGE,sha
from scripts.scorpion.dash_layout import FLAGS,DASH,native_clip,ROOT_SHA
from scripts.scorpion.dash_decode import split_body
from scripts.scorpion.dash_moves import moves,integration,main_overlay
from scripts.scorpion.dash_contract import verify_dash,BASELINE_MANIFEST
from scripts.scorpion.verify_specials import verify
from scripts.scorpion.audit_specials import joint_cloud


class ScorpionDashSourceTests(unittest.TestCase):
    def installed(self):
        m=verify(PACKAGE)
        if not m.get('own_native_dash'):self.skipTest('Reviewed dash not installed yet')
        return m,json.loads((PACKAGE/'dash-source.json').read_text())

    def test_native_c0_integration_keeps_callbacks_physics_and_required_two_flag_roles(self):
        source=integration();self.assertEqual(FLAGS,0x40000001)
        self.assertEqual(source.count(b'Character.edit_action_parameters('),1);self.assertNotIn(b'Character.edit_action(',source)
        self.assertIn(b',0xC0,',source);self.assertIn(b'0x40000001',source)
        self.assertEqual(main_overlay(b'include "./ScorpionGrabs.asm"'),b'include "./ScorpionGrabs.asm"\ninclude "./ScorpionDash.asm"')
        with self.assertRaises(ValueError):main_overlay(b'include "./ScorpionDash.asm"')

    def test_actual_forearm_hand_clouds_fit_distinct_spheres_with_one_default_size_factor(self):
        profile=json.loads((PACKAGE/'profile.json').read_text());model=(PACKAGE/'character.bin').read_bytes();size=1.0499999523162842;boxes={}
        for name,index in (('forearm.R',11),('hand.R',12)):
            points=joint_cloud(model,profile,index);center=np.rint((points.min(0)+points.max(0))/2);radius=math.ceil(float(np.linalg.norm(points-center,axis=1).max())*size)+4
            self.assertGreaterEqual(radius-float(np.linalg.norm(points-center,axis=1).max())*size,4)
            boxes[name]=dict(engine_joint=index+4,center_local_native=center,radius_native=radius)
        data=moves(dict(physical_bounds=boxes));self.assertEqual(data.count(b'Moveset.HITBOX('),2);self.assertIn(b'WAIT(8)',data);self.assertIn(b'WAIT(6)',data)
        self.assertIn(b'HITBOX(15,0,0,',data);self.assertIn(b'HITBOX(16,1,0,',data);self.assertEqual(DASH['damage'],10)

    def test_installed_native_tree_is_exact_raw_cubic_root_plus_actual25_body_slots(self):
        manifest,proof=self.installed();body=bytes.fromhex(proof['body_animation_hex']);root=bytes.fromhex(proof['root_script_hex']);native=(PACKAGE/'animations/DASH_ATTACK.bin').read_bytes()
        self.assertEqual(hashlib.sha256(root).hexdigest(),ROOT_SHA);self.assertEqual(len(root),48);self.assertEqual(native_clip(body,root),native)
        tracks,actual_root=split_body(native,body);self.assertEqual(actual_root,root);self.assertEqual(len(tracks),26)
        with self.assertRaises(ValueError):split_body(body,body) # ordinary26 must never masquerade as TransN layout
        if manifest.get('own_major_motions'):
            from scripts.scorpion.motion_contract import baseline_subject
            unused,manifest=baseline_subject(PACKAGE,manifest)
        self.assertEqual(len(manifest['animations']),33)

    def test_historical_135_file_bridge_has_only_four_declared_overlays(self):
        manifest,proof=self.installed();self.assertEqual(hashlib.sha256(proof['prior_manifest_text'].encode()).hexdigest(),BASELINE_MANIFEST)
        self.assertEqual(len(proof['authoring']['preserved_actions']),33);self.assertEqual(len(proof['authoring']['old_native_clips_exact']),32)
        self.assertTrue(verify_dash(PACKAGE,manifest))
        if manifest.get('own_major_motions'):
            from scripts.scorpion.motion_contract import baseline_subject
            unused,manifest=baseline_subject(PACKAGE,manifest)
        self.assertEqual(len(manifest['matched_outputs'])+1,59);self.assertEqual(len(manifest['reference_files']),80)

    def test_self_consistent_manifest_cannot_launder_changed_prior_runtime_or_old_proof(self):
        manifest,proof=self.installed()
        with tempfile.TemporaryDirectory()as temporary:
            folder=Path(temporary)/'Scorpion';shutil.copytree(PACKAGE,folder)
            for name in ('ScorpionSpear.asm','grab-source.json','animations/GRAB.bin'):
                original=(folder/name).read_bytes();(folder/name).write_bytes(original+b' ')
                forged=copy.deepcopy(manifest)
                if name in forged['matched_outputs']:forged['matched_outputs'][name]['raw_stage_sha256']=sha(folder/name)
                with self.assertRaisesRegex(ValueError,r'protected (prior file|qualified input)'):verify_dash(folder,forged)
                (folder/name).write_bytes(original)


if __name__=='__main__':unittest.main()
