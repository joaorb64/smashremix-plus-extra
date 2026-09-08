#!/usr/bin/env python3
"""Render deterministic, ownership-colored Gengar articulation pose evidence.

Run this with Blender.  The canonical scene is opened read-only, posed from the
same absolute local Euler values written by ``export_gengar_animations.py``,
and never saved.  The limb stages expose right/left mirror behavior and the
``full_model`` stage renders every contract manifest pose.  Blender evidence is
mechanical preview evidence only, not runtime range qualification.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


ROOT = Path(__file__).resolve().parents[1]
QUALIFICATION_TOOL_PATH = Path(__file__).resolve()
QUALIFICATION_TOOL_SHA256 = hashlib.sha256(
    QUALIFICATION_TOOL_PATH.read_bytes()
).hexdigest()
sys.path.insert(0, str(ROOT))

from scripts.gengar_runtime_layout import (  # noqa: E402
    BIND_LOCAL,
    CONTRACT_PATH,
    JOINT_COUNT,
    PARENTS,
    PERMITTED_ANIMATION_CHANNELS,
    PIVOT_RUNTIME_WORLD,
    QUALIFICATION_POSES,
    RIG_NAME,
    RUNTIME_BLEND,
    SUPPORTED_ROTATION_RANGES,
)
from scripts.gengar_model_contract import (  # noqa: E402
    CONTRACT,
    canonical_sha256,
    contract_definition_sha256,
)
from scripts.gengar_transform_contract import pack_rotation, unpack_rotation  # noqa: E402
from scripts.export_gengar_animations import ANIMATION_LOCK_JOINTS  # noqa: E402


COLORS = {
    1: (0.20, 0.07, 0.34, 1.0),
    3: (0.95, 0.15, 0.24, 1.0),
    4: (1.00, 0.48, 0.05, 1.0),
    5: (1.00, 0.88, 0.08, 1.0),
    11: (0.96, 0.18, 0.62, 1.0),
    12: (0.62, 0.26, 0.96, 1.0),
    13: (0.30, 0.52, 1.00, 1.0),
    15: (0.74, 0.18, 0.47, 1.0),
    19: (0.48, 0.90, 0.08, 1.0),
    20: (0.15, 0.78, 0.26, 1.0),
    21: (0.05, 0.62, 0.48, 1.0),
    25: (0.04, 0.75, 0.64, 1.0),
    26: (0.06, 0.52, 0.96, 1.0),
    27: (0.28, 0.24, 0.92, 1.0),
}
DEFAULT_COLOR = (0.28, 0.10, 0.42, 1.0)
PNG_STABLE_CHUNKS = {
    b"IHDR", b"PLTE", b"tRNS", b"sRGB", b"gAMA", b"cHRM", b"IDAT", b"IEND",
}
STRICT_INTERSECTION_EPSILON = 1e-7
# Coplanar classification is deliberately expressed in world-space units.
# Evaluated mesh coordinates are float32, so a 1e-5 plane allowance is still
# tiny at this model's hundreds-of-units scale while tolerating transform
# roundoff.  Positive projected overlap is gated above numerical area noise;
# edge- and vertex-only contact therefore remain zero-area by construction.
COPLANAR_NORMAL_EPSILON = 1e-6
COPLANAR_PLANE_DISTANCE_EPSILON = 1e-5
COPLANAR_OVERLAP_AREA_EPSILON = 1e-8
CONTAINMENT_SURFACE_EPSILON = 1e-5
CONTAINMENT_DEPTH_BASELINE_TOLERANCE = 1e-3
CONTAINMENT_RAY_DIRECTIONS = (
    (1.0, 0.3713906763541037, 0.6947465906068658),
    (-0.2193817272381391, 1.0, 0.5176380902050415),
    (0.4567727288213004, -0.2836621854632263, 1.0),
)
REST_BIND_MATRIX_TOLERANCE = 1e-4
POSE_MATRIX_TOLERANCE = 1e-4
COLLISION_AUDIT_ALGORITHM_VERSION = (
    "strict-nonadjacent-v4-coplanar-area-closed-parity-ambiguity-gated")
# Evaluated armature coordinates are float32.  Summing an unchanged rigid
# intersection curve across several triangles can drift by roughly 6e-4 scene
# units, so keep the bind comparison above that noise while remaining tiny
# relative to the model's hundreds-of-units scale.
COLLISION_CUT_LENGTH_BASELINE_TOLERANCE = 1e-3
STAGE_JOINTS = {
    "right_arm": (3, 4, 5),
    "left_arm": (11, 12, 13),
    "left_leg": (19, 20, 21),
    "right_leg": (25, 26, 27),
    "full_model": (3, 4, 5, 11, 12, 13, 19, 20, 21, 25, 26, 27),
}
STAGE_VIEW_JOINTS = {
    **STAGE_JOINTS,
    "full_model": (1, 3, 4, 5, 11, 12, 13, 15,
                   19, 20, 21, 25, 26, 27),
}
STAGE_INTERFACES = {
    "right_arm": ((1, 3, 3), (3, 4, 4), (4, 5, 5)),
    "left_arm": ((1, 11, 11), (11, 12, 12), (12, 13, 13)),
    "left_leg": ((1, 19, 19), (19, 20, 20), (20, 21, 21)),
    "right_leg": ((1, 25, 25), (25, 26, 26), (26, 27, 27)),
    "full_model": (
        (1, 3, 3), (3, 4, 4), (4, 5, 5),
        (1, 11, 11), (11, 12, 12), (12, 13, 13),
        (1, 19, 19), (19, 20, 20), (20, 21, 21),
        (1, 25, 25), (25, 26, 26), (26, 27, 27),
    ),
}
MIRROR_JOINT = {
    3: 11, 4: 12, 5: 13,
    11: 3, 12: 4, 13: 5,
    19: 25, 20: 26, 21: 27,
    25: 19, 26: 20, 27: 21,
}
MIRROR_PAIRS = ((3, 11), (4, 12), (5, 13),
                (25, 19), (26, 20), (27, 21))
FULL_MODEL_SYMMETRY_PAIRS = {
    "arms_extended": ((3, 11),),
    "elbows_bent": ((4, 12),),
    "crouched_legs": ((25, 19), (26, 20)),
    "combined": ((3, 11), (4, 12)),
    "maximum_supported": MIRROR_PAIRS,
}
SAFE_ARM_SWEEP = (
    {"name": "shoulder_negative_45", "rotations_degrees": {"3": [0, 0, -45]}},
    {"name": "shoulder_negative_35", "rotations_degrees": {"3": [0, 0, -35]}},
    {"name": "shoulder_negative_25", "rotations_degrees": {"3": [0, 0, -25]}},
    {"name": "wrist_negative_30", "rotations_degrees": {"5": [0, 0, -30]}},
    {"name": "wrist_negative_20", "rotations_degrees": {"5": [0, 0, -20]}},
    {"name": "wrist_positive_60", "rotations_degrees": {"5": [0, 0, 60]}},
    {"name": "shoulder_negative_35_elbow_negative_85",
     "rotations_degrees": {"3": [0, 0, -35], "4": [0, 0, -85]}},
)

# Provisional render-only poses for the final double-cut arm partition.  They
# are deliberately outside the contract until evaluated Blender geometry and
# the packed bind-to-pose sweep accept all six non-bind diagnostics.
COLLISION_SAFE_FULL_CANDIDATES = (
    {
        "name": "arms_extended",
        "rotations_degrees": {
            "3": [0, 0, 60], "11": [0, 0, -60],
        },
    },
    {
        "name": "elbows_bent",
        "rotations_degrees": {
            "4": [0, 0, -45], "12": [0, 0, 45],
        },
    },
    {
        "name": "crouched_legs",
        "rotations_degrees": {
            "19": [-40, 0, 0], "20": [-80, 0, 0],
            "25": [40, 0, 0], "26": [80, 0, 0],
        },
    },
    {
        "name": "right_leg_raised",
        "rotations_degrees": {
            "25": [60, 0, 0], "26": [85, 0, 0],
        },
    },
    {
        "name": "combined",
        "rotations_degrees": {
            "3": [0, 0, 50], "4": [0, 0, -35], "5": [0, 0, 20],
            "11": [0, 0, -50], "12": [0, 0, 35], "13": [0, 0, -20],
            "19": [-35, 0, 0], "20": [-70, 0, 0],
            "25": [50, 0, 0], "26": [80, 0, 0],
        },
    },
    {
        "name": "maximum_supported",
        "rotations_degrees": {
            "3": [0, 0, 60], "4": [0, 0, -45], "5": [0, 0, 30],
            "11": [0, 0, -60], "12": [0, 0, 45], "13": [0, 0, -30],
            "19": [-70, 0, 0], "20": [-120, 0, 0], "21": [60, 0, 0],
            "25": [70, 0, 0], "26": [120, 0, 0], "27": [-60, 0, 0],
        },
    },
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=tuple(STAGE_JOINTS), required=True)
    parser.add_argument("--blend", type=Path, default=RUNTIME_BLEND)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--pose-set", choices=(
        "contract", "safe_arm_sweep", "collision_safe_full_candidates"),
                        default="contract")
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:])


def mirror_pose_specs(source_stage: str) -> list[dict[str, object]]:
    result = []
    for source in QUALIFICATION_POSES[source_stage]:
        rotations = {
            str(MIRROR_JOINT[int(joint)]): [-float(value) for value in values]
            for joint, values in source["rotations_degrees"].items()
        }
        result.append({
            "name": f"mirrored_{source['name']}",
            "mirrored_from": source["name"],
            "rotations_degrees": rotations,
        })
    return result


def selected_pose_specs(stage: str, pose_set: str) -> list[dict[str, object]]:
    if pose_set == "safe_arm_sweep":
        selected = list(SAFE_ARM_SWEEP)
    elif pose_set == "collision_safe_full_candidates":
        selected = list(COLLISION_SAFE_FULL_CANDIDATES)
    elif stage == "left_arm":
        selected = mirror_pose_specs("right_arm")
    elif stage == "left_leg":
        selected = mirror_pose_specs("right_leg")
    else:
        selected = list(QUALIFICATION_POSES[stage])
    if selected and selected[0]["name"] == "bind":
        return selected
    return [{"name": "bind", "rotations_degrees": {}}, *selected]


def stage_animation_tracks(stage: str) -> tuple[int, ...]:
    """Tracks a phase-local diagnostic would carry; render-only for new stages."""
    return tuple(sorted(set(ANIMATION_LOCK_JOINTS + STAGE_JOINTS[stage])))


def validate_mirror_contract() -> dict[str, object]:
    ranges = []
    channel_pairs = []
    for right, left in MIRROR_PAIRS:
        for axis in "xyz":
            right_range = tuple(SUPPORTED_ROTATION_RANGES[right][axis])
            left_range = tuple(SUPPORTED_ROTATION_RANGES[left][axis])
            expected_left = (-right_range[1], -right_range[0])
            if left_range != expected_left:
                raise RuntimeError(
                    f"joint {right}/{left} {axis} ranges are not mirrored: "
                    f"{right_range} -> {left_range}, expected {expected_left}")
            ranges.append({
                "right_joint": right,
                "left_joint": left,
                "axis": axis,
                "right_range": list(right_range),
                "left_range": list(left_range),
            })
        if set(PERMITTED_ANIMATION_CHANNELS[right]) != set(
                PERMITTED_ANIMATION_CHANNELS[left]):
            raise RuntimeError(f"joint {right}/{left} animation channels are not mirrored")
        channel_pairs.append({
            "right_joint": right,
            "left_joint": left,
            "right_channels": list(PERMITTED_ANIMATION_CHANNELS[right]),
            "left_channels": list(PERMITTED_ANIMATION_CHANNELS[left]),
        })

    full_pose_symmetry = []
    for pose in QUALIFICATION_POSES["full_model"]:
        rotations = {int(joint): tuple(values)
                     for joint, values in pose["rotations_degrees"].items()}
        checked = []
        for right, left in FULL_MODEL_SYMMETRY_PAIRS.get(pose["name"], ()):
            if right not in rotations or left not in rotations:
                raise RuntimeError(
                    f"full-model pose {pose['name']} omits mirror pair {right}/{left}")
            if any(abs(float(rotations[right][axis]) + float(rotations[left][axis])) > 1e-9
                   for axis in range(3)):
                raise RuntimeError(
                    f"full-model pose {pose['name']} is asymmetric at {right}/{left}: "
                    f"{rotations[right]} vs {rotations[left]}")
            checked.append([right, left])
        paired_joints = {joint for pair in checked for joint in pair}
        full_pose_symmetry.append({
            "pose": pose["name"],
            "checked_pairs": checked,
            "unpaired_animated_joints": sorted(set(rotations) - paired_joints),
        })
    return {"range_and_channel_symmetry_pass": True,
            "ranges": ranges, "channel_pairs": channel_pairs,
            "full_pose_symmetry": full_pose_symmetry}


def validate_pose_ranges(pose_specs: list[dict[str, object]]) -> None:
    axes = "xyz"
    for pose in pose_specs:
        for text_joint, values in pose["rotations_degrees"].items():
            joint = int(text_joint)
            if len(values) != 3:
                raise RuntimeError(f"{pose['name']} joint {joint} is not XYZ")
            for axis_index, value in enumerate(values):
                low, high = SUPPORTED_ROTATION_RANGES[joint][axes[axis_index]]
                if not low <= float(value) <= high:
                    raise RuntimeError(
                        f"{pose['name']} joint {joint} {axes[axis_index]}={value} "
                        f"outside supported range {low}..{high}")
                channel = f"rotation_{axes[axis_index]}"
                if value and channel not in PERMITTED_ANIMATION_CHANNELS[joint]:
                    raise RuntimeError(
                        f"{pose['name']} joint {joint} uses forbidden channel {channel}")


def mirror_geometry_report(model, vertex_owner: dict[int, int],
                           owner_triangles: dict[int, int]) -> dict[str, object]:
    owner_points = {
        owner: [model.matrix_world @ vertex.co for vertex in model.data.vertices
                if vertex_owner[vertex.index] == owner]
        for pair in MIRROR_PAIRS for owner in pair
    }

    def reflected_nearest_errors(source: list[Vector], target: list[Vector]) -> list[float]:
        if not source or not target:
            return [math.inf]
        return [min((Vector((-point.x, point.y, point.z)) - candidate).length
                    for candidate in target)
                for point in source]

    pairs = []
    for right, left in MIRROR_PAIRS:
        right_pivot = Vector(PIVOT_RUNTIME_WORLD[right])
        left_pivot = Vector(PIVOT_RUNTIME_WORLD[left])
        reflected_right = Vector((-right_pivot.x, right_pivot.y, right_pivot.z))
        vertex_errors = (
            reflected_nearest_errors(owner_points[right], owner_points[left]) +
            reflected_nearest_errors(owner_points[left], owner_points[right])
        )
        pairs.append({
            "right_joint": right,
            "left_joint": left,
            "right_owner_vertices": len(owner_points[right]),
            "left_owner_vertices": len(owner_points[left]),
            "right_owner_triangles": owner_triangles.get(right, 0),
            "left_owner_triangles": owner_triangles.get(left, 0),
            "triangle_count_delta_left_minus_right": (
                owner_triangles.get(left, 0) - owner_triangles.get(right, 0)),
            "reflected_vertex_mean_nearest_error": sum(vertex_errors) / len(vertex_errors),
            "reflected_vertex_hausdorff_error": max(vertex_errors),
            "reflected_pivot_error": (left_pivot - reflected_right).length,
            "right_pivot": list(right_pivot),
            "left_pivot": list(left_pivot),
        })
    return {"pairs": pairs}


def local_matrix(values: tuple[float, ...], delta_degrees=(0.0, 0.0, 0.0),
                 quantize_rotation: bool = False) -> Matrix:
    tx, ty, tz, rx, ry, rz, sx, sy, sz = values
    rotations = tuple(angle + math.radians(float(delta))
                      for angle, delta in zip((rx, ry, rz), delta_degrees))
    if quantize_rotation:
        # Animated joints receive the exact signed values written to FigaTree.
        rotations = tuple(unpack_rotation(pack_rotation(angle)) for angle in rotations)
    rx, ry, rz = rotations
    return (
        Matrix.Translation((tx, ty, tz))
        @ Matrix.Rotation(rz, 4, "Z")
        @ Matrix.Rotation(ry, 4, "Y")
        @ Matrix.Rotation(rx, 4, "X")
        @ Matrix.Diagonal((sx, sy, sz, 1.0))
    )


def indexed_bones(items) -> dict[int, object]:
    result = {}
    for bone in items:
        match = re.fullmatch(r"j(\d\d)_.+", bone.name)
        if match:
            result[int(match.group(1))] = bone
    if sorted(result) != list(range(JOINT_COUNT)):
        raise RuntimeError(f"runtime rig does not contain exactly joints 0-{JOINT_COUNT - 1}")
    return result


def contract_world(rotations_degrees: dict[str, list[float]],
                   animated_joints: tuple[int, ...] = ()) -> list[Matrix]:
    deltas = {int(joint): tuple(values)
              for joint, values in rotations_degrees.items()}
    unexpected = sorted(set(deltas) - set(range(JOINT_COUNT)))
    if unexpected:
        raise RuntimeError(f"pose has invalid joints: {unexpected}")
    world = []
    for joint, values in enumerate(BIND_LOCAL):
        local = local_matrix(
            values,
            deltas.get(joint, (0.0, 0.0, 0.0)),
            quantize_rotation=joint in animated_joints,
        )
        parent = PARENTS[joint]
        world.append(local if parent is None else world[parent] @ local)
    return world


def apply_pose(rig, pose_bones: dict[int, object],
               rotations_degrees: dict[str, list[float]],
               animated_joints: tuple[int, ...]) -> list[Matrix]:
    world = contract_world(rotations_degrees, animated_joints)
    for bone in pose_bones.values():
        bone.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    for joint in range(JOINT_COUNT):
        pose_bones[joint].matrix = world[joint]
        # Blender resolves a child matrix through its evaluated parent. Keep
        # the dependency graph current while walking the runtime hierarchy.
        bpy.context.view_layer.update()
    return world


def matrix_max_error(left: Matrix, right: Matrix) -> float:
    return max(abs(float(left[row][column] - right[row][column]))
               for row in range(4) for column in range(4))


def pose_matrix_metrics(rig, pose_bones, expected_world, stage: str) -> dict[str, object]:
    rest_bones = indexed_bones(rig.data.bones)
    pose_errors = {joint: matrix_max_error(pose_bones[joint].matrix, expected_world[joint])
                   for joint in range(JOINT_COUNT)}
    deformations = {
        joint: pose_bones[joint].matrix @ rest_bones[joint].matrix_local.inverted_safe()
        for joint in STAGE_JOINTS[stage]
    }
    parent_child_errors = []
    stage_joints = STAGE_JOINTS[stage]
    for parent, child, _pivot in STAGE_INTERFACES[stage]:
        if parent not in deformations or child not in deformations:
            continue
        parent_child_errors.append({
            "joints": [parent, child],
            "deformation_matrix_max_error": matrix_max_error(
                deformations[parent], deformations[child]),
        })
    return {
        "pose_matrix_max_error": max(pose_errors.values()),
        "pose_matrix_errors": {str(joint): value for joint, value in pose_errors.items()
                               if value > 1e-6},
        "inherited_deformation_differences": parent_child_errors,
    }


def validate_rest_bind(rig) -> float:
    edit_bones = indexed_bones(rig.data.bones)
    expected = contract_world({})
    maximum = 0.0
    for joint in range(JOINT_COUNT):
        actual = edit_bones[joint].matrix_local
        maximum = max(maximum, max(
            abs(float(actual[row][column] - expected[joint][row][column]))
            for row in range(4) for column in range(4)
        ))
    if maximum > REST_BIND_MATRIX_TOLERANCE:
        raise RuntimeError(
            f"canonical Blender rest bind differs from the Model ABI contract: {maximum:.9g}")
    return maximum


def geometry_owners(model) -> tuple[dict[int, int], dict[int, int]]:
    group_joint = {}
    for group in model.vertex_groups:
        match = re.fullmatch(r"j(\d\d)_.+", group.name)
        if match:
            group_joint[group.index] = int(match.group(1))
    vertex_owner = {}
    for vertex in model.data.vertices:
        owners = [group_joint[group.group] for group in vertex.groups
                  if group.group in group_joint and group.weight > 1.0 - 1e-6]
        if len(owners) != 1 or len(vertex.groups) != 1:
            raise RuntimeError(
                f"vertex {vertex.index} does not have one full-weight runtime owner: {owners}")
        vertex_owner[vertex.index] = owners[0]
    polygon_owner = {}
    for polygon in model.data.polygons:
        owners = {vertex_owner[index] for index in polygon.vertices}
        if len(owners) != 1:
            raise RuntimeError(f"polygon {polygon.index} crosses runtime owners: {sorted(owners)}")
        polygon_owner[polygon.index] = owners.pop()
    return vertex_owner, polygon_owner


def intended_owner_interfaces(owners: tuple[int, ...]) -> tuple[tuple[int, int], ...]:
    """Return direct visible-geometry interfaces, skipping empty helper joints."""
    owner_set = set(owners)
    result = set()
    for child in owners:
        parent = PARENTS[child]
        while parent is not None and parent not in owner_set:
            parent = PARENTS[parent]
        if parent is not None:
            result.add(tuple(sorted((parent, child))))
    return tuple(sorted(result))


def audited_owner_pairs(
        owners: tuple[int, ...],
        excluded_interfaces: tuple[tuple[int, int], ...],
) -> tuple[tuple[int, int], ...]:
    excluded = set(excluded_interfaces)
    return tuple(
        (left, right)
        for index, left in enumerate(owners)
        for right in owners[index + 1:]
        if (left, right) not in excluded
    )


def evaluated_owner_triangles(
        model, polygon_owner: dict[int, int], owners: tuple[int, ...],
) -> dict[int, list[tuple[Vector, Vector, Vector]]]:
    """Collect evaluated world-space triangles while retaining source ownership."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = model.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        mesh.calc_loop_triangles()
        result = {owner: [] for owner in owners}
        for triangle in mesh.loop_triangles:
            try:
                owner = polygon_owner[triangle.polygon_index]
            except KeyError as error:
                raise RuntimeError(
                    "evaluated mesh topology no longer maps to source polygon ownership"
                ) from error
            if owner not in result:
                raise RuntimeError(f"evaluated triangle has unexpected owner {owner}")
            result[owner].append(tuple(
                evaluated.matrix_world @ mesh.vertices[index].co
                for index in triangle.vertices
            ))
        empty = [owner for owner, triangles in result.items() if not triangles]
        if empty:
            raise RuntimeError(f"evaluated geometry owners have no triangles: {empty}")
        return result
    finally:
        evaluated.to_mesh_clear()


