"""Regressions for appended Blitz Actions alongside preserved legacy Actions."""
from types import SimpleNamespace
import unittest
from scripts.blitz.preview_binding_selection_v1 import resolve_actions


def action(name,hit=False):
    return SimpleNamespace(name=name,pose_markers=[SimpleNamespace(name='HIT_1_ON')] if hit else [])


class PreviewBindings(unittest.TestCase):
    def test_active_append_wins_over_retained_original(self):
        old=action('BLITZ_DASH');new=action('BLITZ_MOVEMENT_POLISH_V2_DASH')
        actual=resolve_actions({'DASH':{'action':new.name}}, {old.name:old,new.name:new}, 'DASH')
        self.assertIs(actual[0][1],new)

    def test_missing_active_action_does_not_fall_back(self):
        old=action('BLITZ_DASH')
        with self.assertRaisesRegex(ValueError,'Missing actively bound'):
            resolve_actions({'DASH':{'action':'BLITZ_MOVEMENT_POLISH_V2_DASH'}},{old.name:old},'DASH')

    def test_melee_uses_active_slots_and_excludes_special_markers(self):
        old=action('BLITZ_JAB1',True);new=action('BLITZ_LAYER_JAB1',True)
        dsp=action('BLITZ_LAYER_DSP_GROUND',True)
        actual=resolve_actions({'JAB1':{'action':new.name},'DSP_GROUND':{'action':dsp.name}},
            {old.name:old,new.name:new,dsp.name:dsp},'MELEE')
        self.assertEqual(actual,[('JAB1',new)])

    def test_unbound_legacy_action_is_not_a_slot(self):
        old=action('BLITZ_IDLE')
        with self.assertRaisesRegex(ValueError,'No active Blitz animation binding'):
            resolve_actions({'DASH':{'action':'NEW'}},{old.name:old},'IDLE')


if __name__=='__main__':unittest.main()
