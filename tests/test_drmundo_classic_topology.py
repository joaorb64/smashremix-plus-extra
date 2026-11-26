"""Prove proposed rigid cuts retain actual classic source area and UVs."""
from collections import Counter
from pathlib import Path
import unittest
from scripts.drmundo.classic import owner,syringe_triangle
from scripts.drmundo.classic_topology import pieces,area
from scripts.drmundo.skn import read_skn

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'artifacts/drmundo/classic-11.11/source/drmundo.skn'


class ClassicTopologyTests(unittest.TestCase):
    @unittest.skipUnless(SOURCE.is_file(),'Requires pinned local classic source')
    def test_v4_every_body_face_is_covered_once_with_original_interpolated_uv(self):
        self.check_recipe('v4')

    @unittest.skipUnless(SOURCE.is_file(),'Requires pinned local classic source')
    def test_v5_every_body_face_is_covered_once_with_original_interpolated_uv(self):
        self.check_recipe('v5')

    @unittest.skipUnless(SOURCE.is_file(),'Requires pinned local classic source')
    def test_calibrated_axis_cuts_preserve_body_area_and_source_uvs(self):
        self.check_recipe('calibrated')

    @unittest.skipUnless(SOURCE.is_file(),'Requires pinned local classic source')
    def test_calibrated_whole_boot_cuts_preserve_body_area_and_source_uvs(self):
        self.check_recipe('calibrated-v3')

    @unittest.skipUnless(SOURCE.is_file(),'Requires pinned local classic source')
    def test_calibrated_uniform_cuff_knee_cuts_preserve_body_area_and_source_uvs(self):
        self.check_recipe('calibrated-v4')

    def check_recipe(self,recipe):
        ranges,vertices,indices=read_skn(SOURCE);count=0
        dot=lambda a,b:sum(x*y for x,y in zip(a,b))
        for part in ranges:
            if part.name=='DrMundo_Weapon':continue
            for start in range(part.first_index,part.first_index+part.index_count,3):
                tri=[vertices[i] for i in indices[start:start+3]]
                if syringe_triangle(tri):continue
                weights=Counter()
                for vertex in tri:
                    for bone,weight in zip(vertex.bones,vertex.weights):
                        if weight>1e-6:weights[owner(bone)]+=weight
                original=[(v.position,v.uv) for v in tri];partition=pieces(original,weights.most_common(1)[0][0],recipe)
                self.assertAlmostEqual(area(original),sum(area(p) for name,p in partition),places=8)
                a,b,c=(v.position for v in tri);ab=[y-x for x,y in zip(a,b)];ac=[y-x for x,y in zip(a,c)]
                aa,bb,cc=dot(ab,ab),dot(ab,ac),dot(ac,ac);denom=aa*cc-bb*bb
                if denom>1e-12:
                    for name,poly in partition:
                        self.assertIn(name,('pelvis','spine','head','neck',*(x+'.'+s for x in ('upper_arm','forearm','hand','thigh','shin','foot') for s in ('L','R'))))
                        for point,uv in poly:
                            delta=[y-x for x,y in zip(a,point)];d,e=dot(delta,ab),dot(delta,ac)
                            v=(cc*d-bb*e)/denom;w=(aa*e-bb*d)/denom;u=1-v-w
                            self.assertGreaterEqual(min(u,v,w),-1e-6)
                            for axis in range(2):self.assertAlmostEqual(uv[axis],u*tri[0].uv[axis]+v*tri[1].uv[axis]+w*tri[2].uv[axis],places=6)
                count+=1
        self.assertEqual(count,2931)


if __name__=='__main__':unittest.main()
