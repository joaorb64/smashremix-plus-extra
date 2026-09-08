#!/usr/bin/env python3
"""Recompute Model ABI v1 bind translations from the frozen mesh pivots.

Rotations and scales remain the pinned Mewtwo descriptor values.  Geometry
owners that articulate use the centroid of their actual closed cut loop;
compatibility/gameplay nodes retain the corresponding Stadium source pivot.
The values are rounded through IEEE-754 single precision exactly as they are
stored in ``character.bin``.
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.gengar_mesh_partition import load_partition
from scripts.gengar_model_contract import CONTRACT_PATH, refuse_frozen_contract_write
from scripts.gengar_model_geometry import (
    inverse_affine, local_matrix, matmul, source_to_runtime, transform,
)


PIVOT_SOURCE_JOINT = {
    1: 1, 2: 1,
    3: 30, 4: 31, 5: 33, 6: 35,
    7: 20, 8: 21, 9: 21, 10: 36,
    11: 24, 12: 25, 13: 27, 14: 29,
    15: 15, 16: 16, 17: 17, 18: 18,
    19: 10, 20: 11, 21: 12, 22: 12, 23: 13, 24: 14,
    25: 5, 26: 6, 27: 7, 28: 7, 29: 8, 30: 9,
}


def f32(value: float) -> float:
    return struct.unpack(">f", struct.pack(">f", value))[0]


def source_pivots(smd) -> dict[int, tuple[float, float, float]]:
    lines = smd.read_text(encoding="utf-8").splitlines()
    node_start = lines.index("nodes") + 1
    node_end = lines.index("end", node_start)
    parents = {
        int(row.split()[0]): int(row.split()[-1])
        for row in lines[node_start:node_end]
    }
    pose_start = lines.index("time 0") + 1
    pose_end = lines.index("end", pose_start)
    values = {
        int(row.split()[0]): tuple(float(value) for value in row.split()[1:])
        for row in lines[pose_start:pose_end]
    }
    world = {}
    for index in sorted(values):
        tx, ty, tz, rx, ry, rz = values[index]
        matrix = local_matrix((tx, ty, tz, rx, ry, rz, 1.0, 1.0, 1.0))
        parent = parents[index]
        world[index] = matrix if parent < 0 else matmul(world[parent], matrix)
    return {
        index: source_to_runtime(
            (matrix[0][3], matrix[1][3], matrix[2][3])
        )
        for index, matrix in world.items()
    }


def derived_contract() -> dict:
    contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
    geometry = contract["geometry"]
    runtime = contract["runtime_abi"]
    smd = CONTRACT_PATH.parents[2] / geometry["source"]["path"]
    _triangles, partition = load_partition(smd)
    authored = source_pivots(smd)
    cut_pivots = {
        max(pair): source_to_runtime(centroid)
        for pair, centroid in partition["cut_centroids"].items()
    }
    parents = tuple(joint["parent"] for joint in runtime["joints"])
    world = []
    for index, joint in enumerate(runtime["joints"]):
        bind = joint["bind_local"]
        values = [
            *bind["translation"],
            *bind["rotation_radians"],
            *bind["scale"],
        ]
        values = [f32(float(value)) for value in values]
        if index in PIVOT_SOURCE_JOINT:
            desired = cut_pivots.get(index, authored[PIVOT_SOURCE_JOINT[index]])
            parent = parents[index]
            local_translation = (
                desired if parent is None
                else transform(inverse_affine(world[parent]), desired)
            )
            values[:3] = [f32(value) for value in local_translation]
        matrix = local_matrix(values)
        parent = parents[index]
        world_matrix = matrix if parent is None else matmul(world[parent], matrix)
        world.append(world_matrix)
        bind["translation"] = values[:3]
        joint["pivot_runtime_world"] = [
            world_matrix[0][3], world_matrix[1][3], world_matrix[2][3]
        ]
    return contract


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if not args.check:
        refuse_frozen_contract_write("update bind values")
    expected = json.dumps(derived_contract(), indent=2) + "\n"
    current = CONTRACT_PATH.read_text(encoding="utf-8")
    if args.check:
        if current != expected:
            raise RuntimeError("model contract bind values are stale; rerun without --check")
        print("MODEL CONTRACT BIND VALUES ARE CURRENT")
        return
    CONTRACT_PATH.write_text(expected, encoding="utf-8")
    print(f"updated {CONTRACT_PATH}")


if __name__ == "__main__":
    main()
