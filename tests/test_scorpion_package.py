"""Check the installed Scorpion resource pair independently of Blender."""
import hashlib
import json
from pathlib import Path
import struct
import unittest

from scripts.blitz_humanoid.profile import chain,target
from scripts.scorpion.source_contract import content_sha

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=ROOT/'extra_characters/Scorpion'


class ScorpionPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile=json.loads((PACKAGE/'profile.json').read_text())
        cls.main=(PACKAGE/'main.bin').read_bytes()
        cls.model=(PACKAGE/'character.bin').read_bytes()

    def test_relocations_and_external_dependency_counts_match_configured_pair(self):
        for name,data in (('main',self.main),('character',self.model)):
            donor=self.profile['donor'][name]
            fields=chain(data,donor['table_head'])
            self.assertEqual(len(fields),len(set(fields)))
            for field in fields:
                self.assertLess(target(data,field),len(data))
            external=chain(data,donor['resource_head'])
            lines=[line for line in (PACKAGE/f'{name}_reqlist.txt').read_text().splitlines()
                   if line and line!='END OF REQ LIST']
            self.assertEqual(len(external),len(lines))

    def test_all_anatomical_displays_point_to_terminated_valid_vertex_streams(self):
        required={'pelvis','spine','neck','head','upper_arm.L','forearm.L','hand.L',
                  'upper_arm.R','forearm.R','hand.R','thigh.L','shin.L','foot.L',
                  'thigh.R','shin.R','foot.R'}
        relocations=set(chain(self.model,self.profile['donor']['character']['table_head']))
        triangle_total=0
        for joint in self.profile['joints']:
            if joint['name'] not in required: continue
            pointers=[]
            for detail in ('high_offset','low_offset'):
                field=self.profile['descriptor'][detail]+joint['index']*44+4
                self.assertIn(field,relocations)
                pointers.append(target(self.model,field))
            self.assertEqual(pointers[0],pointers[1])
            cache_count=0;triangles=0;terminated=False
            for address in range(pointers[0],len(self.model)-7,8):
                first,second=struct.unpack_from('>II',self.model,address)
                opcode=first>>24
                if opcode==1:
                    cache_count=(first>>12)&255
                    self.assertTrue(0<cache_count<=30)
                    self.assertIn(address+4,relocations)
                    self.assertLessEqual(target(self.model,address+4)+cache_count*16,len(self.model))
                elif opcode==5:
                    ids=[(first>>shift)&255 for shift in (16,8,0)]
                    self.assertTrue(all(i%2==0 and i//2<cache_count for i in ids))
                    triangles+=1
                elif opcode==0xDF:
                    terminated=True;break
            self.assertTrue(terminated,joint['name'])
            self.assertGreater(triangles,0,joint['name'])
            triangle_total+=triangles
        manifest=json.loads((PACKAGE/'source-manifest.json').read_text())
        self.assertEqual(triangle_total,manifest['triangles'])
        self.assertEqual(manifest['source_fit']['original_triangles_covered'],621)
        self.assertEqual(manifest['source_fit']['missing_original_faces'],[])
        self.assertLessEqual(len(self.model),256000)

    def test_visual_variants_and_electric_skeleton_use_new_geometry(self):
        for visual in (*self.profile['visuals']['model_variants'],
                       *self.profile['visuals']['electric_skeleton_displays']):
            offset=target(self.main,visual['field'])
            self.assertTrue(0<=offset<=len(self.model)-8)
            self.assertEqual(offset%8,0)

    def test_scene_and_resource_hashes_are_one_completed_export(self):
        manifest=json.loads((PACKAGE/'source-manifest.json').read_text())
        for key,name in (('blend_sha256','scorpion.blend'),('main_sha256','main.bin'),
                         ('character_sha256','character.bin'),('profile_sha256','profile.json')):
            if name=='profile.json' and 'reference_files' in manifest:self.assertEqual(content_sha(PACKAGE/name),manifest['reference_files'][name]['sha256'])
            else:self.assertEqual(hashlib.sha256((PACKAGE/name).read_bytes()).hexdigest(),manifest[key])


if __name__=='__main__': unittest.main()
