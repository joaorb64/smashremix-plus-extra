"""One append-only movement-feedback pose study on Jack's existing rig.

Five new takes preserve all original65 Actions. Body travel remains gameplay
owned. A grounded flame burst plants the actual Idle feet; four jump takes use
one extend/gather/settle arc and retain their original entry/exit poses.
"""
import math
import bpy
from mathutils import Matrix, Quaternion, Vector

from scripts.skellington.create_actions import Choreography, copy_pose, blend_pose, apply_pose, solve_chain, smooth
from scripts.skellington import polish_airborne as AIR
from scripts.skellington.import_animation_return import action_fingerprint

NAMES = {
    'USP_GROUND': 'SKELLINGTON_FB_GROUND_SPIN_38_V1',
    'JUMP': 'SKELLINGTON_FB_JUMP_F_35_V1',
    'JUMP_BACK': 'SKELLINGTON_FB_JUMP_B_40_V1',
    'JUMP_AERIAL': 'SKELLINGTON_FB_AIR_JUMP_F_50_V1',
    'JUMP_AERIAL_BACK': 'SKELLINGTON_FB_AIR_JUMP_B_35_V1',
}
DURATIONS = dict(USP_GROUND=38, JUMP=35, JUMP_BACK=40,
                 JUMP_AERIAL=50, JUMP_AERIAL_BACK=35)


