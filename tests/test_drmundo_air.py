"""Actual250-byte-set corruption controls and validated prior239 subject."""
import argparse
import copy
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.drmundo.air_stage import outer_guard,historical_bindings,historical_inventory,proof_guard,select_proof,stable,SOURCE_SHA,NATIVE_SHA
from scripts.drmundo.signature_data import artifact_digest
from scripts.drmundo.recovery_stage import validate

PACKAGE=ROOT/'extra_characters/DrMundo'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@contextmanager
def duplicate():
    with tempfile.TemporaryDirectory(prefix='mundo-air-controls-')as folder:
        stage=Path(folder)/'package';shutil.copytree(PACKAGE,stage);yield stage


def rehash(stage):
    path=stage/'source-manifest.json';manifest=json.loads(path.read_text(encoding='utf-8'));manifest['generated_files']={n:artifact_digest(n,(stage/n).read_bytes())for n in manifest['generated_files']if(stage/n).exists()}
    for name,key in(('drmundo.blend','blend_sha256'),('character.bin','character_sha256'),('main.bin','main_sha256'),('profile.json','profile_sha256')):manifest[key]=sha(stage/name)
    path.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8');names=[*manifest['generated_files'],'source-manifest.json'];report=dict(manifest,files={n:dict(bytes=(stage/n).stat().st_size,sha256=sha(stage/n))for n in names});(stage/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');return manifest


class MundoAirDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=json.loads((PACKAGE/'source-manifest.json').read_text(encoding='utf-8'))
        if not cls.manifest.get('own_air_motions'):raise unittest.SkipTest('Matched ten-clip air source not installed')

    def test_complete250_preserves_original239_and_all_physical_new_resources(self):
        evidence=outer_guard(PACKAGE,self.manifest)
        # report.json is a staged-export receipt, intentionally unmanaged and
        # absent from installed packages. Build one only in an unchanged
        # temporary copy; retain the actual installed manifest/hash checks.
        with duplicate()as stage:
            names=set(self.manifest['generated_files'])|{'source-manifest.json'}
            if self.manifest.get('own_original_arrival'):
                from scripts.drmundo.arrival_package_v1 import inventory
                names=set(inventory(stage))
            report=dict(self.manifest,files={n:dict(bytes=(stage/n).stat().st_size,sha256=sha(stage/n))for n in names})
            (stage/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
            report=validate(stage)
        if self.manifest.get('own_original_arrival'):
            from scripts.drmundo.arrival_package_v1 import SOURCE as expected_source
            expected_counts=(269,60)  # Full physical report, including four support files.
        elif self.manifest.get('own_menu_acting'):
            from scripts.drmundo.menu_contract import SOURCE as expected_source
            expected_counts=(261,58)
        elif self.manifest.get('own_taunt'):
            from scripts.drmundo.taunt_contract import SOURCE_SHA as expected_source
            expected_counts=(255,54) if self.manifest.get('own_source_hud') else (253,54)
        else:expected_source=SOURCE_SHA;expected_counts=(250,53)
        self.assertEqual((len(report['files']),len(self.manifest['animations'])),expected_counts);self.assertEqual(len(historical_inventory(PACKAGE,self.manifest)),239);self.assertEqual(sha(PACKAGE/'drmundo.blend'),expected_source)
        parameters=(PACKAGE/'air_motions_data.asm').read_text(encoding='utf-8');self.assertEqual(parameters.count('Character.edit_action_parameters('),11);self.assertNotIn('Character.edit_action(',parameters);self.assertEqual(len(evidence['authoring']['original_native_clips']),43);self.assertEqual(len(evidence['geometry']['new_saved_action_curves']),10)

    def test_new_physical_native_clip_corruption_cannot_rehash_into_acceptance(self):
        for slot in NATIVE_SHA:
            with self.subTest(slot=slot),duplicate()as stage:
                path=stage/'animations'/f'{slot}.bin';data=bytearray(path.read_bytes());data[104]^=1;path.write_bytes(data);manifest=rehash(stage)
                with self.assertRaises(ValueError):outer_guard(stage,manifest)

    def test_parameter_or_main_corruption_rejects_current_and_historical_reader(self):
        for name in('air_motions_data.asm','main.asm'):
            with self.subTest(name=name),duplicate()as stage:
                path=stage/name;path.write_bytes(path.read_bytes()+b'\n// unreviewed physical source\n');manifest=rehash(stage)
                with self.assertRaises(ValueError):outer_guard(stage,manifest)
                with self.assertRaises(ValueError):historical_bindings(stage,manifest)

    def test_protected_model_profile_scene_runtime_old_clip_and_missing_new_file_reject(self):
        cases=('character.bin','profile.json','drmundo.blend','DrMundoSpecials.asm','animations/BONESAW_AIR.bin','animations/FALL.bin')
        for name in cases:
            with self.subTest(name=name),duplicate()as stage:
                path=stage/name
                if name=='animations/FALL.bin':path.unlink()
                else:path.write_bytes(path.read_bytes()+b'\x00')
                manifest=rehash(stage)
                with self.assertRaises((ValueError,FileNotFoundError)):outer_guard(stage,manifest)

    def test_embedded_proof_mutation_rejects_and_canonical_selection_needs_no_ignored_files(self):
        with duplicate()as stage:
            manifest=json.loads((stage/'source-manifest.json').read_text(encoding='utf-8'));record=json.loads((stage/'classic-integration.json').read_text(encoding='utf-8'));evidence=record['air_motion_overlay']['reviewed_evidence'];fingerprint=evidence['source_action_fingerprint'];snapshot=dict(actions=copy.deepcopy(fingerprint['curves']));markers=copy.deepcopy(fingerprint['markers'])
            actual=select_proof(stage,stage/'drmundo.blend',manifest['air_authoring'],snapshot,markers)
            self.assertEqual(stable(actual),stable(evidence))
            changed=copy.deepcopy(evidence);changed['geometry']['maximum_source_native_vertex_default_native']=0.
            with self.assertRaises(ValueError):proof_guard(changed)
            explicit=stage.parent/'mutated-explicit-evidence.json';explicit.write_text(json.dumps(changed),encoding='utf-8')
            with self.assertRaises(ValueError):select_proof(stage,stage/'drmundo.blend',manifest['air_authoring'],snapshot,markers,explicit)
            first=next(iter(snapshot['actions']));snapshot['actions'][first][0]['keys'][1][0][1]+=.001
            with self.assertRaises(ValueError):select_proof(stage,stage/'drmundo.blend',manifest['air_authoring'],snapshot,markers)

    def test_installed_external_authoring_overrides_reject_before_donor_or_blender_launch(self):
        from scripts.drmundo import signature_pipeline
        from scripts import drmundo_pipeline
        with duplicate()as stage:
            baseline=dict(create=False,source_blend=None,author_signatures=False,refine_bonesaw=False,runtime_reference=None,grab_runtime=None,motion_audit=None,air_evidence=None)
            with patch.object(signature_pipeline,'PACKAGE',stage),patch.object(drmundo_pipeline,'PACKAGE',stage),patch.object(signature_pipeline,'read_donor',side_effect=AssertionError('Donor extraction must not run'))as donor,patch.object(signature_pipeline.subprocess,'run',side_effect=AssertionError('Blender must not launch'))as launch,patch.dict('os.environ',{'BLITZ_HEAVY_LOCK_HELD':'1'}):
                for name in baseline:
                    with self.subTest(override=name):
                        args=SimpleNamespace(**dict(baseline,**{name:True if name in('create','author_signatures','refine_bonesaw')else stage.parent/'unreviewed-input'}))
                        with self.assertRaisesRegex(ValueError,'canonical-only'):drmundo_pipeline.run(args)
                donor.assert_not_called();launch.assert_not_called()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);p.add_argument('--output',type=Path);a,rest=p.parse_known_args();PACKAGE=a.package.resolve();manifest=json.loads((PACKAGE/'source-manifest.json').read_text(encoding='utf-8'))
    if not manifest.get('own_air_motions')or len(manifest['generated_files'])!=249:raise ValueError('Direct six controls require the actual250-file air stage; no baseline skip')
    if a.output and a.output.exists():raise FileExistsError('Keep earlier controls')
    result=unittest.main(argv=[sys.argv[0],*rest],exit=False).result;passed=result.wasSuccessful()and result.testsRun==6 and not result.skipped;receipt=dict(pass_all=passed,checks=result.testsRun,failures=len(result.failures),errors=len(result.errors),skips=len(result.skipped),package=str(PACKAGE),manifest_sha256=sha(PACKAGE/'source-manifest.json'),fixture_sha256=sha(__file__))
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    raise SystemExit(0 if passed else 1)
