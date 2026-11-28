"""UNEXECUTED four physical/integrity controls; outside active test discovery.

Runs only after actual UI88 stage and all review/prototype pins exist. Current
canonical inputs stay unchanged; all mutations are owned temporary copies.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.subzero.head_ui_contract import outer_guard, prior87_subject, sha, read, json_bytes, PROOF_FILE
from scripts.subzero.export_head_ui import stage

CONFIG = None


class UIPhysicalControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package = CONFIG.stage.resolve()
        cls.view = outer_guard(cls.package)
        cls.names = set(cls.view['current_manifest']['files']) | {'export-manifest.json'}
        cls.original = {name: sha(cls.package / name) for name in cls.names}

    @contextmanager
    def copy_subject(self):
        allowed = (ROOT / 'artifacts/subzero').resolve()
        with tempfile.TemporaryDirectory(prefix='owned-head-UI-control-', dir=allowed) as temporary:
            root = Path(temporary).resolve()
            self.assertTrue(root.is_relative_to(allowed))
            copied = root / 'inputs'
            copied.mkdir()
            for name in self.names:
                path = copied / name
                path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(self.package / name, path)
            yield copied, root

    def rehash_current_ledger(self, package, name):
        manifest = read(package / 'export-manifest.json')
        manifest['files'][name] = dict(bytes=(package / name).stat().st_size, sha256=sha(package / name))
        if name == PROOF_FILE:
            manifest['head_UI_source_proof_sha256'] = sha(package / name)
        (package / 'export-manifest.json').write_bytes(json_bytes(manifest))

    def test_01_complete_physical88_and_typed_historical87_protection(self):
        view = outer_guard(self.package)
        menu = view.get('current95_already_validated') is True
        self.assertEqual(len(self.names), 95 if menu else 88)
        old = prior87_subject(self.package)
        self.assertEqual(old, view['historical87_manifest'])
        self.assertEqual((len(old['files']) + 1, len(old['animations'])), (87, 54))
        if menu:
            from scripts.subzero.menu_subject import historical88_view
            menu_history = historical88_view(self.package)
            expected_physical = menu_history['manifest']
            protected = set(expected_physical['files']) - {'subzero.blend', 'main.asm', 'animation_sources.json'}
            self.assertNotEqual(sha(self.package / 'subzero.blend'), old['source_blend_sha256'])
        else:
            expected_physical = old
            protected = set(old['files']) - {'portrait.png', 'stock_icon_0.png'}
        self.assertEqual(len(protected), 84)
        self.assertTrue(all(sha(self.package / name) == expected_physical['files'][name]['sha256'] for name in protected))
        self.assertNotEqual(sha(self.package / 'portrait.png'), old['files']['portrait.png']['sha256'])
        self.assertNotEqual(sha(self.package / 'stock_icon_0.png'), old['files']['stock_icon_0.png']['sha256'])

    def test_02_actual_PNG_pixels_rejected_even_with_self_consistent_current_rehash(self):
        for name in ('portrait.png', 'stock_icon_0.png'):
            with self.subTest(name=name), self.copy_subject() as (copied, unused):
                path = copied / name
                with Image.open(path) as image:
                    changed = image.convert('RGBA')
                pixels = list(changed.getdata())
                index = next(index for index, pixel in enumerate(pixels) if pixel[3] == 255)
                r, g, b, a = pixels[index]
                pixels[index] = (r ^ 8, g, b, a)
                changed.putdata(pixels)
                changed.save(path)
                self.rehash_current_ledger(copied, name)
                with self.assertRaises(ValueError):
                    outer_guard(copied)

    def test_03_protected_source_bytes_and_embedded_old_subject_reject_rehash_laundering(self):
        for name in ('main.bin', 'character.bin', 'subzero.blend', 'profile.json', 'main.asm', 'animations/TAUNT.bin'):
            with self.subTest(name=name), self.copy_subject() as (copied, unused):
                path = copied / name
                raw = bytearray(path.read_bytes())
                raw[0] ^= 1
                path.write_bytes(raw)
                self.rehash_current_ledger(copied, name)
                with self.assertRaises(ValueError):
                    outer_guard(copied)
        with self.copy_subject() as (copied, unused):
            path = copied / PROOF_FILE
            proof = read(path)
            proof['previous87_manifest_text'] += ' '
            path.write_bytes(json_bytes(proof))
            self.rehash_current_ledger(copied, PROOF_FILE)
            with self.assertRaises(ValueError):
                outer_guard(copied)

    def test_04_no_context_canonical_repeat_and_prelaunch_override_rejection(self):
        with self.copy_subject() as (copied, root):
            out = root / 'repeat'
            if self.view.get('current95_already_validated'):
                from scripts.subzero.menu_contract import preflight as menu_preflight
                self.assertEqual(menu_preflight(copied, SimpleNamespace())['current95_manifest']['source_blend_sha256'], sha(copied / 'subzero.blend'))
                # UI-only repeat cannot discard the later source/menu overlay.
                # Actual full95 canonical source reexport is a separate real
                # install/repeat gate; do not pretend an88 RAW repeat ran.
                with self.assertRaises(ValueError):
                    stage(SimpleNamespace(output_dir=out, evidence=None, ui_dir=None), copied)
                self.assertFalse(out.exists())
            else:
                receipt = stage(SimpleNamespace(output_dir=out, evidence=None, ui_dir=None), copied)
                self.assertTrue(receipt['canonical_only_repeat'])
                self.assertTrue(receipt['all88_RAW_exact_on_repeat'])
                self.assertTrue(all((out / name).read_bytes() == (copied / name).read_bytes() for name in self.names))
            for field in ('evidence', 'ui_dir', 'create', 'source_blend', 'author_taunt', 'author_motions'):
                blocked = root / ('blocked-' + field)
                values = dict(output_dir=blocked, evidence=None, ui_dir=None)
                values[field] = copied if field in ('evidence', 'ui_dir', 'source_blend') else True
                with self.subTest(field=field), self.assertRaises(ValueError):
                    stage(SimpleNamespace(**values), copied)
                self.assertFalse(blocked.exists(), 'No output/job launch before rejecting override')

    @classmethod
    def tearDownClass(cls):
        if any(sha(cls.package / name) != value for name, value in cls.original.items()):
            raise AssertionError('Read-only controls changed the actual original88 stage')


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease for data controls')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    global CONFIG
    CONFIG = parser.parse_args()
    if CONFIG.output.exists():
        raise FileExistsError('Preserve every real UI control receipt')
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(UIPhysicalControls))
    passed = result.wasSuccessful() and result.testsRun == 4 and not result.skipped
    report = dict(pass_all=passed, checks=result.testsRun, skips=len(result.skipped), failures=len(result.failures), errors=len(result.errors),
        helper_sha256=sha(__file__), source_stage=str(CONFIG.stage.resolve()), old_stage88_inputs_unchanged=passed,
        no_Blender_MIPS_or_build_replay=True)
    CONFIG.output.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.output.write_bytes(json_bytes(report))
    raise SystemExit(0 if passed else 1)


if __name__ == '__main__':
    main()
