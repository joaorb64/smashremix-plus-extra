"""Original restrained arrival/body acting; no root/carrier/effect imitation."""
from scripts.subzero.menu_pose import guide, restore, rotate, scalar
from scripts.subzero.entrance_data_v1 import ENTRY
from mathutils import Quaternion, Vector
import bpy

CHANGED = {'head', 'upper_arm.L', 'forearm.L', 'upper_arm.R', 'forearm.R'}


def pose(rig, idle, slot, tick, construction):
    spec = ENTRY[slot]
    if not 0 <= tick <= spec['duration']:
        raise ValueError('Finite proposed90/30 source resource clock required')
    restore(rig, idle)
    weight = scalar(tick, [(0, 0), (12, 0), (42, 1), (84, 1), (90, 1)]) if slot == 'ENTRY_START' else scalar(tick, [(0, 1), (6, 1), (18, .35), (24, 0), (30, 0)])
    up, right = Vector(construction['source_up']), Vector(construction['source_right'])
    # Small own-rig rigid rotations: look toward the encounter, gather hands
    # into the existing guarded silhouette, then settle. No finger/ice/audio.
    for name, axis, angle in (
        ('head', up, -.07), ('upper_arm.R', right, -.10),
        ('forearm.R', up, -.12), ('upper_arm.L', right, .04),
        ('forearm.L', up, .06)):
        rotate(rig, name, Quaternion(axis, angle * weight), idle)
    bpy.context.view_layer.update()
    if any(max(abs(rig.pose.bones[name].matrix_basis[r][c] - value[r][c]) for r in range(4) for c in range(4)) > 2e-5 for name, value in idle.items() if name not in CHANGED):
        raise ValueError('Original root/TransN/feet/lower body/grips must remain exact')
    return dict(slot=slot, tick=tick, weight=weight, unbound_source_only=True,
                native_carrier_events_and_entry_lifecycle_not_claimed=True)
