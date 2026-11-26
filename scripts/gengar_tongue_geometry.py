"""Separate Stadium Gengar's tongue from its disconnected mouth cavity.

Both source components are rigidly owned by native joint15. The broad cavity
is useful source geometry, but stretching it with Lick drives a second red
surface through the face. Presentation omits its draw commands; the pinned
model, source scene, rig and useful 38-triangle tongue remain intact.
"""
from __future__ import annotations

TONGUE_JOINT = 15
CAVITY_MATERIAL = 1
CAVITY_SOURCE_TRIANGLES = tuple(range(598, 614))
SURFACE_SOURCE_TRIANGLES = tuple(range(614, 652))


def is_mouth_cavity(joint: int, material: int) -> bool:
    return joint == TONGUE_JOINT and material == CAVITY_MATERIAL


def source_contract() -> dict:
    return dict(joint=TONGUE_JOINT, omitted_material=CAVITY_MATERIAL,
                omitted_source_triangles=list(CAVITY_SOURCE_TRIANGLES),
                omitted_triangles=len(CAVITY_SOURCE_TRIANGLES),
                retained_source_triangles=list(SURFACE_SOURCE_TRIANGLES),
                retained_triangles=len(SURFACE_SOURCE_TRIANGLES),
                canonical_model_unchanged=True)
