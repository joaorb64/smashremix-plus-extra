"""Install editable Blitz Actions from the player's retargeted source motion.

``create_actions`` never saves a Blender file. The source-scene owner calls it
after importing SOURCE_* clips, then saves the complete model and Actions once.
All output is sampled at 60 FPS and event timing lives in named pose markers.
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz.bindings import LOOPS, PHASE1_SLOTS, SLOTS

PREFIX = 'BLITZ_'
TIMELINES = {
    'IDLE': (96, {}), 'WALK': (44, {'STEP_LEFT': 0, 'STEP_RIGHT': 22}),
    'RUN': (32, {'RUN_STEP_LEFT': 0, 'RUN_STEP_RIGHT': 16}),
    'JUMP_SQUAT': (4, {'TAKEOFF': 3}), 'JUMP': (35, {}), 'JUMP_BACK': (40, {}),
    'JUMP_AERIAL': (50, {}), 'JUMP_AERIAL_BACK': (35, {}),
    'FALL': (16, {}), 'LANDING': (12, {}),
    'JAB1': (22, {'HIT_1_ON': 5, 'HIT_1_OFF': 10, 'CHAIN_OPEN': 11}),
    'JAB2': (24, {'HIT_1_ON': 6, 'HIT_1_OFF': 11, 'CHAIN_OPEN': 12}),
    'JAB3': (32, {'HIT_1_ON': 9, 'HIT_1_OFF': 15}),
    'DASH_ATTACK': (34, {'HIT_1_ON': 7, 'HIT_1_OFF': 18}),
    **{slot: (30, {'HIT_1_ON': 8, 'HIT_1_OFF': 14})
       for slot in ('FTILT_HIGH', 'FTILT_MID_HIGH', 'FTILT', 'FTILT_MID_LOW', 'FTILT_LOW')},
    'UTILT': (30, {'HIT_1_ON': 8, 'HIT_1_OFF': 15}),
    'DTILT': (28, {'HIT_1_ON': 7, 'HIT_1_OFF': 13}),
    **{slot: (44, {'HIT_1_ON': 16, 'HIT_1_OFF': 23})
       for slot in ('FSMASH_HIGH', 'FSMASH_MID_HIGH', 'FSMASH', 'FSMASH_MID_LOW', 'FSMASH_LOW')},
    'USMASH': (42, {'HIT_1_ON': 13, 'HIT_1_OFF': 21}),
    'DSMASH': (46, {'HIT_1_ON': 14, 'HIT_1_OFF': 24}),
    'NAIR': (38, {'HIT_1_ON': 7, 'HIT_1_OFF': 23, 'LANDING_ON': 3, 'LANDING_OFF': 30}),
    'FAIR': (40, {'HIT_1_ON': 10, 'HIT_1_OFF': 20, 'LANDING_ON': 3, 'LANDING_OFF': 31}),
    'BAIR': (36, {'HIT_1_ON': 8, 'HIT_1_OFF': 17, 'LANDING_ON': 3, 'LANDING_OFF': 28}),
    'UAIR': (36, {'HIT_1_ON': 7, 'HIT_1_OFF': 18, 'LANDING_ON': 3, 'LANDING_OFF': 28}),
    'DAIR': (44, {'HIT_1_ON': 12, 'HIT_1_OFF': 25, 'LANDING_ON': 3, 'LANDING_OFF': 35}),
    **{f'LANDING_AIR_{s}': (12, {}) for s in 'NFBUD'},
    'THROW_F': (40, {'THROW_RELEASE': 20}), 'THROW_B': (42, {'THROW_RELEASE': 22}),
    'CATCH': (24, {'GRAB_ON': 6, 'GRAB_OFF': 9}),
    'GETUP_ATTACK_D': (42, {'HIT_1_ON': 12, 'HIT_1_OFF': 23}),
    'GETUP_ATTACK_U': (42, {'HIT_1_ON': 12, 'HIT_1_OFF': 23}),
    'LEDGE_ATTACK_QUICK_1': (7, {}), 'LEDGE_ATTACK_SLOW_1': (18, {}),
    'LEDGE_ATTACK_QUICK_2': (33, {'HIT_1_ON': 8, 'HIT_1_OFF': 16}),
    'LEDGE_ATTACK_SLOW_2': (24, {'HIT_1_ON': 10, 'HIT_1_OFF': 18}),
    'NSP_GROUND': (34, {'BALL_SHOW': 2, 'BALL_RELEASE': 12, 'BALL_HIDE': 13}),
    'NSP_AIR': (34, {'BALL_SHOW': 2, 'BALL_RELEASE': 12, 'BALL_HIDE': 13}),
    'USP_GROUND': (40, {'LAUNCH': 7, 'HIT_1_ON': 10, 'HIT_1_OFF': 26}),
    'USP_AIR': (40, {'LAUNCH': 7, 'HIT_1_ON': 10, 'HIT_1_OFF': 26}),
    'DSP_GROUND': (46, {'LAUNCH': 9, 'HIT_1_ON': 9, 'HIT_1_OFF': 25, 'BRAKE': 26}),
    'DSP_AIR': (46, {'LAUNCH': 9, 'HIT_1_ON': 9, 'HIT_1_OFF': 25, 'BRAKE': 26}),
    'FALL_SPECIAL': (20, {}), 'LANDING_SPECIAL': (12, {}),
    'TAUNT': (80, {'CELEBRATE': 24}), 'DASH': (24, {}), 'RUN_BRAKE': (20, {}),
    'TURN': (12, {'FACING_FLIP': 4}), 'TURN_RUN': (28, {'FACING_FLIP': 19}),
    'ENTRY': (50, {}), 'CSS': (96, {}), 'VICTORY': (96, {}), 'CLAP': (40, {}),
    'CROUCH': (8, {}), 'CROUCH_IDLE': (32, {}), 'CROUCH_END': (8, {}),
    'SHIELD_ON': (8, {}), 'SHIELD': (32, {}), 'SHIELD_OFF': (8, {}),
    'SHIELD_STUN': (12, {}), 'ROLL_F': (42, {}), 'ROLL_B': (42, {}),
}
SOURCE_MAP = {
    'JAB1': 'STIFF_ARM', 'JAB2': 'GROUND_ELBOW_ALT', 'JAB3': 'SHOULDER_CHARGE',
    'DASH_ATTACK': 'SHOULDER_CHARGE', 'UTILT': 'STIFF_ARM', 'DTILT': 'GROUND_ELBOW_ALT',
    'USMASH': 'CATCH_LEAP', 'DSMASH': 'GROUND_ELBOW_ALT', 'NAIR': 'TACKLE',
    'FAIR': 'SPEAR_TACKLE', 'BAIR': 'GROUND_ELBOW_ALT', 'UAIR': 'CATCH_LEAP',
    'DAIR': 'GROUND_DROP', 'THROW_F': 'THROW_BALL', 'THROW_B': 'THROW_BALL',
    'CATCH': 'STIFF_ARM', 'NSP_GROUND': 'THROW_BALL', 'NSP_AIR': 'THROW_BALL',
    'USP_GROUND': 'CATCH_LEAP', 'USP_AIR': 'CATCH_LEAP', 'DSP_GROUND': 'SPEAR_TACKLE',
    'DSP_AIR': 'SPEAR_TACKLE',
    'GETUP_ATTACK_D': 'GROUND_ELBOW_ALT', 'GETUP_ATTACK_U': 'GROUND_ELBOW_ALT',
    'LEDGE_ATTACK_QUICK_1': 'JUMP', 'LEDGE_ATTACK_SLOW_1': 'JUMP',
    'LEDGE_ATTACK_QUICK_2': 'STIFF_ARM', 'LEDGE_ATTACK_SLOW_2': 'TACKLE',
    **{slot: 'CATCH_LEAP' for slot in ('SHIELD_ON', 'SHIELD', 'SHIELD_OFF', 'SHIELD_STUN',
                                      'TAUNT', 'VICTORY', 'CLAP')},
    **{slot: 'SHOULDER_CHARGE' for slot in ('CROUCH', 'CROUCH_IDLE', 'CROUCH_END')},
    'ROLL_F': 'GROUND_DROP', 'ROLL_B': 'GROUND_DROP',
}


def source_for(slot: str) -> str:
    if slot in ('RUN', 'WALK', 'DASH', 'TURN_RUN'):
        return 'RUN'
    if slot.startswith('JUMP') or slot in ('FALL', 'FALL_SPECIAL', 'LANDING', 'LANDING_SPECIAL') or slot.startswith('LANDING_AIR'):
        return 'JUMP'
    if slot.startswith(('FTILT', 'FSMASH')):
        return 'STIFF_ARM' if slot.startswith('FTILT') else 'SHOULDER_CHARGE'
    return SOURCE_MAP.get(slot, 'IDLE')


def source_position(slot: str, tick: int, duration: int) -> float:
    """Source fraction, warped so authored impact/release matches its marker."""
    t = tick / duration
    if slot in ('SHIELD', 'SHIELD_STUN'):
        return .24
    if slot == 'SHIELD_ON':
        return t * .24
    if slot == 'SHIELD_OFF':
        return (1-t) * .24
    if slot == 'CROUCH_IDLE':
        return .324324324
    if slot == 'CROUCH':
        return t * .324324324
    if slot == 'CROUCH_END':
        return (1-t) * .324324324
    if slot in ('ROLL_F', 'ROLL_B'):
        return .50
    if slot in ('TAUNT', 'VICTORY'):
        return .35 * math.sin(math.pi*t) ** .5
    if slot == 'CLAP':
        return .25 + .04 * math.sin(4*math.pi*t)
    if slot == 'JUMP_SQUAT':
        return t * .18
    if slot.startswith('JUMP'):
        return .18 + t * .54
    if slot in ('FALL', 'FALL_SPECIAL'):
        return .58 + t * .12
    if slot in ('LANDING', 'LANDING_SPECIAL') or slot.startswith('LANDING_AIR'):
        return .72 + t * .28
    markers = TIMELINES[slot][1]
    if slot.startswith('USP_'):
        # Original interception clip: rise begins at source13%, both hands
        # meet the ball at35%. Keep those physical beats at named game ticks.
        knots = ((0, 0.), (markers['LAUNCH'], .13), (markers['HIT_1_ON'], .35),
                 (markers['HIT_1_OFF'], .65), (duration, 1.))
        for (a, av), (b, bv) in zip(knots, knots[1:]):
            if a <= tick <= b:
                return av + (bv - av) * (tick - a) / (b - a)
    anchor = markers.get('BALL_RELEASE', markers.get('THROW_RELEASE', markers.get('HIT_1_ON')))
    if anchor is not None:
        contact = .50 if slot.startswith(('NSP', 'THROW')) else .324324324 if slot == 'DASH_ATTACK' else .43
        if tick <= anchor:
            return (tick / anchor) * contact if anchor else contact
        return contact + ((tick - anchor) / (duration - anchor)) * (1 - contact)
    return t


def _pose_two_link(rig, upper_name, lower_name, end_name, target, pole, end_rotation=None):
    """Bake a tucked arm into original FK bones; leave no IK controller."""
    import bpy
    from mathutils import Matrix, Vector
    upper, lower, end = (rig.pose.bones[name] for name in (upper_name, lower_name, end_name))
    bpy.context.view_layer.update()
    start = upper.head.copy()
    length0 = (lower.bone.head_local - upper.bone.head_local).length
    length1 = (end.bone.head_local - lower.bone.head_local).length
    delta = Vector(target) - start
    if delta.length < 1e-6:
        return
    direction = delta.normalized()
    distance = min((length0 + length1)*.985,
                   max(abs(length0 - length1) + .002, delta.length))
    target = start + direction*distance
    along = (length0*length0 - length1*length1 + distance*distance)/(2*distance)
    height = math.sqrt(max(0., length0*length0 - along*along))
    bend = Vector(pole) - direction*Vector(pole).dot(direction)
    if bend.length < 1e-6:
        bend = direction.cross(Vector((1, 0, 0)))
    elbow = start + direction*along + bend.normalized()*height
    hand_rotation = end.matrix.to_quaternion() if end_rotation is None else end_rotation
    for bone, tip in ((upper, elbow), (lower, target)):
        bpy.context.view_layer.update()
        rest = bone.bone.matrix_local.to_quaternion()
        reference = rest @ Vector((0, 1, 0))
        rotation = reference.rotation_difference((tip - bone.head).normalized()) @ rest
        bone.matrix = Matrix.LocRotScale(bone.head, rotation, (1, 1, 1))
        bone.location = (0, 0, 0)
        bone.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    end.matrix = Matrix.LocRotScale(end.head, hand_rotation, (1, 1, 1))
    end.location, end.scale = (0, 0, 0), (1, 1, 1)
    bpy.context.view_layer.update()


def _shoulder_drive(rig, frame, markers):
    """Keep charge3p's planted driving legs; tuck arms and lead the shoulder."""
    import bpy
    from mathutils import Matrix, Vector
    on, off = markers['HIT_1_ON'], markers['HIT_1_OFF']
    weight = max(0., min(1., frame/on, (off + 8 - frame)/8))
    weight = weight*weight*(3 - 2*weight)
    if weight == 0:
        return ()
    spine = rig.pose.bones['spine']
    matrix = spine.matrix.copy()
    spine.matrix = (Matrix.Translation(matrix.translation) @
                    Matrix.Rotation(.22*weight, 4, 'X') @
                    matrix.to_quaternion().to_matrix().to_4x4())
    bpy.context.view_layer.update()
    for side, lateral, forward, height in (('R', -.20, -.12, -.12),
                                            ('L', .24, -.18, .02)):
        hand = rig.pose.bones['hand.' + side]
        tucked = spine.head + Vector((lateral, forward, height))
        target = hand.head.lerp(tucked, weight)
        _pose_two_link(rig, 'upper_arm.' + side, 'forearm.' + side, 'hand.' + side,
                       target, (-1 if side == 'R' else 1, .15, -.6))
    return ('spine', 'upper_arm.R', 'forearm.R', 'hand.R',
            'upper_arm.L', 'forearm.L', 'hand.L')


