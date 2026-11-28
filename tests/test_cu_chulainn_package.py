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
from scripts.cu_chulainn_pipeline import install,OUTPUTS
from scripts.cu_chulainn.signature_data import artifact_digest,SLOTS
from scripts.cu_chulainn.native_audit import display_triangles,coverage

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=ROOT/'extra_characters/CuChulainn'


@unittest.skipUnless((PACKAGE/'source-manifest.json').is_file(),'Requires reviewed matched signature install')
class CuChulainnExportTests(unittest.TestCase):
    def test_source_and_complete_native_export_set_are_matched(self):
        if (PACKAGE/'hurley-source.json').is_file():
            from scripts.cu_chulainn.hurley_public_adapters import assert_complete_matched_source
            return assert_complete_matched_source(self,PACKAGE)
        report=json.loads((PACKAGE/'export-manifest.json').read_text())
        self.assertEqual(set(report['files']),set(OUTPUTS))
        for name,entry in report['files'].items():
            data=(PACKAGE/name).read_bytes()
            if not name.endswith(('.asm','.json','.txt')):self.assertEqual(len(data),entry['bytes'])
            self.assertEqual(artifact_digest(name,data),entry['sha256'])
        self.assertEqual(hashlib.sha256((PACKAGE/'cu_chulainn.blend').read_bytes()).hexdigest(),report['blend_sha256'])
        self.assertEqual(set(report['animations']),{'IDLE',*SLOTS})

    def test_native_contract_and_internal_chains_remain_valid(self):
        profile=load_profile(PACKAGE/'profile.json')
        self.assertEqual(profile['engine']['descriptor_joint_count'],26)
        for name in ('main','character'):
            data=(PACKAGE/f'{name}.bin').read_bytes()
            fields=chain(data,profile['donor'][name]['table_head'])
            self.assertEqual(len(fields),len(set(fields)))
            self.assertTrue(all(0<=field<len(data)-3 for field in fields))

    def test_actor_lineage_and_actual_native_vehicle_geometry_coverage_are_preserved(self):
        report=json.loads((PACKAGE/'export-manifest.json').read_text())
        lock=json.loads((ROOT/'scripts/cu_chulainn/prop-source-lock.json').read_text())['preserved_warrior_baseline']
        self.assertEqual(report['original_model_sha256'],lock['character.bin']['sha256'])
        self.assertEqual(report['original_scene_sha256'],lock['cu_chulainn.blend']['sha256'])
        self.assertEqual(report['original_idle_sha256'],lock['animations/IDLE.bin']['sha256'])
        self.assertEqual(report['original_actor_triangles'],1416)
        if 'visual_revision' in report:
            visual=report['visual_revision']
            self.assertTrue(visual['authored_redesign_proof_passed'])
            self.assertTrue(visual['all_native_actions_markers_rig_profile_functional_props_exact'])
            self.assertEqual(report['actor_base_model_sha256'],visual['redesigned_base_model_sha256'])
            self.assertEqual(report['actor_base_triangles'],visual['base_triangles'])
            self.assertNotEqual(report['actor_base_model_sha256'],report['original_model_sha256'])
            if 'native_shading' in visual:
                proof=report['native_vertex_color_proof']
                self.assertTrue(proof['all_native_positions_and_corner_rgba_exact'])
                self.assertEqual(proof['source_triangles'],report['actor_base_triangles'])
                self.assertEqual(proof['actual_decoded_triangles'],proof['source_triangles'])
            for name,sha in visual['action_sha256'].items():
                slot=name.removeprefix('CUCHULAINN_')
                self.assertEqual(hashlib.sha256((PACKAGE/'animations'/(slot+'.bin')).read_bytes()).hexdigest(),sha)
        profile=load_profile(PACKAGE/'profile.json');data=(PACKAGE/'character.bin').read_bytes();props=report['props']
        self.assertLess(len(data),256000);self.assertLessEqual(props['vehicle']['body_maximum_outside_native'],0)
        for index in range(3):
            triangles=display_triangles(data,props['variants']['vehicle_'+str(index)]['display'],head=profile['donor']['character']['table_head'])
            points=[p for t in triangles for p,c in t]
            self.assertLessEqual(coverage(points,[(center,radius) for joint,center,radius in props['vehicle']['body_hitboxes']]),0)
        self.assertGreaterEqual(props['vehicle']['actual_floor_min'],-1)
        self.assertLess(props['vehicle']['maximum_body_front_native'],props['vehicle']['minimum_sweetspot_center_forward_native']-20)
        self.assertTrue(report['signature_moves_implemented_offline']);self.assertFalse(report['live_gameplay_verified'])

    def test_rendered_stock_obeys_native_ci4_color_budget(self):
        with Image.open(PACKAGE/'stock_icon_0.png') as source:
            stock=source.convert('RGBA');self.assertEqual(stock.size,(8,10))
            colors={_rgba5551(*pixel)|1 for pixel in stock.get_flattened_data() if pixel[3]>=128}
            self.assertLessEqual(len(colors),15);self.assertGreater(len(colors),1)

    def test_reviewed_visual_identity_matches_the_installed_source(self):
        if (PACKAGE/'hurley-source.json').is_file():
            from scripts.cu_chulainn.hurley_public_adapters import assert_reviewed_visual_identity
            return assert_reviewed_visual_identity(self,PACKAGE)
        report=json.loads((PACKAGE/'export-manifest.json').read_text())
        if 'visual_revision' not in report:self.skipTest('Historical signature baseline predates the visual redesign')
        review=json.loads((PACKAGE/'visual-review.json').read_text())
        self.assertEqual(review['source_blend_sha256'],report['blend_sha256'])
        self.assertEqual(review['model_sha256'],report['model_sha256'])
        self.assertTrue(review['source_front_side_and_poses_reviewed'])
        self.assertTrue(review['actual_native_depth_buffer_reviewed'])
        for name,entry in review['identity'].items():
            data=(PACKAGE/name).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(),entry['sha256'])
            with Image.open(PACKAGE/name) as image:self.assertEqual(list(image.size),entry['dimensions'])


class CuChulainnInstallTests(unittest.TestCase):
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
            with patch('scripts.cu_chulainn_pipeline.os.replace',side_effect=replace):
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
