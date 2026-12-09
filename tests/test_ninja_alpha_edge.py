"""Decode actual MK4 material streams independently of the correction recipe."""
from pathlib import Path
import json,struct,unittest
from scripts import ninja_alpha_edge as E
from scripts.blitz_humanoid.profile import target
from scripts.scorpion.source_contract import display_triangles
ROOT=Path(__file__).resolve().parents[1]

def subjects():
    for name in E.SUBJECTS:
        folder=ROOT/'extra_characters'/name;raw=E.files(folder)
        if E.PROFILE in raw:raw=E.predecessor(name,raw)
        yield name,raw['character.bin'],json.loads(raw['profile.json'])

def roots(raw,p):
    return sorted({v for level in ('high_offset','low_offset')for j in p['joints']
        if(v:=target(raw,p['descriptor'][level]+j['index']*44+4))})

def rgb(a,b):return(a>>20&15,b>>28&15,a>>15&31,b>>15&7,a>>5&15,b>>24&15,a&31,b>>6&7)
def alpha(a,b):return((a>>12&7,b>>12&7,a>>9&7,b>>9&7),(b>>21&7,b>>3&7,b>>18&7,b&7))
def states(raw,start):
    mode=0x00552078;combine=(0,0);rows=[]
    for pc in range(start,len(raw)-7,8):
        a,b=struct.unpack_from('>II',raw,pc);op=a>>24
        if op==0xE2:
            length=(a&255)+1;shift=32-(a>>8&255)-length
            mask=((1<<length)-1)<<shift;mode=(mode&~mask)|(b&mask)
        elif op==0xFC:combine=(a,b)
        elif op in (5,6):rows.extend([(mode,rgb(*combine),alpha(*combine))]*(1 if op==5 else 2))
        elif op==0xDF:return rows,mode
    raise AssertionError('Unterminated actual display')

class NativeNinjaAlphaEdgeTests(unittest.TestCase):
    def test_real_cutouts_use_texture_coverage_and_restore_native_state(self):
        for name,old,profile in subjects():
            with self.subTest(character=name):
                new,_=E.patch(old,profile);old_rows=[];new_rows=[]
                for start in roots(old,profile):
                    a,_=states(old,start);b,end=states(new,start)
                    self.assertEqual(end&0x1003,0,'Coverage/alpha state leaks after part')
                    old_rows+=a;new_rows+=b
                self.assertEqual(len(old_rows),741);self.assertEqual(len(new_rows),741)
                affected=0
                for before,after in zip(old_rows,new_rows):
                    self.assertEqual(before[1],after[1],'Texture RGB combiner changed')
                    self.assertEqual(before[0]&~0x1003,after[0]&~0x1003,'Native blender/depth/AA changed')
                    self.assertEqual(after[0]&3,0)
                    if before[0]&3:
                        affected+=1;self.assertEqual(after[0]&0x1000,0x1000)
                        self.assertEqual(after[2],((7,7,7,1),(7,7,7,1)))
                    else:
                        self.assertEqual(after[0]&0x1000,0);self.assertEqual(before[2],after[2])
                self.assertGreater(affected,0)

    def test_native_vertices_colors_UVs_triangles_and_resource_size_are_exact(self):
        for name,old,p in subjects():
            with self.subTest(character=name):
                new,_=E.patch(old,p);self.assertEqual(len(old),len(new));self.assertNotIn(0,roots(old,p))
                for start in roots(old,p):self.assertEqual(display_triangles(old,start),display_triangles(new,start))

    def test_unknown_or_damaged_source_is_refused_before_patching(self):
        for name,raw,p in subjects():
            bad=bytearray(raw);bad[-1]^=1
            with self.subTest(character=name),self.assertRaises(AssertionError):E.patch(bytes(bad),p)

if __name__=='__main__':unittest.main()
