"""Source-profile rejection and rollback preservation; no ROM or heavy work."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.bomberman import export_v12 as E
from scripts.bomberman.physics_contract_v1 import PROFILE,strict_json,check_source


def sha(raw):return hashlib.sha256(raw).hexdigest()


class PhysicsSourceSafety(unittest.TestCase):
    def test_nonfinite_and_duplicate_source_keys_refuse(self):
        for raw in(b'{"value":NaN}',b'{"value":Infinity}',b'{"value":72,"value":1}'):
            with self.subTest(raw=raw),self.assertRaises(ValueError):strict_json(raw)

    def test_unmarked_named_override_refuses(self):
        with tempfile.TemporaryDirectory()as temp:
            p=Path(temp);(p/'config.yaml').write_text('attributes: {push_range_width: 72.0}\n')
            with self.assertRaisesRegex(ValueError,'explicit profile'):check_source(p,dict(files={}))

    def fixture(self,temp):
        root=Path(temp);source=root/'source';stage=root/'stage';out=root/'run'
        source.mkdir();stage.mkdir();out.mkdir()
        old={'config.yaml':b'old-config','model.bin':b'protected-model','README.md':b'protected-note'}
        for n,b in old.items():(source/n).write_bytes(b)
        old_manifest=dict(files={n:sha(old[n])for n in('config.yaml','model.bin')})
        (source/'source-manifest.json').write_text(json.dumps(old_manifest))
        (stage/'physics_source').mkdir();(stage/'model.bin').write_bytes(old['model.bin']);(stage/'config.yaml').write_bytes(b'new-config');(stage/PROFILE).write_bytes(b'checked-profile')
        new=dict(files={n:sha((stage/n).read_bytes())for n in('config.yaml','model.bin',PROFILE)})
        (stage/'source-manifest.json').write_text(json.dumps(new))
        before={p.relative_to(source).as_posix():p.read_bytes()for p in source.rglob('*')if p.is_file()}
        return source,stage,out,before

    def test_install_preserves_every_other_physical_file(self):
        with tempfile.TemporaryDirectory()as temp:
            source,stage,out,before=self.fixture(temp);E.install(stage,source,out)
            self.assertEqual((source/'model.bin').read_bytes(),before['model.bin'])
            self.assertEqual((source/'README.md').read_bytes(),before['README.md'])
            self.assertEqual((source/'source-manifest.json').read_bytes(),(stage/'source-manifest.json').read_bytes())
            self.assertEqual((out/'previous-package/source-manifest.json').read_bytes(),before['source-manifest.json'])

    def test_failed_manifest_publication_rolls_back_data(self):
        with tempfile.TemporaryDirectory()as temp:
            source,stage,out,before=self.fixture(temp);replace=E.os.replace
            def fail_manifest(a,b):
                if Path(b)==source/'source-manifest.json':raise OSError('injected publication failure')
                return replace(a,b)
            with patch.object(E.os,'replace',side_effect=fail_manifest),self.assertRaises(OSError):E.install(stage,source,out)
            after={p.relative_to(source).as_posix():p.read_bytes()for p in source.rglob('*')if p.is_file()}
            self.assertEqual(after,before)
            self.assertFalse((source/'physics_source').exists())
            self.assertEqual(json.loads((out/'rollback.json').read_bytes())['conflicts'],[])

    def test_concurrent_user_model_edit_survives_rollback(self):
        with tempfile.TemporaryDirectory()as temp:
            source,stage,out,before=self.fixture(temp);replace=E.os.replace
            def conflict(a,b):
                if Path(b)==source/'source-manifest.json':
                    (source/'model.bin').write_bytes(b'user-edit');raise OSError('injected publication failure')
                return replace(a,b)
            with patch.object(E.os,'replace',side_effect=conflict),self.assertRaisesRegex(RuntimeError,'model.bin'):E.install(stage,source,out)
            self.assertEqual((source/'model.bin').read_bytes(),b'user-edit')
            self.assertEqual((source/'README.md').read_bytes(),before['README.md'])
            self.assertEqual((source/'source-manifest.json').read_bytes(),before['source-manifest.json'])


if __name__=='__main__':unittest.main()
