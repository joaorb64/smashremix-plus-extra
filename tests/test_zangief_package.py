"""Source provenance and matched native output integrity for Zangief."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from scripts.blitz_humanoid.profile import load_profile,chain
from scripts.zangief.obj_source import read_obj
from scripts.zangief_pipeline import install,OUTPUTS
from PIL import Image
from smashremix_extra.character.hud_icons import _rgba5551

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=ROOT/'extra_characters/Zangief'


class ZangiefSourceTests(unittest.TestCase):
    def test_obj_keeps_corner_uvs_and_triangulates_a_source_quad(self):
        with tempfile.TemporaryDirectory() as temporary:
            source=Path(temporary)/'source.obj'
            source.write_text('v 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\nvt 0 0\nvt 1 0\nvt 1 1\nvt 0 1\nusemtl skin\nf -4/1 -3/2 -2/3 -1/4\n')
            result=read_obj(source)
            self.assertEqual(len(result['faces']),2)
            self.assertEqual(result['faces'][1]['corners'],((0,0),(2,2),(3,3)))
            self.assertEqual(result['faces'][0]['material'],'skin')

    def test_actual_source_matches_pinned_archive_member(self):
        lock=json.loads((ROOT/'scripts/zangief/source-lock.json').read_text())
        path=ROOT/'artifacts/zangief/source/cadnav.com_model/GameCharacter_A1017425/ZANGIEF.obj'
        if not path.exists():self.skipTest('Acquired source remains local, outside Git')
        result=read_obj(path)
        self.assertEqual(result['sha256'],lock['files']['cadnav.com_model/GameCharacter_A1017425/ZANGIEF.obj']['sha256'])
        self.assertEqual(len(result['vertices']),9290)
        self.assertEqual(len(result['faces']),14526)
        self.assertTrue(all(uv is not None for face in result['faces'] for v,uv in face['corners']))


@unittest.skipUnless((PACKAGE/'export-manifest.json').is_file(),'Requires Zangief first export')
class ZangiefExportTests(unittest.TestCase):
    def test_rendered_stock_fits_native_ci4_palette(self):
        with Image.open(PACKAGE/'stock_icon_0.png') as source:
            stock=source.convert('RGBA')
            self.assertEqual(stock.size,(8,10))
            colors={_rgba5551(*pixel)|1 for pixel in stock.get_flattened_data() if pixel[3]>=128}
            self.assertLessEqual(len(colors),15)
            self.assertGreater(len(colors),1)

    def test_authored_source_and_complete_output_set_match_manifest(self):
        report=json.loads((PACKAGE/'export-manifest.json').read_text())
        expected=set(OUTPUTS)
        if (PACKAGE/'ground-kit-source.json').is_file():
            from scripts.zangief.ground_kit_contract import guard,ADDITIONS
            proof,matched=guard(PACKAGE)
            self.assertEqual(report,matched)
            self.assertEqual(len(proof['all17_Actions']),17)
            self.assertEqual(len(proof['animations']),17)
            expected|={'main.asm','animation_sources.json'}|ADDITIONS
        self.assertEqual(set(report['files']),expected)
        for name,entry in report['files'].items():
            data=(PACKAGE/name).read_bytes()
            if name.endswith('.asm'):data=data.replace(b'\r\n',b'\n')
            self.assertEqual(len(data),entry['bytes'])
            self.assertEqual(hashlib.sha256(data).hexdigest(),entry['sha256'])
        self.assertEqual(hashlib.sha256((PACKAGE/'zangief.blend').read_bytes()).hexdigest(),report['source_blend_sha256'])
        self.assertEqual(report['signature_spd_lariat'],'implemented_offline_runtime_unverified')
        self.assertEqual(report['model_source_kind'],'acquired CadNav mesh, reduced and fitted')
        if (PACKAGE/'ground-kit-source.json').is_file():
            from scripts.zangief.ground_kit_contract import encode,record
            for name in ('character.bin','profile.json','animations/TILT_F.bin','main.asm','animation_sources.json'):
                with self.subTest(rehashed_physical_input=name),tempfile.TemporaryDirectory() as temporary:
                    copied=Path(temporary)/'package';shutil.copytree(PACKAGE,copied)
                    path=copied/name
                    self.assertTrue(path.is_file(),name)
                    path.write_bytes(path.read_bytes()+b' ')
                    forged=json.loads((copied/'export-manifest.json').read_bytes())
                    forged['files'][name]=record(name,path.read_bytes())
                    (copied/'export-manifest.json').write_bytes(encode(forged))
                    with self.assertRaises(ValueError):guard(copied)
            for field in ('all17_Actions','predecessor_export_manifest_RAW','accepted_full_tilt_review_RAW'):
                with self.subTest(rehashed_source_proof=field),tempfile.TemporaryDirectory() as temporary:
                    copied=Path(temporary)/'package';shutil.copytree(PACKAGE,copied)
                    forged=json.loads((copied/'ground-kit-source.json').read_bytes())
                    if field=='all17_Actions':
                        key=next(iter(forged[field]));forged[field][key]='0'*64
                    else:forged[field]+=' '
                    (copied/'ground-kit-source.json').write_bytes(encode(forged))
                    current=json.loads((copied/'export-manifest.json').read_bytes())
                    current['files']['ground-kit-source.json']=record('ground-kit-source.json',(copied/'ground-kit-source.json').read_bytes())
                    (copied/'export-manifest.json').write_bytes(encode(current))
                    with self.assertRaises(ValueError):guard(copied)

    def test_native_contract_and_internal_chains_are_valid(self):
        profile=load_profile(PACKAGE/'profile.json')
        self.assertEqual(profile['engine']['descriptor_joint_count'],26)
        for name in ('main','character'):
            data=(PACKAGE/f'{name}.bin').read_bytes();fields=chain(data,profile['donor'][name]['table_head'])
            self.assertEqual(len(fields),len(set(fields)))
            self.assertTrue(all(0<=field<len(data)-3 for field in fields))


class ZangiefInstallTests(unittest.TestCase):
    def test_bad_staged_output_cannot_replace_the_active_pair(self):
        with tempfile.TemporaryDirectory() as temporary:
            stage,package=Path(temporary)/'stage',Path(temporary)/'package'
            records={}
            for name in OUTPUTS:
                for base,data in ((stage,b'new:'+name.encode()),(package,b'old:'+name.encode())):
                    path=base/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
                data=(stage/name).read_bytes();records[name]=dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
            (stage/'report.json').write_text(json.dumps(dict(files=records)))
            expected={name:(package/name).read_bytes() for name in OUTPUTS}
            (stage/'character.bin').write_bytes(b'bad')
            with self.assertRaises(ValueError):install(stage,package)
            self.assertEqual({name:(package/name).read_bytes() for name in OUTPUTS},expected)


if __name__=='__main__':unittest.main()
