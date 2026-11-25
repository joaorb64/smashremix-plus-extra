"""Run-event timelines must follow the exported poses rather than source FPS."""
import unittest

from scripts.humanoid.locomotion import build_locomotion_data


class LocomotionEventTests(unittest.TestCase):
    def test_native_cycle_and_retimed_crop(self):
        report = {"source_start": 0, "source_end": 46, "duration_ticks": 46, "loop": True}
        markers = [("RUN_STEP_LEFT", 0), ("RUN_STEP_RIGHT", 23)]
        assembly, timing = build_locomotion_data(markers, report)
        self.assertEqual(timing, {"RUN_STEP_LEFT": 0, "RUN_STEP_RIGHT": 23, "RUN_DURATION": 46})
        self.assertIn(b"scope BorisLocomotionData:", assembly)
        self.assertIn(b"constant RUN_STEP_RIGHT(23)", assembly)
        # Shift/crop the source and halve its duration: event frames follow
        # actual exported samples, not an assumed frame-zero or FPS origin.
        report.update(source_start=10, source_end=56, duration_ticks=24)
        _, timing = build_locomotion_data([("RUN_STEP_LEFT", 10), ("RUN_STEP_RIGHT", 33)], report)
        self.assertEqual(timing, {"RUN_STEP_LEFT": 0, "RUN_STEP_RIGHT": 12, "RUN_DURATION": 24})

    def test_invalid_event_positions_and_timelines_fail(self):
        report = {"source_start": 0, "source_end": 46, "duration_ticks": 46, "loop": True}
        for markers in (
                [], [("RUN_STEP_LEFT", 0)],
                [("RUN_STEP_LEFT", 0), ("RUN_STEP_LEFT", 1), ("RUN_STEP_RIGHT", 23)],
                [("RUN_STEP_LEFT", 23), ("RUN_STEP_RIGHT", 0)],
                [("RUN_STEP_LEFT", 0), ("RUN_STEP_RIGHT", 0)],
                [("RUN_STEP_LEFT", -1), ("RUN_STEP_RIGHT", 23)],
                [("RUN_STEP_LEFT", 0), ("RUN_STEP_RIGHT", 46)],
                [("RUN_STEP_LEFT", 0), ("RUN_STEP_RIGHT", 23.5)],
                [("RUN_STEP_LEFT", 0), ("RUN_STEP_RIGHT", float("nan"))]):
            with self.subTest(markers=markers), self.assertRaises(ValueError):
                build_locomotion_data(markers, report)
        markers = [("RUN_STEP_LEFT", 0), ("RUN_STEP_RIGHT", 23)]
        for field, value in (("loop", False), ("duration_ticks", 0), ("duration_ticks", True),
                             ("duration_ticks", 65536), ("source_end", 0), ("source_start", float("inf"))):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                build_locomotion_data(markers, {**report, field: value})


if __name__ == "__main__":
    unittest.main()
