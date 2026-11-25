"""Check the acquired CC0 mesh identity and native texture derivatives."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from PIL import Image
from scripts.achilles.obj_source import read_obj

ROOT=Path(__file__).resolve().parents[1]


class AchillesSourceTests(unittest.TestCase):
    def test_obj_reader_rejects_out_of_range_corner_indices(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'invalid.obj'
            path.write_text('v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 8\n')
            with self.assertRaises(ValueError):read_obj(path)

    def test_native_tiles_preserve_locked_source_identity_and_tmem_budget(self):
        package=ROOT/'extra_characters/Achilles'
        lock=json.loads((ROOT/'scripts/achilles/source-lock.json').read_text())
        report=json.loads((package/'textures/tiles.json').read_text())
        self.assertEqual(report['source_sha256'],lock['files']['texture.png']['sha256'])
        self.assertEqual(len(report['tiles']),16)
        for tile in report['tiles']:
            with Image.open(package/'textures'/tile['name']) as image:
                rgba=image.convert('RGBA')
                self.assertEqual(image.size,(32,32))
                self.assertLessEqual(image.width*image.height*2,4096)
                self.assertEqual(rgba.getchannel('A').getextrema(),(255,255))
                self.assertEqual(hashlib.sha256(rgba.tobytes()).hexdigest(),tile['rgba_sha256'])

    def test_acquired_obj_counts_and_uvs_when_raw_source_is_present(self):
        path=ROOT/'artifacts/achilles/source/mesh.obj'
        if not path.exists():self.skipTest('Raw CC0 source intentionally outside Git; run fetch_sources.py')
        lock=json.loads((ROOT/'scripts/achilles/source-lock.json').read_text())
        source=read_obj(path)
        self.assertEqual(source['sha256'],lock['files']['mesh.obj']['sha256'])
        self.assertEqual(len(source['vertices']),2768)
        self.assertEqual(len(source['faces']),4848)
        self.assertTrue(all(uv is not None for f in source['faces'] for vi,uv in f['corners']))


if __name__=='__main__':unittest.main()
