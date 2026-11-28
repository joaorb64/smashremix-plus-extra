"""Real matched motion inventory, protected assets, limits and atomic rollback."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.subzero_pipeline import install, validate
from scripts.subzero.motion_stage import ADDED, CHANGED, guard, proof_guard
from scripts.subzero.motion_data import SLOTS

PACKAGE = ROOT / 'extra_characters/SubZero'
EXPLICIT_STAGE = False


class SubZeroMotionDataTests(unittest.TestCase):
    def current(self):
        path = PACKAGE / 'report.json'
        if EXPLICIT_STAGE:
            report = json.loads(path.read_text(encoding='utf-8'))
        else:
            report = json.loads((PACKAGE / 'export-manifest.json').read_text(encoding='utf-8'))
            report['files']['export-manifest.json'] = dict(bytes=(PACKAGE / 'export-manifest.json').stat().st_size,
                sha256=hashlib.sha256((PACKAGE / 'export-manifest.json').read_bytes()).hexdigest())
        if not report.get('own_motions'):
            self.skipTest('Reviewed complete motion stage not yet installed; direct --stage executes all six')
        if report.get('own_air_motions'):
            from scripts.subzero.air_stage import outer_guard
            outer_guard(PACKAGE, report)
        return report

    def stage_copy(self, temporary, report):
        stage = Path(temporary) / 'staged'
        shutil.copytree(PACKAGE, stage)
        (stage / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        return stage

    def test_complete72files43clips_preserved36_and_exact_parameter_only_commands(self):
        report = self.current()
        self.assertEqual((len(report['files']), len(report['animations'])), (95, 59) if report.get('own_original_menus') else (88, 54) if report.get('own_source_head_UI') else (87, 54) if report.get('own_taunt') else (84, 53) if report.get('own_air_motions') else (72, 43))
        if report.get('own_air_motions'):
            from scripts.subzero.air_stage import prior_subject
            prior72 = prior_subject(PACKAGE, report)
            self.assertEqual((len(prior72['files']), len(prior72['animations'])), (72, 43))
        self.assertEqual(len(report['motion_authoring']['original_native_clips']), 36)
        self.assertEqual(len(set(report['motion_authoring']['baseline64_files']) - CHANGED), 60)
        self.assertEqual(len(ADDED), 8)
        guard(PACKAGE, report)
        with tempfile.TemporaryDirectory() as temporary:
            self.assertEqual(validate(self.stage_copy(temporary, report))['motion_geometry']['pass_all'], True)
        text = (PACKAGE / 'motions_data.asm').read_text(encoding='utf-8')
        self.assertEqual(text.count('Character.edit_action_parameters('), 7)
        self.assertNotIn('Character.edit_action(', text)
        for slot in SLOTS:
            action = report['motion_authoring']['motion_tuning'][slot]['action']
            self.assertIn(f'SUBZERO,0x{action:02X},File.SUBZERO_ANIM_{slot},-1,0x00000001)', text)

    def test_changed_existing_freeze_runtime_is_rejected(self):
        report = self.current()
        with tempfile.TemporaryDirectory() as temporary:
            stage = Path(temporary) / 'package'; shutil.copytree(PACKAGE, stage)
            path = stage / 'SubZeroIce.asm'; path.write_bytes(path.read_bytes() + b'\n// unrelated runtime mutation\n')
            with self.assertRaisesRegex(ValueError, 'Actual current95 physical file differs: SubZeroIce.asm' if report.get('own_original_menus') else 'Current physical88 file changed: SubZeroIce.asm' if report.get('own_source_head_UI') else 'Current physical taunt-managed bytes differ: SubZeroIce.asm' if report.get('own_taunt') else 'Current physical matched air file differs: SubZeroIce.asm' if report.get('own_air_motions') else 'Protected original source/runtime'):
                guard(stage, report)

    def test_new_motion_payload_mutation_is_rejected_without_rebasing_identity(self):
        report = self.current()
        with tempfile.TemporaryDirectory() as temporary:
            stage = Path(temporary) / 'package'; shutil.copytree(PACKAGE, stage)
            path = stage / 'animations/RUN.bin'; data = bytearray(path.read_bytes()); data[-4] ^= 1; path.write_bytes(data)
            with self.assertRaisesRegex(ValueError, 'Actual current95 physical file differs: animations/RUN.bin' if report.get('own_original_menus') else 'Current physical88 file changed: animations/RUN.bin' if report.get('own_source_head_UI') else 'Current physical taunt-managed bytes differ: animations/RUN.bin' if report.get('own_taunt') else 'Current physical matched air file differs: animations/RUN.bin' if report.get('own_air_motions') else 'Reviewed motion bytes'):
                guard(stage, report)

    def test_floor_support_rootcarry_and_regional_exposure_cannot_be_relaxed(self):
        report = self.current(); author, proof = report['motion_authoring'], report['motion_geometry']
        for field, invalid in (('minimum_body_floor_delta_native', -2.000001),
                               ('minimum_boot_floor_delta_native', -2.000001),
                               ('maximum_support_sole_error_native', 2.000001),
                               ('maximum_body_horizontal_carry_native', .250001)):
            with self.subTest(field=field):
                bad = copy.deepcopy(proof); bad[field] = invalid
                with self.assertRaises(ValueError): proof_guard(author, bad)
        bad = copy.deepcopy(proof)
        row = bad['hurtbox_coverage'][0]; row['new_source_outside_native'] = row['inherited_maximum_outside_native'] + .01
        with self.assertRaisesRegex(ValueError, 'inherited regional exposure'):
            proof_guard(author, bad)

    def test_incomplete_or_wrong_saved_source_proof_is_rejected(self):
        report = self.current(); author, proof = report['motion_authoring'], report['motion_geometry']
        bad = copy.deepcopy(proof); bad['source_sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'exact saved-source'): proof_guard(author, bad)
        bad = copy.deepcopy(proof); bad['quarter_samples'].pop()
        with self.assertRaisesRegex(ValueError, 'Complete source/native'): proof_guard(author, bad)
        bad = copy.deepcopy(proof); bad['native_fractional_dash_run_joins'].pop()
        with self.assertRaisesRegex(ValueError, 'fractional Dash hold'): proof_guard(author, bad)

    def test_real72file_mid_install_failure_restores64_and_removes_new_outputs(self):
        report = self.current()
        with tempfile.TemporaryDirectory() as temporary:
            stage = self.stage_copy(temporary, report)
            package = Path(temporary) / 'active'
            for name in report['motion_authoring']['baseline64_files']:
                path = package / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(b'old:' + name.encode('utf-8'))
            originals = {p.relative_to(package).as_posix(): p.read_bytes() for p in package.rglob('*') if p.is_file()}
            import scripts.subzero_pipeline as pipeline
            replace, count = pipeline.os.replace, 0
            def fail(source, target):
                nonlocal count
                count += 1
                if count == 24: raise OSError('injected real72 replacement failure')
                return replace(source, target)
            with patch.object(pipeline.os, 'replace', side_effect=fail):
                with self.assertRaisesRegex(OSError, 'real72 replacement'): install(stage, package)
            self.assertEqual({p.relative_to(package).as_posix(): p.read_bytes() for p in package.rglob('*') if p.is_file()}, originals)
            self.assertTrue(all(not (package / name).exists() for name in ADDED))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', type=Path)
    args, rest = parser.parse_known_args()
    if args.stage:
        PACKAGE = args.stage.resolve(); EXPLICIT_STAGE = True
        if not json.loads((PACKAGE / 'report.json').read_text(encoding='utf-8')).get('own_motions'):
            raise ValueError('Explicit first-stage validation must execute all six motion data cases')
    unittest.main(argv=[sys.argv[0], *rest])
