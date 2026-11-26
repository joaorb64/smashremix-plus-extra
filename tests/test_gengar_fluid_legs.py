"""Check native packed leg motion, intact limbs and restrained ghost timing."""
import json
import math
import unittest

from scripts.gengar_figatree_runtime import decode_tracks, simulate
from scripts.gengar_runtime_layout import PACKAGE, CHARACTER, BIND_LOCAL


CLIPS = (
    'DASH', 'WALK_1', 'WALK_2', 'WALK_3', 'RUN', 'RUN_BRAKE', 'WALK_END',
    'TURN', 'TURN_RUN', 'HOVER_JUMP', 'HOVER_FALL', 'FALL_SPECIAL',
    'PLAT_DROP', 'HOVER_LANDING',
    'FLIGHT_LIFT_1', 'FLIGHT_LIFT_2', 'FLIGHT_LIFT_3', 'FLIGHT_LIFT_4', 'FLIGHT_LIFT_5',
)
LEGS = (19, 20, 21, 25, 26, 27)


class GengarFluidLegTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = json.loads((PACKAGE / 'ghost-pose-book.json').read_text())['clips']
        cls.model = CHARACTER.read_bytes()
        cls.data = {stem: (PACKAGE / 'animations' / f'{stem}.bin').read_bytes() for stem in CLIPS}
        cls.tracks = {stem: decode_tracks(data, cls.book[stem]['flags']) for stem, data in cls.data.items()}

    def test_each_flight_leg_articulates_without_stretch_or_extra_axes(self):
        for stem, tracks in self.tracks.items():
            for joint in LEGS:
                with self.subTest(stem=stem, joint=joint):
                    rows = tracks[joint]
                    self.assertEqual({len(row) for row in rows}, {3})
                    self.assertGreater(max(row[0] for row in rows) - min(row[0] for row in rows), 8)
                    self.assertLessEqual(max(row[0] for row in rows) - min(row[0] for row in rows), 200)
                    for axis in (1, 2):
                        self.assertEqual(len({row[axis] for row in rows}), 1)
                    self.assertLess(max(abs(b[0] - a[0]) for a, b in zip(rows, rows[1:])), 72)

    def test_feet_keep_a_bent_floating_pose_through_every_target_frame(self):
        for stem, tracks in self.tracks.items():
            right = [math.degrees(row[0] / 512 - BIND_LOCAL[20][3]) for row in tracks[20]]
            left = [math.degrees(row[0] / 512 - BIND_LOCAL[26][3]) for row in tracks[26]]
            with self.subTest(stem=stem):
                self.assertTrue(all(-42 < value < -10 for value in right))
                self.assertTrue(all(10 < value < 42 for value in left))

    def test_native_limb_lengths_stay_constant_during_tuck_and_release(self):
        for stem, data in self.data.items():
            entry = self.book[stem]
            frames = sorted({0, entry['duration'], *(round(p['frame']) for p in entry['key_poses'])})
            poses = [simulate(data, self.model, frame, entry['flags'])['world'] for frame in frames]
            for parent, child in ((19, 20), (20, 21), (25, 26), (26, 27)):
                lengths = [math.dist(tuple(world[parent][axis][3] for axis in range(3)),
                                     tuple(world[child][axis][3] for axis in range(3))) for world in poses]
                with self.subTest(stem=stem, parent=parent, child=child):
                    self.assertLess(max(lengths) - min(lengths), 1e-6)

    def test_loop_seams_and_original_hover_joins_stay_exact(self):
        for stem, tracks in self.tracks.items():
            entry = self.book[stem]
            if entry['loop']:
                for joint in LEGS:
                    self.assertEqual(tracks[joint][0], tracks[joint][-1], (stem, joint))
            # Endpoints retain the prior relaxed knee tuck: drift/cruise22,
            # or neutral18 for the grounded brake/turn/landing joins.
            expected = 18 if stem in ('RUN_BRAKE', 'WALK_END', 'TURN', 'HOVER_LANDING') else 22
            for joint, sign in ((20, -1), (26, 1)):
                actual = math.degrees(tracks[joint][-1][0] / 512 - BIND_LOCAL[joint][3])
                self.assertAlmostEqual(actual, expected * sign, delta=.12, msg=stem)


if __name__ == '__main__':
    unittest.main()
