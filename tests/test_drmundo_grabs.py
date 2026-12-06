"""Source-derived free-left-palm events and the protected classic223 ledger."""
import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from scripts.drmundo.grab_data import GRABS, markers
from scripts.drmundo.grabs_moves import move_data
from scripts.drmundo.grabs_stage import guard

PACKAGE = Path(__file__).resolve().parents[1]/'extra_characters/DrMundo'


class MundoGrabDataTests(unittest.TestCase):
    def inputs(self):
        clips = {slot: dict(report=dict(duration_ticks=row['duration'], source_fps=60,
                        source_start=0, loop=False), markers=list(markers(slot).items()))
                 for slot, row in GRABS.items()}
        geometry = dict(fist_left=dict(center=[70, -16, -11], radius=99,
                        engine_joint=10, actual_native_faces=261), maximum_contact_outside_native=-2.115)
        return clips, geometry

    def test_finite_free_left_search_and_release_with_no_prerelease_melee_damage(self):
        clips, geometry = self.inputs(); data = move_data(clips, geometry)
        self.assertEqual(data.count(b'Moveset.HITBOX('), 1)
        self.assertIn(b'HITBOX(10,0,0,70,-16,-11,99,1,1,0,', data)
        self.assertEqual(data.count(b'Moveset.END()'), 4)
        self.assertNotIn(b'LOOP(', data); self.assertNotIn(b'GO_TO(', data)
        self.assertIn(b'Moveset.WAIT(10)', data); self.assertIn(b'Moveset.WAIT(4)', data)
        self.assertIn(b'Moveset.WAIT(20)', data); self.assertIn(b'Moveset.WAIT(22)', data)
        self.assertIn(b'0x5C000001', data); self.assertIn(b'0x5C000002', data)
        self.assertIn(b'dw 0x34,9,50,65,0,40,0', data)
        self.assertIn(b'dw 0x34,10,45,70,0,45,0', data)

    def test_wrong_hand_local_point_or_source_release_marker_cannot_export(self):
        clips, geometry = self.inputs()
        for change in ('hand', 'point', 'outside'):
            altered = copy.deepcopy(geometry)
            if change == 'hand': altered['fist_left']['engine_joint'] = 16
            elif change == 'point': altered['fist_left']['center'] = [0, 0, 0]
            else: altered['maximum_contact_outside_native'] = .01
            with self.assertRaises(ValueError): move_data(clips, altered)
        clips['THROW_B']['markers'] = [(name, tick+1 if name == 'RELEASE' else tick)
                                      for name, tick in clips['THROW_B']['markers']]
        with self.assertRaisesRegex(ValueError, 'marker'): move_data(clips, geometry)

    def installed(self):
        manifest = json.loads((PACKAGE/'source-manifest.json').read_text())
        if not manifest.get('own_grabs'): self.skipTest('Reviewed grab matched set is not installed')
        return manifest

    def test_installed229_preserves223_art_kit_31_clips_32_actions_and_A8_sentinel(self):
        manifest = self.installed(); guard(PACKAGE, manifest)
        if manifest.get('own_air_motions'):
            from scripts.drmundo.air_stage import outer_guard
            outer_guard(PACKAGE,manifest)
        self.assertEqual(len(manifest['generated_files'])+1, 265 if manifest.get('own_original_arrival')else 261 if manifest.get('own_menu_acting')else 255 if manifest.get('own_source_hud')else 253 if manifest.get('own_taunt')else 250 if manifest.get('own_air_motions')else 239 if manifest.get('own_major_motions')else 231 if manifest.get('own_dash')else 229)
        self.assertEqual(len(manifest['animations']), 60 if manifest.get('own_original_arrival')else 58 if manifest.get('own_menu_acting')else 54 if manifest.get('own_taunt')else 53 if manifest.get('own_air_motions')else 43 if manifest.get('own_major_motions')else 36 if manifest.get('own_dash')else 35)
        author = manifest['grab_authoring']
        self.assertEqual((len(author['original_native_clips']), len(author['original_pose_markers'])), (31, 32))
        self.assertTrue(author['original_right_held_cleaver_preserved'])
        self.assertEqual(author['native_wait_sentinel'], 0x3FE)
        self.assertTrue(author['wait_retains_terminal_pull'])
        self.assertNotIn('GRAB_WAIT', manifest['animations'])

    def test_old_bonesaw_runtime_cannot_be_rebased_by_new_grab_overlay(self):
        manifest = self.installed()
        with tempfile.TemporaryDirectory() as temporary:
            stage = Path(temporary)/'package'; shutil.copytree(PACKAGE, stage)
            path = stage/'DrMundoSpecials.asm'; path.write_bytes(path.read_bytes()+b'\n// unreviewed bonesaw edit\n')
            with self.assertRaisesRegex(ValueError, 'protected223'): guard(stage, manifest)


if __name__ == '__main__': unittest.main()
