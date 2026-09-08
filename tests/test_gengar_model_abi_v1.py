import importlib.util
import json
import struct
import sys
import tempfile
import types
import unittest
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch

from scripts import gengar_model_contract as contract_module
from scripts import generate_gengar_model_v1 as paired_generator
from scripts import build_gengar_articulated_model as character_builder
from scripts.gengar_model_contract import (
    CONTRACT, ContractError, canonical_sha256, contract_definition_sha256,
    load_contract,
    refuse_frozen_output_write,
    refuse_unpaired_canonical_output_write,
)
from scripts.gengar_model_geometry import source_to_runtime
from scripts.report_gengar_runtime import report as generate_runtime_report
from scripts.gengar_runtime_layout import (
    BIND_LOCAL, DESCRIPTOR_OFFSET, DESCRIPTOR_STRIDE, JOINT_COUNT,
    LOW_DESCRIPTOR_OFFSET, PARENTS,
)
from scripts.validate_gengar_model_v1 import (
    GATE_EVIDENCE_SCHEMA, RUNTIME_EVIDENCE_SCHEMA,
    ModelABIAuditError, _assert_json_matches_head,
    _validate_durable_json_evidence, _validate_gate_evidence,
    _validate_git_evidence, _validated_evidence_refresh_path,
    audit_candidate, audit_contract_and_assets,
    audit_descriptors, audit_generated_displays, audit_phase_gates,
    generated_candidate, partition_audit,
    semantic_hashes, walk_relocations,
)


ROOT = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=1)
def _assets():
    return audit_contract_and_assets()


@lru_cache(maxsize=1)
def _partition():
    return partition_audit()


@lru_cache(maxsize=1)
def _candidate():
    return audit_candidate(second_build=True)


def _pinned_output_fixture():
    """Give evidence-policy unit tests valid noncanonical output identities."""
    contract = deepcopy(CONTRACT)
    contract["outputs"]["character"].update({"bytes": 1, "sha256": "1" * 64})
    contract["outputs"]["blender"].update({"bytes": 1, "sha256": "2" * 64})
    contract["outputs"]["geometry_sha256"] = "3" * 64
    contract["outputs"]["ownership_sha256"] = "4" * 64
    contract["outputs"]["bind_local_sha256"] = "5" * 64
    return contract


