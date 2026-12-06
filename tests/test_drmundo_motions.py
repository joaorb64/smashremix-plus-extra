"""Actual installed239-file motion layer, preserved source and proof portability."""
import copy
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.drmundo.motion_data import SLOTS
from scripts.drmundo.motion_moves import move_data
from scripts.drmundo.motion_stage import guard,proof_guard,select_proof,stable_sha,CHANGED_BASELINE

PACKAGE=ROOT/'extra_characters/DrMundo'


class MundoMotionDataTests(unittest.TestCase):
    def installed(self):
        manifest=json.loads((PACKAGE/'source-manifest.json').read_text(encoding='utf-8'))
        if not manifest.get('own_major_motions'):self.skipTest('Reviewed seven-motion layer not installed')
        return manifest,json.loads((PACKAGE/'classic-integration.json').read_text(encoding='utf-8'))

    def test_matched239_inventory_preserves231_except_exact5_declared_overlays(self):
        manifest,record=self.installed();author=manifest['motion_authoring']
        if manifest.get('own_air_motions'):
            from scripts.drmundo.air_stage import historical_inventory
            inventory=historical_inventory(PACKAGE,manifest)
        else:inventory=set(manifest['generated_files'])|{'source-manifest.json'}
        self.assertEqual((len(manifest['generated_files'])+1,len(manifest['animations'])),(265,60)if manifest.get('own_original_arrival')else(261,58)if manifest.get('own_menu_acting')else(255,54)if manifest.get('own_source_hud')else(253,54)if manifest.get('own_taunt')else(250,53)if manifest.get('own_air_motions')else(239,43))
        self.assertEqual((len(author['baseline231_files']),len(author['original_native_clips']),len(author['original_pose_markers'])),(231,36,37))
        self.assertEqual(set(manifest['declared_original231_changes']),CHANGED_BASELINE)
        self.assertEqual(inventory-set(author['baseline231_files']),{'motions_data.asm',*('animations/'+s+'.bin'for s in SLOTS)})
        guard(PACKAGE,manifest)

    def test_all36_previous_clips_owned_idle_and_classic_model_stay_exact(self):
        manifest,record=self.installed();author=manifest['motion_authoring']
        for slot,expected in author['original_native_clips'].items():self.assertEqual(hashlib.sha256((PACKAGE/'animations'/f'{slot}.bin').read_bytes()).hexdigest(),expected)
        self.assertEqual(hashlib.sha256((PACKAGE/'character.bin').read_bytes()).hexdigest(),author['model_sha256'])
        self.assertEqual(hashlib.sha256((PACKAGE/'profile.json').read_bytes()).hexdigest(),author['profile_sha256'])
        self.assertTrue(record['major_motion_overlay']['preserved159_bank214_routes11_hurtboxes'])

    def test_parameter_only_ordinary_bindings_retain_commands_and_callbacks(self):
        manifest,record=self.installed();source=move_data(manifest['animations'],manifest['motion_authoring'])
        self.assertEqual(source.count(b'Character.edit_action_parameters('),7);self.assertNotIn(b'Character.edit_action(',source)
        self.assertEqual(source.count(b',-1,0x00000001)'),7)
        self.assertEqual([r['action']for r in manifest['motion_authoring']['motion_tuning'].values()],[0xB,0xC,0xD,0xF,0x10,0x11,0x12])

    def test_full_quarter_geometry_and_geometric_seams_keep_existing_bounds(self):
        manifest,record=self.installed();proof=record['major_motion_overlay']['source_native_geometry'];proof_guard(proof)
        self.assertEqual((len(proof['integer_samples']),len(proof['quarter_samples']),len(proof['hurtbox_coverage'])),(342,1347,3762))
        self.assertEqual(proof['maximum_body_horizontal_carry_native'],0.)
        self.assertTrue(proof['pelvis_sway_analytic_bound_and_loop_zero_net_proved'])
        self.assertEqual(stable_sha(proof),manifest['motion_geometry_sha256'])

    def test_mutated_surface_floor_or_intra_dash_hold_is_rejected(self):
        manifest,record=self.installed();original=record['major_motion_overlay']['source_native_geometry']
        for field,value in(('maximum_direct_source_native_vertex_default',2.000001),('minimum_boot_floor_delta_native',-2.000001),('maximum_body_horizontal_carry_native',.250001)):
            changed=copy.deepcopy(original);changed[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):proof_guard(changed)
        changed=copy.deepcopy(original);changed['native_fractional_dash_run_joins'][0]['all26_intra_clip_packed_hold_error']=.000001
        with self.assertRaises(ValueError):proof_guard(changed)

    def test_portable_embedded_proof_needs_no_ignored_paths_and_rejects_changed_curve(self):
        manifest,record=self.installed();author=manifest['motion_authoring'];selected=record['major_motion_overlay'];fingerprint=selected['source_action_fingerprints']
        with tempfile.TemporaryDirectory(prefix='mundo-motion-portable-')as temporary:
            package=Path(temporary);edited=copy.deepcopy(record);edited['major_motion_overlay']['original_geometry_receipt_path']='Z:/absent-local-history/source-native-motion-audit.json'
            (package/'classic-integration.json').write_text(json.dumps(edited),encoding='utf-8')
            current={'actions':copy.deepcopy(fingerprint['curves'])};markers=copy.deepcopy(fingerprint['markers'])
            actual=select_proof(package,package/'absent-historical-scene.blend',author,current,markers)
            self.assertEqual(actual['source_native_geometry_sha256'],selected['source_native_geometry_sha256'])
            first=next(iter(current['actions']));current['actions'][first].append(dict(path='deliberate changed curve',index=0,keys=[]))
            with self.assertRaises(ValueError):select_proof(package,package/'absent-historical-scene.blend',author,current,markers)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--package',type=Path,required=True,help='Exact first staged package or installed matched package')
    parser.add_argument('--output',type=Path)
    args,rest=parser.parse_known_args();PACKAGE=args.package.resolve()
    manifest=json.loads((PACKAGE/'source-manifest.json').read_text(encoding='utf-8'))
    if not manifest.get('own_major_motions')or len(manifest['generated_files'])+1!=(250 if manifest.get('own_air_motions')else 239):raise ValueError('Direct six-data gate requires actual239 or reviewed250-file stage; no baseline skips')
    if args.output and args.output.exists():raise FileExistsError('Preserve earlier preinstall data receipt')
    result=unittest.main(argv=[sys.argv[0],*rest],exit=False).result
    passed=result.wasSuccessful()and result.testsRun==6 and not result.skipped
    receipt=dict(pass_all=passed,package=str(PACKAGE),checks=result.testsRun,skipped=len(result.skipped),failures=len(result.failures),errors=len(result.errors),
        manifest_sha256=hashlib.sha256((PACKAGE/'source-manifest.json').read_bytes()).hexdigest(),fixture_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    raise SystemExit(0 if passed else 1)
