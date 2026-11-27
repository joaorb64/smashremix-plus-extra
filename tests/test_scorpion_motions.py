"""Owned8 ground motions: protected source lineage, ordinary tree, joins and mutation controls."""
import copy
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts.scorpion.source_contract import PACKAGE,sha
from scripts.scorpion.verify_specials import verify
from scripts.scorpion.motion_contract import BASELINE_MANIFEST,REVIEWED_BLEND,OVERLAYS,baseline_subject,validate_proof,json_record
from scripts.scorpion.motion_moves import integration,main_overlay
from scripts.scorpion.motion_data import MOTIONS
from scripts.blitz_humanoid.animation import decode_tracks


class ScorpionMotionSourceTests(unittest.TestCase):
    def installed(self):
        manifest=verify(PACKAGE)
        if not manifest.get('own_major_motions'):self.skipTest('Reviewed41-clip motion layer not installed')
        proof,prior=baseline_subject(PACKAGE,manifest);return manifest,proof,prior,json_record(proof,'authoring')

    def test_exact_eight_common_ids_keep_native_scripts_and_callbacks(self):
        self.assertEqual([r['action']for r in MOTIONS.values()],[0xA,0xB,0xC,0xD,0xF,0x10,0x11,0x12]);source=integration()
        self.assertEqual(source.count(b'Character.edit_action_parameters('),8);self.assertEqual(source.count(b',-1,0x1)'),8);self.assertNotIn(b'Character.edit_action(',source);self.assertNotIn(b'0xC0,',source);self.assertNotIn(b'0x40000001',source)
        self.assertEqual(main_overlay(b'include "./ScorpionDash.asm"'),b'include "./ScorpionDash.asm"\ninclude "./ScorpionMotions.asm"')
        with self.assertRaises(ValueError):main_overlay(b'include "./ScorpionMotions.asm"')

    def test_complete149_set_and_pinned_old33_subject_are_not_rebased(self):
        manifest,proof,prior,author=self.installed();self.assertEqual((len(manifest['matched_outputs'])+1,len(manifest['reference_files']),len(manifest['animations'])),(101,80,58)if manifest.get('own_grounded_entry')else(97,80,56)if manifest.get('own_stock_hud_icons')else(94,80,56)if manifest.get('own_source_portrait')else(91,80,56)if manifest.get('own_menu_presentation')else(85,80,52)if manifest.get('own_taunt')else(82,80,51)if manifest.get('own_special_air_continuity')else(81,80,51)if manifest.get('own_air_motions')else(69,80,41));self.assertEqual(len(prior['animations']),33)
        subject=manifest
        if manifest.get('own_air_motions'):
            from scripts.scorpion.air_contract import baseline_subject as air_subject
            unused,subject=air_subject(PACKAGE,manifest)
        self.assertEqual(hashlib.sha256(proof['prior_manifest_text'].encode('utf-8')).hexdigest(),BASELINE_MANIFEST);self.assertEqual(subject['blend_sha256'],REVIEWED_BLEND)
        from scripts.scorpion.special_air_contract import historical_raw_reader,baseline_subject as continuity_subject
        old_raw=historical_raw_reader(PACKAGE);old51=continuity_subject(PACKAGE,manifest)[1]if manifest.get('own_special_air_continuity')else manifest
        for name,value in author['canonical_package_sha256'].items():
            if name not in OVERLAYS:self.assertEqual(old_raw(name),value,name)
        for slot,row in prior['animations'].items():self.assertEqual(old51['animations'][slot],row);self.assertEqual(old_raw(f'animations/{slot}.bin'),row['sha256'])

    def test_actual26_entry_clocks_loops_and_fractional_native_join(self):
        manifest,proof,prior,author=self.installed();decoded={s:decode_tracks((PACKAGE/'animations'/f'{s}.bin').read_bytes(),26)for s in MOTIONS}
        for slot,row in MOTIONS.items():
            tracks=decoded[slot];self.assertEqual(len(tracks),26);self.assertEqual({t.duration for t in tracks.values()},{row['duration']});self.assertEqual({t.loop for t in tracks.values()},{row['loop']})
            for t in tracks.values():self.assertEqual(t.initial,t.final);self.assertEqual(t.initial[6:],(4096,4096,4096))
            dummy=tracks[25];self.assertTrue(all(s.initial==s.target for s in dummy.segments))
        for tick in (16,16.25,16.5,16.75,17):
            for index in range(26):self.assertEqual(decoded['DASH'][index].sample(tick),decoded['RUN'][index].sample(0))

    def test_self_consistent_current_ledger_cannot_launder_old_runtime_c0_or_proof(self):
        manifest,proof,prior,author=self.installed()
        with tempfile.TemporaryDirectory()as temporary:
            folder=Path(temporary)/'Scorpion';shutil.copytree(PACKAGE,folder)
            for name in ('ScorpionSpear.asm','animations/DASH_ATTACK.bin','dash-source.json','profile.json'):
                data=(folder/name).read_bytes();(folder/name).write_bytes(data+b' ')
                with self.assertRaisesRegex(ValueError,'protected qualified input'):baseline_subject(folder,manifest)
                (folder/name).write_bytes(data)

    def test_embedded_receipt_and_native_role_corruption_are_rejected(self):
        manifest,proof,prior,author=self.installed()
        for name in ('prior_manifest','native_receipt','roles','prior_main','native_controls'):
            bad=copy.deepcopy(proof)
            if name=='prior_manifest':bad['prior_manifest_text']+=' '
            elif name=='native_receipt':bad['records']['native_world']['text']+=' '
            elif name=='roles':bad['actual_native_roles'].append(29)
            elif name=='prior_main':bad['prior_main_text']+='\n// altered native movement parent\n'
            else:
                value=json.loads(bad['records']['native_transition']['text']);value['rows'].pop();text=json.dumps(value,indent=2)+'\n';bad['records']['native_transition']=dict(text=text,sha256=hashlib.sha256(text.encode()).hexdigest())
            with self.subTest(control=name),self.assertRaises(ValueError):validate_proof(bad)

    def test_world_plant_and_actual_native_boundaries_remain_explicit(self):
        manifest,proof,prior,author=self.installed();audit=json_record(proof,'audit');world=json_record(proof,'native_world');transition=json_record(proof,'native_transition')
        self.assertEqual(len(world['frames']),42);self.assertEqual({r['native_run_speed']for r in world['frames']},{75.});self.assertTrue(transition['prospective_uninstalled_resource_provider']);self.assertFalse(transition['live_gameplay_verified'])
        for row in world['frames']:self.assertEqual(row['actual_original_run_clock'],row['frame']%20);self.assertAlmostEqual(row['actual_top_position_native'][0],row['facing']*row['frame']*75,places=4)
        self.assertEqual(len(audit['actual_native_world_contact_rows']),12)
        for row in audit['actual_native_world_contact_rows']:self.assertLessEqual(row['actual_evaluated_source_world_foot_slip_native'],.02);self.assertLessEqual(row['actual_packed_world_foot_slip_native'],row['derived_existing_codec_bound_native'])
        self.assertEqual(len(audit['samples']),618);self.assertLessEqual(audit['maximum_actual_native_and_source_support_sole_error_native'],2);self.assertGreaterEqual(audit['minimum_actual_native_and_source_floor_delta_native'],-2)

    def test_installed_explicit_external_study_is_rejected_before_blender(self):
        self.installed();from scripts.scorpion_pipeline import run
        args=SimpleNamespace(install_stage=None,motion_study=PACKAGE.parent/'unreviewed-motion-draft')
        with patch.dict('os.environ',{'BLITZ_HEAVY_LOCK_HELD':'1'}),patch('scripts.scorpion_pipeline.subprocess.run')as launch,self.assertRaisesRegex(ValueError,'canonical source only'):run(args)
        launch.assert_not_called()

    def test_heap_requirement_comes_from_all_actual_resource_bytes(self):
        manifest,proof,prior,author=self.installed();aligned=lambda n:(n+15)&~15
        old=max(aligned((PACKAGE/'animations'/f'{s}.bin').stat().st_size)for s in prior['animations']);required={s:aligned((PACKAGE/'animations'/f'{s}.bin').stat().st_size)for s in MOTIONS}
        self.assertEqual(max(required,key=required.get),'IDLE');self.assertGreater(required['IDLE'],old);self.assertEqual(required['IDLE'],aligned(author['animation_reports']['IDLE']['bytes']))
        # This source test intentionally makes no guessed allocation claim.
        # verify_motion_heap executes actual98-fighter scan/setup/malloc later.


if __name__=='__main__':unittest.main()
