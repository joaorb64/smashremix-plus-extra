"""Native-layout/portable evidence controls for the ten-clip air layer."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from scripts.scorpion.source_contract import PACKAGE,sha
from scripts.scorpion.verify_specials import verify
from scripts.scorpion.air_data import AIR_MOTIONS,ROOT_PROGRAM_SHA
from scripts.scorpion.air_moves import integration,binding_rows
from scripts.scorpion.air_layout import native_clip,split_body
from scripts.scorpion.air_contract import BASELINE_MANIFEST,REVIEWED_BLEND,OVERLAYS,baseline_subject,validate_proof,verify_air,json_record
from scripts.scorpion.special_air_contract import historical_raw_reader,baseline_subject as continuity_subject


class ScorpionAirSourceTests(unittest.TestCase):
    def installed(self):
        manifest=verify(PACKAGE)
        if not manifest.get('own_air_motions'):self.skipTest('Reviewed51-clip air layer not installed')
        proof,prior=baseline_subject(PACKAGE,manifest);return manifest,proof,prior,json_record(proof,'authoring')

    def test_exact11_parameter_rows_preserve_original_native_highbits_and_shared_squat(self):
        source=integration();self.assertEqual(source.count(b'Character.edit_action_parameters('),11);self.assertNotIn(b'Character.edit_action(',source);self.assertNotIn(b'0xC0,',source)
        self.assertEqual([a for row in AIR_MOTIONS.values()for a in row['actions']],[0x13,0x14,0x15,0x16,0x17,0x18,0x19,0x1A,0x1B,0x1F,0x20]);rows=binding_rows();self.assertEqual(rows['JUMP_SQUAT']['native_actions'],[0x14,0x15]);self.assertEqual(rows['RUN_TURN']['native_roles'],[1,*range(4,29)]);self.assertFalse(rows['RUN_TURN']['original_root_rotation_external']);self.assertTrue(rows['RUN_TURN']['original_hidden_root_external'])
        for name in('JUMP_B','AIR_JUMP_B'):self.assertEqual(rows[name]['native_roles'],[2,*range(4,29)]);self.assertTrue(rows[name]['original_root_rotation_external'])

    def test_full161_inventory_keeps145_old_RAW_and_qualified41_subject(self):
        manifest,proof,prior,author=self.installed()
        old51=continuity_subject(PACKAGE,manifest)[1]if manifest.get('own_special_air_continuity')else manifest
        expected_inventory=(101,80,58)if manifest.get('own_grounded_entry')else(97,80,56)if manifest.get('own_stock_hud_icons')else(94,80,56)if manifest.get('own_source_portrait')else(91,80,56)if manifest.get('own_menu_presentation')else(85,80,52)if manifest.get('own_taunt')else(82,80,51)if manifest.get('own_special_air_continuity')else(81,80,51)
        self.assertEqual((len(manifest['matched_outputs'])+1,len(manifest['reference_files']),len(manifest['animations'])),expected_inventory)
        self.assertEqual(old51['blend_sha256'],REVIEWED_BLEND);self.assertEqual(len(prior['animations']),41);self.assertEqual(hashlib.sha256(proof['prior_manifest_text'].encode()).hexdigest(),BASELINE_MANIFEST)
        self.assertEqual(len(author['preserved_actions']),42);self.assertEqual(len(author['new_action_fingerprints']),10)
        old_raw=historical_raw_reader(PACKAGE)
        for n,h in author['canonical_package_sha256'].items():
            if n not in OVERLAYS:self.assertEqual(old_raw(n),h,n)
        for s,r in prior['animations'].items():self.assertEqual(old51['animations'][s],r);self.assertEqual(old_raw(f'animations/{s}.bin'),r['sha256'])

    def test_actual_original_root_copy_and_ordinary_masquerade_negative(self):
        manifest,proof,prior,author=self.installed()
        for slot,want in ROOT_PROGRAM_SHA.items():
            body=bytes.fromhex(proof['strict_hidden_body_hex'][slot]);root=author['original_hidden_roots'][slot];span=bytes.fromhex(root['original_span_hex']);program=bytes.fromhex(root['executed_program_hex']);binary=(PACKAGE/'animations'/f'{slot}.bin').read_bytes();self.assertEqual(hashlib.sha256(program).hexdigest(),want);self.assertEqual(native_clip(slot,body,span,program),binary);self.assertEqual(len(split_body(binary,body,span)),26)
            with self.assertRaises(ValueError):split_body(body,body,span)
            damaged=bytearray(program);damaged[4]^=1
            with self.assertRaises(ValueError):native_clip(slot,body,span,damaged)

    def test_self_consistent_ledger_cannot_rewrite_runtime_body_oldproof_or_root(self):
        manifest,proof,prior,author=self.installed()
        with tempfile.TemporaryDirectory()as temporary:
            folder=Path(temporary)/'Scorpion';shutil.copytree(PACKAGE,folder)
            for name in('ScorpionSpear.asm','motion-source.json','animations/DASH_ATTACK.bin','profile.json'):
                original=(folder/name).read_bytes();(folder/name).write_bytes(original+b' ')
                with self.assertRaisesRegex(ValueError,'protected qualified input'):baseline_subject(folder,manifest)
                (folder/name).write_bytes(original)
            name='ScorpionAirMotions.asm';original=(folder/name).read_bytes();(folder/name).write_bytes(original+b'\n// plausible replacement\n')
            with self.assertRaisesRegex(ValueError,'protected qualified input|parameter-only derivation'):baseline_subject(folder,manifest)

    def test_rehashed_native_receipt_or_timing_rewrite_is_still_rejected(self):
        manifest,proof,prior,author=self.installed()
        for name in('native_phase','native_world','source_timing','decoded_review'):
            bad=copy.deepcopy(proof);value=json.loads(bad['records'][name]['text'])
            if isinstance(value,list):value.pop()
            else:value['fabricated_native_result']=True
            text=json.dumps(value,indent=2)+'\n';bad['records'][name]=dict(text=text,sha256=hashlib.sha256(text.encode()).hexdigest())
            with self.subTest(record=name),self.assertRaisesRegex(ValueError,'Pinned reviewed air evidence'):validate_proof(bad)

    def test_native_timing_phase_geometry_and_composed_seam_receipts_are_complete(self):
        manifest,proof,prior,author=self.installed();phase=json_record(proof,'native_phase');world=json_record(proof,'native_world');audit=json_record(proof,'audit');self.assertEqual((len(phase['root_rows']),len(phase['phase_rows']),len(world['rows']),len(audit['samples']),len(audit['composed_pose_joins'])),(212,32,328,247,20));self.assertTrue(audit['global_vertex_tolerance_not_added']);self.assertLessEqual(audit['maximum_ground_support_sole_error_native'],2);self.assertGreaterEqual(audit['minimum_ground_body_floor_delta_native'],-2)
        for mode in('source','packed'):
            timing=json_record(proof,mode+'_timing');heavy=next(r for r in timing['outputs']if r['slot']=='LANDING_HEAVY');self.assertEqual((heavy['native_animation_rate'],heavy['total_game_ticks'],heavy['terminal_GAME_ticks']),(.5,23,1));squat=next(r for r in timing['outputs']if r['slot']=='JUMP_SQUAT');self.assertEqual(squat['squat_tail_unused_from_source_frame'],5)

    def test_installed_external_study_is_rejected_before_blender(self):
        self.installed();from scripts.scorpion_pipeline import run
        args=SimpleNamespace(install_stage=None,air_study=PACKAGE.parent/'unreviewed-air-draft')
        with patch.dict('os.environ',{'BLITZ_HEAVY_LOCK_HELD':'1'}),patch('scripts.scorpion_pipeline.subprocess.run')as launch,self.assertRaisesRegex(ValueError,'canonical source only'):run(args)
        launch.assert_not_called()


if __name__=='__main__':unittest.main()