def _sample_knots(frame, knots):
    """Cubic time interpolation keeps the throwing hand moving through release."""
    from mathutils import Vector
    vector = isinstance(knots[0][1], (tuple, list))
    values = [(time, Vector(value) if vector else value) for time, value in knots]
    if frame <= values[0][0]:
        return values[0][1]
    if frame >= values[-1][0]:
        return values[-1][1]
    for index, ((a, va), (b, vb)) in enumerate(zip(values, values[1:])):
        if a <= frame <= b:
            before, after = values[max(0, index - 1)], values[min(len(values) - 1, index + 2)]
            tangent_a = (vb - before[1]) / (b - before[0])
            tangent_b = (after[1] - va) / (after[0] - a)
            t = (frame - a) / (b - a)
            return ((2*t**3 - 3*t*t + 1)*va + (t**3 - 2*t*t + t)*(b-a)*tangent_a +
                    (-2*t**3 + 3*t*t)*vb + (t**3 - t*t)*(b-a)*tangent_b)


def _world_rotation(bone, rotation):
    from mathutils import Matrix
    bone.matrix = Matrix.LocRotScale(bone.head, rotation, (1, 1, 1))
    bone.location, bone.scale = (0, 0, 0), (1, 1, 1)


def _blend_basis_to_idle(rig, idle, weight):
    from mathutils import Matrix
    if weight <= 0:
        return ()
    for bone in rig.pose.bones:
        location, rotation, _ = bone.matrix_basis.decompose()
        destination, target, _ = idle[bone.name].decompose()
        bone.matrix_basis = Matrix.LocRotScale(location.lerp(destination, weight), rotation.slerp(target, weight), (1, 1, 1))
    return tuple(rig.pose.bones.keys())


