"""Skellington export installation is complete, verified and rollback-safe."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.skellington_humanoid.bindings import ANIMATION_SLOTS, OUTPUTS, load_bindings
from scripts.skellington_pipeline import install_outputs


class BindingTests(unittest.TestCase):
    def test_only_complete_bindings_and_valid_timelines_are_accepted(self):
        bindings = {slot: dict(action='SKELLINGTON_' + slot, loop=loop) for slot, loop in ANIMATION_SLOTS.items()}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'bindings.json'
            path.write_text(json.dumps(bindings))
            self.assertEqual(load_bindings(path), bindings)
            malformed = []
            missing = deepcopy(bindings)
            del missing['NSP_AIR']
            malformed.append(missing)
            for slot, fields in [('IDLE', {'loop': False}), ('NSP_GROUND', {'start': 0, 'end': 10}),
                                 ('JUMP', {'duration_ticks': True}), ('RUN', {'start': 3})]:
                candidate = deepcopy(bindings)
                candidate[slot].update(fields)
                malformed.append(candidate)
            for candidate in malformed:
                path.write_text(json.dumps(candidate))
                with self.assertRaises(ValueError):
                    load_bindings(path)


class InstallationTests(unittest.TestCase):
    def fixture(self, directory):
        stage, package = Path(directory) / 'stage', Path(directory) / 'extra_characters/Skellington'
        files = {}
        for index, relative in enumerate(OUTPUTS):
            new = b'new:' + str(index).encode('ascii')
            path = stage / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(new)
            old = package / relative
            old.parent.mkdir(parents=True, exist_ok=True)
            old.write_bytes(b'old:' + str(index).encode('ascii'))
            files[relative] = dict(bytes=len(new), sha256=hashlib.sha256(new).hexdigest())
        (stage / 'report.json').write_text(json.dumps(dict(files=files)))
        return stage, package

    def test_incomplete_or_mismatched_stage_never_touches_installed_package(self):
        with tempfile.TemporaryDirectory() as directory:
            stage, package = self.fixture(directory)
            before = {name: (package / name).read_bytes() for name in OUTPUTS}
            (stage / OUTPUTS[-1]).write_bytes(b'wrong move data')
            with self.assertRaisesRegex(ValueError, 'report does not match'):
                install_outputs(stage, package)
            self.assertEqual({name: (package / name).read_bytes() for name in OUTPUTS}, before)

    def test_mid_install_failure_restores_every_original(self):
        with tempfile.TemporaryDirectory() as directory:
            stage, package = self.fixture(directory)
            before = {name: (package / name).read_bytes() for name in OUTPUTS}
            from scripts import skellington_pipeline
            replace = skellington_pipeline.os.replace
            replacements = []
            def fail_once(source, destination):
                if 'new' in Path(source).parts:
                    replacements.append(source)
                    if len(replacements) == 3:
                        raise OSError('simulated disk error')
                return replace(source, destination)
            with patch.object(skellington_pipeline.os, 'replace', side_effect=fail_once):
                with self.assertRaisesRegex(OSError, 'simulated disk error'):
                    install_outputs(stage, package)
            self.assertEqual({name: (package / name).read_bytes() for name in OUTPUTS}, before)
            self.assertFalse(list(package.parent.glob('.Skellington-install-*')))

    def test_success_installs_entire_verified_set(self):
        with tempfile.TemporaryDirectory() as directory:
            stage, package = self.fixture(directory)
            hashes = install_outputs(stage, package)
            self.assertEqual(set(hashes), set(OUTPUTS))
            for relative in OUTPUTS:
                self.assertEqual((package / relative).read_bytes(), (stage / relative).read_bytes())


if __name__ == '__main__':
    unittest.main()