def owner_triangle_bvh(triangles: list[tuple[Vector, Vector, Vector]]) -> BVHTree:
    """Build a BVH whose polygon index maps one-to-one to ``triangles``."""
    vertices = []
    polygons = []
    for triangle in triangles:
        start = len(vertices)
        vertices.extend(triangle)
        polygons.append((start, start + 1, start + 2))
    return BVHTree.FromPolygons(
        vertices, polygons, all_triangles=True, epsilon=0.0)


def strict_segment_triangle_intersection(
        start: Vector, end: Vector,
        triangle: tuple[Vector, Vector, Vector],
        epsilon: float = STRICT_INTERSECTION_EPSILON,
) -> Vector | None:
    """Return a proper interior crossing; reject coplanar, edge, and endpoint contact."""
    first, second, third = triangle
    direction = end - start
    edge_one = second - first
    edge_two = third - first
    determinant_vector = direction.cross(edge_two)
    determinant = edge_one.dot(determinant_vector)
    if abs(determinant) < epsilon:
        return None
    inverse = 1.0 / determinant
    offset = start - first
    barycentric_u = inverse * offset.dot(determinant_vector)
    if not epsilon < barycentric_u < 1.0 - epsilon:
        return None
    cross = offset.cross(edge_one)
    barycentric_v = inverse * direction.dot(cross)
    if (barycentric_v <= epsilon or
            barycentric_u + barycentric_v >= 1.0 - epsilon):
        return None
    segment_parameter = inverse * edge_two.dot(cross)
    if not epsilon < segment_parameter < 1.0 - epsilon:
        return None
    return start + direction * segment_parameter


