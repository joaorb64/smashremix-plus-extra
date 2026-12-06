"""Original physical dash timing, unchanged native root and protected229 kit."""
import copy
import hashlib
import json
from pathlib import Path
import unittest
from scripts.drmundo.dash_data import DASH,markers,native_clip,split_body,executable_root_bytes
from scripts.drmundo.dash_moves import move_data
from scripts.drmundo.dash_stage import guard

PACKAGE=Path(__file__).resolve().parents[1]/'extra_characters/DrMundo'


class MundoDashDataTests(unittest.TestCase):
    def inputs(self):
        clip=dict(report=dict(loop=False,duration_ticks=40,source_fps=60,source_start=0),markers=list(markers().items()))
        geometry=dict(physical_bounds={name:dict(engine_joint=joint,center_local_native=center,radius_native=radius,actual_native_faces=faces)
            for name,joint,center,radius,faces in [('cleaver',16,[-13,-150,-56],284,104),('shoulder',14,[83,12,28],142,285)]})
        reference=dict(callbacks=[0x800D94C4,0,0x800D8C14,0x800DDF44],owned_flags=0x40000001)
        return clip,geometry,reference

    def test_original_native_av_words_and_finite_physical_contact_share_one_group(self):
        clip,geometry,reference=self.inputs();data=move_data(clip,geometry,reference)
        self.assertIn(b'dw 0x50000000',data);self.assertIn(b'Moveset.AFTER(6)',data)
        self.assertIn(b'dw 0x98004C00,0,0,0',data);self.assertIn(b'dw 0x4C000029',data)
        self.assertIn(b'Moveset.WAIT(3)',data);self.assertIn(b'Moveset.WAIT(8)',data)
        self.assertIn(b'HITBOX(16,0,0,-13,-150,-56,284,1,1,12,',data)
        self.assertIn(b'HITBOX(14,1,0,83,12,28,142,1,1,8,',data)
        self.assertNotIn(b'edit_action(',data);self.assertNotIn(b'LOOP(',data);self.assertNotIn(b'GO_TO(',data)
        self.assertEqual(data.count(b'Moveset.END_HITBOXES()'),2);self.assertIn(b'0x40000001)',data)

    def test_wrong_phase_geometry_or_native_physics_reference_cannot_export(self):
        clip,geometry,reference=self.inputs();bad=copy.deepcopy(clip);bad['markers']=[(n,t+1 if n=='HIT_ON'else t)for n,t in bad['markers']]
        with self.assertRaisesRegex(ValueError,'marker'):move_data(bad,geometry,reference)
        bad=copy.deepcopy(geometry);bad['physical_bounds']['cleaver']['engine_joint']=10
        with self.assertRaisesRegex(ValueError,'geometry'):move_data(clip,bad,reference)
        bad=copy.deepcopy(reference);bad['callbacks'][2]=0x800D8BB4
        with self.assertRaisesRegex(ValueError,'C0 callbacks'):move_data(clip,geometry,bad)

    def installed(self):
        manifest=json.loads((PACKAGE/'source-manifest.json').read_text())
        if not manifest.get('own_dash'):self.skipTest('Reviewed dash matched set not installed')
        return manifest

    def test_installed231_preserves_all229_files_35_clips_and36_actions(self):
        manifest=self.installed();guard(PACKAGE,manifest)
        if manifest.get('own_air_motions'):
            from scripts.drmundo.air_stage import outer_guard
            outer_guard(PACKAGE,manifest)
        self.assertEqual((len(manifest['generated_files'])+1,len(manifest['animations'])),(265,60)if manifest.get('own_original_arrival')else(261,58)if manifest.get('own_menu_acting')else(255,54)if manifest.get('own_source_hud')else(253,54)if manifest.get('own_taunt')else(250,53)if manifest.get('own_air_motions')else(239,43)if manifest.get('own_major_motions')else(231,36))
        author=manifest['dash_authoring'];self.assertEqual((len(author['original_native_clips']),len(author['original_pose_markers'])),(35,36))
        for slot,expected in author['original_native_clips'].items():self.assertEqual(hashlib.sha256((PACKAGE/'animations'/(slot+'.bin')).read_bytes()).hexdigest(),expected)

    def test_actual_cubic_root_and_full_body_reconstruct_and_reject_one_byte_tamper(self):
        manifest=self.installed();author=manifest['dash_authoring'];root=bytes.fromhex(author['original_root_script_hex']);body=bytes.fromhex(manifest['dash_body_animation_hex']);native=(PACKAGE/'animations/DASH_ATTACK.bin').read_bytes()
        self.assertEqual(executable_root_bytes(root),48);self.assertEqual(len(root),2936)
        self.assertEqual(native_clip(body,root,author['native_reference']),native);split_body(native,body,author['native_reference'])
        changed=bytearray(root);changed[4]^=1
        with self.assertRaisesRegex(ValueError,'captured root'):native_clip(body,bytes(changed),author['native_reference'])


if __name__=='__main__':unittest.main()
