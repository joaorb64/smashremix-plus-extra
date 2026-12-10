"""V2 five-take construction plus one measured hand.R source-chart correction.

Only the appended grounded Action gains fractional hand.R rotation keys.
Every integer pose and exported native16 byte remains V2 authority; original65,
other curves, wrist positions, physical fields, and all acceptance bounds stay.
"""
import math

import bpy
from mathutils import Euler, Matrix, Vector

from scripts.skellington import movement_jump_pose_v2 as BASE
from scripts.skellington import polish_airborne as AIR
from scripts.skellington.import_animation_return import action_fingerprint
from scripts.skellington_humanoid.rig import runtime_world_matrices

NAMES = dict(BASE.NAMES, USP_GROUND='SKELLINGTON_FB_GROUND_SPIN_38_V3')
DURATIONS = BASE.DURATIONS


def need(value, message):
    if not value:
        raise ValueError(message)


def curve_record(curve):
    return (curve.data_path, curve.array_index, [(tuple(p.co), tuple(p.handle_left),
        tuple(p.handle_right), p.interpolation) for p in curve.keyframe_points])


def maximum_matrix(a, b):
    return float(max(abs(a[r][c]-b[r][c]) for r in range(4) for c in range(4)))


def correct_ground_hand_rotation(rig, profile, action, observe):
    joints = profile['joints']
    index = next(j['index'] for j in joints if j['name'] == 'hand.R')
    parent = joints[index]['parent']
    need(index == 12 and parent == 11 and DURATIONS['USP_GROUND'] == 38,
         'Actual measured hand.R12/forearm.R11 and38-tick domain required')
    duration = DURATIONS['USP_GROUND']
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    inverse = conversion.inverted()
    bind = runtime_world_matrices(profile)
    rest = [rig.data.bones[j['name']].matrix_local.copy() for j in joints]
    rest_inverse = [m.inverted() for m in rest]
    local_rest_inverse = (rest[parent].inverted() @ rest[index]).inverted()
    target_path = 'pose.bones["hand.R"].rotation_euler'
    curves = AIR._curves(action)
    targets = {curve.array_index: curve for curve in curves if curve.data_path == target_path}
    need(set(targets) == {0, 1, 2}, 'Exactly three original hand.R Euler curves required')
    other_before = [curve_record(c) for c in curves if c.data_path != target_path]
    integer_keys = {i: [tuple(p.co) for p in curve.keyframe_points] for i, curve in targets.items()}
    need(all([p[0] for p in row] == list(range(duration+1)) for row in integer_keys.values()),
         'Actual V2 every-integer LINEAR ground curve authority required')
    need(all(p.interpolation == 'LINEAR' for curve in targets.values() for p in curve.keyframe_points),
         'Original selected ground source interpolation changed')
    markers_before = [(m.name, m.frame) for m in action.pose_markers]

    def native_worlds():
        evaluated = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
        # Match the unchanged existing writer's actual operation order.
        return [conversion @ (evaluated.pose.bones[j['name']].matrix @ rest_inverse[j['index']])
                @ inverse @ bind[j['index']] for j in joints]

    # Derive the unrounded endpoint native Euler chart exactly as export_action.
    endpoints, previous = {}, None
    for tick in range(duration+1):
        AIR._sample(rig, action, tick)
        world = native_worlds()
        local = world[parent].inverted() @ world[index]
        angles = local.to_euler('XYZ') if previous is None else local.to_euler('XYZ', previous)
        previous = angles.copy()
        endpoints[tick] = angles.copy()

    # Cache the unedited source before adding any keys; later samples cannot
    # accidentally use a partly-corrected parent or fitted source pose.
    original, desired, rows = {}, {}, []
    for q in range(4*duration+1):
        tick = q/4
        AIR._sample(rig, action, tick)
        basis = {j['name']: rig.pose.bones[j['name']].matrix_basis.copy() for j in joints}
        hand = rig.pose.bones['hand.R']
        original[q] = dict(basis=basis, wrist=hand.head.copy(),
            Euler=hand.rotation_euler.copy())
        if q % 4 == 0:
            continue
        world = native_worlds()
        local = world[parent].inverted() @ world[index]
        t, _, scale = local.decompose()
        left = math.floor(tick)
        f = tick-left
        angles = Euler(tuple((1-f)*x+f*y for x, y in zip(endpoints[left], endpoints[left+1])), 'XYZ')
        target_local = Matrix.LocRotScale(t, angles.to_quaternion(), scale)
        target_world = world[parent] @ target_local
        target_pose = inverse @ target_world @ bind[index].inverted() @ conversion @ rest[index]
        parent_pose = rig.pose.bones[joints[parent]['name']].matrix.copy()
        target_basis = local_rest_inverse @ parent_pose.inverted() @ target_pose
        old_t, _, old_s = basis['hand.R'].decompose()
        new_t, new_q, new_s = target_basis.decompose()
        residual = maximum_matrix(target_basis, Matrix.LocRotScale(new_t, new_q, new_s))
        translation_delta = float(max(abs(x-y) for x, y in zip(old_t, new_t)))
        scale_delta = float(max(abs(x-y) for x, y in zip(old_s, new_s)))
        row = dict(tick=tick, native_unrounded_endpoint_LIN_rotation=list(angles),
            source_basis_translation_delta=translation_delta, source_basis_scale_delta=scale_delta,
            source_basis_TRS_reconstruction_residual=residual)
        rows.append(row)
        if observe is not None:
            observe(dict(row, kind='ground-handR-fractional-source-chart'))
        need(max(translation_delta, scale_delta, residual) <= 2e-5,
             'Fractional chart cannot silently change physical T/S or hide shear: ' + str(row))
        reference = original[q]['Euler']
        source_angles = target_basis.to_euler('XYZ', reference)
        desired[q] = dict(Euler=source_angles, native_world=target_world, row=row)

    # Add only the measured curve's114 quarter keys. Keep all117 original
    # integer channel coordinates exactly; no native packet or timing change.
    for q, target in desired.items():
        for i, curve in targets.items():
            point = curve.keyframe_points.insert(q/4, float(target['Euler'][i]), options={'FAST'})
            point.interpolation = 'LINEAR'
    for curve in targets.values():
        curve.update()
    for i, curve in targets.items():
        actual = [tuple(p.co) for p in curve.keyframe_points if float(p.co.x).is_integer()]
        need(actual == integer_keys[i], 'An original ground integer Euler key changed')
    need([curve_record(c) for c in AIR._curves(action) if c.data_path != target_path] == other_before
         and [(m.name, m.frame) for m in action.pose_markers] == markers_before,
         'Only appended ground hand.R fractional rotation curves may change')
    integer_error = wrist_error = other_error = world_error = 0.
    for q in range(4*duration+1):
        AIR._sample(rig, action, q/4)
        before = original[q]
        wrist_error = max(wrist_error, float((rig.pose.bones['hand.R'].head-before['wrist']).length))
        other_error = max(other_error, max(maximum_matrix(rig.pose.bones[n].matrix_basis, m)
            for n, m in before['basis'].items() if n != 'hand.R'))
        if q % 4 == 0:
            integer_error = max(integer_error, max(maximum_matrix(rig.pose.bones[n].matrix_basis, m)
                for n, m in before['basis'].items()))
        else:
            error = maximum_matrix(native_worlds()[index], desired[q]['native_world'])
            world_error = max(world_error, error)
            desired[q]['row']['actual_native_matrix_residual'] = error
    need(len(rows) == 114 and integer_error == 0. and other_error == 0. and wrist_error <= 2e-5
         and world_error <= 2e-4, 'Unchanged integer/wrist/other basis and actual rest-map gates required')
    return dict(scope='NEW USP_GROUND hand.R rotations only,114 fractional quarter keys per channel',
        measured_negative_sha256='fa7c928b8b2633f55845f307627b6d8a981ed91d46315388fa4cb2cc3570e93c',
        measured_attribution_sha256='aaedbd342c9e733488398e3c9ac18c2bfb4ba85025dd60288fdd195042289948',
        upperbody_prefix_packed_channel_delta_sha256='5e7a7b3ea0094698b0bcf40f50de5fc59abec8951bc88987b7243ab55301a772',
        original117_integer_channel_coordinates_exact=True, other_curves_and_markers_exact=True,
        all153_integer_or_quarter_observations=len(original), maximum_integer_basis_error=integer_error,
        maximum_wrist_position_error_source_m=wrist_error, maximum_other_bone_basis_error=other_error,
        maximum_native_matrix_rest_map_error=world_error, rows=rows,
        native_packet_storage_format_or_acceptance_bound_changed=False)


def append_study(rig, profile, bindings, observe=None):
    result = BASE.append_study(rig, profile, bindings, observe)
    old65 = dict(result['original65'])
    action = bpy.data.actions[BASE.NAMES['USP_GROUND']]
    correction = correct_ground_hand_rotation(rig, profile, action, observe)
    action.name = NAMES['USP_GROUND']
    result['new5']['USP_GROUND']['action'] = action.name
    result['new5']['USP_GROUND']['fingerprint'] = action_fingerprint(action)
    result['ground_handR_fractional_source_chart'] = correction
    need(len(bpy.data.actions) == 70 and all(action_fingerprint(bpy.data.actions[n]) == h
         for n, h in old65.items()), 'Original65 must remain exact in new source70')
    return result