def strict_triangle_intersection_points(
        left: tuple[Vector, Vector, Vector],
        right: tuple[Vector, Vector, Vector],
) -> list[Vector]:
    """Return unique proper crossings from all six directed triangle edges."""
    points = []
    for source, target in ((left, right), (right, left)):
        for index, start in enumerate(source):
            point = strict_segment_triangle_intersection(
                start, source[(index + 1) % 3], target)
            if point is None:
                continue
            if all((point - existing).length > STRICT_INTERSECTION_EPSILON
                   for existing in points):
                points.append(point)
    return points


def signed_polygon_area_2d(points: list[tuple[float, float]]) -> float:
    return 0.5 * sum(
        points[index][0] * points[(index + 1) % len(points)][1] -
        points[(index + 1) % len(points)][0] * points[index][1]
        for index in range(len(points))
    )


def cross_2d(
        start: tuple[float, float], end: tuple[float, float],
        point: tuple[float, float],
) -> float:
    return ((end[0] - start[0]) * (point[1] - start[1]) -
            (end[1] - start[1]) * (point[0] - start[0]))


def clip_convex_polygon_2d(
        subject: list[tuple[float, float]],
        clip_triangle: list[tuple[float, float]],
) -> list[tuple[float, float]]:
    """Clip a convex polygon against a triangle, retaining boundary contact."""
    orientation = 1.0 if signed_polygon_area_2d(clip_triangle) >= 0.0 else -1.0
    output = list(subject)
    for index, clip_start in enumerate(clip_triangle):
        clip_end = clip_triangle[(index + 1) % len(clip_triangle)]
        input_points = output
        output = []
        if not input_points:
            break
        segment_start = input_points[-1]
        start_distance = orientation * cross_2d(
            clip_start, clip_end, segment_start)
        for segment_end in input_points:
            end_distance = orientation * cross_2d(
                clip_start, clip_end, segment_end)
            start_inside = start_distance >= -STRICT_INTERSECTION_EPSILON
            end_inside = end_distance >= -STRICT_INTERSECTION_EPSILON
            if start_inside != end_inside:
                denominator = start_distance - end_distance
                if abs(denominator) > STRICT_INTERSECTION_EPSILON:
                    parameter = start_distance / denominator
                    output.append((
                        segment_start[0] + parameter * (
                            segment_end[0] - segment_start[0]),
                        segment_start[1] + parameter * (
                            segment_end[1] - segment_start[1]),
                    ))
            if end_inside:
                output.append(segment_end)
            segment_start = segment_end
            start_distance = end_distance

    deduplicated = []
    for point in output:
        if not deduplicated or math.hypot(
                point[0] - deduplicated[-1][0],
                point[1] - deduplicated[-1][1]) > STRICT_INTERSECTION_EPSILON:
            deduplicated.append(point)
    if len(deduplicated) > 1 and math.hypot(
            deduplicated[0][0] - deduplicated[-1][0],
            deduplicated[0][1] - deduplicated[-1][1]
    ) <= STRICT_INTERSECTION_EPSILON:
        deduplicated.pop()
    return deduplicated


def coplanar_triangle_overlap_area(
        left: tuple[Vector, Vector, Vector],
        right: tuple[Vector, Vector, Vector],
) -> float | None:
    """Return 3D positive-area overlap, zero for touch, or None if noncoplanar."""
    left_normal = (left[1] - left[0]).cross(left[2] - left[0])
    right_normal = (right[1] - right[0]).cross(right[2] - right[0])
    if (left_normal.length <= STRICT_INTERSECTION_EPSILON or
            right_normal.length <= STRICT_INTERSECTION_EPSILON):
        return None
    left_normal.normalize()
    right_normal.normalize()
    if left_normal.cross(right_normal).length > COPLANAR_NORMAL_EPSILON:
        return None
    if any(abs((point - left[0]).dot(left_normal)) >
           COPLANAR_PLANE_DISTANCE_EPSILON for point in right):
        return None
    if any(abs((point - right[0]).dot(right_normal)) >
           COPLANAR_PLANE_DISTANCE_EPSILON for point in left):
        return None

    # Dropping the dominant normal component maximizes projected area and
    # avoids the unstable near-edge-on projection cases.
    drop_axis = max(range(3), key=lambda axis: abs(left_normal[axis]))
    kept_axes = tuple(axis for axis in range(3) if axis != drop_axis)

    def project(triangle):
        return [(float(point[kept_axes[0]]), float(point[kept_axes[1]]))
                for point in triangle]

    intersection = clip_convex_polygon_2d(project(left), project(right))
    if len(intersection) < 3:
        return 0.0
    projected_area = abs(signed_polygon_area_2d(intersection))
    area = projected_area / abs(left_normal[drop_axis])
    return area if area > COPLANAR_OVERLAP_AREA_EPSILON else 0.0


