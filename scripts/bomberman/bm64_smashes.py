"""Bomberman's grounded smash takes, in native ticks and fighter coordinates."""
import math

from scripts.bomberman import bm64_motion_v1 as m


TICKS = {'FSMASH': 38, 'USMASH': 40, 'DSMASH': 42}
STEP = [(0, 0), (4, 0), (7, 20), (10, 69), (13, 118), (16, 140), (38, 140)]


def forward(rig):
    gather = m.ready(root_off=(3, -14, -6), pelvis_rot=(2, -12, 3),
                     torso_rot=(4, -19, -2), head_rot=(-5, 22, 1),
                     hand_b=(-42, -14, -30), hand_a=(41, -4, 33))
    stride = m.ready(root_off=(1, -19, 5), pelvis_rot=(5, -6, 2),
                     torso_rot=(9, -13, 1), head_rot=(-10, 18, 1),
                     hand_b=(-41, -13, -25), hand_a=(40, -11, 38))
    hit = m.ready(root_off=(-2, -8, 17), pelvis_rot=(7, 10, 2),
                  torso_rot=(4, 20, -3), neck_rot=(-17, 0, 0),
                  head_rot=(5, -29, 2), head_off=(0, 0, -10),
                  torso_scale=(.99, 1.025, .99),
                  hand_b=(-43, 37, 60), hand_a=(44, -16, -28))
    follow = m.ready(root_off=(-2, -12, 17), pelvis_rot=(9, 12, 0),
                     torso_rot=(7, 21, -1), neck_rot=(-15, 0, 0),
                     head_rot=(2, -31, -1), head_off=(0, 0, -8),
                     hand_b=(-39, 35, 61), hand_a=(46, -19, -27))
    recoil = m.ready(root_off=(2, -16, 2), pelvis_rot=(3, 5, -1),
                     torso_rot=(9, 8, 1), head_rot=(-4, -11, 2),
                     hand_b=(-36, -8, 35), hand_a=(45, -22, -3))
    keys = [(0, m.READY), (4, gather), (10, stride), (14, hit), (17, follow),
            (21, recoil), (29, m.ready(root_off=(1, -8, -1), hand_b=(-43, -21, 15))),
            (38, m.READY)]
    # Contacts are authored against the stage. Subtract the physics joint's
    # travel to obtain local ankle targets as the fighter steps through them.
    lead = [(0, -3), (3, -3), (7, 51), (11, 130), (14, 168), (24, 168),
            (31, 149), (38, 137)]
    trail = [(0, 3), (7, 3), (10, 29), (14, 88), (18, 113), (23, 113),
             (29, 138), (34, 143), (38, 143)]
    for t in range(TICKS['FSMASH'] + 1):
        p = m.key_poses(keys, t)
        distance = m.interp(STEP, t)
        lift_b = m.interp([(0, 0), (3, 0), (7, 26), (10, 15), (14, 0),
                           (24, 0), (29, 7), (36, 0), (38, 0)], t)
        lift_a = m.interp([(0, 0), (7, 0), (12, 14), (16, 9), (18, 0),
                           (23, 0), (27, 9), (32, 0), (38, 0)], t)
        p['foot_b'] = (-21, m.ANKLE_Y + lift_b, m.interp(lead, t) - distance)
        p['foot_a'] = (21, m.ANKLE_Y + lift_a, m.interp(trail, t) - distance)
        p['fpitch_a'] = m.interp([(0, 0), (4, 0), (8, 39), (13, 26), (18, 0), (38, 0)], t)
        p['fpitch_b'] = m.interp([(0, 0), (6, -12), (10, -19), (14, 0), (38, 0)], t)
        yield rig.solve(p, 'world')[0]


