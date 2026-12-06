"""Actual171-file menu set and rehashed physical/provenance corruption controls."""
import argparse,copy,hashlib,json,shutil,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.scorpion.spear_damage_contract import real_predecessor
from scripts.scorpion.source_contract import PACKAGE,sha,content_sha
from scripts.scorpion.verify_specials import verify,logical_bytes
from scripts.scorpion.menu_contract import baseline_subject,validate_proof,OVERLAYS,NATIVE_SHA
from scripts.scorpion.menu_data import MENU
from scripts.scorpion.menu_moves import integration


def write_json(path,value):path.write_bytes((json.dumps(value,indent=2)+'\n').encode('utf-8'))


class ScorpionMenuSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m=verify(PACKAGE)
        if not m.get('own_menu_presentation'):raise unittest.SkipTest('Reviewed menus are not installed/staged')
        cls.temp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.temp.cleanup);cls.package=Path(cls.temp.name)/'Scorpion'
        for name in set(m['matched_outputs'])|set(m['reference_files'])|{'source-manifest.json'}:
            dst=cls.package/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(PACKAGE/name,dst)

    def rehash(self,name):
        m=json.loads((self.package/'source-manifest.json').read_text(encoding='utf-8'));group='matched_outputs'if name in m['matched_outputs']else'reference_files';m[group][name].update(sha256=content_sha(self.package/name),raw_stage_sha256=sha(self.package/name),bytes=len(logical_bytes(self.package/name)))
        if name.startswith('animations/'):m['animations'][Path(name).stem]['sha256']=sha(self.package/name)
        if name in m['runtime_sources']:m['runtime_sources'][name]=content_sha(self.package/name)
        write_json(self.package/'source-manifest.json',m)

    def test_complete171_preserves161_prior_raw52_bins55_actions(self):
        m=verify(self.package,stage=True);proof,prior=baseline_subject(self.package,m);a=json.loads(proof['records']['authoring']['text'])
        self.assertEqual((len(m['matched_outputs'])+1,len(m['reference_files']),len(m['animations'])),(101,80,58)if m.get('own_grounded_entry')else(97,80,56)if m.get('own_stock_hud_icons')else(94,80,56)if m.get('own_source_portrait')else(91,80,56));self.assertEqual((len(a['preserved_actions']),len(a['new_action_fingerprints'])),(55,4));self.assertEqual(len(set(a['canonical_package_sha256'])-OVERLAYS),161)
        for n,h in a['canonical_package_sha256'].items():
            if n not in OVERLAYS:self.assertEqual(sha(real_predecessor(self.package)/n),h,n)
        for slot,row in prior['animations'].items():self.assertEqual(m['animations'][slot],row);self.assertEqual(sha(self.package/'animations'/f'{slot}.bin'),row['sha256'])

    def test_exact_six_menu_rows_no_gameplay_callback_or_slotF_and_quiet_END(self):
        text=integration();self.assertEqual((self.package/'menus_data.asm').read_bytes(),text);self.assertEqual(text.count(b'Character.edit_menu_action_parameters('),6);self.assertEqual(text.count(b'Moveset.END()'),1)
        for forbidden in(b'Character.edit_action(',b'Character.edit_action_parameters(',b'Moveset.VOICE(',b'Moveset.HITBOX(',b',15,',b',0xF,'):self.assertNotIn(forbidden,text)
        proof,prior=baseline_subject(self.package);self.assertEqual(json.loads(proof['records']['native_menu']['text'])['actual_menu_count'],15)
        self.assertIn(b'0,File.SCORPION_ANIM_IDLE,',text)
        for slot,row in MENU.items():
            self.assertEqual(sha(self.package/'animations'/f'{slot}.bin'),NATIVE_SHA[slot]);self.assertEqual(len(row['slots']),2 if slot=='MENU_SELECTED'else 1)

    def test_rehashed_four_new_bins_scene_and_event_asm_cannot_replace_reviewed_assets(self):
        for name in(*(f'animations/{s}.bin'for s in MENU),'scorpion.blend','menus_data.asm','main.asm'):
            path=self.package/name;old=path.read_bytes();ledger=(self.package/'source-manifest.json').read_bytes()
            try:
                with self.subTest(name=name):
                    path.write_bytes(old+b' ');self.rehash(name)
                    with self.assertRaises(ValueError):verify(self.package)
            finally:path.write_bytes(old);(self.package/'source-manifest.json').write_bytes(ledger)

    def test_rehashed_old_model_runtime_voice_and_missing_new_bin_fail_closed(self):
        for name in('character.bin','profile.json','ScorpionSpear.asm','ScorpionTaunt.asm','sounds/get_over_here.wav','animations/IDLE.bin','animations/TAUNT.bin'):
            path=self.package/name;old=path.read_bytes();ledger=(self.package/'source-manifest.json').read_bytes()
            try:
                with self.subTest(name=name):
                    path.write_bytes(old+b' ');self.rehash(name)
                    with self.assertRaisesRegex(ValueError,'protected qualified input'):verify(self.package)
            finally:path.write_bytes(old);(self.package/'source-manifest.json').write_bytes(ledger)
        path=self.package/'animations/MENU_SELECTED.bin';old=path.read_bytes()
        try:
            path.unlink()
            with self.assertRaises((ValueError,FileNotFoundError)):verify(self.package)
        finally:path.write_bytes(old)

    def test_historical_subject_and_rehashed_source_audit_native_receipts_not_overrideable(self):
        proof=json.loads((self.package/'menu-source.json').read_text(encoding='utf-8'))
        for field in('prior_manifest_text','prior_main_text','prior_bindings_text'):
            bad=copy.deepcopy(proof);bad[field]+=' '
            with self.subTest(field=field),self.assertRaises(ValueError):validate_proof(bad)
        for field in('authoring','audit','native_menu','timing','visual_review'):
            bad=copy.deepcopy(proof);text=bad['records'][field]['text']+' ';bad['records'][field]=dict(text=text,sha256=hashlib.sha256(text.encode('utf-8')).hexdigest())
            with self.subTest(field=field),self.assertRaises(ValueError):validate_proof(bad)
        with self.assertRaises(TypeError):baseline_subject(self.package,proof,proof)

    def test_routine_rejects_external_source_and_legacy_inputs_before_blender(self):
        from scripts.scorpion_pipeline import run
        for values in(dict(menu_study=self.package.parent/'outside'),dict(taunt_study=self.package),dict(blend=self.package/'scorpion.blend'),dict(runtime_update=['ScorpionSpear.asm'])):
            args=SimpleNamespace(install_stage=None,**values)
            with self.subTest(values=values),patch.dict('os.environ',{'BLITZ_HEAVY_LOCK_HELD':'1'}),patch('scripts.scorpion_pipeline.PACKAGE',self.package),patch('scripts.scorpion_pipeline.subprocess.run')as launch,self.assertRaisesRegex(ValueError,'canonical source only'):run(args)
            launch.assert_not_called()


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--package',type=Path,default=PACKAGE);args=parser.parse_args();PACKAGE=args.package.resolve();unittest.main(argv=[__file__],verbosity=2)
