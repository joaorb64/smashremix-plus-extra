"""Author Skellington's editable first-pass choreography on the native FK rig.

One-time authoring only. Builds read the saved Actions. The public
``create_actions(rig=None, replace=False)`` function does not save the scene;
the CLI writes a fresh candidate and refuses to overwrite its input.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.skellington_humanoid.profile import load_profile
from scripts.skellington_humanoid.export_animation import export_action

PREFIX = 'SKELLINGTON_'
LOOPS = {'IDLE', 'WALK', 'RUN'}
TIMELINES = {
    'IDLE': (80, {}), 'TAUNT': (90, {'GESTURE': 32}),
    'WALK': (44, {'STEP_LEFT': 0, 'STEP_RIGHT': 22}),
    'RUN': (32, {'RUN_STEP_LEFT': 0, 'RUN_STEP_RIGHT': 16}),
    'DASH': (29, {'RUN_JOIN': 16}), 'RUN_BRAKE': (30, {}),
    'TURN': (12, {'FACING_FLIP': 4}), 'TURN_RUN': (28, {'FACING_FLIP': 19}),
    'JUMP_SQUAT': (4, {'TAKEOFF': 4}), 'JUMP': (35, {}), 'JUMP_BACK': (40, {}),
    'JUMP_AERIAL': (50, {}), 'JUMP_AERIAL_BACK': (35, {}),
    'FALL': (16, {}), 'LANDING': (11, {}),
    'NSP_GROUND': (36, {'HEAD_TAKE': 6, 'HEAD_RELEASE': 14, 'HEAD_RETURN': 15}),
    'NSP_AIR': (36, {'HEAD_TAKE': 6, 'HEAD_RELEASE': 14, 'HEAD_RETURN': 15}),
    'USP_GROUND': (38, {'LAUNCH': 8, 'HIT_1_ON': 8, 'HIT_1_OFF': 23}),
    'USP_AIR': (38, {'LAUNCH': 8, 'HIT_1_ON': 8, 'HIT_1_OFF': 23}),
    'DSP_GROUND': (48, {'SCARE_ON': 15, 'HIT_1_ON': 15, 'HIT_1_OFF': 23, 'SCARE_OFF': 30}),
    'DSP_AIR': (48, {'SCARE_ON': 15, 'HIT_1_ON': 15, 'HIT_1_OFF': 23, 'SCARE_OFF': 30}),
    'THROW_F': (48, {'THROW_RELEASE': 26}),
    'JAB1': (20, {'HIT_1_ON': 5, 'HIT_1_OFF': 9, 'CHAIN_OPEN': 10}),
    'JAB2': (22, {'HIT_1_ON': 6, 'HIT_1_OFF': 10, 'CHAIN_OPEN': 11}),
    'JAB3': (30, {'HIT_1_ON': 9, 'HIT_1_OFF': 14}),
    'DASH_ATTACK': (32, {'HIT_1_ON': 8, 'HIT_1_OFF': 15}),
    'FTILT_HIGH': (28, {'HIT_1_ON': 8, 'HIT_1_OFF': 13}),
    'FTILT_MID_HIGH': (28, {'HIT_1_ON': 8, 'HIT_1_OFF': 13}),
    'FTILT': (28, {'HIT_1_ON': 8, 'HIT_1_OFF': 13}),
    'FTILT_MID_LOW': (28, {'HIT_1_ON': 8, 'HIT_1_OFF': 13}),
    'FTILT_LOW': (28, {'HIT_1_ON': 8, 'HIT_1_OFF': 13}),
    'UTILT': (30, {'HIT_1_ON': 8, 'HIT_1_OFF': 15}),
    'DTILT': (26, {'HIT_1_ON': 7, 'HIT_1_OFF': 13}),
    'FSMASH_HIGH': (44, {'HIT_1_ON': 16, 'HIT_1_OFF': 22}),
    'FSMASH': (44, {'HIT_1_ON': 16, 'HIT_1_OFF': 22}),
    'FSMASH_LOW': (44, {'HIT_1_ON': 16, 'HIT_1_OFF': 22}),
    'USMASH': (42, {'HIT_1_ON': 13, 'HIT_1_OFF': 21}),
    'DSMASH': (46, {'HIT_1_ON': 14, 'HIT_1_OFF': 22}),
    'NAIR': (38, {'HIT_1_ON': 7, 'HIT_1_OFF': 23, 'LANDING_ON': 3, 'LANDING_OFF': 29}),
    'FAIR': (40, {'HIT_1_ON': 11, 'HIT_1_OFF': 19, 'LANDING_ON': 4, 'LANDING_OFF': 31}),
    'BAIR': (36, {'HIT_1_ON': 8, 'HIT_1_OFF': 16, 'LANDING_ON': 3, 'LANDING_OFF': 27}),
    'UAIR': (36, {'HIT_1_ON': 7, 'HIT_1_OFF': 17, 'LANDING_ON': 3, 'LANDING_OFF': 27}),
    'DAIR': (42, {'HIT_1_ON': 12, 'HIT_1_OFF': 22, 'LANDING_ON': 4, 'LANDING_OFF': 33}),
    **{f'LANDING_AIR_{s}': (12, {}) for s in 'NFBUD'},
}


def smooth(t):
    t = max(0., min(1., t))
    return t * t * (3. - 2. * t)


def copy_pose(rig):
    return {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}


def apply_pose(rig, pose):
    for name, value in pose.items():
        rig.pose.bones[name].matrix_basis = value
    bpy.context.view_layer.update()


def blend_pose(a, b, t):
    result = {}
    for name in a:
        p, q, s = a[name].decompose()
        p1, q1, s1 = b[name].decompose()
        result[name] = Matrix.LocRotScale(p.lerp(p1, t), q.slerp(q1, t), s.lerp(s1, t))
    return result


def solve_chain(rig, upper_name, lower_name, end_name, target, pole):
    """Bake analytic two-link posing into the original bones, without controls."""
    upper, lower, end = [rig.pose.bones[n] for n in (upper_name, lower_name, end_name)]
    bpy.context.view_layer.update()
    start = upper.head.copy()
    length0 = (lower.bone.head_local - upper.bone.head_local).length
    length1 = (end.bone.head_local - lower.bone.head_local).length
    delta = Vector(target) - start
    if delta.length < 1e-6:
        delta = Vector((0, 0, -1))
    distance = min((length0 + length1) * .985, max(abs(length0 - length1) + .002, delta.length))
    direction = delta.normalized()
    target = start + direction * distance
    along = (length0 ** 2 - length1 ** 2 + distance ** 2) / (2 * distance)
    height = math.sqrt(max(0., length0 ** 2 - along ** 2))
    bend = Vector(pole) - direction * Vector(pole).dot(direction)
    if bend.length < .0001:
        bend = direction.cross(Vector((1, 0, 0)))
    elbow = start + direction * along + bend.normalized() * height
    for bone, tip in ((upper, elbow), (lower, target)):
        bpy.context.view_layer.update()
        rest = bone.bone.matrix_local.to_quaternion()
        reference = rest @ Vector((0, 1, 0))
        rotation = reference.rotation_difference((tip - bone.head).normalized()) @ rest
        bone.matrix = Matrix.LocRotScale(bone.head, rotation, (1, 1, 1))
        bone.location = (0, 0, 0)
        bone.scale = (1, 1, 1)
    bpy.context.view_layer.update()


def orient_hand(rig, side, fingers=(0, -.25, -1), palm=None):
    palm = palm or ((-1, 0, 0) if side == 'L' else (1, 0, 0))
    y = Vector(fingers).normalized()
    z = -Vector(palm)
    z = z - y * z.dot(y)
    if z.length < .0001:
        z = Vector((0, 1, 0)) - y * y.y
    z.normalize()
    x = y.cross(z).normalized()
    rotation = Matrix((x, y, z)).transposed().to_quaternion()
    hand = rig.pose.bones['hand.' + side]
    hand.matrix = Matrix.LocRotScale(hand.head, rotation, (1, 1, 1))
    hand.location = (0, 0, 0)
    hand.scale = (1, 1, 1)
    bpy.context.view_layer.update()


class Choreography:
    def __init__(self, rig):
        self.rig = rig
        self.rest = {b.name: Matrix.Identity(4) for b in rig.pose.bones}
        apply_pose(rig, self.rest)
        self.feet = {s: rig.pose.bones['foot.' + s].head.copy() for s in 'LR'}
        self.foot_rot = {s: rig.pose.bones['foot.' + s].matrix.to_quaternion() for s in 'LR'}
        self.head = rig.pose.bones['head'].head.copy()

    def arm(self, side, target, fingers=(0, -.2, -1), palm=None):
        sign = 1 if side == 'L' else -1
        solve_chain(self.rig, 'upper_arm.' + side, 'forearm.' + side, 'hand.' + side,
                    target, (sign, .05, -.4))
        orient_hand(self.rig, side, fingers, palm)

    def leg(self, side, target, backward=False):
        solve_chain(self.rig, 'thigh.' + side, 'shin.' + side, 'foot.' + side,
                    target, (0, 1 if backward else -1, .04))
        foot = self.rig.pose.bones['foot.' + side]
        foot.matrix = Matrix.LocRotScale(foot.head, self.foot_rot[side], (1, 1, 1))
        foot.location = (0, 0, 0)
        foot.scale = (1, 1, 1)
        bpy.context.view_layer.update()

    def stance(self, crouch=0., lean=.025, air=False, yaw=0.):
        apply_pose(self.rig, self.rest)
        self.rig.pose.bones['pelvis'].location.y = -crouch
        self.rig.pose.bones['spine'].rotation_euler.x = lean
        self.rig.pose.bones['neck'].rotation_euler.x = -lean * .35
        self.rig.pose.bones['head'].rotation_euler.z = .055
        bpy.context.view_layer.update()
        for s in 'LR':
            sign = 1 if s == 'L' else -1
            target = self.feet[s] + Vector((sign * .025, -.07 if s == 'L' else .07, .16 if air else 0))
            if air:
                target.y += .12 if s == 'L' else -.10
            self.leg(s, target)
            self.arm(s, (sign * .40, -.055, 1.055 + (.1 if air else 0)))
        pose = copy_pose(self.rig)
        return self.yaw(pose, yaw) if yaw else pose

    def yaw(self, pose, angle):
        apply_pose(self.rig, pose)
        pelvis = self.rig.pose.bones['pelvis']
        matrix = pelvis.matrix.copy()
        pelvis.matrix = (Matrix.Translation(matrix.translation) @ Matrix.Rotation(angle, 4, 'Z')
                         @ matrix.to_quaternion().to_matrix().to_4x4())
        bpy.context.view_layer.update()
        return copy_pose(self.rig)

    def idle(self, t=0.):
        self.stance(crouch=.012 * (1 - math.cos(2 * math.pi * t)), lean=.03)
        self.rig.pose.bones['spine'].rotation_euler.z = .015 * math.sin(2 * math.pi * t)
        self.rig.pose.bones['head'].rotation_euler.z = .055 + .025 * math.sin(2 * math.pi * t)
        return copy_pose(self.rig)

    def gait(self, t, run=False):
        phase = t * 2 * math.pi
        self.stance(crouch=(.075 if run else .025) * (.5 - .5 * math.cos(2 * phase)),
                    lean=.20 if run else .065)
        for side in 'LR':
            p = phase + (math.pi if side == 'R' else 0)
            sign = 1 if side == 'L' else -1
            target = self.feet[side] + Vector((sign * .015, -( .34 if run else .20) * math.cos(p),
                                              (.24 if run else .11) * max(0, math.sin(p))))
            self.leg(side, target)
            self.arm(side, (sign * (.44 if run else .39), (.31 if run else .18) * math.cos(p),
                            1.17 if run else 1.05), fingers=(0, -.3, -1))
        self.rig.pose.bones['spine'].rotation_euler.y = .075 * math.sin(phase)
        self.rig.pose.bones['head'].rotation_euler.z = .035
        return copy_pose(self.rig)

    def squat(self):
        self.stance(crouch=.22, lean=.20)
        self.arm('R', (-.46, .16, 1.04))
        self.arm('L', (.46, .16, 1.04))
        return copy_pose(self.rig)

    def jump(self, tuck=.3):
        self.stance(crouch=.04, lean=-.035, air=True)
        for s in 'LR':
            sign = 1 if s == 'L' else -1
            self.leg(s, self.feet[s] + Vector((sign * .02, .09 * sign, .15 + tuck * .35)))
            self.arm(s, (sign * .47, -.12, 1.37 + tuck * .18), fingers=(sign * .2, -.3, -.9))
        return copy_pose(self.rig)

    def toss(self, phase, air=False):
        self.stance(air=air, lean=.04)
        if phase == 'take':
            target = self.head + Vector((-.08, -.04, .24))
            self.arm('R', target)
            self.arm('L', (.42, -.25, 1.28), fingers=(-.3, -.2, -.9))
        elif phase == 'cock':
            self.rig.pose.bones['spine'].rotation_euler.y = -.20
            self.arm('R', (-.40, .12, 1.93))
            self.arm('L', (.48, -.16, 1.30))
        else:
            self.rig.pose.bones['spine'].rotation_euler.x = .20
            self.rig.pose.bones['spine'].rotation_euler.y = .20
            self.arm('R', (-.19, -.63, 1.60 if phase == 'release' else 1.43),
                     fingers=(0, -1, .15), palm=(1, 0, 0))
            self.arm('L', (.48, .06, 1.18))
        if phase in ('take', 'cock'):
            # The reusable head was fitted below the hand in its rest basis.
            # Grip its crown with fingers down, keeping its face forward rather
            # than showing the blank back of the skull throughout the windup.
            hand = self.rig.pose.bones['hand.R']
            hand.matrix = Matrix.LocRotScale(hand.head, hand.bone.matrix_local.to_quaternion(), (1, 1, 1))
            hand.location = (0, 0, 0)
            hand.scale = (1, 1, 1)
            bpy.context.view_layer.update()
        return copy_pose(self.rig)

    def burst(self, phase, air=False):
        if phase == 'wind':
            return self.squat() if not air else self.jump(.8)
        self.stance(air=True, lean=-.08)
        self.arm('R', (-.35, -.05, 2.12), fingers=(0, -.1, 1), palm=(1, 0, 0))
        self.arm('L', (.38, .05, 1.95), fingers=(.2, 0, 1), palm=(-1, 0, 0))
        if phase == 'rise':
            self.leg('R', self.feet['R'] + Vector((-.04, .20, .44)))
            self.leg('L', self.feet['L'] + Vector((.04, -.08, .12)))
        self.rig.pose.bones['head'].rotation_euler.x = -.12
        return copy_pose(self.rig)

    def fright(self, phase, air=False):
        lean = -.09 if phase == 'wind' else .42
        self.stance(crouch=.10 if phase == 'wind' else .16, lean=lean, air=air)
        for s in 'LR':
            sign = 1 if s == 'L' else -1
            if phase == 'wind':
                self.arm(s, (sign * .37, -.08, 1.48), fingers=(sign * .2, -.2, .9))
            else:
                self.arm(s, (sign * .56, -.30, 1.43), fingers=(sign * .45, -.8, .25),
                         palm=(0, -1, .1))
        self.rig.pose.bones['head'].rotation_euler.x = -.08
        return copy_pose(self.rig)

    def throw(self, release=False):
        self.stance(crouch=.12, lean=.18 if release else .05)
        for s in 'LR':
            sign = 1 if s == 'L' else -1
            self.arm(s, (sign * (.42 if release else .16), -.64 if release else -.46,
                         1.46 if release else 1.33), fingers=(0, -1, .1), palm=(sign, 0, 0))
        return copy_pose(self.rig)

    def strike(self, slot, phase, air=False):
        down = slot in ('DTILT', 'DSMASH')
        wind = phase == 'wind'
        follow = phase == 'follow'
        self.stance(crouch=.27 if down else .07, lean=-.09 if wind else .16, air=air)
        for s in 'LR':
            sign = 1 if s == 'L' else -1
            self.arm(s, (sign * .34, -.19, 1.42), fingers=(0, -.65, .75), palm=(sign, 0, 0))
        side = 'L' if slot in ('JAB2', 'BAIR') else 'R'
        sign = 1 if side == 'L' else -1
        kicking = slot.startswith(('FTILT', 'FSMASH')) or slot in ('JAB3', 'DTILT', 'DSMASH', 'FAIR', 'BAIR', 'UAIR', 'DAIR')
        if kicking:
            front = 1 if slot == 'BAIR' else -1
            height = {'FTILT_HIGH': 1.47, 'FTILT_MID_HIGH': 1.30, 'FTILT': 1.13,
                      'FTILT_MID_LOW': .91, 'FTILT_LOW': .69, 'FSMASH_HIGH': 1.46,
                      'FSMASH': 1.15, 'FSMASH_LOW': .79, 'DTILT': .23, 'DSMASH': .29,
                      'FAIR': 1.24, 'BAIR': 1.16, 'UAIR': 2.03, 'DAIR': .37,
                      'JAB3': 1.11}[slot]
            if wind:
                target = (sign * .17, .18 * -front, .57 if not air else .82)
            else:
                target = (sign * .18, front * (.69 if not follow else .75), height)
                if slot == 'UAIR':
                    target = (sign * .15, -.13, height)
                elif slot == 'DAIR':
                    target = (sign * .12, -.17, height)
            self.leg(side, target, backward=slot == 'BAIR')
            self.rig.pose.bones['spine'].rotation_euler.y = -.14 if wind else .18
            other = 'L' if side == 'R' else 'R'
            if air:
                self.leg(other, self.feet[other] + Vector((0, .15, .48)))
            self.arm(side, (sign * .52, .16, 1.20), fingers=(0, -.4, -.9))
        else:
            height = 2.10 if slot in ('UTILT', 'USMASH') else 1.43
            target = (sign * .42, .10, 1.26) if wind else (sign * .16, -.63, height)
            if slot in ('UTILT', 'USMASH') and not wind:
                target = (sign * .19, -.16, height)
            self.arm(side, target, fingers=(0, -.9, .3 if height < 2 else 1), palm=(sign, 0, 0))
            if slot == 'USMASH' and not wind:
                self.arm('L', (.22, -.08, 1.92), fingers=(0, -.2, 1), palm=(-1, 0, 0))
            if slot == 'NAIR':
                self.arm('L', (.55, .24 if not wind else -.2, 1.48), fingers=(.6, .6, .2))
                self.leg('R', (-.25, -.31, .61))
                self.leg('L', (.24, .29, .77))
            if slot == 'DASH_ATTACK':
                self.leg('R', self.feet['R'] + Vector((-.03, -.28, .42)))
                self.rig.pose.bones['spine'].rotation_euler.x = .30 if not wind else .1
        return copy_pose(self.rig)


def action_keys(choreo, slot):
    duration, markers = TIMELINES[slot]
    idle, air = choreo.idle(), choreo.jump(.25)
    if slot == 'IDLE':
        return {f: choreo.idle(f / duration) for f in range(0, duration + 1, 10)}
    if slot in ('WALK', 'RUN'):
        return {f: choreo.gait(f / duration, slot == 'RUN') for f in range(0, duration + 1, 2)}
    if slot == 'DASH':
        keys = {0: idle, 5: choreo.gait(.70, True), 11: choreo.gait(.88, True),
                16: choreo.gait(0, True), 22: choreo.gait(.19, True), duration: idle}
        return keys
    if slot == 'RUN_BRAKE':
        return {0: choreo.gait(0, True), 8: choreo.squat(), 18: blend_pose(choreo.squat(), idle, .7), duration: idle}
    if slot in ('TURN', 'TURN_RUN'):
        flip = markers['FACING_FLIP']
        base = idle if slot == 'TURN' else choreo.gait(0, True)
        return {0: base, max(1, flip // 2): choreo.yaw(base, math.pi / 2),
                flip: choreo.yaw(base, math.pi), duration: choreo.yaw(base, math.pi)}
    if slot == 'JUMP_SQUAT':
        return {0: idle, 3: choreo.squat(), duration: choreo.squat()}
    if slot.startswith('JUMP'):
        return {0: choreo.burst('extend'), 6: choreo.jump(.7),
                max(8, duration // 2): choreo.jump(.45), duration: air}
    if slot == 'FALL':
        return {0: air, duration: choreo.jump(.1)}
    if slot == 'LANDING' or slot.startswith('LANDING_AIR_'):
        return {0: choreo.squat(), 4: blend_pose(choreo.squat(), idle, .35), duration: idle}
    if slot.startswith('NSP_'):
        aerial = slot.endswith('AIR')
        base = air if aerial else idle
        return {0: base, 6: choreo.toss('take', aerial), 10: choreo.toss('cock', aerial),
                14: choreo.toss('release', aerial), 19: choreo.toss('follow', aerial), duration: base}
    if slot.startswith('USP_'):
        aerial = slot.endswith('AIR')
        return {0: air if aerial else idle, 5: choreo.burst('wind', aerial),
                8: choreo.burst('extend', aerial), 15: choreo.burst('rise', aerial),
                23: choreo.burst('extend', aerial), 30: blend_pose(choreo.burst('extend'), air, .65), duration: air}
    if slot.startswith('DSP_'):
        aerial = slot.endswith('AIR')
        base = air if aerial else idle
        return {0: base, 8: choreo.fright('wind', aerial), 15: choreo.fright('scare', aerial),
                23: choreo.fright('scare', aerial), 30: choreo.fright('wind', aerial), duration: base}
    if slot == 'THROW_F':
        wrap = choreo.throw()
        return {0: idle, 6: wrap, 10: wrap, 14: choreo.yaw(wrap, math.pi / 2),
                18: choreo.yaw(wrap, math.pi), 22: choreo.yaw(wrap, 3 * math.pi / 2),
                25: choreo.yaw(wrap, 2 * math.pi), 26: choreo.throw(True), 34: choreo.throw(True), duration: idle}
    if slot == 'TAUNT':
        choreo.stance(crouch=.05, lean=-.07)
        for s in 'LR':
            sign = 1 if s == 'L' else -1
            choreo.arm(s, (sign * .63, -.08, 1.61), fingers=(sign, -.1, .2), palm=(0, -1, .2))
        boast = copy_pose(choreo.rig)
        return {0: idle, 18: choreo.fright('wind'), 32: boast, 58: choreo.yaw(boast, .20),
                70: boast, duration: idle}
    aerial = slot in ('NAIR', 'FAIR', 'BAIR', 'UAIR', 'DAIR')
    base = air if aerial else idle
    on, off = markers['HIT_1_ON'], markers['HIT_1_OFF']
    return {0: base, max(1, on - (7 if 'SMASH' in slot else 3)): choreo.strike(slot, 'wind', aerial),
            on: choreo.strike(slot, 'contact', aerial), off: choreo.strike(slot, 'follow', aerial),
            min(duration - 1, off + 6): blend_pose(choreo.strike(slot, 'follow', aerial), base, .65), duration: base}


def _create_actions(rig=None, replace=False, slots=None):
    """Create all saved Actions; return a manifest without writing the .blend."""
    rig = rig or bpy.data.objects['HumanoidRig']
    profile = load_profile(ROOT / 'extra_characters/Skellington/profile.json')
    expected = {joint['name'] for joint in profile['joints']}
    if set(rig.data.bones.keys()) != expected:
        raise ValueError('Skellington needs the unchanged native 26-joint rig')
    original_rest = {b.name: tuple(tuple(row) for row in b.matrix_local) for b in rig.data.bones}
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = 60, 1
    rig.animation_data_create()
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.rotation_mode = 'XYZ'
    choreo = Choreography(rig)
    manifest = {}
    for slot, (duration, markers) in TIMELINES.items():
        if slots is not None and slot not in slots:
            continue
        name = PREFIX + slot
        existing = bpy.data.actions.get(name)
        if existing:
            if not replace:
                raise ValueError('Action already exists: ' + name)
            bpy.data.actions.remove(existing)
        rig.animation_data.action = None
        keys = action_keys(choreo, slot)
        if slot in LOOPS:
            keys[duration] = keys[0]
        ordered = sorted(keys)
        action = bpy.data.actions.new(name)
        action.use_fake_user = True
        action['skellington_slot'] = slot
        action['authoring_note'] = 'Editable first pass; original native FK skeleton. Pose markers own game events; builds never regenerate this Action.'
        rig.animation_data.action = action
        previous = {}
        for frame in range(duration + 1):
            left = max(k for k in ordered if k <= frame)
            right = min(k for k in ordered if k >= frame)
            t = 0 if left == right else smooth((frame - left) / (right - left))
            scene.frame_set(frame)
            apply_pose(rig, blend_pose(keys[left], keys[right], t))
            for joint in profile['joints']:
                if joint['index'] in profile['authoring']['immutable_joints']:
                    continue
                bone = rig.pose.bones[joint['name']]
                angles = (bone.matrix_basis.to_euler('XYZ', previous[bone.name])
                          if bone.name in previous else bone.matrix_basis.to_euler('XYZ'))
                bone.rotation_euler = angles
                previous[bone.name] = angles.copy()
                bone.keyframe_insert('rotation_euler', frame=frame, group=bone.name)
                if joint['index'] in profile['authoring']['translation_joints']:
                    bone.keyframe_insert('location', frame=frame, group=bone.name)
        for marker, frame in markers.items():
            action.pose_markers.new(marker).frame = frame
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for key in curve.keyframe_points:
                            key.interpolation = 'LINEAR'
        _, report = export_action(profile, rig, action, loop=slot in LOOPS)
        manifest[slot] = dict(action=name, duration=duration, loop=slot in LOOPS, markers=markers, export=report)
    if original_rest != {b.name: tuple(tuple(row) for row in b.matrix_local) for b in rig.data.bones}:
        raise AssertionError('Authoring altered the native rest skeleton')
    rig.animation_data.action = bpy.data.actions[PREFIX + 'IDLE']
    rig.animation_data.action_slot = rig.animation_data.action.slots[0]
    scene.frame_start, scene.frame_end = 0, TIMELINES['IDLE'][0]
    scene.frame_set(0)
    return manifest


def create_actions(rig=None, replace=False, slots=None):
    """Author bone motion with mesh evaluation suspended, preserving visibility."""
    visibility = {obj: (obj.hide_get(), obj.hide_viewport)
                  for obj in bpy.context.scene.objects if obj.type == 'MESH'}
    try:
        for obj in visibility:
            obj.hide_set(True)
            obj.hide_viewport = True
        if slots is not None and set(slots) - TIMELINES.keys():
            raise ValueError('Unknown animation slots: ' + ', '.join(sorted(set(slots) - TIMELINES.keys())))
        return _create_actions(rig=rig, replace=replace, slots=set(slots) if slots is not None else None)
    finally:
        for obj, (hidden, viewport) in visibility.items():
            obj.hide_viewport = viewport
            obj.hide_set(hidden)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--report', type=Path)
    parser.add_argument('--replace-actions', action='store_true')
    parser.add_argument('--slots', help='Optional comma-separated subset to author or replace')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source = Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve() == source:
        raise FileExistsError('Choose a fresh candidate; canonical source is not overwritten')
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    manifest = create_actions(replace=args.replace_actions, slots=args.slots.split(',') if args.slots else None)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash
    report = dict(source_sha256=source_hash, actions=manifest, action_count=len(manifest), source_unchanged=True)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(action_count=len(manifest), output=str(args.output))))


if __name__ == '__main__':
    main()