def up(rig):
    dip = m.ready(root_off=(0, -22, -6), pelvis_rot=(-6, 0, -3),
                  torso_rot=(-12, -4, 1), head_rot=(-9, 1, -2),
                  hand_a=(51, -17, 21), hand_b=(-48, -12, 32))
    wind = m.ready(root_off=(-2, -28, -9), pelvis_rot=(-12, -3, -2),
                   torso_rot=(-18, -5, 4), neck_rot=(-12, 0, 0), head_rot=(-12, 2, 3),
                   torso_scale=(1.04, .93, 1.04),
                   hand_a=(48, -18, 25), hand_b=(-48, -10, 36))
    launch = m.ready(root_off=(0, -5, -4), pelvis_rot=(-1, 1, 0),
                     torso_rot=(-6, 2, 0), head_rot=(-16, 1, -1),
                     torso_scale=(.98, 1.06, .98), head_off=(0, 3, 0),
                     hand_a=(49, -31, 3), hand_b=(-43, -34, 12))
    strike = m.ready(root_off=(1, -2, 4), pelvis_rot=(8, 2, 0),
                     torso_rot=(12, -1, -2), head_rot=(-2, 0, 0), head_off=(0, 2, 2),
                     hand_a=(48, -21, -29), hand_b=(-46, -30, -22),
                     foot_a=(20, 26, 7), fpitch_a=14, foot_b=(-19, 30, -7), fpitch_b=20)
    carry = m.ready(root_off=(1, -12, 8), pelvis_rot=(13, 0, 0),
                    torso_rot=(21, -2, -1), head_rot=(12, 1, -2),
                    hand_a=(48, -11, -35), hand_b=(-48, -23, -25))
    catch = m.ready(root_off=(1, -24, 7), pelvis_rot=(10, 0, 1),
                    torso_rot=(17, -2, 1), head_rot=(14, 2, 2), torso_scale=(1.04, .93, 1.04),
                    hand_a=(50, -27, -10), hand_b=(-43, -33, -3))
    keys = [(0, m.READY), (5, dip), (10, wind), (13, launch), (15, strike),
            (19, carry), (23, catch), (30, m.ready(root_off=(0, -7, -2),
            torso_rot=(-2, 1, 0), head_rot=(-4, 0, -1))), (40, m.READY)]
    for t in range(TICKS['USMASH'] + 1):
        local = rig.solve(m.key_poses(keys, t), 'world')[0]
        local[0][1, 3] += m.interp([(0, 0), (11, 0), (15, 25), (17, 23), (22, 0), (40, 0)], t)
        yield local


def down(rig):
    coil = m.ready(root_off=(8, -28, -4), torso_rot=(13, -11, 8),
                   pelvis_rot=(5, -5, 4), head_rot=(-8, 16, -4),
                   hand_a=(38, -21, 20), hand_b=(-42, -14, -20),
                   foot_b=(-14, 32, 3))
    extend = m.ready(root_off=(5, -30, 7), pelvis_rot=(6, -4, 5),
                     torso_rot=(-12, -4, 8), head_rot=(7, 12, -4),
                     hand_a=(50, 1, -24), hand_b=(-52, -5, 24),
                     foot_b=(-20, 38, 66), fpitch_b=-8, fyaw_b=3)
    sweep = m.ready(root_off=(4, -31, 9), pelvis_rot=(5, 2, 5),
                    torso_rot=(-14, -10, 7), head_rot=(7, 15, -3),
                    hand_a=(56, -4, -23), hand_b=(-55, 1, 24),
                    foot_b=(-18, 36, 66), fpitch_b=-7, fyaw_b=3)
    tuck = m.ready(root_off=(7, -24, 4), torso_rot=(2, -8, 5),
                   head_rot=(2, 13, -4), hand_a=(52, -13, -12), hand_b=(-45, -9, 18),
                   foot_b=(-16, 37, 28))
    settle = m.ready(root_off=(3, -15, 0), torso_rot=(6, 4, 0),
                     head_rot=(-3, -5, 2), hand_a=(45, -24, 12), hand_b=(-47, -21, 2))
    keys = [(0, m.READY), (7, coil), (13, extend), (16, sweep),
            (24, extend), (27, sweep), (32, tuck), (36, settle), (42, m.READY)]
    yaw = [(0, 0), (7, -42), (10, -32), (14, 0), (18, 55), (23, 163),
           (25, 191), (29, 266), (33, 327), (37, 367), (42, 360)]
    for t in range(TICKS['DSMASH'] + 1):
        local = rig.solve(m.key_poses(keys, t), 'world')[0]
        pivot = rig.world(local)[18][:3, 3].copy()
        turn = m.ry(math.radians(m.interp(yaw, t)))
        local[0][:3, 3] = pivot + turn @ (local[0][:3, 3] - pivot)
        local[0][:3, :3] = turn @ local[0][:3, :3]
        yield local


MATRICES = {'FSMASH': forward, 'USMASH': up, 'DSMASH': down}
