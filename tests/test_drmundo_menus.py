"""Prepared first261 integrity controls; explicit stage required, zero skips."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.drmundo import menu_contract as C
from scripts.drmundo.signature_data import artifact_digest

PACKAGE = ROOT / 'extra_characters/DrMundo'


class MundoMenuDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not json.loads((PACKAGE / 'source-manifest.json').read_text(encoding='utf-8')).get('own_menu_acting'):
            raise unittest.SkipTest('Original menus not installed')
        cls.records, cls.prior = C.outer_guard(PACKAGE)
        cls.manifest = json.loads((PACKAGE / 'source-manifest.json').read_text(encoding='utf-8'))

    def mutation(self, edit, message):
        with tempfile.TemporaryDirectory(prefix='mundo-menu-integrity-') as folder:
            package = Path(folder) / 'package'
            shutil.copytree(PACKAGE, package)
            edit(package)
            if self.manifest.get('own_original_arrival'):
                # Same physical corruptions remain rejected, now by the complete269 guard.
                message={
                    'protected qualified input prior250':'Complete actual269',
                    '(scene|resource/report)':'Complete actual269|Exact reviewed source61',
                    'Accepted menu subject changed':'Complete actual269',
                    'Original255 text differs':'Complete actual269',
                    'scene/main/menu event':'Complete actual269|Exact reviewed source61',
                    'Actual bindings/integration':'Exact actual entry bindings/integration required',
                    'resource/report':'Complete265 managed/60 native',
                }[message]
            with self.assertRaisesRegex(ValueError, message):
                C.outer_guard(package)

    @staticmethod
    def rehash(package, name):
        path = package / 'source-manifest.json'
        manifest = json.loads(path.read_text(encoding='utf-8'))
        manifest['generated_files'][name] = artifact_digest(name, (package / name).read_bytes())
        path.write_bytes(C.encode(manifest))

    def flip(self, package, name):
        path = package / name
        data = bytearray(path.read_bytes())
        data[-1] ^= 1
        path.write_bytes(data)
        self.rehash(package, name)

    def test_complete261_and_every250_protected_RAW_input(self):
        actual = C.inventory(PACKAGE)
        if self.manifest.get('own_original_arrival'):
            from scripts.drmundo import arrival_package_v1 as arrival
            records,prior,exported=arrival.outer_guard(PACKAGE,self.manifest)
            baseline=records['authoring']['baseline265_RAW']
            physical=arrival.inventory(PACKAGE)
            self.assertEqual((len(actual),len(physical),len(self.manifest['animations'])),(265,269,60))
            self.assertEqual(set(physical),set(baseline)|arrival.ADDED)
            for name,expected in baseline.items():
                if name not in arrival.OVERLAYS:self.assertEqual(physical[name],expected,name)
            self.assertEqual((len(prior['animations']),self.records['authoring']['source_actions']),(58,59))
            self.assertTrue(self.records['native_menu']['prototype_only'])
            self.assertFalse(self.records['full_movie_review']['RAW_lossless_claimed'])
            return
        baseline = self.records['authoring']['baseline255_RAW']
        self.assertEqual((len(actual), len(C.ADDED), len(C.OVERLAYS)), (261, 6, 5))
        self.assertEqual(set(actual), set(baseline) | C.ADDED)
        for name, expected in baseline.items():
            if name not in C.OVERLAYS:
                self.assertEqual(actual[name], expected, name)
        self.assertEqual(len(self.manifest['animations']), 58)
        self.assertEqual(self.records['authoring']['source_actions'], 59)
        self.assertTrue(self.records['native_menu']['prototype_only'])
        self.assertFalse(self.records['full_movie_review']['RAW_lossless_claimed'])

    def test_rehashed_old_model_profile_HUD_pixels_and_native_clip_fail(self):
        for name in ('character.bin', 'profile.json', 'hud.png', 'animations/TAUNT.bin', 'DrMundoRecovery.asm', 'config.yaml'):
            with self.subTest(name=name):
                self.mutation(lambda package, name=name: self.flip(package, name), 'protected qualified input prior250')

    def test_rehashed_actual_new_source_and_all_four_native_bodies_fail(self):
        for name in ('drmundo.blend', *(f'animations/{slot}.bin' for slot in C.MENU)):
            with self.subTest(name=name):
                self.mutation(lambda package, name=name: self.flip(package, name), '(scene|resource/report)')

    def test_rehashed_immutable_reviews_and_predecessor_texts_fail(self):
        for key in C.RECORD_SHA:
            with self.subTest(subject=key):
                def subject(package, key=key):
                    path = package / C.PROOF
                    proof = json.loads(path.read_text(encoding='utf-8'))
                    proof['subjects'][key] += '\n'
                    path.write_bytes(C.encode(proof))
                    self.rehash(package, C.PROOF)
                self.mutation(subject, 'Accepted menu subject changed')
        for name in ('main.asm', 'animation_sources.json', 'classic-integration.json'):
            with self.subTest(predecessor=name):
                def history(package, name=name):
                    path = package / C.PROOF
                    proof = json.loads(path.read_text(encoding='utf-8'))
                    proof['previous255_sources'][name] += '\n'
                    path.write_bytes(C.encode(proof))
                    self.rehash(package, C.PROOF)
                self.mutation(history, 'Original255 text differs')

    def test_six_row_ownership_alias_flags_quiet_events_and_markers_cannot_rebase(self):
        for name in ('main.asm', 'menus_data.asm'):
            with self.subTest(name=name):
                self.mutation(lambda package, name=name: self.flip(package, name), 'scene/main/menu event')
        def alias(package):
            path = package / 'animation_sources.json'
            record = json.loads(path.read_text(encoding='utf-8'))
            record['menu_presentation']['slots']['4'] = 'MENU_VICTORY_1'
            path.write_bytes(C.encode(record))
            self.rehash(package, path.name)
        self.mutation(alias, 'Actual bindings/integration')
        def markers(package):
            path = package / 'source-manifest.json'
            record = json.loads(path.read_text(encoding='utf-8'))
            record['animations']['MENU_SELECTED']['markers'][0][1] += 1
            path.write_bytes(C.encode(record))
        self.mutation(markers, 'resource/report')

    def test_current_physical_guard_precedes_narrow_history_and_no_ignored_fallback(self):
        with tempfile.TemporaryDirectory(prefix='mundo-menu-canonical-') as folder:
            package = Path(folder) / 'package'
            shutil.copytree(PACKAGE, package)
            read_bytes = Path.read_bytes
            def reject_ignored(path):
                if path.resolve().is_relative_to((ROOT / 'artifacts').resolve()):
                    raise AssertionError('Routine read ignored source/proof: ' + str(path))
                return read_bytes(path)
            with patch.object(Path, 'read_bytes', reject_ignored):
                self.assertEqual(C.qualified255_view(package)['manifest'], self.prior)
                for name in ('drmundo.blend', 'character.bin', 'animations/IDLE.bin'):
                    with self.assertRaisesRegex(ValueError, 'narrowly typed'):
                        C.previous_bytes(package, name)
                for name in ('menu_study', 'menu_native_proof', 'source_blend', 'runtime_reference'):
                    with self.assertRaisesRegex(ValueError, 'canonical-only'):
                        C.canonical_request(package, SimpleNamespace(**{name: Path('external')}))
            self.flip(package, 'character.bin')
            with self.assertRaisesRegex(ValueError, 'Complete actual269' if self.manifest.get('own_original_arrival') else 'protected qualified input prior250'):
                C.previous_bytes(package, 'main.asm')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--package', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args, rest = parser.parse_known_args()
    PACKAGE = args.package.resolve()
    if args.output.exists():
        raise FileExistsError('Preserve first six-control receipt')
    if not json.loads((PACKAGE / 'source-manifest.json').read_text(encoding='utf-8')).get('own_menu_acting'):
        raise ValueError('Actual261 stage required, no baseline skip')
    result = unittest.main(argv=[sys.argv[0], *rest], exit=False).result
    passed = result.wasSuccessful() and result.testsRun == 6 and not result.skipped
    args.output.write_bytes(C.encode(dict(pass_all=passed, checks=result.testsRun, failures=len(result.failures), errors=len(result.errors), skips=len(result.skipped), helper_sha256=C.sha(__file__), manifest_sha256=C.sha(PACKAGE / 'source-manifest.json'))))
    raise SystemExit(0 if passed else 1)
