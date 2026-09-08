#!/usr/bin/env python3
"""Load and validate the versioned, machine-readable Gengar model ABI contract."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / "extra_characters/Gengar/model-abi-v1.json"
CLASSIFICATIONS = {
    "visible_geometry",
    "invisible_structural",
    "gameplay_attachment",
    "reserved_compatibility",
}
CHANNELS = {
    "translation_x", "translation_y", "translation_z",
    "rotation_x", "rotation_y", "rotation_z",
    "scale_x", "scale_y", "scale_z",
}


class ContractError(RuntimeError):
    """The checked-in model contract is incomplete or internally inconsistent."""


def _vector(value, label: str, *, size: int = 3) -> tuple[float, ...]:
    if not isinstance(value, list) or len(value) != size:
        raise ContractError(f"{label} must be a {size}-element array")
    result = tuple(float(item) for item in value)
    if not all(math.isfinite(item) for item in result):
        raise ContractError(f"{label} contains a non-finite value")
    return result


def _sha256(value, label: str, *, optional: bool = False) -> str | None:
    if value is None and optional:
        return None
    if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
        raise ContractError(f"{label} must be a lowercase SHA-256 digest")
    return value


def _determinant3(matrix: tuple[tuple[float, ...], ...]) -> float:
    return (
        matrix[0][0] * (matrix[1][1] * matrix[2][2] - matrix[1][2] * matrix[2][1])
        - matrix[0][1] * (matrix[1][0] * matrix[2][2] - matrix[1][2] * matrix[2][0])
        + matrix[0][2] * (matrix[1][0] * matrix[2][1] - matrix[1][1] * matrix[2][0])
    )


def _axis_matrix(axes: list[str], scale: float) -> tuple[tuple[float, ...], ...]:
    if (not isinstance(axes, list) or len(axes) != 3
            or any(not isinstance(axis, str) for axis in axes)):
        raise ContractError("model-root source axes must contain three strings")
    rows = []
    used = set()
    for axis in axes:
        sign = -1.0 if axis.startswith("-") else 1.0
        name = axis[1:] if axis.startswith("-") else axis
        if name not in {"x", "y", "z"} or name in used:
            raise ContractError("model-root source axes must be a signed x/y/z permutation")
        used.add(name)
        row = [0.0, 0.0, 0.0]
        row["xyz".index(name)] = sign * scale
        rows.append(tuple(row))
    return tuple(rows)


def load_contract(path: Path = CONTRACT_PATH) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("abi") != "gengar-model-abi-v1":
        raise ContractError("contract ABI must be gengar-model-abi-v1")
    runtime = data.get("runtime_abi", {})
    status = data.get("status")
    if status not in {"candidate", "frozen"}:
        raise ContractError("contract status must be candidate or frozen")
    joints = runtime.get("joints", [])
    if runtime.get("joint_count") != 32 or len(joints) != 32:
        raise ContractError("Gengar Model ABI v1 requires exactly 32 joints")
    if [joint.get("index") for joint in joints] != list(range(32)):
        raise ContractError("joint indices must be the contiguous range 0..31")
    names = [joint.get("name") for joint in joints]
    if any(not isinstance(name, str) or not name for name in names) or len(set(names)) != 32:
        raise ContractError("every joint must have one unique stable name")
    descriptor = runtime.get("descriptor", {})
    if descriptor.get("stride_bytes") != 44:
        raise ContractError("Mewtwo descriptors must retain their 44-byte stride")
    if descriptor.get("high_offset") != 0x42D0 or descriptor.get("low_offset") != 0x88C8:
        raise ContractError("Mewtwo high/low descriptor offsets changed")
    kind_depth = descriptor.get("kind_depth_words")
    if (not isinstance(kind_depth, list) or len(kind_depth) != 32
            or any(not isinstance(word, int) or not 0 <= word <= 0xFFFFFFFF
                   for word in kind_depth)):
        raise ContractError("descriptor kind/depth table must contain 32 words")

    geometry_joints = set()
    depths = []
    for joint in joints:
        index = joint["index"]
        parent = joint.get("parent")
        if parent is not None and (not isinstance(parent, int) or not 0 <= parent < index):
            raise ContractError(f"joint {index} has invalid parent {parent}")
        depth = 0 if parent is None else depths[parent] + 1
        depths.append(depth)
        if kind_depth[index] & 0xFFF != depth:
            raise ContractError(f"joint {index} descriptor depth differs from its parent graph")
        if joint.get("classification") not in CLASSIFICATIONS:
            raise ContractError(f"joint {index} has invalid classification")
        bind = joint.get("bind_local", {})
        _vector(bind.get("translation"), f"joint {index} bind translation")
        _vector(bind.get("rotation_radians"), f"joint {index} bind rotation")
        scale = _vector(bind.get("scale"), f"joint {index} bind scale")
        if any(abs(value) < 1e-12 for value in scale):
            raise ContractError(f"joint {index} has a singular bind scale")
        _vector(joint.get("pivot_runtime_world"), f"joint {index} pivot")
        channels = joint.get("permitted_animation_channels")
        if not isinstance(channels, list) or set(channels) - CHANNELS:
            raise ContractError(f"joint {index} has invalid animation channels")
        ranges = joint.get("supported_rotation_range_degrees", {})
        if set(ranges) != {"x", "y", "z"}:
            raise ContractError(f"joint {index} must define x/y/z rotation ranges")
        for axis, bounds in ranges.items():
            low, high = _vector(bounds, f"joint {index} {axis} range", size=2)
            if low > high:
                raise ContractError(f"joint {index} {axis} rotation range is reversed")
        owns_geometry = joint.get("owns_geometry")
        region = joint.get("permitted_geometry_region")
        if not isinstance(owns_geometry, bool):
            raise ContractError(f"joint {index} owns_geometry must be boolean")
        if owns_geometry:
            geometry_joints.add(index)
            if joint["classification"] != "visible_geometry" or not region:
                raise ContractError(f"joint {index} geometry metadata is inconsistent")
        elif region is not None:
            raise ContractError(f"joint {index} without geometry must use a null region")

    if tuple(joint["parent"] for joint in joints) != (
        None, 0, 1, 2, 3, 4, 5, 2, 7, 8, 9, 2, 11, 12, 13, 1,
        15, 16, 17, 1, 19, 20, 21, 22, 23, 1, 25, 26, 27, 28, 29, 0,
    ):
        raise ContractError("immutable Mewtwo 32-joint parent graph changed")
    if names[31] != "item_light":
        raise ContractError("joint 31 must retain its light-item attachment semantics")

    geometry = data.get("geometry", {})
    source = geometry.get("source", {})
    if not isinstance(source.get("path"), str):
        raise ContractError("geometry source path is missing")
    _sha256(source.get("sha256"), "geometry source hash")
    try:
        coordinate_scale = float(geometry.get("coordinate_scale"))
    except (TypeError, ValueError) as exc:
        raise ContractError("geometry coordinate scale must be numeric") from exc
    if not math.isfinite(coordinate_scale) or coordinate_scale <= 0.0:
        raise ContractError("geometry coordinate scale must be positive and finite")
    matrix_value = geometry.get("coordinate_transform")
    if not isinstance(matrix_value, list) or len(matrix_value) != 3:
        raise ContractError("coordinate transform must be a 3-by-3 matrix")
    coordinate_transform = tuple(
        _vector(row, f"coordinate row {index}")
        for index, row in enumerate(matrix_value)
    )
    model_root = runtime.get("model_root", {})
    expected_transform = _axis_matrix(
        model_root.get("source_to_runtime_axes"), coordinate_scale)
    if any(abs(coordinate_transform[row][column] - expected_transform[row][column]) > 1e-12
           for row in range(3) for column in range(3)):
        raise ContractError(
            "coordinate transform contradicts model-root source-axis and scale fields")
    determinant = _determinant3(coordinate_transform)
    if abs(determinant) < 1e-12:
        raise ContractError("coordinate transform must be nonsingular")
    root_orientation = _vector(
        model_root.get("bind_orientation_radians"), "model-root bind orientation")
    root_bind_rotation = _vector(
        joints[0]["bind_local"].get("rotation_radians"), "joint 0 bind rotation")
    if any(abs(a - b) > 1e-12 for a, b in zip(root_orientation, root_bind_rotation)):
        raise ContractError("model-root orientation contradicts joint 0 bind rotation")
    baseline = model_root.get("animation_baseline_packed")
    if (not isinstance(baseline, list) or len(baseline) != 9
            or any(not isinstance(value, int) for value in baseline)):
        raise ContractError("model-root animation baseline must contain nine packed integers")
    body = runtime.get("body", {})
    if body.get("joint") != 1:
        raise ContractError("runtime body metadata must reference joint 1")
    body_world = _vector(body.get("bind_world_position"), "body bind-world position")
    joint_body_world = _vector(joints[1].get("pivot_runtime_world"), "joint 1 pivot")
    if any(abs(a - b) > 1e-9 for a, b in zip(body_world, joint_body_world)):
        raise ContractError("body bind-world position contradicts joint 1 pivot")
    if abs(float(body.get("source_mesh_scale", math.nan)) - coordinate_scale) > 1e-12:
        raise ContractError("body source-mesh scale contradicts geometry coordinate scale")
    quantization = geometry.get("position_quantization", {})
    if (quantization.get("mode") != "nearest_s16_local_with_shared_position_overrides"
            or quantization.get("source_position_key_decimals") != 6):
        raise ContractError("runtime position-quantization policy is invalid")
    override_keys = []
    for override in quantization.get("overrides", []):
        joint = override.get("joint")
        if joint not in geometry_joints:
            raise ContractError("position-quantization override uses a non-geometry joint")
        position = _vector(
            override.get("source_position"), f"joint {joint} quantization source position")
        nearest = _vector(
            override.get("nearest_local"), f"joint {joint} nearest local position")
        selected = _vector(
            override.get("selected_local"), f"joint {joint} selected local position")
        if any(not float(value).is_integer() for value in (*nearest, *selected)):
            raise ContractError("position-quantization lattice coordinates must be integers")
        if sum(abs(int(a) - int(b)) for a, b in zip(nearest, selected)) != 1:
            raise ContractError("each quantization override must select one adjacent lattice point")
        override_keys.append((joint, position))
    if len(override_keys) != len(set(override_keys)):
        raise ContractError("position-quantization overrides must be unique")

    cut_planes = geometry.get("limb_cut_planes", {})
    if set(cut_planes) != {"arms", "legs", "leg_length_scale"}:
        raise ContractError("limb-cut contract field set is invalid")
    arms = cut_planes.get("arms", {})
    if set(arms) != {
        "method", "measure", "upper_to_forearm", "forearm_to_hand",
        "quad_triangulation", "source_triangle_owner_overrides",
    } or arms.get("method") != "exact_symmetric_absolute_source_x_double_clip" \
            or arms.get("measure") != "absolute_source_x":
        raise ContractError("arm partition contract is invalid")
    if arms.get("quad_triangulation") != {
        "primary": "maximize_minimum_nearest_local_integer_cross_squared",
        "secondary": "maximize_total_nearest_local_integer_cross_squared",
        "stable_tie_break": "original_fan_diagonal",
    }:
        raise ContractError("arm clipped-quad triangulation rule is invalid")
    upper = float(arms.get("upper_to_forearm", math.nan))
    hand = float(arms.get("forearm_to_hand", math.nan))
    if not (math.isfinite(upper) and math.isfinite(hand) and 0.0 < upper < hand):
        raise ContractError("arm clipping planes must be finite and ordered")
    arm_overrides = arms.get("source_triangle_owner_overrides")
    input_triangles = geometry.get("expected_counts", {}).get("input_triangles", 0)
    if (not isinstance(arm_overrides, dict)
            or any(not str(index).isdigit()
                   or not 0 <= int(index) < input_triangles
                   or owner not in {3, 4, 5, 11, 12, 13}
                   for index, owner in arm_overrides.items())):
        raise ContractError("arm source-triangle ownership overrides are invalid")
    legs = cut_planes.get("legs", {})
    if (set(legs) != {"axis", "upper_to_lower", "lower_to_foot"}
            or legs.get("axis") != "source_z"):
        raise ContractError("leg cut-plane contract is invalid")
    upper_to_lower = float(legs.get("upper_to_lower", math.nan))
    lower_to_foot = float(legs.get("lower_to_foot", math.nan))
    if not (math.isfinite(upper_to_lower) and math.isfinite(lower_to_foot)
            and upper_to_lower > lower_to_foot):
        raise ContractError("leg cut planes must be finite and ordered")
    if not math.isfinite(float(cut_planes["leg_length_scale"])) or float(
            cut_planes["leg_length_scale"]) <= 0.0:
        raise ContractError("leg length scale must be positive and finite")
    if abs(float(body.get("leg_length_scale_below_hip", math.nan))
           - float(cut_planes["leg_length_scale"])) > 1e-12:
        raise ContractError("body leg-length scale contradicts the limb-cut contract")

    ownership = geometry.get("triangle_ownership", {})
    if ownership.get("mode") != "one_runtime_joint_per_triangle" or ownership.get("corner_weight") != 1.0:
        raise ContractError("runtime geometry must use one full-weight joint per triangle")
    source_map = ownership.get("source_joint_to_runtime_joint", {})
    if not isinstance(source_map, dict) or not source_map:
        raise ContractError("source-to-runtime ownership map is missing")
    if any(not str(key).isdigit() or value not in geometry_joints
           for key, value in source_map.items()):
        raise ContractError("source ownership map references an invalid geometry joint")

    expected = geometry.get("expected_counts", {})
    if expected.get("runtime_joints_with_geometry") != sorted(geometry_joints):
        raise ContractError("expected geometry-joint list does not match joint ownership")
    if expected.get("runtime_triangles", 0) * 3 != expected.get("runtime_vertices", -1):
        raise ContractError("rigid runtime vertex count must be exactly three per triangle")
    if expected.get("partitioned_surface_triangles", 0) + expected.get("cap_triangles", 0) != expected.get("runtime_triangles"):
        raise ContractError("surface and cap counts do not sum to runtime triangles")
    count_fields = (
        "surface_triangles_by_joint", "cap_triangles_by_joint",
        "runtime_triangles_by_joint",
    )
    count_maps = []
    for field in count_fields:
        values = expected.get(field)
        if (not isinstance(values, dict)
                or set(values) != {str(joint) for joint in geometry_joints}
                or any(not isinstance(count, int) or count < 0
                       for count in values.values())):
            raise ContractError(f"{field} must pin every geometry joint")
        count_maps.append(values)
    surface_counts, cap_counts, runtime_counts = count_maps
    if (sum(surface_counts.values()) != expected["partitioned_surface_triangles"]
            or sum(cap_counts.values()) != expected["cap_triangles"]
            or sum(runtime_counts.values()) != expected["runtime_triangles"]):
        raise ContractError("per-joint triangle counts do not match their totals")
    if any(runtime_counts[key] != surface_counts[key] + cap_counts[key]
           for key in runtime_counts):
        raise ContractError("per-joint runtime counts do not equal surface plus cap counts")
    pairs = []
    edge_total = 0
    for loop in geometry.get("boundary_loops", []):
        pair = tuple(loop.get("joints", []))
        if len(pair) != 2 or pair[0] >= pair[1] or loop.get("edge_count", 0) <= 0:
            raise ContractError(f"invalid boundary-loop entry {loop}")
        _vector(loop.get("centroid_source"), f"boundary {pair} centroid")
        pairs.append(pair)
        edge_total += loop["edge_count"]
    if len(pairs) != len(set(pairs)):
        raise ContractError("boundary-loop joint pairs must be unique")
    if len(pairs) != 12 or expected.get("cap_triangles") != edge_total * 2:
        raise ContractError("each of the twelve rigid interfaces must be capped on both owners")

    materials = geometry.get("materials", [])
    if [material.get("id") for material in materials] != list(range(6)):
        raise ContractError("material IDs must remain the contiguous range 0..5")
    for material in materials:
        _vector(material.get("size"), f"material {material['id']} size", size=2)
        _sha256(material.get("sha256"), f"material {material['id']} source hash")
        if (material.get("n64_format") not in {"CI4", "CI8"}
                or any(joint not in geometry_joints for joint in material.get("runtime_joints", []))):
            raise ContractError(f"material {material['id']} metadata is invalid")

    gameplay = runtime.get("gameplay_references", {})
    if not isinstance(gameplay, dict) or any(
        not str(index).isdigit() or not 0 <= int(index) < 32
        or not isinstance(references, list)
        or any(not isinstance(reference, str) or not reference for reference in references)
        for index, references in gameplay.items()
    ):
        raise ContractError("gameplay-reference map is invalid")
    heavy = runtime.get("dynamic_attachments", {}).get("heavy_item", {})
    if (heavy.get("engine_joint") != 36 or heavy.get("descriptor_index") != 32
            or heavy.get("inside_fixed_32_joint_array") is not False):
        raise ContractError("dynamic heavy-item joint must remain outside the fixed ABI")

    for group, poses in data.get("qualification_poses", {}).items():
        if not isinstance(poses, list) or not poses:
            raise ContractError(f"qualification pose group {group} is empty")
        for pose in poses:
            if not isinstance(pose.get("name"), str):
                raise ContractError(f"qualification pose in {group} has no name")
            for index_text, rotations in pose.get("rotations_degrees", {}).items():
                if not str(index_text).isdigit() or not 0 <= int(index_text) < 32:
                    raise ContractError(f"qualification pose {pose['name']} uses an invalid joint")
                values = _vector(rotations, f"qualification pose {pose['name']} rotation")
                joint = joints[int(index_text)]
                for axis, value in zip("xyz", values):
                    if value and f"rotation_{axis}" not in joint["permitted_animation_channels"]:
                        raise ContractError(
                            f"qualification pose {pose['name']} uses forbidden joint {index_text} rotation_{axis}")
                    low, high = joint["supported_rotation_range_degrees"][axis]
                    if not low <= value <= high:
                        raise ContractError(
                            f"qualification pose {pose['name']} exceeds joint {index_text} rotation_{axis}")

    provenance = data.get("provenance", {})
    donor = provenance.get("runtime_donor", {})
    if donor.get("resource_id") != runtime.get("character_resource_id") or donor.get("bytes", 0) <= 0:
        raise ContractError("runtime donor provenance is incomplete")
    _sha256(donor.get("sha256"), "runtime donor hash")
    for item in provenance.get("model_candidates", []) + provenance.get("experimental_inventory", []):
        for key, value in item.items():
            if key.endswith("sha256"):
                _sha256(value, f"{item.get('label', 'inventory item')} {key}")

    outputs = data.get("outputs", {})
    for label in ("character", "blender"):
        output = outputs.get(label, {})
        if not isinstance(output.get("path"), str):
            raise ContractError(f"{label} output path is missing")
        if status == "frozen" and (not isinstance(output.get("bytes"), int) or output["bytes"] <= 0):
            raise ContractError(f"frozen {label} output byte count is missing")
        _sha256(output.get("sha256"), f"{label} output hash", optional=status != "frozen")
    for key in ("geometry_sha256", "ownership_sha256", "bind_local_sha256"):
        _sha256(outputs.get(key), key, optional=status != "frozen")
    return data


def canonical_sha256(value) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=True).encode("ascii")
    return hashlib.sha256(payload).hexdigest()


def contract_definition_sha256(contract: dict) -> str:
    """Hash the immutable model definition without the mutable gate ledger.

    Evidence is collected before candidate-to-frozen promotion.  Excluding only
    ``status`` and ``phase_gates`` prevents a report from hashing its own future
    reference/verdict while keeping skeleton, geometry, provenance, and every
    output pin inside the evidence identity.  The final Git tag binds the ledger
    and the tracked reports themselves.
    """
    definition = {
        key: value for key, value in contract.items()
        if key not in {"status", "phase_gates"}
    }
    return canonical_sha256(definition)


def refuse_frozen_output_write(path: Path, label: str) -> None:
    """Block lower-level writers from replacing a frozen canonical artifact."""
    if label not in {"character", "blender"}:
        raise ValueError(f"unknown Model ABI output label: {label}")
    canonical = (ROOT / CONTRACT["outputs"][label]["path"]).resolve()
    if CONTRACT["status"] == "frozen" and Path(path).resolve() == canonical:
        raise ContractError(
            f"Model ABI v1 is frozen; refusing to overwrite canonical {label} output")


def refuse_unpaired_canonical_output_write(path: Path, label: str) -> None:
    """Reserve canonical ABI outputs for the paired transactional publisher."""
    if label not in {"character", "blender"}:
        raise ValueError(f"unknown Model ABI output label: {label}")
    canonical = (ROOT / CONTRACT["outputs"][label]["path"]).resolve()
    if Path(path).resolve() == canonical:
        raise ContractError(
            f"refusing an unpaired write to canonical {label} output; use "
            "scripts/generate_gengar_model_v1.py --refresh-canonical"
        )


def refuse_frozen_contract_write(action: str) -> None:
    """Block in-place edits to the frozen v1 manifest."""
    if CONTRACT["status"] == "frozen":
        raise ContractError(
            f"Model ABI v1 is frozen; create an ABI revision instead of attempting to {action}")


CONTRACT = load_contract()
JOINTS = tuple(CONTRACT["runtime_abi"]["joints"])
JOINTS_BY_INDEX = {joint["index"]: joint for joint in JOINTS}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    hashes = parser.add_mutually_exclusive_group(required=True)
    hashes.add_argument("--definition-sha256", action="store_true")
    hashes.add_argument("--semantic-sha256", action="store_true")
    args = parser.parse_args()
    print(
        contract_definition_sha256(CONTRACT)
        if args.definition_sha256 else canonical_sha256(CONTRACT)
    )


if __name__ == "__main__":
    main()
