"""Six physical-kit controls, retaining the62-file predecessor history."""
import argparse,copy,json,shutil,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve();ROOT=HERE.parents[1] if HERE.parent.name=='tests' else HERE.parents[3];sys.path.insert(0,str(ROOT))
from scripts.rodman.kit_contract import guard,encode,inventory,select_source,digest,ADDITIONS,OVERLAYS
from scripts.rodman.signature_data import artifact_digest

PACKAGE=ROOT/'extra_characters/Rodman'


class RodmanKitDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if PACKAGE is None:raise AssertionError('First-stage package must be explicitly supplied; no skipped positive gate')
        current=json.loads((PACKAGE/'source-manifest.json').read_bytes())
        cls.visual=None
        cls.tilts=None
        cls.active_guard=staticmethod(guard)
        cls.active_select=staticmethod(select_source)
        if current.get('own_regular_A_tilts'):
            from scripts.rodman import tilt_public_adapters as adapter
            cls.tilts,cls.manifest=adapter.guard(PACKAGE)
            cls.visual=json.loads((PACKAGE/'visual-source.json').read_bytes())
            cls.records=json.loads((PACKAGE/'kit-source.json').read_bytes())
            cls.active_records=cls.tilts
            cls.active_guard=staticmethod(adapter.guard)
            cls.active_select=staticmethod(adapter.select_source)
        elif current.get('own_photo_visual_layer'):
            from scripts.rodman import visual_contract
            cls.visual,cls.manifest=visual_contract.guard(PACKAGE)
            cls.records=json.loads((PACKAGE/'kit-source.json').read_bytes())
            cls.active_records=cls.visual
            cls.active_guard=staticmethod(visual_contract.guard)
            cls.active_select=staticmethod(visual_contract.select_source)
        else:
            cls.records,cls.manifest=guard(PACKAGE)
            cls.active_records=cls.records

    def mutate(self,callback,pattern):
        with tempfile.TemporaryDirectory(prefix='rodman-kit-corruption-')as folder:
            package=Path(folder)/'package';shutil.copytree(PACKAGE,package);callback(package)
            if self.tilts:
                pattern='(protected59|source|Source|history|binding|manifest|proof|receipt|No such|Complete69|Actual|actual|Immutable)'
            elif self.visual:
                pattern='(protected predecessor RAW|Matched source/model/clip/ball|twenty-one-Action|immutable reviewed proof|protected qualified input|matched63|No such|source|binding|manifest|proof)'
            with self.assertRaisesRegex((ValueError,FileNotFoundError),pattern):self.active_guard(package)

    @staticmethod
    def rehash_manifest(package,name):
        path=package/'source-manifest.json';record=json.loads(path.read_bytes().decode('utf-8'))
        record['generated_files'][name]=artifact_digest(name,(package/name).read_bytes());path.write_bytes(encode(record))

    def test_complete62_preserves_exact54_history_all50_physical_inputs_and12_clips(self):
        actual=inventory(PACKAGE);self.assertEqual(len(ADDITIONS),8);self.assertEqual(len(OVERLAYS),4)
        if self.tilts:
            from scripts.rodman.tilt_public_adapters import verify_complete69
            verify_complete69(self,PACKAGE,self.tilts)
            historical=self.visual['predecessor62_RAW']
        elif self.visual:
            from scripts.rodman.visual_contract import OVERLAYS as visual_overlays
            self.assertEqual(len(actual),63)
            self.assertEqual(set(actual),set(self.visual['predecessor62_RAW'])|{'visual-source.json'})
            for name,h in self.visual['predecessor62_RAW'].items():
                if name not in visual_overlays:self.assertEqual(actual[name],h,name)
            self.assertEqual(self.visual['active_source_Actions'],21)
            self.assertEqual(len(visual_overlays),10)
            historical=self.visual['predecessor62_RAW']
        else:
            self.assertEqual(len(actual),62)
            self.assertEqual(set(actual),set(self.records['baseline54_RAW'])|ADDITIONS)
            historical=actual
        for name,h in self.records['baseline54_RAW'].items():
            if name not in OVERLAYS:self.assertEqual(historical[name],h,name)
        self.assertEqual(len(self.manifest['animations']),16 if self.tilts else 12)
        proof={n:json.loads(raw)for n,raw in self.records['proofs'].items()}
        self.assertEqual(len(proof['author']['preserved_actions']),8);self.assertEqual(len(proof['author']['new_actions']),5)
        self.assertEqual(proof['audit']['quarter_rows'],637);self.assertEqual(proof['audit']['hurt_rows_count'],7007)
        self.assertLessEqual(proof['audit']['maximum_actual_source_native_default'],2)
        self.assertTrue(proof['native_prospective']['prospective_only'])
        self.assertFalse(proof['native_prospective']['live_gameplay_verified'])

    def test_rehashed_protected_model_profile_runtime_native_pixels_and_config_fail_RAW(self):
        textures=sorted(n for n in self.records['baseline54_RAW']if n.startswith('textures/')and n.endswith('.png'))
        for name in('character.bin','profile.json','RodmanBasketball.asm','animations/PASS_GROUND.bin',textures[0],'config.yaml'):
            with self.subTest(name=name):
                def change(package,name=name):
                    path=package/name;raw=bytearray(path.read_bytes());raw[-1]^=1;path.write_bytes(raw);self.rehash_manifest(package,name)
                self.mutate(change,'protected qualified input RAW')

    def test_missing_or_rehashed_new_binary_cannot_become_source_authority(self):
        for name in sorted(ADDITIONS):
            with self.subTest(name=name,mode='missing'):
                self.mutate(lambda package,name=name:(package/name).unlink(),'(inventory|No such|proof|source|file)')
        for slot in('BOXOUT_GROUND','BOXOUT_AIR','JAB_1','JAB_2','JAB_3'):
            with self.subTest(slot=slot):
                def change(package,slot=slot):
                    name='animations/'+slot+'.bin';path=package/name;raw=bytearray(path.read_bytes());raw[-1]^=1;path.write_bytes(raw);self.rehash_manifest(package,name)
                self.mutate(change,'actual new source/native body')

    def test_rehashed_queue_timing_binding_flag_and_physical_event_corruption_fail(self):
        for name,before,after in(('RodmanKit.asm',b'lli t2,9',b'lli t2,8'),('kit_data.asm',b'0x58000001',b'0x58000000'),('main.asm',b'RodmanKitData.boxout_ground,0x1)',b'RodmanKitData.boxout_ground,0x0)')):
            with self.subTest(name=name):
                def change(package,name=name,before=before,after=after):
                    path=package/name;raw=path.read_bytes();self.assertIn(before,raw);path.write_bytes(raw.replace(before,after,1));self.rehash_manifest(package,name)
                self.mutate(change,'new runtime/event/binding/proof bytes')
        def markers(package):
            path=package/'animation_sources.json';record=json.loads(path.read_bytes().decode('utf-8'));record['bindings']['JAB_1']['loop']=True;path.write_bytes(encode(record));self.rehash_manifest(package,'animation_sources.json')
        self.mutate(markers,'new runtime/event/binding/proof bytes')

    def test_rehashed_immutable_source_audit_visual_native_and_historical_subject_fail(self):
        for key in self.records['proofs']:
            with self.subTest(proof=key):
                def change(package,key=key):
                    path=package/'kit-source.json';record=json.loads(path.read_bytes().decode('utf-8'));record['proofs'][key]+='\n';path.write_bytes(encode(record));self.rehash_manifest(package,'kit-source.json')
                self.mutate(change,'immutable reviewed proof')
        for field in('old_manifest_RAW','old_main_asm_RAW','old_bindings_RAW'):
            with self.subTest(field=field):
                def change(package,field=field):
                    path=package/'kit-source.json';record=json.loads(path.read_bytes().decode('utf-8'));record[field]+='\n';path.write_bytes(encode(record));self.rehash_manifest(package,'kit-source.json')
                self.mutate(change,'protected qualified input')

    def test_installed_selection_reads_only_canonical_proofs_and_rejects_external_override(self):
        with tempfile.TemporaryDirectory(prefix='rodman-kit-canonical-only-')as folder:
            package=Path(folder)/'package';shutil.copytree(PACKAGE,package);original=Path.read_bytes
            def no_ignored(path):
                if path.resolve().is_relative_to((ROOT/'artifacts').resolve()):raise AssertionError('Routine opened an ignored historical candidate/proof path: '+str(path))
                return original(path)
            with patch.object(Path,'read_bytes',no_ignored):
                source,records=self.active_select(package)
                self.assertEqual(source,package/'rodman.blend');self.assertEqual(records,self.active_records)
                for override in(Path('ignored-study'),ROOT/'artifacts/rodman/kit-20261127/source-v3'):
                    with self.assertRaisesRegex(ValueError,'rejects external source/study override'):
                        self.active_select(package,override)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--package',type=Path,required=True);args,other=parser.parse_known_args();PACKAGE=args.package.resolve()
    unittest.main(argv=[sys.argv[0],*other])