def _sidearm_pass(rig, frame, duration, idle, idle_world):
    """Quarterback load, hip-led whip and a real low extended hand release.

    Native hand-local grip is unchanged. At tick12 the desired visible ball
    center is authorZ400/(333.333*1.05), with no runtime spawn correction.
    All targets are solved into existing FK bones and then keyed.
    """
    import bpy
    from mathutils import Matrix, Vector
    pelvis, spine, head = (rig.pose.bones[name] for name in ('pelvis', 'spine', 'head'))
    drop = _sample_knots(frame, ((0, -.02), (4, -.08), (8, -.14), (12, -.12), (18, -.07), (26, -.03), (34, 0.)))
    hip_turn = _sample_knots(frame, ((0, 0.), (5, -.26), (8, -.12), (12, .30), (16, .30), (24, .10), (34, 0.)))
    shoulder_turn = _sample_knots(frame, ((0, 0.), (5, -.60), (8, -.40), (12, .45), (16, .72), (24, .20), (34, 0.)))
    pitch = _sample_knots(frame, ((0, .04), (5, .06), (9, .13), (12, .20), (18, .14), (34, 0.)))
    rest = pelvis.bone.matrix_local
    pelvis.matrix = Matrix.LocRotScale(rest.translation + Vector((0, -.025, drop)),
        (Matrix.Rotation(hip_turn, 3, 'Z') @ Matrix.Rotation(.035, 3, 'X') @ rest.to_3x3()).to_quaternion(), (1, 1, 1))
    pelvis.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    _world_rotation(spine, (Matrix.Rotation(shoulder_turn, 3, 'Z') @ Matrix.Rotation(pitch, 3, 'X') @
                           Matrix.Rotation(-.10, 3, 'Y') @ spine.bone.matrix_local.to_3x3()).to_quaternion())
    bpy.context.view_layer.update()
    _world_rotation(head, (Matrix.Rotation(.04*math.sin(frame*.3), 3, 'Z') @ Matrix.Rotation(.11, 3, 'X') @
                          head.bone.matrix_local.to_3x3()).to_quaternion())
    # A braced lead foot and flexed trailing leg carry the hip turn.
    step = min(1., frame / 9)
    for side, lateral, forward in (('L', -.02, -.22*step), ('R', -.015, .10)):
        reference = idle_world['foot.'+side]
        target = reference.translation + Vector((lateral, forward, 0))
        if rig.animation_data.action.get('blitz_slot') == 'NSP_AIR':
            target.z = pelvis.head.z - (.65 if side == 'L' else .85)
            target.y += .10 if side == 'L' else .12
        _pose_two_link(rig, 'thigh.'+side, 'shin.'+side, 'foot.'+side, target,
                       (.15 if side == 'L' else -.15, -1, 0),
                       reference.to_quaternion())
    grip_target = _sample_knots(frame, ((0, (-.34, -.10, 1.13)), (3, (-.37, .20, 1.56)),
        (6, (-.40, .38, 1.70)), (8, (-.38, .14, 1.48)), (10, (-.30, -.34, 1.28)),
        (12, (-.22, -.7142857143, 1.1428571429)), (15, (.14, -.80, 1.11)),
        (20, (.25, -.38, 1.10)), (27, (-.25, -.13, 1.12)), (34, (-.37, .02, 1.00))))
    hand_pitch = _sample_knots(frame, ((0, -.20), (5, -.80), (8, -.55), (12, 0.), (16, .40), (25, .08), (34, 0.)))
    hand_yaw = _sample_knots(frame, ((0, .10), (6, .35), (10, .10), (12, 0.), (17, -.30), (34, 0.)))
    hand_roll = _sample_knots(frame, ((0, -.2), (6, -.45), (10, -1.2), (12, -math.pi/2), (18, -1.4), (34, -.2)))
    native_axes = (Matrix.Rotation(hand_yaw, 3, 'Z') @ Matrix.Rotation(hand_pitch, 3, 'X') @
                   Matrix.Rotation(-math.pi/2, 3, 'Z') @ Matrix.Rotation(hand_roll, 3, 'X'))
    hand_rotation = (native_axes @ Matrix.Rotation(-math.pi/2, 3, 'Z')).to_quaternion()
    hand_target = grip_target - native_axes @ Vector((45*.003, 0, 20*.003))
    _pose_two_link(rig, 'upper_arm.R', 'forearm.R', 'hand.R', hand_target,
                   (-1, .50 if frame < 8 else -.15, .25), hand_rotation)
    left_target = _sample_knots(frame, ((0, (.25, -.18, 1.17)), (5, (.23, -.12, 1.28)),
        (10, (.23, -.20, 1.16)), (15, (.30, .01, 1.10)), (25, (.26, -.12, 1.10)), (34, (.34, -.02, 1.0))))
    _pose_two_link(rig, 'upper_arm.L', 'forearm.L', 'hand.L', left_target, (1, .1, -.4))
    changed = ('pelvis', 'spine', 'head', 'thigh.L', 'shin.L', 'foot.L', 'thigh.R', 'shin.R', 'foot.R',
               'upper_arm.R', 'forearm.R', 'hand.R', 'upper_arm.L', 'forearm.L', 'hand.L')
    # The first and last poses meet the saved readiness stance without a snap.
    blend = max(0., 1-frame/2, (frame-(duration-6))/6)
    blend = min(1., blend)
    return _blend_basis_to_idle(rig, idle, blend*blend*(3-2*blend)) or changed