def append_study(rig, profile, bindings, observe=None):
    old = {a.name: action_fingerprint(a) for a in bpy.data.actions}
    if len(old) != 65 or any(name in old for name in NAMES.values()):
        raise ValueError('Exact old65 and five fresh Action names required')
    original = {slot: bpy.data.actions[bindings[slot]['action']] for slot in NAMES}
    if any(tuple(a.frame_range) != (0., float(DURATIONS[s])) for s, a in original.items()):
        raise ValueError('Actual current move clocks changed')
    endpoints = {slot: (AIR._sample(rig, a, 0), AIR._sample(rig, a, DURATIONS[slot]))
                 for slot, a in original.items()}
    idle = AIR._sample(rig, bpy.data.actions[bindings['IDLE']['action']], 0)
    idle_pelvis = rig.pose.bones['pelvis'].matrix.copy()
    idle_feet = {s: rig.pose.bones['foot.' + s].matrix.translation.copy() for s in 'LR'}
    idle_foot_q = {s: rig.pose.bones['foot.' + s].matrix.to_quaternion() for s in 'LR'}
    original_ground = {t: AIR._sample(rig, original['USP_GROUND'], t) for t in range(39)}
    rig.animation_data.action = None
    choreo = Choreography(rig)
    choreo.feet = {s: value.copy() for s, value in idle_feet.items()}
    choreo.foot_rot = {s: value.copy() for s, value in idle_foot_q.items()}
    goals = []
    def observed(record):
        if observe is not None:
            observe(record)

    def body(*, crouch=.035, lean=0., twist=0., head=.025,
             right=(-.45, -.10, 1.55), left=(.45, .08, 1.55),
             rfoot=(-.02, -.14, .28), lfoot=(.02, .14, .28), direction=1,
             planted=False):
        rig.animation_data.action = None
        choreo.stance(crouch=crouch, lean=lean * direction)
        rig.pose.bones['spine'].rotation_euler.y += twist * direction
        rig.pose.bones['head'].rotation_euler.x += head
        bpy.context.view_layer.update()
        for side, offset in (('R', rfoot), ('L', lfoot)):
            target = idle_feet[side] if planted else idle_feet[side] + Vector(
                (offset[0], offset[1] * direction, offset[2]))
            choreo.leg(side, target)
            residual = float((rig.pose.bones['foot.' + side].head - target).length)
            control = dict(kind='foot', side=side, target=list(target), residual_source_m=residual)
            goals.append(control)
            observed(control)
            if residual > 2e-5:
                raise ValueError('Existing own leg solver altered the declared target: ' + str((side, residual)))
        for side, target in (('R', right), ('L', left)):
            target = Vector((target[0], target[1] * direction, target[2]))
            sign = -1 if side == 'R' else 1
            choreo.arm(side, target, fingers=(sign * .12, -.25 * direction, -1))
            residual = float((rig.pose.bones['hand.' + side].head - target).length)
            control = dict(kind='hand', side=side, target=list(target), residual_source_m=residual)
            goals.append(control)
            observed(control)
            if residual > 2e-5:
                raise ValueError('Existing own arm solver altered the declared target: ' + str((side, residual)))
        return copy_pose(rig)

    # Retain the actual working upper-body spin. Grounding its legs must not
    # replace that performance with a guessed old constructor recipe.
    ground, ground_support = {}, []
    for tick in range(39):
        tail = 0. if tick <= 23 else smooth((tick - 23) / 15)
        pose = blend_pose(original_ground[tick], idle, tail) if tail else original_ground[tick]
        rig.animation_data.action = None
        apply_pose(rig, pose)
        pelvis = rig.pose.bones['pelvis'].matrix
        delta = pelvis.to_3x3() @ idle_pelvis.to_3x3().inverted()
        heading = delta @ Vector((1, 0, 0))
        if math.hypot(heading.x, heading.y) <= 1e-6:
            raise ValueError('Actual spin has no finite horizontal heading')
        angle = math.atan2(heading.y, heading.x)
        yaw = Quaternion((0, 0, 1), angle)
        for side in 'LR':
            target = idle_pelvis.translation + yaw @ (idle_feet[side] - idle_pelvis.translation)
            target.x += pelvis.translation.x - idle_pelvis.translation.x
            target.y += pelvis.translation.y - idle_pelvis.translation.y
            target.z = idle_feet[side].z
            solve_chain(rig, 'thigh.' + side, 'shin.' + side, 'foot.' + side,
                        target, yaw @ Vector((0, -1, .04)))
            foot = rig.pose.bones['foot.' + side]
            residual = float((foot.head - target).length)
            observed(dict(kind='ground-support', tick=tick, side=side, target=list(target),
                          yaw_radians=angle, residual_source_m=residual))
            if residual > 2e-5:
                raise ValueError('Ground spin cannot keep its declared support target: ' + str((tick, side, residual)))
            foot.matrix = Matrix.LocRotScale(foot.head, yaw @ idle_foot_q[side], (1, 1, 1))
            foot.location = (0, 0, 0)
            foot.scale = (1, 1, 1)
            bpy.context.view_layer.update()
            ground_support.append(dict(tick=tick, side=side, yaw_radians=angle,
                source_target=list(target), residual_source_m=residual, tail_to_Idle_weight=tail))
        ground[tick] = copy_pose(rig)
    ground[0], ground[38] = idle, idle
    keys = {'USP_GROUND': ground}
    for slot in ('JUMP', 'JUMP_BACK', 'JUMP_AERIAL', 'JUMP_AERIAL_BACK'):
        direction = -1 if slot.endswith('BACK') else 1
        duration = DURATIONS[slot]
        if slot in ('JUMP', 'JUMP_BACK'):
            extend = body(crouch=.02, lean=-.035, twist=-.02,
                right=(-.36, -.08, 1.78), left=(.44, .08, 1.60),
                rfoot=(-.02, -.10, .13), lfoot=(.02, .10, .18), direction=direction)
            gather = body(crouch=.035, lean=-.025, twist=.025,
                right=(-.45, -.15, 1.60), left=(.45, .08, 1.52),
                rfoot=(-.02, -.18, .36), lfoot=(.02, .14, .21), direction=direction)
            drift = body(crouch=.03, lean=.025, twist=-.02,
                right=(-.46, -.11, 1.49), left=(.46, .09, 1.55),
                rfoot=(-.02, -.12, .29), lfoot=(.02, .14, .31), direction=direction)
            keys[slot] = {0: endpoints[slot][0], round(.085 * duration): extend,
                round(.23 * duration): gather, round(.50 * duration): drift,
                round(.77 * duration): blend_pose(drift, endpoints[slot][1], .45),
                duration: endpoints[slot][1]}
        else:
            gather = body(crouch=.07, lean=.06, head=-.035,
                right=(-.39, .08, 1.42), left=(.44, -.07, 1.48),
                rfoot=(-.02, -.18, .40), lfoot=(.02, .15, .28), direction=direction)
            extend = body(crouch=.02, lean=-.045, twist=.035,
                right=(-.39, -.12, 1.80), left=(.46, .08, 1.63),
                rfoot=(-.02, -.18, .48), lfoot=(.02, .15, .29), direction=direction)
            drift = body(crouch=.03, lean=.025, twist=-.02,
                right=(-.46, -.11, 1.49), left=(.46, .09, 1.55),
                rfoot=(-.02, -.12, .28), lfoot=(.02, .14, .34), direction=direction)
            keys[slot] = {0: endpoints[slot][0], round(.06 * duration): gather,
                round(.18 * duration): extend, round(.40 * duration): drift,
                round(.70 * duration): blend_pose(drift, endpoints[slot][1], .35),
                duration: endpoints[slot][1]}
    records = {}
    for slot, name in NAMES.items():
        action = original[slot].copy()
        action.name = name
        action.use_fake_user = True
        if slot == 'USP_GROUND':
            # Every integer frame has already had its support constraint solved.
            # Do not add a second pose interpolation or wrist delay here.
            rig.animation_data.action = None
            AIR._clear_curves(action)
            rig.animation_data.action = action
            rig.animation_data.action_slot = action.slots[0]
            previous = {}
            for tick, pose in ground.items():
                bpy.context.scene.frame_set(tick)
                apply_pose(rig, pose)
                for joint in profile['joints']:
                    if joint['index'] in profile['authoring']['immutable_joints']:
                        continue
                    bone = rig.pose.bones[joint['name']]
                    angles = (bone.matrix_basis.to_euler('XYZ', previous[bone.name])
                              if bone.name in previous else bone.matrix_basis.to_euler('XYZ'))
                    bone.rotation_euler = angles
                    previous[bone.name] = angles.copy()
                    bone.keyframe_insert('rotation_euler', frame=tick, group=bone.name)
                    if joint['index'] in profile['authoring']['translation_joints']:
                        bone.keyframe_insert('location', frame=tick, group=bone.name)
            for curve in AIR._curves(action):
                for point in curve.keyframe_points:
                    point.interpolation = 'LINEAR'
        else:
            AIR._bake(rig, profile, action, keys[slot], DURATIONS[slot], False, False)
        action['polish_pass'] = 'Movement feedback v1: grounded flame and single-arc jump recovery'
        records[slot] = dict(action=action.name, duration_ticks=DURATIONS[slot],
            source_pose_beats=sorted(keys[slot]), fingerprint=action_fingerprint(action),
            markers=[(m.name, m.frame) for m in action.pose_markers])
    if len(bpy.data.actions) != 70 or any(action_fingerprint(bpy.data.actions[n]) != h for n, h in old.items()):
        raise ValueError('All original65 Actions must remain exact inside the new70 source')
    return dict(original65=old, new5=records, IK_targets=goals, ground_spin_support=ground_support,
                gameplay_jump_height_physics_or_entry_changed=False)
