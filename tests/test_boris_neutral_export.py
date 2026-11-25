"""The RC-P90's temporary model, markers and generated runtime data agree."""
import copy
import struct
import unittest

from scripts.humanoid.model import build_model
from scripts.humanoid.neutral_special import (HAND_STRUCT_OFFSET, MARKERS, NEUTRAL_SLOTS,
                                              action_schedule, build_neutral_data, validate_muzzle,
                                              append_bullet_dependency)
from scripts.humanoid.profile import ROOT, chain, load_profile, read_donor, target
from tests.test_humanoid_model import triangle
from tests.test_humanoid_textures import display_commands, texture


class MarkerTests(unittest.TestCase):
    def setUp(self):
        # Offset source frames and a non-60 source rate prevent accidental use
        # of raw marker frame numbers as runtime ticks.
        self.report = {"source_start": 11, "source_fps": 30,
                       "duration_ticks": 40, "loop": False}
        self.markers = list(zip(MARKERS, (13, 15, 17, 19, 27)))
        self.schedule = dict(zip(MARKERS, (4, 8, 12, 16, 32)), DURATION=40)

    def test_markers_follow_same_origin_and_sampling_rate_as_animation(self):
        self.assertEqual(action_schedule(self.markers, self.report), self.schedule)
        self.assertEqual(action_schedule(self.markers + [("ANIMATOR_NOTE", 100)], self.report),
                         self.schedule)

    def test_invalid_marker_contracts_are_rejected(self):
        cases = [self.markers[:-1], self.markers + [self.markers[0]],
                 [("GUN_SHOW", 10)] + self.markers[1:],
                 [("GUN_SHOW", 11)] + self.markers[1:],
                 self.markers[:-1] + [("GUN_HIDE", 31)],
                 self.markers[:-1] + [("GUN_HIDE", 32)],
                 self.markers[:1] + [("SHOT_1", 15.25)] + self.markers[2:],
                 self.markers[:1] + [("SHOT_1", 17)] + self.markers[2:],
                 self.markers[:-1] + [("GUN_HIDE", float("nan"))]]
        for markers in cases:
            with self.subTest(markers=markers), self.assertRaises(ValueError):
                action_schedule(markers, self.report)
        with self.assertRaisesRegex(ValueError, "nonlooping"):
            action_schedule(self.markers, dict(self.report, loop=True))

    def test_runtime_data_requires_matching_ground_air_timeline_and_hand(self):
        profile = load_profile()
        attachment = {"joint": 12, "display_offset": 0x12340, "flash_display_offset": 0x12400,
                      "muzzle_local": (100.5, 0, -15)}
        schedules = {slot: self.schedule for slot in NEUTRAL_SLOTS}
        encoded, report = build_neutral_data(profile, attachment, schedules)
        self.assertEqual(encoded, build_neutral_data(profile, attachment, schedules)[0])
        self.assertIn(b"constant HAND_STRUCT_OFFSET(0x0928)", encoded)
        self.assertIn(b"constant GUN_DISPLAY_OFFSET(0x00012340)", encoded)
        self.assertIn(b"constant GUN_FLASH_DISPLAY_OFFSET(0x00012400)", encoded)
        self.assertIn(b"constant SHOT_2_FRAME(12)", encoded)
        self.assertIn(b"float32 100.5, 0.0, -15.0", encoded)
        self.assertEqual(report["hand_struct_offset"], HAND_STRUCT_OFFSET)
        for changed in (dict(self.schedule, DURATION=42), dict(self.schedule, SHOT_3=18)):
            with self.assertRaisesRegex(ValueError, "must match"):
                build_neutral_data(profile, attachment, dict(schedules, NSP_AIR=changed))
        with self.assertRaisesRegex(ValueError, "hand.R"):
            build_neutral_data(profile, dict(attachment, joint=6), schedules)
        with self.assertRaisesRegex(ValueError, "Both ground and air"):
            build_neutral_data(profile, attachment, {"NSP_GROUND": self.schedule})
        with self.assertRaisesRegex(ValueError, "aligned"):
            build_neutral_data(profile, dict(attachment, display_offset=0x12341), schedules)
        for invalid in (None, 0x12401, 0x40000):
            with self.subTest(flash_offset=invalid), self.assertRaisesRegex(ValueError, "muzzle flash"):
                build_neutral_data(profile, dict(attachment, flash_display_offset=invalid), schedules)
        with self.assertRaisesRegex(ValueError, "separate"):
            build_neutral_data(profile, dict(attachment, flash_display_offset=0x12340), schedules)

    def test_muzzle_rejects_nonfinite_or_unrepresentable_coordinates(self):
        for invalid in (None, (), [0, 1], [0, 1, float("inf")], [float("nan"), 0, 0],
                        [0, 0, 1e50], [0, 0, True], [0, 0, "1"]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                validate_muzzle(invalid)
        self.assertEqual(validate_muzzle([.1, .2, .3]),
                         struct.unpack(">3f", struct.pack(">3f", .1, .2, .3)))


@unittest.skipUnless((ROOT / "smashremix/roms/original.z64").exists(),
                     "Requires the locally owned upstream donor ROM")
class TemporaryGunModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.main, cls.model = read_donor(ROOT / "smashremix/roms/original.z64")
        cls.profile = load_profile()

    def build(self, triangles):
        return build_model(self.profile, self.main, self.model, triangles)

    def test_gun_has_no_default_reference_and_keeps_original_body_offsets(self):
        body = [triangle(1), triangle(6), triangle(12)]
        old_main, _, old_report = self.build(body)
        gun = dict(triangle(12), role="weapon", weapon_id="rcp90", texture=texture(), uv=[(0, 0), (1, 0), (0, 1)])
        main, model, report = self.build(body + [gun])
        self.assertEqual(main, old_main)
        self.assertEqual(report["display_offsets"], old_report["display_offsets"])
        attachment = report["attachments"]["rcp90"]
        combined = attachment["display_offset"]
        commands = list(display_commands(model, combined))
        self.assertEqual([a for _, a, _ in commands], [0xDE000000, 0xDE000000, 0xDF000000])
        self.assertEqual([target(model, field + 4) for field, a, _ in commands[:-1]],
                         [report["display_offsets"][12], attachment["weapon_display_offset"]])
        relocations = chain(model, self.profile["donor"]["character"]["table_head"])
        for field, _, _ in commands[:-1]:
            self.assertIn(field + 4, relocations)
        for detail in ("high_offset", "low_offset"):
            descriptor = self.profile["descriptor"]
            self.assertEqual(target(model, descriptor[detail] + 12 * descriptor["stride_bytes"] + 4),
                             report["display_offsets"][12])
        for visual in self.profile["visuals"]["model_variants"]:
            self.assertNotEqual(target(main, visual["field"]), combined)
        for name, before, after in (("main", self.main, main), ("character", self.model, model)):
            head = self.profile["donor"][name]["resource_head"]
            self.assertEqual(chain(before, head), chain(after, head))
        self.assertEqual(sum(record.get("role") == "weapon" for record in report["packed_triangles"]), 1)

    def test_gun_export_is_deterministic_and_does_not_mutate_input(self):
        triangles = [triangle(12), dict(triangle(12), role="weapon", weapon_id="rcp90")]
        before = copy.deepcopy(triangles)
        self.assertEqual(self.build(triangles), self.build(triangles))
        self.assertEqual(triangles, before)

    def test_flash_is_separate_and_never_changes_normal_or_gun_only_displays(self):
        gun = dict(triangle(12), role="weapon", weapon_id="rcp90", texture=texture(), uv=[(0, 0), (1, 0), (0, 1)])
        base = [triangle(1), triangle(6), triangle(12), gun]
        old_main, old_model, old_report = self.build(base)
        flash = dict(triangle(12), role="weapon_flash", weapon_id="rcp90", color=[255, 220, 80, 255])
        inputs = base + [flash]
        before = copy.deepcopy(inputs)
        main, model, report = self.build(inputs)
        attachment = report["attachments"]["rcp90"]
        self.assertEqual(main, old_main)
        self.assertEqual(report["display_offsets"], old_report["display_offsets"])
        for key, value in old_report["attachments"]["rcp90"].items():
            self.assertEqual(attachment[key], value)
        self.assertGreaterEqual(attachment["flash_geometry_display_offset"], len(old_model))
        commands = list(display_commands(model, attachment["flash_display_offset"]))
        self.assertEqual([word for _, word, _ in commands],
                         [0xDE000000, 0xDE000000, 0xDE000000, 0xDF000000])
        self.assertEqual([target(model, field + 4) for field, _, _ in commands[:-1]],
                         [attachment["normal_display_offset"], attachment["weapon_display_offset"],
                          attachment["flash_geometry_display_offset"]])
        relocations = chain(model, self.profile["donor"]["character"]["table_head"])
        self.assertTrue(all(field + 4 in relocations for field, _, _ in commands[:-1]))
        gun_commands = list(display_commands(model, attachment["display_offset"]))
        self.assertNotIn(attachment["flash_geometry_display_offset"],
                         [target(model, field + 4) for field, word, _ in gun_commands if word == 0xDE000000])
        # Extending the native chain can only change one old link's high half.
        changed = {i for i, (a, b) in enumerate(zip(old_model, model)) if a != b}
        old_fields = chain(old_model, self.profile["donor"]["character"]["table_head"])
        self.assertTrue(changed <= {old_fields[-1], old_fields[-1] + 1})
        self.assertEqual(report["attachments"]["rcp90"]["flash_triangles"], 1)
        self.assertEqual(sum(t.get("role") == "weapon_flash" for t in report["packed_triangles"]), 1)
        self.assertEqual(self.build(inputs), (main, model, report))
        self.assertEqual(inputs, before)

    def test_flash_is_untextured_unculled_while_drawing_and_restores_native_mode(self):
        values = [triangle(12), dict(triangle(12), role="weapon", weapon_id="rcp90"),
                  dict(triangle(12), role="weapon_flash", weapon_id="rcp90", color=[255, 200, 80, 255])]
        _, model, report = self.build(values)
        attachment = report["attachments"]["rcp90"]
        commands = list(display_commands(model, attachment["flash_geometry_display_offset"]))
        mode = 0x00020405
        draws = 0
        for _, word, operand in commands:
            if word >> 24 == 0xD9:
                mode = (mode & (word & 0xFFFFFF)) | operand
            elif word >> 24 == 0x05:
                draws += 1
                self.assertEqual(mode & 0x00020600, 0, "Flash should disable lighting and both cull modes")
            self.assertNotEqual(word >> 24, 0xFD, "Flash must not introduce a texture resource")
        self.assertEqual(draws, 1)
        self.assertEqual(mode & 0x00020600, 0x00020400)

    def test_flash_requires_gun_right_hand_and_opaque_untextured_material(self):
        normal, gun = triangle(12), dict(triangle(12), role="weapon", weapon_id="rcp90")
        invalid = [dict(triangle(6), role="weapon_flash", weapon_id="rcp90"),
                   dict(triangle(12), role="weapon_flash", weapon_id="rcp90", color=[255, 200, 80, 100]),
                   dict(triangle(12), role="weapon_flash", weapon_id="rcp90", texture=texture(), uv=[(0, 0)] * 3)]
        for flash in invalid:
            with self.subTest(flash=flash), self.assertRaises(ValueError):
                self.build([normal, gun, flash])
        with self.assertRaisesRegex(ValueError, "requires.*gun geometry"):
            self.build([normal, dict(triangle(12), role="weapon_flash", weapon_id="rcp90")])

    def test_rejects_gun_on_wrong_joint_missing_hand_and_unknown_roles(self):
        cases = [[triangle(12), dict(triangle(6), role="weapon", weapon_id="rcp90")],
                 [dict(triangle(12), role="weapon", weapon_id="rcp90")],
                 [dict(triangle(12), role="other")]]
        for triangles in cases:
            with self.subTest(triangles=triangles), self.assertRaises(ValueError):
                self.build(triangles)

    def test_main_dependency_loads_bullet_without_changing_native_structures(self):
        main, _, _ = self.build([triangle(12), dict(triangle(12), role="weapon", weapon_id="rcp90")])
        result, requests, report = append_bullet_dependency(self.profile, main)
        contract = self.profile["donor"]["main"]
        original_external = chain(main, contract["resource_head"])
        self.assertEqual(chain(result, contract["resource_head"]), original_external + [len(main)])
        self.assertEqual(chain(result, contract["table_head"]), chain(main, contract["table_head"]))
        self.assertEqual(len(result), len(main) + 4)
        self.assertEqual(result[len(main):], bytes.fromhex("ffff0000"))
        self.assertEqual(target(result, len(main)), 0, "New external pointer must resolve to bullet base")
        for field in original_external:
            self.assertEqual(target(result, field), target(main, field))
        changed = {index for index in range(len(main)) if result[index] != main[index]}
        self.assertEqual(changed, {original_external[-1], original_external[-1] + 1})
        tokens = requests.decode("ascii").splitlines()
        self.assertEqual(tokens[-2:], ["${FILE_6}", "END OF REQ LIST"])
        model_id = self.profile["donor"]["character"]["file_id"]
        original_ids = [model_id if line == "${CHARACTER}" else int(line.split()[0], 16)
                        for line in tokens[:-2]]
        self.assertEqual(original_ids, contract["dependencies"])
        self.assertEqual(report["dependency_count"], len(original_external) + 1)
        self.assertEqual((result, requests, report), append_bullet_dependency(self.profile, main))

    def test_main_dependency_rejects_duplicate_extension_and_broken_original_chain(self):
        result, _, _ = append_bullet_dependency(self.profile, self.main)
        with self.assertRaisesRegex(ValueError, "unextended"):
            append_bullet_dependency(self.profile, result)
        missing = bytearray(self.main)
        struct.pack_into(">H", missing, self.profile["donor"]["main"]["resource_head"], 0xffff)
        with self.assertRaisesRegex(ValueError, "dependency chain"):
            append_bullet_dependency(self.profile, missing)


if __name__ == "__main__":
    unittest.main()
