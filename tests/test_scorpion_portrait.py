"""Actual174-file image layer and rehashed physical/provenance corruption controls."""
import argparse,copy,hashlib,json,shutil,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha,content_sha
from scripts.scorpion.verify_specials import verify,logical_bytes
from scripts.scorpion.portrait_contract import baseline_subject,validate_proof,validate_png,PNG_SHA,BASELINE_MANIFEST,ADDITIONS


def write_json(path,value):path.write_bytes((json.dumps(value,indent=2)+'\n').encode('utf-8'))


class ScorpionPortraitSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m=verify(PACKAGE)
        if not m.get('own_source_portrait'):raise unittest.SkipTest('Accepted portrait174 set is not installed/staged')
        cls.temp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.temp.cleanup);cls.package=Path(cls.temp.name)/'Scorpion'
        for n in set(m['matched_outputs'])|set(m['reference_files'])|{'source-manifest.json'}:
            dst=cls.package/n;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(PACKAGE/n,dst)

    def rehash(self,name):
        m=json.loads((self.package/'source-manifest.json').read_text(encoding='utf-8'));group='matched_outputs'if name in m['matched_outputs']else'reference_files';m[group][name].update(sha256=content_sha(self.package/name),raw_stage_sha256=sha(self.package/name),bytes=len(logical_bytes(self.package/name)))
        if name in m['runtime_sources']:m['runtime_sources'][name]=content_sha(self.package/name)
        write_json(self.package/'source-manifest.json',m)

    def test_complete174_preserves170_raw56_clips59_source_actions(self):
        m=verify(self.package,stage=True);proof,prior=baseline_subject(self.package,m);inputs=json.loads(proof['records']['qualified_inputs']['text'])
        subject=m
        if m.get('own_stock_hud_icons'):
            from scripts.scorpion.icon_contract import baseline_subject as icon_subject
            unused,subject=icon_subject(self.package,m)
        self.assertEqual((len(m['matched_outputs'])+1,len(m['reference_files']),len(m['animations'])),(101,80,58)if m.get('own_grounded_entry')else(97,80,56)if m.get('own_stock_hud_icons')else(94,80,56));self.assertEqual(set(subject['matched_outputs'])-set(prior['matched_outputs']),ADDITIONS)
        self.assertEqual(hashlib.sha256(proof['prior_manifest_text'].encode('utf-8')).hexdigest(),BASELINE_MANIFEST)
        self.assertEqual(len(inputs)-1,170)
        from scripts.scorpion.entrance_contract import historical_view
        entry=historical_view(self.package)
        for n,h in inputs.items():
            if n=='source-manifest.json':continue
            actual=entry['scene_sha256']if entry and n=='scorpion.blend'else hashlib.sha256(entry['raw'](n)).hexdigest()if entry else sha(self.package/n);self.assertEqual(actual,h,n)
        self.assertEqual(subject['animations'],prior['animations']);self.assertEqual(subject['runtime_sources'],prior['runtime_sources']);self.assertEqual(subject['config_sha256'],prior['config_sha256'])
        self.assertEqual(json.loads(proof['records']['qualification']['text'])['source_actions'],59)

    def test_exact32_source_rgba_and_same_image_flash_no_auto_resize(self):
        normal=(self.package/'portrait.png').read_bytes();self.assertEqual(sha(self.package/'portrait.png'),PNG_SHA);self.assertEqual((self.package/'portrait_flash.png').read_bytes(),normal)
        pixels=validate_png(normal);self.assertEqual(sum(a>0 for r,g,b,a in pixels),570)
        for mode,size in(('RGBA',(31,32)),('RGB',(32,32))):
            import io
            stream=io.BytesIO();Image.new(mode,size).save(stream,format='PNG')
            with self.subTest(mode=mode,size=size),self.assertRaisesRegex(ValueError,'exactly32x32 RGBA'):validate_png(stream.getvalue())

    def test_rehashed_changed_png_alpha_flash_or_missing_pair_fail_closed(self):
        for n in('portrait.png','portrait_flash.png'):
            path=self.package/n;raw=path.read_bytes();ledger=(self.package/'source-manifest.json').read_bytes()
            try:
                image=Image.open(path).convert('RGBA');image.putpixel((16,16),(0,0,255,127));image.save(path);self.rehash(n)
                with self.subTest(name=n),self.assertRaises(ValueError):verify(self.package)
                path.unlink()
                with self.assertRaises((ValueError,FileNotFoundError)):verify(self.package)
            finally:path.write_bytes(raw);(self.package/'source-manifest.json').write_bytes(ledger)

    def test_rehashed_config_model_scene_voice_runtime_and_readme_still_protected(self):
        for n in('config.yaml','character.bin','scorpion.blend','profile.json','ScorpionSpear.asm','sounds/get_over_here.wav','README.md','animations/MENU_SELECTED.bin'):
            path=self.package/n;raw=path.read_bytes();ledger=(self.package/'source-manifest.json').read_bytes()
            try:
                path.write_bytes(raw+b' ');self.rehash(n)
                with self.subTest(name=n),self.assertRaises(ValueError):verify(self.package)
            finally:path.write_bytes(raw);(self.package/'source-manifest.json').write_bytes(ledger)

    def test_historical171_and_rehashed_review_receipts_are_not_replaceable(self):
        proof=json.loads((self.package/'portrait-source.json').read_text(encoding='utf-8'));bad=copy.deepcopy(proof);bad['prior_manifest_text']+=' '
        with self.assertRaisesRegex(ValueError,'historical subject'):validate_proof(bad)
        for n in proof['records']:
            bad=copy.deepcopy(proof);text=bad['records'][n]['text']+' ';bad['records'][n]=dict(text=text,sha256=hashlib.sha256(text.encode('utf-8')).hexdigest())
            with self.subTest(record=n),self.assertRaisesRegex(ValueError,'Pinned accepted'):validate_proof(bad)
        m=json.loads((self.package/'source-manifest.json').read_text(encoding='utf-8'));m['portrait_config_override']='MARIO'
        with self.assertRaisesRegex(ValueError,'Supplied portrait subject'):baseline_subject(self.package,m)

    def test_routine_rejects_artifacts_legacy_source_and_runtime_overrides_before_launch(self):
        from scripts.scorpion_pipeline import run
        for values in(dict(portrait_study=self.package.parent/'outside'),dict(portrait_capture=self.package.parent/'old'),dict(menu_study=self.package),dict(blend=self.package/'scorpion.blend'),dict(runtime_update=['ScorpionSpear.asm'])):
            args=SimpleNamespace(install_stage=None,**values)
            with self.subTest(values=values),patch.dict('os.environ',{'BLITZ_HEAVY_LOCK_HELD':'1'}),patch('scripts.scorpion_pipeline.PACKAGE',self.package),patch('scripts.scorpion_pipeline.subprocess.run')as launch,self.assertRaisesRegex(ValueError,'canonical source only'):run(args)
            launch.assert_not_called()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--package',type=Path,default=PACKAGE);a=p.parse_args();PACKAGE=a.package.resolve();unittest.main(argv=[__file__],verbosity=2)
