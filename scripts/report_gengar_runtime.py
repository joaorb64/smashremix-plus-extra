#!/usr/bin/env python3
"""Emit a contract-backed status report for the Gengar Model ABI v1 candidate.

This command runs the independent static model audit before it reports any
model numbers. It inventories package animations and raw output files, but it
does not turn a static result into GoldenEditor or Project64 evidence.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.gengar_model_contract import (  # noqa: E402
    CONTRACT_PATH,
    canonical_sha256,
    contract_definition_sha256,
    load_contract,
)
from scripts.gengar_runtime_layout import (  # noqa: E402
    ANIMATIONS,
    JOINT_COUNT,
    RUNTIME_TEXTURES,
)
from scripts.validate_gengar_model_v1 import audit_all  # noqa: E402


GENGAR_MAIN = ROOT / "extra_characters/Gengar/main.asm"
REPORT_SCHEMA = "gengar-model-runtime-report-v1"
MODEL_COUNT_FIELDS = (
    "input_triangles",
    "partitioned_surface_triangles",
    "cap_triangles",
    "runtime_triangles",
    "runtime_vertices",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def animation_joints(data: bytes) -> list[int]:
    """Return populated FigaTree pointer-table entries without judging motion."""
    if len(data) < JOINT_COUNT * 4:
        raise RuntimeError("animation is smaller than its FigaTree pointer table")
    return [
        joint
        for joint in range(JOINT_COUNT)
        if struct.unpack_from(">I", data, joint * 4)[0] != 0
    ]


def _require_equal(label: str, observed, expected) -> None:
    if observed != expected:
        raise RuntimeError(f"{label} differs: expected {expected!r}, got {observed!r}")


def _string_keys(values: dict[int, int]) -> dict[str, int]:
    return {str(key): values[key] for key in sorted(values)}


def report(*, second_build: bool = True) -> dict:
    contract = load_contract(CONTRACT_PATH)
    expected = contract["geometry"]["expected_counts"]
    declared_counts = {key: expected[key] for key in MODEL_COUNT_FIELDS}

    # This independently checks source/material/donor hashes, topology, source
    # lineage, both descriptor tables, relocations, display lists, decoded Vtx
    # bytes, quantization, owner closure, and character.bin regeneration.
    static = audit_all(second_build=second_build)
    geometry = static["geometry"]
    display = static["display_mesh"]
    observed_counts = {
        "input_triangles": len(geometry["stats"]["source_lineage"]),
        "partitioned_surface_triangles": geometry["surface_triangles"],
        "cap_triangles": geometry["cap_triangles"],
        "runtime_triangles": geometry["runtime_triangles"],
        "runtime_vertices": geometry["runtime_vertices"],
    }
    _require_equal("audited Model ABI v1 counts", observed_counts, declared_counts)
    _require_equal(
        "decoded display-list triangle count",
        display["runtime_triangles"],
        declared_counts["runtime_triangles"],
    )
    _require_equal(
        "decoded display-list vertex count",
        display["runtime_vertices"],
        declared_counts["runtime_vertices"],
    )

    joints = contract["runtime_abi"]["joints"]
    classifications: dict[str, list[int]] = {}
    for classification in sorted({joint["classification"] for joint in joints}):
        classifications[classification] = [
            joint["index"]
            for joint in joints
            if joint["classification"] == classification
        ]
    geometry_joints = set(expected["runtime_joints_with_geometry"])

    animation_files: dict[str, dict] = {}
    animated_joints: set[int] = set()
    for path in sorted(ANIMATIONS.glob("*.bin")):
        joints_in_file = animation_joints(path.read_bytes())
        animated_joints.update(joints_in_file)
        animation_files[path.name] = {
            "bytes": path.stat().st_size,
            "sha256": sha256(path),
        }

    texture_files = sorted(
        path
        for path in RUNTIME_TEXTURES.iterdir()
        if path.suffix == ".ci" or path.name.endswith(".palette.rgba16")
    )
    output_files = static["contract"]["output_files"]
    output_pins = contract["outputs"]
    character = static["character"]
    quantization = display["quantization"]
    closure = display["quantized_closure"]

    return {
        "schema": REPORT_SCHEMA,
        "abi": {
            "name": contract["abi"],
            "status": contract["status"],
            "source_of_truth": str(CONTRACT_PATH.relative_to(ROOT)).replace("\\", "/"),
            "semantic_sha256": canonical_sha256(contract),
            "definition_sha256": contract_definition_sha256(contract),
            "rotation_range_status": contract["runtime_abi"][
                "animation_channel_policy"
            ]["rotation_range_status"],
        },
        "evidence_scope": {
            "static_model_abi": "passed",
            "blender_semantic_audit": "not-run-by-this-report",
            "goldeneditor_model": "pending",
            "css_bind_pose": "pending",
            "match_spawn_bind_pose": "pending",
            "right_arm_runtime": "pending",
            "right_leg_runtime": "pending",
            "opposite_side_symmetry": "pending",
            "full_model_runtime": "pending",
            "fighter_lifecycle": "pending",
            "note": (
                "Build success, static audits, Blender renders, and file hashes are not "
                "substitutes for GoldenEditor or Project64 evidence."
            ),
        },
        "runtime_abi": {
            "donor": contract["runtime_abi"]["donor"],
            "donor_resource": contract["provenance"]["runtime_donor"],
            "joint_count": contract["runtime_abi"]["joint_count"],
            "parents": [joint["parent"] for joint in joints],
            "classifications": classifications,
            "geometry_regions": {
                str(joint["index"]): joint["permitted_geometry_region"]
                for joint in joints
                if joint["owns_geometry"]
            },
            "authored_motion_policy": {
                "status": contract["runtime_abi"]["animation_channel_policy"][
                    "rotation_range_status"
                ],
                "native_compatibility_tracks": contract["runtime_abi"][
                    "animation_channel_policy"
                ]["native_compatibility_tracks"],
                "geometry_joints": {
                    str(joint["index"]): {
                        "permitted_animation_channels": joint[
                            "permitted_animation_channels"
                        ],
                        "proposed_rotation_range_degrees": joint[
                            "supported_rotation_range_degrees"
                        ],
                    }
                    for joint in joints
                    if joint["owns_geometry"]
                },
            },
            "gameplay_references": contract["runtime_abi"]["gameplay_references"],
            "dynamic_attachments": contract["runtime_abi"]["dynamic_attachments"],
            "descriptor": contract["runtime_abi"]["descriptor"],
        },
        "geometry": {
            **observed_counts,
            "runtime_joints_with_geometry": sorted(geometry_joints),
            "triangles_per_joint": _string_keys(geometry["owner_triangles"]),
            "boundary_loops": contract["geometry"]["boundary_loops"],
            "closed_boundary_loop_count": geometry["boundary_count"],
            "closed_articulation_owner_edges": geometry[
                "closed_articulation_owner_edges"
            ],
            "cap_construction": contract["geometry"]["cap_construction"],
            "semantic_hashes": {
                "geometry": {
                    "observed": geometry["geometry_sha256"],
                    "contract_pin": output_pins["geometry_sha256"],
                },
                "ownership": {
                    "observed": geometry["ownership_sha256"],
                    "contract_pin": output_pins["ownership_sha256"],
                },
                "bind_local": {
                    "observed": geometry["bind_local_sha256"],
                    "contract_pin": output_pins["bind_local_sha256"],
                },
            },
            "quantization": {
                "policy": contract["geometry"]["position_quantization"],
                "audited_shared_position_count": quantization["shared_position_count"],
                "audited_override_count": quantization["override_count"],
                "nearest_only_degenerate_triangles": quantization[
                    "nearest_degenerate_triangles"
                ],
                "selected_degenerate_triangles": quantization[
                    "selected_degenerate_triangles"
                ],
                "minimum_quantized_cross_squared": display[
                    "minimum_quantized_cross_squared"
                ],
                "quantized_owner_rim_edges": closure["quantized_owner_rim_edges"],
                "maximum_cross_owner_seam_error_runtime_units": closure[
                    "maximum_cross_owner_seam_error"
                ],
            },
        },
        "outputs": {
            "character": {
                "path": output_pins["character"]["path"],
                "observed_bytes": character["bytes"],
                "observed_sha256": character["sha256"],
                "matches_fresh_generation": True,
                "deterministic_rebuilds_in_this_report": character[
                    "deterministic_rebuilds"
                ],
                "contract_bytes_pin": output_pins["character"]["bytes"],
                "contract_sha256_pin": output_pins["character"]["sha256"],
            },
            "blender": {
                "path": output_pins["blender"]["path"],
                "observed_raw_bytes": output_files["blender"]["bytes"],
                "observed_raw_sha256": output_files["blender"]["sha256"],
                "contract_bytes_pin": output_pins["blender"]["bytes"],
                "contract_sha256_pin": output_pins["blender"]["sha256"],
                "raw_container_note": (
                    "Raw .blend bytes can vary across Blender processes because of "
                    "non-semantic session/container metadata. The raw hash identifies "
                    "this checked-in candidate file only; semantic parity requires "
                    "validate_gengar_model_v1_blend.py."
                ),
            },
            "unpinned_candidate_fields": static["contract"][
                "unpinned_candidate_outputs"
            ],
        },
        "materials": {
            "source_assets": contract["geometry"]["materials"],
            "runtime_texture_bytes": sum(path.stat().st_size for path in texture_files),
            "runtime_texture_files": {
                path.name: {"bytes": path.stat().st_size, "sha256": sha256(path)}
                for path in texture_files
            },
        },
        "package_animations": {
            "scope": (
                "Inventory only. The animation-free Model ABI v1 Blender artifact has "
                "zero actions; package animations are qualified separately."
            ),
            "file_count": len(animation_files),
            "total_bytes": sum(item["bytes"] for item in animation_files.values()),
            "files": animation_files,
            "animated_joint_union": sorted(animated_joints),
            "animated_bones_without_geometry": sorted(animated_joints - geometry_joints - {0}),
            "geometry_joints_without_exported_animation": sorted(
                geometry_joints - animated_joints
            ),
            "native_mewtwo_animation_references": sorted(
                set(
                    re.findall(
                        r"File\.(MTWO_[A-Z0-9_]+)",
                        GENGAR_MAIN.read_text(encoding="utf-8"),
                    )
                )
            ),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, help="also write the report as JSON")
    parser.add_argument(
        "--single-build",
        action="store_true",
        help="skip the second deterministic character.bin regeneration",
    )
    args = parser.parse_args()
    result = report(second_build=not args.single_build)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    print(rendered, end="")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(rendered, encoding="utf-8")


if __name__ == "__main__":
    main()
