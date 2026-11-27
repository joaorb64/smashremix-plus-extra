"""V2 direct forward/chest arm acting in the measured own-profile basis.

No IK, Idle/rest elbow-pole reuse, finger channels, foot/body motion or scale.
The prior hip-height/outward V1 construction is retained in its own folder.
"""
import math
import bpy
from mathutils import Matrix, Quaternion, Vector
from subzero_taunt_data import DURATION, RETURN


def scalar(tick, keys):
    lo = max(t for t, value in keys if t <= tick)
    hi = min(t for t, value in keys if t >= tick)
    a = next(value for t, value in keys if t == lo)
    b = next(value for t, value in keys if t == hi)
    t = 0. if lo == hi else (tick - lo) / (hi - lo)
    return a + (b - a) * t * t * (3 - 2 * t)


def restore(rig, idle):
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = idle[bone.name].copy()
    bpy.context.view_layer.update()


def guide(rig, idle, profile):
    restore(rig, idle)
    conversion = Matrix(profile['authoring_to_runtime'])
    inverse = conversion.inverted()
    forward = (inverse @ Vector((0, 0, 1))).normalized()
    up = (inverse @ Vector((0, 1, 0))).normalized()
    # Native ordinary TopN+pi/2 composes body+Z to world+X, matching the
    # executed source front(+X)/side(+Z) cameras. Do not guess source+Y.
    world_forward = Matrix.Rotation(math.pi / 2, 3, 'Y') @ (conversion @ forward).normalized()
    if (world_forward - Vector((1, 0, 0))).length > 1e-6 or abs(forward.dot(up)) > 1e-6:
        raise ValueError('Measured ordinary TopN/profile forward-up contract differs')
    upper, lower, hand = (rig.pose.bones[n] for n in ('upper_arm.R', 'forearm.R', 'hand.R'))
    side = upper.head - rig.pose.bones['upper_arm.L'].head
    side -= forward * side.dot(forward) + up * side.dot(up)
    if side.length < .1:
        raise ValueError('Actual shoulder separation cannot define the right side')
    side.normalize()
    a, b = (lower.head - upper.head).length, (hand.head - lower.head).length
    # Choose a deliberate down-and-forward upper-arm orientation, independent
    # of the near-straight Idle elbow plane. Forearm orientation puts the fist
    # at the actual mid-chest height, using only a rigid rotation about elbow.
    upper_direction = (.10 * side + .60 * forward - .79 * up).normalized()
    chest = (rig.pose.bones['spine'].head + rig.pose.bones['neck'].head) * .5
    elbow = upper.head + a * upper_direction
    lower_up = (chest - elbow).dot(up) / b
    lower_side = -.08
    if not 0 < lower_up < .9 or 1 - lower_up * lower_up - lower_side * lower_side <= 0:
        raise ValueError('Own chest height cannot define this bounded rigid arm direction')
    lower_forward = math.sqrt(1 - lower_up * lower_up - lower_side * lower_side)
    lower_direction = lower_side * side + lower_forward * forward + lower_up * up
    predicted_hand = elbow + b * lower_direction
    fold = math.acos(max(-1., min(1., upper_direction.dot(lower_direction))))
    if not .5 < fold < 2.2 or (predicted_hand - chest).dot(forward) < .25:
        raise ValueError('Authored full challenge must be a positive fold clearly in front of chest')
    return dict(source_forward=list(forward), source_up=list(up), source_right=list(side),
        native_body_forward=[0., 0., 1.], native_TopN_yaw=math.pi / 2,
        native_world_forward_after_TopN=list(world_forward),
        upper_length_m=a, lower_length_m=b, shoulder_source_m=list(upper.head),
        chest_reference_source_m=list(chest), neutral_hand_source_m=list(hand.head),
        upper_direction_source=list(upper_direction), lower_direction_source=list(lower_direction),
        predicted_full_challenge_hand_source_m=list(predicted_hand),
        predicted_full_hand_forward_of_chest_m=(predicted_hand - chest).dot(forward),
        predicted_full_hand_height_delta_chest_m=(predicted_hand - chest).dot(up),
        deliberate_positive_elbow_fold_radians=fold,
        source_profile_conversion=[list(row) for row in conversion],
        Idle_and_rest_elbow_plane_used=False, inverse_kinematics_used=False)


def rotate(rig, name, quaternion, idle):
    bone = rig.pose.bones[name]
    point = bone.head.copy()
    bone.matrix = Matrix.Translation(point) @ quaternion.to_matrix().to_4x4() @ Matrix.Translation(-point) @ bone.matrix
    bone.location = idle[name].translation
    bpy.context.view_layer.update()


def aim(rig, name, end_name, direction, weight, idle):
    bone = rig.pose.bones[name]
    actual = rig.pose.bones[end_name].head - bone.head
    if actual.length < 1e-5:
        raise ValueError('Rigid source arm has no measured link direction')
    desired = Vector(direction).normalized()
    full = actual.normalized().rotation_difference(desired)
    rotation = Quaternion((1., 0., 0., 0.)).slerp(full, weight)
    rotate(rig, name, rotation, idle)


def pose(rig, idle, tick, construction):
    restore(rig, idle)
    if tick == 0 or tick >= RETURN:
        return dict(neutral=True, upper_aim_weight=0., forward_fold_weight=0.)
    upper_weight = scalar(tick, [(0, 0), (8, .45), (16, 1), (30, 1), (40, .70), (RETURN, 0), (DURATION, 0)])
    lower_weight = scalar(tick, [(0, 0), (8, .55), (14, 1), (32, 1), (40, .80), (RETURN, 0), (DURATION, 0)])
    aim(rig, 'upper_arm.R', 'forearm.R', construction['upper_direction_source'], upper_weight, idle)
    aim(rig, 'forearm.R', 'hand.R', construction['lower_direction_source'], lower_weight, idle)
    head_weight = scalar(tick, [(0, 0), (14, 1), (32, 1), (RETURN, 0), (DURATION, 0)])
    rotate(rig, 'head', Quaternion(Vector(construction['source_up']), -.06 * head_weight), idle)
    rotate(rig, 'head', Quaternion(Vector(construction['source_right']), .025 * head_weight), idle)
    upper, lower, hand = (rig.pose.bones[n] for n in ('upper_arm.R', 'forearm.R', 'hand.R'))
    a, b, distance = (lower.head - upper.head).length, (hand.head - lower.head).length, (hand.head - upper.head).length
    if max(abs(a - construction['upper_length_m']), abs(b - construction['lower_length_m'])) > 5e-5 or distance < abs(a - b) - 1e-6 or distance > a + b + 1e-6:
        raise ValueError('Direct V2 arm rotations changed a link or its original reach shell: ' + str((tick, a, b, distance)))
    chest = Vector(construction['chest_reference_source_m'])
    forward = (hand.head - chest).dot(Vector(construction['source_forward']))
    height = (hand.head - chest).dot(Vector(construction['source_up']))
    if upper_weight == 1 and lower_weight == 1 and (forward < .25 or abs(height) > .04):
        raise ValueError('V2 full gesture must show a chest-level fist in front: ' + str((tick, forward, height)))
    return dict(neutral=False, upper_aim_weight=upper_weight, forward_fold_weight=lower_weight,
        actual_hand_source_m=list(hand.head), actual_hand_forward_of_chest_m=forward,
        actual_hand_height_delta_chest_m=height, actual_reach_reserve_m=min(a + b - distance, distance - abs(a - b)),
        closed_hand_local_basis_unchanged=True, source_rest_or_Idle_pole_not_used=True)