def _catch_pop(rig, frame, markers):
    """Load down, reach with one arm first, then snap the catch into recoil."""
    import bpy
    from mathutils import Matrix, Vector
    launch, contact = markers['LAUNCH'], markers['HIT_1_ON']
    anticipation = max(0., math.sin(math.pi*frame/launch)) if frame <= launch else 0.
    reach = max(0., 1-abs(frame-contact)/7)
    recoil = max(0., 1-abs(frame-(contact+3))/5)
    pelvis, spine = rig.pose.bones['pelvis'], rig.pose.bones['spine']
    pelvis.location += pelvis.bone.matrix_local.to_quaternion().inverted() @ Vector((0, 0, -.13*anticipation))
    bpy.context.view_layer.update()
    rotation = (Matrix.Rotation(.15*anticipation-.15*reach+.20*recoil, 3, 'X') @
                Matrix.Rotation(.12*anticipation-.14*reach+.18*recoil, 3, 'Z') @ spine.matrix.to_3x3())
    _world_rotation(spine, rotation.to_quaternion())
    bpy.context.view_layer.update()
    for side, lateral, lead in (('L', .14, .06), ('R', -.14, -.05)):
        hand = rig.pose.bones['hand.'+side]
        target = hand.head.copy()
        target += Vector((lateral*.25*reach, -.075*reach, lead*reach-.06*recoil))
        _pose_two_link(rig, 'upper_arm.'+side, 'forearm.'+side, 'hand.'+side,
                       target, (-1 if side == 'R' else 1, -.15, -.2))
    # Launch extends one leg; the other folds to keep the airborne silhouette asymmetric.
    extension = max(0., 1-abs(frame-(launch+1))/4)
    for side, vertical, forward in (('L', -.10, -.04), ('R', .11, .10)):
        foot = rig.pose.bones['foot.'+side]
        target = foot.head + Vector((0, forward*extension, vertical*extension))
        _pose_two_link(rig, 'thigh.'+side, 'shin.'+side, 'foot.'+side, target,
                       (.1 if side == 'L' else -.1, -1, .1), foot.matrix.to_quaternion())
    return ('pelvis', 'spine', 'upper_arm.L', 'forearm.L', 'hand.L', 'upper_arm.R', 'forearm.R', 'hand.R',
            'thigh.L', 'shin.L', 'foot.L', 'thigh.R', 'shin.R', 'foot.R')


