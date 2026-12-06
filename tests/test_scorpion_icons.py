"""Actual177-file icon layer and physical/rehashed historical mutation controls."""
import argparse,copy,hashlib,io,json,shutil,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha,content_sha
from scripts.scorpion.verify_specials import verify,logical_bytes
from scripts.scorpion.spear_damage_contract import corrected_manifest
from scripts.scorpion.icon_contract import baseline_subject,validate_proof,validate_image,BASELINE_MANIFEST,ADDITIONS,PNG_SHA


def write_json(path,value):path.write_bytes((json.dumps(value,indent=2)+'\n').encode('utf-8'))


class ScorpionIconSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m=verify(PACKAGE)
        if not m.get('own_stock_hud_icons'):raise unittest.SkipTest('Accepted177 stock/HUD layer not installed/staged')
        cls.temp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.temp.cleanup);cls.package=Path(cls.temp.name)/'Scorpion'
        for n in set(m['matched_outputs'])|set(m['reference_files'])|{'source-manifest.json'}:
            p=cls.package/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(PACKAGE/n,p)

    def rehash(self,name):
        m=json.loads((self.package/'source-manifest.json').read_text(encoding='utf-8'));group='matched_outputs'if name in m['matched_outputs']else'reference_files';m[group][name].update(sha256=content_sha(self.package/name),raw_stage_sha256=sha(self.package/name),bytes=len(logical_bytes(self.package/name)))
        if name in m['runtime_sources']:m['runtime_sources'][name]=content_sha(self.package/name)
        write_json(self.package/'source-manifest.json',m)

    def test_complete177_preserves173_RAW56_clips59_source_Actions(self):
        m=verify(self.package,stage=True);proof,prior=baseline_subject(self.package,m);inputs=json.loads(proof['records']['qualified_inputs']['text'])
        from scripts.scorpion.entrance_contract import historical_view
        entry=historical_view(self.package);subject=entry['prior']if entry else m
        self.assertEqual((len(m['matched_outputs'])+1,len(m['reference_files']),len(m['animations'])),(101,80,58)if entry else(97,80,56));self.assertEqual(set(subject['matched_outputs'])-set(prior['matched_outputs']),ADDITIONS);self.assertEqual(hashlib.sha256(proof['prior_manifest_text'].encode('utf-8')).hexdigest(),BASELINE_MANIFEST);self.assertEqual(len(inputs)-1,173)
        for n,h in inputs.items():
            if n=='source-manifest.json':continue
            actual=entry['scene_sha256']if entry and n=='scorpion.blend'else hashlib.sha256(entry['raw'](n)).hexdigest()if entry else sha(self.package/n);self.assertEqual(actual,h,n)
        for key in('animations','runtime_sources','config_sha256','blend_sha256','profile_sha256','character_sha256','voice_sha256'):self.assertEqual(subject[key],prior[key],key)
        self.assertEqual(json.loads(proof['records']['qualification']['text'])['source_actions'],59)

    def test_exact_native_file_dimensions_color_alpha_and_explicit_boundaries(self):
        for name,size in(('stock_icon_0.png',(8,10)),('hud.png',(30,20))):
            self.assertEqual(sha(self.package/name),PNG_SHA[name]);validate_image(name,(self.package/name).read_bytes())
            for mode,bad_size in(('RGB',size),('RGBA',(size[0]+1,size[1]))):
                stream=io.BytesIO();Image.new(mode,bad_size).save(stream,format='PNG')
                with self.subTest(name=name,mode=mode),self.assertRaisesRegex(ValueError,'Exact native file dimensions/RGBA'):validate_image(name,stream.getvalue())
        proof,unused=baseline_subject(self.package);layout=json.loads(proof['records']['layout']['text']);draw=json.loads(proof['records']['draw']['text']);self.assertEqual((layout['processed_model_bytes'],layout['processed_model_growth_bytes']),(198632,280));self.assertTrue(draw['pass_all']);self.assertFalse(draw['actual_resource_loader_or_compiler_executed']);self.assertFalse(draw['actual_UI_pixels_or_GPU_verified'])

    def test_rehashed_pixel_alpha_missing_icon_and_undeclared_costume_fail_closed(self):
        for name in PNG_SHA:
            p=self.package/name;old=p.read_bytes();ledger=(self.package/'source-manifest.json').read_bytes()
            try:
                image=Image.open(p).convert('RGBA');image.putpixel((2,2),(0,0,255,127));image.save(p);self.rehash(name)
                with self.subTest(name=name),self.assertRaises(ValueError):verify(self.package)
                p.unlink()
                with self.assertRaises((ValueError,FileNotFoundError)):verify(self.package)
            finally:p.write_bytes(old);(self.package/'source-manifest.json').write_bytes(ledger)
        variant=self.package/'stock_icon_1.png'
        try:
            variant.write_bytes((self.package/'stock_icon_0.png').read_bytes())
            expected='Spear correction changed protected qualified input' if corrected_manifest(json.loads((self.package/'source-manifest.json').read_text())) else 'Undeclared stock costume variants'
            with self.assertRaisesRegex(ValueError,expected):verify(self.package)
        finally:variant.unlink()

    def test_rehashed_old_portrait_model_scene_config_voice_and_runtime_protected(self):
        for name in('portrait.png','portrait_flash.png','portrait-source.json','character.bin','main.bin','scorpion.blend','profile.json','config.yaml','README.md','ScorpionSpear.asm','sounds/get_over_here.wav','animations/MENU_SELECTED.bin'):
            p=self.package/name;old=p.read_bytes();ledger=(self.package/'source-manifest.json').read_bytes()
            try:
                p.write_bytes(old+b' ');self.rehash(name)
                with self.subTest(name=name),self.assertRaisesRegex(ValueError,'protected qualified input'):verify(self.package)
            finally:p.write_bytes(old);(self.package/'source-manifest.json').write_bytes(ledger)

    def test_historical174_and_rehashed_review_layout_draw_qualification_pins(self):
        proof=json.loads((self.package/'stock-hud-source.json').read_text(encoding='utf-8'));bad=copy.deepcopy(proof);bad['prior_manifest_text']+=' '
        with self.assertRaisesRegex(ValueError,'historical subject'):validate_proof(bad)
        for name in proof['records']:
            bad=copy.deepcopy(proof);text=bad['records'][name]['text']+' ';bad['records'][name]=dict(text=text,sha256=hashlib.sha256(text.encode('utf-8')).hexdigest())
            with self.subTest(record=name),self.assertRaisesRegex(ValueError,'Pinned accepted'):validate_proof(bad)
        bad=copy.deepcopy(proof);bad['arbitrary_runtime_override']=True
        with self.assertRaisesRegex(ValueError,'Incomplete stock/HUD source proof'):validate_proof(bad)

    def test_routine_rejects_artifacts_portrait_legacy_and_runtime_overrides(self):
        from scripts.scorpion_pipeline import run
        for values in(dict(icon_study=self.package.parent/'outside'),dict(icon_capture=self.package.parent/'old'),dict(portrait_study=self.package),dict(portrait_capture=self.package),dict(blend=self.package/'scorpion.blend'),dict(runtime_update=['ScorpionSpear.asm'])):
            args=SimpleNamespace(install_stage=None,**values)
            with self.subTest(values=values),patch.dict('os.environ',{'BLITZ_HEAVY_LOCK_HELD':'1'}),patch('scripts.scorpion_pipeline.PACKAGE',self.package),patch('scripts.scorpion_pipeline.subprocess.run')as launch,self.assertRaisesRegex(ValueError,'canonical source only'):run(args)
            launch.assert_not_called()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--package',type=Path,default=PACKAGE);a=p.parse_args();PACKAGE=a.package.resolve();unittest.main(argv=[__file__],verbosity=2)
