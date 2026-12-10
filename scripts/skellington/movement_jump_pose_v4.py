"""One coherent planted-spin and calmer single-arc jump family.

Starts from the original65, not the failed private takes. The ground lower
body stays the actual Idle rigid pose under one upright vertical turn. Jump
hands follow measured endpoint positions/orientations over a deliberate arc.
Native LIN remains unchanged; complete fractional screening is mandatory.
"""
import math

import bpy
from mathutils import Matrix, Quaternion, Vector

from scripts.skellington import polish_airborne as AIR
from scripts.skellington.create_actions import Choreography, apply_pose, blend_pose, copy_pose, smooth
from scripts.skellington.import_animation_return import action_fingerprint
from scripts.skellington.movement_jump_pose_v2 import solve_declared_target

NAMES = dict(USP_GROUND='SKELLINGTON_FB_PLANTED_SPIN_38_V4',
    JUMP='SKELLINGTON_FB_SINGLE_JUMP_F_35_V4', JUMP_BACK='SKELLINGTON_FB_SINGLE_JUMP_B_40_V4',
    JUMP_AERIAL='SKELLINGTON_FB_SINGLE_AIR_F_50_V4', JUMP_AERIAL_BACK='SKELLINGTON_FB_SINGLE_AIR_B_35_V4')
DURATIONS = dict(USP_GROUND=38, JUMP=35, JUMP_BACK=40, JUMP_AERIAL=50, JUMP_AERIAL_BACK=35)


def need(value, message):
    if not value:
        raise ValueError(message)


