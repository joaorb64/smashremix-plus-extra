"""Check matched baseline resource integrity independently of Blender export."""
import hashlib
import json
from pathlib import Path
import unittest

from scripts.blitz_humanoid.profile import load_profile, chain
from scripts.subzero.ice_move import OUTPUTS
from scripts.subzero.special_data import SPECIALS

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=ROOT/'extra_characters/SubZero'


@unittest.skipUnless((PACKAGE/'export-manifest.json').is_file(),'Requires Sub-Zero first export')
class SubZeroBaselineTests(unittest.TestCase):
    def test_complete_export_bytes_match_qualified_manifest(self):
        report=json.loads((PACKAGE/'export-manifest.json').read_text())
        if report.get('own_air_motions'):
            from scripts.subzero.air_stage import outer_guard
            outer_guard(PACKAGE)
        expected=set(OUTPUTS)|({*('animations/'+s+'.bin'for s in SPECIALS),'special_data.asm','animation_sources.json'}if report.get('own_specials')else set())
        if report.get('own_attacks'):
            from scripts.subzero.attacks_stage import ADDED
            expected=(set(report['attack_authoring']['baseline30_files'])|ADDED)-{'export-manifest.json'}
        if report.get('own_combat'):
            from scripts.subzero.combat_stage import ADDED
            expected=(set(report['combat_authoring']['baseline39_files'])|ADDED)-{'export-manifest.json'}
        if report.get('own_grabs'):
            from scripts.subzero.grabs_stage import ADDED
            expected=(set(report['grab_authoring']['baseline56_files'])|ADDED)-{'export-manifest.json'}
        if report.get('own_dash'):
            from scripts.subzero.dash_stage import ADDED
            expected=(set(report['dash_authoring']['baseline62_files'])|ADDED)-{'export-manifest.json'}
        if report.get('own_motions'):
            from scripts.subzero.motion_stage import ADDED
            expected=(set(report['motion_authoring']['baseline64_files'])|ADDED)-{'export-manifest.json'}
        if report.get('own_air_motions'):
            from scripts.subzero.air_stage import ADDED
            expected=(set(report['air_authoring']['baseline72_files'])|ADDED)-{'export-manifest.json'}
        if report.get('own_taunt'):
            from scripts.subzero.taunt_stage import outer_guard, ADDED
            outer_guard(PACKAGE)
            expected=(set(report['taunt_authoring']['baseline84_files'])|ADDED)-{'export-manifest.json'}
        if report.get('own_source_head_UI'):
            from scripts.subzero.head_ui_contract import outer_guard as UI_guard, ADDED as UI_ADDED
            UI_guard(PACKAGE)
            expected |= UI_ADDED
        if report.get('own_original_menus'):
            from scripts.subzero.menu_contract import outer_guard as menu_guard, ADDED as MENU_ADDED
            menu_guard(PACKAGE)
            expected |= MENU_ADDED
        self.assertEqual(set(report['files']),expected)
        for name,entry in report['files'].items():
            data=(PACKAGE/name).read_bytes()
            self.assertEqual(len(data),entry['bytes'])
            self.assertEqual(hashlib.sha256(data).hexdigest(),entry['sha256'])
        self.assertEqual(hashlib.sha256((PACKAGE/'subzero.blend').read_bytes()).hexdigest(),report['source_blend_sha256'])

    def test_native_joint_contract_and_resource_chains_are_valid(self):
        profile=load_profile(PACKAGE/'profile.json')
        self.assertEqual(len(profile['joints']),26)
        self.assertEqual(profile['engine']['descriptor_joint_count'],26)
        for name in ('main','character'):
            data=(PACKAGE/f'{name}.bin').read_bytes()
            fields=chain(data,profile['donor'][name]['table_head'])
            self.assertEqual(len(fields),len(set(fields)))
            self.assertTrue(all(0<=field<len(data)-3 for field in fields))

    def test_actual_source_adaptation_and_unobserved_gameplay_are_not_misrepresented(self):
        sources=json.loads((PACKAGE/'sources.json').read_text())
        report=json.loads((PACKAGE/'export-manifest.json').read_text())
        self.assertEqual(sources['mesh_basis']['game'],'Mortal Kombat 4')
        self.assertEqual(sources['visual_guide']['role'],'Visual guide only; mobile geometry is not used')
        self.assertEqual(report['signature_ice_shot'],'implemented_offline_runtime_unverified')
        self.assertEqual(report['model_source_kind'],'MK4 N64 ninja mesh adapted to SubZero using supplied MKX Klassic visual guide')
        imported=report['imported_mesh']
        self.assertEqual(imported['missing_original_faces'],[])
        self.assertTrue(imported['native_rest_rig_preserved'])
        for slot in ('IDLE','ICE_SHOT_GROUND','ICE_SHOT_AIR'):
            self.assertEqual(report['files']['animations/'+slot+'.bin']['sha256'],imported['preserved_actions'][slot]['sha256'])

    def test_native_diffuse_payloads_are_present_and_within_surface_budget(self):
        report=json.loads((PACKAGE/'export-manifest.json').read_text())
        body=(PACKAGE/'character.bin').read_bytes();textures=report['model']['textures']
        self.assertGreater(len(textures),1)
        for texture in textures:
            self.assertEqual(texture['format'],'RGBA16')
            self.assertLessEqual(texture['bytes'],4096)
            self.assertEqual(texture['bytes'],texture['width']*texture['height']*2)
            data=body[texture['offset']:texture['offset']+texture['bytes']]
            self.assertEqual(len(data),texture['bytes'])
            self.assertEqual(hashlib.sha256(data).hexdigest(),texture['sha256'])
        self.assertLess(len(body),0x3FFFC)


if __name__=='__main__':unittest.main()