class GengarModelABIv1ContractTests(unittest.TestCase):
    def test_contract_schema_source_texture_and_donor_hashes(self):
        report = _assets()
        self.assertEqual(report["source_sha256"], CONTRACT["geometry"]["source"]["sha256"])
        self.assertEqual(
            report["donor_sha256"],
            CONTRACT["provenance"]["runtime_donor"]["sha256"],
        )
        self.assertEqual(
            report["donor_bytes"],
            CONTRACT["provenance"]["runtime_donor"]["bytes"],
        )
        self.assertEqual(
            report["material_sha256"],
            {item["id"]: item["sha256"] for item in CONTRACT["geometry"]["materials"]},
        )

    def test_exact_32_joint_topology_and_kind_depth_contract(self):
        self.assertEqual(JOINT_COUNT, 32)
        self.assertEqual(len(PARENTS), 32)
        self.assertEqual(PARENTS.count(None), 1)
        words = CONTRACT["runtime_abi"]["descriptor"]["kind_depth_words"]
        self.assertEqual(len(words), 32)
        depths = []
        for joint, parent in enumerate(PARENTS):
            depth = 0 if parent is None else depths[parent] + 1
            depths.append(depth)
            self.assertEqual(words[joint] & 0xFFF, depth)

    def test_candidate_may_be_unpinned_but_frozen_contract_may_not(self):
        missing = _assets()["unpinned_candidate_outputs"]
        if CONTRACT["status"] == "frozen":
            self.assertEqual(missing, [])
        else:
            self.assertEqual(CONTRACT["status"], "candidate")

    def test_phase_gate_ledger_records_current_candidate_blockers(self):
        report = _assets()["phase_gates"]
        self.assertEqual(report["gate_count"], 26)
        self.assertEqual(
            report["status_counts"],
            {"passed": 19, "pending": 7, "failed": 0},
        )
        self.assertFalse(report["freeze_ready"])
        blockers = set(report["required_blockers"])
        self.assertIn("goldeneditor_model_intact", blockers)
        self.assertIn("css_and_spawn_model_intact", blockers)
        self.assertIn("right_arm_runtime_mechanical", blockers)
        self.assertIn("right_leg_runtime_mechanical", blockers)
        self.assertIn("full_model_runtime_diagnostics", blockers)
        self.assertIn("runtime_lifecycle", blockers)
        self.assertIn("abi_v1_frozen_and_tagged", blockers)

    def test_frozen_status_rejects_any_nonpassing_required_gate(self):
        frozen = _pinned_output_fixture()
        frozen["status"] = "frozen"
        output_gate = frozen["phase_gates"]["phases"][8]["gates"][0]
        output_gate.update({
            "status": "passed",
            "evidence": [{
                "kind": "test_fixture",
                "reference": output_gate["id"],
                "outcome": "passed",
            }],
        })
        with patch(
            "scripts.validate_gengar_model_v1._validate_gate_evidence"
        ):
            with self.assertRaisesRegex(
                ModelABIAuditError, "non-passing required gates"
            ):
                audit_phase_gates(frozen, [])

    def test_frozen_status_requires_pins_after_every_gate_passes(self):
        frozen = deepcopy(CONTRACT)
        frozen["status"] = "frozen"
        for phase in frozen["phase_gates"]["phases"]:
            for gate in phase["gates"]:
                gate["status"] = "passed"
                gate["evidence"] = [{
                    "kind": "test_fixture",
                    "reference": gate["id"],
                    "outcome": "passed",
                }]
        # This test isolates the freeze-policy reduction; evidence
        # authentication has its own negative test below.
        with patch(
            "scripts.validate_gengar_model_v1._validate_gate_evidence"
        ):
            with self.assertRaisesRegex(ModelABIAuditError, "unpinned outputs"):
                audit_phase_gates(frozen, ["character"])
            self.assertTrue(audit_phase_gates(frozen, [])["freeze_ready"])

    def test_dummy_evidence_cannot_fake_a_frozen_contract(self):
        frozen = deepcopy(CONTRACT)
        frozen["status"] = "frozen"
        for phase in frozen["phase_gates"]["phases"]:
            for gate in phase["gates"]:
                gate["status"] = "passed"
                gate["evidence"] = [{
                    "kind": "test_fixture",
                    "reference": gate["id"],
                    "outcome": "passed",
                }]
        with self.assertRaisesRegex(ModelABIAuditError, "does not accept evidence kind"):
            audit_phase_gates(frozen, [])

    def test_static_report_evidence_must_match_current_output_pins(self):
        altered = _pinned_output_fixture()
        output_gate = altered["phase_gates"]["phases"][8]["gates"][0]
        output_gate.update({
            "status": "passed",
            "evidence": [{
                "kind": "static_model_audit",
                "reference": "artifacts/gengar-model-v1/static-audit-final.json",
                "outcome": "passed",
            }, {
                "kind": "headless_blender_audit",
                "reference": "scripts/validate_gengar_model_v1_blend.py",
                "outcome": "passed",
            }],
        })
        with self.assertRaisesRegex(ModelABIAuditError, "static audit evidence is stale"):
            audit_phase_gates(altered, [])

    def test_gate_cannot_make_itself_optional_to_bypass_freeze(self):
        altered = deepcopy(CONTRACT)
        altered["phase_gates"]["phases"][4]["gates"][2][
            "required_for_freeze"
        ] = False
        with self.assertRaisesRegex(ModelABIAuditError, "must remain required"):
            audit_phase_gates(altered, [])

    def test_passed_gate_requires_matching_machine_readable_evidence(self):
        altered = deepcopy(CONTRACT)
        altered["phase_gates"]["phases"][0]["gates"][0]["evidence"] = []
        with self.assertRaisesRegex(ModelABIAuditError, "must cite machine-readable evidence"):
            audit_phase_gates(altered, [])

    def test_candidate_commands_remain_valid_but_cannot_freeze_generic_gates(self):
        cases = (
            ("runtime_skeleton_immutable_32_joint", "static_audit",
             "python scripts/validate_gengar_model_v1.py"),
            ("blender_runtime_geometry_parity", "semantic_parity_audit",
             "scripts/validate_gengar_model_v1.py and "
             "scripts/validate_gengar_model_v1_blend.py"),
            ("model_regression_suite", "test_suite",
             "python -m unittest discover -s tests -v"),
        )
        candidate = deepcopy(CONTRACT)
        for gate_id, kind, reference in cases:
            evidence = [{
                "kind": kind, "reference": reference, "outcome": "passed",
            }]
            with self.subTest(kind=kind, status="candidate"):
                _validate_gate_evidence(
                    gate_id, "passed", evidence, candidate)

            frozen = deepcopy(candidate)
            frozen["status"] = "frozen"
            with self.subTest(kind=kind, status="frozen"):
                with self.assertRaisesRegex(
                    ModelABIAuditError, "requires a durable JSON report"
                ):
                    _validate_gate_evidence(
                        gate_id, "passed", evidence, frozen)

    def test_frozen_json_must_match_head_index_and_worktree(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as directory:
            path = Path(directory) / "evidence.json"
            path.write_text("{}\n", encoding="utf-8")
            clean = "1" * 40
            dirty = "2" * 40
            for index_blob, worktree_blob, message in (
                (dirty, clean, "staged content"),
                (clean, dirty, "working-tree content"),
            ):
                with self.subTest(message=message), patch(
                    "scripts.validate_gengar_model_v1._revision_blob_oid",
                    return_value=clean,
                ), patch(
                    "scripts.validate_gengar_model_v1._git",
                    side_effect=(index_blob, worktree_blob),
                ):
                    with self.assertRaisesRegex(
                        ModelABIAuditError, f"{message}.*differs from HEAD"
                    ):
                        _assert_json_matches_head(path)

    def test_git_tag_uses_a_name_without_an_impossible_commit_self_reference(self):
        commit = "a" * 40
        with patch(
            "scripts.validate_gengar_model_v1._git",
            side_effect=("", commit, commit),
        ), patch(
            "scripts.validate_gengar_model_v1._assert_path_matches_revision"
        ) as bind:
            _validate_git_evidence(
                "git_tag", "gengar-model-abi-v1", CONTRACT)
            self.assertGreaterEqual(bind.call_count, 3)

        with self.assertRaisesRegex(
            ModelABIAuditError, "without an embedded commit hash"
        ):
            _validate_git_evidence(
                "git_tag", f"gengar-model-abi-v1@{commit}", CONTRACT)

    def test_runtime_evidence_must_cover_exact_gate_and_reach_its_stage(self):
        frozen = _pinned_output_fixture()
        frozen["status"] = "frozen"
        base = {
            "schema": RUNTIME_EVIDENCE_SCHEMA,
            "evidence_kind": "runtime_lifecycle",
            "covered_gates": ["right_arm_runtime_mechanical"],
            "completed_through_stage": "Articulation",
            "manual_verdict": "passed",
            "contract_definition_sha256": contract_definition_sha256(frozen),
            "character_sha256": frozen["outputs"]["character"]["sha256"],
        }
        with tempfile.TemporaryDirectory(dir=ROOT) as directory, patch(
            "scripts.validate_gengar_model_v1._assert_json_matches_head"
        ):
            path = Path(directory) / "runtime.json"
            path.write_text(json.dumps(base), encoding="utf-8")
            with self.assertRaisesRegex(
                ModelABIAuditError, "does not cover gate runtime_lifecycle"
            ):
                _validate_durable_json_evidence(
                    "runtime_lifecycle", "runtime_lifecycle", [path], frozen)

            base["covered_gates"] = ["runtime_lifecycle"]
            path.write_text(json.dumps(base), encoding="utf-8")
            with self.assertRaisesRegex(
                ModelABIAuditError, "does not reach DeathRespawn"
            ):
                _validate_durable_json_evidence(
                    "runtime_lifecycle", "runtime_lifecycle", [path], frozen)

            base["completed_through_stage"] = "DeathRespawn"
            path.write_text(json.dumps(base), encoding="utf-8")
            _validate_durable_json_evidence(
                "runtime_lifecycle", "runtime_lifecycle", [path], frozen)

    def test_strict_collision_requires_an_explicit_collision_verdict(self):
        frozen = _pinned_output_fixture()
        frozen["status"] = "frozen"
        report = {
            "qualification_pass": True,
            "covered_gates": ["right_arm_blender_mechanical"],
            "contract_definition_sha256": contract_definition_sha256(frozen),
            "source_blend_sha256": frozen["outputs"]["blender"]["sha256"],
        }
        with tempfile.TemporaryDirectory(dir=ROOT) as directory, patch(
            "scripts.validate_gengar_model_v1._assert_json_matches_head"
        ):
            path = Path(directory) / "collision.json"
            path.write_text(json.dumps(report), encoding="utf-8")
            with self.assertRaisesRegex(
                ModelABIAuditError, "strict collision evidence is not passing"
            ):
                _validate_durable_json_evidence(
                    "right_arm_blender_mechanical",
                    "strict_collision_audit", [path], frozen,
                )

    def test_preview_only_cannot_pass_a_strict_mechanical_gate(self):
        evidence = [{
            "kind": "deterministic_blender_preview",
            "reference": "scripts/validate_gengar_model_v1_blend.py",
            "outcome": "passed",
        }]
        with self.assertRaisesRegex(
            ModelABIAuditError, "lacks required evidence kinds"
        ):
            _validate_gate_evidence(
                "right_arm_blender_mechanical", "passed", evidence, CONTRACT)

    def test_contract_definition_hash_breaks_evidence_reference_cycle(self):
        promoted = deepcopy(CONTRACT)
        promoted["status"] = "frozen"
        promoted["phase_gates"]["phases"][-1]["gates"][-1].update({
            "status": "passed",
            "evidence": [{
                "kind": "git_tag",
                "reference": "gengar-model-abi-v1",
                "outcome": "passed",
            }],
            "note": "Frozen tag recorded.",
        })
        self.assertEqual(
            contract_definition_sha256(CONTRACT),
            contract_definition_sha256(promoted),
        )
        promoted["outputs"]["character"]["sha256"] = "0" * 64
        self.assertNotEqual(
            contract_definition_sha256(CONTRACT),
            contract_definition_sha256(promoted),
        )

    def test_static_evidence_refresh_skips_only_the_exact_cited_candidate_report(self):
        candidate = deepcopy(CONTRACT)
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as directory:
            report = Path(directory) / "fresh-static.json"
            relative = report.relative_to(ROOT).as_posix()
            static_gate = candidate["phase_gates"]["phases"][1]["gates"][0]
            static_gate["evidence"][0]["reference"] = relative
            evidence = static_gate["evidence"]

            with self.assertRaisesRegex(ModelABIAuditError, "cites missing evidence"):
                _validate_gate_evidence(
                    "runtime_skeleton_immutable_32_joint", "passed",
                    evidence, candidate)
            _validate_gate_evidence(
                "runtime_skeleton_immutable_32_joint", "passed",
                evidence, candidate,
                evidence_refresh_path=report,
            )
            self.assertEqual(
                _validated_evidence_refresh_path(report, candidate),
                report.resolve(),
            )
            with self.assertRaisesRegex(
                ModelABIAuditError, "not cited by a static manifest gate"
            ):
                _validated_evidence_refresh_path(
                    Path(directory) / "other.json", candidate)

    def test_quantization_contract_has_seventeen_necessary_adjacent_lattice_overrides(self):
        policy = CONTRACT["geometry"]["position_quantization"]
        self.assertEqual(policy["mode"], "nearest_s16_local_with_shared_position_overrides")
        self.assertEqual(len(policy["overrides"]), 17)
        self.assertEqual(
            {item["joint"] for item in policy["overrides"]},
            {3, 4, 5, 11, 12, 13},
        )
        for override in policy["overrides"]:
            delta = [selected - nearest for selected, nearest in zip(
                override["selected_local"], override["nearest_local"]
            )]
            self.assertEqual(sum(abs(value) for value in delta), 1)

    def test_arm_partition_pins_exact_double_clipping_without_owner_overrides(self):
        arms = CONTRACT["geometry"]["limb_cut_planes"]["arms"]
        self.assertEqual(
            arms["method"], "exact_symmetric_absolute_source_x_double_clip"
        )
        self.assertEqual(arms["measure"], "absolute_source_x")
        self.assertLess(arms["upper_to_forearm"], arms["forearm_to_hand"])
        self.assertEqual(arms["upper_to_forearm"], 25.443329)
        self.assertEqual(arms["forearm_to_hand"], 27.6)
        self.assertEqual(arms["source_triangle_owner_overrides"], {})
        self.assertEqual(arms["quad_triangulation"], {
            "primary": "maximize_minimum_nearest_local_integer_cross_squared",
            "secondary": "maximize_total_nearest_local_integer_cross_squared",
            "stable_tie_break": "original_fan_diagonal",
        })

    def test_static_baseline_tracks_the_machine_readable_contract(self):
        baseline = json.loads((
            ROOT / "extra_characters/Gengar/runtime-baseline.json"
        ).read_text(encoding="utf-8"))
        expected = CONTRACT["geometry"]["expected_counts"]
        self.assertEqual(
            {key: baseline["geometry"][key] for key in (
                "input_triangles", "partitioned_surface_triangles",
                "cap_triangles", "runtime_triangles", "runtime_vertices",
            )},
            {key: expected[key] for key in (
                "input_triangles", "partitioned_surface_triangles",
                "cap_triangles", "runtime_triangles", "runtime_vertices",
            )},
        )
        self.assertEqual(
            baseline["candidate_outputs"]["character"]["manifest_pin"],
            {key: CONTRACT["outputs"]["character"][key]
             for key in ("bytes", "sha256")},
        )
        self.assertEqual(
            baseline["candidate_outputs"]["blender"]["raw_manifest_pin"],
            {key: CONTRACT["outputs"]["blender"][key]
             for key in ("bytes", "sha256")},
        )
        self.assertEqual(baseline["semantic_hashes"]["manifest_pins"], {
            "geometry": CONTRACT["outputs"]["geometry_sha256"],
            "ownership": CONTRACT["outputs"]["ownership_sha256"],
            "bind_local": CONTRACT["outputs"]["bind_local_sha256"],
        })

    def test_coordinate_transform_is_consumed_and_cross_fields_cannot_diverge(self):
        matrix = CONTRACT["geometry"]["coordinate_transform"]
        source = (1.25, -2.5, 3.75)
        expected = tuple(
            sum(matrix[row][column] * source[column] for column in range(3))
            for row in range(3)
        )
        self.assertEqual(source_to_runtime(source), expected)

        for mutation in ("matrix", "body"):
            altered = deepcopy(CONTRACT)
            if mutation == "matrix":
                altered["geometry"]["coordinate_transform"][0][0] += 1.0
            else:
                altered["runtime_abi"]["body"]["source_mesh_scale"] += 1.0
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "contract.json"
                path.write_text(json.dumps(altered), encoding="utf-8")
                with self.assertRaises(ContractError):
                    load_contract(path)

    def test_frozen_canonical_output_guard_allows_only_noncanonical_rebuilds(self):
        canonical = ROOT / CONTRACT["outputs"]["character"]["path"]
        with patch.dict(contract_module.CONTRACT, {"status": "frozen"}):
            with self.assertRaisesRegex(ContractError, "refusing to overwrite"):
                refuse_frozen_output_write(canonical, "character")
            refuse_frozen_output_write(canonical.with_name("candidate.tmp"), "character")

    def test_lower_level_character_writer_cannot_bypass_freeze(self):
        canonical = ROOT / CONTRACT["outputs"]["character"]["path"]
        with patch.dict(contract_module.CONTRACT, {"status": "frozen"}), patch.object(
            sys, "argv", ["build_gengar_articulated_model.py", "--output", str(canonical)]
        ):
            with self.assertRaisesRegex(ContractError, "refusing to overwrite"):
                character_builder.main()

    def test_candidate_lower_level_writers_cannot_write_either_canonical_output(self):
        with patch.dict(contract_module.CONTRACT, {"status": "candidate"}):
            for label in ("character", "blender"):
                canonical = ROOT / CONTRACT["outputs"][label]["path"]
                with self.subTest(label=label), self.assertRaisesRegex(
                    ContractError, "refusing an unpaired write"
                ):
                    refuse_unpaired_canonical_output_write(canonical, label)
                refuse_unpaired_canonical_output_write(
                    canonical.with_name(f"staged-{canonical.name}"), label)

    def test_lower_level_character_writer_routes_canonical_updates_through_pair(self):
        canonical = ROOT / CONTRACT["outputs"]["character"]["path"]
        with patch.dict(contract_module.CONTRACT, {"status": "candidate"}), patch.object(
            sys, "argv", ["build_gengar_articulated_model.py", "--output", str(canonical)]
        ):
            with self.assertRaisesRegex(ContractError, "refusing an unpaired write"):
                character_builder.main()

    def test_lower_level_blender_writer_routes_canonical_updates_through_pair(self):
        fake_bpy = types.ModuleType("bpy")
        fake_mathutils = types.ModuleType("mathutils")
        fake_mathutils.Matrix = object
        fake_mathutils.Vector = object
        script = ROOT / "scripts/create_gengar_runtime_blend.py"
        spec = importlib.util.spec_from_file_location(
            "_gengar_runtime_blend_guard_test", script
        )
        self.assertIsNotNone(spec)
        self.assertIsNotNone(spec.loader)
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {
            "bpy": fake_bpy,
            "mathutils": fake_mathutils,
        }):
            spec.loader.exec_module(module)

        canonical = ROOT / CONTRACT["outputs"]["blender"]["path"]
        arguments = types.SimpleNamespace(output=canonical)
        with patch.dict(contract_module.CONTRACT, {"status": "candidate"}), patch.object(
            module, "parse_args", return_value=arguments
        ):
            with self.assertRaisesRegex(ContractError, "refusing an unpaired write"):
                module.build()

    def test_paired_publish_rolls_back_both_outputs_after_validation_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            canonical_character = root / "package/character.bin"
            canonical_blend = root / "package/model.blend"
            staged_character = root / "stage/character.bin"
            staged_blend = root / "stage/model.blend"
            for path, payload in (
                (canonical_character, b"old-character"),
                (canonical_blend, b"old-blend"),
                (staged_character, b"new-character"),
                (staged_blend, b"new-blend"),
            ):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(payload)
            contract = deepcopy(CONTRACT)
            contract["outputs"]["character"] = {
                "path": "package/character.bin", "bytes": None, "sha256": None,
            }
            contract["outputs"]["blender"] = {
                "path": "package/model.blend", "bytes": None, "sha256": None,
            }
            with patch.object(paired_generator, "ROOT", root), patch.object(
                paired_generator, "CONTRACT", contract
            ), patch.object(
                paired_generator, "run", side_effect=RuntimeError("post-publish audit failed")
            ):
                with self.assertRaisesRegex(RuntimeError, "post-publish audit failed"):
                    paired_generator.publish_pair(
                        staged_character, staged_blend, Path("blender.exe")
                    )
            self.assertEqual(canonical_character.read_bytes(), b"old-character")
            self.assertEqual(canonical_blend.read_bytes(), b"old-blend")

    def test_static_audit_can_validate_a_staged_character_before_publish(self):
        payload, _info = generated_candidate()
        with tempfile.TemporaryDirectory() as directory:
            staged = Path(directory) / "character.bin"
            staged.write_bytes(payload)
            report = audit_candidate(
                second_build=False, character_path=staged)
            self.assertEqual(report["sha256"], paired_generator.sha256(staged))

            staged.write_bytes(payload[:-1] + bytes([payload[-1] ^ 0xFF]))
            with self.assertRaisesRegex(
                ModelABIAuditError, "audited character is not byte-identical"
            ):
                audit_candidate(second_build=False, character_path=staged)

    def test_runtime_baseline_pins_current_contract_semantics(self):
        baseline = json.loads((
            ROOT / "extra_characters/Gengar/runtime-baseline.json"
        ).read_text(encoding="utf-8"))
        self.assertEqual(
            baseline["contract_semantic_sha256"], canonical_sha256(CONTRACT)
        )

    def test_checked_in_runtime_report_matches_current_contract_and_outputs(self):
        runtime_report = json.loads((
            ROOT / "extra_characters/Gengar/runtime-report.json"
        ).read_text(encoding="utf-8"))
        self.assertEqual(runtime_report, generate_runtime_report(second_build=True))
        self.assertEqual(
            runtime_report["abi"]["semantic_sha256"], canonical_sha256(CONTRACT)
        )
        expected = CONTRACT["geometry"]["expected_counts"]
        for field in (
            "input_triangles", "partitioned_surface_triangles", "cap_triangles",
            "runtime_triangles", "runtime_vertices",
        ):
            self.assertEqual(runtime_report["geometry"][field], expected[field])
        for label in ("character", "blender"):
            actual = runtime_report["outputs"][label]
            pinned = CONTRACT["outputs"][label]
            self.assertEqual(actual["contract_bytes_pin"], pinned["bytes"])
            self.assertEqual(actual["contract_sha256_pin"], pinned["sha256"])
        for label in ("geometry", "ownership", "bind_local"):
            hashes = runtime_report["geometry"]["semantic_hashes"][label]
            self.assertEqual(hashes["contract_pin"], CONTRACT["outputs"][f"{label}_sha256"])
            self.assertEqual(hashes["observed"], hashes["contract_pin"])