def append_study(rig, profile, bindings, observe=None):
    old = {a.name: action_fingerprint(a) for a in bpy.data.actions}
    need(len(old) == 65 and not any(n in old for n in NAMES.values()), 'Actual old65 and fresh five names required')
    original = {slot: bpy.data.actions[bindings[slot]['action']] for slot in NAMES}
    need(all(tuple(a.frame_range) == (0., float(DURATIONS[s])) for s, a in original.items()), 'Original clocks changed')
    endpoint = {}
    for slot, action in original.items():
        values = []
        for tick in (0, DURATIONS[slot]):
            pose = AIR._sample(rig, action, tick)
            values.append(dict(pose=pose,
                hands={side: rig.pose.bones['hand.'+side].head.copy() for side in 'LR'},
                hand_q={side: rig.pose.bones['hand.'+side].matrix.to_quaternion() for side in 'LR'},
                spine_q=rig.pose.bones['spine'].matrix.to_quaternion()))
        endpoint[slot] = values
    idle = AIR._sample(rig, bpy.data.actions[bindings['IDLE']['action']], 0)
    idle_pelvis = rig.pose.bones['pelvis'].matrix.copy()
    idle_feet = {s: rig.pose.bones['foot.'+s].head.copy() for s in 'LR'}
    idle_foot_q = {s: rig.pose.bones['foot.'+s].matrix.to_quaternion() for s in 'LR'}
    flame = AIR._sample(rig, original['USP_GROUND'], 8)
    flame_provenance = dict(original_action=original['USP_GROUND'].name, original_tick=8,
        original_action_fingerprint=old[original['USP_GROUND'].name],
        original_hand_heads_source_m={s: list(rig.pose.bones['hand.'+s].head) for s in 'LR'},
        original_pose_basis={n: [list(row) for row in m] for n, m in flame.items()})
    lower = {j['name'] for j in profile['joints'] if 15 <= j['index'] <= 24}
    need(lower == {n+'.'+s for s in 'LR' for n in ('hip', 'thigh', 'shin', 'ankle', 'foot')},
         'Actual matched lower-body subtrees required')
    immutable = {profile['joints'][i]['name'] for i in profile['authoring']['immutable_joints']}
    rig.animation_data.action = None
    choreo = Choreography(rig)
    choreo.feet = {s: v.copy() for s, v in idle_feet.items()}
    choreo.foot_rot = {s: q.copy() for s, q in idle_foot_q.items()}
    progress = []
    def record(row):
        progress.append(row)
        if observe is not None:
            observe(row)

    ground, spin_rows = {}, []
    idle_location = idle['pelvis'].translation.copy()
    for tick in range(39):
        gain = smooth(tick/8) if tick < 8 else (1. if tick <= 23 else 1-smooth((tick-23)/15))
        pose = blend_pose(idle, flame, gain)
        for name in lower | immutable:
            pose[name] = idle[name].copy()
        rig.animation_data.action = None
        apply_pose(rig, pose)
        angle = 2*math.pi*smooth((tick-6)/24)
        yaw = Quaternion((0, 0, 1), angle)
        pelvis = rig.pose.bones['pelvis']
        pelvis.matrix = Matrix.LocRotScale(idle_pelvis.translation,
            yaw@idle_pelvis.to_quaternion(), (1, 1, 1))
        pelvis.location = idle_location
        pelvis.scale = (1, 1, 1)
        bpy.context.view_layer.update()
        row = dict(tick=tick, yaw_radians=angle, flame_pose_weight=gain,
            pelvis_height_source_m=float(pelvis.head.z), foot_target_residual_source_m={})
        for side in 'LR':
            target = idle_pelvis.translation+yaw@(idle_feet[side]-idle_pelvis.translation)
            error = float((rig.pose.bones['foot.'+side].head-target).length)
            row['foot_target_residual_source_m'][side] = error
        record(dict(row, kind='upright-ground-rigid-Idle-support'))
        need(abs(pelvis.head.z-idle_pelvis.translation.z) <= 2e-5
             and max(row['foot_target_residual_source_m'].values()) <= 2e-5,
             'Declared upright turn must preserve Idle support before encoding')
        spin_rows.append(row)
        ground[tick] = copy_pose(rig)
    ground[0], ground[38] = idle, idle
    keys = {'USP_GROUND': ground}
    goals = []

    def jump_pose(slot, *, phase, crouch, lean, foot_r, foot_l, hand_progress, offsets):
        start, end = endpoint[slot]
        direction = -1 if slot.endswith('BACK') else 1
        rig.animation_data.action = None
        choreo.stance(crouch=crouch, lean=lean*direction)
        rig.pose.bones['spine'].rotation_euler.y += .012*direction
        rig.pose.bones['head'].rotation_euler.x += .015
        bpy.context.view_layer.update()
        for side, offset in (('R', foot_r), ('L', foot_l)):
            target = idle_feet[side]+Vector((offset[0], offset[1]*direction, offset[2]))
            solve_declared_target(rig, 'thigh.'+side, 'shin.'+side, 'foot.'+side,
                target, (0, -1, .04), record)
            foot = rig.pose.bones['foot.'+side]
            foot.matrix = Matrix.LocRotScale(foot.head, idle_foot_q[side], (1, 1, 1))
            foot.location, foot.scale = (0, 0, 0), (1, 1, 1)
            bpy.context.view_layer.update()
        spine_q = rig.pose.bones['spine'].matrix.to_quaternion()
        for side in 'RL':
            offset = offsets[side]
            target = start['hands'][side].lerp(end['hands'][side], hand_progress)+Vector(
                (offset[0], offset[1]*direction, offset[2]))
            sign = -1 if side == 'R' else 1
            solve_declared_target(rig, 'upper_arm.'+side, 'forearm.'+side, 'hand.'+side,
                target, (sign, .05, -.4), record)
            relative_start = start['spine_q'].inverted()@start['hand_q'][side]
            relative_end = end['spine_q'].inverted()@end['hand_q'][side]
            orientation = spine_q@relative_start.slerp(relative_end, hand_progress)
            hand = rig.pose.bones['hand.'+side]
            hand.matrix = Matrix.LocRotScale(hand.head, orientation, (1, 1, 1))
            hand.location, hand.scale = (0, 0, 0), (1, 1, 1)
            bpy.context.view_layer.update()
            error = float((hand.head-target).length)
            need(error <= 2e-5, 'Carried endpoint handQ changed its physical target')
            goals.append(dict(slot=slot, phase=phase, side=side, target=list(target),
                residual_source_m=error, endpoint_orientation_blend=hand_progress,
                orientation_rule='Current spine times slerped actual endpoint spine-relative handQ'))
        return copy_pose(rig)

    for slot in ('JUMP', 'JUMP_BACK', 'JUMP_AERIAL', 'JUMP_AERIAL_BACK'):
        duration = DURATIONS[slot]
        air = slot.startswith('JUMP_AERIAL')
        gather_tick, coast_tick = round(duration*(.25 if air else .27)), round(duration*.60)
        gather = jump_pose(slot, phase='single gather', crouch=.05 if not air else .055, lean=-.02,
            foot_r=(-.02, -.12, .25 if not air else .36), foot_l=(.02, .10, .20 if not air else .23),
            hand_progress=.55 if not air else .25,
            offsets={'R': (.02, .025, -.045) if air else (0, -.025, 0),
                     'L': (-.02, -.025, -.04) if air else (0, .025, 0)})
        coast = jump_pose(slot, phase='coast/settle', crouch=.035, lean=.015,
            foot_r=(-.02, -.10, .27), foot_l=(.02, .12, .31), hand_progress=.80 if not air else .75,
            offsets={'R': (.005, -.025, .01) if air else (0, -.015, 0),
                     'L': (-.005, .025, -.01) if air else (0, .015, 0)})
        keys[slot] = {0: endpoint[slot][0]['pose'], gather_tick: gather,
                      coast_tick: coast, duration: endpoint[slot][1]['pose']}
    records = {}
    for slot, name in NAMES.items():
        action = original[slot].copy()
        action.name, action.use_fake_user = name, True
        if slot == 'USP_GROUND':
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
                    angles = bone.matrix_basis.to_euler('XYZ', previous[bone.name]) if bone.name in previous else bone.matrix_basis.to_euler('XYZ')
                    bone.rotation_euler = angles
                    previous[bone.name] = angles.copy()
                    bone.keyframe_insert('rotation_euler', frame=tick, group=bone.name)
                    if joint['index'] in profile['authoring']['translation_joints']:
                        bone.keyframe_insert('location', frame=tick, group=bone.name)
            for curve in AIR._curves(action):
                for key in curve.keyframe_points:
                    key.interpolation = 'LINEAR'
        else:
            AIR._bake(rig, profile, action, keys[slot], DURATIONS[slot], False, False)
        action['polish_pass'] = 'Movement feedback v4: upright planted flame turn and single modest jump arc'
        records[slot] = dict(action=action.name, duration_ticks=DURATIONS[slot],
            source_pose_beats=sorted(keys[slot]), fingerprint=action_fingerprint(action),
            markers=[(m.name, m.frame) for m in action.pose_markers])
    need(len(bpy.data.actions) == 70 and all(action_fingerprint(bpy.data.actions[n]) == h for n, h in old.items()),
         'Original65 Actions must remain exactly inside new source70')
    return dict(original65=old, new5=records, IK_targets=goals, ground_spin_support=spin_rows,
        ground_flame_pose_provenance=flame_provenance,
        source_recipe='One upright Idle-height ground turn6..30; one gather/coast/settle per jump with endpoint-carried hands',
        gameplay_jump_height_physics_or_entry_changed=False)
