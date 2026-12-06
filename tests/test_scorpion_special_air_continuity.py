"""Explicit old/new subjects and adversarial two-clip continuity controls."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts.scorpion.source_contract import PACKAGE,sha,content_sha
from scripts.scorpion.verify_specials import verify,logical_bytes
from scripts.scorpion.spear_damage_contract import real_predecessor
from scripts.scorpion.special_air_data import SPECIAL_AIR
from scripts.scorpion.special_air_contract import (SCHEMA,REVIEWED_BLEND,PROOF_FILE,
    NATIVE_SHA,OVERLAYS,ADDITIONS,baseline_subject,historical_raw_reader,validate_proof)


def write_json(path,value):path.write_bytes((json.dumps(value,indent=2)+'\n').encode('utf-8'))


class ScorpionSpecialAirContinuityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.temporary.cleanup)
        cls.package=Path(cls.temporary.name)/'Scorpion';current=verify(PACKAGE)
        names=set(current['matched_outputs'])|set(current['reference_files'])|{'source-manifest.json'}
        for name in names:
            target=cls.package/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(PACKAGE/name,target)
        if current.get('own_special_air_continuity'):return
        # Preinstall controls use the actual reviewed source and actual BINs.
        # They never write the canonical package or manufacture native bytes.
        study=PACKAGE.parents[1]/'artifacts/scorpion/special-air-continuity-20261127/source-v1'
        proof_path=study/'host-collected-continuity-proof-v1.json'
        if not proof_path.exists():raise unittest.SkipTest('First reviewed study proof is not local; install first')
        proof=json.loads(proof_path.read_text(encoding='utf-8'));validate_proof(proof)
        shutil.copyfile(study/'scorpion-special-air.blend',cls.package/'scorpion.blend')
        bindings=json.loads(proof['prior_bindings_text'])
        for slot,row in SPECIAL_AIR.items():
            bindings['bindings'][slot]['action']=row['action'];shutil.copyfile(study/'animations'/f'{slot}.bin',cls.package/'animations'/f'{slot}.bin')
        write_json(cls.package/'animation_sources.json',bindings);write_json(cls.package/PROOF_FILE,proof)
        manifest=copy.deepcopy(current);manifest.update(schema=SCHEMA,own_special_air_continuity=True,blend_sha256=REVIEWED_BLEND,bindings_sha256=sha(cls.package/'animation_sources.json'))
        for slot,row in SPECIAL_AIR.items():manifest['animations'][slot]=dict(sha256=NATIVE_SHA[slot],duration_ticks=row['duration'],markers=row['markers'])
        manifest['matched_outputs']={n:(dict(sha256=content_sha(cls.package/n),raw_stage_sha256=sha(cls.package/n),bytes=len(logical_bytes(cls.package/n)))if n in OVERLAYS|ADDITIONS else current['matched_outputs'][n])for n in sorted(set(current['matched_outputs'])|ADDITIONS)}
        write_json(cls.package/'source-manifest.json',manifest)
        verify(cls.package,stage=True)

    def rehash(self,name):
        manifest=json.loads((self.package/'source-manifest.json').read_text(encoding='utf-8'))
        group='matched_outputs'if name in manifest['matched_outputs']else'reference_files';row=manifest[group][name]
        row.update(sha256=content_sha(self.package/name),raw_stage_sha256=sha(self.package/name),bytes=len(logical_bytes(self.package/name)))
        if name.startswith('animations/'):manifest['animations'][Path(name).stem]['sha256']=sha(self.package/name)
        if name in manifest['runtime_sources']:manifest['runtime_sources'][name]=content_sha(self.package/name)
        write_json(self.package/'source-manifest.json',manifest)

    def test_complete162_new_bytes_and_qualified_old_subject_are_independent(self):
        manifest=verify(self.package,stage=True);proof,prior=baseline_subject(self.package,manifest);old=historical_raw_reader(self.package)
        subject=manifest
        if manifest.get('own_taunt'):
            from scripts.scorpion.taunt_contract import baseline_subject as taunt_subject
            unused,subject=taunt_subject(self.package,manifest)
        self.assertEqual((len(subject['matched_outputs'])+1,len(subject['reference_files']),len(subject['animations'])),(82,80,51))
        inventory=json.loads(proof['records']['authoring']['text'])['canonical_package_sha256']
        self.assertEqual(len(set(inventory)-OVERLAYS),156)
        for name,h in inventory.items():
            if name not in OVERLAYS:
                if manifest.get('own_taunt')and name=='main.asm':
                    from scripts.scorpion.taunt_contract import previous_bytes
                    actual=hashlib.sha256(previous_bytes(self.package,name)).hexdigest()
                else:actual=sha(real_predecessor(self.package)/name)
                self.assertEqual(actual,h,name)
        for slot in SPECIAL_AIR:
            self.assertEqual(sha(self.package/'animations'/f'{slot}.bin'),NATIVE_SHA[slot]);self.assertEqual(old(f'animations/{slot}.bin'),prior['animations'][slot]['sha256']);self.assertNotEqual(NATIVE_SHA[slot],prior['animations'][slot]['sha256'])
        self.assertEqual(len(json.loads(proof['records']['authoring']['text'])['preserved_actions']),52)

    def test_both_current_bins_reject_rehashed_changes_and_missing_resources(self):
        for slot in SPECIAL_AIR:
            name=f'animations/{slot}.bin';path=self.package/name;before=path.read_bytes();ledger=(self.package/'source-manifest.json').read_bytes()
            with self.subTest(slot=slot):
                try:
                    damaged=bytearray(before);damaged[-1]^=1;path.write_bytes(damaged);self.rehash(name)
                    with self.assertRaisesRegex(ValueError,'Spear correction changed protected qualified input|current continuity native|Taunt layer changed protected qualified input|Menu changed protected qualified input|Portrait changed protected qualified input|Icons changed protected qualified input|Entry changed protected qualified input'):historical_raw_reader(self.package)
                    path.unlink()
                    with self.assertRaises((ValueError,FileNotFoundError)):verify(self.package)
                finally:path.write_bytes(before);(self.package/'source-manifest.json').write_bytes(ledger)

    def test_embedded_old_bins_and_rehashed_review_records_are_not_override_inputs(self):
        proof=json.loads((self.package/PROOF_FILE).read_text(encoding='utf-8'))
        for slot in SPECIAL_AIR:
            bad=copy.deepcopy(proof);binary=bytearray.fromhex(bad['prior_clip_hex'][slot]);binary[-1]^=1;bad['prior_clip_hex'][slot]=binary.hex()
            with self.subTest(old_slot=slot),self.assertRaisesRegex(ValueError,'Embedded actual old special BIN'):validate_proof(bad)
        for record in('authoring','native_preflight','audit','timing'):
            bad=copy.deepcopy(proof);text=bad['records'][record]['text']+' ';bad['records'][record]=dict(text=text,sha256=hashlib.sha256(text.encode('utf-8')).hexdigest())
            with self.subTest(record=record),self.assertRaisesRegex(ValueError,'Pinned reviewed continuity evidence'):validate_proof(bad)
        # There is no caller-supplied proof argument that could bypass disk.
        with self.assertRaises(TypeError):historical_raw_reader(self.package,proof)

    def test_protected_model_runtime_voice_and_49th_clip_cannot_be_rebased(self):
        for name in('character.bin','ScorpionSpear.asm','ScorpionSpecial.asm','sounds/get_over_here.wav','animations/NAIR.bin'):
            path=self.package/name;before=path.read_bytes();ledger=(self.package/'source-manifest.json').read_bytes()
            with self.subTest(name=name):
                try:
                    path.write_bytes(before+b' ');self.rehash(name)
                    with self.assertRaisesRegex(ValueError,'protected qualified input'):verify(self.package)
                finally:path.write_bytes(before);(self.package/'source-manifest.json').write_bytes(ledger)

    def test_routine_export_rejects_external_source_and_legacy_runtime_overrides(self):
        from scripts.scorpion_pipeline import run
        for values in(dict(special_air_study=self.package.parent/'other'),dict(blend=self.package/'scorpion.blend'),dict(runtime_update=['ScorpionSpear.asm'])):
            args=SimpleNamespace(install_stage=None,**values)
            with self.subTest(values=values),patch.dict('os.environ',{'BLITZ_HEAVY_LOCK_HELD':'1'}),patch('scripts.scorpion_pipeline.PACKAGE',self.package),patch('scripts.scorpion_pipeline.subprocess.run')as launch,self.assertRaisesRegex(ValueError,'canonical source only'):run(args)
            launch.assert_not_called()


if __name__=='__main__':unittest.main()
