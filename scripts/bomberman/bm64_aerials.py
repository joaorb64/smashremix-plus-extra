"""Bomberman's airborne strikes and planted duck, on his existing Hero rig."""
import math

from scripts.bomberman import bm64_motion_v1 as m


TICKS = dict(NAIR=32, FAIR=36, BAIR=32, UAIR=34, DAIR=38,
             CROUCH_DOWN=7, CROUCH=60, CROUCH_UP=7)


def strike(ticks, keys):
    # Catch the paddling feet on their way into Fall rather than stopping in
    # midair. The final sample is also the first sample of the native fall.
    return [(0, m.FALL0), *keys, (ticks - 5, m.fall(25)), (ticks, m.FALL0)]


def neutral():
    coil = m.air(root_off=(0, 3, -3), pelvis_rot=(-10, -13, 7), torso_rot=(8, 15, -9),
                 head_rot=(4, -10, 5), torso_scale=(1.03, .95, 1.03),
                 foot_a=(12, -34, 20), fpitch_a=16, foot_b=(-16, -47, -11), fpitch_b=42,
                 hand_a=(46, 9, 38), hand_b=(-50, 24, -27))
    snap = m.air(root_off=(2, 1, 3), pelvis_rot=(-12, -17, 13), torso_rot=(-9, 17, -8),
                 head_rot=(17, -4, 3), foot_a=(24, -21, 68), fpitch_a=-15,
                 foot_b=(-18, -52, -25), fpitch_b=55, hand_a=(53, -3, -29), hand_b=(-55, 22, 32))
    cross = m.air(root_off=(2, -2, 5), pelvis_rot=(-7, -2, 11), torso_rot=(-11, 6, -10),
                  head_rot=(15, -3, 4), foot_a=(22, -28, 68), fpitch_a=-6,
                  foot_b=(-17, -39, -26), fpitch_b=66, hand_a=(56, 4, -26), hand_b=(-53, 30, 28))
    switch = m.air(pelvis_rot=(-2, 6, -3), torso_rot=(5, -5, 5), head_rot=(10, 4, -3),
                   foot_a=(16, -49, 5), fpitch_a=31, foot_b=(-18, -40, 22), fpitch_b=8,
                   hand_a=(50, 15, -10), hand_b=(-54, 22, 22))
    return strike(32, [(5, coil), (9, snap), (13, cross), (20, switch)])


def forward():
    pull = m.air(root_off=(1, 1, -4), pelvis_rot=(2, -9, 4), torso_rot=(-11, -22, 1),
                 head_rot=(7, 28, -4), hand_b=(-37, 0, -26), hand_a=(40, 2, 42),
                 foot_a=(18, -48, 26), fpitch_a=10, foot_b=(-15, -40, -17), fpitch_b=53)
    aim = m.air(root_off=(1, 2, -5), pelvis_rot=(0, -12, 2), torso_rot=(-14, -25, 2),
                head_rot=(10, 30, -2), hand_b=(-40, 10, -37), hand_a=(43, -6, 43),
                foot_a=(16, -37, 29), fpitch_a=6, foot_b=(-15, -46, -23), fpitch_b=53)
    hit = m.air(root_off=(-1, 2, 13), pelvis_rot=(16, 12, -2), torso_rot=(10, 23, -4),
                neck_rot=(-14, -3, 1), head_rot=(-12, -25, 3), head_off=(0, 0, -6),
                torso_scale=(.99, 1.035, .99), hand_b=(-39, 28, 66), hand_a=(42, -20, -30),
                foot_a=(18, -48, -30), fpitch_a=52, foot_b=(-16, -40, 6), fpitch_b=32)
    through = m.air(root_off=(-1, -1, 15), pelvis_rot=(18, 13, -1), torso_rot=(11, 21, -3),
                    neck_rot=(-17, 0, 0), head_rot=(-8, -31, 3), head_off=(0, 0, -6),
                    hand_b=(-39, 31, 66), hand_a=(45, -13, -33),
                    foot_a=(18, -54, -26), fpitch_a=57, foot_b=(-15, -38, -2), fpitch_b=40)
    rebound = m.air(root_off=(0, -1, 3), pelvis_rot=(6, 5, 1), torso_rot=(4, 9, 0),
                    head_rot=(-8, -10, 2), hand_b=(-44, -3, 28), hand_a=(48, -7, -18),
                    foot_a=(18, -46, -10), fpitch_a=41, foot_b=(-16, -47, 14), fpitch_b=11)
    return strike(36, [(5, pull), (8, aim), (12, hit), (16, through), (24, rebound)])


