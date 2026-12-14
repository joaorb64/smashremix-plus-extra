import json
from pathlib import Path
import re
import unittest

import yaml

from scripts.bomberman import owned_finishing80_v1 as F


class BombermanFinishingSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package = F.ROOT/'extra_characters/Bomberman'
        cls.checked = F.guard(cls.package)

    def test_owned80_source_and_complete_motion_inventory(self):
        self.assertEqual(self.checked['physical_files'], 289)
        self.assertEqual(len(self.checked['profile']['complete80_Action_record_SHA256']), 80)
        self.assertEqual(len(self.checked['profile']['complete69_original_Action_record_SHA256']), 69)
        self.assertEqual(len(list((self.package/'animations').glob('*.bin'))), 199)

    def test_doubled_bomb_resource_and_clearance(self):
        manifest = self.checked['manifest']['bomb']
        self.assertEqual(manifest['radius'], 60)
        self.assertEqual(manifest['owned_Hero_fireball']['visible_diameter_multiplier'], 2)
        self.assertEqual(manifest['playtest_map_bounds'], [210, -106, -106, 106])
        self.assertEqual(manifest['owned_Hero_fireball']['contact_radius'], 96)

    def test_grounded_bomb_scale_and_dash_translation_contract(self):
        manifest = self.checked['manifest']['bomb']
        self.assertEqual(manifest['owned_Hero_fireball']['contact_radius'], 96)
        special = (self.package/'BombermanSpecial.asm').read_text()
        self.assertIn('lui t3, 0x3FE0 // grounded body meets the -106 map bound', special)
        main = (self.package/'main.asm').read_text()
        self.assertIn('Action.DashAttack,File.BOMBERMAN_ANIM_COMPAT_123,-1,0x40000001)', main)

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
        self.assertEqual(len(bound), 193)
        self.assertFalse(bound-physical)


if __name__ == '__main__':
    unittest.main()
