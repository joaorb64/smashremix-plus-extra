"""Crouch-only leg planting on the actual own native26 joint-head vectors.

The native shin/ankle link is slightly off its displayed bone axis. Aim the
actual current link, including the locked ankle, while preserving lengths,
original Idle foot targets/rotations and the unchanged0.00002 source bound.
Frozen14 reference Actions and their original posing helper stay untouched.
"""
import math

import bpy
from mathutils import Matrix, Vector

from scripts.mises.pose import Posing, copy_pose


def solve_actual_leg(rig, side, target):
    upper, lower, end = [rig.pose.bones[name + '.' + side] for name in ('thigh', 'shin', 'foot')]
    bpy.context.view_layer.update()
    start = upper.head.copy()
    a, b = (lower.head - start).length, (end.head - lower.head).length
    delta = Vector(target) - start
    if min(a, b, delta.length) <= 1e-8:
        raise ValueError('Actual own leg chain/target is degenerate')
    minimum, maximum = abs(a - b) + 1e-7, a + b - 1e-7
    if not minimum - .00002 <= delta.length <= maximum + .00002:
        raise ValueError('Actual own Idle foot target is unreachable without changing original leg lengths')
    distance = min(maximum, max(minimum, delta.length))
    direction = delta.normalized()
    along = (a * a - b * b + distance * distance) / (2 * distance)
    height = math.sqrt(max(0., a * a - along * along))
    pole = Vector((0, -1, .04))
    bend = pole - direction * pole.dot(direction)
    if bend.length < 1e-6:
        bend = direction.cross(Vector((1, 0, 0)))
    elbow = start + direction * along + bend.normalized() * height
    endpoint = start + direction * distance
    for bone, child, tip in ((upper, lower, elbow), (lower, end, endpoint)):
        bpy.context.view_layer.update()
        actual_link = child.head - bone.head
        wanted_link = tip - bone.head
        if min(actual_link.length, wanted_link.length) <= 1e-8:
            raise ValueError('Actual own leg direction is degenerate')
        orientation = actual_link.normalized().rotation_difference(wanted_link.normalized()) @ bone.matrix.to_quaternion()
        bone.matrix = Matrix.LocRotScale(bone.head, orientation, (1, 1, 1))
        bone.location, bone.scale = (0, 0, 0), (1, 1, 1)
    bpy.context.view_layer.update()


class CrouchPosing(Posing):
    def pose(self, **kwargs):
        super().pose(**kwargs)
        self.plant_feet()
        return copy_pose(self.rig)

    def plant_feet(self):
        for side in 'LR':
            solve_actual_leg(self.rig, side, self.feet[side])
            foot = self.rig.pose.bones['foot.' + side]
            foot.matrix = Matrix.LocRotScale(foot.head, self.foot_rot[side], (1, 1, 1))
            foot.location, foot.scale = (0, 0, 0), (1, 1, 1)
        bpy.context.view_layer.update()
        for side in 'LR':
            foot = self.rig.pose.bones['foot.' + side]
            position = (foot.head - self.feet[side]).length
            rotation = max(abs(foot.matrix.to_3x3()[r][c] - self.foot_rot[side].to_matrix()[r][c])
                           for r in range(3) for c in range(3))
            if position > .00002 or rotation > .00002:
                raise ValueError('Measured own-leg plant does not retain original foot contract: ' +
                                 str((side, position, rotation)))