def closed_triangle_surface(
        triangles: list[tuple[Vector, Vector, Vector]],
) -> bool:
    """Return whether coordinate-welded triangle edges form a closed 2-manifold."""
    edge_counts = {}

    def key(point: Vector) -> tuple[float, float, float]:
        # Repeated evaluated references to one source vertex are bit-identical;
        # float tuples therefore weld split-loop copies without spatial guesses.
        return tuple(float(value) for value in point)

    for triangle in triangles:
        vertices = [key(point) for point in triangle]
        for index, start in enumerate(vertices):
            edge = tuple(sorted((start, vertices[(index + 1) % 3])))
            edge_counts[edge] = edge_counts.get(edge, 0) + 1
    return bool(edge_counts) and all(count == 2 for count in edge_counts.values())


def ray_parity_inside(
        point: Vector, tree: BVHTree, direction: Vector,
) -> bool | None:
    """Classify a point by successive deterministic BVH ray crossings."""
    direction = direction.normalized()
    origin = point.copy()
    crossings = 0
    # Advancing beyond each hit prevents the same triangle from being returned
    # repeatedly and naturally deduplicates triangles sharing the struck edge.
    advance = CONTAINMENT_SURFACE_EPSILON * 2.0
    consecutive_zero_distance_hits = 0
    for _iteration in range(4096):
        location, _normal, _index, distance = tree.ray_cast(
            origin, direction, 1e12)
        if location is None:
            return crossings % 2 == 1
        if distance <= CONTAINMENT_SURFACE_EPSILON:
            # A ray lying exactly on a triangle can be reported continuously.
            # Discard that direction after a bounded number of zero-progress
            # hits; the other two non-axis-aligned rays retain majority parity.
            consecutive_zero_distance_hits += 1
            if consecutive_zero_distance_hits >= 8:
                return None
            origin = location + direction * advance
            continue
        consecutive_zero_distance_hits = 0
        crossings += 1
        origin = location + direction * advance
    return None


def point_in_closed_surface(
        point: Vector, tree: BVHTree,
) -> tuple[bool, bool, float]:
    """Return majority parity, unresolved parity, and nearest-surface depth."""
    nearest = tree.find_nearest(point)
    if nearest is None or nearest[0] is None:
        return False, True, 0.0
    depth = float(nearest[3])
    if depth <= CONTAINMENT_SURFACE_EPSILON:
        # Boundary samples do not establish positive-volume containment.
        return False, False, depth
    parities = [ray_parity_inside(point, tree, Vector(direction))
                for direction in CONTAINMENT_RAY_DIRECTIONS]
    valid = [parity for parity in parities if parity is not None]
    if not valid:
        return False, True, depth
    inside_votes = sum(valid)
    outside_votes = len(valid) - inside_votes
    inside = inside_votes > outside_votes
    # A 2-1 result is the intended deterministic majority, not an unresolved
    # classification.  Fail closed only when fewer than two rays make progress
    # or the usable votes tie.
    unresolved = len(valid) < 2 or inside_votes == outside_votes
    return inside, unresolved, depth


def directional_containment_metrics(
        source: list[tuple[Vector, Vector, Vector]],
        target: list[tuple[Vector, Vector, Vector]],
        target_tree: BVHTree,
) -> dict[str, float | int]:
    contained = 0
    ambiguous = 0
    total_depth = 0.0
    maximum_depth = 0.0
    target_points = [point for triangle in target for point in triangle]
    bounds_min = tuple(min(point[axis] for point in target_points)
                       for axis in range(3))
    bounds_max = tuple(max(point[axis] for point in target_points)
                       for axis in range(3))
    for triangle in source:
        centroid = sum(triangle, Vector()) / 3.0
        if any(centroid[axis] < bounds_min[axis] - CONTAINMENT_SURFACE_EPSILON or
               centroid[axis] > bounds_max[axis] + CONTAINMENT_SURFACE_EPSILON
               for axis in range(3)):
            continue
        inside, disagreed, depth = point_in_closed_surface(centroid, target_tree)
        ambiguous += int(disagreed)
        if inside:
            contained += 1
            total_depth += depth
            maximum_depth = max(maximum_depth, depth)
    return {
        "tested_triangle_centroids": len(source),
        "contained_triangle_centroids": contained,
        "ambiguous_triangle_centroids": ambiguous,
        "total_containment_depth": total_depth,
        "maximum_containment_depth": maximum_depth,
    }


def strict_owner_pair_metrics(
        owner_triangles: dict[int, list[tuple[Vector, Vector, Vector]]],
        pairs: tuple[tuple[int, int], ...],
        prebuilt_trees: dict[int, BVHTree] | None = None,
        measure_containment: bool = True,
) -> dict[tuple[int, int], dict[str, float | int]]:
    """Measure strict surface-crossing pairs and their triangulated cut length."""
    prebuilt_trees = prebuilt_trees or {}
    trees = {
        owner: (prebuilt_trees[owner] if owner in prebuilt_trees
                else owner_triangle_bvh(triangles))
        for owner, triangles in owner_triangles.items()
    }
    closed = ({
        owner: closed_triangle_surface(triangles)
        for owner, triangles in owner_triangles.items()
    } if measure_containment else {owner: False for owner in owner_triangles})
    result = {}
    for left_owner, right_owner in pairs:
        left_triangles = owner_triangles[left_owner]
        right_triangles = owner_triangles[right_owner]
        intersecting_pairs = 0
        crossing_points = 0
        total_cut_length = 0.0
        coplanar_candidates = 0
        positive_area_coplanar_pairs = 0
        total_coplanar_overlap_area = 0.0
        # ``set`` makes the one-count-per-owner-local-triangle-pair contract
        # explicit even if a future BVH implementation repeats a candidate.
        candidates = sorted(set(trees[left_owner].overlap(trees[right_owner])))
        for left_index, right_index in candidates:
            points = strict_triangle_intersection_points(
                left_triangles[left_index], right_triangles[right_index])
            if len(points) < 2:
                overlap_area = coplanar_triangle_overlap_area(
                    left_triangles[left_index], right_triangles[right_index])
                if overlap_area is not None:
                    coplanar_candidates += 1
                    if overlap_area > 0.0:
                        positive_area_coplanar_pairs += 1
                        total_coplanar_overlap_area += overlap_area
                continue
            intersecting_pairs += 1
            crossing_points += len(points)
            total_cut_length += max(
                (points[first] - points[second]).length
                for first in range(len(points))
                for second in range(first + 1, len(points))
            )

        containment_supported = closed[left_owner] and closed[right_owner]
        left_inside_right = (
            directional_containment_metrics(
                left_triangles, right_triangles, trees[right_owner])
            if containment_supported else None)
        right_inside_left = (
            directional_containment_metrics(
                right_triangles, left_triangles, trees[left_owner])
            if containment_supported else None)
        containment_directions = tuple(
            metrics for metrics in (left_inside_right, right_inside_left)
            if metrics is not None)
        result[(left_owner, right_owner)] = {
            "bvh_candidate_triangle_pairs": len(candidates),
            "bvh_candidates_without_strict_crossing": (
                len(candidates) - intersecting_pairs),
            "intersecting_triangle_pairs": intersecting_pairs,
            "proper_crossing_points": crossing_points,
            "total_cut_length": total_cut_length,
            "coplanar_bvh_candidate_triangle_pairs": coplanar_candidates,
            "positive_area_coplanar_overlap_triangle_pairs": (
                positive_area_coplanar_pairs),
            "total_coplanar_overlap_area": total_coplanar_overlap_area,
            "left_owner_closed_surface": closed[left_owner],
            "right_owner_closed_surface": closed[right_owner],
            "containment_supported_for_pair": containment_supported,
            "left_inside_right": left_inside_right,
            "right_inside_left": right_inside_left,
            "contained_triangle_centroids": sum(
                metrics["contained_triangle_centroids"]
                for metrics in containment_directions),
            "ambiguous_containment_triangle_centroids": sum(
                metrics["ambiguous_triangle_centroids"]
                for metrics in containment_directions),
            "total_containment_depth": sum(
                metrics["total_containment_depth"]
                for metrics in containment_directions),
            "maximum_containment_depth": max(
                (metrics["maximum_containment_depth"]
                 for metrics in containment_directions), default=0.0),
        }
    return result


