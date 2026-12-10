"""Focused regression for stale legacy-Action preview selection."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.skellington.preview_binding_selection_v1 import resolve_actions


def action(name,hit=False):
    return SimpleNamespace(name=name,pose_markers=[SimpleNamespace(name='HIT_1_ON')]if hit else [])


class PreviewBindings(unittest.TestCase):
    def test_active_take_wins_when_old_action_also_exists(self):
        current = action('SKELLINGTON_FB_SINGLE_JUMP_F_35_V4')
        old = action('SKELLINGTON_JUMP')
        selected = resolve_actions({'JUMP':{'action':current.name}},
                                   {old.name:old,current.name:current},'JUMP')
        self.assertIs(selected[0][1],current)

    def test_missing_active_take_cannot_fall_back_to_old_action(self):
        with self.assertRaisesRegex(ValueError,'Missing actively bound'):
            resolve_actions({'JUMP':{'action':'SKELLINGTON_FB_SINGLE_JUMP_F_35_V4'}},
                            {'SKELLINGTON_JUMP':action('SKELLINGTON_JUMP')},'JUMP')

    def test_unbound_slot_cannot_be_resolved_by_name(self):
        with self.assertRaisesRegex(ValueError,'No active'):
            resolve_actions({}, {'SKELLINGTON_JUMP':action('SKELLINGTON_JUMP')},'JUMP')

    def test_melee_uses_bound_markers_instead_of_action_prefix(self):
        a,b = action('CUSTOM_PUNCH',True),action('CUSTOM_SPECIAL',True)
        selected = resolve_actions({'JAB1':{'action':a.name},'USP_GROUND':{'action':b.name}},
                                   {a.name:a,b.name:b},'MELEE')
        self.assertEqual(selected,[('JAB1',a)])


if __name__ == '__main__':
    unittest.main()
