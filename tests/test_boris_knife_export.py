"""The throwing motion's release/rearm timing must stay coupled to export."""
import copy
import unittest

from scripts.boris.weapons import load_weapons
from scripts.humanoid.knife_throw import KNIFE_MARKERS, KNIFE_SLOTS, build_knife_data
from scripts.humanoid.neutral_special import action_schedule


class KnifeExportTests(unittest.TestCase):
    def setUp(self):
        self.weapon = next(w for w in load_weapons() if w["key"] == "throwing_knife")
        self.attachment = {"joint": 12, "normal_display_offset": 0x1000}
        self.schedule = {"KNIFE_RELEASE": 12, "KNIFE_REARM": 28, "DURATION": 34}
        self.schedules = {slot: self.schedule.copy() for slot in KNIFE_SLOTS}

    def test_markers_convert_to_game_ticks_and_generate_runtime_contract(self):
        report = {"duration_ticks": 34, "source_start": 10, "source_fps": 30, "loop": False}
        schedule = action_schedule([("KNIFE_RELEASE", 16), ("KNIFE_REARM", 24)], report, KNIFE_MARKERS)
        self.assertEqual(schedule, self.schedule)
        data, metadata = build_knife_data(self.attachment, self.schedules, self.weapon)
        for declaration in (b"WEAPON_ID(9)", b"HAND_DISPLAY_OFFSET(0x00001000)",
                            b"RELEASE_FRAME(12)", b"REARM_FRAME(28)", b"DURATION(34)"):
            self.assertIn(declaration, data)
        self.assertEqual(metadata["schedule"], schedule)

    def test_transition_cannot_change_throw_or_rearm_phase(self):
        with self.assertRaisesRegex(ValueError, "Both ground and air"):
            build_knife_data(self.attachment, {"KNIFE_GROUND": self.schedule}, self.weapon)
        for name in self.schedule:
            schedules = copy.deepcopy(self.schedules)
            schedules["KNIFE_AIR"][name] += 1
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "must match"):
                build_knife_data(self.attachment, schedules, self.weapon)

    def test_release_and_rearm_cannot_escape_action_or_reverse_order(self):
        for release, rearm, duration in ((0, 28, 34), (28, 12, 34), (12, 12, 34),
                                         (12, 34, 34), (12, 28, 65536), (12.5, 28, 34)):
            schedule = dict(zip((*KNIFE_MARKERS, "DURATION"), (release, rearm, duration)))
            with self.subTest(schedule=schedule), self.assertRaisesRegex(ValueError, "ordered integer"):
                build_knife_data(self.attachment, {s: schedule for s in KNIFE_SLOTS}, self.weapon)

    def test_throw_rejects_burst_flash_or_wrong_attachment(self):
        variants = [{"angles_degrees": [0, 0]}, {"flash_duration": 3},
                    {"flash_mesh": "BorisMuzzleFlash"}, {"key": "rcp90"},
                    {"projectile": {"kind": "bullet"}}]
        for change in variants:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "one knife"):
                build_knife_data(self.attachment, self.schedules, dict(self.weapon, **change))
        for change in ({"joint": 11}, {"normal_display_offset": 0x1001},
                       {"normal_display_offset": 0x40000}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                build_knife_data(dict(self.attachment, **change), self.schedules, self.weapon)


if __name__ == "__main__":
    unittest.main()
