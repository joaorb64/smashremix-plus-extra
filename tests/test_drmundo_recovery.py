"""Original recovery source/physical windows and strict packed-image identity."""
import copy
import hashlib
import json
from pathlib import Path
import unittest
import tempfile
from scripts.drmundo.image_identity import relocation
from scripts.drmundo.recovery_data import RECOVERY,markers,move_data,BASELINE_MODEL,BASELINE_PROFILE
from scripts.drmundo.signature_data import artifact_digest
from scripts.drmundo.recovery_stage import CHANGED_BASELINE
from scripts.drmundo.runtime_ledger import select,qualify


class MundoRecoveryDataTests(unittest.TestCase):
    def test_installed_recovery_preserves_the_complete_classic_source_bank_and_geometry(self):
        package=Path(__file__).resolve().parents[1]/'extra_characters/DrMundo';m=json.loads((package/'source-manifest.json').read_text())
        if not m.get('own_recovery'):self.skipTest('Reviewed recovery not installed')
        if m.get('own_air_motions'):
            from scripts.drmundo.air_stage import outer_guard
            outer_guard(package,m)
        self.assertEqual(len(m['animations']),60 if m.get('own_original_arrival')else 58 if m.get('own_menu_acting')else 54 if m.get('own_taunt')else 53 if m.get('own_air_motions')else 43 if m.get('own_major_motions')else 36 if m.get('own_dash')else 35 if m.get('own_grabs')else 31 if m.get('own_combat')else 16 if m.get('own_attacks')else 9);self.assertEqual(len(m['generated_files'])+1,265 if m.get('own_original_arrival')else 261 if m.get('own_menu_acting')else 255 if m.get('own_source_hud')else 253 if m.get('own_taunt')else 250 if m.get('own_air_motions')else 239 if m.get('own_major_motions')else 231 if m.get('own_dash')else 229 if m.get('own_grabs')else 223 if m.get('own_combat')else 206 if m.get('own_attacks')else 197 if m.get('recovery_runtime_reference')else 196)
        for path,expected in [('character.bin',BASELINE_MODEL),('profile.json',BASELINE_PROFILE)]:self.assertEqual(hashlib.sha256((package/path).read_bytes()).hexdigest(),expected)
        for name,expected in m['recovery_authoring']['baseline191_files'].items():
            if name not in CHANGED_BASELINE:self.assertEqual(artifact_digest(name,(package/name).read_bytes()),expected,name)
        g=m['recovery_geometry'];self.assertEqual((g['actual_native_faces'],g['original_source_weapon_faces'],g['source_attributed_held_uv_weapon_faces']),(5295,86,104))
        self.assertLessEqual(g['maximum_contact_outside_native'],0);self.assertLessEqual(g['maximum_body_hurtbox_outside_native'],0)
        self.assertLessEqual(g['maximum_sole_height_delta_native'],2);self.assertGreaterEqual(g['minimum_body_floor_delta_native'],-2)

    def test_qualified_runtime_mutation_is_rejected_before_routine_export(self):
        root=Path(__file__).resolve().parents[1];reference=root/'artifacts/drmundo/builds/20261126-222500-167965/source-inputs/DrMundoRecovery.asm'
        # Use the actual qualified source when present; the exact identity
        # validator remains exercised with a fixed reference on clean clones.
        raw=(root/'extra_characters/DrMundo/DrMundoRecovery.asm').read_bytes()
        record=qualify(reference)if reference.is_file()else dict(schema='drmundo-qualified-recovery-runtime-v1',path='DrMundoRecovery.asm',artifact_sha256=artifact_digest('DrMundoRecovery.asm',raw))
        with tempfile.TemporaryDirectory()as temporary:
            package=Path(temporary);path=package/'DrMundoRecovery.asm';path.write_bytes(raw)
            (package/'source-manifest.json').write_text(json.dumps(dict(recovery_runtime_reference=record)))
            self.assertEqual(select(package)[0],raw)
            path.write_bytes(raw.replace(b'constant TAG(0x4D520000)',b'constant TAG(0x4D530000)',1))
            with self.assertRaisesRegex(ValueError,'qualified reference'):select(package)

    def test_only_proven_named_image_paths_can_relocate_without_content_change(self):
        original=dict(properties=dict(filepath='//old/body.png',filepath_raw='//old/body.png',alpha_mode='STRAIGHT'),
            resolved_filepaths=dict(filepath='C:/source/body.png',filepath_raw='C:/source/body.png'),packed_sha256='1'*64,actual_pixel_sha256='2'*64,pixel_count=4096)
        candidate=copy.deepcopy(original);candidate['properties'].update(filepath='//new/body.png',filepath_raw='//new/body.png')
        proof=relocation('body_0_0.png',original,candidate);self.assertTrue(proof['all_other_image_properties_exact']);self.assertEqual(proof['original_locators']['filepath'],'//old/body.png')
        for change in ('pixel','packed','alpha','identity','unpacked','other_name'):
            with self.subTest(change=change):
                after=copy.deepcopy(candidate);name='body_0_0.png'
                if change=='pixel':after['actual_pixel_sha256']='3'*64
                elif change=='packed':after['packed_sha256']='4'*64
                elif change=='alpha':after['properties']['alpha_mode']='PREMUL'
                elif change=='identity':after['resolved_filepaths']['filepath']='C:/different/body.png'
                elif change=='unpacked':after['packed_sha256']=None
                else:name='classic_0_0.png'
                self.assertIsNone(relocation(name,original,after))

    def test_finite_physical_two_box_recovery_uses_exact_source_markers(self):
        clips={s:dict(report=dict(duration_ticks=r['duration'],source_fps=60,source_start=0,loop=r.get('loop',False)),markers=list(markers(s).items()))for s,r in RECOVERY.items()}
        geometry={name:dict(engine_joint=joint,center=(1,2,3),radius=200)for name,joint in [('cleaver',16),('body',6)]}
        data=move_data(clips,geometry);self.assertEqual(data.count(b'Moveset.HITBOX('),4);self.assertNotIn(b'LOOP(',data);self.assertNotIn(b'GO_TO(',data)
        self.assertIn(b'float32 11.0,58.0',data);self.assertEqual(data.count(b'Moveset.WAIT(10)'),2)
        clips['USP_AIR']['markers']=[('END',40),('LAUNCH',7),('HIT_ON',8),('HIT_OFF',19)]
        with self.assertRaisesRegex(ValueError,'marker'):move_data(clips,geometry)


if __name__=='__main__':unittest.main()
