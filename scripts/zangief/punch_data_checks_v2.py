"""Two actual51 data gates, selected explicitly by the new public builder.

These cases are not added to old43 discovery and have no skip path.
"""
from pathlib import Path
import json,shutil,tempfile,unittest
from scripts.zangief import punch_contract_v2 as C
from scripts.zangief.punch_data import PUNCHES
ROOT=Path(__file__).resolve().parents[2];PACKAGE=ROOT/'extra_characters/Zangief'


class ZangiefPunchDataTests(unittest.TestCase):
    def test_01_complete51_all23_source_and_protected39_contract(self):
        proof,raw=C.guard(PACKAGE)
        self.assertEqual((len(raw),len(proof['all23_Actions']),len(proof['animations'])),(51,23,23))
        self.assertEqual(set(raw),set(proof['predecessor43_RAW'])|C.ADDITIONS)
        self.assertEqual({n:raw[n]for n in proof['predecessor43_RAW']if n not in C.OVERLAYS},{n:h for n,h in proof['predecessor43_RAW'].items()if n not in C.OVERLAYS})
        self.assertEqual((PACKAGE/'jab_data.asm').read_bytes(),C.commands(proof))
        for slot,row in proof['animations'].items():self.assertEqual(C.sha(PACKAGE/'animations'/(slot+'.bin')),row['sha256'])

    def test_02_rehashed_new_old_resources_and_provenance_cannot_rebind(self):
        C.guard(PACKAGE)
        for name in('animations/JAB_1.bin','animations/RAPID_LOOP.bin','jab_data.asm','character.bin','main.bin','ground-kit-source.json'):
            with self.subTest(name=name),tempfile.TemporaryDirectory()as tmp:
                package=Path(tmp)/'package';shutil.copytree(PACKAGE,package);path=package/name;path.write_bytes(path.read_bytes()+b' ');manifest=C.read(package/'export-manifest.json');manifest['files'][name]=C.G.record(name,path.read_bytes());(package/'export-manifest.json').write_bytes(C.encode(manifest))
                with self.assertRaises(ValueError):C.guard(package)
        for key in('source_export_RAW','native_proof_RAW','ground_source_RAW','accepted_review_RAW'):
            with self.subTest(key=key),tempfile.TemporaryDirectory()as tmp:
                package=Path(tmp)/'package';shutil.copytree(PACKAGE,package);proof=C.read(package/'jab-source.json');proof[key]+=' ';(package/'jab-source.json').write_bytes(C.encode(proof));manifest=C.read(package/'export-manifest.json');manifest['files']['jab-source.json']=C.G.record('jab-source.json',(package/'jab-source.json').read_bytes());(package/'export-manifest.json').write_bytes(C.encode(manifest))
                with self.assertRaises(ValueError):C.guard(package)
