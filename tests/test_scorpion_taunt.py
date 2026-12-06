"""Actual165-file taunt derivation and self-consistent corruption controls."""
import argparse
import copy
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
from scripts.scorpion.spear_damage_contract import real_predecessor
from scripts.scorpion.source_contract import PACKAGE,sha,content_sha
from scripts.scorpion.verify_specials import verify,logical_bytes
from scripts.scorpion.taunt_contract import baseline_subject,previous_bytes,validate_proof,OVERLAYS,NATIVE_SHA
from scripts.scorpion.taunt_moves import integration


def write_json(path,value):path.write_bytes((json.dumps(value,indent=2)+'\n').encode('utf-8'))


class ScorpionTauntSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m=verify(PACKAGE)
        if not m.get('own_taunt'):raise unittest.SkipTest('Accepted taunt is not installed/staged')
        cls.temp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.temp.cleanup);cls.package=Path(cls.temp.name)/'Scorpion'
        for n in set(m['matched_outputs'])|set(m['reference_files'])|{'source-manifest.json'}:
            dst=cls.package/n;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(PACKAGE/n,dst)

    def rehash(self,name):
        m=json.loads((self.package/'source-manifest.json').read_text(encoding='utf-8'));group='matched_outputs'if name in m['matched_outputs']else'reference_files';m[group][name].update(sha256=content_sha(self.package/name),raw_stage_sha256=sha(self.package/name),bytes=len(logical_bytes(self.package/name)))
        if name.startswith('animations/'):m['animations'][Path(name).stem]['sha256']=sha(self.package/name)
        if name in m['runtime_sources']:m['runtime_sources'][name]=content_sha(self.package/name)
        write_json(self.package/'source-manifest.json',m)

    def test_full165_old158_raw51_clips54_curves_and_parameter_only_recipe(self):
        m=verify(self.package,stage=True);proof,prior=baseline_subject(self.package,m);a=json.loads(proof['records']['authoring']['text'])
        self.assertEqual((len(m['matched_outputs'])+1,len(m['reference_files']),len(m['animations'])),(101,80,58)if m.get('own_grounded_entry')else(97,80,56)if m.get('own_stock_hud_icons')else(94,80,56)if m.get('own_source_portrait')else(91,80,56)if m.get('own_menu_presentation')else(85,80,52));self.assertEqual(len(a['preserved_actions']),54);self.assertEqual(len(set(a['canonical_package_sha256'])-OVERLAYS),158)
        for n,h in a['canonical_package_sha256'].items():
            if n not in OVERLAYS:self.assertEqual(sha(real_predecessor(self.package)/n),h,n)
        for slot,row in prior['animations'].items():self.assertEqual(m['animations'][slot],row);self.assertEqual(sha(self.package/'animations'/f'{slot}.bin'),row['sha256'])
        text=integration();self.assertEqual(text,(self.package/'ScorpionTaunt.asm').read_bytes());self.assertEqual(text.count(b'Character.edit_action_parameters('),1);self.assertNotIn(b'Character.edit_action(',text);self.assertEqual(text.count(b'Moveset.VOICE('),1);self.assertIn(b'AFTER(12)',text);self.assertIn(b'AFTER(60)',text);self.assertNotIn(b'HITBOX(',text);self.assertNotIn(b'0x0151',text);self.assertEqual(sha(self.package/'animations/TAUNT.bin'),NATIVE_SHA)

    def test_rehashed_new_bin_scene_asm_and_main_physical_mutations_rejected(self):
        for name in('animations/TAUNT.bin','scorpion.blend','ScorpionTaunt.asm','main.asm'):
            path=self.package/name;old=path.read_bytes();ledger=(self.package/'source-manifest.json').read_bytes()
            with self.subTest(name=name):
                try:
                    path.write_bytes(old+b' ');self.rehash(name)
                    with self.assertRaises(ValueError):verify(self.package)
                finally:path.write_bytes(old);(self.package/'source-manifest.json').write_bytes(ledger)

    def test_rehashed_old_bin_model_runtime_voice_and_missing_taunt_rejected(self):
        for name in('animations/NSP_AIR.bin','animations/DSP_AIR.bin','animations/IDLE.bin','character.bin','ScorpionSpear.asm','sounds/get_over_here.wav'):
            path=self.package/name;old=path.read_bytes();ledger=(self.package/'source-manifest.json').read_bytes()
            with self.subTest(name=name):
                try:
                    path.write_bytes(old+b' ');self.rehash(name)
                    with self.assertRaisesRegex(ValueError,'protected qualified input'):verify(self.package)
                finally:path.write_bytes(old);(self.package/'source-manifest.json').write_bytes(ledger)
        path=self.package/'animations/TAUNT.bin';old=path.read_bytes()
        try:
            path.unlink()
            with self.assertRaises((ValueError,FileNotFoundError)):verify(self.package)
        finally:path.write_bytes(old)

    def test_retained_old_subject_and_rehashed_native_voice_review_cannot_be_overridden(self):
        proof=json.loads((self.package/'taunt-source.json').read_text(encoding='utf-8'))
        for field in('prior_manifest_text','prior_main_text','prior_bindings_text'):
            bad=copy.deepcopy(proof);bad[field]+=' '
            with self.subTest(field=field),self.assertRaises(ValueError):validate_proof(bad)
        for field in('native_voice','native_clock','audit','timing'):
            bad=copy.deepcopy(proof);text=bad['records'][field]['text']+' ';bad['records'][field]=dict(text=text,sha256=hashlib.sha256(text.encode()).hexdigest())
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,'Pinned reviewed taunt evidence'):validate_proof(bad)
        self.assertEqual(previous_bytes(self.package,'main.asm'),proof['prior_main_text'].encode('utf-8'))
        with self.assertRaises(TypeError):previous_bytes(self.package,'main.asm',proof)

    def test_installed_external_or_legacy_inputs_rejected_before_blender(self):
        from scripts.scorpion_pipeline import run
        for values in(dict(taunt_study=self.package.parent/'outside'),dict(taunt_voice_proof=self.package/'old-proof.json'),dict(blend=self.package/'scorpion.blend'),dict(runtime_update=['ScorpionSpear.asm'])):
            args=SimpleNamespace(install_stage=None,**values)
            with self.subTest(values=values),patch.dict('os.environ',{'BLITZ_HEAVY_LOCK_HELD':'1'}),patch('scripts.scorpion_pipeline.PACKAGE',self.package),patch('scripts.scorpion_pipeline.subprocess.run')as launch,self.assertRaisesRegex(ValueError,'canonical source only'):run(args)
            launch.assert_not_called()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--package',type=Path,default=PACKAGE);a=p.parse_args();PACKAGE=a.package.resolve();unittest.main(argv=[__file__],verbosity=2)
