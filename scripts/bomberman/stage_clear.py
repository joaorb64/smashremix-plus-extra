"""The Bomberman 64 stage-clear hop, turn and one-glove salute in native ticks."""
import math

from scripts.bomberman import bm64_motion_v1 as m


TICKS = 112


def matrices(rig):
    wind = m.ready(root_off=(-4, -21, 1), pelvis_rot=(4, -5, 2),
                   torso_rot=(11, -14, 5), torso_scale=(1.035, .93, 1.035),
                   head_rot=(13, -9, 4), hand_a=(49, -28, 16), hand_b=(-38, -29, -10),
                   foot_a=(23, 21, 5), foot_b=(-19, 21, -5))
    spring = m.ready(root_off=(0, -2, 0), torso_rot=(-7, 7, -3),
                     torso_scale=(.98, 1.045, .98), head_rot=(-12, 4, -5),
                     hand_a=(52, -10, 29), hand_b=(-49, -20, -18),
                     foot_a=(16, 28, 3), fpitch_a=20, foot_b=(-16, 32, -3), fpitch_b=24)
    apex = m.ready(root_off=(0, -11, 0), torso_rot=(-11, 5, -4), head_rot=(-13, 4, -6),
                   hand_a=(51, -2, 31), hand_b=(-46, -13, -25),
                   foot_a=(14, 39, 6), fpitch_a=23, foot_b=(-14, 42, -9), fpitch_b=28)
    reach = m.ready(root_off=(1, -2, 0), torso_rot=(-3, -4, 0), head_rot=(-5, -7, 0),
                    hand_a=(48, -20, 22), hand_b=(-49, -20, -12),
                    foot_a=(20, 21, 6), fpitch_a=3, foot_b=(-18, 24, -5))
    catch = m.ready(root_off=(1, -24, 2), torso_rot=(14, -3, 1),
                    torso_scale=(1.045, .92, 1.045), head_rot=(9, -4, 3),
                    hand_a=(50, -30, 19), hand_b=(-51, -31, 3))
    # The mitten sits beside the faceplate, leaving both smile arcs legible.
    salute = m.ready(root_off=(-5, -9, 0), pelvis_rot=(1, -4, 5),
                     torso_rot=(-5, 4, -8), head_rot=(-8, 5, -11),
                     hand_a=(54, -27, 2), hand_b=(-51, 38, 37),
                     foot_a=(17, 20.4, -1), foot_b=(-13, 37, 16), fpitch_b=-13)
    hold = m.ready(**salute)
    hold['head_rot'] = (-6, 4, -9)
    hold['hand_b'] = (-52, 35, 35)
    keys = [(0, m.READY), (9, wind), (17, spring), (30, apex), (47, reach),
            (53, catch), (65, salute), (72, hold), (94, hold), (TICKS, m.READY)]
    turns = [(0, 0), (9, -42), (16, -9), (27, 98), (36, 190), (46, 279),
             (54, 323), (66, 326), (94, 326), (TICKS, 360)]
    for t in range(TICKS + 1):
        pose = m.key_poses(keys, t)
        local, _miss = rig.solve(pose, 'world')
        local[0][:3, :3] = m.ry(math.radians(m.interp(turns, t))) @ local[0][:3, :3]
        # Add the cosmetic hop after planting the lowest sole. Gameplay position
        # and the menu pedestal stay stationary throughout the celebration.
        phase = min(1., max(0., (t - 10) / 39))
        local[0][1, 3] += 4 * 82 * phase * (1 - phase)
        yield local
