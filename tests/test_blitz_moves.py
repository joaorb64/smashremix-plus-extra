"""Marker/runtime contracts that can be checked without Blender or an emulator."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from scripts.blitz.bindings import PHASE1_SLOTS, LOOPS, load_bindings, output_files, build_model_data
from scripts.blitz.create_actions import TIMELINES, source_for, source_position
from scripts.blitz.moves import build_move_data, schedule, hit_command

ROOT = Path(__file__).resolve().parents[1]


def report(slot):
    duration, markers = TIMELINES[slot]
    return {'duration_ticks': duration, 'source_start': 0, 'source_end': duration,
            'markers': dict(markers)}


class BlitzMoveContracts(unittest.TestCase):
    def test_phase1_inventory_has_no_unexported_assets(self):
        bindings = load_bindings(ROOT / 'extra_characters/Blitz/animation_sources.json')
        self.assertTrue(set(PHASE1_SLOTS) <= set(bindings))
        phase1 = {slot: bindings[slot] for slot in PHASE1_SLOTS}
        outputs = output_files(phase1)
        self.assertNotIn('shield_pose.bin', outputs)
        self.assertEqual({x for x in outputs if x.startswith('animations/')},
                         {f'animations/{slot}.bin' for slot in PHASE1_SLOTS})

    def test_partial_special_install_is_rejected(self):
        bindings = {slot: {'action': 'BLITZ_' + slot, 'loop': slot in LOOPS} for slot in PHASE1_SLOTS}
        bindings['NSP_GROUND'] = {'action': 'BLITZ_NSP_GROUND', 'loop': False}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'bindings.json'
            path.write_text(json.dumps(bindings))
            with self.assertRaisesRegex(ValueError, 'installed together'):
                load_bindings(path)

    def test_phase1_generates_its_run_events_without_specials(self):
        data = build_move_data({slot: report(slot) for slot in PHASE1_SLOTS}, {}).decode()
        self.assertIn('constant RUN_STEP_RIGHT(16)', data)
        self.assertIn('RUN_moveset:', data)
        self.assertNotIn('NSP_moveset:', data)

    def test_generic_model_does_not_require_a_football(self):
        profile = json.loads((ROOT / 'extra_characters/Blitz/profile.json').read_text())
        data = build_model_data(profile, {'normal_hand_display': 128, 'empty_display': 136}).decode()
        self.assertIn('HAND_STRUCT_OFFSET(0x928)', data)
        self.assertNotIn('FOOTBALL', data)

    def test_fractional_marker_and_reversed_window_are_rejected(self):
        valid = report('JAB1')
        valid['markers']['HIT_1_ON'] = 5.5
        with self.assertRaisesRegex(ValueError, 'integer tick'):
            schedule(valid, ('HIT_1_ON', 'HIT_1_OFF'))
        valid = report('JAB1')
        valid['markers']['HIT_1_OFF'] = 4
        with self.assertRaisesRegex(ValueError, 'ordering'):
            schedule(valid, ('HIT_1_ON', 'HIT_1_OFF'))

    def test_projectile_and_tackle_timelines_are_identical_in_air(self):
        for family in ('NSP', 'USP', 'DSP'):
            self.assertEqual(TIMELINES[family + '_GROUND'], TIMELINES[family + '_AIR'])
        self.assertEqual(source_for('JAB1'), 'STIFF_ARM')
        self.assertEqual(source_for('DASH_ATTACK'), 'SHOULDER_CHARGE')
        self.assertEqual(source_for('DSP_AIR'), 'SPEAR_TACKLE')
        self.assertEqual(source_for('DAIR'), 'GROUND_DROP')

    def test_release_pose_and_marker_share_the_same_native_tick(self):
        for slot in ('NSP_GROUND', 'THROW_F', 'THROW_B'):
            duration, markers = TIMELINES[slot]
            tick = markers.get('BALL_RELEASE', markers.get('THROW_RELEASE'))
            self.assertAlmostEqual(source_position(slot, tick, duration), .5)

    def test_short_fighter_contact_uses_facing_relative_root(self):
        text = build_move_data({'JAB1': report('JAB1'), 'DASH_ATTACK': report('DASH_ATTACK')}, {}).decode()
        self.assertIn('Moveset.HITBOX(4, 1, 0, 0, 170, 180, 100', text)
        # Native group zero joins body and lower coverage into one victim record.
        self.assertIn('Moveset.HITBOX(10, 0, 0,', text)

    def test_special_lifecycle_constants_are_marker_driven(self):
        reports = {family + '_' + side: report(family + '_' + side)
                   for family in ('NSP', 'USP', 'DSP') for side in ('GROUND', 'AIR')}
        # A saved marker edit, independent of the one-time authoring defaults,
        # must become the native release event in both ground and air actions.
        for side in ('GROUND', 'AIR'):
            reports['NSP_' + side]['markers']['BALL_RELEASE'] = 11
        data = build_move_data(reports, {'variants': {'football': {'grip': [0, 0, 0]}}}).decode()
        self.assertIn('constant NSP_BALL_RELEASE(11)', data)
        self.assertIn('constant DSP_BRAKE(26)', data)
        self.assertIn('constant BALL_LIFETIME(48)', data)


if __name__ == '__main__':
    unittest.main()
