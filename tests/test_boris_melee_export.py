"""Validate Slapper action coverage, marker timing and export failure modes."""
from __future__ import annotations

import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.boris.melee import (load_melee, validate_melee, action_schedule,
                                  build_melee_data, MELEE_SLOTS, COVERED_ACTIONS,
                                  EMPTY_ACTIONS, SMASH_ACTIONS, hand_scale)
from scripts.humanoid.bindings import load_bindings, OUTPUTS


class MeleeExportTests(unittest.TestCase):
    def setUp(self):
        self.config = load_melee(ROOT / "extra_characters/Boris/melee.json")
        self.moves = {m["slot"]: m for m in self.config["moves"]}
        self.schedules = {slot: self.schedule(move) for slot, move in self.moves.items()}
        self.model = {"hand_variants": {
            f"slapper_{size}x_{side}": dict(joint=joint, size_class=size, scale=hand_scale(self.config,size),
                display_offset=(size * 4 + joint) * 8)
            for size in (2, 4) for side, joint in (("l", 6), ("r", 12))}}

    def schedule(self, move, markers=None, **report_changes):
        report = dict(source_start=0, source_end=move["duration"],
                      duration_ticks=move["duration"], loop=move["loop"])
        report.update(report_changes)
        return action_schedule(move, list(move["markers"].items()) if markers is None else markers, report)

    def test_every_reachable_melee_slot_is_bound_and_presentation_covers_empty_aliases(self):
        bindings = load_bindings(ROOT / "extra_characters/Boris/animation_sources.json")
        for slot in MELEE_SLOTS:
            self.assertEqual(bindings[slot], {"action": self.moves[slot]["action"],
                                             "loop": slot == "RAPID_LOOP"})
            self.assertIn(f"animations/{slot}.bin", OUTPUTS)
        self.assertIn("melee_data.asm", OUTPUTS)
        self.assertIn("BorisLedgeData.asm", OUTPUTS)
        _, report = build_melee_data(self.config, self.schedules, self.model)
        self.assertEqual(set(map(int, report["action_sizes"])), COVERED_ACTIONS)
        for action in COVERED_ACTIONS:
            self.assertEqual(report["action_sizes"][str(action)], 4 if action in SMASH_ACTIONS else 2)
        for action in (0xA, 0x1F, 0x20, 0x35, 0xE4, 0xE5, 0xE6, 0xE7, 0xE8, 0xE9):
            self.assertNotIn(str(action), report["action_sizes"])
        self.assertEqual(set(self.config["unchanged_empty_actions"]), EMPTY_ACTIONS)

    def test_actual_scales_are_configurable_and_distinct_from_runtime_classes(self):
        config, model = copy.deepcopy(self.config), copy.deepcopy(self.model)
        config['hand_scales'] = {'normal': 1.1, 'smash': 1.8}
        for variant in model['hand_variants'].values():
            variant['scale'] = hand_scale(config, variant['size_class'])
        asm, report = build_melee_data(config, self.schedules, model)
        self.assertEqual(report['hand_scales'], config['hand_scales'])
        self.assertEqual(report['moves']['JAB1']['scale'], 1.1)
        self.assertEqual(report['moves']['FSMASH']['scale'], 1.8)
        self.assertEqual(report['moves']['JAB1']['size'], 2)
        self.assertEqual(report['moves']['FSMASH']['size'], 4)
        self.assertIn(b'RIGHT_2X_DISPLAY', asm)
        self.assertIn(b'RIGHT_4X_DISPLAY', asm)
        self.assertEqual(report['action_sizes']['190'], 2)
        self.assertEqual(report['action_sizes']['204'], 4)

    def test_rejects_invalid_config_scales_and_source_config_scale_mismatches(self):
        for scales in (None, {}, {'normal': 1.25}, {'normal': 1.25, 'smash': 2, 'extra': 3},
                       {'normal': 2, 'smash': 2}, {'normal': 2, 'smash': 1.25}):
            config = copy.deepcopy(self.config)
            config['hand_scales'] = scales
            with self.subTest(scales=scales), self.assertRaisesRegex(ValueError, 'scale'):
                validate_melee(config)
        for key in ('normal','smash'):
            for scale in (0, -1, True, '1.25', float('nan'), float('inf')):
                config = copy.deepcopy(self.config)
                config['hand_scales'][key] = scale
                with self.subTest(key=key,scale=scale), self.assertRaisesRegex(ValueError, 'scale'):
                    validate_melee(config)
        for key in self.model['hand_variants']:
            for scale in (None, float('nan'), float('inf'), True, '1.25', 3.25):
                model = copy.deepcopy(self.model)
                model['hand_variants'][key]['scale'] = scale
                with self.subTest(key=key,scale=scale), self.assertRaisesRegex(ValueError, 'configured scale'):
                    build_melee_data(self.config,self.schedules,model)
            model = copy.deepcopy(self.model)
            model['hand_variants'][key]['size_class'] = 4 if model['hand_variants'][key]['size_class'] == 2 else 2
            with self.assertRaisesRegex(ValueError, 'configured scale'):
                build_melee_data(self.config,self.schedules,model)

    def test_saved_markers_override_authoring_hints_and_resample_as_animation_does(self):
        move = self.moves["JAB1"]
        markers = [("HIT_1_ON", 110), ("HIT_1_OFF", 118), ("CHAIN_OPEN", 120)]
        schedule = self.schedule(move, markers, source_start=100, source_end=144)
        self.assertEqual(schedule, dict(HIT_1_ON=5, HIT_1_OFF=9, CHAIN_OPEN=10, DURATION=22))
        self.assertNotEqual(schedule["CHAIN_OPEN"], move["markers"]["CHAIN_OPEN"])

    def test_hit_windows_fail_closed_for_missing_duplicate_nonfinite_fractional_and_end_events(self):
        move = self.moves["JAB1"]
        baseline = list(move["markers"].items())
        bad = [baseline[:-1], baseline + [baseline[0]],
               [("HIT_1_ON", float("nan")), *baseline[1:]],
               [("HIT_1_ON", 5.5), *baseline[1:]],
               [("HIT_1_ON", 10), *baseline[1:]],
               [baseline[0], ("HIT_1_OFF", 22), baseline[2]],
               [baseline[0], baseline[1], ("CHAIN_OPEN", 8)]]
        for markers in bad:
            with self.subTest(markers=markers), self.assertRaises(ValueError):
                self.schedule(move, markers)
        with self.assertRaises(ValueError):
            self.schedule(move, loop=True)

    def test_aerial_autocancel_covers_hits_and_rapid_release_follows_clear(self):
        move = self.moves["FAIR"]
        for on, off in ((8, 29), (7, 14), (29, 7)):
            markers = {**move["markers"], "LANDING_ON": on, "LANDING_OFF": off}
            with self.assertRaises(ValueError):
                self.schedule(move, markers.items())
        rapid = self.moves["RAPID_LOOP"]
        with self.assertRaises(ValueError):
            self.schedule(rapid, {**rapid["markers"], "LOOP_CHECK": 11}.items())
        asm, _ = build_melee_data(self.config, self.schedules, self.model)
        self.assertIn(b"Moveset.GO_TO(RAPID_LOOP_moveset)", asm)
        self.assertEqual(asm.count(b"dw 0x94000000"), 1)

    def test_rejects_wrong_sizes_foot_hitboxes_hidden_tracks_and_missing_mesh(self):
        for field, value in (("size", 4), ("flags", 0x40000001)):
            config = copy.deepcopy(self.config)
            config["moves"][0][field] = value
            with self.assertRaises(ValueError):
                validate_melee(config)
        config = copy.deepcopy(self.config)
        config["moves"][0]["hits"][0]["hand"] = "foot"
        with self.assertRaises(ValueError):
            validate_melee(config)
        for key in self.model["hand_variants"]:
            model = copy.deepcopy(self.model)
            del model["hand_variants"][key]
            with self.assertRaises(ValueError):
                build_melee_data(self.config, self.schedules, model)

    def test_regenerating_timing_does_not_silently_use_incomplete_schedules(self):
        for slot in MELEE_SLOTS:
            schedules = dict(self.schedules)
            del schedules[slot]
            with self.assertRaises(ValueError):
                build_melee_data(self.config, schedules, self.model)


if __name__ == "__main__":
    unittest.main()