def collision_algorithm_self_check() -> dict[str, object]:
    """Exercise the four geometric distinctions on deterministic primitives."""
    crossing_left = (
        Vector((-2.0, -2.0, 0.0)), Vector((2.0, -2.0, 0.0)),
        Vector((0.0, 2.0, 0.0)),
    )
    crossing_right = (
        Vector((0.0, -1.0, -1.0)), Vector((0.0, 1.0, -1.0)),
        Vector((0.0, 0.0, 1.0)),
    )
    crossing_points = strict_triangle_intersection_points(
        crossing_left, crossing_right)

    coplanar_inner = (
        Vector((-0.5, -0.5, 0.0)), Vector((0.5, -0.5, 0.0)),
        Vector((0.0, 0.5, 0.0)),
    )
    coplanar_area = coplanar_triangle_overlap_area(
        crossing_left, coplanar_inner)
    edge_touch_left = (
        Vector((0.0, 0.0, 0.0)), Vector((2.0, 0.0, 0.0)),
        Vector((0.0, 2.0, 0.0)),
    )
    edge_touch_right = (
        Vector((0.0, 0.0, 0.0)), Vector((2.0, 0.0, 0.0)),
        Vector((1.0, -1.0, 0.0)),
    )
    edge_touch_area = coplanar_triangle_overlap_area(
        edge_touch_left, edge_touch_right)

    def tetrahedron(vertices: tuple[Vector, Vector, Vector, Vector]):
        first, second, third, fourth = vertices
        return [
            (first, third, second),
            (first, second, fourth),
            (first, fourth, third),
            (second, third, fourth),
        ]

    outer = tetrahedron((
        Vector((0.0, 0.0, 0.0)), Vector((4.0, 0.0, 0.0)),
        Vector((0.0, 4.0, 0.0)), Vector((0.0, 0.0, 4.0)),
    ))
    inner = tetrahedron((
        Vector((0.5, 0.5, 0.5)), Vector((1.0, 0.5, 0.5)),
        Vector((0.5, 1.0, 0.5)), Vector((0.5, 0.5, 1.0)),
    ))
    nested = strict_owner_pair_metrics({1: outer, 2: inner}, ((1, 2),))[(1, 2)]
    checks = {
        "proper_crossing_detected": len(crossing_points) >= 2,
        "positive_area_coplanar_overlap_detected": (
            coplanar_area is not None and coplanar_area > 0.0),
        "edge_only_coplanar_touch_rejected": edge_touch_area == 0.0,
        "nested_closed_tetrahedron_containment_detected": (
            nested["right_inside_left"] is not None and
            nested["right_inside_left"]["contained_triangle_centroids"] == 4),
    }
    if not all(checks.values()):
        raise RuntimeError(f"collision algorithm self-check failed: {checks}")
    return {
        "version": COLLISION_AUDIT_ALGORITHM_VERSION,
        "pass": True,
        "checks": checks,
        "observed": {
            "proper_crossing_points": len(crossing_points),
            "coplanar_overlap_area": coplanar_area,
            "edge_touch_overlap_area": edge_touch_area,
            "nested_contained_triangle_centroids": (
                nested["right_inside_left"]["contained_triangle_centroids"]),
        },
    }


def bind_relative_collision_report(
        images: list[dict[str, object]],
        pairs: tuple[tuple[int, int], ...],
) -> dict[str, object]:
    """Attach raw pair metrics and bind deltas, returning the aggregate gate."""
    bind_images = [image for image in images if image["pose"] == "bind"]
    if len(bind_images) != 1:
        raise RuntimeError(
            f"collision audit requires exactly one bind pose, found {len(bind_images)}")
    baseline = bind_images[0].pop("_collision_pair_metrics")
    bind_images[0]["_collision_pair_metrics"] = baseline

    strict_regressed_poses = []
    coplanar_overlap_poses = []
    containment_regressed_poses = []
    for image in images:
        current = image.pop("_collision_pair_metrics")
        pair_reports = []
        regression_pairs = []
        coplanar_overlap_pairs = []
        containment_regression_pairs = []
        for pair in pairs:
            raw = current[pair]
            bind = baseline[pair]
            count_delta = (
                raw["intersecting_triangle_pairs"] -
                bind["intersecting_triangle_pairs"]
            )
            cut_delta = raw["total_cut_length"] - bind["total_cut_length"]
            count_pass = count_delta <= 0
            cut_length_pass = (
                cut_delta <= COLLISION_CUT_LENGTH_BASELINE_TOLERANCE)
            strict_pair_pass = count_pass and cut_length_pass
            coplanar_pair_pass = (
                raw["positive_area_coplanar_overlap_triangle_pairs"] == 0)
            containment_count_delta = (
                raw["contained_triangle_centroids"] -
                bind["contained_triangle_centroids"])
            containment_depth_delta = (
                raw["total_containment_depth"] -
                bind["total_containment_depth"])
            containment_ambiguity_delta = (
                raw["ambiguous_containment_triangle_centroids"] -
                bind["ambiguous_containment_triangle_centroids"])
            containment_count_pass = containment_count_delta <= 0
            containment_depth_pass = (
                containment_depth_delta <=
                CONTAINMENT_DEPTH_BASELINE_TOLERANCE)
            containment_ambiguity_pass = containment_ambiguity_delta <= 0
            containment_pair_pass = (
                containment_count_pass and containment_depth_pass and
                containment_ambiguity_pass)
            pair_pass = (strict_pair_pass and coplanar_pair_pass and
                         containment_pair_pass)
            item = {
                "owners": list(pair),
                **raw,
                "bind_intersecting_triangle_pairs": (
                    bind["intersecting_triangle_pairs"]),
                "bind_total_cut_length": bind["total_cut_length"],
                "bind_positive_area_coplanar_overlap_triangle_pairs": (
                    bind["positive_area_coplanar_overlap_triangle_pairs"]),
                "bind_total_coplanar_overlap_area": (
                    bind["total_coplanar_overlap_area"]),
                "bind_contained_triangle_centroids": (
                    bind["contained_triangle_centroids"]),
                "bind_total_containment_depth": (
                    bind["total_containment_depth"]),
                "bind_ambiguous_containment_triangle_centroids": (
                    bind["ambiguous_containment_triangle_centroids"]),
                "intersecting_triangle_pairs_delta_from_bind": count_delta,
                "total_cut_length_delta_from_bind": cut_delta,
                "contained_triangle_centroids_delta_from_bind": (
                    containment_count_delta),
                "total_containment_depth_delta_from_bind": (
                    containment_depth_delta),
                "ambiguous_containment_triangle_centroids_delta_from_bind": (
                    containment_ambiguity_delta),
                "count_within_bind_baseline": count_pass,
                "cut_length_within_bind_baseline": cut_length_pass,
                "containment_count_within_bind_baseline": (
                    containment_count_pass),
                "containment_depth_within_bind_baseline": (
                    containment_depth_pass),
                "containment_ambiguity_within_bind_baseline": (
                    containment_ambiguity_pass),
                "strict_crossing_pass": strict_pair_pass,
                "coplanar_overlap_pass": coplanar_pair_pass,
                "containment_pass": containment_pair_pass,
                "pass": pair_pass,
            }
            pair_reports.append(item)
            if not strict_pair_pass:
                regression_pairs.append({
                    "owners": list(pair),
                    "count_regression": not count_pass,
                    "cut_length_regression": not cut_length_pass,
                })
            if not coplanar_pair_pass:
                coplanar_overlap_pairs.append({
                    "owners": list(pair),
                    "positive_area_coplanar_overlap_triangle_pairs": (
                        raw["positive_area_coplanar_overlap_triangle_pairs"]),
                    "total_coplanar_overlap_area": (
                        raw["total_coplanar_overlap_area"]),
                })
            if not containment_pair_pass:
                containment_regression_pairs.append({
                    "owners": list(pair),
                    "count_regression": not containment_count_pass,
                    "depth_regression": not containment_depth_pass,
                })
        strict_pose_pass = not regression_pairs
        coplanar_pose_pass = not coplanar_overlap_pairs
        containment_pose_pass = not containment_regression_pairs
        pose_pass = (strict_pose_pass and coplanar_pose_pass and
                     containment_pose_pass)
        image["strict_collision_pass"] = strict_pose_pass
        image["coplanar_overlap_pass"] = coplanar_pose_pass
        image["containment_pass"] = containment_pose_pass
        image["collision_pass"] = pose_pass
        image["collision_status"] = (
            "pass_strict_coplanar_containment_nonadjacent" if pose_pass
            else "fail_strict_coplanar_or_containment_nonadjacent")
        image["collision_regression_pairs"] = regression_pairs
        image["coplanar_overlap_pairs"] = coplanar_overlap_pairs
        image["containment_regression_pairs"] = containment_regression_pairs
        image["nonadjacent_owner_pair_metrics"] = pair_reports
        if not strict_pose_pass:
            strict_regressed_poses.append(image["pose"])
        if not coplanar_pose_pass:
            coplanar_overlap_poses.append(image["pose"])
        if not containment_pose_pass:
            containment_regressed_poses.append(image["pose"])

    regressed_poses = sorted(set(
        strict_regressed_poses + coplanar_overlap_poses +
        containment_regressed_poses))

    return {
        "pass": not regressed_poses,
        "status": (
            "pass_strict_coplanar_containment_nonadjacent" if not regressed_poses
            else "fail_strict_coplanar_or_containment_nonadjacent"),
        "strict_crossing_pass": not strict_regressed_poses,
        "coplanar_overlap_pass": not coplanar_overlap_poses,
        "containment_pass": not containment_regressed_poses,
        "baseline_pose": "bind",
        "regressed_poses": regressed_poses,
        "strict_regressed_poses": strict_regressed_poses,
        "positive_area_coplanar_overlap_poses": coplanar_overlap_poses,
        "containment_regressed_poses": containment_regressed_poses,
    }


