"""Classic source selection/preservation checks independent of Blender."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import unittest
from scripts.drmundo.classic import LOCK,owner,source_identity,syringe_triangle
from scripts.drmundo.skn import read_skn

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'artifacts/drmundo/classic-11.11/source'


class ClassicSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (SOURCE/'drmundo.skn').is_file():raise unittest.SkipTest('Pinned original classic assets not acquired locally')
        cls.lock=source_identity(SOURCE)
        cls.ranges,cls.vertices,cls.indices=read_skn(SOURCE/'drmundo.skn')

    def test_exact_classic_geometry_and_original_diffuse_identity(self):
        self.assertEqual(self.lock['patch'],'11.11')
        self.assertEqual((len(self.vertices),len(self.indices)//3),(2234,3129))
        self.assertEqual([(p.name,p.index_count//3) for p in self.ranges],
                         [('DrMundo_Base_mtl',3043),('DrMundo_Weapon',86)])

    def test_syringe_removal_is_exactly_seven_disconnected_source_islands(self):
        faces=[self.indices[i:i+3] for i in range(0,len(self.indices),3)]
        removed={i for i,face in enumerate(faces) if syringe_triangle([self.vertices[k] for k in face])}
        self.assertEqual(len(removed),112)
        digest=hashlib.sha256(json.dumps(sorted(removed),separators=(',',':')).encode()).hexdigest()
        self.assertEqual(digest,'4dadaa6756782ad1753a1cd5f0fd88b8bae5724563419d06b3fd749ab1bee277')
        vertex_faces=defaultdict(set)
        # SKN duplicates vertices at UV seams. Connectivity uses unchanged
        # source positions so a textured cylinder remains one physical island.
        key=lambda vertex:tuple(round(v,5) for v in self.vertices[vertex].position)
        for i,face in enumerate(faces):
            for vertex in face:vertex_faces[key(vertex)].add(i)
        remaining=set(removed);components=[]
        while remaining:
            todo=[remaining.pop()];component=set(todo)
            while todo:
                face=todo.pop()
                for vertex in faces[face]:
                    # No source face outside the requested syringe is attached.
                    self.assertTrue(vertex_faces[key(vertex)]<=removed)
                    for neighbor in vertex_faces[key(vertex)]&remaining:
                        remaining.remove(neighbor);component.add(neighbor);todo.append(neighbor)
            components.append(len(component))
        self.assertEqual(sorted(components),[4,8,10,10,20,20,40])

    def test_every_retained_source_influence_has_explicit_classic_anatomy(self):
        used=set()
        for cursor in range(0,len(self.indices),3):
            vertices=[self.vertices[k] for k in self.indices[cursor:cursor+3]]
            if syringe_triangle(vertices):continue
            for vertex in vertices:
                for bone,weight in zip(vertex.bones,vertex.weights):
                    if weight>1e-6:used.add(owner(bone))
        self.assertTrue({'pelvis','spine','head','hand.R','foot.L','foot.R'}<=used)
        for bone in (8,9,36,255):
            with self.assertRaises(ValueError):owner(bone)


if __name__=='__main__':unittest.main()
