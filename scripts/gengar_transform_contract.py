"""Authoritative Blender/FigaTree/runtime transform units for Gengar.

Keep packed integers out of matrix arithmetic. Runtime matrices use radians and
world units; packing happens only at the FigaTree boundary.
"""

from __future__ import annotations

import math

ROTATION_PACK_FACTOR = 512.0
TRANSLATION_PACK_FACTOR = 4.0
SCALE_PACK_FACTOR = 4096.0
BODY_BASELINE_PACKED_TRANSLATION = (58, -372, 151)


def pack_rotation(runtime_radians: float) -> int:
    return round(runtime_radians * ROTATION_PACK_FACTOR)


def unpack_rotation(packed: int) -> float:
    return packed / ROTATION_PACK_FACTOR


def pack_translation(runtime_units: float) -> int:
    return round(runtime_units * TRANSLATION_PACK_FACTOR)


def unpack_translation(packed: int) -> float:
    return packed / TRANSLATION_PACK_FACTOR


def pack_scale(runtime_scale: float) -> int:
    return round(runtime_scale * SCALE_PACK_FACTOR)


def unpack_scale(packed: int) -> float:
    return packed / SCALE_PACK_FACTOR


def body_packed_translation(desired_runtime, descriptor_bind_runtime):
    """Encode body motion around the native idle's packed baseline."""
    return tuple(base + pack_translation(desired - bind)
                 for base, desired, bind in zip(
                     BODY_BASELINE_PACKED_TRANSLATION,
                     desired_runtime, descriptor_bind_runtime))


def matrix4(translation, rotation_xyz, scale):
    """Runtime 0x4B local transform: T * Rz * Ry * Rx * S.

    Returned row-major tuples keep the independent simulator Blender-free.
    """
    x, y, z = rotation_xyz
    sx, sy, sz = scale
    cx, sxn, cy, syn, cz, szn = (
        math.cos(x), math.sin(x), math.cos(y), math.sin(y),
        math.cos(z), math.sin(z))
    return (
        (cz*cy*sx, (cz*syn*sxn-szn*cx)*sy, (cz*syn*cx+szn*sxn)*sz, translation[0]),
        (szn*cy*sx, (szn*syn*sxn+cz*cx)*sy, (szn*syn*cx-cz*sxn)*sz, translation[1]),
        (-syn*sx, cy*sxn*sy, cy*cx*sz, translation[2]),
        (0.0, 0.0, 0.0, 1.0),
    )


def multiply4(a, b):
    return tuple(tuple(sum(a[r][k] * b[k][c] for k in range(4))
                       for c in range(4)) for r in range(4))
