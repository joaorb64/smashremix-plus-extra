#!/usr/bin/env python3
"""Collect passing Blender pose reports into tracked Model ABI evidence.

The source reports and PNGs remain ignored diagnostic artifacts.  This script
refuses mixed hashes, non-contract pose sets, or any failed stage and writes a
compact deterministic JSON suitable for phase-gate references.  It is offline
mechanical evidence only; it never marks runtime qualification complete.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.gengar_model_contract import (  # noqa: E402
    CONTRACT,
    CONTRACT_PATH,
    canonical_sha256,
    contract_definition_sha256,
)
from scripts.gengar_runtime_layout import CHARACTER, RUNTIME_BLEND  # noqa: E402


DEFAULT_REPORTS = ROOT / "artifacts/gengar-model-v1/qualification"
DEFAULT_OUTPUT = ROOT / "extra_characters/Gengar/model-abi-v1-qualification.json"
STAGE_ORDER = ("right_arm", "left_arm", "right_leg", "left_leg", "full_model")
SCHEMA = "gengar-model-abi-v1-offline-qualification-v1"
OFFLINE_RANGE_STATUS = "offline-static-and-blender-qualified-runtime-unverified"
COVERED_GATES = (
    "right_arm_blender_mechanical",
    "right_leg_attachment_preview",
    "right_leg_collision_qualification",
    "mirrored_limbs_blender_mechanical",
    "full_model_blender_mechanical",
)


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(f"cannot read qualification JSON {path}: {error}") from error
    if not isinstance(value, dict):
        raise RuntimeError(f"qualification JSON is not an object: {path}")
    return value


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def collision_totals(image: dict) -> dict:
    pairs = image["nonadjacent_owner_pair_metrics"]
    return {
        "bvh_candidate_triangle_pairs": sum(
            item["bvh_candidate_triangle_pairs"] for item in pairs),
        "strict_intersecting_triangle_pairs": sum(
            item["intersecting_triangle_pairs"] for item in pairs),
        "strict_total_cut_length": sum(item["total_cut_length"] for item in pairs),
        "positive_area_coplanar_overlap_triangle_pairs": sum(
            item["positive_area_coplanar_overlap_triangle_pairs"] for item in pairs),
        "total_coplanar_overlap_area": sum(
            item["total_coplanar_overlap_area"] for item in pairs),
        "containment_supported_owner_pairs": sum(
            bool(item["containment_supported_for_pair"]) for item in pairs),
        "containment_unsupported_owner_pairs": sum(
            not item["containment_supported_for_pair"] for item in pairs),
        "contained_triangle_centroids": sum(
            item["contained_triangle_centroids"] for item in pairs),
        "ambiguous_containment_triangle_centroids": sum(
            item["ambiguous_containment_triangle_centroids"] for item in pairs),
    }


def compact_stage(report: dict) -> dict:
    compact = report["compact_summary"]
    images = report["images"]
    require(len(images) == len(compact["poses"]),
            f"{report['stage']} compact/image pose count differs")
    sweeps = {
        item["pose"]: item
        for item in report["collision_audit"]["open_owner_surface_sweep"]["poses"]
    }
    poses = []
    for image, verdict in zip(images, compact["poses"]):
        require(image["pose"] == verdict["pose"],
                f"{report['stage']} compact/image pose order differs")
        sweep = sweeps[image["pose"]]
        poses.append({
            **verdict,
            "pose_matrix_max_error": image["pose_matrix_max_error"],
            "max_cap_center_separation": max(
                item["separation"] for item in image["interface_separations"]),
            "collision_totals": collision_totals(image),
            "open_owner_surface_sweep": {
                "pass": sweep["pass"],
                "samples_including_endpoints": sweep["samples_including_endpoints"],
                "failing_samples": sweep["failing_samples"],
            },
        })
    return {
        "stage": report["stage"],
        "qualification_pass": report["qualification_pass"],
        "qualification_gate_checks": report["qualification_gate_checks"],
        "target_joints": report["target_joints"],
        "figatree_rotation_tracks": report["figatree_rotation_tracks"],
        "rest_bind_max_matrix_element_error": (
            report["rest_bind_max_matrix_element_error"]),
        "pose_matrix_max_error": max(
            image["pose_matrix_max_error"] for image in images),
        "max_cap_center_separation": report["max_cap_center_separation"],
        "poses": poses,
    }


def collision_algorithm_summary(audit: dict) -> dict:
    return {
        "self_check": audit["algorithm_self_check"],
        "strict_intersection_epsilon": audit["strict_intersection_epsilon"],
        "cut_length_bind_comparison_tolerance": (
            audit["cut_length_bind_comparison_tolerance"]),
        "coplanar_normal_epsilon": audit["coplanar_normal_epsilon"],
        "coplanar_plane_distance_epsilon": (
            audit["coplanar_plane_distance_epsilon"]),
        "coplanar_positive_area_epsilon": (
            audit["coplanar_positive_area_epsilon"]),
        "containment_surface_epsilon": audit["containment_surface_epsilon"],
        "containment_depth_bind_comparison_tolerance": (
            audit["containment_depth_bind_comparison_tolerance"]),
        "containment_ray_directions": audit["containment_ray_directions"],
        "owner_closed_surfaces": audit["owner_closed_surfaces"],
        "excluded_intended_interface_pairs": (
            audit["excluded_intended_interface_pairs"]),
        "audited_nonadjacent_owner_pair_count": len(
            audit["audited_nonadjacent_owner_pairs"]),
        "containment_unsupported_open_owner_pair_count": len(
            audit["containment_unsupported_open_owner_pairs"]),
        "open_owner_surface_sweep_rotation_grid": (
            audit["open_owner_surface_sweep"]["rotation_grid"]),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reports-root", type=Path, default=DEFAULT_REPORTS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    reports_root = args.reports_root.resolve()
    output = args.output.resolve()
    contract_file_hash = file_sha256(CONTRACT_PATH)
    contract_semantic_hash = canonical_sha256(CONTRACT)
    contract_definition_hash = contract_definition_sha256(CONTRACT)
    blend_hash = file_sha256(RUNTIME_BLEND)
    character_hash = file_sha256(CHARACTER)
    expected_blend_hash = CONTRACT["outputs"]["blender"]["sha256"]
    expected_character_hash = CONTRACT["outputs"]["character"]["sha256"]
    range_status = CONTRACT["runtime_abi"][
        "animation_channel_policy"]["rotation_range_status"]
    require(range_status == OFFLINE_RANGE_STATUS,
            "rotation range status must remain offline-qualified/runtime-unverified")
    renderer_hash = file_sha256(
        ROOT / "scripts/render_gengar_qualification_poses.py")
    require(blend_hash == expected_blend_hash,
            "canonical blend bytes do not match the Model ABI output pin")
    require(character_hash == expected_character_hash,
            "canonical character bytes do not match the Model ABI output pin")

    reports = []
    for stage in STAGE_ORDER:
        path = reports_root / stage / "report.json"
        report = load_json(path)
        require(report.get("stage") == stage, f"wrong stage in {path}")
        require(report.get("pose_set") == "contract", f"non-contract pose set in {path}")
        require(report.get("contract_file_sha256") == contract_file_hash,
                f"stale contract file hash in {path}")
        require(report.get("contract_semantic_sha256") == contract_semantic_hash,
                f"stale contract semantic hash in {path}")
        require(report.get("contract_definition_sha256") == contract_definition_hash,
                f"wrong contract definition hash in {path}")
        require(report.get("source_blend_sha256") == blend_hash,
                f"stale blend hash in {path}")
        require(report.get("qualification_tool_sha256") == renderer_hash,
                f"stale qualification renderer hash in {path}")
        require(report.get("qualification_pass") is True,
                f"mechanical qualification failed in {path}")
        compact = report.get("compact_summary", {})
        require(compact.get("aggregate_pass") is True,
                f"compact qualification failed in {path}")
        require(compact.get("contract_file_sha256") == contract_file_hash,
                f"compact contract file hash is stale in {path}")
        require(compact.get("contract_semantic_sha256") == contract_semantic_hash,
                f"compact contract semantic hash is stale in {path}")
        require(compact.get("contract_definition_sha256") ==
                contract_definition_hash,
                f"compact contract definition hash is wrong in {path}")
        require(compact.get("source_blend_sha256") == blend_hash,
                f"compact blend hash is stale in {path}")
        require(compact.get("qualification_tool_sha256") == renderer_hash,
                f"compact qualification renderer hash is stale in {path}")
        reports.append(report)

    first_audit = reports[0]["collision_audit"]
    algorithm = collision_algorithm_summary(first_audit)
    for report in reports[1:]:
        audit = report["collision_audit"]
        require(collision_algorithm_summary(audit) == algorithm,
                f"collision algorithm signature differs in {report['stage']}")

    full_report = reports[-1]
    ranges = full_report["compact_summary"][
        "tested_supported_rotation_ranges_degrees"]
    evidence = {
        "schema": SCHEMA,
        "scope": "offline deterministic Blender mechanical qualification",
        "evidence_kinds": [
            "deterministic_blender_preview",
            "strict_collision_audit",
        ],
        "covered_gates": list(COVERED_GATES),
        "passed": True,
        "aggregate_pass": True,
        "qualification_pass": True,
        "collision_pass": True,
        "contract_file_sha256": contract_file_hash,
        "contract_semantic_sha256": contract_semantic_hash,
        "contract_definition_sha256": contract_definition_hash,
        "source_blend_sha256": blend_hash,
        "source_character_sha256": character_hash,
        "runtime_qualified": False,
        "runtime_status": "pending emulator and lifecycle evidence",
        "contract": {
            "path": str(CONTRACT_PATH.relative_to(ROOT)).replace("\\", "/"),
            "contract_file_sha256": contract_file_hash,
            "contract_semantic_sha256": contract_semantic_hash,
            "contract_definition_sha256": contract_definition_hash,
        },
        "outputs": {
            "blender": {
                "path": str(RUNTIME_BLEND.relative_to(ROOT)).replace("\\", "/"),
                "sha256": blend_hash,
            },
            "character": {
                "path": str(CHARACTER.relative_to(ROOT)).replace("\\", "/"),
                "sha256": character_hash,
            },
        },
        "qualification_tool": {
            "path": "scripts/render_gengar_qualification_poses.py",
            "sha256": renderer_hash,
        },
        "rotation_range_status": range_status,
        "tested_supported_rotation_ranges_degrees": ranges,
        "mirror_contract": {
            "range_and_channel_symmetry_pass": full_report["mirror_contract"][
                "range_and_channel_symmetry_pass"],
            "geometry_pairs": full_report["mirror_geometry"]["pairs"],
        },
        "collision_algorithm": algorithm,
        "stage_order": list(STAGE_ORDER),
        "stages": [compact_stage(report) for report in reports],
        "offline_mechanical_qualification_pass": True,
    }
    require(file_sha256(CONTRACT_PATH) == contract_file_hash,
            "Model ABI contract changed during qualification collection")
    require(file_sha256(RUNTIME_BLEND) == blend_hash,
            "canonical Blender scene changed during qualification collection")
    require(file_sha256(CHARACTER) == character_hash,
            "canonical character changed during qualification collection")
    require(file_sha256(
        ROOT / "scripts/render_gengar_qualification_poses.py") == renderer_hash,
        "qualification renderer changed during qualification collection")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {output}")
    print(f"contract file sha256 {contract_file_hash}")
    print(f"contract semantic sha256 {contract_semantic_hash}")
    print(f"blend sha256 {blend_hash}")


if __name__ == "__main__":
    main()
