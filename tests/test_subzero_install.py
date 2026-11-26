"""A failed/tampered export cannot replace part of the active matched package."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.subzero_pipeline import OUTPUTS,install,outputs,PACKAGE,digest
from scripts.subzero.special_data import SPECIALS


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

    def test_expanded_set_failure_restores_old_files_and_removes_new_clips(self):
        with tempfile.TemporaryDirectory()as temporary:
            stage,package=self.fixture(Path(temporary));names=outputs(dict(own_specials=True));records={}
            for name in names:
                path=stage/name;path.parent.mkdir(parents=True,exist_ok=True)
                if name=='character.bin'or name in ('animations/IDLE.bin','animations/ICE_SHOT_GROUND.bin','animations/ICE_SHOT_AIR.bin'):path.write_bytes((PACKAGE/name).read_bytes())
                elif not path.exists():path.write_bytes(b'new:'+name.encode())
                records[name]=dict(bytes=path.stat().st_size,sha256=digest(path))
            old={s:digest(stage/'animations'/(s+'.bin'))for s in ('IDLE','ICE_SHOT_GROUND','ICE_SHOT_AIR')}
            report=dict(own_specials=True,files=records,profile_sha256=digest(PACKAGE/'profile.json'),source_blend_sha256=digest(stage/'subzero.blend'),
                special_authoring=dict(original_native_bytes=old),special_geometry=dict(maximum_contact_outside_native=-1,maximum_sole_height_delta_native=1,minimum_body_floor_delta_native=-1,source_pose_intent_verified=True))
            (stage/'report.json').write_text(json.dumps(report));before={p.relative_to(package).as_posix():p.read_bytes()for p in package.rglob('*')if p.is_file()}
            import scripts.subzero_pipeline as pipeline
            replace=pipeline.os.replace;count=0
            def fail_before_manifest(source,target):
                nonlocal count
                count+=1
                if count==len(names):raise OSError('injected final-manifest replacement failure')
                return replace(source,target)
            with patch.object(pipeline.os,'replace',side_effect=fail_before_manifest):
                with self.assertRaisesRegex(OSError,'final-manifest'):install(stage,package)
            self.assertEqual({p.relative_to(package).as_posix():p.read_bytes()for p in package.rglob('*')if p.is_file()},before)
            self.assertFalse(any((package/'animations'/(s+'.bin')).exists()for s in SPECIALS))


if __name__=='__main__':unittest.main()
