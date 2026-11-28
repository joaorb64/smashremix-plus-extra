"""Physical87-file taunt preservation and self-consistent corruption controls."""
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
from scripts.subzero.taunt_stage import (outer_guard, prior_subject, previous_bytes,
    ADDED, OVERLAYS, PROOF_FILE, SOURCE, NATIVE, BASELINE_MANIFEST)
import scripts.subzero_pipeline as pipeline

PACKAGE = ROOT / 'extra_characters/SubZero'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8', newline='\n')


class SubZeroTauntDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not read(PACKAGE / 'export-manifest.json').get('own_taunt'):
            raise unittest.SkipTest('Requires the complete reviewed87-file taunt stage')

    def clone(self, folder):
        target = Path(folder) / 'package'
        for name in set(read(PACKAGE / 'export-manifest.json')['files']) | {'export-manifest.json'}:
            path = target / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(PACKAGE / name, path)
        return target

    def rehash(self, package, name):
        manifest = read(package / 'export-manifest.json')
        path = package / name
        manifest['files'][name] = dict(bytes=path.stat().st_size, sha256=sha(path))
        if name == PROOF_FILE:
            manifest['taunt_source_proof_sha256'] = sha(path)
        write(package / 'export-manifest.json', manifest)

    def test_complete87_source54_and_validated_prior84_subject_are_independently_exact(self):
        proof, previous = outer_guard(PACKAGE)
        current = read(PACKAGE / 'export-manifest.json')
        self.assertEqual((len(current['files']) + 1, len(current['animations'])), (95, 59) if current.get('own_original_menus') else (88, 54) if current.get('own_source_head_UI') else (87, 54))
        self.assertEqual((len(previous['files']) + 1, len(previous['animations'])), (84, 53))
        if current.get('own_original_menus'):
            from scripts.subzero.menu_subject import historical87_view, require_actual_current_source
            view = historical87_view(PACKAGE)
            self.assertTrue(require_actual_current_source(view, PACKAGE))
            self.assertEqual(view['manifest']['source_blend_sha256'], SOURCE)
        else:
            self.assertEqual(sha(PACKAGE / 'subzero.blend'), SOURCE)
        self.assertEqual(sha(PACKAGE / 'animations/TAUNT.bin'), NATIVE)
        self.assertEqual(len(ADDED), 3)
        protected = set(current['taunt_authoring']['baseline84_files']) - OVERLAYS
        self.assertEqual(len(protected), 80)
        for name in protected:
            if current.get('own_source_head_UI') and name in ('portrait.png', 'stock_icon_0.png'):
                from scripts.subzero.head_ui_subject import historical87_view, historical_UI_record
                # These old image identities are historical metadata. The
                # actual selected PNGs already passed the complete88 guard.
                view = historical87_view(PACKAGE)
                self.assertEqual(historical_UI_record(view, name)['sha256'], current['taunt_authoring']['baseline84_files'][name])
            else:
                self.assertEqual(sha(PACKAGE / name), current['taunt_authoring']['baseline84_files'][name])
        historical = prior_subject(PACKAGE)
        self.assertEqual((len(historical['files']), len(historical['animations'])), (84, 53))
        self.assertEqual(historical['files']['export-manifest.json']['sha256'], BASELINE_MANIFEST)
        for name in ('main.asm', 'animation_sources.json'):
            self.assertEqual(hashlib.sha256(previous_bytes(PACKAGE, name)).hexdigest(), current['taunt_authoring']['baseline84_files'][name])
        with self.assertRaisesRegex(ValueError, 'arbitrary physical-byte override'):
            previous_bytes(PACKAGE, 'character.bin')
        # Canonical packages have no report.json; exercise stage validation in
        # an isolated managed copy without changing any canonical ledger.
        with tempfile.TemporaryDirectory() as folder:
            stage = self.clone(folder)
            report = copy.deepcopy(current)
            report['files']['export-manifest.json'] = dict(bytes=(stage / 'export-manifest.json').stat().st_size, sha256=sha(stage / 'export-manifest.json'))
            write(stage / 'report.json', report)
            with patch.object(pipeline, 'PACKAGE', PACKAGE):
                self.assertEqual(len(pipeline.validate(stage)['files']), 95 if current.get('own_original_menus') else 88 if current.get('own_source_head_UI') else 87)

    def test_rehashed_current_native_ASM_main_source_and_protected_bytes_cannot_launder_identity(self):
        names = ('animations/TAUNT.bin', 'taunt_data.asm', 'main.asm', 'subzero.blend',
            'animations/ICE_SHOT_GROUND.bin', 'character.bin', 'profile.json', 'SubZeroIce.asm')
        for name in names:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as folder:
                stage = self.clone(folder)
                data = bytearray((stage / name).read_bytes())
                data[-1] ^= 1
                (stage / name).write_bytes(data)
                self.rehash(stage, name)
                with self.assertRaises(ValueError):
                    outer_guard(stage)
                # Even an historical subject request must validate current
                # physical inputs first; it cannot hide this corruption.
                with self.assertRaises(ValueError):
                    prior_subject(stage)
                with self.assertRaises(ValueError):
                    previous_bytes(stage, 'main.asm')

    def test_rehashed_embedded_subject_audit_and_unrelated_binding_changes_are_rejected(self):
        for mutation in ('old_subject', 'strict_audit', 'binding'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as folder:
                stage = self.clone(folder)
                if mutation == 'binding':
                    name = 'animation_sources.json'
                    bindings = read(stage / name)
                    bindings['ICE_SHOT_GROUND']['action'] = 'UNREVIEWED_REPLACEMENT'
                    write(stage / name, bindings)
                else:
                    name = PROOF_FILE
                    proof = read(stage / name)
                    if mutation == 'old_subject':
                        old = json.loads(proof['previous84_manifest_text'])
                        old['profile_sha256'] = '0' * 64
                        proof['previous84_manifest_text'] = json.dumps(old)
                    else:
                        row = proof['records']['audit']
                        audit = json.loads(row['text'])
                        audit['maxima']['evaluated'] = 999.
                        row['text'] = json.dumps(audit)
                        row['sha256'] = hashlib.sha256(row['text'].encode('utf-8')).hexdigest()
                    write(stage / name, proof)
                self.rehash(stage, name)
                with self.assertRaises(ValueError):
                    outer_guard(stage)

    def test_missing_current_or_old_resource_is_never_hidden_by_embedded_proof(self):
        for name in ('animations/TAUNT.bin', 'taunt_data.asm', 'animations/ICE_SHOT_GROUND.bin', 'ice_shot.bin'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as folder:
                stage = self.clone(folder)
                (stage / name).unlink()
                manifest = read(stage / 'export-manifest.json')
                manifest['files'].pop(name)
                write(stage / 'export-manifest.json', manifest)
                with self.assertRaises(ValueError):
                    outer_guard(stage)

    def test_public_installed_cli_rejects_external_authoring_overrides_before_launch(self):
        flags = (['--source-candidate', str(PACKAGE / 'subzero.blend')],
            ['--taunt-evidence', str(PACKAGE / PROOF_FILE)],
            ['--air-evidence', str(PACKAGE / 'air-source.json')],
            ['--motion-audit', str(PACKAGE / PROOF_FILE)],
            ['--grab-runtime', str(PACKAGE / 'SubZeroGrabs.asm')],
            ['--author-ice-shot'], ['--replace-ice-shot'], ['--create-if-missing'])
        for options in flags:
            with self.subTest(options=options), patch.object(pipeline, 'PACKAGE', PACKAGE), patch.dict(pipeline.os.environ, {'BLITZ_HEAVY_LOCK_HELD': '1'}), patch.object(sys, 'argv', ['subzero_pipeline.py', '--stage-only', *options]), patch.object(pipeline, 'read_donor', side_effect=AssertionError('Donor extraction must not begin')) as donor, patch.object(pipeline.subprocess, 'run', side_effect=AssertionError('Blender must not launch')) as launch:
                with self.assertRaisesRegex(ValueError, 'canonical-only|Procedural body creation is retired'):
                    pipeline.main()
                donor.assert_not_called()
                launch.assert_not_called()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    global PACKAGE
    PACKAGE = args.package.resolve()
    if args.output.exists():
        raise FileExistsError('Preserve previous focused taunt controls')
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(SubZeroTauntDataTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    receipt = dict(pass_all=result.wasSuccessful() and result.testsRun == 5 and not result.skipped,
        tests_run=result.testsRun, skipped=len(result.skipped), failures=len(result.failures),
        errors=len(result.errors), package=str(PACKAGE), fixture_sha256=sha(__file__))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write(args.output, receipt)
    raise SystemExit(0 if receipt['pass_all'] else 1)


if __name__ == '__main__':
    main()
