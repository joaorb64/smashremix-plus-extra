"""Check the installed DrMundo resource pair independently of Blender."""
import hashlib
import json
import math
from pathlib import Path
import struct
import unittest

from scripts.blitz_humanoid.profile import chain,target
from scripts.drmundo.signature_data import artifact_digest

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=ROOT/'extra_characters/DrMundo'


class DrMundoPackageTests(unittest.TestCase):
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
            if name=='main':
                self.assertEqual(len(external),len(donor['dependencies'])+1)
                self.assertEqual(lines[-1],'${FILE_6}')

    def test_all_anatomical_displays_point_to_terminated_valid_vertex_streams(self):
        required={'pelvis','spine','head','upper_arm.L','forearm.L','hand.L',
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

    def test_actual_projectile_is_centered_in_visible_world_plane_with_matching_collision(self):
        from scripts.drmundo.preview_bonesaw import native_triangles
        from scripts.projectile_bin_annotator import decode_wpattributes_bitfields
        data=(PACKAGE/'bonesaw.bin').read_bytes();triangles=native_triangles(data)
        points=[xyz for triangle in triangles for xyz,color in triangle]
        low=[min(v[i] for v in points) for i in range(3)];high=[max(v[i] for v in points) for i in range(3)]
        span=[b-a for a,b in zip(low,high)]
        self.assertGreater(span[0],150);self.assertGreater(span[1],40)
        manifest=json.loads((PACKAGE/'source-manifest.json').read_text())
        # The actual classic86-face cleaver has a thick original handle. Its
        # shape is checked against held-source geometry, not modern thinness.
        self.assertLess(span[2],span[0]*(.18 if manifest.get('source_variant')=='classic-11.11' else .10))
        self.assertTrue(all(abs(a+b)<=1 for a,b in zip(low,high)))
        expected=86 if manifest.get('source_variant')=='classic-11.11' else 117
        self.assertEqual(len(triangles),expected)
        self.assertEqual(len(triangles),manifest['projectile_source']['actual_fitted_weapon_faces'])
        radius=decode_wpattributes_bitfields(data)['size']//2
        self.assertGreaterEqual(radius,max(math.sqrt(sum(v*v for v in p)) for p in points))
        top,center,bottom,width=struct.unpack_from('>hhhh',data,0x1c)
        self.assertGreaterEqual(top,high[1]);self.assertLessEqual(bottom,low[1])
        self.assertGreaterEqual(width,max(abs(low[0]),abs(high[0])))

    def test_scene_and_resource_hashes_are_one_completed_export(self):
        manifest=json.loads((PACKAGE/'source-manifest.json').read_text())
        for key,name in (('blend_sha256','drmundo.blend'),('main_sha256','main.bin'),
                         ('character_sha256','character.bin'),('profile_sha256','profile.json')):
            self.assertEqual(hashlib.sha256((PACKAGE/name).read_bytes()).hexdigest(),manifest[key])
        expected={'main.bin','character.bin','drmundo.blend','bonesaw.bin','moves_data.asm',
                  'main_reqlist.txt','character_reqlist.txt',
                  *('animations/'+s+'.bin' for s in ('IDLE','BONESAW_GROUND','BONESAW_AIR','DOSAGE_GROUND','DOSAGE_AIR'))}
        if manifest.get('classic_rest_calibration'):
            integration=json.loads((PACKAGE/'classic-integration.json').read_text())
            expected|=set(integration['carried_files'])|{'profile.json','classic-integration.json','cleaver_visual.asm'}
        if manifest.get('own_recovery'):
            from scripts.drmundo.recovery_data import RECOVERY
            expected|={'recovery_data.asm',*('animations/'+s+'.bin'for s in RECOVERY)}
        if manifest.get('recovery_runtime_reference'):expected.add('DrMundoRecovery.asm')
        if manifest.get('own_attacks'):
            from scripts.drmundo.attack_data import ATTACKS
            expected|={'attacks_data.asm','DrMundoAttacks.asm',*('animations/'+s+'.bin'for s in ATTACKS)}
        if manifest.get('own_combat'):
            from scripts.drmundo.combat_data import COMBAT
            expected|={'combat_data.asm','DrMundoCombat.asm',*('animations/'+s+'.bin'for s in COMBAT)}
        if manifest.get('own_grabs'):
            from scripts.drmundo.grab_data import GRABS
            expected|={'grabs_data.asm','DrMundoGrabs.asm',*('animations/'+s+'.bin'for s in GRABS)}
        if manifest.get('own_dash'):expected|={'dash_data.asm','animations/DASH_ATTACK.bin'}
        if manifest.get('own_major_motions'):
            from scripts.drmundo.motion_data import SLOTS as GROUND_MOTIONS
            expected|={'motions_data.asm',*('animations/'+s+'.bin'for s in GROUND_MOTIONS)}
        if manifest.get('own_air_motions'):
            from scripts.drmundo.air_stage import outer_guard
            from scripts.drmundo.air_data import SLOTS as AIR_MOTIONS
            outer_guard(PACKAGE,manifest)
            expected|={'air_motions_data.asm',*('animations/'+s+'.bin'for s in AIR_MOTIONS)}
        if manifest.get('own_taunt'):
            from scripts.drmundo.taunt_contract import ADDITIONS,outer_guard
            outer_guard(PACKAGE,manifest);expected|=ADDITIONS
        if manifest.get('own_menu_acting'):
            from scripts.drmundo.menu_contract import ADDED,outer_guard
            outer_guard(PACKAGE,manifest);expected|=ADDED
        if manifest.get('own_source_hud'):
            from scripts.drmundo.hud_contract import ADDITIONS,guard
            guard(PACKAGE,manifest);expected|=ADDITIONS
        if manifest.get('own_original_arrival'):
            from scripts.drmundo.arrival_package_v1 import ADDED,outer_guard
            outer_guard(PACKAGE,manifest);expected|=ADDED
        self.assertEqual(set(manifest['generated_files']),expected)
        for name,identity in manifest['generated_files'].items():
            self.assertEqual(artifact_digest(name,(PACKAGE/name).read_bytes()),identity,name)


if __name__=='__main__': unittest.main()
