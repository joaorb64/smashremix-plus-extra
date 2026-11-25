"""A failed/tampered export cannot replace part of the active matched package."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.subzero_pipeline import OUTPUTS,install


class SubZeroInstallTests(unittest.TestCase):
    def fixture(self,root):
        stage,package=root/'stage',root/'package'
        records={}
        for name in OUTPUTS:
            for base,content in ((stage,b'new:'+name.encode()),(package,b'old:'+name.encode())):
                path=base/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(content)
            data=(stage/name).read_bytes()
            records[name]=dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
        (stage/'report.json').write_text(json.dumps(dict(files=records)))
        return stage,package

    def test_tampered_stage_changes_no_active_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            stage,package=self.fixture(Path(temporary))
            expected={name:(package/name).read_bytes() for name in OUTPUTS}
            (stage/'character.bin').write_bytes(b'tampered')
            with self.assertRaises(ValueError):install(stage,package)
            self.assertEqual({name:(package/name).read_bytes() for name in OUTPUTS},expected)

    def test_mid_install_failure_restores_the_whole_prior_set(self):
        with tempfile.TemporaryDirectory() as temporary:
            stage,package=self.fixture(Path(temporary))
            expected={name:(package/name).read_bytes() for name in OUTPUTS}
            import scripts.subzero_pipeline as pipeline
            replace=pipeline.os.replace
            count=0
            def fail_second(source,target):
                nonlocal count
                count+=1
                if count==2:raise OSError('injected file replacement failure')
                return replace(source,target)
            with patch.object(pipeline.os,'replace',side_effect=fail_second):
                with self.assertRaises(OSError):install(stage,package)
            self.assertEqual({name:(package/name).read_bytes() for name in OUTPUTS},expected)


if __name__=='__main__':unittest.main()
