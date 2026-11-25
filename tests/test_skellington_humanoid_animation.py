"""Format fixtures and failure tests; these do not require Blender or a ROM."""

import math
import struct
import unittest

from scripts.skellington_humanoid.animation import (
    decode_track, decode_tracks, encode_track, pack_pose, serialize_tracks, unpack_pose,
)


REST = (0, 0, 0, 0, 1779, 0, 4096, 4096, 4096)


class AnimationFormatTests(unittest.TestCase):
    def test_native_captain_constant_rotation_loop(self):
        # Native relocData 1529, Captain CrouchIdle joint14. Literal words from:
        # https://github.com/VetriTheRetri/ssb-decomp-re/blob/main/src/relocData/1529_FTCaptainAnimCrouchIdle.c
        # SetValAfter ROTXYZ=(1538,-1003,119); Block160; Loop from operand to 0.
        fixture = bytes.fromhex("500e 0602 fc15 0077 0801 00a0 6800 fff2")
        track = decode_track(fixture)
        self.assertEqual(track.duration, 160)
        self.assertTrue(track.loop)
        for frame in (0, 159, 160, 320, 1601.5):
            self.assertEqual(track.sample(frame), (1538, -1003, 119, None, None, None, None, None, None))

    def test_known_linear_binary_and_timing(self):
        # Initial rotation zero, linearly target rx=1024 in 2 ticks, hold with
        # another zero-slope segment for 3 ticks, then End.
        fixture = bytes.fromhex("500e 0000 0000 0000 1003 0002 0400 1003 0003 0400 0000 0000")
        track = decode_track(fixture)
        self.assertEqual(track.duration, 5)
        self.assertFalse(track.loop)
        self.assertEqual([track.sample(t)[0] for t in (0, .5, 1, 2, 4, 5, 50)],
                         [0, 256, 512, 1024, 1024, 1024, 1024])

    def test_coordinate_units_and_signed_limits(self):
        values = (math.pi / 2, -math.pi, 0, 1.25, -12.5, 400, 1, 1, 1)
        packed = pack_pose(values)
        self.assertEqual(packed, (804, -1608, 0, 5, -50, 1600, 4096, 4096, 4096))
        self.assertLess(abs(unpack_pose(packed)[0] - math.pi / 2), 1 / 1024)
        for value in (float("nan"), float("inf"), 100000):
            with self.assertRaises(ValueError):
                pack_pose((value, *values[1:]))

    def test_lossless_linear_runs_and_loop_boundaries(self):
        samples = [tuple([rx, *REST[1:]]) for rx in (0, 10, 20, 20, 20, 10, 0)]
        data = encode_track(samples, loop=True)
        track = decode_track(data)
        self.assertEqual(track.duration, 6)
        for cycle in range(11):
            for frame, expected in enumerate(samples[:-1]):
                self.assertEqual(track.sample(cycle * 6 + frame), expected)
        self.assertEqual(track.sample(6.5)[0], 5)
        self.assertEqual(len(track.segments), 3)

    def test_static_track_initializes_all_channels(self):
        data = encode_track([REST] * 121, loop=False)
        track = decode_track(data)
        self.assertEqual(track.duration, 120)
        self.assertEqual(track.sample(50), REST)
        self.assertLess(len(data), 32)

    def test_relocation_table_and_auxiliary_null_slots(self):
        raw = encode_track([REST, REST], loop=False)
        data = serialize_tracks({0: raw, 2: raw}, 4)
        self.assertEqual(struct.unpack_from(">4I", data), (0x00020004, 0, 0xFFFF000B, 0))
        self.assertEqual(set(decode_tracks(data, 4)), {0, 2})
        corrupt = bytearray(data)
        struct.pack_into(">I", corrupt, 0, 0x00030004)
        with self.assertRaisesRegex(ValueError, "relocation"):
            decode_tracks(corrupt, 4)

    def test_invalid_loops_and_unsupported_native_commands_fail(self):
        with self.assertRaisesRegex(ValueError, "initial"):
            encode_track([REST, (100, *REST[1:])], loop=True)
        native = bytes.fromhex("500e 0602 fc15 0077 0801 00a0 6800 fff0")
        with self.assertRaisesRegex(ValueError, "loop"):
            decode_track(native)
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            decode_track(bytes.fromhex("380f 0001 0000 0000 0000"))
        with self.assertRaisesRegex(ValueError, "extrapolate"):
            decode_track(bytes.fromhex("5002 0000 1003 0002 0400 0801 0002 0000"))

    def test_mismatched_track_duration_is_rejected(self):
        data = serialize_tracks({0: encode_track([REST] * 3, loop=False),
                                 1: encode_track([REST] * 4, loop=False)}, 2)
        with self.assertRaisesRegex(ValueError, "same duration"):
            decode_tracks(data, 2)


if __name__ == "__main__":
    unittest.main()