class GengarModelABIv1GeometryTests(unittest.TestCase):
    def test_partition_counts_and_one_joint_rigid_ownership(self):
        report = _partition()
        expected = CONTRACT["geometry"]["expected_counts"]
        self.assertEqual(report["surface_triangles"], expected["partitioned_surface_triangles"])
        self.assertEqual(report["cap_triangles"], expected["cap_triangles"])
        self.assertEqual(report["runtime_triangles"], expected["runtime_triangles"])
        self.assertEqual(report["runtime_vertices"], expected["runtime_vertices"])
        self.assertEqual(
            report["surface_owner_triangles"],
            {int(joint): count
             for joint, count in expected["surface_triangles_by_joint"].items()},
        )
        self.assertEqual(
            report["cap_owner_triangles"],
            {int(joint): count
             for joint, count in expected["cap_triangles_by_joint"].items()},
        )
        self.assertEqual(
            sorted(report["owner_triangles"]),
            expected["runtime_joints_with_geometry"],
        )
        for triangle in report["triangles"]:
            self.assertEqual({int(corner[0]) for corner in triangle.corners}, {triangle.owner})

    def test_source_lineage_is_complete_and_no_triangle_is_degenerate(self):
        report = _partition()
        expected_inputs = CONTRACT["geometry"]["expected_counts"]["input_triangles"]
        multiplicity = report["source_lineage_multiplicity"]
        self.assertEqual(set(multiplicity), set(range(expected_inputs)))
        self.assertTrue(all(count >= 1 for count in multiplicity.values()))
        self.assertGreater(report["minimum_cross_squared"], 0.0)

    def test_every_declared_boundary_is_one_closed_degree_two_cycle(self):
        report = _partition()
        loops = CONTRACT["geometry"]["boundary_loops"]
        self.assertEqual(report["boundary_count"], len(loops))
        # Every rim is closed once for both owners. This also equals the number
        # of cap triangles produced by the two per-owner fans.
        expected_owner_rims = 2 * sum(loop["edge_count"] for loop in loops)
        self.assertEqual(report["closed_articulation_owner_edges"], expected_owner_rims)
        self.assertEqual(report["cap_triangles"], expected_owner_rims)

    def test_material_owner_sets_match_the_machine_readable_contract(self):
        triangles = _partition()["triangles"]
        for material in CONTRACT["geometry"]["materials"]:
            owners = sorted({triangle.owner for triangle in triangles
                             if triangle.material == material["id"]})
            self.assertEqual(owners, material["runtime_joints"])

    def test_semantic_hashes_match_when_the_contract_pins_them(self):
        actual = semantic_hashes(_partition()["triangles"])
        for field, digest in actual.items():
            expected = CONTRACT["outputs"][field]
            if expected is not None:
                self.assertEqual(digest, expected)


