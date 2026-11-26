"""Actual native vertex bytes plus backwards/default and conflict guards."""
from copy import deepcopy
from pathlib import Path
import struct
import unittest

from scripts.blitz_humanoid.model import build_model as shared_build
from scripts.blitz_humanoid.profile import load_profile,read_donor
from scripts.cu_chulainn.native_shading import build_model
from scripts.cu_chulainn.native_audit import display_triangles

ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless((ROOT/'smashremix/roms/original.z64').is_file(),'Requires pinned locally owned native donor')
class CuNativeShadeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile=load_profile(ROOT/'extra_characters/CuChulainn/profile.json')
        _,cls.main,cls.model=read_donor(ROOT/'smashremix/roms/original.z64')
        cls.owner=next(j['index'] for j in cls.profile['joints'] if j['name']=='head')

    def triangles(self):
        return [dict(joint=self.owner,vertices=[(-20,0,0),(20,0,0),(0,30,0)],color=(180,120,80,255)),
            dict(joint=self.owner,vertices=[(-20,0,0),(0,-30,0),(20,0,0)],color=(180,120,80,255))]

    def test_uncolored_native_output_stays_byte_exact_with_shared_serializer(self):
        triangles=self.triangles();before=deepcopy(triangles)
        a=shared_build(self.profile,self.main,self.model,triangles);b=build_model(self.profile,self.main,self.model,triangles)
        self.assertEqual(a,b);self.assertEqual(before,triangles)

    def test_real_native_decoded_corner_colors_match_source_and_keep_geometry(self):
        triangles=self.triangles();red=(230,60,40,255);green=(30,180,90,255);blue=(40,80,230,255)
        triangles[0]['vertex_colors']=[red,green,blue];triangles[1]['vertex_colors']=[red,blue,green]
        old_main,old_model,old=shared_build(self.profile,self.main,self.model,triangles)
        main,model,report=build_model(self.profile,self.main,self.model,triangles)
        self.assertEqual(main,old_main);self.assertEqual(len(model),len(old_model))
        head=self.profile['donor']['character']['table_head']
        decoded=display_triangles(model,report['display_offsets'][self.owner],head=head)
        self.assertEqual(decoded,[[ (tuple(p),tuple(c)) for p,c in zip(t['vertices'],t['vertex_colors'])] for t in triangles])
        self.assertNotEqual(model,old_model);self.assertEqual(report['triangles'],old['triangles'])
        self.assertEqual(struct.unpack_from('>II',model,report['display_offsets'][self.owner]+16),(0xd9fdffff,0x00200005))
        self.assertEqual(report['explicit_smooth_geometry_joints'],[self.owner])

    def test_conflicting_colors_at_a_shared_native_vertex_fail_explicitly(self):
        triangles=self.triangles();triangles[0]['vertex_colors']=[(255,0,0,255)]*3
        triangles[1]['vertex_colors']=[(0,255,0,255)]*3
        with self.assertRaisesRegex(ValueError,'Conflicting corner shades'):
            build_model(self.profile,self.main,self.model,triangles)

    def test_transparent_corner_colors_cannot_enter_opaque_actor_stream(self):
        triangles=self.triangles();triangles[0]['vertex_colors']=[(255,0,0,0)]*3
        with self.assertRaisesRegex(ValueError,'remain opaque'):
            build_model(self.profile,self.main,self.model,triangles)


if __name__=='__main__':unittest.main()
