"""Run into a boot slide, or take off with the two Hero jets and coast into Fall."""
from functools import partial

import numpy as np

from scripts.bomberman import bm64_motion_v1 as m


TICKS = {'DASH_ATTACK': 32, 'USP_GROUND': 52, 'USP_AIR': 52}
SLIDE = [(0, 0), (1, 23), (4, 85), (8, 153), (12, 198), (16, 217), (20, 223), (32, 223)]


def dash_attack(rig):
    plant = m.ready(root_off=(2, -24, 5), pelvis_rot=(9, -5, 0), torso_rot=(16, 7, 0),
                    head_rot=(-14, -6, 0), foot_a=(16, 22, 22), foot_b=(-16, 36, -27),
                    fpitch_b=55, hand_a=(36, -13, -29), hand_b=(-38, 14, 34))
    drop = m.ready(root_off=(-2, -41, 4), pelvis_rot=(-8, 0, -6), torso_rot=(-14, -7, 1),
                   head_rot=(14, 8, 2), foot_a=(14, 27, 56), fpitch_a=-22,
                   foot_b=(-18, 22, -24), fpitch_b=22, hand_a=(40, -2, -29), hand_b=(-48, 13, 35))
    slide = m.ready(root_off=(-4, -49, 7), pelvis_rot=(-11, -4, -6),
                    torso_rot=(-15, -9, 0), head_rot=(21, 15, 3), head_off=(0, -2, 2),
                    foot_a=(16, 32, 74), fpitch_a=-23, fyaw_a=2,
                    foot_b=(-22, 21, -16), fpitch_b=26, hand_a=(53, -23, -36), hand_b=(-46, 30, 37))
    brake = m.ready(root_off=(-4, -35, 9), pelvis_rot=(-2, 3, -3),
                    torso_rot=(-8, 9, -2), head_rot=(16, -9, 2),
                    foot_a=(20, 23, 49), fpitch_a=-9, foot_b=(-21, 22, -13),
                    hand_a=(49, -16, -23), hand_b=(-44, 7, 35))
    gather = m.ready(root_off=(0, -22, 5), torso_rot=(9, 3, 0), head_rot=(-3, -5, 0),
                     foot_a=(20, 29, 23), fpitch_a=9, foot_b=(-21, 21, -9),
                     hand_a=(46, -19, 3), hand_b=(-44, -23, 23))
    keys = [(0, m.run(0)), (3, plant), (7, drop), (10, slide), (13, slide),
            (18, brake), (23, gather), (29, m.ready(root_off=(1, -7, 0))), (32, m.READY)]
    for tick in range(TICKS['DASH_ATTACK'] + 1):
        yield rig.solve(m.key_poses(keys, tick), 'world')[0]


def takeoff(rig, grounded):
    crouch = m.ready(root_off=(0, -27, -2), pelvis_rot=(0, 0, 0),
                     torso_rot=(16, -10, -4), head_rot=(-16, 12, 3),
                     torso_scale=(1.035, .93, 1.035), foot_a=(20, 22, 9), foot_b=(-19, 22, -5),
                     fpitch_a=0, fpitch_b=0, hand_a=(38, -18, 32), hand_b=(-36, -24, 26))
    if grounded:
        for tick in range(8):
            yield rig.solve(m.key_poses([(0, m.READY), (5, crouch), (7, crouch)], tick), 'world')[0]
        # Express the two planted ankles in pelvis space for lift-off. Pelvis
        # orientation is neutral at release, so the same shoe angles carry over.
        local = rig.solve(crouch, 'world')[0]
        world = rig.world(local)
        inverse = np.linalg.inv(world[1])
        charge = dict(crouch, root_off=local[0][:3, 3] - rig.restL[0][:3, 3])
        for side, ankle in [('a', 17), ('b', 22)]:
            charge['foot_' + side] = (inverse @ world[ankle])[:3, 3]
    else:
        charge = m.air(root_off=(0, -5, -2), torso_rot=(18, -12, -4), head_rot=(-16, 14, 3),
                       hand_a=(38, -18, 32), hand_b=(-36, -24, 26),
                       foot_a=(18, -37, 22), fpitch_a=20, foot_b=(-17, -47, -3), fpitch_b=36)
        for tick in range(8):
            yield rig.solve(m.key_poses([(0, m.FALL0), (5, charge), (7, charge)], tick), 'pelvis')[0]
    lift = m.air(root_off=(0, 1, 0), pelvis_rot=(8, -4, -3),
                 torso_rot=(14, -7, -3), torso_scale=(.97, 1.06, .97),
                 head_rot=(-26, 11, 4), head_off=(0, -3, 0),
                 hand_a=(46, -31, -24), hand_b=(-44, -37, 17),
                 foot_a=(19, -70, -12), fpitch_a=42, foot_b=(-19, -54, -22), fpitch_b=62)
    climb = m.air(root_off=(1, 3, 0), pelvis_rot=(9, -4, -2), torso_rot=(14, -8, -3),
                  head_rot=(-24, 14, 3), head_off=(0, 1, 0),
                  hand_a=(51, -20, -31), hand_b=(-49, -21, 25),
                  foot_a=(18, -62, -13), fpitch_a=47, foot_b=(-20, -40, -24), fpitch_b=69)
    bump = m.air(root_off=(-1, 0, 0), pelvis_rot=(11, -2, 2), torso_rot=(12, -7, 3),
                 head_rot=(-20, 12, -3), hand_a=(54, -16, -24), hand_b=(-49, -26, 29),
                 foot_a=(18, -50, -22), fpitch_a=58, foot_b=(-20, -62, -12), fpitch_b=44)
    cutoff = m.air(root_off=(0, 4, 1), pelvis_rot=(4, -3, -2), torso_rot=(-5, -9, -2),
                   head_rot=(-13, 13, 3), hand_a=(55, 4, -32), hand_b=(-55, 6, 28),
                   foot_a=(18, -49, 13), fpitch_a=15, foot_b=(-19, -52, -10), fpitch_b=41)
    # Catch the same boot-paddling phase on each side of the native state change.
    keys = [(7, charge), (11, lift), (16, climb), (24, bump), (32, climb),
            (35, bump), (39, cutoff), (45, m.fall(23)), (49, m.fall(27)), (52, m.FALL0)]
    for tick in range(8, 53):
        yield rig.solve(m.key_poses(keys, tick), 'pelvis')[0]


MATRICES = {'DASH_ATTACK': dash_attack, 'USP_GROUND': partial(takeoff, grounded=True),
            'USP_AIR': partial(takeoff, grounded=False)}
