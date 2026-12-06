"""Actual sprite resource decoding against supplied pixels and source geometry.

No ROM build, native execution or rendered-gameplay claim. The fitted source
profile is an explicit input: package profile first, local prepared profile next.
"""
from pathlib import Path
import importlib.util
import json
import math
import struct
import tempfile
import unittest
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'extra_characters/Bomberman/source/Bomberman (Hero 64)'


def read_source_obj(path):
    points=[]; uvs=[]; objects={}; current=None
    for line in path.read_text().splitlines():
        fields=line.split()
        if not fields: continue
        if fields[0]=='v': points.append(tuple(map(float,fields[1:4])))
        elif fields[0]=='vt': uvs.append(tuple(map(float,fields[1:3])))
        elif fields[0]=='o': current=objects.setdefault(' '.join(fields[1:]),[])
        elif fields[0]=='f': current.append([tuple(int(x)-1 for x in c.split('/')[:2])for c in fields[1:]])
    return np.array(points),np.array(uvs),objects


def relocations(raw,head):
    result={}; at=head
    while at!=0x3FFFC:
        if at in result or at<0 or at+4>len(raw): raise ValueError('Invalid relocation chain')
        nxt,tgt=struct.unpack_from('>HH',raw,at)
        if tgt*4>=len(raw): raise ValueError('Out of resource target')
        result[at]=tgt*4; at=nxt*4
    return result


def commands(raw,at):
    result=[]
    for _ in range(128):
        if at+8>len(raw): raise ValueError('Truncated display list')
        a,b=struct.unpack_from('>II',raw,at); result.append((at,a,b)); at+=8
        if a>>24==0xDF: return result
    raise ValueError('Unterminated sprite display list')


