"""Check the actual pinned Riot mesh reader and native owner coverage."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from scripts.drmundo.skn import read_skn,owner

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'artifacts/drmundo/source/drmundo_base.skn'


class SourceReaderTests(unittest.TestCase):
    @unittest.skipUnless(SOURCE.exists(),'Requires pinned local Riot source')
    def test_pinned_source_ranges_weights_and_owner_coverage(self):
        lock=json.loads((ROOT/'scripts/drmundo/source-lock.json').read_text())
        self.assertEqual(hashlib.sha256(SOURCE.read_bytes()).hexdigest(),lock['files'][SOURCE.name]['sha256'])
        ranges,vertices,indices=read_skn(SOURCE)
        self.assertEqual((len(ranges),len(vertices),len(indices)),(14,16153,72156))
        self.assertEqual([r.name for r in ranges[:4]],['BodyNormal','Body','Tongue','Weapon'])
        for r in ranges:
            if r.name not in ('BodyNormal','Body','Weapon','Bag'):continue
            for v in vertices[r.first_vertex:r.first_vertex+r.vertex_count]:
                for bone,weight in zip(v.bones,v.weights):
                    if weight>1e-6:self.assertIsInstance(owner(bone),str)

    def test_rejects_wrong_version_or_truncated_input(self):
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/'bad.skn';path.write_bytes(bytes(72))
            with self.assertRaisesRegex(ValueError,'SKN4.1'):read_skn(path)
            path.write_bytes(bytes.fromhex('3322110004000100')+bytes(64))
            with self.assertRaisesRegex(ValueError,'range count'):read_skn(path)


if __name__=='__main__':unittest.main()
