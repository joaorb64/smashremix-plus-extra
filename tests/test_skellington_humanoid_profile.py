"""Native structure checks for the skeleton/dependency compatibility boundary."""
from copy import deepcopy
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from scripts.skellington_humanoid.profile import (
    ROOT, SENTINEL, chain, derive_profile, load_profile, read_donor, target,
)


class RelocationTests(unittest.TestCase):
    def test_halfword_chain_and_target_have_distinct_roles(self):
        data = struct.pack(">III", 0x00020005, 0, 0xFFFF0007)
        self.assertEqual(chain(data, 0), [0, 8])
        self.assertEqual(target(data, 0), 20)
        self.assertEqual(chain(data, SENTINEL), [])

    def test_cycles_and_out_of_bounds_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Invalid relocation"):
            chain(bytes(4), 0)
        with self.assertRaisesRegex(ValueError, "Invalid relocation"):
            chain(struct.pack(">I", 0x00020000), 0)


class ProfileValidationTests(unittest.TestCase):
    def test_authoring_joint_lists(self):
        valid = load_profile()
        self.assertEqual(valid["authoring"]["translation_joints"], [1])
        malformed = (None, "1", [True], [1.0], ["1"], [-1],
                     [len(valid["joints"])], [1, 1])
        for field in ("translation_joints", "immutable_joints"):
            for indices in malformed:
                with self.subTest(field=field, indices=indices):
                    candidate = deepcopy(valid)
                    candidate["authoring"][field] = indices
                    with patch.object(Path, "read_text", return_value=json.dumps(candidate)):
                        with self.assertRaisesRegex(ValueError, field):
                            load_profile()
        candidate = deepcopy(valid)
        candidate["authoring"]["immutable_joints"] = [1]
        with patch.object(Path, "read_text", return_value=json.dumps(candidate)):
            with self.assertRaisesRegex(ValueError, "disjoint"):
                load_profile()


@unittest.skipUnless((ROOT / "smashremix/roms/original.z64").exists(),
                     "Requires the locally owned, freshly built upstream ROM")
class NativeProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.resources, cls.main, cls.model = read_donor(ROOT / "smashremix/roms/original.z64")
        cls.profile = load_profile()

    def test_profile_reproduces_native_structure(self):
        derived = derive_profile(self.resources, self.main, self.model)
        self.assertEqual(derived, self.profile)

    def test_replacement_surfaces_retain_real_relocation_fields(self):
        main_fields = self.resources["main"]["external_fields"]
        model_fields = chain(self.model, self.resources["character"]["table_head"])
        visuals = self.profile["visuals"]
        for entry in visuals["descriptor_displays"]:
            self.assertIn(entry["field"], model_fields)
            self.assertEqual(target(self.model, entry["field"]), entry["target"])
        for entry in visuals["model_variants"] + visuals["electric_skeleton_displays"]:
            self.assertEqual(main_fields[entry["field"]], self.profile["donor"]["character"]["file_id"])
            self.assertEqual(target(self.main, entry["field"]), entry["target"])

    def test_dependencies_are_complete_and_ordered(self):
        for name, resource in self.resources.items():
            self.assertEqual(list(resource["external_fields"].values()),
                             self.profile["donor"][name]["dependencies"])
        # The native model has external texture dependencies. An empty list is
        # invalid even if a build with no spawned character appears to work.
        self.assertGreater(len(self.profile["donor"]["character"]["dependencies"]), 0)


if __name__ == "__main__":
    unittest.main()
