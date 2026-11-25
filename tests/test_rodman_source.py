"""Source identity and bounded decoder evidence, separate from gameplay checks."""
import hashlib
import json
from pathlib import Path
import unittest
from PIL import Image
from scripts.rodman.decode_heads import decode

ROOT=Path(__file__).resolve().parents[1]


class RodmanSourceTests(unittest.TestCase):
    def test_decoder_rejects_unpinned_or_truncated_input(self):
        for data in (b'',b'not an IMG',bytes(177064)):
            with self.assertRaises(ValueError):decode(data)

    def test_preserved_head_pixels_and_dimensions_match_the_source_manifest(self):
        folder=ROOT/'extra_characters/Rodman/textures'
        report=json.loads((folder/'head-source.json').read_text())
        self.assertEqual(len(report['records']),25)
        for name,record in report['records'].items():
            with Image.open(folder/'head_reference'/f'{name}.png') as image:
                self.assertEqual(image.size,(record['width'],record['height']))
                self.assertEqual(hashlib.sha256(image.convert('RGBA').tobytes()).hexdigest(),record['rgba_sha256'])
        for name in ('head_front','head_side','head_back','jersey_front','jersey_back'):
            with Image.open(folder/f'{name}.png') as image:
                self.assertEqual(image.size,(32,64))
                self.assertEqual(image.convert('RGBA').getchannel('A').getextrema(),(255,255))


if __name__=='__main__':unittest.main()