class BombermanSpriteResource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        options=[ROOT/'extra_characters/Bomberman/profile.json',ROOT/'artifacts/bomberman/native_fit/Bomberman/profile.json']
        profile=next((p for p in options if p.exists()),None)
        if profile is None: raise unittest.SkipTest('Explicit Bomberman fitted profile is not present')
        cls.profile=json.loads(profile.read_text())
        if cls.profile.get('schema')!='bomberman-mario-25-v1':
            raise unittest.SkipTest('This test qualifies the reviewed25-joint profile only')
        spec=importlib.util.spec_from_file_location('bomberman_sprite_resource',ROOT/'scripts/bomberman/sprites/make_resource.py')
        module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        cls.tmp=tempfile.TemporaryDirectory()
        folder=Path(cls.tmp.name)
        module.make(profile,SOURCE,folder)
        cls.raw=(folder/'sprites.bin').read_bytes()
        cls.links=relocations(cls.raw,0x14)
        cls.source_points,cls.source_uvs,cls.objects=read_source_obj(SOURCE/'Bomberman (T-Pose).obj')

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls,'tmp'): cls.tmp.cleanup()

    def parts(self):
        magic,count,length,rows=struct.unpack_from('>4I',self.raw,0)
        self.assertEqual((magic,count,length,rows),(0x424D5350,3,len(self.raw),0x10))
        return [(i,rows+i*0x20,commands(self.raw,self.links[rows+i*0x20+4]))for i in range(count)]

    def test_all_source_pixels_and_alpha_survive_native_decode(self):
        source=np.array(Image.open(SOURCE/'Balls.png').convert('RGBA')).astype(np.uint16)
        h,w,_=source.shape
        seen_images=set()
        for _,_,cmd in self.parts():
            texture=[(at,a,b)for at,a,b in cmd if a>>24==0xFD]
            self.assertEqual(len(texture),1)
            at,a,b=texture[0]; address=self.links[at+4]; seen_images.add(address)
            self.assertEqual((a>>21&7,a>>19&3),(0,2))
            render=[(a,b)for _,a,b in cmd if a>>24==0xF5 and b>>24==0]
            self.assertEqual(len(render),1)
            stride=(render[0][0]>>9&0x1FF)*8
            actual=np.array([struct.unpack_from('>H',self.raw,address+y*stride+x*2)[0]
                             for y in range(h)for x in range(w)],dtype=np.uint16).reshape(h,w)
            expected=((source[:,:,0]>>3)<<11)|((source[:,:,1]>>3)<<6)|((source[:,:,2]>>3)<<1)|1
            expected[source[:,:,3]<128]=0
            np.testing.assert_array_equal(actual,expected)
            np.testing.assert_array_equal(actual&1,source[:,:,3]>=128)
            self.assertTrue(np.all(actual[source[:,:,3]==0]==0))
            # All three masks are effective while geometry draws and reset after.
            compare=False; coverage=False; drew=False
            for _,op,arg in cmd:
                if op==0xE2001E01: compare=bool(arg&3)
                if op==0xE2001300: coverage=bool(arg&0x1000)
                if op>>24 in (5,6):
                    self.assertTrue(compare and coverage); drew=True
            self.assertTrue(drew)
            self.assertFalse(compare or coverage)
        self.assertEqual(len(seen_images),1)

    def test_all_six_triangles_uvs_and_attachment_centers_match_source(self):
        identities=[('Shape_IndexedFaceSet.009',6,1),('Shape_IndexedFaceSet.006',12,-1),('Shape_IndexedFaceSet.016',8,0)]
        for (i,row,cmd),(name,joint,side) in zip(self.parts(),identities):
            native_joint=struct.unpack_from('>I',self.raw,row)[0]
            self.assertEqual(native_joint,joint+4)
            local=np.array(struct.unpack_from('>3f',self.raw,row+8))
            corners=[c for face in self.objects[name]for c in face]
            self.assertEqual(len(corners),6)
            positions=np.array([self.source_points[v]for v,t in corners])
            center=(positions.min(axis=0)+positions.max(axis=0))/2
            expected=center.copy()
            if side:
                pivot=np.array((.28*side,1.53,0))
                delta=center-pivot
                angle=-side*math.radians(self.profile['arm_angle_degrees'])
                expected=pivot+np.array((delta[0]*math.cos(angle)-delta[1]*math.sin(angle),
                                         delta[0]*math.sin(angle)+delta[1]*math.cos(angle),delta[2]))
            expected*=self.profile['scale']
            world=np.array(self.profile['joints'][joint]['world'])
            actual=(world@np.r_[local,1])[:3]
            np.testing.assert_allclose(actual,expected,atol=2e-5,rtol=0)
            vertex_commands=[(at,op)for at,op,_ in cmd if op>>24==1]
            self.assertEqual(len(vertex_commands),1)
            at,op=vertex_commands[0]; count=op>>12&255
            self.assertEqual(count,6)
            address=self.links[at+4]
            triangles=[]
            for _,op,arg in cmd:
                if op>>24==6:
                    triangles += [tuple((word>>shift&255)//2 for shift in (16,8,0))for word in (op,arg)]
            self.assertEqual(triangles,[(0,1,2),(3,4,5)])
            for k,(vi,ti) in enumerate(corners):
                x,y,z,flag,s,t,*rgba=struct.unpack_from('>hhhHhh4B',self.raw,address+k*16)
                delta=(self.source_points[vi]-center)*self.profile['scale']
                self.assertLessEqual(abs(x-delta[0]),.500001)
                self.assertLessEqual(abs(y-delta[1]),.500001)
                self.assertEqual((z,flag,rgba),(0,0,[255]*4))
                u,v=self.source_uvs[ti]
                self.assertLessEqual(abs(s-u*34*32),.500001)
                self.assertLessEqual(abs(t-(1-v)*34*32),.500001)

    def test_resource_reader_rejects_loop_and_out_of_bounds_corruptions(self):
        first=next(iter(self.links))
        for nxt,target in [(first//4,self.links[first]//4),(0xFFFF,0xFFFF)]:
            raw=bytearray(self.raw); struct.pack_into('>HH',raw,first,nxt,target)
            with self.assertRaises(ValueError): relocations(raw,first)


if __name__=='__main__': unittest.main()
