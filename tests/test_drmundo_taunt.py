"""Six physical253 quiet-taunt controls, with direct first-stage zero-skip CLI."""
import argparse
from contextlib import contextmanager
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.drmundo.taunt_contract import (
    ADDITIONS, OVERLAYS, baseline_guard, canonical_request, json_bytes,
    outer_guard, proof_guard, qualified250_view, sha, stable,
)
from scripts.drmundo.recovery_stage import validate as validate_stage
from scripts.drmundo.signature_data import artifact_digest

PACKAGE=ROOT/'extra_characters/DrMundo'


@contextmanager
def duplicate():
    with tempfile.TemporaryDirectory(prefix='mundo-taunt-controls-') as folder:
        stage=Path(folder)/'package';shutil.copytree(PACKAGE,stage);yield stage


def rehash(stage):
    manifest=json.loads((stage/'source-manifest.json').read_text(encoding='utf-8'))
    for name,key in (('drmundo.blend','blend_sha256'),('character.bin','character_sha256'),('profile.json','profile_sha256'),('classic-integration.json','classic_integration_sha256')):
        manifest[key]=sha(stage/name)
    manifest['generated_files']={n:artifact_digest(n,(stage/n).read_bytes()) for n in manifest['generated_files'] if (stage/n).is_file()}
    (stage/'source-manifest.json').write_bytes(json_bytes(manifest))
    report=dict(manifest,files={n:dict(bytes=(stage/n).stat().st_size,sha256=sha(stage/n)) for n in (*manifest['generated_files'],'source-manifest.json')})
    (stage/'report.json').write_bytes(json_bytes(report));return manifest


class MundoTauntSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=json.loads((PACKAGE/'source-manifest.json').read_text(encoding='utf-8'))
        if not cls.manifest.get('own_taunt'):raise unittest.SkipTest('Reviewed quiet-taunt source not installed')

    def test_actual253_positive_and_pinned250_subject(self):
        proof=outer_guard(PACKAGE,self.manifest);old=qualified250_view(PACKAGE,self.manifest)
        expected=265 if self.manifest.get('own_original_arrival')else 261 if self.manifest.get('own_menu_acting') else 255 if self.manifest.get('own_source_hud') else 253
        self.assertEqual(len(self.manifest['generated_files'])+1,expected);self.assertEqual(len(self.manifest['animations']),60 if self.manifest.get('own_original_arrival')else 58 if self.manifest.get('own_menu_acting') else 54)
        self.assertEqual(len(old['raw']),250);self.assertEqual(len(set(old['raw'])-OVERLAYS),245)
        from scripts.drmundo.menu_contract import ADDED as MENU_ADDED
        hud={'hud.png','hud-source.json'} if self.manifest.get('own_source_hud') else set()
        self.assertEqual(set(self.manifest['generated_files'])|{'source-manifest.json'},set(old['raw'])|ADDITIONS|hud|(MENU_ADDED if self.manifest.get('own_menu_acting') else set())|(__import__('scripts.drmundo.arrival_package_v1',fromlist=['ADDED']).ADDED if self.manifest.get('own_original_arrival') else set()))
        self.assertEqual(len(old['manifest']['animations']),53);self.assertTrue(proof_guard(proof))
        if (PACKAGE/'report.json').exists():self.assertEqual(len(validate_stage(PACKAGE)['files']),269 if self.manifest.get('own_original_arrival') else expected)

    def test_rehashed_protected_model_profile_runtime_old_bin_and_source_fail_closed(self):
        for name in ('character.bin','profile.json','DrMundoSpecials.asm','DrMundoGrabs.asm','animations/FALL.bin','drmundo.blend'):
            with self.subTest(name=name),duplicate() as stage:
                path=stage/name;path.write_bytes(path.read_bytes()+b'\x00');manifest=rehash(stage)
                expected=('Exact reviewed source61' if name=='drmundo.blend' else 'Complete actual269') if manifest.get('own_original_arrival') else 'Complete actual261/58 source ledger with qualified255 predecessor required' if name=='drmundo.blend' and manifest.get('own_menu_acting') else 'protected qualified input|accepted source/native'
                with self.assertRaisesRegex(ValueError,expected):outer_guard(stage,manifest)

    def test_missing_or_tampered_new_body_and_quiet_events_fail_closed(self):
        for name,missing in (('animations/TAUNT.bin',True),('animations/TAUNT.bin',False),('taunt_data.asm',False)):
            with self.subTest(name=name,missing=missing),duplicate() as stage:
                path=stage/name
                if missing:path.unlink()
                else:path.write_bytes(path.read_bytes()+b'\x00')
                manifest=rehash(stage)
                with self.assertRaises((ValueError,FileNotFoundError)):outer_guard(stage,manifest)

    def test_rehashed_review_source_reference_and_history_cannot_be_rebased(self):
        proof=json.loads((PACKAGE/'taunt-source.json').read_text(encoding='utf-8'))
        for key in ('authoring','geometry','visual_review','encoding','full_render','qualified117'):
            with self.subTest(subject=key):
                changed=copy.deepcopy(proof);changed['subjects'][key]+=' '
                with self.assertRaises(ValueError):proof_guard(changed)
        for key in ('qualified250_manifest','qualified250_bindings'):
            with self.subTest(subject=key):
                changed=copy.deepcopy(proof)
                if key=='qualified250_manifest':changed[key]['source_variant']='unreviewed'
                else:changed[key]['main.asm']+='\n'
                with self.assertRaises(ValueError):proof_guard(changed)
        with duplicate() as stage:
            record=json.loads((stage/'classic-integration.json').read_text(encoding='utf-8'));record['profile_sha256']='0'*64
            (stage/'classic-integration.json').write_bytes(json_bytes(record));manifest=rehash(stage)
            expected='Exact actual entry bindings/integration required' if manifest.get('own_original_arrival') else 'Actual bindings/integration differ from the exact declared overlay' if manifest.get('own_menu_acting') else 'protected qualified input'
            with self.assertRaisesRegex(ValueError,expected):outer_guard(stage,manifest)

    def test_rehashed_binding_flags_timing_and_inventory_are_exact(self):
        for name in ('main.asm','animation_sources.json'):
            with self.subTest(name=name),duplicate() as stage:
                path=stage/name;path.write_bytes(path.read_bytes()+b'\n');manifest=rehash(stage)
                expected=('Exact actual entry bindings/integration required' if name=='animation_sources.json' else 'Exact reviewed source61') if manifest.get('own_original_arrival') else 'Actual bindings/integration differ from the exact declared overlay' if name=='animation_sources.json' and manifest.get('own_menu_acting') else 'generated bindings|protected qualified input'
                with self.assertRaisesRegex(ValueError,expected):outer_guard(stage,manifest)
        with duplicate() as stage:
            path=stage/'source-manifest.json';manifest=json.loads(path.read_text(encoding='utf-8'));manifest['animations']['TAUNT']['report']['duration_ticks']=59
            path.write_bytes(json_bytes(manifest))
            with self.assertRaises(ValueError):outer_guard(stage,manifest)
        with duplicate() as stage:
            path=stage/'source-manifest.json';manifest=json.loads(path.read_text(encoding='utf-8'));manifest['generated_files']['unapproved.bin']='0'*64
            path.write_bytes(json_bytes(manifest))
            with self.assertRaisesRegex(ValueError,'253|255|supplied metadata|Complete265 managed/60 native'):outer_guard(stage,manifest)

    def test_canonical_only_selection_never_opens_ignored_paths_or_accepts_overrides(self):
        baseline=dict(create=False,source_blend=None,author_signatures=False,refine_bonesaw=False,runtime_reference=None,grab_runtime=None,motion_audit=None,air_evidence=None,taunt_evidence=None)
        # Provenance paths embedded in the immutable receipts are deliberately
        # not resolved. The only source authority is package/drmundo.blend.
        self.assertTrue(canonical_request(PACKAGE,SimpleNamespace(**baseline),self.manifest))
        for key in baseline:
            with self.subTest(override=key):
                args=SimpleNamespace(**dict(baseline,**{key:True if key in ('create','author_signatures','refine_bonesaw') else Path('missing-unreviewed-input')}))
                with self.assertRaisesRegex(ValueError,'canonical-only'):canonical_request(PACKAGE,args,self.manifest)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);p.add_argument('--output',type=Path);a,rest=p.parse_known_args();PACKAGE=a.package.resolve()
    manifest=json.loads((PACKAGE/'source-manifest.json').read_text(encoding='utf-8'))
    if not manifest.get('own_taunt') or len(manifest['generated_files'])!=(264 if manifest.get('own_original_arrival') else 260 if manifest.get('own_menu_acting') else 254 if manifest.get('own_source_hud') else 252):raise ValueError('Direct six controls require the actual253/255 taunt stage; no baseline skip')
    if a.output and a.output.exists():raise FileExistsError('Preserve previous controls')
    result=unittest.main(argv=[sys.argv[0],*rest],exit=False).result;passed=result.wasSuccessful() and result.testsRun==6 and not result.skipped
    receipt=dict(pass_all=passed,checks=result.testsRun,failures=len(result.failures),errors=len(result.errors),skips=len(result.skipped),package=str(PACKAGE),manifest_sha256=sha(PACKAGE/'source-manifest.json'),fixture_sha256=sha(__file__))
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(json_bytes(receipt))
    raise SystemExit(0 if passed else 1)