def back():
    glance = m.air(pelvis_rot=(6, 8, -2), torso_rot=(1, 20, -4), head_rot=(1, 40, 4),
                   hand_a=(46, 15, 31), hand_b=(-44, -9, -18),
                   foot_a=(18, -45, 17), fpitch_a=14, foot_b=(-14, -36, 13), fpitch_b=67)
    chamber = m.air(root_off=(0, 3, 3), pelvis_rot=(12, 10, -4), torso_rot=(8, 18, -3),
                    head_rot=(-10, 51, 3), hand_a=(47, 5, 36), hand_b=(-46, 8, -22),
                    foot_a=(19, -44, 21), fpitch_a=9, foot_b=(-16, -29, -5), fpitch_b=85)
    heel = m.air(root_off=(0, 1, -4), pelvis_rot=(11, 8, -10), torso_rot=(24, 11, 4),
                 head_rot=(-24, 54, -2), hand_a=(46, 9, 48), hand_b=(-47, 0, 24),
                 foot_a=(17, -41, 29), fpitch_a=17, foot_b=(-17, -14, -72), fpitch_b=19)
    extend = m.air(root_off=(0, -1, -6), pelvis_rot=(13, -3, -9), torso_rot=(23, 22, 4),
                   head_rot=(-20, 48, -4), hand_a=(49, 15, 41), hand_b=(-44, -8, 28),
                   foot_a=(16, -37, 34), fpitch_a=15, foot_b=(-20, -12, -72), fpitch_b=9)
    retract = m.air(root_off=(0, 1, -1), pelvis_rot=(2, 4, 1), torso_rot=(6, 13, -2),
                    head_rot=(-6, 35, 1), hand_a=(45, 10, 30), hand_b=(-50, 14, -8),
                    foot_a=(18, -45, 12), fpitch_a=13, foot_b=(-17, -37, -20), fpitch_b=51)
    return strike(32, [(3, glance), (7, chamber), (10, heel), (14, extend), (21, retract)])


def up():
    # The helmet is taller than an outstretched arm. Roll onto the back hip
    # and tip the helmet out of the striking lane as the glove goes skyward.
    dip = m.air(root_off=(0, -5, 0), torso_rot=(19, -13, 2), head_rot=(-13, 14, -1),
                hand_a=(37, -27, 19), hand_b=(-43, 8, 24),
                foot_a=(16, -38, 21), fpitch_a=24, foot_b=(-18, -34, -3), fpitch_b=52)
    wind = m.air(root_off=(0, -7, 2), root_rot=(-9, 0, 8), torso_rot=(16, 16, -6),
                 head_rot=(-11, -13, 1), hand_a=(37, -26, 11), hand_b=(-47, 5, 29),
                 foot_a=(15, -33, 25), fpitch_a=20, foot_b=(-16, -34, -11), fpitch_b=62)
    punch = m.air(root_off=(0, 42, 14), root_rot=(-43, 0, 6), pelvis_rot=(-5, 0, 5),
                  torso_rot=(-6, -18, -6), neck_rot=(-33, 2, 8), head_rot=(1, 12, 7),
                  hand_a=(42, 32, 68), hand_b=(-45, -23, -17), head_off=(-5, -3, -13),
                  foot_a=(17, -67, -35), fpitch_a=35, foot_b=(-17, -43, -9), fpitch_b=21)
    arc = m.air(root_off=(-2, 51, 17), root_rot=(-49, 0, 8), pelvis_rot=(-5, -2, 5),
                torso_rot=(-6, -18, -6), neck_rot=(-38, 2, 8), head_rot=(2, 14, 7),
                hand_a=(40, 29, 71), hand_b=(-46, -20, -23), head_off=(-5, -3, -16),
                foot_a=(14, -69, -33), fpitch_a=45, foot_b=(-17, -42, -7), fpitch_b=15)
    uncurl = m.air(root_off=(1, 13, 10), root_rot=(-27, 0, 4), torso_rot=(-7, -6, 1),
                   head_rot=(-3, 12, 6), hand_a=(51, 35, 28), hand_b=(-51, 5, -21),
                   foot_a=(17, -48, -12), fpitch_a=44, foot_b=(-17, -41, 25), fpitch_b=13)
    return strike(34, [(3, dip), (6, wind), (10, punch), (13, arc), (22, uncurl)])


