"""The evidenced spear-reference exception cannot relax other preserved data."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from scripts.scorpion.spear_lifecycle_update import update_reference,validate_ledger,SPEAR
from scripts.scorpion.source_contract import content_sha
from scripts.scorpion.source_contract import PACKAGE
from scripts.scorpion.verify_specials import verify


class ScorpionSpearReferenceTests(unittest.TestCase):
    def fixture(self,root):
        package=root/'package';capture=root/'capture';package.mkdir();(capture/'inputs').mkdir(parents=True)
        (capture/'inputs'/SPEAR).write_text('// Original captured spear\n');(package/SPEAR).write_text('// Bounded lifecycle correction\n')
        before=content_sha(capture/'inputs'/SPEAR)
        source=dict(preserved_package_content_sha256={SPEAR:before,'projectile_data.asm':'unchanged-source-geometry'})
        proof=dict(tests_run=8,failures=12,errors=0,skipped=0,successful=False,rom_sha256='a'*64,fixture_sha256='b'*64)
        (capture/'build.json').write_text(json.dumps(dict(rom_sha256='a'*64)))
        evidence=capture/'spear-old-rom-summary.json';evidence.write_text(json.dumps(proof))
        return package,source,evidence

    def test_only_named_reference_changes_and_portable_history_is_strict(self):
        with tempfile.TemporaryDirectory() as temporary:
            package,source,evidence=self.fixture(Path(temporary));before=copy.deepcopy(source)
            updated=update_reference(source,package,[SPEAR],evidence);self.assertEqual(source,before)
            self.assertEqual(updated['preserved_package_content_sha256'],dict(before['preserved_package_content_sha256'],**{SPEAR:content_sha(package/SPEAR)}))
            entry=updated['runtime_update_ledger'][0];self.assertEqual(entry['counterexamples']['summary_sha256'],hashlib.sha256(evidence.read_bytes()).hexdigest())
            manifest=dict(runtime_update_ledger=copy.deepcopy(updated['runtime_update_ledger']));validate_ledger(updated,manifest)
            manifest['runtime_update_ledger'][0]['current_content_sha256']='c'*64
            with self.assertRaises(ValueError):validate_ledger(updated,manifest)

    def test_no_evidence_fixture_error_or_wrong_prior_source_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            package,source,evidence=self.fixture(Path(temporary))
            with self.assertRaises(ValueError):update_reference(source,package,[SPEAR])
            proof=json.loads(evidence.read_text());proof['errors']=1;evidence.write_text(json.dumps(proof))
            with self.assertRaises(ValueError):update_reference(source,package,[SPEAR],evidence)
            proof['errors']=0;evidence.write_text(json.dumps(proof));(evidence.parent/'inputs'/SPEAR).write_text('// Different prior runtime\n')
            with self.assertRaises(ValueError):update_reference(source,package,[SPEAR],evidence)

    def test_other_runtime_refresh_cannot_change_the_original_reference(self):
        with tempfile.TemporaryDirectory() as temporary:
            package,source,evidence=self.fixture(Path(temporary));updated=update_reference(source,package,['ScorpionSpecial.asm'],evidence)
            self.assertEqual(updated,source);self.assertNotIn('runtime_update_ledger',updated)

    def test_explicit_spear_exception_still_rejects_actual_unrelated_inputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            package=Path(temporary)/'package';shutil.copytree(PACKAGE,package)
            manifest=verify(package) # positive complete canonical identity, no exception
            updates=()if manifest.get('own_native_dash')else (SPEAR,)
            if manifest.get('own_native_dash'):
                with self.assertRaisesRegex(ValueError,'does not rebase protected old runtimes'):verify(package,allow_runtime_updates=(SPEAR,))
            else:verify(package,allow_runtime_updates=updates)
            for name in ('ScorpionSpecial.asm','animations/NSP_GROUND.bin','profile.json','sounds/get_over_here.wav'):
                with self.subTest(file=name):
                    path=package/name;original=path.read_bytes();path.write_bytes(original+b'corruption')
                    try:
                        with self.assertRaises(ValueError):verify(package,allow_runtime_updates=updates)
                    finally:path.write_bytes(original)
            verify(package) # every negative restored the real matched set


if __name__=='__main__':unittest.main()
