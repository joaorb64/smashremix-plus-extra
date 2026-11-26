"""Check source-backed team textures and independently relocated native draws."""
import hashlib
import json
from pathlib import Path
import struct
import unittest

from PIL import Image
from scripts.blitz_humanoid.profile import chain, target, SENTINEL

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=ROOT/'extra_characters/Blitz'


def draws(stream,start,vertices):
    cache={};result=[];cursor=start
    while True:
        a,b=struct.unpack_from('>II',stream,cursor);opcode=a>>24
        if opcode==0xDF:return result
        if opcode==1:
            count=(a>>12)&255;first=((a>>1)&127)-count;pointer=target(stream,cursor+4)
            for index in range(count):cache[first+index]=vertices[pointer+index*16:pointer+(index+1)*16]
        elif opcode==5:
            result.append(tuple(cache[((a>>shift)&255)//2] for shift in (16,8,0)))
        elif opcode==0xDE:raise AssertionError('Unexpected nested body stream')
        cursor+=8
        if cursor>=len(stream):raise AssertionError('Unterminated body display')


class BlitzUniformTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=(PACKAGE/'uniforms.bin').read_bytes();cls.meta=json.loads((PACKAGE/'uniforms.json').read_text())
        cls.model=(PACKAGE/'character.bin').read_bytes();cls.internal=chain(cls.data,4);cls.external=chain(cls.data,0x1C)

    def test_resource_pointer_chains_and_resident_dependency_are_complete(self):
        self.assertEqual(len(self.data),self.meta['bytes']);self.assertLess(len(self.data),SENTINEL)
        self.assertEqual(hashlib.sha256(self.data).hexdigest(),self.meta['sha256'])
        self.assertEqual(len(self.internal),self.meta['internal_fields']);self.assertEqual(len(self.external),self.meta['external_fields'])
        self.assertFalse(set(self.internal)&set(self.external))
        self.assertTrue(all(target(self.data,f)<len(self.data) for f in self.internal))
        self.assertTrue(all(target(self.data,f)<len(self.model) for f in self.external))
        self.assertEqual((PACKAGE/'uniforms_reqlist.txt').read_text().splitlines(),
                         ['${CHARACTER}']*len(self.external)+['END OF REQ LIST'])
        self.assertEqual((PACKAGE/'main_reqlist.txt').read_text().splitlines()[-2:],['${FILE_6}','END OF REQ LIST'])

    def test_all_four_teams_share_every_canonical_vertex_uv_and_draw(self):
        from scripts.blitz_humanoid.profile import load_profile
        p=load_profile(PACKAGE/'profile.json');head=p['descriptor']['high_offset']
        for joint in self.meta['joints']:
            canonical=target(self.model,head+joint*44+4)
            expected=draws(self.model,canonical,self.model)
            for costume in range(4):
                actual=draws(self.data,self.meta['variants'][f'{costume}:{joint}'],self.model)
                self.assertEqual(actual,expected,(costume,joint))
        self.assertEqual(hashlib.sha256(self.model).hexdigest(),self.meta['canonical_model_sha256'])

    def test_real_team_payloads_are_native_sized_and_each_held_ball_uses_own_hand(self):
        for item in self.meta['textures']:
            self.assertEqual((item['width'],item['height'],item['bytes']),(64,32,4096))
            payload=self.data[item['offset']:item['offset']+item['bytes']]
            self.assertEqual(hashlib.sha256(payload).hexdigest(),item['sha256'])
        for costume in range(4):
            cursor=self.meta['variants'][f'{costume}:held']
            self.assertEqual(struct.unpack_from('>I',self.data,cursor)[0],0xDE000000)
            self.assertEqual(target(self.data,cursor+4),self.meta['variants'][f'{costume}:12'])
            self.assertIn(cursor+4,self.internal);self.assertIn(cursor+12,self.external)
            self.assertEqual(struct.unpack_from('>I',self.data,cursor+8)[0],0xDE000000)

    def test_stock_palettes_share_native_ci4_shape_with_four_distinct_colors(self):
        icons=[Image.open(PACKAGE/f'stock_icon_{i}.png').convert('RGBA') for i in range(4)]
        self.assertEqual({image.size for image in icons},{(8,10)})
        self.assertEqual(len({image.tobytes() for image in icons}),4)
        self.assertEqual(len({image.getchannel('A').tobytes() for image in icons}),1)
        for icon in icons:self.assertLessEqual(len(icon.getcolors()),16)
        # Shared CI texel layout requires the same equality classes of pixels,
        # not merely equal alpha silhouettes.
        patterns=[]
        for icon in icons:
            palette={};pattern=[]
            for color in icon.get_flattened_data():
                if color not in palette:palette[color]=len(palette)
                pattern.append(palette[color])
            patterns.append(pattern)
        self.assertTrue(all(pattern==patterns[0] for pattern in patterns))


if __name__=='__main__':unittest.main()
