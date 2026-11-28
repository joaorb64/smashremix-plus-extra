"""Check the installed Rodman resource pair independently of Blender."""
import hashlib
import json
import math
from pathlib import Path
import struct
import unittest

from scripts.blitz_humanoid.profile import chain,target
from scripts.rodman.signature_data import artifact_digest

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=ROOT/'extra_characters/Rodman'


class RodmanPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile=json.loads((PACKAGE/'profile.json').read_text())
        cls.main=(PACKAGE/'main.bin').read_bytes()
        cls.model=(PACKAGE/'character.bin').read_bytes()
        current=json.loads((PACKAGE/'source-manifest.json').read_text(encoding='utf-8'))
        if current.get('own_regular_A_tilts'):
            from scripts.rodman.tilt_public_adapters import guard
            _,actual=guard(PACKAGE)
            if actual!=current:raise AssertionError('Current tilt69 manifest differs from all actual physical inputs')
            records=json.loads((PACKAGE/'kit-source.json').read_bytes())
            cls.qualified54_provenance=json.loads(records['old_manifest_RAW'])
        elif current.get('own_photo_visual_layer'):
            from scripts.rodman.visual_contract import guard
            visual,actual=guard(PACKAGE)
            if actual!=current:raise AssertionError('Current visual manifest differs from its actual63 physical guard')
            records=json.loads((PACKAGE/'kit-source.json').read_bytes())
            cls.qualified54_provenance=json.loads(records['old_manifest_RAW'])
        elif current.get('own_physical_kit'):
            from scripts.rodman.kit_contract import guard
            records,actual=guard(PACKAGE) # validate real current62 before history
            if actual!=current:raise AssertionError('Current kit manifest differs from its actual62 physical guard')
            cls.qualified54_provenance=json.loads(records['old_manifest_RAW'])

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
            if name=='main':
                self.assertEqual(len(external),len(donor['dependencies'])+1)
                self.assertEqual(lines[-1],'${FILE_6}')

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
        self.assertGreater(triangle_total,1000)
        self.assertLess(len(self.model),0x3fffc)

    def test_visual_variants_and_electric_skeleton_use_new_geometry(self):
        for visual in (*self.profile['visuals']['model_variants'],
                       *self.profile['visuals']['electric_skeleton_displays']):
            offset=target(self.main,visual['field'])
            self.assertTrue(0<=offset<=len(self.model)-8)
            self.assertEqual(offset%8,0)

    def test_scene_and_resource_hashes_are_one_completed_export(self):
        manifest=json.loads((PACKAGE/'source-manifest.json').read_text())
        for key,name in (('blend_sha256','rodman.blend'),('main_sha256','main.bin'),
                         ('character_sha256','character.bin'),('profile_sha256','profile.json')):
            self.assertEqual(hashlib.sha256((PACKAGE/name).read_bytes()).hexdigest(),manifest[key])
        for name,identity in manifest['generated_files'].items():
            self.assertEqual(artifact_digest(name,(PACKAGE/name).read_bytes()),identity,name)
        self.assertEqual(manifest['original_body_head_model_sha256'],'dd0337151fe0ad71a6ef95aeb0c6aa4896726a568d3b2d710bf97ebfc4297170')

    def test_actual_native_ball_is_spherical_centered_textured_and_inside_hit_map_bounds(self):
        from scripts.rodman.preview_basketball import decode
        from scripts.projectile_bin_annotator import decode_wpattributes_bitfields
        data=(PACKAGE/'basketball.bin').read_bytes();triangles,texture=decode(data)
        points=[xyz for tri in triangles for xyz,uv in tri]
        low=[min(p[i] for p in points) for i in range(3)];high=[max(p[i] for p in points) for i in range(3)]
        self.assertTrue(all(abs(a+b)<=1 for a,b in zip(low,high)))
        self.assertTrue(all(65<=b-a<=85 for a,b in zip(low,high)))
        self.assertEqual((texture['width'],texture['height']),(32,32))
        self.assertGreater(len(set(texture['pixels'])),2)
        for offset in (0,64):
            radius=decode_wpattributes_bitfields(data[offset:offset+64])['size']/2
            self.assertGreaterEqual(radius,max(math.sqrt(sum(v*v for v in p)) for p in points))
            top,center,bottom,width=struct.unpack_from('>4h',data,offset+0x1c)
            self.assertGreaterEqual(top,high[1]);self.assertLessEqual(bottom,low[1])
            self.assertGreaterEqual(width,max(abs(low[0]),abs(high[0])))


if __name__=='__main__': unittest.main()