def down():
    spot = m.air(root_off=(0, 3, 0), torso_rot=(11, -9, 1), head_rot=(18, 5, 4),
                 hand_a=(50, 17, 33), hand_b=(-50, 12, -24),
                 foot_a=(15, -38, 18), fpitch_a=35, foot_b=(-17, -34, -7), fpitch_b=49)
    tuck = m.air(root_off=(0, 8, 0), pelvis_rot=(-8, 5, 5), torso_rot=(20, -11, -4),
                 head_rot=(15, 4, 3), torso_scale=(1.04, .92, 1.04),
                 hand_a=(44, -10, 29), hand_b=(-43, -14, 18),
                 foot_a=(16, -28, 33), fpitch_a=22, foot_b=(-17, -30, -3), fpitch_b=59)
    stomp = m.air(root_off=(-1, -13, 2), pelvis_rot=(-1, -4, 4), torso_rot=(6, 9, -3),
                  head_rot=(16, -6, 2), torso_scale=(.98, 1.04, .98),
                  hand_a=(50, 37, 41), hand_b=(-53, 34, -28),
                  foot_a=(16, -79, 7), fpitch_a=64, foot_b=(-18, -32, -18), fpitch_b=53)
    press = m.air(root_off=(-1, -15, 2), pelvis_rot=(1, 3, 3), torso_rot=(8, 2, -4),
                  head_rot=(17, -2, 1), hand_a=(52, 35, 36), hand_b=(-54, 36, -24),
                  foot_a=(16, -79, 5), fpitch_a=73, foot_b=(-17, -34, -21), fpitch_b=62)
    recoil = m.air(root_off=(0, 2, 0), pelvis_rot=(-5, 4, -4), torso_rot=(-6, -3, 4),
                   head_rot=(14, 5, 1), hand_a=(54, 18, 21), hand_b=(-50, 19, -19),
                   foot_a=(16, -41, 25), fpitch_a=33, foot_b=(-18, -49, -9), fpitch_b=43)
    return strike(38, [(4, spot), (9, tuck), (13, stomp), (17, press), (24, recoil)])


def crouch(t):
    phase = math.tau * (t % TICKS['CROUCH']) / TICKS['CROUCH']
    breath, shift = math.sin(phase), math.sin(phase + .55)
    return m.ready(root_off=(1.5 * shift, -52 + 1.3 * breath, -3),
                   pelvis_rot=(-5, 0, 0), torso_rot=(18 + breath, -3, -2),
                   neck_rot=(-7, 2, 1), head_rot=(-4 + .9 * breath, 7 + 2 * shift, 2),
                   head_off=(0, -4, 0), torso_scale=(1.035, .92 + .009 * breath, 1.035),
                   hand_a=(43 + shift, -8 + 2 * breath, 34), hand_b=(-44, -13 - breath, 12),
                   foot_a=(22, m.ANKLE_Y, 3), foot_b=(-22, m.ANKLE_Y, -3))


def matrices(rig, slot):
    ticks = TICKS[slot]
    if slot == 'CROUCH':
        poses = (crouch(t) for t in range(ticks + 1))
    elif slot.startswith('CROUCH_'):
        catch = m.ready(root_off=(0, -54, -3), pelvis_rot=(-5, 0, 0), torso_rot=(19, -3, -2),
                        neck_rot=(-4, 2, 1), head_rot=(1, 7, 2), head_off=(0, -5, 0),
                        torso_scale=(1.04, .90, 1.04), hand_a=(44, -12, 31), hand_b=(-44, -15, 12),
                        foot_a=(22, m.ANKLE_Y, 3), foot_b=(-22, m.ANKLE_Y, -3))
        ease_up = m.ready(root_off=(1, -18, -1), torso_rot=(11, -2, 0), neck_rot=(-6, 0, 0),
                          head_rot=(-3, 3, 0), hand_a=(45, -18, 17), hand_b=(-43, -26, 7))
        keys = ([(0, m.READY), (2, ease_up), (5, catch), (7, crouch(0))] if slot == 'CROUCH_DOWN'
                else [(0, crouch(0)), (4, ease_up), (7, m.READY)])
        poses = (m.key_poses(keys, t) for t in range(ticks + 1))
    else:
        keys = {'NAIR': neutral, 'FAIR': forward, 'BAIR': back, 'UAIR': up, 'DAIR': down}[slot]()
        poses = (m.key_poses(keys, t) for t in range(ticks + 1))
    frame = 'world' if slot.startswith('CROUCH') else 'pelvis'
    for pose in poses:
        yield rig.solve(pose, frame)[0]