def _ready_idle(rig, frame, duration):
    """Subtle weight shift with bent, ready arms instead of a straight hang."""
    import bpy
    from mathutils import Matrix, Vector
    phase = 2*math.pi*frame/duration
    feet = {side: (rig.pose.bones['foot.'+side].head.copy(), rig.pose.bones['foot.'+side].matrix.to_quaternion())
            for side in ('L', 'R')}
    pelvis, spine = rig.pose.bones['pelvis'], rig.pose.bones['spine']
    pelvis.location += pelvis.bone.matrix_local.to_quaternion().inverted() @ Vector((.008*math.sin(phase), 0, -.035-.006*math.sin(phase)))
    bpy.context.view_layer.update()
    _world_rotation(spine, (Matrix.Rotation(.045*math.sin(phase), 3, 'Z') @
                           Matrix.Rotation(.065, 3, 'X') @ spine.matrix.to_3x3()).to_quaternion())
    bpy.context.view_layer.update()
    for side, sign in (('L', 1), ('R', -1)):
        hand = rig.pose.bones['hand.'+side]
        target = hand.head + Vector((-.025*sign, -.14, .17+.008*sign*math.sin(phase)))
        _pose_two_link(rig, 'upper_arm.'+side, 'forearm.'+side, 'hand.'+side, target, (sign, .15, -.4))
        target, rotation = feet[side]
        _pose_two_link(rig, 'thigh.'+side, 'shin.'+side, 'foot.'+side, target, (.1*sign, -1, 0), rotation)
    return ('pelvis', 'spine', 'upper_arm.L', 'forearm.L', 'hand.L', 'upper_arm.R', 'forearm.R', 'hand.R',
            'thigh.L', 'shin.L', 'foot.L', 'thigh.R', 'shin.R', 'foot.R')


