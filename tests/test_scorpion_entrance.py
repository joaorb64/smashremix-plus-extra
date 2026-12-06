"""Six real181-file source/preservation/format corruption controls."""
import argparse,copy,hashlib,json,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.scorpion.spear_damage_contract import real_predecessor
from scripts.scorpion.source_contract import PACKAGE,sha,content_sha
from scripts.scorpion.verify_specials import verify,logical_bytes
from scripts.scorpion.entrance_contract import baseline_subject,validate_proof,OVERLAYS,RECORD_SHA,NATIVE_SHA,PROOF_FILE,SOURCE_SHA
from scripts.scorpion.entrance_moves import integration,binding
from scripts.scorpion.entrance_data import ENTRY,NATIVE_FLAGS
from scripts.scorpion.entrance_native16 import split_body


def write_json(path,value):path.write_bytes((json.dumps(value,indent=2)+'\n').encode('utf-8'))


class ScorpionEntranceSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m=verify(PACKAGE)
        if not m.get('own_grounded_entry'):raise unittest.SkipTest('Reviewed entry set not installed/staged')
        cls.temp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.temp.cleanup);cls.package=Path(cls.temp.name)/'Scorpion'
        for n in set(m['matched_outputs'])|set(m['reference_files'])|{'source-manifest.json'}:
            target=cls.package/n;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(PACKAGE/n,target)

    def rehash(self,name):
        m=json.loads((self.package/'source-manifest.json').read_text(encoding='utf-8'));group='matched_outputs'if name in m['matched_outputs']else'reference_files';m[group][name].update(sha256=content_sha(self.package/name),raw_stage_sha256=sha(self.package/name),bytes=len(logical_bytes(self.package/name)))
        if name.startswith('animations/'):m['animations'][Path(name).stem]['sha256']=sha(self.package/name)
        if name in m['runtime_sources']:m['runtime_sources'][name]=content_sha(self.package/name)
        write_json(self.package/'source-manifest.json',m)

    def test_complete181_preserves173_raw59_actions56_native_clips(self):
        m=verify(self.package,stage=True);proof,prior=baseline_subject(self.package,m);a=json.loads(proof['records']['authoring']['text']);inputs=json.loads(proof['records']['qualified_inputs']['text'])
        self.assertEqual((len(m['matched_outputs'])+1,len(m['reference_files']),len(m['animations'])),(101,80,58));self.assertEqual((len(a['preserved_actions']),len(a['new_action_fingerprints'])),(59,2));self.assertEqual(len(set(inputs)-OVERLAYS),173);self.assertEqual(sha(self.package/'scorpion.blend'),SOURCE_SHA)
        for n in set(inputs)-OVERLAYS:self.assertEqual(sha(real_predecessor(self.package)/n),inputs[n],n)
        for s,row in prior['animations'].items():self.assertEqual(m['animations'][s],row);self.assertEqual(sha(self.package/'animations'/f'{s}.bin'),row['sha256'])

    def test_exact_four_parameter_rows_native16_neutral_root_quiet_events(self):
        proof,prior=baseline_subject(self.package);text=integration();self.assertEqual((self.package/'ScorpionEntrance.asm').read_bytes(),text);self.assertEqual(text.count(b'Character.edit_action_parameters('),4);self.assertEqual(text.count(b'Moveset.SET_FLAG(2)'),1)
        for forbidden in(b'Character.edit_action(',b'Moveset.VOICE(',b'Moveset.HITBOX(',b'entry_action,',b'SET_ARMOR',b'0x8010356C'):self.assertNotIn(forbidden,text)
        self.assertIn(b'Moveset.AFTER(1)',text);self.assertIn(b'j 0x8013DD68',text)
        # Assemble the actual generated scope and resolve its externally
        # referenced function pointer. A namespace alone is not a BASS label.
        header=('arch n64.cpu\nendian msb\norigin 0\nbase 0x81740000\n'
                'constant r0(0)\nconstant t0(8)\nconstant t1(9)\nconstant t2(10)\n'
                'constant s0(16)\nconstant s1(17)\nscope Character {\nscope id {\n'
                'constant SCORPION(0x4D)\n}\n}\n').encode('ascii')
        scope=text.split(b'    OS.align(4)',1)[0]+b'}\ndw ScorpionEntrance.begin_\n'
        with tempfile.TemporaryDirectory()as folder:
            folder=Path(folder)
            for valid in(True,False):
                source=folder/('valid.asm'if valid else'missing-label.asm');binary=source.with_suffix('.bin')
                program=scope if valid else scope.replace(b'scope begin_: {',b'scope begin_ {')
                source.write_bytes(header+program)
                result=subprocess.run([str(ROOT/'smashremix/assembler/bass.exe'),'-o',str(binary),str(source)],cwd=ROOT,capture_output=True,timeout=15,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                if valid:
                    self.assertEqual(result.returncode,0,(result.stdout+result.stderr).decode(errors='replace'))
                    self.assertEqual(int.from_bytes(binary.read_bytes()[-4:],'big'),0x81740000)
                else:
                    self.assertNotEqual(result.returncode,0)
                    self.assertIn(b'unrecognized variable: ScorpionEntrance.begin_',result.stdout+result.stderr)
        for slot,row in ENTRY.items():
            path=self.package/'animations'/f'{slot}.bin';self.assertEqual(sha(path),NATIVE_SHA[slot]);tracks=split_body(path.read_bytes(),bytes.fromhex(proof['strict_body_hex'][slot]),row['duration_ticks']);self.assertEqual(len(tracks),26);self.assertEqual(binding(slot)['native_flags'],NATIVE_FLAGS)

    def test_rehashed_new_source_bins_runtime_and_missing_clip_fail_closed(self):
        for n in('scorpion.blend','main.asm','ScorpionEntrance.asm',PROOF_FILE,*(f'animations/{s}.bin'for s in ENTRY)):
            path=self.package/n;old=path.read_bytes();ledger=(self.package/'source-manifest.json').read_bytes()
            try:
                with self.subTest(name=n):
                    path.write_bytes(old+b' ');self.rehash(n)
                    with self.assertRaises(ValueError):verify(self.package)
            finally:path.write_bytes(old);(self.package/'source-manifest.json').write_bytes(ledger)
        path=self.package/'animations/ENTRY_START.bin';old=path.read_bytes()
        try:
            path.unlink()
            with self.assertRaises((ValueError,FileNotFoundError)):verify(self.package)
        finally:path.write_bytes(old)

    def test_rehashed_old_body_profile_runtime_config_voice_UI_and_clips_fail_closed(self):
        for n in('character.bin','profile.json','config.yaml','ScorpionSpear.asm','ScorpionSpecial.asm','menus_data.asm','sounds/get_over_here.wav','portrait.png','stock_icon_0.png','hud.png','animations/IDLE.bin','animations/NSP_GROUND.bin','menu-source.json'):
            path=self.package/n;old=path.read_bytes();ledger=(self.package/'source-manifest.json').read_bytes()
            try:
                with self.subTest(name=n):
                    path.write_bytes(old+b' ');self.rehash(n)
                    with self.assertRaisesRegex(ValueError,'protected qualified input'):verify(self.package)
            finally:path.write_bytes(old);(self.package/'source-manifest.json').write_bytes(ledger)

    def test_pinned184_historical_geometry_root_native_and_visual_proofs(self):
        proof=json.loads((self.package/PROOF_FILE).read_text(encoding='utf-8'))
        for field in('prior_manifest_text','prior_main_text','prior_bindings_text'):
            bad=copy.deepcopy(proof);bad[field]+=' '
            with self.subTest(field=field),self.assertRaises(ValueError):validate_proof(bad)
        for name in RECORD_SHA:
            bad=copy.deepcopy(proof);text=bad['records'][name]['text']+' ';bad['records'][name]=dict(text=text,sha256=hashlib.sha256(text.encode('utf-8')).hexdigest())
            with self.subTest(record=name),self.assertRaisesRegex(ValueError,'Pinned reviewed'):validate_proof(bad)
        bad=copy.deepcopy(proof);bad['strict_body_hex']['ENTRY_START']='0000'+bad['strict_body_hex']['ENTRY_START'][4:]
        with self.assertRaises(ValueError):validate_proof(bad)
        documentary=copy.deepcopy(proof);documentary['transaction_fixture_note']='Only a documentary transaction replacement; no source/resource change';validate_proof(documentary)

    def test_routine_rejects_external_and_legacy_overrides_before_Blender(self):
        from scripts.scorpion_pipeline import run
        for values in(dict(entry_study=self.package.parent/'outside'),dict(entry_capture=self.package),dict(icon_study=self.package),dict(menu_study=self.package),dict(blend=self.package/'scorpion.blend'),dict(runtime_update=['ScorpionSpear.asm'])):
            args=SimpleNamespace(install_stage=None,**values)
            with self.subTest(values=values),patch.dict('os.environ',{'BLITZ_HEAVY_LOCK_HELD':'1'}),patch('scripts.scorpion_pipeline.PACKAGE',self.package),patch('scripts.scorpion_pipeline.subprocess.run')as launch,self.assertRaisesRegex(ValueError,'canonical source only'):run(args)
            launch.assert_not_called()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--package',type=Path,default=PACKAGE);args=p.parse_args();PACKAGE=args.package.resolve();unittest.main(argv=[__file__],verbosity=2)
