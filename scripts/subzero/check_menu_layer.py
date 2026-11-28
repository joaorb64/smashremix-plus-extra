"""UNEXECUTED six physical95-menu controls; no source/native replay.

Outside active test discovery until the coordinator deliberately applies the
menu integration. Requires a real successful95 stage and all acceptance pins.
All corruptions occur in owned temporary copies, with self-consistent ledgers.
"""
import argparse
from contextlib import contextmanager
import hashlib
import importlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.subzero.menu_contract import (MENU, SOURCE, OLD_SOURCE, PROOF_FILE,
    LEGACY_OVERRIDES, outer_guard, prior88_subject, previous88_bytes,
    preflight, sha, read, json_bytes)
from scripts.subzero.menu_compact import encode_history, summary_hash
from scripts.subzero.menu_contract import previous88_manifest_bytes

CONFIG = None


class MenuPhysicalControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package = CONFIG.stage.resolve()
        cls.view = outer_guard(cls.package)
        cls.names = set(cls.view['current95_manifest']['files']) | {'export-manifest.json'}
        cls.original = {name: sha(cls.package / name) for name in cls.names}

    @contextmanager
    def copy_subject(self):
        allowed = (ROOT / 'artifacts/subzero').resolve()
        with tempfile.TemporaryDirectory(prefix='owned-menu95-control-', dir=allowed) as temporary:
            root = Path(temporary).resolve()
            self.assertTrue(root.is_relative_to(allowed))
            copied = root / 'inputs'
            copied.mkdir()
            for name in self.names:
                destination = copied / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(self.package / name, destination)
            yield copied, root

    def rehash_current(self, package, name):
        path = package / 'export-manifest.json'
        manifest = read(path)
        manifest['files'][name] = dict(bytes=(package / name).stat().st_size, sha256=sha(package / name))
        if name == PROOF_FILE:
            manifest['menu_source_proof_sha256'] = sha(package / name)
        path.write_bytes(json_bytes(manifest))

    def flip_byte(self, package, name):
        path = package / name
        raw = bytearray(path.read_bytes())
        raw[-1] ^= 1
        path.write_bytes(raw)
        self.rehash_current(package, name)

    def test_01_complete95_current_source_and_typed88_subject(self):
        view = outer_guard(self.package)
        previous = prior88_subject(self.package)
        self.assertEqual((len(self.names), len(previous['files']) + 1), (95, 88))
        self.assertEqual((len(view['current95_manifest']['animations']), len(previous['animations'])), (59, 54))
        self.assertEqual(sha(self.package / 'subzero.blend'), SOURCE)
        self.assertEqual(previous['source_blend_sha256'], OLD_SOURCE)
        self.assertFalse(view['historical87_author_input_is_current_physical'])
        protected = set(previous['files']) - {'subzero.blend', 'main.asm', 'animation_sources.json'}
        self.assertEqual(len(protected), 84)
        self.assertTrue(all(sha(self.package / name) == previous['files'][name]['sha256'] for name in protected))
        for name in ('main.asm', 'animation_sources.json'):
            self.assertNotEqual(previous88_bytes(self.package, name), (self.package / name).read_bytes())
        for name in ('subzero.blend', 'character.bin', 'portrait.png'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                previous88_bytes(self.package, name)

    def test_02_all_five_new_native_bytes_reject_self_consistent_current_rehash(self):
        for slot in MENU:
            name = 'animations/' + slot + '.bin'
            with self.subTest(slot=slot), self.copy_subject() as (copied, unused):
                self.flip_byte(copied, name)
                with self.assertRaises(ValueError):
                    outer_guard(copied)

    def test_03_actual_new_source_events_main_and_bindings_reject_rehash(self):
        for name in ('subzero.blend', 'menus_data.asm', 'main.asm', 'animation_sources.json'):
            with self.subTest(name=name), self.copy_subject() as (copied, unused):
                self.flip_byte(copied, name)
                with self.assertRaises((ValueError, json.JSONDecodeError)):
                    outer_guard(copied)

    def test_04_protected_old_native_model_profile_runtime_and_selected_UI_reject_rehash(self):
        for name in ('animations/TAUNT.bin', 'animations/RUN_TURN.bin', 'character.bin',
                'main.bin', 'profile.json', 'SubZeroSpecials.asm', 'falcon_runtime.asm',
                'portrait.png', 'stock_icon_0.png', 'head-ui-source.json'):
            with self.subTest(name=name), self.copy_subject() as (copied, unused):
                self.flip_byte(copied, name)
                with self.assertRaises(ValueError):
                    outer_guard(copied)

    def test_05_missing_output_and_embedded_subject_or_evidence_tamper_rejected(self):
        for name in ('animations/MENU_WAIT.bin', 'menus_data.asm', PROOF_FILE):
            with self.subTest(missing=name), self.copy_subject() as (copied, unused):
                (copied / name).unlink()
                with self.assertRaises((ValueError, FileNotFoundError)):
                    outer_guard(copied)
        for label in ('previous88', 'history_codec', 'history_rehashed', 'strict_audit', 'qualified88',
                'native_reference', 'owned_menu_native', 'source_timing', 'unknown_summary'):
            with self.subTest(tampered=label), self.copy_subject() as (copied, unused):
                proof = read(copied / PROOF_FILE)
                if label == 'previous88':
                    data = proof['previous88_manifest']['data']
                    proof['previous88_manifest']['data'] = ('A' if data[0] != 'A' else 'B') + data[1:]
                elif label == 'history_codec':
                    proof['previous88_manifest']['codec'] = 'unknown'
                elif label == 'history_rehashed':
                    raw = previous88_manifest_bytes(proof) + b' '
                    proof['previous88_manifest'] = encode_history(raw)
                else:
                    name = 'strict_audit' if label == 'unknown_summary' else label
                    record = proof['records'][name]
                    summary = record['summary']
                    if label == 'strict_audit':
                        summary['maxima']['foot_matrix'] += 1
                    elif label == 'qualified88':
                        summary['unique_checks'] += 1
                    elif label == 'native_reference':
                        summary['actual_menu_rows'][9]['file'] ^= 1
                    elif label == 'owned_menu_native':
                        summary['rows'][0]['clock_observations'] -= 1
                    elif label == 'source_timing':
                        summary['records'][0]['total_game_ticks'] -= 1
                    else:
                        summary['unknown_claim'] = True
                    # Rehash the local summary and current file ledger too.
                    # Immutable full/summary/proof pins still reject forgery.
                    record['summary_sha256'] = summary_hash(summary)
                (copied / PROOF_FILE).write_bytes(json_bytes(proof))
                self.rehash_current(copied, PROOF_FILE)
                with self.assertRaises(ValueError):
                    outer_guard(copied)

    def test_06_canonical_only_public_preflight_rejects_overrides_before_any_launch(self):
        view = preflight(self.package, SimpleNamespace())
        self.assertEqual(view['real_installed_source_sha256'], SOURCE)
        pipeline = importlib.import_module('scripts.subzero_pipeline')
        # The actual public dispatcher must be integrated, not a test-only
        # alternate path. Patch every launch/donor side effect to fail loudly.
        fields = (*LEGACY_OVERRIDES, 'source_candidate', 'menu_evidence')
        with patch.object(pipeline, 'PACKAGE', self.package), \
                patch.object(pipeline, 'read_donor', side_effect=AssertionError('donor extraction before rejection')) as donor, \
                patch.object(pipeline.subprocess, 'run', side_effect=AssertionError('job launch before rejection')) as launch:
            for field in fields:
                args = SimpleNamespace(**{field: True})
                with self.subTest(field=field), self.assertRaises(ValueError):
                    pipeline.menu_preflight(args)
            # Actual CLI --create and --source paths are covered as well.
            for argv in (['--create-if-missing'], ['--source-candidate', str(self.package / 'subzero.blend')],
                    ['--menu-evidence', str(self.package / PROOF_FILE)]):
                with self.subTest(argv=argv), patch.object(sys, 'argv', ['subzero_pipeline.py', *argv]), self.assertRaises(ValueError):
                    pipeline.main()
            donor.assert_not_called()
            launch.assert_not_called()

    @classmethod
    def tearDownClass(cls):
        if any(sha(cls.package / name) != expected for name, expected in cls.original.items()):
            raise AssertionError('Physical95 controls changed their original stage')


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator sole lease for source controls')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    global CONFIG
    CONFIG = parser.parse_args()
    if CONFIG.output.exists():
        raise FileExistsError('Preserve every actual menu control receipt')
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(MenuPhysicalControls))
    passed = result.wasSuccessful() and result.testsRun == 6 and not result.skipped
    report = dict(pass_all=passed, checks=result.testsRun, skips=len(result.skipped),
        failures=len(result.failures), errors=len(result.errors), helper_sha256=sha(__file__),
        actual_stage=str(CONFIG.stage.resolve()), no_Blender_MIPS_or_render_replay=True)
    CONFIG.output.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.output.write_bytes(json_bytes(report))
    raise SystemExit(0 if passed else 1)


if __name__ == '__main__':
    main()