def _jump_settle(rig, slot, frame, duration, idle):
    """Reduce added visual root rise and meet the readiness pose at landing."""
    from mathutils import Vector
    pelvis = rig.pose.bones['pelvis']
    rest = pelvis.bone.matrix_local.to_quaternion()
    offset = rest @ pelvis.location
    offset.z *= .55
    pelvis.location = rest.inverted() @ offset
    weight = max(0., 1-frame/2) if slot == 'JUMP_SQUAT' else max(0., (frame-(duration-5))/5) if slot == 'LANDING' else 0.
    weight = min(1., weight)
    return _blend_basis_to_idle(rig, idle, weight*weight*(3-2*weight)) or ('pelvis',)


def create_actions(rig=None, replace=False, slots=None):
    """Create requested Actions without saving; defaults to the Phase 1 gate."""
    import bpy
    from mathutils import Matrix, Euler, Vector
    from scripts.blitz_humanoid.profile import load_profile
    rig = rig or bpy.data.objects['HumanoidRig']
    slots = tuple(slots) if slots is not None else PHASE1_SLOTS
    if set(slots) - set(SLOTS):
        raise ValueError('Unknown Blitz Action slots')
    profile = load_profile(ROOT / 'extra_characters/Blitz/profile.json')
    if set(rig.data.bones.keys()) != {j['name'] for j in profile['joints']}:
        raise ValueError('Blitz requires the exact unchanged native 26-joint rig')
    immutable = {profile['joints'][i]['name'] for i in profile['authoring']['immutable_joints']}
    translation = {profile['joints'][i]['name'] for i in profile['authoring']['translation_joints']}
    rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
    missing = {f'SOURCE_{source_for(slot)}' for slot in slots} - set(bpy.data.actions.keys())
    if missing:
        raise ValueError('Missing retargeted player clips: ' + ', '.join(sorted(missing)))
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = 60, 1
    rig.animation_data_create()
    # Existing authored idle is a stable entry/exit pose; source references stay immutable.
    prior_action, prior_frame = rig.animation_data.action, scene.frame_current
    idle_action = bpy.data.actions.get(PREFIX + 'IDLE') or bpy.data.actions.get('SOURCE_IDLE')
    rig.animation_data.action = idle_action
    if idle_action.slots:
        rig.animation_data.action_slot = idle_action.slots[0]
    scene.frame_set(0)
    bpy.context.view_layer.update()
    idle_basis = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
    idle_world = {bone.name: bone.matrix.copy() for bone in rig.pose.bones}
    rig.animation_data.action = prior_action
    scene.frame_set(prior_frame)
    manifest = {}
    visibility = {o: (o.hide_get(), o.hide_viewport) for o in scene.objects if o.type == 'MESH'}
    try:
        for obj in visibility:
            obj.hide_set(True)
            obj.hide_viewport = True
        for slot in slots:
            name = PREFIX + slot
            existing = bpy.data.actions.get(name)
            if existing and not replace:
                raise ValueError('Action already exists: ' + name)
            source = bpy.data.actions['SOURCE_' + source_for(slot)]
            duration, markers = TIMELINES[slot]
            begin, finish = map(float, source.frame_range)
            if finish <= begin:
                raise ValueError('Source Action has no motion range: ' + source.name)
            rig.animation_data.action = source
            if source.slots:
                rig.animation_data.action_slot = source.slots[0]
            source_mode = source.get('rotation_mode')
            if source_mode is None:
                if source.is_action_legacy:
                    curves = source.fcurves
                else:
                    curves = [curve for layer in source.layers for strip in layer.strips
                              for bag in strip.channelbags for curve in bag.fcurves]
                source_mode = ('QUATERNION' if any(curve.data_path.endswith('.rotation_quaternion')
                                                  for curve in curves) else 'XYZ')
            if source_mode not in ('QUATERNION', 'XYZ'):
                raise ValueError('Source Actions must use baked XYZ or quaternion bone channels')
            for bone in rig.pose.bones:
                bone.rotation_mode = source_mode
            poses = []
            for frame in range(duration + 1):
                sample = begin + source_position(slot, frame, duration) * (finish - begin)
                scene.frame_set(math.floor(sample), subframe=sample % 1)
                bpy.context.view_layer.update()
                poses.append({b.name: b.matrix_basis.copy() for b in rig.pose.bones})
            if slot in LOOPS:
                poses[-1] = {name: value.copy() for name, value in poses[0].items()}
            rig.animation_data.action = None
            for bone in rig.pose.bones:
                bone.rotation_mode = 'XYZ'
            if existing:
                bpy.data.actions.remove(existing)
            action = bpy.data.actions.new(name)
            action.use_fake_user = True
            action['blitz_slot'] = slot
            action['source_action'] = source.name
            action['authoring_note'] = 'NFL Blitz player choreography retargeted to native FK; editable 60 FPS keys and named event markers. Builds export saved Actions without regenerating poses.'
            rig.animation_data.action = action
            previous = {}
            for frame, pose in enumerate(poses):
                scene.frame_set(frame)
                for joint in profile['joints']:
                    bone = rig.pose.bones[joint['name']]
                    if bone.name in immutable:
                        bone.matrix_basis = Matrix.Identity(4)
                        continue
                    bone.matrix_basis = pose[bone.name]
                    position, rotation, _ = bone.matrix_basis.decompose()
                    angles = rotation.to_euler('XYZ', previous[bone.name]) if bone.name in previous else rotation.to_euler('XYZ')
                    # A walking stride uses the player's run with less arm/leg
                    # swing; all rest-space scales and hidden roots stay native.
                    if slot == 'WALK' and bone.name.startswith(('upper_arm', 'forearm', 'thigh', 'shin')):
                        angles = Euler(tuple(v * .60 for v in angles), 'XYZ')
                    bone.rotation_euler = angles
                    previous[bone.name] = angles.copy()
                    bone.scale = (1, 1, 1)
                    bone.location = position if bone.name in translation else (0, 0, 0)
                    bone.keyframe_insert('rotation_euler', frame=frame, group=bone.name)
                    if bone.name in translation:
                        bone.keyframe_insert('location', frame=frame, group=bone.name)
                bpy.context.view_layer.update()
                if slot == 'DASH_ATTACK':
                    for name in _shoulder_drive(rig, frame, markers):
                        bone = rig.pose.bones[name]
                        angles = bone.matrix_basis.to_euler('XYZ', previous[name])
                        bone.rotation_euler = angles
                        previous[name] = angles.copy()
                        bone.keyframe_insert('rotation_euler', frame=frame, group=name)
                changed = (_sidearm_pass(rig, frame, duration, idle_basis, idle_world) if slot.startswith('NSP_') else
                           _catch_pop(rig, frame, markers) if slot.startswith('USP_') else
                           _ready_idle(rig, frame, duration) if slot == 'IDLE' else
                           _jump_settle(rig, slot, frame, duration, idle_basis) if slot.startswith('JUMP') or slot == 'LANDING' else ())
                for name in changed:
                    if name in immutable:
                        continue
                    bone = rig.pose.bones[name]
                    angles = (bone.matrix_basis.to_euler('XYZ', previous[name]) if name in previous else
                              bone.matrix_basis.to_euler('XYZ'))
                    bone.rotation_euler = angles
                    previous[name] = angles.copy()
                    bone.keyframe_insert('rotation_euler', frame=frame, group=name)
                    if name in translation:
                        bone.keyframe_insert('location', frame=frame, group=name)
                if slot.startswith(('SHIELD', 'TAUNT', 'VICTORY', 'CLAP')):
                    # Catch/celebration arms keep source timing, while guard
                    # and menu poses stay planted in native gameplay space.
                    pelvis = rig.pose.bones['pelvis']
                    pelvis.location = (0, 0, 0)
                    pelvis.keyframe_insert('location', frame=frame, group='pelvis')
                if slot in ('ROLL_F', 'ROLL_B'):
                    pelvis = rig.pose.bones['pelvis']
                    matrix = pelvis.matrix.copy()
                    angle = (1 if slot == 'ROLL_F' else -1) * 2*math.pi*frame/duration
                    pelvis.matrix = (Matrix.Translation(matrix.translation) @
                        Matrix.Rotation(angle, 4, 'X') @
                        matrix.to_quaternion().to_matrix().to_4x4())
                    angles = pelvis.matrix_basis.to_euler('XYZ', previous['pelvis'])
                    pelvis.rotation_euler = angles
                    previous['pelvis'] = angles.copy()
                    pelvis.keyframe_insert('rotation_euler', frame=frame, group='pelvis')
                bpy.context.view_layer.update()
            for marker, frame in markers.items():
                action.pose_markers.new(marker).frame = frame
            for layer in action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        for curve in bag.fcurves:
                            for key in curve.keyframe_points:
                                key.interpolation = 'LINEAR'
            manifest[slot] = {'action': name, 'loop': slot in LOOPS, 'duration': duration,
                              'markers': markers, 'source_action': source.name}
            if slot == 'IDLE':
                scene.frame_set(0)
                bpy.context.view_layer.update()
                idle_basis = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
                idle_world = {bone.name: bone.matrix.copy() for bone in rig.pose.bones}
        if any(rest[b.name] != b.matrix_local for b in rig.data.bones):
            raise AssertionError('Blitz authoring changed the native rest skeleton')
        idle = bpy.data.actions.get(PREFIX + 'IDLE')
        if idle:
            rig.animation_data.action = idle
            if idle.slots:
                rig.animation_data.action_slot = idle.slots[0]
        scene.frame_start, scene.frame_end = 0, TIMELINES['IDLE'][0]
        scene.frame_set(0)
        return manifest
    finally:
        for obj, (hidden, viewport) in visibility.items():
            obj.hide_viewport = viewport
            obj.hide_set(hidden)