class GengarModelABIv1BinaryTests(unittest.TestCase):
    def test_two_builds_and_the_generated_character_are_byte_identical(self):
        report = _candidate()
        self.assertEqual(report["deterministic_rebuilds"], 2)
        self.assertEqual(report["bytes"], len(generated_candidate()[0]))

    def test_high_and_low_descriptors_exactly_match_contract(self):
        data = generated_candidate()[0]
        relocations = set(walk_relocations(data))
        descriptors = audit_descriptors(data, relocations)
        expected_words = CONTRACT["runtime_abi"]["descriptor"]["kind_depth_words"]
        expected_bind = tuple(struct.pack(">9f", *values) for values in BIND_LOCAL)
        for label, head in (("high", DESCRIPTOR_OFFSET), ("low", LOW_DESCRIPTOR_OFFSET)):
            self.assertEqual(descriptors[label]["words"], expected_words)
            for joint in range(JOINT_COUNT):
                offset = head + joint * DESCRIPTOR_STRIDE + 8
                self.assertEqual(data[offset:offset + 36], expected_bind[joint])

    def test_relocation_chain_closes_and_preserves_all_pointer_fields(self):
        data = generated_candidate()[0]
        fields = walk_relocations(data)
        self.assertEqual(len(fields), _candidate()["relocations"])
        self.assertEqual(len(fields), len(set(fields)))
        self.assertEqual(int.from_bytes(data[fields[-1]:fields[-1] + 2], "big"), 0xFFFF)
        for field in fields:
            target = (int.from_bytes(data[field + 2:field + 4], "big")) * 4
            self.assertGreater(target, 0)
            self.assertEqual(target % 4, 0)
            self.assertLess(target, len(data))

    def test_binary_displays_exactly_encode_the_partitioned_mesh(self):
        data = generated_candidate()[0]
        relocations = set(walk_relocations(data))
        descriptors = audit_descriptors(data, relocations)
        display = audit_generated_displays(
            data, descriptors, relocations, _partition()["triangles"]
        )
        expected = CONTRACT["geometry"]["expected_counts"]
        self.assertEqual(display["runtime_triangles"], expected["runtime_triangles"])
        self.assertEqual(display["runtime_vertices"], expected["runtime_vertices"])
        self.assertGreater(display["minimum_quantized_cross_squared"], 0)
        self.assertEqual(display["quantization"]["override_count"], 17)
        self.assertGreater(display["quantization"]["nearest_degenerate_triangles"], 0)
        self.assertEqual(display["quantization"]["selected_degenerate_triangles"], 0)
        self.assertTrue(all(
            modes["degenerate_triangles"] > 0
            or modes["quantized_loop_topology"]
            for modes in display["quantization"][
                "reverted_override_failure_modes"
            ].values()
        ))
        self.assertEqual(sum(
            modes["degenerate_triangles"] == 0
            and modes["quantized_loop_topology"]
            for modes in display["quantization"][
                "reverted_override_failure_modes"
            ].values()
        ), 3)
        self.assertEqual(
            display["quantized_closure"]["quantized_owner_rim_edges"],
            2 * sum(loop["edge_count"] for loop in CONTRACT["geometry"]["boundary_loops"]),
        )
        self.assertLessEqual(
            display["quantized_closure"]["maximum_cross_owner_seam_error"], 2.0
        )
        self.assertEqual(
            sorted(display["joints"]), expected["runtime_joints_with_geometry"]
        )

    def test_generated_displays_reject_same_opcode_render_state_mutations(self):
        data = generated_candidate()[0]
        relocations = set(walk_relocations(data))
        descriptors = audit_descriptors(data, relocations)
        display = descriptors["high"]["displays"][1]
        commands = {}
        cursor = display
        while True:
            command = data[cursor:cursor + 8]
            commands.setdefault(command, cursor)
            cursor += 8
            if command[0] == 0xDF:
                break

        cases = (
            ("geometry mode", bytes.fromhex("D9FFFFFF 00020000"), 7),
            ("texture tile format", bytes.fromhex("F5400400 00094250"), 3),
        )
        for label, command, byte_index in cases:
            with self.subTest(label=label):
                self.assertIn(command, commands)
                mutated = bytearray(data)
                mutated[commands[command] + byte_index] ^= 1
                with self.assertRaisesRegex(ModelABIAuditError, "command .* differs"):
                    audit_generated_displays(
                        bytes(mutated), descriptors, relocations,
                        _partition()["triangles"],
                    )


if __name__ == "__main__":
    unittest.main()
