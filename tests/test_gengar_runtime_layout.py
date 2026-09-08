import re
import struct
import unittest
from pathlib import Path

from scripts.gengar_mesh_partition import load_partition
from scripts.gengar_runtime_layout import (
    ANIMATIONS, CHARACTER, DESCRIPTOR_OFFSET, DISPLAY_PARTS, EXPECTED_COUNTS,
    EXPECTED_CUT_EDGES, JOINT_COUNT, JOINT_NAMES, LOW_DESCRIPTOR_OFFSET,
    PARENTS, SMD,
)
from scripts.build_gengar_articulated_model import bind_matrices, build, target


class GengarRuntimeLayoutTests(unittest.TestCase):
    def test_runtime_layout_is_complete_and_immutable_shape(self):
        self.assertEqual(JOINT_COUNT, 32)
        self.assertEqual(len(PARENTS), JOINT_COUNT)
        self.assertEqual(set(JOINT_NAMES), set(range(JOINT_COUNT)))
        self.assertTrue(all(parent is None or parent < joint
                            for joint, parent in enumerate(PARENTS)))

    def test_articulated_limbs_have_closed_runtime_partitions(self):
        triangles, stats = load_partition(SMD)
        self.assertEqual(stats["populated_joints"],
                         [1, 3, 4, 5, 11, 12, 13, 15, 19, 20, 21, 25, 26, 27])
        self.assertEqual(stats["cut_edges"], EXPECTED_CUT_EDGES)
        self.assertEqual(
            stats["source_triangles"], EXPECTED_COUNTS["partitioned_surface_triangles"])
        self.assertEqual(stats["cap_triangles"], EXPECTED_COUNTS["cap_triangles"])
        self.assertEqual(stats["total_triangles"], EXPECTED_COUNTS["runtime_triangles"])
        self.assertEqual(len(triangles), EXPECTED_COUNTS["runtime_triangles"])
        self.assertEqual(
            stats["source_lineage"], list(range(EXPECTED_COUNTS["input_triangles"])))
        self.assertTrue(all(
            topology["components"] == 1
            and topology["vertex_degrees"] == {2: EXPECTED_CUT_EDGES[pair]}
            for pair, topology in stats["boundary_topology"].items()
        ))

    def test_ankle_planes_have_no_cross_owned_geometry(self):
        triangles, _stats = load_partition(SMD)
        for lower, foot in ((20, 21), (26, 27)):
            lower_z = [corner[3] for triangle in triangles
                       if triangle.owner == lower and not triangle.cap
                       for corner in triangle.corners]
            foot_z = [corner[3] for triangle in triangles
                      if triangle.owner == foot and not triangle.cap
                      for corner in triangle.corners]
            self.assertGreaterEqual(min(lower_z), 1.0 - 1e-6)
            self.assertLessEqual(max(foot_z), 1.0 + 1e-6)

    def test_display_parts_reference_populated_joints(self):
        populated = set(load_partition(SMD)[1]["populated_joints"])
        self.assertEqual({part["joint"] for part in DISPLAY_PARTS.values()}, populated)

    def test_every_visible_child_has_descriptor_display_and_bind_contract(self):
        candidate, info = build()
        self.assertEqual(candidate, CHARACTER.read_bytes())
        binds = bind_matrices(candidate)
        for joint in (4, 5, 12, 13, 20, 21, 26, 27):
            self.assertGreater(info["triangles"][joint], 0)
            self.assertLessEqual(info["errors"][joint], 1.0)
            displays = []
            for descriptor in (DESCRIPTOR_OFFSET, LOW_DESCRIPTOR_OFFSET):
                wrapper = target(candidate, descriptor + joint * 44 + 4)
                self.assertNotEqual(wrapper, 0)
                displays.append(target(candidate, wrapper + 4))
            self.assertEqual(displays, [info["displays"][joint]] * 2)
            self.assertTrue(all(abs(binds[joint][axis][3]) < 10000 for axis in range(3)))

    def test_articulation_action_is_arm_only_and_resets_animation_locks(self):
        data = (ANIMATIONS / "ARTICULATION_TEST.bin").read_bytes()
        joints = [joint for joint in range(JOINT_COUNT)
                  if struct.unpack_from(">I", data, joint * 4)[0]]
        # Phase 5 deliberately qualifies only the right arm.  The Mewtwo
        # animation-lock mask also needs explicit neutral tracks for the other
        # locked roots so the diagnostic cannot inherit a prior action's pose.
        self.assertEqual(joints, [0, 3, 4, 5, 11, 19, 23, 25, 29])

    def test_custom_idles_cover_authored_roots_and_planted_leg_chains(self):
        # The source action keys the shoulder roots only; forearms and hands
        # correctly inherit their descriptor bind transforms without redundant
        # tracks.  Foot planting authors the complete rigid leg chains.
        required = {0, 1, 3, 11, 19, 20, 21, 25, 26, 27}
        for name in ("IDLE_CUSTOM.bin", "IDLE_CUSTOM_CSS.bin"):
            data = (ANIMATIONS / name).read_bytes()
            joints = {joint for joint in range(JOINT_COUNT)
                      if struct.unpack_from(">I", data, joint * 4)[0]}
            self.assertTrue(required <= joints, (name, sorted(required - joints)))

    def test_donor_fallbacks_retain_native_child_tracks(self):
        # Some native files omit shoulder-root tracks, but their articulated
        # descendants must not be deleted from the pointer chain.
        arms = {4, 5, 12, 13}
        for name in ("TAUNT.bin", "FALL.bin", "ATTACK_AIR_N.bin"):
            data = (ANIMATIONS / name).read_bytes()
            joints = {joint for joint in range(JOINT_COUNT)
                      if struct.unpack_from(">I", data, joint * 4)[0]}
            self.assertTrue(arms <= joints, (name, sorted(arms - joints)))

    def test_blender_bridge_uses_engine_rotation_units(self):
        exporter = Path("scripts/export_gengar_action_figatree.py").read_text(encoding="utf-8")
        importer = Path("scripts/create_gengar_runtime_blend.py").read_text(encoding="utf-8")
        contract = Path("scripts/gengar_transform_contract.py").read_text(encoding="utf-8")
        self.assertIn("ROTATION_PACK_FACTOR = 512.0", contract)
        self.assertIn("pack_rotation", exporter)
        self.assertIn("value / 512.0", importer)
        self.assertNotIn("value / 200.0", importer)

    def test_leg_extension_preserves_hips_and_exposes_feet(self):
        triangles, stats = load_partition(SMD)
        feet = [corner[3] for triangle in triangles
                if not triangle.cap and triangle.owner in (19, 20, 21, 25, 26, 27)
                for corner in triangle.corners]
        self.assertLess(min(feet), -3.5)
        self.assertEqual(stats["cut_edges"], EXPECTED_CUT_EDGES)

    def test_complete_action_surface_uses_owned_animations(self):
        main = Path("extra_characters/Gengar/main.asm").read_text(encoding="utf-8")
        self.assertNotIn("File.MTWO_", main)
        self.assertIn("File.GENGAR_ANIM_JAB_1", main)
        self.assertIn("File.GENGAR_ANIM_ATTACK_AIR_N", main)
        self.assertIn("File.GENGAR_ANIM_VICTORY_1", main)
        names = set(re.findall(r"File\.GENGAR_ANIM_([A-Z0-9_]+)", main))
        missing = [name for name in sorted(names)
                   if not Path(f"extra_characters/Gengar/animations/{name}.bin").is_file()]
        self.assertEqual(missing, [])

    def test_specials_do_not_use_stale_hidden_part_contracts(self):
        main = Path("extra_characters/Gengar/main.asm").read_text(encoding="utf-8")
        patch = re.search(
            r"Character\.table_patch_start\(gfx_routine_end, Character\.id\.GENGAR, 0x4\)\s+"
            r"(?:.*\n){0,5}?\s*dw\s+([^\s]+)", main)
        self.assertIsNotNone(patch)
        self.assertEqual(patch.group(1), "Mewtwo.charge_gfx_routine_")
        for action in ("0xDE", "0xDF", "0xE0", "0xE1", "0xE2", "0xE4", "0xE5", "0xE6"):
            row = next(line for line in main.splitlines()
                       if "Character.edit_action_parameters(GENGAR" in line and action in line)
            self.assertTrue(row.rstrip().endswith("0x10000000)"), row)

    def test_shadow_ball_uses_instantiated_mewtwo_projectile_part(self):
        """Special flags instantiate part 0x20 before the shared NSP reads it."""
        text = Path("smashremix/src/Mewtwo/MewtwoSpecial.asm").read_text(
            encoding="utf-8"
        )
        position_fix = text.split("scope ball_position_fix_:", 1)[1].split(
            "scope shadow_ball_hurtbox_collision_:", 1
        )[0]
        self.assertIn("beq     at, t6, _mewtwo", position_fix)
        mewtwo = position_fix.split("_mewtwo:", 1)[1].split("_kirby:", 1)[0]
        self.assertIn("lw      a0, 0x0978(a0)", mewtwo)


if __name__ == "__main__":
    unittest.main()
