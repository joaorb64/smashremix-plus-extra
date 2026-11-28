"""Real84-file preservation and self-consistent physical corruption controls."""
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
from scripts.subzero.air_stage import outer_guard, prior_subject, ADDED, CHANGED
import scripts.subzero_pipeline as pipeline

PACKAGE = ROOT / 'extra_characters/SubZero'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


class SubZeroAirDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not read(PACKAGE / 'export-manifest.json').get('own_air_motions'):
            raise unittest.SkipTest('Requires the complete reviewed84-file air stage')

    def clone(self, folder):
        stage = Path(folder) / 'package'
        manifest = read(PACKAGE / 'export-manifest.json')
        for name in set(manifest['files']) | {'export-manifest.json'}:
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(PACKAGE / name, target)
        return stage

    def rehash(self, stage, name, proof=False):
        manifest = read(stage / 'export-manifest.json')
        path = stage / name
        manifest['files'][name] = dict(bytes=path.stat().st_size, sha256=sha(path))
        if proof:
            manifest['air_source_proof_sha256'] = sha(path)
        (stage / 'export-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8', newline='\n')

    def test_complete84_current_source53_and_explicit_prior72_are_independently_valid(self):
        proof, previous = outer_guard(PACKAGE)
        actual_current = read(PACKAGE / 'export-manifest.json')
        current = actual_current
        if actual_current.get('own_taunt'):
            from scripts.subzero.taunt_stage import prior_subject as prior84_subject
            current = prior84_subject(PACKAGE)
            current['files'].pop('export-manifest.json')
        self.assertEqual((len(current['files']) + 1, len(current['animations'])), (84, 53))
        self.assertEqual((len(previous['files']) + 1, len(previous['animations'])), (72, 43))
        historical = prior_subject(PACKAGE)
        self.assertEqual((len(historical['files']), len(historical['animations'])), (72, 43))
        self.assertEqual(len(set(proof['records'])), 14)
        self.assertEqual(len(ADDED), 12)
        self.assertEqual(len(set(proof['records']) & {'native_body', 'native_world'}), 2)
        self.assertEqual(len(set(current['air_authoring']['baseline72_files']) - CHANGED), 68)
        # Canonical packages intentionally have no report.json. Reconstruct a
        # report in a temporary managed stage, then exercise the public validator.
        with tempfile.TemporaryDirectory() as folder:
            stage = self.clone(folder)
            report = copy.deepcopy(actual_current)
            report['files']['export-manifest.json'] = dict(bytes=(stage / 'export-manifest.json').stat().st_size, sha256=sha(stage / 'export-manifest.json'))
            (stage / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
            self.assertEqual(len(pipeline.validate(stage)['files']), 95 if actual_current.get('own_original_menus') else 88 if actual_current.get('own_source_head_UI') else 87 if actual_current.get('own_taunt') else 84)

    def test_rehashed_ordinary_and_hidden_native_payload_changes_are_rejected(self):
        for slot in ('JUMP_F', 'AIR_JUMP_B'):
            with self.subTest(slot=slot), tempfile.TemporaryDirectory() as folder:
                stage = self.clone(folder)
                name = 'animations/' + slot + '.bin'
                data = bytearray((stage / name).read_bytes())
                # Mixed root script begins after the26 native pointer words.
                offset = 104 if slot == 'AIR_JUMP_B' else len(data) - 4
                data[offset] ^= 1
                (stage / name).write_bytes(data)
                self.rehash(stage, name)
                with self.assertRaisesRegex(ValueError, 'Protected84 actual UI88/source/kit file changed' if read(PACKAGE / 'export-manifest.json').get('own_original_menus') else 'Protected84 physical predecessor file changed' if read(PACKAGE / 'export-manifest.json').get('own_source_head_UI') else 'protected prior80 RAW' if read(PACKAGE / 'export-manifest.json').get('own_taunt') else 'current reviewed air channels'):
                    outer_guard(stage)

    def test_rehashed_parameter_main_and_old_runtime_bytes_are_rejected(self):
        for name in ('air_data.asm', 'main.asm', 'SubZeroIce.asm'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as folder:
                stage = self.clone(folder)
                (stage / name).write_bytes((stage / name).read_bytes() + b'\n// unauthorized physical change\n')
                self.rehash(stage, name)
                with self.assertRaises(ValueError):
                    outer_guard(stage)

    def test_rehashed_scene_and_embedded_old_or_geometry_proof_cannot_launder_identity(self):
        for mutation in ('scene', 'old_subject', 'geometry'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as folder:
                stage = self.clone(folder)
                if mutation == 'scene':
                    name = 'subzero.blend'
                    (stage / name).write_bytes((stage / name).read_bytes() + b'\0')
                    self.rehash(stage, name)
                else:
                    proof = read(stage / 'air-source.json')
                    if mutation == 'old_subject':
                        previous = json.loads(proof['previous72_manifest_text'])
                        previous['profile_sha256'] = '0' * 64
                        proof['previous72_manifest_text'] = json.dumps(previous)
                    else:
                        record = proof['records']['audit']
                        audit = json.loads(record['text'])
                        audit['maximum_actual_evaluated_source_to_native_vertex_default_native'] = 999.
                        record['text'] = json.dumps(audit)
                        record['sha256'] = hashlib.sha256(record['text'].encode('utf-8')).hexdigest()
                    (stage / 'air-source.json').write_text(json.dumps(proof, indent=2) + '\n', encoding='utf-8')
                    self.rehash(stage, 'air-source.json', proof=True)
                with self.assertRaises(ValueError):
                    outer_guard(stage)

    def test_missing_owned_air_or_old_ice_resource_is_never_hidden_by_proof(self):
        for name in ('animations/AIR_JUMP_B.bin', 'animations/ICE_SHOT_GROUND.bin', 'ice_shot.bin'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as folder:
                stage = self.clone(folder)
                (stage / name).unlink()
                manifest = read(stage / 'export-manifest.json')
                manifest['files'].pop(name)
                (stage / 'export-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'Complete current95 physical inventory' if read(PACKAGE / 'export-manifest.json').get('own_original_menus') else 'Complete88 physical inventory' if read(PACKAGE / 'export-manifest.json').get('own_source_head_UI') else 'actual87/new source/taunt ledger' if read(PACKAGE / 'export-manifest.json').get('own_taunt') else 'exact84-file air ledger'):
                    outer_guard(stage)

    def test_public_installed_cli_rejects_all_authoring_overrides_before_any_launch(self):
        options = (
            ['--source-candidate', str(PACKAGE / 'subzero.blend')],
            ['--air-evidence', str(PACKAGE / 'air-source.json')],
            ['--motion-audit', str(PACKAGE / 'air-source.json')],
            ['--grab-runtime', str(PACKAGE / 'SubZeroGrabs.asm')],
            ['--author-ice-shot'], ['--replace-ice-shot'], ['--create-if-missing'])
        for flags in options:
            with self.subTest(flags=flags), patch.object(pipeline, 'PACKAGE', PACKAGE), patch.dict(pipeline.os.environ, {'BLITZ_HEAVY_LOCK_HELD': '1'}), patch.object(sys, 'argv', ['subzero_pipeline.py', '--stage-only', *flags]), patch.object(pipeline, 'read_donor', side_effect=AssertionError('Donor extraction must not begin')) as donor, patch.object(pipeline.subprocess, 'run', side_effect=AssertionError('Blender must not launch')) as launch:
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
        raise FileExistsError('Preserve previous focused controls')
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(SubZeroAirDataTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    receipt = dict(pass_all=result.wasSuccessful() and result.testsRun == 6 and not result.skipped,
                   tests_run=result.testsRun, skipped=len(result.skipped),
                   failures=len(result.failures), errors=len(result.errors),
                   package=str(PACKAGE), fixture_sha256=sha(__file__))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    raise SystemExit(0 if receipt['pass_all'] else 1)


if __name__ == '__main__':
    main()
