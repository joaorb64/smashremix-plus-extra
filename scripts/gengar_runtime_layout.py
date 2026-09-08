#!/usr/bin/env python3
"""Compatibility exports backed by the checked-in Gengar Model ABI v1 JSON."""

from __future__ import annotations

from pathlib import Path

from scripts.gengar_model_contract import CONTRACT, CONTRACT_PATH, JOINTS


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "extra_characters/Gengar"


def _repo_path(value: str) -> Path:
    return ROOT / Path(value)


RUNTIME = CONTRACT["runtime_abi"]
GEOMETRY = CONTRACT["geometry"]
EXPECTED_COUNTS = GEOMETRY["expected_counts"]
CHARACTER = _repo_path(CONTRACT["outputs"]["character"]["path"])
SMD = _repo_path(GEOMETRY["source"]["path"])
RUNTIME_BLEND = _repo_path(CONTRACT["outputs"]["blender"]["path"])
RUNTIME_TEXTURES = PACKAGE / "assets/runtime_textures"
ANIMATIONS = PACKAGE / "animations"

CHARACTER_FILE_ID = RUNTIME["character_resource_id"]
DESCRIPTOR_OFFSET = RUNTIME["descriptor"]["high_offset"]
LOW_DESCRIPTOR_OFFSET = RUNTIME["descriptor"]["low_offset"]
DESCRIPTOR_STRIDE = RUNTIME["descriptor"]["stride_bytes"]
JOINT_COUNT = RUNTIME["joint_count"]
SCALE = GEOMETRY["coordinate_scale"]
COORDINATE_TRANSFORM = tuple(
    tuple(float(value) for value in row)
    for row in GEOMETRY["coordinate_transform"]
)
LEG_LENGTH_SCALE = GEOMETRY["limb_cut_planes"]["leg_length_scale"]
RIG_NAME = "GengarRuntimeRig"
MODEL_ROOT_TRANSFORM = tuple(RUNTIME["model_root"]["animation_baseline_packed"])
# Deprecated CLI spelling retained for compatibility. These are packed native
# idle values, not runtime-space translation coordinates.
DEFAULT_BODY_TRANSLATION = (58, -372, 151)

PARENTS = tuple(joint["parent"] for joint in JOINTS)
JOINT_NAMES = {joint["index"]: joint["name"] for joint in JOINTS}
BIND_LOCAL = tuple((
    *joint["bind_local"]["translation"],
    *joint["bind_local"]["rotation_radians"],
    *joint["bind_local"]["scale"],
) for joint in JOINTS)
PIVOT_RUNTIME_WORLD = {
    joint["index"]: tuple(joint["pivot_runtime_world"]) for joint in JOINTS
}
JOINT_CLASSIFICATIONS = {
    joint["index"]: joint["classification"] for joint in JOINTS
}
PERMITTED_ANIMATION_CHANNELS = {
    joint["index"]: tuple(joint["permitted_animation_channels"]) for joint in JOINTS
}
SUPPORTED_ROTATION_RANGES = {
    joint["index"]: {
        axis: tuple(bounds)
        for axis, bounds in joint["supported_rotation_range_degrees"].items()
    }
    for joint in JOINTS
}

SOURCE_TO_RUNTIME = {
    int(source): joint
    for source, joint in GEOMETRY["triangle_ownership"]["source_joint_to_runtime_joint"].items()
}
EXPECTED_SOURCE_TRIANGLES = EXPECTED_COUNTS["input_triangles"]
EXPECTED_CUT_EDGES = {
    tuple(loop["joints"]): loop["edge_count"] for loop in GEOMETRY["boundary_loops"]
}
EXPECTED_CUT_CENTROIDS = {
    tuple(loop["joints"]): tuple(loop["centroid_source"])
    for loop in GEOMETRY["boundary_loops"]
}
CUT_PLANES = GEOMETRY["limb_cut_planes"]
MATERIALS = tuple(GEOMETRY["materials"])
POSITION_QUANTIZATION = GEOMETRY["position_quantization"]
QUALIFICATION_POSES = CONTRACT["qualification_poses"]

DISPLAY_PARTS = {
    joint["permitted_geometry_region"]: {
        "joint": joint["index"],
        "default": joint.get("default_visibility", "visible"),
        **({"states": ("hidden", "visible")}
           if joint.get("default_visibility") == "hidden" else {}),
    }
    for joint in JOINTS if joint["owns_geometry"]
}

# Exported gameplay actions carry explicit neutral tracks for articulated
# descendants. Omitting one can leave it in an inherited donor orientation.
_GEOMETRY_JOINTS = {joint["index"] for joint in JOINTS if joint["owns_geometry"]}
VISIBLE_CHILD_JOINTS = tuple(
    joint["index"] for joint in JOINTS
    if (joint["owns_geometry"] and joint["parent"] in _GEOMETRY_JOINTS
        and joint["parent"] != 1)
)


def bone_name(joint: int) -> str:
    return f"j{joint:02d}_{JOINT_NAMES[joint]}"
