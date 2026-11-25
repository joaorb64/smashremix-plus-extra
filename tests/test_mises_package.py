"""Matched native output, actual visual-prop ownership and safe installation."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image

from scripts.blitz_humanoid.profile import load_profile,chain
from smashremix_extra.character.hud_icons import _rgba5551
from scripts.mises_pipeline import install,OUTPUTS
from scripts.mises.nose import nose_geometry

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=ROOT/'extra_characters/Mises'


class MisesHeadTests(unittest.TestCase):
    def test_nose_has_short_projection_and_finite_blunt_tip(self):
        points,triangles=nose_geometry((0,0,0))
        self.assertGreaterEqual(min(point[1] for point in points),-.145)
        tip=[point for point in points if point[1]<-.13]
        self.assertGreaterEqual(max(p[0] for p in tip)-min(p[0] for p in tip),.025)
        self.assertGreaterEqual(max(p[2] for p in tip)-min(p[2] for p in tip),.012)
        self.assertTrue(all(len(set(triangle))==3 for triangle in triangles))


@unittest.skipUnless((PACKAGE/'export-manifest.json').is_file(),'Requires Mises first export')
class MisesExportTests(unittest.TestCase):
    def test_source_and_complete_native_export_set_are_matched(self):
        report=json.loads((PACKAGE/'export-manifest.json').read_text())
        self.assertEqual(set(report['files']),set(OUTPUTS))
        for name,entry in report['files'].items():
            data=(PACKAGE/name).read_bytes()
            self.assertEqual(len(data),entry['bytes'])
            self.assertEqual(hashlib.sha256(data).hexdigest(),entry['sha256'])
        self.assertEqual(hashlib.sha256((PACKAGE/'mises.blend').read_bytes()).hexdigest(),report['source_blend_sha256'])
        self.assertNotIn('packed_triangles',report['model'])

    def test_native_contract_and_internal_chains_remain_valid(self):
        profile=load_profile(PACKAGE/'profile.json')
        self.assertEqual(profile['engine']['descriptor_joint_count'],26)
        for name in ('main','character'):
            data=(PACKAGE/f'{name}.bin').read_bytes()
            fields=chain(data,profile['donor'][name]['table_head'])
            self.assertEqual(len(fields),len(set(fields)))
            self.assertTrue(all(0<=field<len(data)-3 for field in fields))

    def test_actual_export_has_original_book_on_intended_native_joint(self):
        report=json.loads((PACKAGE/'export-manifest.json').read_text())
        expected={'book':'hand.L'}
        self.assertEqual(set(report['visual_props']),set(expected))
        for name,joint in expected.items():
            self.assertEqual(report['visual_props'][name]['joint'],joint)
            self.assertGreater(report['visual_props'][name]['triangles'],20)
        self.assertEqual(report['model_source_kind'],'original portrait-referenced suited figure')
        self.assertEqual(report['custom_moves'],'pending')
        self.assertFalse(report['photograph_mapped_to_face'])

    def test_rendered_stock_obeys_native_ci4_color_budget(self):
        with Image.open(PACKAGE/'stock_icon_0.png') as source:
            stock=source.convert('RGBA');self.assertEqual(stock.size,(8,10))
            colors={_rgba5551(*pixel)|1 for pixel in stock.get_flattened_data() if pixel[3]>=128}
            self.assertLessEqual(len(colors),15);self.assertGreater(len(colors),1)


class MisesInstallTests(unittest.TestCase):
    def fixture(self,folder):
        stage,package=folder/'stage',folder/'package';records={}
        for name in OUTPUTS:
            for base,data in ((stage,b'new:'+name.encode()),(package,b'old:'+name.encode())):
                path=base/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
            data=(stage/name).read_bytes();records[name]=dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
        report=dict(files=records,model=dict(triangles=2,packed_triangles=[{'large':'vertex evidence'}]))
        (stage/'report.json').write_text(json.dumps(report))
        (package/'export-manifest.json').write_text('{"old":"manifest"}')
        return stage,package

    def test_corrupt_staged_binary_cannot_replace_active_package(self):
        with tempfile.TemporaryDirectory() as temporary:
            stage,package=self.fixture(Path(temporary))
            expected={name:(package/name).read_bytes() for name in OUTPUTS}
            (stage/'character.bin').write_bytes(b'corrupt')
            with self.assertRaisesRegex(ValueError,'hash mismatch'):install(stage,package)
            self.assertEqual({name:(package/name).read_bytes() for name in OUTPUTS},expected)

    def test_partial_replacement_failure_rolls_back_every_binary(self):
        with tempfile.TemporaryDirectory() as temporary:
            stage,package=self.fixture(Path(temporary));expected={name:(package/name).read_bytes() for name in OUTPUTS}
            import os
            original=os.replace;calls=0
            def replace(source,destination):
                nonlocal calls
                calls+=1
                if calls==2:raise OSError('simulated interrupted install')
                original(source,destination)
            with patch('scripts.mises_pipeline.os.replace',side_effect=replace):
                with self.assertRaisesRegex(OSError,'interrupted'):install(stage,package)
            self.assertEqual({name:(package/name).read_bytes() for name in OUTPUTS},expected)
            self.assertEqual(json.loads((package/'export-manifest.json').read_text()),{'old':'manifest'})
            self.assertFalse(list(package.rglob('*.installing')))

    def test_commit_manifest_is_compact_and_staging_keeps_vertex_evidence(self):
        with tempfile.TemporaryDirectory() as temporary:
            stage,package=self.fixture(Path(temporary));install(stage,package)
            self.assertIn('packed_triangles',json.loads((stage/'report.json').read_text())['model'])
            compact=json.loads((package/'export-manifest.json').read_text())
            self.assertNotIn('packed_triangles',compact['model'])
            self.assertEqual(compact['model']['triangles'],2)
            for name in OUTPUTS:self.assertEqual((package/name).read_bytes(),(stage/name).read_bytes())


if __name__=='__main__':unittest.main()