def strict_surface_regressions(
        current: dict[tuple[int, int], dict[str, object]],
        baseline: dict[tuple[int, int], dict[str, object]],
        pairs: tuple[tuple[int, int], ...],
) -> list[dict[str, object]]:
    """Return strict/coplanar failures without claiming open-shell containment."""
    failures = []
    for pair in pairs:
        raw = current[pair]
        bind = baseline[pair]
        count_regression = (
            raw["intersecting_triangle_pairs"] >
            bind["intersecting_triangle_pairs"])
        cut_length_regression = (
            raw["total_cut_length"] > bind["total_cut_length"] +
            COLLISION_CUT_LENGTH_BASELINE_TOLERANCE)
        coplanar_overlap = (
            raw["positive_area_coplanar_overlap_triangle_pairs"] > 0)
        if count_regression or cut_length_regression or coplanar_overlap:
            failures.append({
                "owners": list(pair),
                "intersecting_triangle_pairs": (
                    raw["intersecting_triangle_pairs"]),
                "bind_intersecting_triangle_pairs": (
                    bind["intersecting_triangle_pairs"]),
                "total_cut_length": raw["total_cut_length"],
                "bind_total_cut_length": bind["total_cut_length"],
                "positive_area_coplanar_overlap_triangle_pairs": (
                    raw["positive_area_coplanar_overlap_triangle_pairs"]),
                "total_coplanar_overlap_area": (
                    raw["total_coplanar_overlap_area"]),
                "count_regression": count_regression,
                "cut_length_regression": cut_length_regression,
                "positive_area_coplanar_overlap": coplanar_overlap,
            })
    return failures


def packed_interpolated_rotations(
        rotations_degrees: dict[str, list[float]], step: int, steps: int,
) -> tuple[dict[str, list[float]], dict[str, list[int]]]:
    target = {
        str(joint): [pack_rotation(math.radians(float(value))) for value in values]
        for joint, values in rotations_degrees.items()
    }
    packed = {
        joint: [round(value * step / steps) for value in values]
        for joint, values in target.items()
    } if steps else target
    rotations = {
        joint: [math.degrees(unpack_rotation(value)) for value in values]
        for joint, values in packed.items()
    }
    return rotations, packed


def rigid_owner_triangles_for_pose(
        bind_triangles: dict[int, list[tuple[Vector, Vector, Vector]]],
        bind_world: list[Matrix], rotations_degrees: dict[str, list[float]],
        animated_joints: tuple[int, ...], rig_world: Matrix,
        moving_owners: set[int] | None = None,
) -> dict[int, list[tuple[Vector, Vector, Vector]]]:
    """Rigidly transform full-weight bind triangles by their owner bone."""
    pose_world = contract_world(rotations_degrees, animated_joints)
    inverse_rig_world = rig_world.inverted_safe()
    moving_owners = set(bind_triangles) if moving_owners is None else moving_owners
    transforms = {
        owner: (rig_world @ pose_world[owner] @
                bind_world[owner].inverted_safe() @ inverse_rig_world)
        for owner in bind_triangles if owner in moving_owners
    }
    return {
        owner: ([tuple(transforms[owner] @ point for point in triangle)
                 for triangle in triangles]
                if owner in moving_owners else triangles)
        for owner, triangles in bind_triangles.items()
    }


def descendant_geometry_owners(
        animated_joints: set[int], owners: set[int],
) -> set[int]:
    result = set()
    for owner in owners:
        ancestor = owner
        while ancestor is not None:
            if ancestor in animated_joints:
                result.add(owner)
                break
            ancestor = PARENTS[ancestor]
    return result


def open_owner_sweep_report(
        pose_specs: list[dict[str, object]],
        bind_triangles: dict[int, list[tuple[Vector, Vector, Vector]]],
        bind_world: list[Matrix], animated_joints: tuple[int, ...],
        rig_world: Matrix, open_pairs: tuple[tuple[int, int], ...],
) -> dict[str, object]:
    """Densely gate open-owner surfaces from bind to each requested endpoint."""
    if not open_pairs:
        return {
            "pass": True,
            "status": "pass_no_open_owner_pairs",
            "regressed_poses": [],
            "audited_open_owner_pairs": [],
            "rotation_grid": "not applicable",
            "method": "not applicable; all audited owner pairs are closed",
            "poses": [{
                "pose": pose["name"], "pass": True,
                "samples_including_endpoints": 0,
                "failing_samples": 0, "first_failures": [],
            } for pose in pose_specs],
        }
    all_open_owners = {owner for pair in open_pairs for owner in pair}
    bind_subset = {owner: bind_triangles[owner] for owner in all_open_owners}
    baseline = strict_owner_pair_metrics(
        bind_subset, open_pairs, measure_containment=False)
    pose_reports = []
    regressed_poses = []
    for pose in pose_specs:
        animated = {
            int(joint) for joint, values in pose["rotations_degrees"].items()
            if any(pack_rotation(math.radians(float(value))) for value in values)
        }
        moving_owners = descendant_geometry_owners(
            animated, set(bind_triangles))
        pose_pairs = tuple(
            pair for pair in open_pairs if moving_owners.intersection(pair))
        target_packed = [
            abs(pack_rotation(math.radians(float(value))))
            for values in pose["rotations_degrees"].values()
            for value in values
        ]
        steps = max(target_packed, default=0)
        if not pose_pairs:
            pose_reports.append({
                "pose": pose["name"], "pass": True,
                "samples_including_endpoints": steps + 1,
                "failing_samples": 0, "first_failures": [],
                "audited_open_owner_pairs": [],
            })
            continue
        wanted = {owner for pair in pose_pairs for owner in pair}
        pose_bind_triangles = {
            owner: bind_triangles[owner] for owner in wanted}
        static_trees = {
            owner: owner_triangle_bvh(pose_bind_triangles[owner])
            for owner in wanted if owner not in moving_owners
        }
        failing_samples = 0
        first_failures = []
        for step in range(steps + 1):
            rotations, packed = packed_interpolated_rotations(
                pose["rotations_degrees"], step, steps)
            triangles = rigid_owner_triangles_for_pose(
                pose_bind_triangles, bind_world, rotations, animated_joints,
                rig_world, moving_owners)
            current = strict_owner_pair_metrics(
                triangles, pose_pairs, prebuilt_trees=static_trees,
                measure_containment=False)
            failures = strict_surface_regressions(
                current, baseline, pose_pairs)
            if failures:
                failing_samples += 1
                if len(first_failures) < 12:
                    first_failures.append({
                        "sample": step,
                        "fraction": step / steps if steps else 0.0,
                        "packed_rotations": packed,
                        "failures": failures,
                    })
        pose_pass = failing_samples == 0
        pose_reports.append({
            "pose": pose["name"],
            "pass": pose_pass,
            "samples_including_endpoints": steps + 1,
            "failing_samples": failing_samples,
            "first_failures": first_failures,
            "audited_open_owner_pairs": [list(pair) for pair in pose_pairs],
        })
        if not pose_pass:
            regressed_poses.append(pose["name"])
    return {
        "pass": not regressed_poses,
        "status": (
            "pass_dense_bind_to_pose_open_owner_surface_sweep"
            if not regressed_poses
            else "fail_dense_bind_to_pose_open_owner_surface_sweep"),
        "regressed_poses": regressed_poses,
        "audited_open_owner_pairs": [list(pair) for pair in open_pairs],
        "rotation_grid": (
            "integer DDA with maximum per-channel increment one packed unit "
            "(1/512 rad)"),
        "method": (
            "full-weight evaluated bind triangles rigidly transformed by owner; "
            "each sample uses bind-relative strict crossing plus absolute-zero "
            "positive-area coplanar overlap"),
        "poses": pose_reports,
    }


def material(name: str, color: tuple[float, float, float, float]):
    result = bpy.data.materials.new(name)
    result.diffuse_color = color
    return result


def color_by_owner(model, polygon_owner: dict[int, int]) -> dict[int, int]:
    owners = sorted(set(polygon_owner.values()))
    model.data.materials.clear()
    slots = {}
    for owner in owners:
        slots[owner] = len(model.data.materials)
        model.data.materials.append(material(
            f"qualification_owner_{owner:02d}", COLORS.get(owner, DEFAULT_COLOR)))
    for polygon in model.data.polygons:
        polygon.material_index = slots[polygon_owner[polygon.index]]
    return {owner: sum(value == owner for value in polygon_owner.values())
            for owner in owners}


def look_at(obj, target: Vector) -> None:
    obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()


