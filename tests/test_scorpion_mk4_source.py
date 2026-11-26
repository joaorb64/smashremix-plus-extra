"""Independent real-source pixel and native display/load integrity checks."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import struct
import unittest
from PIL import Image

from scripts.scorpion.mk4_source import read_source,OBJ_SHA,MTL_SHA
from scripts.blitz_humanoid.profile import chain,target

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=ROOT/'extra_characters/Scorpion'


class ScorpionMK4SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=json.loads((PACKAGE/'source-manifest.json').read_text())
        cls.textures=json.loads((PACKAGE/'textures/mk4/textures.json').read_text())
        cls.profile=json.loads((PACKAGE/'profile.json').read_text())
        cls.model=(PACKAGE/'character.bin').read_bytes()

    def test_selected_original_mesh_and_inputs_are_pinned_without_alt_models(self):
        source=read_source(PACKAGE/'source/mk4')
        self.assertEqual(len(source['vertices']),417)
        self.assertEqual(len(source['faces']),621)
        self.assertEqual(len(source['maps']),24)
        files=set(p.name for p in (PACKAGE/'source/mk4').iterdir())
        self.assertEqual(files,{'Scorpion.obj','Scorpion.mtl',*(p.name for p in source['maps'].values())})
        for name,expected in self.manifest['source_assets'].items():
            self.assertEqual(hashlib.sha256((PACKAGE/name).read_bytes()).hexdigest(),expected,name)

    def test_native_tiles_reconstruct_every_original_diffuse_pixel_without_resize(self):
        groups=defaultdict(list)
        for tile in self.textures['tiles']:groups[tile['source']].append(tile)
        self.assertEqual(len(groups),24)
        for filename,tiles in groups.items():
            with Image.open(PACKAGE/'source/mk4'/filename) as image:original=image.convert('RGBA')
            restored=Image.new('RGBA',original.size)
            self.assertEqual([(t['top'],t['bottom']) for t in tiles],
                             [(0,min(32,original.height)),*(([(32,original.height)]) if original.height>32 else [])]
                             if original.width>32 else [(0,original.height)])
            for tile in tiles:
                with Image.open(PACKAGE/'textures/mk4'/tile['file']) as image:native=image.convert('RGBA')
                self.assertEqual(native.size,tuple(tile['native_size']))
                self.assertLessEqual(native.width*native.height*2,4096)
                self.assertEqual(hashlib.sha256(native.tobytes()).hexdigest(),tile['rgba_sha256'])
                restored.paste(native.crop((0,0,original.width,native.height)),(0,tile['top']))
            self.assertEqual(restored.tobytes(),original.tobytes(),filename)

    def test_every_exported_native_diffuse_matches_real_pixels_and_is_loaded(self):
        loaded=set()
        relocations=set(chain(self.model,self.profile['donor']['character']['table_head']))
        for joint in self.profile['joints']:
            field=self.profile['descriptor']['high_offset']+joint['index']*44+4
            if field not in relocations:continue
            address=target(self.model,field)
            for offset in range(address,len(self.model)-7,8):
                first,second=struct.unpack_from('>II',self.model,offset)
                if first>>24==0xFD:loaded.add(target(self.model,offset+4))
                if first>>24==0xDF:break
        source_payloads={}
        for tile in self.textures['tiles']:
            with Image.open(PACKAGE/'textures/mk4'/tile['file']) as image:pixels=image.convert('RGBA').tobytes()
            data=b''.join(struct.pack('>H',(r>>3)<<11|(g>>3)<<6|(b>>3)<<1|int(a>=128))
                          for r,g,b,a in zip(pixels[0::4],pixels[1::4],pixels[2::4],pixels[3::4]))
            source_payloads[hashlib.sha256(data).hexdigest()]=data
        # UV clipping leaves image rows never addressed by the actual source
        # mesh unused. Those remain in editable source but need no ROM payload.
        self.assertTrue(self.manifest['textures'])
        for record in self.manifest['textures']:
            data=source_payloads[record['sha256']]
            self.assertEqual(self.model[record['offset']:record['offset']+len(data)],data)
            self.assertIn(record['offset'],loaded)
            self.assertEqual(record['bytes'],len(data))
        self.assertEqual(loaded,{record['offset'] for record in self.manifest['textures']})


if __name__=='__main__':unittest.main()
