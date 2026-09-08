#!/usr/bin/env python3
"""Headless, independent audit of Gengar's canonical Model ABI v1 scene.

Run this with Blender, not the system Python::

    blender --background --python scripts/validate_gengar_model_v1_blend.py

The validator deliberately does not import the scene generator or its matrix /
vertex conversion helpers.  It rebuilds the expected rest pose and quantized
runtime mesh from the checked-in contract and ``load_partition`` result, then
compares those values with the saved ``gengar_model_v1.blend`` scene.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import traceback
from dataclasses import dataclass, field
from pathlib import Path

import bpy


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.gengar_mesh_partition import load_partition
from scripts.gengar_model_contract import (
    CONTRACT, canonical_sha256, contract_definition_sha256,
)


ABI = "gengar-model-abi-v1"
EXPECTED_JOINTS = 32
EXPECTED_TRIANGLES = CONTRACT["geometry"]["expected_counts"]["runtime_triangles"]
EXPECTED_VERTICES = CONTRACT["geometry"]["expected_counts"]["runtime_vertices"]
MATRIX_TOLERANCE = 2.5e-4
POSITION_TOLERANCE = 2.5e-4
# Blender stores custom loop normals as an INT16_2D direction relative to the
# face basis. Its round trip can move a component by about 4.2e-4 even when the
# requested N64-quantized direction is correct.
NORMAL_TOLERANCE = 5.0e-4
UV_TOLERANCE = 1.0e-7
WEIGHT_TOLERANCE = 1.0e-7
MAX_SAMPLES = 8


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--blend",
        type=Path,
        default=ROOT / CONTRACT["outputs"]["blender"]["path"],
        help="canonical .blend file to audit",
    )
    parser.add_argument(
        "--json",
        type=Path,
        help="also write the complete audit result as JSON",
    )
    return parser.parse_args(
        sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    )


@dataclass
class MismatchMetric:
    count: int = 0
    maximum: float = 0.0
    samples: list[str] = field(default_factory=list)

    def compare(self, error: float, tolerance: float, label: str) -> None:
        self.maximum = max(self.maximum, float(error))
        if error > tolerance:
            self.count += 1
            if len(self.samples) < MAX_SAMPLES:
                self.samples.append(f"{label}: error={error:.9g}")

    def result(self, tolerance: float) -> dict:
        return {
            "mismatches": self.count,
            "max_abs_error": self.maximum,
            "tolerance": tolerance,
            **({"samples": self.samples} if self.samples else {}),
        }


class Audit:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.error_count = 0
        self.metrics = {
            "rest_local": MismatchMetric(),
            "rest_world": MismatchMetric(),
            "position": MismatchMetric(),
            "normal": MismatchMetric(),
            "uv": MismatchMetric(),
            "weight": MismatchMetric(),
        }

    def require(self, condition: bool, message: str) -> bool:
        if not condition:
            self.error_count += 1
            if len(self.errors) < MAX_SAMPLES:
                self.errors.append(message)
        return condition


def matmul(a, b):
    return tuple(
        tuple(sum(a[row][axis] * b[axis][column] for axis in range(4))
              for column in range(4))
        for row in range(4)
    )


def local_matrix(values):
    tx, ty, tz, rx, ry, rz, sx, sy, sz = values
    cx, xx = math.cos(rx), math.sin(rx)
    cy, yy = math.cos(ry), math.sin(ry)
    cz, zz = math.cos(rz), math.sin(rz)
    rotate_x = (
        (1.0, 0.0, 0.0, 0.0),
        (0.0, cx, -xx, 0.0),
        (0.0, xx, cx, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    )
    rotate_y = (
        (cy, 0.0, yy, 0.0),
        (0.0, 1.0, 0.0, 0.0),
        (-yy, 0.0, cy, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    )
    rotate_z = (
        (cz, -zz, 0.0, 0.0),
        (zz, cz, 0.0, 0.0),
        (0.0, 0.0, 1.0, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    )
    scale = (
        (sx, 0.0, 0.0, 0.0),
        (0.0, sy, 0.0, 0.0),
        (0.0, 0.0, sz, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    )
    translate = (
        (1.0, 0.0, 0.0, tx),
        (0.0, 1.0, 0.0, ty),
        (0.0, 0.0, 1.0, tz),
        (0.0, 0.0, 0.0, 1.0),
    )
    return matmul(
        translate,
        matmul(rotate_z, matmul(rotate_y, matmul(rotate_x, scale))),
    )


def inverse_affine(matrix):
    augmented = [
        list(row) + [1.0 if row_index == column else 0.0 for column in range(4)]
        for row_index, row in enumerate(matrix)
    ]
    for column in range(4):
        pivot = max(range(column, 4), key=lambda row: abs(augmented[row][column]))
        if abs(augmented[pivot][column]) < 1e-12:
            raise RuntimeError("singular contract bind matrix")
        augmented[column], augmented[pivot] = augmented[pivot], augmented[column]
        divisor = augmented[column][column]
        augmented[column] = [value / divisor for value in augmented[column]]
        for row in range(4):
            if row == column:
                continue
            factor = augmented[row][column]
            augmented[row] = [
                augmented[row][index] - factor * augmented[column][index]
                for index in range(8)
            ]
    return tuple(tuple(augmented[row][4:]) for row in range(4))


def transform(matrix, vector, *, point=True):
    values = (*vector, 1.0 if point else 0.0)
    return tuple(
        sum(matrix[row][column] * values[column] for column in range(4))
        for row in range(3)
    )


def normalize(vector):
    length = math.sqrt(sum(component * component for component in vector))
    if length <= 1e-12:
        raise RuntimeError("zero-length expected normal")
    return tuple(component / length for component in vector)


def maximum_error(actual, expected) -> float:
    return max(abs(float(a) - float(e)) for a, e in zip(actual, expected))


def matrix_error(actual, expected) -> float:
    return max(
        abs(float(actual[row][column]) - float(expected[row][column]))
        for row in range(4)
        for column in range(4)
    )


def identity_error(matrix) -> float:
    return max(
        abs(float(matrix[row][column]) - (1.0 if row == column else 0.0))
        for row in range(4)
        for column in range(4)
    )


def contract_bind():
    joints = CONTRACT["runtime_abi"]["joints"]
    parents = tuple(joint["parent"] for joint in joints)
    local = []
    world = []
    for index, joint in enumerate(joints):
        bind = joint["bind_local"]
        values = (
            *bind["translation"],
            *bind["rotation_radians"],
            *bind["scale"],
        )
        local.append(local_matrix(values))
        parent = parents[index]
        world.append(local[-1] if parent is None else matmul(world[parent], local[-1]))
    return joints, parents, tuple(local), tuple(world)


def expected_corner(
    corner,
    owner,
    inverse,
    bind,
    coordinate_transform,
    position_overrides,
    position_key_decimals,
    override_hits,
):
    _source_owner, x, y, z, nx, ny, nz, u, v = corner
    source_position = tuple(
        sum(coordinate_transform[row][column] * value
            for column, value in enumerate((x, y, z)))
        for row in range(3)
    )
    local_position = transform(inverse, source_position)
    nearest_position = tuple(
        max(-32768, min(32767, round(component)))
        for component in local_position
    )
    source_key = tuple(
        round(float(component), position_key_decimals) for component in corner[1:4]
    )
    override_key = (owner, source_key)
    override = position_overrides.get(override_key)
    if override is None:
        packed_position = nearest_position
    else:
        expected_nearest, packed_position = override
        if nearest_position != expected_nearest:
            raise RuntimeError(
                f"stale position-quantization override for joint {owner} at "
                f"{source_key}: nearest={nearest_position}, "
                f"contract={expected_nearest}"
            )
        override_hits[override_key] = override_hits.get(override_key, 0) + 1
    position = transform(bind, packed_position)

    source_normal = tuple(
        sum(coordinate_transform[row][column] * value
            for column, value in enumerate((nx, ny, nz)))
        for row in range(3)
    )
    local_normal = normalize(transform(inverse, source_normal, point=False))
    packed_normal = tuple(
        max(-127, min(127, round(component * 127.0)))
        for component in local_normal
    )
    normal = normalize(transform(
        bind,
        tuple(component / 127.0 for component in packed_normal),
        point=False,
    ))

    packed_s = round(u * 1024.0)
    packed_t = round((1.0 - v) * 1024.0)
    uv = (packed_s / 1024.0, 1.0 - packed_t / 1024.0)
    return position, normal, uv


def triangle_twice_area(positions) -> float:
    first, second, third = positions
    ab = tuple(second[axis] - first[axis] for axis in range(3))
    ac = tuple(third[axis] - first[axis] for axis in range(3))
    cross = (
        ab[1] * ac[2] - ab[2] * ac[1],
        ab[2] * ac[0] - ab[0] * ac[2],
        ab[0] * ac[1] - ab[1] * ac[0],
    )
    return math.sqrt(sum(component * component for component in cross))


def audit_scene(blend: Path) -> dict:
    audit = Audit()
    joints, parents, expected_local, expected_world = contract_bind()
    expected_names = tuple(
        f"j{joint['index']:02d}_{joint['name']}" for joint in joints
    )

    runtime = CONTRACT["runtime_abi"]
    counts = CONTRACT["geometry"]["expected_counts"]
    audit.require(CONTRACT.get("abi") == ABI, f"contract ABI is not {ABI}")
    audit.require(runtime.get("joint_count") == EXPECTED_JOINTS,
                  "contract joint count is not frozen at 32")
    audit.require(counts.get("runtime_triangles") == EXPECTED_TRIANGLES,
                  f"contract triangle count is not pinned at {EXPECTED_TRIANGLES}")
    audit.require(counts.get("runtime_vertices") == EXPECTED_VERTICES,
                  f"contract vertex count is not pinned at {EXPECTED_VERTICES}")

    expected_objects = {
        "GengarRuntimeRig": "ARMATURE",
        "GengarArticulated": "MESH",
    }
    actual_objects = {obj.name: obj.type for obj in bpy.data.objects}
    audit.require(actual_objects == expected_objects,
                  f"unexpected object inventory: {actual_objects}")
    armature_objects = [obj for obj in bpy.data.objects if obj.type == "ARMATURE"]
    mesh_objects = [obj for obj in bpy.data.objects if obj.type == "MESH"]
    audit.require(len(armature_objects) == 1,
                  f"expected one armature object, found {len(armature_objects)}")
    audit.require(len(mesh_objects) == 1,
                  f"expected one mesh object, found {len(mesh_objects)}")
    audit.require(len(bpy.data.armatures) == 1,
                  f"expected one armature datablock, found {len(bpy.data.armatures)}")
    audit.require(len(bpy.data.meshes) == 1,
                  f"expected one mesh datablock, found {len(bpy.data.meshes)}")
    if len(armature_objects) != 1 or len(mesh_objects) != 1:
        return finish_result(blend, audit, {})

    rig = armature_objects[0]
    model = mesh_objects[0]
    mesh = model.data
    armature = rig.data

    audit.require(rig.name == "GengarRuntimeRig", f"unexpected rig name {rig.name}")
    audit.require(model.name == "GengarArticulated",
                  f"unexpected mesh object name {model.name}")
    audit.require(armature.name == "GengarRuntimeArmature",
                  f"unexpected armature datablock name {armature.name}")
    audit.require(mesh.name == "GengarArticulatedMesh",
                  f"unexpected mesh datablock name {mesh.name}")
    audit.require(identity_error(rig.matrix_world) <= MATRIX_TOLERANCE,
                  "rig object transform is not identity")
    audit.require(identity_error(model.matrix_world) <= MATRIX_TOLERANCE,
                  "mesh object world transform is not identity")

    # A canonical scene has no animation system residue and no controller or
    # constraint layer.  Exact expected bone membership also excludes controls.
    audit.require(len(bpy.data.actions) == 0,
                  f"canonical scene contains {len(bpy.data.actions)} actions")
    animated_ids = []
    for datablock in (bpy.context.scene, rig, model, armature, mesh):
        if getattr(datablock, "animation_data", None) is not None:
            animated_ids.append(getattr(datablock, "name", type(datablock).__name__))
    audit.require(not animated_ids, f"animation data remains on: {animated_ids}")
    constrained = []
    for obj in bpy.data.objects:
        if len(obj.constraints):
            constrained.append(f"object:{obj.name}")
    for pose_bone in rig.pose.bones:
        if len(pose_bone.constraints):
            constrained.append(f"bone:{pose_bone.name}")
        if pose_bone.custom_shape is not None:
            constrained.append(f"custom-shape:{pose_bone.name}")
    audit.require(not constrained, f"constraints/control shapes remain: {constrained}")

    bones = tuple(armature.bones)
    actual_names = tuple(bone.name for bone in bones)
    audit.require(len(bones) == EXPECTED_JOINTS,
                  f"expected 32 bones, found {len(bones)}")
    audit.require(actual_names == expected_names,
                  "bone names/order do not match the contract")
    if len(bones) == EXPECTED_JOINTS and actual_names == expected_names:
        for index, bone in enumerate(bones):
            expected_parent_name = (
                None if parents[index] is None else expected_names[parents[index]]
            )
            actual_parent_name = bone.parent.name if bone.parent else None
            audit.require(actual_parent_name == expected_parent_name,
                          f"bone {bone.name} parent is {actual_parent_name}, "
                          f"expected {expected_parent_name}")
            audit.require(not bone.use_connect,
                          f"bone {bone.name} is unexpectedly connected")
            audit.require(bone.use_deform,
                          f"bone {bone.name} is marked as a control/non-deform bone")
            actual_world = bone.matrix_local
            if bone.parent is None:
                actual_local = actual_world
            else:
                actual_local = bone.parent.matrix_local.inverted() @ actual_world
            audit.metrics["rest_local"].compare(
                matrix_error(actual_local, expected_local[index]),
                MATRIX_TOLERANCE,
                bone.name,
            )
            audit.metrics["rest_world"].compare(
                matrix_error(actual_world, expected_world[index]),
                MATRIX_TOLERANCE,
                bone.name,
            )

    audit.require(model.parent is rig, "mesh object is not parented to the runtime rig")
    audit.require(model.parent_type == "OBJECT", "mesh parent type is not OBJECT")
    modifiers = tuple(model.modifiers)
    audit.require(
        len(modifiers) == 1
        and modifiers[0].type == "ARMATURE"
        and modifiers[0].object is rig,
        "mesh must have exactly one armature modifier targeting the runtime rig",
    )
    audit.require(not rig.modifiers, "rig has unexpected modifiers")
    audit.require(mesh.shape_keys is None, "canonical mesh contains shape keys")

    actual_counts = {
        "vertices": len(mesh.vertices),
        "triangles": len(mesh.polygons),
        "loops": len(mesh.loops),
    }
    audit.require(actual_counts["vertices"] == EXPECTED_VERTICES,
                  f"expected {EXPECTED_VERTICES} vertices, found {actual_counts['vertices']}")
    audit.require(actual_counts["triangles"] == EXPECTED_TRIANGLES,
                  f"expected {EXPECTED_TRIANGLES} triangles, found {actual_counts['triangles']}")
    audit.require(actual_counts["loops"] == EXPECTED_VERTICES,
                  f"expected {EXPECTED_VERTICES} loops, found {actual_counts['loops']}")
    audit.require(all(len(polygon.vertices) == 3 for polygon in mesh.polygons),
                  "mesh contains a non-triangle polygon")

    material_contracts = sorted(
        CONTRACT["geometry"]["materials"], key=lambda item: item["id"]
    )
    expected_material_names = tuple(
        f"Texture_{material['id']}" for material in material_contracts
    )
    actual_material_names = tuple(
        material.name if material else None for material in mesh.materials
    )
    audit.require(actual_material_names == expected_material_names,
                  f"material slots differ: {actual_material_names}")
    audit.require(tuple(material.name for material in bpy.data.materials)
                  == expected_material_names,
                  "unexpected material datablocks are present")
    uv_layers = tuple(mesh.uv_layers)
    audit.require(len(uv_layers) == 1 and uv_layers[0].name == "UVMap",
                  "mesh must contain exactly one UVMap layer")

    group_names = tuple(group.name for group in model.vertex_groups)
    audit.require(group_names == expected_names,
                  "vertex groups do not exactly match the 32 contract bones")
    group_name_by_index = {
        group.index: group.name for group in model.vertex_groups
    }
    bone_index_by_name = {name: index for index, name in enumerate(expected_names)}
    actual_owner: list[int | None] = []
    for vertex in mesh.vertices:
        memberships = list(vertex.groups)
        if len(memberships) != 1:
            audit.require(
                False,
                f"vertex {vertex.index} has {len(memberships)} group memberships",
            )
            actual_owner.append(None)
            continue
        membership = memberships[0]
        audit.metrics["weight"].compare(
            abs(float(membership.weight) - 1.0),
            WEIGHT_TOLERANCE,
            f"vertex {vertex.index}",
        )
        group_name = group_name_by_index.get(membership.group)
        owner = bone_index_by_name.get(group_name)
        if owner is None:
            audit.require(
                False,
                f"vertex {vertex.index} belongs to unknown group index {membership.group}",
            )
        actual_owner.append(owner)

    smd = ROOT / CONTRACT["geometry"]["source"]["path"]
    triangles, partition = load_partition(smd)
    audit.require(len(triangles) == EXPECTED_TRIANGLES,
                  f"partition produced {len(triangles)} triangles, expected {EXPECTED_TRIANGLES}")
    audit.require(partition.get("total_triangles") == EXPECTED_TRIANGLES,
                  "partition statistics disagree with the frozen triangle count")
    coordinate_transform = tuple(
        tuple(float(value) for value in row)
        for row in CONTRACT["geometry"]["coordinate_transform"]
    )
    inverses = tuple(inverse_affine(matrix) for matrix in expected_world)

    quantization = CONTRACT["geometry"].get("position_quantization", {})
    audit.require(
        quantization.get("mode") == "nearest_s16_local_with_shared_position_overrides",
        "contract position-quantization mode is missing or unsupported",
    )
    position_key_decimals = quantization.get("source_position_key_decimals")
    audit.require(
        isinstance(position_key_decimals, int) and 0 <= position_key_decimals <= 9,
        "position quantization key precision must be an integer from 0 through 9",
    )
    if not isinstance(position_key_decimals, int):
        position_key_decimals = 6
    position_overrides = {}
    for entry in quantization.get("overrides", []):
        try:
            joint = int(entry["joint"])
            source_key = tuple(
                round(float(component), position_key_decimals)
                for component in entry["source_position"]
            )
            nearest = tuple(entry["nearest_local"])
            selected = tuple(entry["selected_local"])
        except (KeyError, TypeError, ValueError) as error:
            audit.require(False, f"malformed position-quantization override: {error}")
            continue
        key = (joint, source_key)
        audit.require(0 <= joint < EXPECTED_JOINTS,
                      f"position override uses invalid joint {joint}")
        if not audit.require(
            len(source_key) == 3 and len(nearest) == 3 and len(selected) == 3,
            f"position override {key} is not three-dimensional",
        ):
            continue
        if not audit.require(
            all(isinstance(value, int) for value in nearest + selected),
            f"position override {key} contains a non-integer lattice point",
        ):
            continue
        audit.require(all(-32768 <= value <= 32767 for value in selected),
                      f"position override {key} lies outside signed-16 range")
        audit.require(
            sum(abs(selected[axis] - nearest[axis]) for axis in range(3)) == 1,
            f"position override {key} is not an adjacent lattice correction",
        )
        audit.require(key not in position_overrides,
                      f"duplicate position-quantization override {key}")
        position_overrides[key] = (nearest, selected)
    override_hits = {}

    comparable = (
        len(triangles) == len(mesh.polygons)
        and len(mesh.vertices) == EXPECTED_VERTICES
        and len(mesh.loops) == EXPECTED_VERTICES
    )
    if comparable:
        mesh.calc_loop_triangles()
        if hasattr(mesh, "calc_normals_split"):
            # Blender <= 4.0 needs this call. Blender 5 exposes corner_normals
            # eagerly and omits the method.
            mesh.calc_normals_split()
        corner_normals = mesh.corner_normals
        uv_data = uv_layers[0].data if len(uv_layers) == 1 else None
        for triangle_index, (triangle, polygon) in enumerate(zip(triangles, mesh.polygons)):
            expected_vertex_indices = tuple(
                range(triangle_index * 3, triangle_index * 3 + 3)
            )
            audit.require(
                tuple(polygon.vertices) == expected_vertex_indices,
                f"triangle {triangle_index} vertex order differs from canonical order",
            )
            audit.require(
                polygon.material_index == triangle.material,
                f"triangle {triangle_index} material is {polygon.material_index}, "
                f"expected {triangle.material}",
            )
            audit.require(
                polygon.area > 1.0e-8,
                f"triangle {triangle_index} source={triangle.source_index} "
                "collapses after N64 position quantization",
            )
            owners = {
                actual_owner[index]
                for index in polygon.vertices
                if index < len(actual_owner)
            }
            audit.require(
                owners == {triangle.owner},
                f"triangle {triangle_index} ownership is {sorted(owners, key=str)}, "
                f"expected [{triangle.owner}]",
            )
            expected_positions = []
            for corner_index, corner in enumerate(triangle.corners):
                vertex_index = triangle_index * 3 + corner_index
                loop_index = polygon.loop_start + corner_index
                position, normal, uv = expected_corner(
                    corner,
                    triangle.owner,
                    inverses[triangle.owner],
                    expected_world[triangle.owner],
                    coordinate_transform,
                    position_overrides,
                    position_key_decimals,
                    override_hits,
                )
                expected_positions.append(position)
                audit.metrics["position"].compare(
                    maximum_error(mesh.vertices[vertex_index].co, position),
                    POSITION_TOLERANCE,
                    f"vertex {vertex_index}",
                )
                actual_normal = tuple(corner_normals[loop_index].vector)
                audit.metrics["normal"].compare(
                    maximum_error(actual_normal, normal),
                    NORMAL_TOLERANCE,
                    f"loop {loop_index} triangle {triangle_index} "
                    f"owner={triangle.owner} source={triangle.source_index} "
                    f"cap={triangle.cap} actual={actual_normal} expected={normal} "
                    f"face={tuple(polygon.normal)} area={polygon.area:.9g}",
                )
                if uv_data is None:
                    continue
                audit.metrics["uv"].compare(
                    maximum_error(uv_data[loop_index].uv, uv),
                    UV_TOLERANCE,
                    f"loop {loop_index}",
                )
            audit.require(
                triangle_twice_area(expected_positions) > 1.0e-8,
                f"expected triangle {triangle_index} source={triangle.source_index} "
                "collapses after contract position quantization",
            )

        for key in position_overrides:
            audit.require(
                override_hits.get(key, 0) > 0,
                f"position-quantization override is unused: {key}",
            )

    scene = bpy.context.scene
    audit.require(scene.get("gengar_export_contract") == ABI,
                  "scene ABI property is missing or incorrect")
    audit.require(scene.get("gengar_runtime_triangles") == EXPECTED_TRIANGLES,
                  "scene triangle-count property is missing or incorrect")
    audit.require(scene.get("gengar_runtime_vertices") == EXPECTED_VERTICES,
                  "scene vertex-count property is missing or incorrect")
    audit.require(scene.frame_start == 0 and scene.frame_end == 0,
                  "canonical scene frame range must be 0..0")

    return finish_result(blend, audit, actual_counts)


def finish_result(blend: Path, audit: Audit, actual_counts: dict) -> dict:
    character = (ROOT / CONTRACT["outputs"]["character"]["path"]).resolve()
    tolerances = {
        "rest_local": MATRIX_TOLERANCE,
        "rest_world": MATRIX_TOLERANCE,
        "position": POSITION_TOLERANCE,
        "normal": NORMAL_TOLERANCE,
        "uv": UV_TOLERANCE,
        "weight": WEIGHT_TOLERANCE,
    }
    parity = {
        name: metric.result(tolerances[name])
        for name, metric in audit.metrics.items()
    }
    mismatch_total = sum(metric.count for metric in audit.metrics.values())
    passed = audit.error_count == 0 and mismatch_total == 0
    return {
        "schema": "gengar-model-gate-evidence-v1",
        "evidence_kinds": [
            "headless_blender_audit", "semantic_parity_audit",
        ],
        "covered_gates": [
            "blender_runtime_geometry_parity",
            "animation_free_validation_scene",
            "blender_runtime_bind_parity",
            "output_hashes_pinned",
        ],
        "abi": ABI,
        "contract_sha256": canonical_sha256(CONTRACT),
        "contract_definition_sha256": contract_definition_sha256(CONTRACT),
        "blend": (
            blend.resolve().relative_to(ROOT.resolve()).as_posix()
            if blend.resolve().is_relative_to(ROOT.resolve()) else str(blend.resolve())
        ),
        "blend_bytes": blend.stat().st_size,
        "blend_sha256": hashlib.sha256(blend.read_bytes()).hexdigest(),
        # Record the bytes that actually accompany the audited scene.  A
        # candidate manifest may temporarily have null output pins, and a pin
        # alone would not prove which package resource this report covered.
        "character_sha256": hashlib.sha256(character.read_bytes()).hexdigest(),
        "passed": passed,
        "counts": actual_counts,
        "parity": parity,
        "error_count": audit.error_count,
        "errors": audit.errors,
    }


def main() -> None:
    args = parse_args()
    blend = args.blend.resolve()
    if not blend.is_file():
        raise FileNotFoundError(f"canonical Blender scene not found: {blend}")
    if not bpy.data.filepath or Path(bpy.data.filepath).resolve() != blend:
        bpy.ops.wm.open_mainfile(filepath=str(blend))
    result = audit_scene(blend)
    payload = json.dumps(result, sort_keys=True, separators=(",", ":"))
    if args.json:
        args.json.resolve().write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    status = "PASS" if result["passed"] else "FAIL"
    counts = result.get("counts", {})
    print(
        f"Gengar Model ABI v1 Blender audit: {status}; "
        f"bones={EXPECTED_JOINTS}; triangles={counts.get('triangles', '?')}; "
        f"vertices={counts.get('vertices', '?')}; errors={result['error_count']}"
    )
    print(f"GENGAR_MODEL_V1_AUDIT_JSON={payload}")
    if not result["passed"]:
        sys.stdout.flush()
        raise RuntimeError("Gengar Model ABI v1 Blender audit failed")


if __name__ == "__main__":
    try:
        main()
    except BaseException:
        # Blender reports uncaught --python exceptions but ordinarily exits 0,
        # which makes a failed model audit look successful to build automation.
        traceback.print_exc()
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(1)
