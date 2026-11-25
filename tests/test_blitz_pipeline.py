"""The native package must never be partially installed or accept stale data."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.blitz_pipeline import install_outputs


class BlitzInstallationTests(unittest.TestCase):
    outputs = ('main.bin','character.bin','animations/IDLE.bin','moves_data.asm')

    def fixture(self, root):
        stage, package = root/'stage', root/'Blitz'
        records = {}
        for name in self.outputs:
            incoming, prior = b'new:'+name.encode(), b'old:'+name.encode()
            for base,data in ((stage,incoming),(package,prior)):
                p=base/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
            records[name]={'bytes':len(incoming),'sha256':hashlib.sha256(incoming).hexdigest()}
        (stage/'report.json').write_text(json.dumps({'files':records}))
        return stage,package

    def contents(self, package):
        return {name:(package/name).read_bytes() for name in self.outputs}

    def test_tampered_or_missing_stage_preserves_installed_pair(self):
        with tempfile.TemporaryDirectory() as directory:
            stage,package=self.fixture(Path(directory));before=self.contents(package)
            (stage/'character.bin').write_bytes(b'corrupt candidate')
            with self.assertRaises(ValueError):install_outputs(stage,package,self.outputs)
            self.assertEqual(self.contents(package),before)
            (stage/'character.bin').unlink()
            with self.assertRaises(ValueError):install_outputs(stage,package,self.outputs)
            self.assertEqual(self.contents(package),before)

    def test_mid_install_failure_restores_every_original_resource(self):
        with tempfile.TemporaryDirectory() as directory:
            stage,package=self.fixture(Path(directory));before=self.contents(package)
            import scripts.blitz_pipeline as pipeline
            original=pipeline.os.replace
            failed=False
            def replace(source,destination):
                nonlocal failed
                if Path(destination)==package/'character.bin' and not failed:
                    failed=True
                    raise OSError('simulated disk failure during installation')
                return original(source,destination)
            with patch.object(pipeline.os,'replace',side_effect=replace):
                with self.assertRaises(OSError):install_outputs(stage,package,self.outputs)
            self.assertTrue(failed)
            self.assertEqual(self.contents(package),before)

    def test_success_installs_the_whole_verified_set(self):
        with tempfile.TemporaryDirectory() as directory:
            stage,package=self.fixture(Path(directory))
            hashes=install_outputs(stage,package,self.outputs)
            self.assertEqual(set(hashes),set(self.outputs))
            for name in self.outputs:
                self.assertEqual((package/name).read_bytes(),(stage/name).read_bytes())


if __name__=='__main__':unittest.main()
