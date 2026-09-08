import math
import hashlib
import struct
import unittest
from pathlib import Path

from scripts.gengar_figatree_runtime import decode_tracks, simulate
from scripts.gengar_runtime_layout import CHARACTER, JOINT_COUNT
from scripts.gengar_transform_contract import (
    BODY_BASELINE_PACKED_TRANSLATION, body_packed_translation, matrix4,
    pack_rotation, pack_scale, pack_translation, unpack_rotation,
    unpack_scale, unpack_translation,
)


def command(opcode, flags, toggle=0):
    return struct.pack(">H", (opcode << 11) | (flags << 1) | toggle)


def fixture(joint, values):
    data = bytearray(JOINT_COUNT * 4)
    struct.pack_into(">I", data, joint * 4, (0xFFFF << 16) | (len(data) // 4))
    flags = {3: 0x007, 6: 0x077, 9: 0x3F7}[len(values)]
    data += command(10, flags) + struct.pack(">" + "h" * len(values), *values) + b"\0\0"
    return bytes(data)


class TransformContractTests(unittest.TestCase):
    def test_pack_factors_and_round_trips(self):
        self.assertEqual(pack_translation(4), 16)
        self.assertEqual(unpack_translation(16), 4)
        self.assertEqual(pack_rotation(math.pi / 2), round(math.pi / 2 * 512))
        self.assertAlmostEqual(unpack_rotation(pack_rotation(1.25)), 1.25, delta=1/512)
        self.assertEqual(pack_scale(1), 4096)
        self.assertEqual(unpack_scale(4096), 1)

    def test_body_baseline_is_packed_bind_relative_delta(self):
        bind = (1.0, 2.0, 3.0)
        self.assertEqual(body_packed_translation(bind, bind),
                         BODY_BASELINE_PACKED_TRANSLATION)
        self.assertEqual(body_packed_translation((5.0, 2.0, 3.0), bind),
                         (74, -372, 151))

    def test_decoder_fills_untracked_joints_from_descriptor(self):
        result = simulate(fixture(1, (0, 0, 0)), CHARACTER.read_bytes(), 0)
        descriptor = struct.unpack_from(">9f", CHARACTER.read_bytes(), 0x42D0 + 2 * 44 + 8)
        self.assertEqual(result["values"][2], descriptor)

    def test_decoder_applies_translation_as_absolute_runtime_units(self):
        result = simulate(fixture(1, (0, 0, 0, 16, 0, 0)), CHARACTER.read_bytes(), 0)
        self.assertEqual(result["values"][1][0], 4)

    def test_runtime_matrix_order_is_translation_rz_ry_rx_scale(self):
        matrix = matrix4((7, 8, 9), (math.pi / 2, 0, 0), (2, 3, 4))
        self.assertEqual(tuple(matrix[i][3] for i in range(3)), (7, 8, 9))
        self.assertAlmostEqual(matrix[1][2], -4)
        self.assertAlmostEqual(matrix[2][1], 3)

    def test_engine_factors_match_fighter_decoder(self):
        decomp = Path("scripts/gengar_transform_contract.py").read_text(encoding="utf-8")
        self.assertIn("ROTATION_PACK_FACTOR = 512.0", decomp)
        self.assertIn("TRANSLATION_PACK_FACTOR = 4.0", decomp)
        self.assertIn("SCALE_PACK_FACTOR = 4096.0", decomp)

    def test_planted_idle_preserves_accepted_body_track(self):
        tracks = decode_tracks((Path("extra_characters/Gengar/animations") /
                                "IDLE_CUSTOM.bin").read_bytes())
        expected = {1: "8fd86997c0df20b39ef0d6b287a117f9ecfcdd5db37bd9afd468c6f4b07d3b20"}
        for joint, digest in expected.items():
            payload = b"".join(struct.pack(">" + "h" * len(row), *row)
                               for row in tracks[joint])
            self.assertEqual(hashlib.sha256(payload).hexdigest(), digest)

    def test_planted_idle_has_knee_motion_and_stationary_feet(self):
        animation = (Path("extra_characters/Gengar/animations") /
                     "IDLE_CUSTOM.bin").read_bytes()
        character = CHARACTER.read_bytes()
        tracks = decode_tracks(animation)
        # The legacy action is asymmetric; ABI-v1 only requires a real (not
        # frozen) bend on both sides, while the diagnostic range qualification
        # separately exercises the mechanical extremes.
        self.assertGreater(max(row[1] for row in tracks[20]) - min(row[1] for row in tracks[20]), 40)
        self.assertGreater(max(row[1] for row in tracks[26]) - min(row[1] for row in tracks[26]), 40)
        for joint in (21, 27):
            worlds = [simulate(animation, character, frame)["world"][joint]
                      for frame in range(226)]
            origins = [tuple(matrix[axis][3] for axis in range(3)) for matrix in worlds]
            # ABI-v1's rigid leg lengths differ slightly from the legacy idle
            # source, so an exact source-space plant is unreachable.  One
            # runtime unit is still under 0.4% of body height and rejects
            # visible sliding without permitting translation telescoping.
            self.assertLessEqual(max(math.dist(origins[0], point) for point in origins), 1.0)
            for matrix in worlds:
                for axis in range(3):
                    initial = [worlds[0][row][axis] for row in range(3)]
                    current = [matrix[row][axis] for row in range(3)]
                    dot = sum(a * b for a, b in zip(initial, current))
                    lengths = math.sqrt(sum(v*v for v in initial) * sum(v*v for v in current))
                    angle = math.degrees(math.acos(max(-1, min(1, dot / lengths))))
                    self.assertLessEqual(angle, 0.1)

    def test_planted_idle_uses_rigid_leg_lengths_and_bind_ankles(self):
        animation = Path("extra_characters/Gengar/animations/IDLE_CUSTOM.bin").read_bytes()
        character = CHARACTER.read_bytes()
        tracks = decode_tracks(animation)
        for foot in (21, 27):
            self.assertEqual(len({row[3:] for row in tracks[foot]}), 1)
        poses = [simulate(animation, character, frame)["world"] for frame in range(226)]
        for parent, child in ((19, 20), (20, 21), (25, 26), (26, 27)):
            lengths = [math.dist(tuple(world[parent][axis][3] for axis in range(3)),
                                 tuple(world[child][axis][3] for axis in range(3)))
                       for world in poses]
            self.assertLessEqual(max(lengths) - min(lengths), 1e-6)


if __name__ == "__main__":
    unittest.main()
