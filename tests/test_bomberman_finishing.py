import json
from pathlib import Path
import re
import unittest

import yaml
import numpy as np

from scripts.bomberman import owned_finishing80_v1 as F
from scripts.bomberman import bm64_package
from scripts.bomberman.runtime.audit_pose_contacts import FT, MF, worlds


class BombermanFinishingSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package = F.ROOT/'extra_characters/Bomberman'
        cls.has_movement = (cls.package / bm64_package.PROFILE).is_file()
        cls.checked = bm64_package.guard(cls.package) if cls.has_movement else F.guard(cls.package)
        cls.stage_clear = 'stage_clear_playtest' in cls.checked['manifest']
        cls.smashes = 'smash_revision' in cls.checked['manifest']
        cls.recovery = 'recovery_revision' in cls.checked['manifest']
        cls.aerials = 'aerial_crouch_revision' in cls.checked['manifest']

    def test_owned80_source_and_complete_motion_inventory(self):
        self.assertEqual(self.checked['physical_files'],
                         288 + (self.package / F.BACKUP).is_file() + 2 * self.has_movement)
        self.assertEqual(len(self.checked['profile']['complete80_Action_record_SHA256']), 80)
        self.assertEqual(len(self.checked['profile']['complete69_original_Action_record_SHA256']), 69)
        self.assertEqual(len(list((self.package/'animations').glob('*.bin'))), 199)

    def test_bm64_fall_and_both_jump_exits(self):
        if not self.has_movement:
            self.skipTest('Pre-BM64 source')
        movement = self.checked['movement']
        expected_slots = 12 + self.stage_clear + 3 * self.smashes + 3 * self.recovery + 8 * self.aerials
        self.assertEqual(movement['actions'], 80 + expected_slots)
        self.assertEqual(len(movement['movement_slots']), expected_slots)
        fighter = MF.load(self.package/'main.bin', self.package/'character.bin', 0x420, 0, 8, {})
        def decode(slot):
            packet = FT.load(fighter, (self.package/'animations'/(slot+'.bin')).read_bytes(), flags=1)
            self.assertIsNone(packet['note'])
            return worlds(fighter, packet)
        fall = decode('FALL')
        np.testing.assert_allclose(fall[0], fall[-1], atol=.01)
        exits = ['JUMP', 'JUMP_AERIAL']
        if self.recovery:
            exits.extend(('USP_GROUND', 'USP_AIR'))
            self.assertIn('Action.FallSpecial,File.BOMBERMAN_ANIM_FALL,BombermanMoves.quiet,0x1)',
                          (self.package/'main.asm').read_text())
        for slot in exits:
            with self.subTest(slot=slot):
                np.testing.assert_allclose(decode(slot)[-1], fall[0], atol=.01)
        # In profile the helmet used to hide both gloves. Keep the matched take's
        # forward and aft reach and its alternating boots across the whole loop.
        self.assertGreater(np.min(fall[:, 6, 2, 3] - fall[:, 12, 2, 3]), 50.)
        lead = fall[:, 18, 2, 3] - fall[:, 23, 2, 3]
        self.assertGreater(lead.max(), 35.)
        self.assertLess(lead.min(), -35.)

    def test_smash_recovery_and_forward_footwork(self):
        if not self.smashes:
            self.skipTest('Pre-smash revision')
        fighter = MF.load(self.package/'main.bin', self.package/'character.bin', 0x420, 0, 8, {})
        for slot, ticks in [('FSMASH', 38), ('USMASH', 40), ('DSMASH', 42)]:
            with self.subTest(slot=slot):
                flags = self.checked['movement']['clips'][slot]['flags']
                clip = FT.load(fighter, (self.package/'animations'/(slot+'.bin')).read_bytes(), flags=flags)
                self.assertIsNone(clip['note'])
                self.assertEqual(clip['frames'], ticks + 1)
                poses = worlds(fighter, clip)
                np.testing.assert_allclose(poses[0], poses[-1], atol=.04)
                if slot == 'FSMASH':
                    travel = np.array(clip['values']['TransN']['tz'])
                    self.assertTrue(np.all(np.diff(travel) >= 0))
                    self.assertEqual(travel[0], 0)
                    self.assertEqual(travel[16], 140)
                    self.assertEqual(travel[-1], travel[16])

    def test_aerial_and_crouch_transitions(self):
        if not self.aerials:
            self.skipTest('Pre-aerial revision')
        fighter = MF.load(self.package/'main.bin', self.package/'character.bin', 0x420, 0, 8, {})

        def poses(slot):
            clip = FT.load(fighter, (self.package/'animations'/(slot+'.bin')).read_bytes(), flags=1)
            self.assertIsNone(clip['note'])
            return worlds(fighter, clip)

        fall = poses('FALL')[0]
        for slot in ('NAIR', 'FAIR', 'BAIR', 'UAIR', 'DAIR'):
            with self.subTest(slot=slot):
                motion = poses(slot)
                np.testing.assert_allclose(motion[[0, -1]], [fall, fall], atol=.04)
        down, hold, up = [poses(s) for s in ('CROUCH_DOWN', 'CROUCH', 'CROUCH_UP')]
        idle = poses('IDLE')[0]
        for first, second in ((idle, down[0]), (down[-1], hold[0]), (hold[-1], hold[0]),
                              (hold[0], up[0]), (up[-1], idle)):
            np.testing.assert_allclose(first, second, atol=.04)
        self.assertGreater(idle[8, 1, 3] - hold[:, 8, 1, 3].max(), 45)
        for foot in (18, 23):
            drift = np.linalg.norm(hold[:, foot, :3, 3] - hold[0, foot, :3, 3], axis=1)
            self.assertLess(np.max(drift), 1)

    def test_doubled_bomb_resource_and_clearance(self):
        manifest = self.checked['manifest']['bomb']
        self.assertEqual(manifest['radius'], 60)
        self.assertEqual(manifest['owned_Hero_fireball']['visible_diameter_multiplier'], 2)
        self.assertEqual(manifest['playtest_map_bounds'],
                         [168, 0, -70, 82] if self.stage_clear else [210, -106, -106, 106])
        self.assertEqual(manifest['owned_Hero_fireball']['contact_radius'], 96)

    def test_grounded_bomb_scale_and_dash_translation_contract(self):
        manifest = self.checked['manifest']['bomb']
        self.assertEqual(manifest['owned_Hero_fireball']['contact_radius'], 96)
        special = (self.package/'BombermanSpecial.asm').read_text()
        if self.stage_clear:
            self.assertIn('dw 0x1C000000', special)
            self.assertEqual(manifest['floor_contact']['grounded_scale'], 1.3125)
        else:
            self.assertIn('lui t3, 0x3FE0 // grounded body meets the -106 map bound', special)
        main = (self.package/'main.asm').read_text()
        self.assertIn('Action.DashAttack,File.BOMBERMAN_ANIM_COMPAT_123,-1,0x40000001)', main)
        if self.recovery:
            fighter = MF.load(self.package/'main.bin', self.package/'character.bin', 0x420, 0, 8, {})
            clip = FT.load(fighter, (self.package/'animations/DASH_ATTACK.bin').read_bytes(), flags=0x40000001)
            travel = np.array(clip['values']['TransN']['tz'])
            self.assertGreater(travel[1], 15)
            self.assertTrue(np.all(np.diff(travel) >= 0))
            self.assertEqual(travel[20], 223)
            self.assertEqual(travel[-1], travel[20])
            idle = FT.load(fighter, (self.package/'animations/IDLE.bin').read_bytes(), flags=1)
            np.testing.assert_allclose(worlds(fighter, clip)[-1], worlds(fighter, idle)[0], atol=.04)

    def test_packed_stage_clear_turn_and_ready_return(self):
        if not self.stage_clear:
            self.skipTest('Pre-stage-clear source')
        fighter = MF.load(self.package/'main.bin', self.package/'character.bin', 0x420, 0, 8, {})
        def decode(slot):
            return worlds(fighter, FT.load(fighter, (self.package/'animations'/(slot+'.bin')).read_bytes(), flags=1))
        taunt = decode('TAUNT')
        idle = decode('IDLE')[0]
        self.assertEqual(len(taunt), 113)
        np.testing.assert_allclose(taunt[[0, -1]], np.stack((idle, idle)), atol=.04)
        root = taunt[:, 0]
        turns = np.rad2deg(np.unwrap(np.arctan2(root[:, 0, 2], root[:, 2, 2])))
        self.assertLess(turns[9] - turns[0], -35)
        self.assertAlmostEqual(turns[-1] - turns[0], 360., delta=1.)
        self.assertGreater(root[30, 1, 3] - root[0, 1, 3], 50)
        # Native linear key reduction can move a held joint within a fraction
        # of a game unit (the helmet stands 264 units tall).
        held = taunt[72:95] - taunt[94]
        self.assertLess(np.abs(held[:, :, :3, :3]).max(), .005)
        self.assertLess(np.linalg.norm(held[:, :, :3, 3], axis=2).max(), .65)

    def test_running_reversal_uses_real_displacement_at_its_facing_change(self):
        if 'run_turn_repair' not in self.checked['manifest']:
            self.skipTest('Pre-reversal repair')
        flags = self.checked['movement']['clips']['RUN_TURN']['flags']
        self.assertEqual(flags, 0x40000001)
        self.assertIn('Action.TurnRun,File.BOMBERMAN_ANIM_RUN_TURN,BombermanMoves.run_turn,0x40000001)',
                      (self.package/'main.asm').read_text())
        fighter = MF.load(self.package/'main.bin', self.package/'character.bin', 0x420, 0, 8, {})
        def path(slot):
            packet = FT.load(fighter, (self.package/'animations'/(slot+'.bin')).read_bytes(), flags=flags)
            self.assertIsNone(packet['note'])
            return packet['values']['TransN']['tz']
        inherited = path('COMPAT_022')
        skid = path('RUN_TURN')
        expected = np.interp(np.interp(np.arange(19), (0, 12, 18), (0, 14, 22)), np.arange(23), inherited)
        np.testing.assert_allclose(skid, expected, atol=.26)
        self.assertEqual(np.argmax(skid), 12)
        self.assertEqual(skid[0], skid[-1])

    def test_css_pose_and_synthetic_announcer(self):
        config = yaml.safe_load((self.package/'config.yaml').read_bytes())
        self.assertEqual(config['definitions']['select_pose'], 4)
        self.assertEqual(config['sounds']['7FF3'], 'announcer')
        self.assertEqual(config['announcer_fgm'], '7FF3')
        self.assertEqual(config['sounds_special']['7FF3']['sample_rate'], 16000)
        announcer = self.checked['profile']['announcer']
        self.assertEqual(announcer['kind'], 'synthetic offline Windows speech')
        self.assertFalse(announcer['actor_imitation'])
        self.assertIn('edit_menu_action_parameters(BOMBERMAN,4,File.BOMBERMAN_ANIM_TAUNT',
                      (self.package/'main.asm').read_text())

    def test_expanded_grab_and_throw_forces(self):
        grabs = (self.package/'grabs_data.asm').read_text()
        self.assertRegex(grabs, r'Moveset\.HITBOX\(16,0,0,3,2,1,65,')
        self.assertIn('throw_f_descriptor:\ndw 0x34,7,45,105,0,65,0', grabs)
        self.assertIn('throw_b_descriptor:\ndw 0x34,8,45,110,0,70,0', grabs)

    def test_modest_movement_speed_reduction(self):
        config = yaml.safe_load((self.package/'config.yaml').read_bytes())
        self.assertEqual(config['attributes']['dash_speed'], 50.)
        self.assertEqual(config['attributes']['run_speed'], 40.)

    def test_every_bound_motion_resource_exists(self):
        main = (self.package/'main.asm').read_text()
        bound = set(re.findall(r'File\.BOMBERMAN_ANIM_(\w+)', main))
        physical = {path.stem for path in (self.package/'animations').glob('*.bin')}
        self.assertEqual(len(bound), 192 if self.recovery else 193)
        self.assertFalse(bound-physical)


if __name__ == '__main__':
    unittest.main()
