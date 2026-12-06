"""Physical source-HUD/history controls; no native/GPU acceptance implied."""
import argparse
from contextlib import contextmanager
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.drmundo.hud_contract import guard,proof_guard,validate_stage,base_manifest,read,PNG_SHA,ADDITIONS
from scripts.drmundo.taunt_contract import json_bytes,sha,canonical_request
from scripts.drmundo.signature_data import artifact_digest

PACKAGE=ROOT/'extra_characters/DrMundo'


@contextmanager
def duplicate():
    with tempfile.TemporaryDirectory(prefix='mundo-hud-controls-') as folder:
        stage=Path(folder)/'package';shutil.copytree(PACKAGE,stage);yield stage


def rehash(stage):
    m=read(stage/'source-manifest.json')
    for n in m['generated_files']:
        if (stage/n).is_file():m['generated_files'][n]=artifact_digest(n,(stage/n).read_bytes())
    (stage/'source-manifest.json').write_bytes(json_bytes(m));return m


class MundoSourceHUDTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=read(PACKAGE/'source-manifest.json')
        if not cls.manifest.get('own_source_hud'):raise unittest.SkipTest('Source HUD not installed')

    def test_actual255_and_all252_predecessor_RAW_positive(self):
        view=guard(PACKAGE,self.manifest)
        self.assertEqual(len(self.manifest['generated_files'])+1,265 if self.manifest.get('own_original_arrival')else 261 if self.manifest.get('own_menu_acting') else 255)
        self.assertEqual(len(view['raw']),253);self.assertEqual(len(view['manifest']['generated_files'])+1,253)
        self.assertEqual(sha(PACKAGE/'hud.png'),PNG_SHA)
        from scripts.drmundo.menu_contract import ADDED as MENU_ADDED
        self.assertEqual(set(self.manifest['generated_files'])-set(view['manifest']['generated_files']),ADDITIONS | (MENU_ADDED if self.manifest.get('own_menu_acting') else set()) | (__import__('scripts.drmundo.arrival_package_v1',fromlist=['ADDED']).ADDED if self.manifest.get('own_original_arrival') else set()))
        if (PACKAGE/'report.json').exists():self.assertEqual(len(validate_stage(PACKAGE)['files']),269 if self.manifest.get('own_original_arrival')else 261 if self.manifest.get('own_menu_acting') else 255)

    def test_rehashed_old_body_profile_motion_runtime_and_art_fail_closed(self):
        for name in ('character.bin','profile.json','drmundo.blend','animations/TAUNT.bin','DrMundoSpecials.asm','portrait.png','stock_icon_0.png'):
            if not (PACKAGE/name).is_file():raise AssertionError('Explicit protected input absent: '+name)
            with self.subTest(name=name),duplicate() as stage:
                p=stage/name;p.write_bytes(p.read_bytes()+b'\0');m=rehash(stage)
                with self.assertRaisesRegex(ValueError,('Complete actual269|Exact reviewed source61' if m.get('own_original_arrival') else 'protected qualified input')):guard(stage,m)

    def test_rehashed_HUD_proof_inventory_and_metadata_cannot_rebase(self):
        for name in ('hud.png','hud-source.json'):
            with self.subTest(name=name),duplicate() as stage:
                p=stage/name;p.write_bytes(p.read_bytes()+b' ');m=rehash(stage)
                with self.assertRaises((ValueError,json.JSONDecodeError)):guard(stage,m)
        proof=read(PACKAGE/'hud-source.json')
        for name in proof['subjects']:
            changed=copy.deepcopy(proof);changed['subjects'][name]+=' '
            with self.assertRaises(ValueError):proof_guard(changed)
        for field,value in (('source_variant','unreviewed'),('unapproved_metadata',True)):
            with self.subTest(field=field),duplicate() as stage:
                m=read(stage/'source-manifest.json');m[field]=value
                with self.assertRaises(ValueError):guard(stage,m)
        with duplicate() as stage:
            m=read(stage/'source-manifest.json');m['generated_files']['unapproved.bin']='0'*64
            with self.assertRaisesRegex(ValueError,'255|supplied metadata'):guard(stage,m)

    def test_canonical_only_request_rejects_external_HUD_overrides(self):
        ordinary=dict(create=False,source_blend=None,author_signatures=False,refine_bonesaw=False,runtime_reference=None,grab_runtime=None,motion_audit=None,air_evidence=None,taunt_evidence=None,hud_evidence=None,hud_input=None)
        self.assertTrue(canonical_request(PACKAGE,SimpleNamespace(**ordinary),self.manifest))
        for name in ('hud_evidence','hud_input'):
            args=SimpleNamespace(**dict(ordinary,**{name:Path('missing-unreviewed-HUD')}))
            with self.assertRaisesRegex(ValueError,'canonical-only'):canonical_request(PACKAGE,args,self.manifest)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a,rest=p.parse_known_args();PACKAGE=a.package.resolve()
    if not read(PACKAGE/'source-manifest.json').get('own_source_hud'):raise ValueError('Actual255 source HUD stage required; no baseline skip')
    if a.output.exists():raise FileExistsError('Preserve the first control receipt')
    result=unittest.main(argv=[sys.argv[0],*rest],exit=False).result;passed=result.wasSuccessful() and result.testsRun==4 and not result.skipped
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(json_bytes(dict(pass_all=passed,checks=result.testsRun,failures=len(result.failures),errors=len(result.errors),skips=len(result.skipped),package=str(PACKAGE),fixture_sha256=sha(__file__),manifest_sha256=sha(PACKAGE/'source-manifest.json'))))
    raise SystemExit(0 if passed else 1)
