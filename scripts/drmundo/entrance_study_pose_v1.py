"""Unbound rest-relative original arrival/settle study, with fixed feet and wrists.

Direct upper/forearm rotations retain the actual Mundo arm and cleaver. No
other fighter's limb dimensions, IK guides or source defaults are imported.
"""
import math
import bpy
from mathutils import Matrix, Euler
from scripts.drmundo.entrance_study_data_v1 import CHANGED
from scripts.drmundo.taunt_pose import channels, restore, smooth


def pulse(tick, peak, end):
    return smooth(tick / peak) if tick <= peak else 1 - smooth((tick - peak) / (end - peak))


def pose(rig, base, slot, tick, previous=None):
    restore(rig, base)
    if slot == 'ENTRANCE_ARRIVE':
        weight = pulse(tick, 24, 70) if tick < 70 else 0.
        spine = (.012 * weight, 0., -.008 * weight)
        head = (-.025 * weight, .055 * weight, -.025 * weight)
        upper, lower = -.06 * weight, -.12 * weight
    elif slot == 'ENTRANCE_SETTLE':
        weight = pulse(tick, 10, 24) if tick < 24 else 0.
        spine = (.008 * weight, 0., 0.)
        head = (.045 * weight, 0., 0.)
        upper, lower = -.025 * weight, -.065 * weight
    else:
        raise ValueError('Unknown original unbound entrance study take')

    def set_angles(bone, quaternion):
        bone.rotation_euler = quaternion.to_euler('XYZ', previous[bone.name]) if previous and bone.name in previous else quaternion.to_euler('XYZ')

    for name, delta in (('spine', spine), ('head', head)):
        if any(delta):
            bone = rig.pose.bones[name]
            set_angles(bone, Euler(base[name]['rotation'], 'XYZ').to_quaternion() @ Euler(delta, 'XYZ').to_quaternion())
    bpy.context.view_layer.update()
    for name, angle in (('upper_arm.L', upper), ('forearm.L', lower)):
        if not angle:
            continue
        bone = rig.pose.bones[name]
        point = bone.head.copy()
        bone.matrix = Matrix.Translation(point) @ Matrix.Rotation(angle, 4, 'Y') @ Matrix.Translation(-point) @ bone.matrix
        bone.location = base[name]['location']
        bone.scale = base[name]['scale']
        bone.rotation_euler = bone.matrix_basis.to_euler('XYZ', previous[name]) if previous and name in previous else bone.matrix_basis.to_euler('XYZ')
        bpy.context.view_layer.update()
    actual = channels(rig)
    for name, row in base.items():
        if name not in CHANGED and actual[name] != row:
            raise ValueError('Unrelated lower/hand/right-arm channel changed: ' + name)
        if actual[name]['location'] != row['location'] or actual[name]['scale'] != row['scale']:
            raise ValueError('Original local link/scale changed: ' + name)
    return dict(tick=tick, weight=weight, planted_lower_body_and_wrist_channels_exact=True,
        original_right_arm_channels_exact=True, world_carry_baked=False)

