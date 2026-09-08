#!/usr/bin/env python3
"""Pure shared transform and N64-quantization helpers for Gengar Model ABI v1."""

from __future__ import annotations

import math
import struct

from scripts.gengar_runtime_layout import COORDINATE_TRANSFORM, POSITION_QUANTIZATION


POSITION_KEY_DECIMALS = POSITION_QUANTIZATION["source_position_key_decimals"]
POSITION_QUANTIZATION_OVERRIDES = {
    (
        override["joint"],
        tuple(round(float(value), POSITION_KEY_DECIMALS)
              for value in override["source_position"]),
    ): (
        tuple(override["nearest_local"]),
        tuple(override["selected_local"]),
    )
    for override in POSITION_QUANTIZATION["overrides"]
}


def matmul(a, b):
    return tuple(tuple(sum(a[r][k] * b[k][c] for k in range(4))
                       for c in range(4)) for r in range(4))


def local_matrix(values):
    tx, ty, tz, rx, ry, rz, sx, sy, sz = values
    cx, xx = math.cos(rx), math.sin(rx)
    cy, yy = math.cos(ry), math.sin(ry)
    cz, zz = math.cos(rz), math.sin(rz)
    xm = ((1, 0, 0, 0), (0, cx, -xx, 0), (0, xx, cx, 0), (0, 0, 0, 1))
    ym = ((cy, 0, yy, 0), (0, 1, 0, 0), (-yy, 0, cy, 0), (0, 0, 0, 1))
    zm = ((cz, -zz, 0, 0), (zz, cz, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))
    sm = ((sx, 0, 0, 0), (0, sy, 0, 0), (0, 0, sz, 0), (0, 0, 0, 1))
    tm = ((1, 0, 0, tx), (0, 1, 0, ty), (0, 0, 1, tz), (0, 0, 0, 1))
    return matmul(tm, matmul(zm, matmul(ym, matmul(xm, sm))))


def transform(matrix, vector, point=True):
    values = (*vector, 1 if point else 0)
    return tuple(sum(matrix[row][column] * values[column] for column in range(4))
                 for row in range(3))


def source_to_runtime(vector):
    """Apply the manifest's source-to-runtime coordinate matrix."""
    return tuple(
        sum(COORDINATE_TRANSFORM[row][column] * vector[column]
            for column in range(3))
        for row in range(3)
    )


def inverse_affine(matrix):
    values = [list(row) + [1.0 if row_index == column else 0.0 for column in range(4)]
              for row_index, row in enumerate(matrix)]
    for column in range(4):
        pivot = max(range(column, 4), key=lambda row: abs(values[row][column]))
        if abs(values[pivot][column]) < 1e-9:
            raise RuntimeError("singular bind matrix")
        values[column], values[pivot] = values[pivot], values[column]
        scale = values[column][column]
        values[column] = [value / scale for value in values[column]]
        for row in range(4):
            if row == column:
                continue
            factor = values[row][column]
            values[row] = [values[row][index] - factor * values[column][index]
                           for index in range(8)]
    return tuple(tuple(values[row][4:]) for row in range(4))


def position_key(corner) -> tuple[float, float, float]:
    return tuple(round(float(value), POSITION_KEY_DECIMALS) for value in corner[1:4])


def quantized_xyz(corner, inverse) -> tuple[int, int, int]:
    """Return the contract-selected N64 local lattice point for one corner."""
    owner, x, y, z = corner[:4]
    source = source_to_runtime((x, y, z))
    local = transform(inverse, source)
    nearest = tuple(max(-32768, min(32767, round(value))) for value in local)
    override = POSITION_QUANTIZATION_OVERRIDES.get((owner, position_key(corner)))
    if override is None:
        return nearest
    expected_nearest, selected = override
    if nearest != expected_nearest:
        raise RuntimeError(
            f"quantization override for joint {owner} is stale: "
            f"nearest={nearest}, expected={expected_nearest}"
        )
    return selected


def converted(corner, inverse, bind):
    """Pack one contract triangle corner exactly as the N64 Vtx record."""
    _joint, x, y, z, nx, ny, nz, u, v = corner
    source = source_to_runtime((x, y, z))
    normal = transform(inverse, source_to_runtime((nx, ny, nz)), point=False)
    length = math.sqrt(sum(value * value for value in normal)) or 1.0
    normal = tuple(value / length for value in normal)
    xyz = quantized_xyz(corner, inverse)
    rebuilt = transform(bind, xyz)
    error = max(abs(rebuilt[index] - source[index]) for index in range(3))
    st = (round(u * 1024), round((1.0 - v) * 1024))
    n = tuple(max(-127, min(127, round(value * 127))) for value in normal)
    return struct.pack(">hhhHhhbbbB", *xyz, 0, *st, *n, 255), error