def setup_scene(scene):
    # Workbench is intentional: it renders ownership colors without invoking
    # driver-sensitive Eevee shader compilation in headless validation jobs.
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = False
    scene.render.use_freestyle = False
    # Workbench's anti-aliasing changes its sub-pixel sampling between Blender
    # processes.  Disable it so evidence PNG hashes remain reproducible across
    # clean runs; the unfiltered edges are preferable to nondeterministic proof.
    scene.display.render_aa = "OFF"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.color_type = "MATERIAL"
    shading.show_shadows = True
    shading.show_cavity = True
    shading.cavity_type = "WORLD"
    shading.background_type = "VIEWPORT"
    shading.background_color = (0.008, 0.012, 0.025)

    camera_data = bpy.data.cameras.new("QualificationCamera")
    camera_data.type = "ORTHO"
    camera = bpy.data.objects.new("QualificationCamera", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera

    return camera


def canonicalize_png_metadata(path: Path) -> None:
    """Remove Blender's wall-clock Date/RenderTime PNG text chunks."""
    data = path.read_bytes()
    signature = b"\x89PNG\r\n\x1a\n"
    if not data.startswith(signature):
        raise RuntimeError(f"render is not a PNG: {path}")
    result = bytearray(signature)
    offset = len(signature)
    found_iend = False
    while offset < len(data):
        if offset + 12 > len(data):
            raise RuntimeError(f"truncated PNG chunk header: {path}")
        length = struct.unpack(">I", data[offset:offset + 4])[0]
        end = offset + 12 + length
        if end > len(data):
            raise RuntimeError(f"truncated PNG chunk body: {path}")
        chunk_type = data[offset + 4:offset + 8]
        if chunk_type in PNG_STABLE_CHUNKS:
            result.extend(data[offset:end])
        if chunk_type == b"IEND":
            found_iend = True
            if end != len(data):
                raise RuntimeError(f"unexpected data after PNG IEND: {path}")
        offset = end
    if not found_iend:
        raise RuntimeError(f"PNG has no IEND chunk: {path}")
    path.write_bytes(result)


def evaluated_points(model, vertex_owner: dict[int, int], wanted: tuple[int, ...]) -> list[Vector]:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = model.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        return [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices
                if vertex_owner[vertex.index] in wanted]
    finally:
        evaluated.to_mesh_clear()


def interface_center_vertices(model, vertex_owner: dict[int, int], stage: str):
    """Locate each quantized cap fan center independently on both owners."""
    result = []
    for parent_owner, child_owner, pivot_joint in STAGE_INTERFACES[stage]:
        pivot = Vector(PIVOT_RUNTIME_WORLD[pivot_joint])
        sides = {}
        for owner in (parent_owner, child_owner):
            candidates = [vertex for vertex in model.data.vertices
                          if vertex_owner[vertex.index] == owner]
            minimum = min((vertex.co - pivot).length for vertex in candidates)
            selected = tuple(vertex.index for vertex in candidates
                             if (vertex.co - pivot).length <= minimum + 1e-4)
            if not selected or minimum > 2.0:
                raise RuntimeError(
                    f"cannot identify {parent_owner}/{child_owner} cap center for owner {owner}: "
                    f"nearest vertex is {minimum:.6f} units from pivot")
            sides[owner] = {"indices": selected, "bind_pivot_error": minimum}
        result.append({
            "owners": (parent_owner, child_owner),
            "pivot_joint": pivot_joint,
            "sides": sides,
        })
    return result


def evaluated_vertex_positions(model) -> dict[int, Vector]:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = model.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        return {vertex.index: evaluated.matrix_world @ vertex.co for vertex in mesh.vertices}
    finally:
        evaluated.to_mesh_clear()


def interface_separations(model, interfaces) -> list[dict[str, object]]:
    positions = evaluated_vertex_positions(model)
    result = []
    for interface in interfaces:
        centers = []
        for owner in interface["owners"]:
            indices = interface["sides"][owner]["indices"]
            centers.append(sum((positions[index] for index in indices), Vector()) / len(indices))
        result.append({
            "owners": list(interface["owners"]),
            "pivot_joint": interface["pivot_joint"],
            "separation": (centers[0] - centers[1]).length,
            "side_centers": [list(center) for center in centers],
            "bind_pivot_vertex_errors": [
                interface["sides"][owner]["bind_pivot_error"]
                for owner in interface["owners"]
            ],
        })
    return result


def frame_camera(camera, points: list[Vector], stage: str) -> dict[str, object]:
    if not points:
        raise RuntimeError(f"no evaluated geometry for {stage}")
    minimum = Vector(tuple(min(point[axis] for point in points) for axis in range(3)))
    maximum = Vector(tuple(max(point[axis] for point in points) for axis in range(3)))
    center = (minimum + maximum) * 0.5
    if stage in ("right_arm", "left_arm"):
        direction = Vector((0.0, 0.0, 1.0))
    elif stage == "right_leg":
        # Right-leg motion is around X, so a near-side view exposes the Y/Z
        # bend plane while retaining enough perspective to see both caps.
        direction = Vector((-1.0, 0.0, 0.28)).normalized()
    elif stage == "left_leg":
        direction = Vector((1.0, 0.0, 0.28)).normalized()
    else:
        # A frontal view keeps both sides visible.  A three-quarter view hides
        # the far arm and leg behind the torso, defeating bilateral review.
        direction = Vector((0.0, 0.0, 1.0))
    camera.location = center + direction * 1000.0
    look_at(camera, center)
    rotation = camera.rotation_euler.to_matrix()
    right = rotation @ Vector((1.0, 0.0, 0.0))
    up = rotation @ Vector((0.0, 1.0, 0.0))
    widths = [point.dot(right) for point in points]
    heights = [point.dot(up) for point in points]
    camera.data.ortho_scale = max(
        max(heights) - min(heights), max(widths) - min(widths), 120.0
    ) * 1.55
    bpy.context.view_layer.update()
    return {
        "bounds_min": list(minimum),
        "bounds_max": list(maximum),
        "camera_target": list(center),
        "orthographic_scale": camera.data.ortho_scale,
    }


def main() -> None:
    args = parse_args()
    algorithm_self_check = collision_algorithm_self_check()
    if args.pose_set == "safe_arm_sweep" and args.stage != "right_arm":
        raise RuntimeError("safe_arm_sweep is a right-arm-only candidate preview")
    if (args.pose_set == "collision_safe_full_candidates" and
            args.stage != "full_model"):
        raise RuntimeError(
            "collision_safe_full_candidates is a full-model-only preview")
    blend = args.blend.resolve()
    if not blend.is_file():
        raise RuntimeError(f"canonical Blender scene does not exist: {blend}")
    contract_file_sha256 = hashlib.sha256(CONTRACT_PATH.read_bytes()).hexdigest()
    contract_semantic_sha256 = canonical_sha256(CONTRACT)
    contract_definition_hash = contract_definition_sha256(CONTRACT)
    source_blend_sha256 = hashlib.sha256(blend.read_bytes()).hexdigest()
    qualification_tool_sha256 = QUALIFICATION_TOOL_SHA256
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    rig = bpy.data.objects.get(RIG_NAME)
    model = bpy.data.objects.get("GengarArticulated")
    if rig is None or model is None:
        raise RuntimeError(f"missing {RIG_NAME} or GengarArticulated in {blend}")
    if len(rig.pose.bones) != JOINT_COUNT:
        raise RuntimeError(f"runtime rig has {len(rig.pose.bones)} bones, expected {JOINT_COUNT}")
    pose_bones = indexed_bones(rig.pose.bones)
    rest_bind_max_error = validate_rest_bind(rig)
    animation_tracks = stage_animation_tracks(args.stage)
    mirror_contract = validate_mirror_contract()

    if args.pose_set == "safe_arm_sweep":
        default_directory = "right_arm_candidate_safe_sweep"
    elif args.pose_set == "collision_safe_full_candidates":
        default_directory = "full_model_collision_safe_candidates"
    else:
        default_directory = args.stage
    output_dir = (args.output_dir or
                  ROOT / "artifacts/gengar-model-v1/qualification" /
                  default_directory).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    vertex_owner, polygon_owner = geometry_owners(model)
    visible_owners = tuple(sorted(set(polygon_owner.values())))
    excluded_collision_interfaces = intended_owner_interfaces(visible_owners)
    collision_pairs = audited_owner_pairs(
        visible_owners, excluded_collision_interfaces)
    interfaces = interface_center_vertices(model, vertex_owner, args.stage)
    owner_triangles = color_by_owner(model, polygon_owner)
    mirror_geometry = mirror_geometry_report(model, vertex_owner, owner_triangles)
    camera = setup_scene(bpy.context.scene)
    pose_specs = selected_pose_specs(args.stage, args.pose_set)
    if args.pose_set != "safe_arm_sweep":
        validate_pose_ranges(pose_specs)
        pose_range_validation_pass = True
    else:
        pose_range_validation_pass = None
    images = []
    bind_owner_triangles = None
    bind_expected_world = None
    for index, pose in enumerate(pose_specs):
        expected_world = apply_pose(
            rig, pose_bones, pose["rotations_degrees"], animation_tracks)
        pose_matrices = pose_matrix_metrics(
            rig, pose_bones, expected_world, args.stage)
        evaluated_triangles = evaluated_owner_triangles(
            model, polygon_owner, visible_owners)
        collision_metrics = strict_owner_pair_metrics(
            evaluated_triangles, collision_pairs)
        if pose["name"] == "bind":
            bind_owner_triangles = evaluated_triangles
            bind_expected_world = expected_world
        points = evaluated_points(model, vertex_owner, STAGE_VIEW_JOINTS[args.stage])
        seams = interface_separations(model, interfaces)
        framing = frame_camera(camera, points, args.stage)
        destination = output_dir / f"{index:02d}_{pose['name']}.png"
        bpy.context.scene.render.filepath = str(destination)
        bpy.ops.render.render(write_still=True)
        canonicalize_png_metadata(destination)
        data = destination.read_bytes()
        images.append({
            "pose": pose["name"],
            "rotations_degrees": pose["rotations_degrees"],
            "path": str(destination),
            "sha256": hashlib.sha256(data).hexdigest(),
            "interface_separations": seams,
            "_collision_pair_metrics": collision_metrics,
            **pose_matrices,
            **framing,
        })

    collision_summary = bind_relative_collision_report(images, collision_pairs)
    bind_pair_reports = next(
        image["nonadjacent_owner_pair_metrics"]
        for image in images if image["pose"] == "bind")
    owner_closed_surfaces = {}
    for pair_report in bind_pair_reports:
        left_owner, right_owner = pair_report["owners"]
        owner_closed_surfaces[str(left_owner)] = (
            pair_report["left_owner_closed_surface"])
        owner_closed_surfaces[str(right_owner)] = (
            pair_report["right_owner_closed_surface"])
    containment_unsupported_pairs = [
        pair_report["owners"] for pair_report in bind_pair_reports
        if not pair_report["containment_supported_for_pair"]
    ]
    if bind_owner_triangles is None or bind_expected_world is None:
        raise RuntimeError("pose set does not provide bind geometry for swept audit")
    open_pairs = tuple(tuple(pair) for pair in containment_unsupported_pairs)
    open_sweep = open_owner_sweep_report(
        pose_specs, bind_owner_triangles, bind_expected_world,
        animation_tracks, rig.matrix_world.copy(), open_pairs)
    sweep_by_pose = {item["pose"]: item for item in open_sweep["poses"]}
    for image in images:
        image["open_owner_surface_sweep"] = sweep_by_pose[image["pose"]]
    for image in images:
        image["pose_matrix_pass"] = (
            image["pose_matrix_max_error"] <= POSE_MATRIX_TOLERANCE)
    maximum_interface_separation = max(
        seam["separation"] for item in images
        for seam in item["interface_separations"]
    )
    cap_center_tolerance = 2.0
    rest_bind_pass = rest_bind_max_error <= REST_BIND_MATRIX_TOLERANCE
    pose_matrix_pass = all(image["pose_matrix_pass"] for image in images)
    cap_center_attachment_pass = (
        maximum_interface_separation <= cap_center_tolerance)
    mirror_validation_pass = bool(
        mirror_contract["range_and_channel_symmetry_pass"])
    gate_checks = {
        "algorithm_self_check": algorithm_self_check["pass"],
        "rest_bind_matrix": rest_bind_pass,
        "pose_matrices": pose_matrix_pass,
        "cap_center_attachment": cap_center_attachment_pass,
        "mirror_range_and_channel_validation": mirror_validation_pass,
        "pose_range_validation": pose_range_validation_pass,
        "strict_crossing": collision_summary["strict_crossing_pass"],
        "positive_area_coplanar_overlap": (
            collision_summary["coplanar_overlap_pass"]),
        "closed_part_containment": collision_summary["containment_pass"],
        "open_owner_surface_sweep": open_sweep["pass"],
    }
    qualification_pass = all(
        passed for passed in gate_checks.values() if passed is not None)
    compact_pose_verdicts = []
    for image in images:
        packed_rotations = {
            joint: [pack_rotation(math.radians(float(value))) for value in values]
            for joint, values in image["rotations_degrees"].items()
        }
        compact_pose_verdicts.append({
            "pose": image["pose"],
            "authored_rotations_degrees": image["rotations_degrees"],
            "packed_rotations": packed_rotations,
            "actual_quantized_rotations_degrees": {
                joint: [math.degrees(unpack_rotation(value)) for value in values]
                for joint, values in packed_rotations.items()
            },
            "pass": all((
                image["pose_matrix_pass"],
                max(seam["separation"] for seam in image["interface_separations"])
                    <= cap_center_tolerance,
                image["collision_pass"],
                image["open_owner_surface_sweep"]["pass"],
            )),
            "pose_matrix_pass": image["pose_matrix_pass"],
            "cap_center_attachment_pass": (
                max(seam["separation"] for seam in image["interface_separations"])
                <= cap_center_tolerance),
            "strict_crossing_pass": image["strict_collision_pass"],
            "positive_area_coplanar_overlap_pass": (
                image["coplanar_overlap_pass"]),
            "closed_part_containment_pass": image["containment_pass"],
            "open_owner_surface_sweep_pass": (
                image["open_owner_surface_sweep"]["pass"]),
            "strict_regression_owner_pairs": [
                item["owners"] for item in image["collision_regression_pairs"]
            ],
            "coplanar_overlap_owner_pairs": [
                item["owners"] for item in image["coplanar_overlap_pairs"]
            ],
            "containment_regression_owner_pairs": [
                item["owners"] for item in image["containment_regression_pairs"]
            ],
        })
    if hashlib.sha256(CONTRACT_PATH.read_bytes()).hexdigest() != contract_file_sha256:
        raise RuntimeError("Model ABI contract changed during qualification render")
    if hashlib.sha256(blend.read_bytes()).hexdigest() != source_blend_sha256:
        raise RuntimeError("Blender scene changed during qualification render")
    if (hashlib.sha256(QUALIFICATION_TOOL_PATH.read_bytes()).hexdigest() !=
            qualification_tool_sha256):
        raise RuntimeError("qualification renderer changed during its own run")
    compact_summary = {
        "stage": args.stage,
        "pose_set": args.pose_set,
        "contract_file_sha256": contract_file_sha256,
        "contract_semantic_sha256": contract_semantic_sha256,
        "contract_definition_sha256": contract_definition_hash,
        "source_blend_sha256": source_blend_sha256,
        "qualification_tool_sha256": qualification_tool_sha256,
        "tested_supported_rotation_ranges_degrees": {
            str(joint): {
                axis: list(bounds)
                for axis, bounds in SUPPORTED_ROTATION_RANGES[joint].items()
            }
            for joint in STAGE_JOINTS[args.stage]
        },
        "aggregate_pass": qualification_pass,
        "aggregate_gate_checks": gate_checks,
        "poses": compact_pose_verdicts,
    }
    report = {
        "stage": args.stage,
        "pose_set": args.pose_set,
        "evidence_scope": "deterministic Blender mechanical preview; runtime still required",
        "contract_ranges_qualified": False,
        "source_blend": str(blend),
        "source_blend_sha256": source_blend_sha256,
        "contract_file_sha256": contract_file_sha256,
        "contract_semantic_sha256": contract_semantic_sha256,
        "contract_definition_sha256": contract_definition_hash,
        "qualification_tool_sha256": qualification_tool_sha256,
        "png_metadata_policy": "stable image/color chunks only; Blender clock metadata removed",
        "rest_bind_max_matrix_element_error": rest_bind_max_error,
        "rest_bind_matrix_tolerance": REST_BIND_MATRIX_TOLERANCE,
        "rest_bind_matrix_pass": rest_bind_pass,
        "pose_matrix_tolerance": POSE_MATRIX_TOLERANCE,
        "pose_matrix_pass": pose_matrix_pass,
        "target_joints": list(STAGE_JOINTS[args.stage]),
        "figatree_rotation_tracks": list(animation_tracks),
        "cap_center_separation_tolerance": cap_center_tolerance,
        "max_cap_center_separation": maximum_interface_separation,
        "cap_center_attachment_pass": cap_center_attachment_pass,
        "qualification_pass": qualification_pass,
        "qualification_status": (
            "pass_mechanical_contract_gate" if qualification_pass
            else "fail_mechanical_contract_gate"),
        "qualification_gate_checks": gate_checks,
        "contract_pose_set_nonzero_exit_on_gate_failure": True,
        "compact_summary": compact_summary,
        "collision_pass": collision_summary["pass"],
        "collision_status": collision_summary["status"],
        "collision_audit": {
            **collision_summary,
            "visible_geometry_owners": list(visible_owners),
            "excluded_intended_interface_pairs": [
                list(pair) for pair in excluded_collision_interfaces
            ],
            "audited_nonadjacent_owner_pairs": [
                list(pair) for pair in collision_pairs
            ],
            "strict_intersection_epsilon": STRICT_INTERSECTION_EPSILON,
            "algorithm_self_check": algorithm_self_check,
            "cut_length_bind_comparison_tolerance": (
                COLLISION_CUT_LENGTH_BASELINE_TOLERANCE),
            "coplanar_normal_epsilon": COPLANAR_NORMAL_EPSILON,
            "coplanar_plane_distance_epsilon": (
                COPLANAR_PLANE_DISTANCE_EPSILON),
            "coplanar_positive_area_epsilon": (
                COPLANAR_OVERLAP_AREA_EPSILON),
            "containment_surface_epsilon": CONTAINMENT_SURFACE_EPSILON,
            "containment_depth_bind_comparison_tolerance": (
                CONTAINMENT_DEPTH_BASELINE_TOLERANCE),
            "containment_ray_directions": [
                list(direction) for direction in CONTAINMENT_RAY_DIRECTIONS
            ],
            "owner_closed_surfaces": owner_closed_surfaces,
            "containment_unsupported_open_owner_pairs": (
                containment_unsupported_pairs),
            "open_owner_surface_sweep": open_sweep,
            "policy": (
                "each nonadjacent owner pair must not exceed its bind triangle-pair "
                "count or total cut length; positive-area coplanar overlap must be "
                "zero; closed-pair contained-centroid count, total depth, and "
                "ambiguous parity count must not exceed bind"),
            "method": (
                "evaluated world-space owner BVHs followed by strict interior "
                "segment-triangle crossings in both directions; near-parallel "
                "candidate triangles are projected onto the dominant plane and "
                "convex-clipped for positive overlap area; closed owner pairs use "
                "three-direction majority ray parity on every triangle centroid"),
            "positive_area_coplanar_overlap_is_gated": True,
            "edge_or_vertex_touching_requires_visual_review": True,
            "limitations": (
                "edge/vertex-only zero-area touching remains a visual-review item; "
                "containment is reported unsupported when either owner is not a "
                "closed coordinate-welded 2-manifold"),
        },
        "mirror_contract": mirror_contract,
        "mirror_geometry": mirror_geometry,
        "owner_triangle_counts": {str(key): value for key, value in owner_triangles.items()},
        "full_weight_single_owner_vertices": len(vertex_owner),
        "single_owner_triangles": len(polygon_owner),
        "images": images,
    }
    report_path = output_dir / "report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"rendered {len(images)} {args.stage} poses to {output_dir}")
    print(f"wrote {report_path}")
    if args.pose_set == "contract" and not qualification_pass:
        failed_checks = [name for name, passed in gate_checks.items()
                         if passed is False]
        print(
            "ERROR: contract qualification mechanical gate failed checks "
            f"{failed_checks}; affected collision poses: "
            f"{collision_summary['regressed_poses']}",
            file=sys.stderr,
        )
        raise SystemExit(1)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as error:
        # Blender otherwise reports many Python exceptions with process status
        # zero, which is unsafe for contract qualification automation.
        print(f"ERROR: qualification renderer failed: {error}", file=sys.stderr)
        raise SystemExit(1) from error
