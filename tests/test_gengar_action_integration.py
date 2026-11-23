"""Regress the observed slot, donor-part, attachment and floating defects.

Use the general engine-format reader independently of the Gengar retargeter
and authored pose simulator. Check actual resources, including preserved root
movement, rather than treating action references as playback evidence.
"""
import math
import json
import struct
import unittest
from pathlib import Path

from SSB import N64, SSBtbl
from scripts.gengar_action_contract import (
    ROOT, PACKAGE, MF, FT, fighter, directory, runtime_order, model_slots, validate_directory,
)
from scripts.create_gengar_gameplay_animations import retarget
from scripts.gengar_figatree_runtime import serialize_tracks, simulate, decode_tracks
from scripts.gengar_runtime_layout import CHARACTER, BIND_LOCAL, MODEL_ROOT_TRANSFORM
from scripts.repair_gengar_special_attachments import BODY_ANCHOR
from scripts.build_gengar_main import build as build_main

REST = dict(rx=0., ry=0., rz=0., tx=0., ty=0., tz=0., sx=1., sy=1., sz=1.)


def raw_track(data, slot):
    pointers, _ = directory(data)
    start = pointers[slot]
    if start is None:
        return None
    end = min((p for p in pointers if p is not None and p > start), default=len(data))
    return data[start:end]


def played(data, slot, frames=120):
    pointers, links = directory(data)
    return FT.play(data, links, pointers[slot], REST, max_frames=frames)["samples"]


class GengarActionIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom = SSBtbl.fromROM(N64((ROOT / "smashremix/roms/original.z64").read_bytes()))
        cls.native_model = cls.rom[0xB7C].extract("data")

    def test_retarget_preserves_structural_root_and_edits_actual_body_and_chest(self):
        for file_id, flags in ((0xB8A, 0x40000000), (0xB8B, 0x40000000), (0xBDE, 0xA0000000)):
            with self.subTest(file=hex(file_id)):
                original = self.rom[file_id].extract("data")
                data = bytearray(original)
                order = runtime_order(flags)
                retarget(data, self.native_model, CHARACTER.read_bytes(), .1, {}, flags=flags)
                for slot, game_joint in enumerate(order):
                    if game_joint < 4:
                        self.assertEqual(raw_track(data, slot), raw_track(original, slot))
                slots = model_slots(flags)
                body_before = played(original, slots[1])
                body_after = played(data, slots[1])
                self.assertEqual(body_before["ty"], body_after["ty"], "body translation must not receive the chest reset")
                chest = played(data, slots[2])
                for axis in ("rx", "ry", "rz"):
                    self.assertTrue(all(value == 0 for value in chest[axis]))
                validate_directory(bytes(data), flags)

    def test_five_flight_clips_use_visual_body_motion_without_transn(self):
        book = json.loads((PACKAGE / "ghost-pose-book.json").read_text())
        variants = set()
        for lift in range(1, 6):
            stem = f"FLIGHT_LIFT_{lift}"
            data = (PACKAGE / "animations" / f"{stem}.bin").read_bytes()
            flags = book["clips"][stem]["flags"]
            self.assertEqual(flags, 1, "airborne speed must come from flight physics")
            decoded = FT.load(fighter(), data, flags=flags)
            self.assertNotIn("TransN", decoded["names"])
            self.assertEqual(decoded["names"][:3], ["joint_00", "joint_01", "joint_02"])
            body = decoded["values"]["joint_01"]
            self.assertAlmostEqual(body["ty"][0], -69, delta=.25)
            self.assertGreater(max(body["ty"]) - min(body["ty"]), 4)
            variants.add(tuple(body["rx"]) + tuple(body["ry"]) + tuple(body["ty"]) +
                         tuple(decoded["values"]["joint_03"]["rz"]))
            validate_directory(data, flags)
        self.assertEqual(len(variants), 5, "successive lifts need distinct poses")

    def test_serializer_requires_root_movement_when_action_instantiates_transn(self):
        root = struct.pack(">H9hH", 0x57EE, *MODEL_ROOT_TRANSFORM, 0)
        root += bytes((-len(root)) % 4)
        with self.assertRaisesRegex(ValueError, "TransN"):
            serialize_tracks({0: root}, motion_flags=0x40000001)

    def test_model_root_translation_is_not_decoded_as_rotation(self):
        data = (PACKAGE / "animations/HOVER_IDLE.bin").read_bytes()
        pose = simulate(data, CHARACTER.read_bytes(), 0)
        engine = played(data, 0)
        self.assertEqual(pose["values"][0][:3], tuple(engine[key][0] for key in ("tx", "ty", "tz")))
        self.assertEqual(pose["values"][0][3:6], tuple(engine[key][0] for key in ("rx", "ry", "rz")))
        self.assertEqual(pose["values"][0][1], 380)

    def test_all_model_variants_and_resets_select_gengar_common_displays(self):
        generated, entries = build_main()
        self.assertEqual(generated, (PACKAGE / "main.bin").read_bytes())
        model = fighter()
        self.assertEqual(len(entries), 12)
        for joint, variants in model.modelparts.items():
            for pair in variants:
                for detail, part in zip(("hi", "lo"), pair):
                    wrapper = model.details[detail]["joints"][joint].dl
                    self.assertEqual(part["dl"], model.char_int[wrapper + 4])
                    if joint in (8, 14):
                        self.assertEqual(model.char[part["dl"]:part["dl"] + 8], bytes.fromhex("DF00000000000000"))

    def test_neutral_attachment_and_charge_hitbox_follow_visible_body(self):
        for stem in ("NSPG_BEGIN", "NSPG_CHARGE", "NSPG_SHOOT", "NSPA_BEGIN", "NSPA_CHARGE", "NSPA_SHOOT"):
            data = (PACKAGE / "animations" / f"{stem}.bin").read_bytes()
            auxiliary = played(data, 32)
            for frame in (0, min(4, len(auxiliary["tx"]) - 1), len(auxiliary["tx"]) - 1):
                matrix = simulate(data, CHARACTER.read_bytes(), frame)["local"][1]
                for row, key in enumerate(("tx", "ty", "tz")):
                    expected = matrix[row][3] + sum(matrix[row][col] * BODY_ANCHOR[col] for col in range(3))
                    self.assertAlmostEqual(auxiliary[key][frame], expected, delta=.13)
                self.assertGreater(auxiliary["tz"][frame], 200, "charge must be in front, not at donor Z=-160")

    def test_hover_family_bobs_without_stretching_visible_limb_translations(self):
        moving_arms = 0
        for stem in ("HOVER_IDLE", "RUN", "HOVER_JUMP", "HOVER_FALL", "HOVER_LANDING"):
            data = (PACKAGE / "animations" / f"{stem}.bin").read_bytes()
            tracks = decode_tracks(data)
            body_y = [sample[4] / 4 for sample in tracks[1]]
            self.assertGreater(max(body_y) - min(body_y), 3)
            for joint in (3, 4, 5, 11, 12, 13, 19, 20, 21, 25, 26, 27):
                self.assertEqual({len(sample) for sample in tracks[joint]}, {3}, (stem, joint))
            for joint, sign in ((20, -1), (26, 1)):
                delta = (tracks[joint][0][0] / 512 - BIND_LOCAL[joint][3]) * 180 / math.pi
                self.assertGreater(delta * sign, 10, "knees stay tucked during hover locomotion")
            moving_arms += len(set(tracks[3])) > 1
        self.assertGreaterEqual(moving_arms, 3, "hover locomotion needs articulated secondary motion")


if __name__ == "__main__":
    unittest.main()
