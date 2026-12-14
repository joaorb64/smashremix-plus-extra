"""Bomberman 64 movement for Bomberman's 25-joint rig, authored in game space.

Each clip is a program of high-level pose parameters per native tick: root bob,
spine angles, torso squash, head turn/sink, hand targets in the torso frame and
ankle targets in fighter (grounded) or pelvis (airborne) space.  Poses are
solved with forward kinematics for the spine and analytic two-bone IK for the
limbs, then decomposed into the game's per-joint tracks.

The spec is the "Bomberman 64 animation and feel spec" (December 13, 2026).
Clip lengths that the game uses as frame data (dash, brake, turns, jumpsquat,
jumps, landing) are unchanged; only loop lengths (IDLE, RUN) are retimed.
WALK stays 64 ticks because the walk animation-length attributes are 64.

The antenna ball is a camera-facing sprite on the head joint, so its
follow-through is not keyed here.
"""
from pathlib import Path
import math
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for _p in (ROOT, ROOT / 'scripts/ssb64_model'):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import model_files as MF  # noqa: E402
import jointanim as JA  # noqa: E402

HEIGHT = 264.2          # helmet top at rest; soles at y=0
ANKLE_Y = 20.4          # rest ankle (joint 17/22) height
TOE, HEEL = 38.0, 20.0  # sole contact points ahead of / behind the ankle

ARMS = {1: (3, 4, 5, 6), -1: (9, 10, 11, 12)}
DEFAULT_BIAS = {'arm': np.array([.45, 0., 0.]), 'leg': np.array([.25, 0., 0.])}
LEGS = {1: (14, 15, 16, 17, 18), -1: (19, 20, 21, 22, 23)}
SIDE = {'a': 1, 'b': -1}
# Upper-arm joint (4/10) at rest in the torso (joint 2) frame.  Hand targets are
# interpolated in cylindrical coordinates about the shoulder's lateral axis
# (sideways offset, radius, swing angle), so hands swing on even arcs around
# the shoulder instead of cutting through it and folding the arm.
SHOULDER = {1: np.array([23.8, 19.55, 0.]), -1: np.array([-23.8, 19.55, 0.])}

# Loop lengths may change; every other clip keeps its current native length.
CLIP_TICKS = dict(IDLE=90, WALK=64, RUN=24, DASH=16, BRAKE=16, TURN=12, RUN_TURN=18,
                  JUMP_SQUAT=4, JUMP=28, JUMP_AERIAL=24, FALL=30, LAND=12)
LOOPS = {'IDLE', 'WALK', 'RUN', 'FALL'}
AIR = {'JUMP', 'JUMP_AERIAL', 'FALL'}


# ---------------------------------------------------------------- math helpers

def rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)


def ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)


def rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def euler(v):
    """(pitch, yaw, roll) degrees -> Ry Rx Rz.  +pitch leans the top toward +z
    (forward), +yaw turns +z toward +x."""
    p, y, r = (math.radians(x) for x in v)
    return ry(y) @ rx(p) @ rz(r)


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def smooth(u):
    u = min(1., max(0., u))
    return u * u * (3 - 2 * u)


def mat(R=None, t=None, s=None):
    M = np.eye(4)
    R = np.eye(3) if R is None else R
    S = np.ones(3) if s is None else np.asarray(s, float)
    M[:3, :3] = R * S
    if t is not None:
        M[:3, 3] = t
    return M


def _slope(d0, d1, h0, h1):
    """Fritsch-Butland tangent per component: zero at extremes and holds, so
    keys are the extremes and held poses stay held."""
    same = d0 * d1 > 0
    w0, w1 = 2 * h1 + h0, h1 + 2 * h0
    with np.errstate(divide='ignore', invalid='ignore'):
        m = (w0 + w1) / (w0 / d0 + w1 / d1)
    return np.where(same, m, 0.)


def interp(keys, t, period=None):
    """Monotone cubic Hermite through (time, value) keys.  A period wraps the
    keys (the first key's time must be 0; a key at `period` is added when
    absent).  Without a period the curve eases in and out of its end keys."""
    ts = [float(k[0]) for k in keys]
    vs = [np.atleast_1d(np.asarray(k[1], float)) for k in keys]
    scalar = np.ndim(keys[0][1]) == 0
    if period is not None:
        if abs(ts[-1] - period) > 1e-9:
            ts.append(float(period))
            vs.append(vs[0])
        t = t % period
        ts = [ts[-2] - period] + ts + [ts[1] + period]
        vs = [vs[-2]] + vs + [vs[1]]
    else:
        if t <= ts[0] or t >= ts[-1]:
            v = vs[0] if t <= ts[0] else vs[-1]
            return float(v[0]) if scalar else v.copy()
        ts = [ts[0] - 1.] + ts + [ts[-1] + 1.]
        vs = [vs[0]] + vs + [vs[-1]]
    i = 1
    while i < len(ts) - 2 and t > ts[i + 1]:
        i += 1
    t0, t1, t2, t3 = ts[i - 1:i + 3]
    p0, p1, p2, p3 = vs[i - 1:i + 3]
    h0, h, h2 = t1 - t0, t2 - t1, t3 - t2
    d0, d, d2 = (p1 - p0) / h0, (p2 - p1) / h, (p3 - p2) / h2
    m1 = _slope(d0, d, h0, h) * h
    m2 = _slope(d, d2, h, h2) * h
    if period is None and i == 1:
        m1 = m1 * 0
    if period is None and i == len(ts) - 3:
        m2 = m2 * 0
    u = (t - t1) / h
    u2, u3 = u * u, u * u * u
    v = (2 * u3 - 3 * u2 + 1) * p1 + (u3 - 2 * u2 + u) * m1 + (-2 * u3 + 3 * u2) * p2 + (u3 - u2) * m2
    return float(v[0]) if scalar else v


def _to_arc(v, s, near=None):
    """Torso-frame hand target -> (x, radius, swing degrees: 0 down, 90 forward,
    180 up, -90 back), the swing unwrapped to lie within 180 of `near`."""
    x, y, z = np.asarray(v, float) - SHOULDER[s]
    a = math.degrees(math.atan2(z, -y))
    if near is not None:
        a += 360. * round((near - a) / 360.)
    return np.array([x, math.hypot(y, z), a])


def _from_arc(c, s):
    a = math.radians(c[2])
    return SHOULDER[s] + np.array([c[0], -c[1] * math.cos(a), c[1] * math.sin(a)])


def _arc_keys(keys, s):
    out, near = [], None
    for tk, v in keys:
        c = _to_arc(v, s, near)
        near = c[2]
        out.append((tk, c))
    return out


def hand_interp(keys, t, s, period=None):
    """interp() for a hand target, swinging on an arc about side s's shoulder.
    Consecutive keys take the shorter way round; a looping set must not wind."""
    ks = _arc_keys(keys, s)
    if period is not None:
        assert abs(_to_arc(keys[0][1], s, ks[-1][1][2])[2] - ks[0][1][2]) < 1e-6, 'hand loop winds'
    return _from_arc(interp(ks, t, period), s)


def hand_lerp(a, b, w, s):
    """Blend two hand targets along the arc about side s's shoulder."""
    A = _to_arc(a, s)
    Bc = _to_arc(b, s, A[2])
    return _from_arc(A + (Bc - A) * w, s)


def sole_lift(y, pitch):
    """Lowest ankle height at which a foot pitched `pitch` degrees keeps its
    toe, ball and heel on or above the ground."""
    c, sn = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    low = min(-ANKLE_Y * c - dz * sn for dz in (TOE, TOE * .5, 0., -HEEL))
    return max(y, -low)


def planted(x, z, pitch, yaw=0.):
    """Ankle position of a foot whose sole touches the ground at (x, z) when flat,
    rolled `pitch` degrees onto its toe (+) or heel (-)."""
    ankle = np.array([x, ANKLE_Y, z], float)
    if abs(pitch) < 1e-9:
        return ankle
    Y = ry(math.radians(yaw))
    pivot = ankle + Y @ (np.array([0, -ANKLE_Y, TOE]) if pitch > 0 else np.array([0, -ANKLE_Y, -HEEL]))
    R = Y @ rx(math.radians(pitch)) @ Y.T
    return pivot + R @ (ankle - pivot)


# ---------------------------------------------------------------- the rig

class Rig:
    def __init__(self, fighter):
        js = fighter.details['hi']['joints']
        geometry, _ = MF.decode_model(fighter, js, fighter.details['hi']['mobjs'],
                                      [(j.index, j.dl) for j in js if j.dl is not None])
        self.soles = {}
        for foot in (18, 23):
            vertices = {tuple(corner[1]) for triangle in geometry.tris if triangle.joint == foot
                        for corner in triangle.corners if corner[0] == foot}
            self.soles[foot] = np.array([(*p, 1.) for p in sorted(vertices)])
        self.n = len(js)
        self.parent = [j.parent for j in js]
        self.rest = [JA.rest_values(j) for j in js]
        self.restL = [mat(MF.rot_zyx(*j.r), j.t, j.s) for j in js]
        self.restW = [np.array(j.world) for j in js]
        # Local hinge axes: the plane normal each limb bends about at rest,
        # expressed in the upper and lower bones' own frames, using the same
        # automatic pole the solver uses.
        self.hinge = {}
        lat = np.array([1., 0., 0.])
        for kind, chains in (('arm', ARMS), ('leg', LEGS)):
            for s, ch in chains.items():
                A, B, E = ch[1], ch[2], ch[3]
                a, b, e = (self.restW[k][:3, 3] for k in (A, B, E))
                u = unit(e - a)
                bias = DEFAULT_BIAS[kind] * np.array([s, 1., 1.])
                pole = self.auto_pole(kind, u, lat, bias)
                v = unit(pole - pole.dot(u) * u)
                n = unit(np.cross(u, v))
                RA = self.restW[A][:3, :3]
                RB = self.restW[B][:3, :3]
                self.hinge[(kind, s)] = (RA.T @ n, RB.T @ n)

    @staticmethod
    def auto_pole(kind, u, lat, bias):
        """Bend direction that is always perpendicular to the root-to-end line:
        knees bend forward of it, elbows behind it, plus a small outward bias.
        It never lines up with the target, so the limb cannot flip."""
        base = np.cross(u, lat) if kind == 'leg' else np.cross(lat, u)
        return base + bias

    def world(self, L, upto=None):
        W = [None] * self.n
        for i in range(self.n if upto is None else upto):
            p = self.parent[i]
            W[i] = L[i] if p is None else W[p] @ L[i]
        return W

    def two_bone(self, kind, s, WP, target, pole):
        """Rotations of the upper/lower bone (local, relative to their parents)
        putting the chain end at world `target`, bending toward world `pole`.
        Solved in the parent's frame, so a scaled parent still reaches exactly."""
        ch = (ARMS if kind == 'arm' else LEGS)[s]
        A, B, E = ch[1], ch[2], ch[3]
        tA = self.restL[A][:3, 3]
        tB = self.restL[B][:3, 3]
        tE = self.restL[E][:3, 3]
        l1, l2 = np.linalg.norm(tB), np.linalg.norm(tE)
        Pi = np.linalg.inv(WP)
        x = (Pi @ np.append(target, 1.))[:3]
        pl = Pi[:3, :3] @ pole
        d = x - tA
        dist = np.linalg.norm(d)
        u = unit(d)
        reach = min(max(dist, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-4)
        a1 = (l1 * l1 + reach * reach - l2 * l2) / (2 * reach)
        h = math.sqrt(max(0., l1 * l1 - a1 * a1))
        v = unit(pl - pl.dot(u) * u)
        elbow = tA + u * a1 + v * h
        end = tA + u * reach
        u1 = unit(elbow - tA)
        n = unit(np.cross(u, v))   # plane normal; u1 x v flips sign when the elbow passes 90 degrees
        wA, wB = self.hinge[(kind, s)]

        def frame(b, w):
            b = unit(b)
            w = unit(w - w.dot(b) * b)
            return np.column_stack([b, w, np.cross(b, w)])

        RA = frame(u1, n) @ frame(tB, wA).T
        u2 = RA.T @ unit(end - elbow)
        nA = RA.T @ n
        RB = frame(u2, nA) @ frame(tE, wB).T
        return RA, RB, dist - reach

    def solve(self, P, feet_frame='world'):
        """Pose parameters -> per-joint local 4x4 matrices (and IK residuals)."""
        L = [M.copy() for M in self.restL]
        r = self.restL
        L[0] = mat(euler(P['root_rot']), r[0][:3, 3] + P['root_off'])
        L[1] = mat(euler(P['pelvis_rot']), r[1][:3, 3])
        L[2] = mat(euler(P['torso_rot']), r[2][:3, 3], P['torso_scale'])
        L[7] = mat(euler(P['neck_rot']), r[7][:3, 3])
        L[8] = mat(euler(P['head_rot']), r[8][:3, 3] + P['head_off'], P['head_scale'])
        W = self.world(L)
        miss = {}
        torso = W[2]
        tR = np.column_stack([unit(torso[:3, k]) for k in range(3)])
        for key, s in SIDE.items():
            P_, A, B, E = ARMS[s]
            target = (torso @ np.append(P['hand_' + key], 1.))[:3]
            u = unit(target - W[A][:3, 3])
            pole = self.auto_pole('arm', u, tR[:, 0], tR @ P['epole_' + key])
            RA, RB, m = self.two_bone('arm', s, W[P_], target, pole)
            L[A] = mat(RA, r[A][:3, 3])
            L[B] = mat(RB, r[B][:3, 3])
            miss['hand_' + key] = m
        W = self.world(L)
        pelvis = W[1]
        pR = pelvis[:3, :3]
        for key, s in SIDE.items():
            H, A, B, E, F = LEGS[s]
            target = np.asarray(P['foot_' + key], float)
            bias = np.asarray(P['kpole_' + key], float)
            Rf = ry(math.radians(s * P['fyaw_' + key])) @ rx(math.radians(P['fpitch_' + key]))
            if feet_frame == 'pelvis':
                target = (pelvis @ np.append(target, 1.))[:3]
                bias = pR @ bias
                Rf = pR @ Rf
            u = unit(target - W[A][:3, 3])
            pole = self.auto_pole('leg', u, unit(pR[:, 0]), bias)
            RA, RB, m = self.two_bone('leg', s, W[H], target, pole)
            L[A] = mat(RA, r[A][:3, 3])
            L[B] = mat(RB, r[B][:3, 3])
            miss['foot_' + key] = m
            W = self.world(L)
            # Foot (F) keeps its rest local; orient the ankle (E) so F's world
            # rotation is Rf times its rest world rotation.
            want = Rf @ self.restW[F][:3, :3]
            RE = W[B][:3, :3].T @ want @ r[F][:3, :3].T
            L[E] = mat(RE, r[E][:3, 3])
        if feet_frame == 'world':
            # Seat the support shoe by its actual mesh. The rounded sole rolls over
            # a different point on each tick, especially in the dash and run.
            W = self.world(L)
            low = min((points @ W[foot][1]).min() for foot, points in self.soles.items())
            L[0][1, 3] -= low
        return L, miss

    def values(self, frames, feet_frame='world'):
        """[pose params per tick] -> ({joint_NN: {track: [values]}}, worlds, misses)."""
        vals = {f'joint_{i:02d}': {k: [] for k in JA.EDITABLE} for i in range(self.n)}
        prev = [None] * self.n
        worlds, misses = [], []
        for P in frames:
            L, miss = self.solve(P, feet_frame)
            misses.append(miss)
            worlds.append(self.world(L))
            for i, M in enumerate(L):
                v = JA.decompose(M, prev[i])
                prev[i] = v
                for k in JA.EDITABLE:
                    vals[f'joint_{i:02d}'][k].append(float(v[k]))
        return vals, worlds, misses


# ---------------------------------------------------------------- poses

def base_pose():
    z3 = np.zeros(3)
    one = np.ones(3)
    P = dict(root_off=z3, root_rot=z3, pelvis_rot=z3, torso_rot=z3, torso_scale=one,
             neck_rot=z3, head_rot=z3, head_off=z3, head_scale=one)
    for key, s in SIDE.items():
        P['hand_' + key] = np.array([s * 41., -34., 7.])
        P['epole_' + key] = np.array([s * .45, 0., 0.])
        P['foot_' + key] = np.array([s * 21., ANKLE_Y, s * 3.])
        P['fpitch_' + key] = 0.
        P['fyaw_' + key] = 10.
        P['kpole_' + key] = np.array([s * .3, 0., 0.])
    return {k: (np.array(v, float) if np.ndim(v) else float(v)) for k, v in P.items()}


def pose(**changes):
    P = base_pose()
    for k, v in changes.items():
        if k not in P:
            raise KeyError(k)
        P[k] = np.array(v, float) if np.ndim(v) else float(v)
    return P


def _hand_side(name):
    return SIDE[name[-1]] if name.startswith('hand_') else None


def lerp_pose(A, B, w):
    out = {}
    for k in A:
        s = _hand_side(k)
        out[k] = hand_lerp(A[k], B[k], w, s) if s else A[k] + (B[k] - A[k]) * w
    return out


def key_poses(keys, t, period=None):
    """Interpolate whole pose dicts (same keys) with the Hermite spline;
    hands follow arcs about the shoulders."""
    out = {}
    for k in keys[0][1]:
        s = _hand_side(k)
        series = [(tk, P[k]) for tk, P in keys]
        out[k] = hand_interp(series, t, s, period) if s else interp(series, t, period)
    return out


def sides(fn):
    """Build per-side entries: fn(key, s) -> dict of name: value."""
    out = {}
    for key, s in SIDE.items():
        out.update(fn(key, s))
    return out


# ---------------------------------------------------------------- clips

def idle(t):
    n = CLIP_TICKS['IDLE']
    w = 2 * math.pi / n
    breath = math.sin(w * t)
    shift = math.sin(w * t + 1.9)
    P = pose(root_off=(2.6 * shift, -5 + 1.9 * breath, 0),
             pelvis_rot=(0, 1.5 * math.sin(w * t + .4), 1.8 * shift),
             torso_rot=(3 + .8 * math.sin(w * t - .5), 0, -1.2 * shift),
             torso_scale=(1 - .005 * math.sin(w * t - .4), 1 + .011 * math.sin(w * t - .4),
                          1 - .005 * math.sin(w * t - .4)),
             head_rot=(-2 + 1.4 * math.sin(w * t - 1.0), 3.5 * math.sin(2 * w * t + .8), 1.5 * shift),
             head_off=(0, .8 * math.sin(w * t - 1.2), 0))
    for key, s in SIDE.items():
        lag = .14 if s < 0 else 0.
        P['hand_' + key] = np.array([s * (41 + 1.2 * math.sin(w * t + s * .3 - .6 - lag)),
                                     -34 + 1.8 * math.sin(w * t - .7 - lag),
                                     7 + 1.0 * math.cos(w * t - lag)])
    return P


READY = idle(0)


def ready(**changes):
    P = {k: (v.copy() if np.ndim(v) else v) for k, v in READY.items()}
    for k, v in changes.items():
        if k not in P:
            raise KeyError(k)
        P[k] = np.array(v, float) if np.ndim(v) else float(v)
    return P


WALK_BOUNCE = [(0, -25.), (3, -23.), (7, -13.), (11, -5.), (16, -1.), (21, -4.), (25, -11.),
               (29, -21.), (32, -25.)]
WALK_STRETCH = [(0, 0.), (5, .6), (8, 1.), (12, .3), (16, 0.), (26, 0.), (32, 0.)]


def walk_leg(q):
    """Leg phase q (0 = this foot's contact) -> (x scale, z, y, pitch) for a 64-tick walk."""
    if q < 32:
        z = 20 - 40 * q / 32
        pitch = interp([(0, -8.), (3, 0.), (24, 0.), (32, 28.)], q)
        p = planted(0., z, pitch)
        return p[2], p[1], pitch
    u = (q - 32) / 32
    z0 = planted(0., -20., 28.)
    z1 = planted(0., 20., -8.)
    z = z0[2] + (z1[2] - z0[2]) * smooth(u)
    lift = interp([(0, z0[1]), (.3, ANKLE_Y + 19), (.55, ANKLE_Y + 17), (.85, ANKLE_Y + 6), (1, z1[1])], u)
    pitch = interp([(0, 28.), (.3, 12.), (.7, -6.), (1, -8.)], u)
    return z, lift, pitch


def walk(t):
    n = CLIP_TICKS['WALK']
    w = 2 * math.pi / n
    y = interp(WALK_BOUNCE, t, 32)
    low = lambda tt: -interp(WALK_BOUNCE, tt, 32) / 25.  # noqa: E731
    st = interp(WALK_STRETCH, t, 32)
    lo1 = low(t - 1)
    P = pose(root_off=(3 * math.sin(w * t), .86 * y, 0),
             pelvis_rot=(2, -7 * math.cos(w * t), -3 * math.sin(w * t)),
             torso_rot=(5 + 4 * lo1, 5 * math.cos(w * t), 0),
             torso_scale=(1 + .022 * lo1 - .012 * st, 1 - .044 * lo1 + .024 * st, 1 + .022 * lo1 - .012 * st),
             head_rot=(-2 + 5 * low(t - 2) - 2 * st, 17 * math.cos(w * t), 3 * math.cos(w * t)),
             head_off=(0, -5 * low(t - 2), 0))
    for key, s in SIDE.items():
        pump, back, out = (s * 14., 4., 40.), (s * 30., -32., -30.), (s * 56., -12., 4.)
        seq = [(0, pump), (16, out), (32, back), (48, out)] if s < 0 else \
              [(0, back), (16, out), (32, pump), (48, out)]
        lag = 2 if s < 0 else 0
        P['hand_' + key] = hand_interp(seq, t - lag, s, n)
        P['epole_' + key] = np.array([s * .45, 0., 0.])
        q = (t + (0 if s > 0 else 32)) % n
        z, ly, pitch = walk_leg(q)
        P['foot_' + key] = np.array([s * (19 if q < 32 else 17), ly, z])
        P['fpitch_' + key] = pitch
        P['fyaw_' + key] = 8.
        P['kpole_' + key] = np.array([s * .25, 0., 0.])
    return P


RUN_BOUNCE = [(0, -12.), (3, -27.), (6, -6.), (8, 8.), (10, 3.), (12, -12.)]
RUN_SQUASH = [(0, 1.), (2, .95), (3, .92), (5, 1.03), (6, 1.07), (8, 1.04), (10, 1.), (12, 1.)]


def run_leg(q):
    """Leg phase q (0 = contact) -> (z, y, pitch) for the 24-tick run."""
    c0 = planted(0., 27., -10.)
    c3 = planted(0., 12., 0.)
    c6 = planted(0., -18., 40.)
    keys = [(0, (c0[2], c0[1], -10.)), (3, (c3[2], c3[1], 0.)), (6, (c6[2], c6[1], 40.)),
            (8, (-34., 46., 75.)), (12, (-30., 44., 95.)), (15, (-8., 34., 50.)),
            (18, (24., 44., 15.)), (21, (31., 40., -10.)), (24, (c0[2], c0[1], -10.))]
    z, y, p = interp(keys, q, 24)
    return z, max(y, ANKLE_Y - 1.), p


def run(t):
    n = CLIP_TICKS['RUN']
    w = 2 * math.pi / n
    y = interp(RUN_BOUNCE, t, 12)
    sq = interp(RUN_SQUASH, t, 12)
    yh = interp(RUN_BOUNCE, t - 2, 12)
    P = pose(root_off=(2 * math.sin(w * t), y, 0),
             pelvis_rot=(8, -6 * math.cos(w * t), -2 * math.sin(w * t)),
             torso_rot=(12, 10 * math.cos(w * t), 0),
             torso_scale=(1 + (1 - sq) * .5, sq, 1 + (1 - sq) * .5),
             head_rot=(-10 + .15 * -yh, 6 * math.cos(w * t + math.pi * .1), 3 * math.cos(w * t)),
             head_off=(0, .18 * (yh - y) + 3 * max(0, sq - 1) / .07, 0))
    for key, s in SIDE.items():
        fwd, back = (s * 12., 26., 30.), (s * 26., -20., -32.)
        mid_f, mid_b = (s * 30., 6., 4.), (s * 32., -6., -4.)
        seq = [(0, fwd), (6, mid_b), (12, back), (18, mid_f)] if s < 0 else \
              [(0, back), (6, mid_f), (12, fwd), (18, mid_b)]
        lag = 1 if s < 0 else 0
        P['hand_' + key] = hand_interp(seq, t - lag, s, n)
        P['epole_' + key] = np.array([s * .45, 0., 0.])
        q = (t + (0 if s > 0 else 12)) % n
        z, ly, pitch = run_leg(q)
        P['foot_' + key] = np.array([s * 17., ly, z])
        P['fpitch_' + key] = pitch
        P['fyaw_' + key] = 4.
        P['kpole_' + key] = np.array([s * .2, 0., 0.])
    return P


def fall(t):
    n = CLIP_TICKS['FALL']
    angle = math.tau * t / n
    beat = math.sin(angle)
    P = pose(root_off=(1.5 * beat, 1.7 * beat, 0),
             pelvis_rot=(-5, -4 * beat, 2 * beat),
             torso_rot=(-3 + 2 * beat, -9 + 3 * beat, -3),
             torso_scale=(1, 1 + .014 * beat, 1),
             head_rot=(12 + 3 * math.sin(angle - .8), 13 - 5 * beat, 4),
             head_off=(0, 1.5 * math.sin(angle - 1.), 0))
    for key, s in SIDE.items():
        # The helmet is wider than the shoulders. Split the raised gloves in
        # depth and circle along its lower rim so they read from the match camera.
        flutter = 2 * angle + s * .65
        P['hand_' + key] = np.array([s * (54 + 3 * math.cos(flutter)),
                                     30 + s * 4 + 9 * math.sin(flutter),
                                     s * (43 + 6 * math.cos(flutter))])
        P['epole_' + key] = np.array([s * .45, 0., 0.])
        paddle = angle + (0. if s > 0 else math.pi)
        P['foot_' + key] = np.array([s * (18 + 3 * math.cos(paddle)),
                                     -54 + 11 * math.sin(paddle), 3 + 23 * math.cos(paddle)])
        P['fpitch_' + key] = 26 - 23 * math.cos(paddle) - 10 * math.sin(paddle)
        P['fyaw_' + key] = 10.
        P['kpole_' + key] = np.array([s * .2, 0., 0.])
    return P


FALL0 = fall(0)


def air(**changes):
    """A pelvis-frame air pose starting from the fall pose."""
    P = {k: (v.copy() if np.ndim(v) else v) for k, v in FALL0.items()}
    for k, v in changes.items():
        if k not in P:
            raise KeyError(k)
        P[k] = np.array(v, float) if np.ndim(v) else float(v)
    return P


def jump_squat(t):
    s1 = dict(root_off=(READY['root_off'][0], -18, 0), torso_scale=(1.04, .92, 1.04),
              head_off=(0, -3, 0), head_rot=(2, 0, 0),
              **sides(lambda k, s: {'hand_' + k: (s * 38., -36., -2.), 'kpole_' + k: (s * .5, 0., 0.)}))
    s4 = dict(root_off=(0, -32, 0), torso_scale=(1.07, .86, 1.07), torso_rot=(8, 0, 0),
              head_off=(0, -8, 0), head_rot=(6, 0, 0),
              **sides(lambda k, s: {'hand_' + k: (s * 32., -40., -12.), 'kpole_' + k: (s * .5, 0., 0.),
                                    'foot_' + k: (s * 23., ANKLE_Y, s * 3.)}))
    keys = [(0, READY), (1, ready(**s1)), (3, ready(**{**s4, 'root_off': (0, -30, 0)})), (4, ready(**s4))]
    return key_poses(keys, t)


def jump(t):
    t0 = air(root_off=(0, -12, 0), torso_scale=(1.03, .95, 1.03), head_off=(0, -6, 0), head_rot=(6, 0, 0),
             **sides(lambda k, s: {'hand_' + k: (s * 34., -28., -5.), 'foot_' + k: (s * 18., -64., 4.),
                                   'fpitch_' + k: 10.}))
    t2 = air(root_off=(0, 4, 0), torso_scale=(.95, 1.10, .95), head_off=(0, 2, 0), head_rot=(-10, 0, 0),
             **sides(lambda k, s: {'hand_' + k: (s * 53., 56., s * 37.), 'epole_' + k: (s * .45, 0., 0.),
                                   'foot_' + k: (s * 11., -74., -6.), 'fpitch_' + k: 50.}))
    t6 = air(root_off=(0, 3, 0), torso_scale=(.98, 1.04, .98), head_off=(0, 4, 0), head_rot=(-6, 0, 0),
             foot_a=(15., -34., 18.), fpitch_a=20., foot_b=(-12., -66., -14.), fpitch_b=40.,
             **sides(lambda k, s: {'hand_' + k: (s * 57., 46., s * 34.), 'epole_' + k: (s * .45, 0., 0.)}))
    t10 = air(root_off=(0, 2, 0), torso_scale=(1, 1.02, 1), head_off=(0, 1, 0), head_rot=(-3, 0, 0),
              foot_a=(17., -40., 14.), fpitch_a=18., foot_b=(-13., -62., -10.), fpitch_b=34.,
              **sides(lambda k, s: {'hand_' + k: (s * 61., 31., s * 24.), 'epole_' + k: (s * .45, 0., 0.)}))
    apex = air(root_off=(0, 3, 0), torso_scale=(1.01, .99, 1.01), head_rot=(2, 0, 0),
               **sides(lambda k, s: {'hand_' + k: (s * 60., 22., 2.), 'epole_' + k: (s * .45, 0., 0.),
                                     'foot_' + k: (s * 30., -56., s * 7.), 'fpitch_' + k: 20.}))
    apex2 = {**apex, 'root_off': np.array([0, 1.5, 0])}
    # Three frames of stretch (2-4); the fists finish their throw at frame 3.
    t2a = {**t2, **sides(lambda k, s: {'hand_' + k: np.array([s * 42., 38., s * 49.])})}
    t1 = {**lerp_pose(t0, t2, .45), **sides(lambda k, s: {'hand_' + k: np.array([s * 33., 1., s * 39.])})}
    keys = [(0, t0), (1, t1), (2, t2a), (3, t2), (4, t2), (6, t6), (10, t10), (13, apex), (16, apex2),
            (22, fall(22 - 28 + 30)), (28, FALL0)]
    return key_poses(keys, t)


def jump_aerial(t):
    """Tucked forward somersault, 360 degrees, untucking into the fall pose."""
    tuck = air(torso_rot=(20, 0, 0), torso_scale=(1.05, .92, 1.05), head_rot=(25, 0, 0), head_off=(0, -6, 0),
               **sides(lambda k, s: {'hand_' + k: (s * 20., -26., 36.), 'epole_' + k: (s * .45, 0., 0.),
                                     'foot_' + k: (s * 14., -32., 26.), 'fpitch_' + k: 30.,
                                     'kpole_' + k: (s * .3, 0., 0.)}))
    kick = air(torso_scale=(.97, 1.06, .97), head_rot=(-6, 0, 0),
               **sides(lambda k, s: {'hand_' + k: (s * 54., 49., s * 36.), 'foot_' + k: (s * 13., -70., -4.),
                                     'fpitch_' + k: 45.}))
    keys = [(0, kick), (2, kick), (5, tuck), (17, tuck), (21, fall(21 - 24 + 30)), (24, FALL0)]
    P = key_poses(keys, t)
    phi = 360. * smooth((t - 2) / 17.)
    c = np.array([0., 38., 0.])
    R = rx(math.radians(phi))
    P['root_rot'] = np.array([phi, 0., 0.])
    P['root_off'] = P['root_off'] + c - R @ c
    return P


def land(t):
    def sq(depth, scale, head, splay):
        return dict(root_off=(0, depth, 0), torso_scale=(1 + (1 - scale) * .55, scale, 1 + (1 - scale) * .55),
                    torso_rot=(7, 0, 0), head_off=(0, head, 0), head_rot=(8, 0, 0),
                    **sides(lambda k, s: {'hand_' + k: (s * 48., -24., 10.), 'kpole_' + k: (s * .55, 0., 0.),
                                          'foot_' + k: (s * splay, ANKLE_Y, s * 2.), 'fyaw_' + k: 22.}))
    k0 = ready(**sq(-36, .86, -6, 27))
    k1 = ready(**sq(-39, .84, -10, 27))
    k2 = ready(**sq(-37, .85, -10, 27))
    # Boots take the hit before the gloves drop past the helmet. Catch the
    # incoming fall silhouette, then let the arms swing down through the rebound.
    for key, side in SIDE.items():
        k0['hand_' + key] = np.array([side * 52., 31., side * 40.])
        k1['hand_' + key] = np.array([side * 53., 23., side * 39.])
        k2['hand_' + key] = np.array([side * 50., 10., side * 37.])
    over = ready(root_off=(0, -2, 0), torso_scale=(.97, 1.05, .97), head_off=(0, 3, 0), head_rot=(-3, 0, 0),
                 **sides(lambda k, s: {'hand_' + k: (s * 46., -12., 6.), 'foot_' + k: (s * 24., ANKLE_Y, s * 2.),
                                       'fyaw_' + k: 18.}))
    k5 = ready(root_off=(0, -10, 0), torso_scale=(1.02, .96, 1.02), head_off=(0, -2, 0),
               **sides(lambda k, s: {'foot_' + k: (s * 24., ANKLE_Y, s * 2.5), 'fyaw_' + k: 14.}))
    k8 = ready(root_off=(0, -3, 0), head_off=(0, 1, 0))
    rise = lerp_pose(k2, over, .55)
    keys = [(0, k0), (1, k1), (2, k2), (3, rise), (4, over), (6, k5), (9, k8), (12, READY)]
    return key_poses(keys, t)


def dash(t):
    antic = ready(root_off=(0, -14, 0), torso_rot=(-10, 0, 0), torso_scale=(1.04, .92, 1.04),
                  head_off=(0, -3, 0), head_rot=(4, 0, 0),
                  **sides(lambda k, s: {'hand_' + k: (s * 34., -26., 16.)}))
    lunge = ready(root_off=(0, -6, 0), pelvis_rot=(8, 0, 0), torso_rot=(22, 0, 0),
                  torso_scale=(.96, 1.08, .96), head_rot=(-14, 0, 0), head_off=(0, -2, 0),
                  foot_a=planted(14., 22., -8.), fpitch_a=-8., foot_b=planted(-15., -16., 40.), fpitch_b=40.,
                  **sides(lambda k, s: {'hand_' + k: (s * 24., -4., -44.), 'epole_' + k: (s * .45, 0., 0.),
                                        'fyaw_' + k: 4.}))
    reach = ready(root_off=(0, -5, 0), pelvis_rot=(8, 0, 0), torso_rot=(18, 0, 0),
                  torso_scale=(.97, 1.06, .97), head_rot=(-12, 0, 0), head_off=(0, 2, 0),
                  foot_a=planted(14., 18., 0.), fpitch_a=0., foot_b=(-14., 50., -34.), fpitch_b=75.,
                  **sides(lambda k, s: {'hand_' + k: (s * 26., 2., -40.), 'epole_' + k: (s * .45, 0., 0.),
                                        'fyaw_' + k: 4.}))
    t = float(t)
    if t <= 9:
        return key_poses([(0, READY), (2, antic), (5, lunge), (9, reach)], t)
    w = smooth((t - 9) / 7)
    return lerp_pose(key_poses([(0, READY), (2, antic), (5, lunge), (9, reach)], 9.), run(t - 16 + 24), w)


def windmill(s, u):
    """A forward arm windmill in the torso frame; u in [0, 1] is one turn,
    0 at the bottom, then back, over the top and forward."""
    a = 2 * math.pi * u
    return np.array([s * 30., 12 - 44 * math.cos(a), -40 * math.sin(a)])


def windmill_phase(h):
    """The windmill turn fraction nearest a torso-frame hand target."""
    return (math.atan2(-h[2] / 40., (12 - h[1]) / 44.) / (2 * math.pi)) % 1.


def brake(t):
    t = float(t)
    lean = dict(root_off=(0, -14, 0), pelvis_rot=(-6, 0, 0), torso_rot=(-14, 0, 0),
                torso_scale=(1.03, .95, 1.03), head_rot=(10, 0, 0), head_off=(0, -3, 0),
                foot_a=planted(19., 28., -14., 6.), fpitch_a=-14., foot_b=planted(-19., 14., -8., 6.),
                fpitch_b=-8., **sides(lambda k, s: {'fyaw_' + k: 6., 'epole_' + k: (s * .45, 0., 0.)}))
    over = dict(root_off=(0, -5, 0), pelvis_rot=(4, 0, 0), torso_rot=(14, 0, 0), torso_scale=(.98, 1.04, .98),
                head_rot=(-8, 0, 0), head_off=(0, 2, 0), foot_a=planted(19., 20., 0.), foot_b=planted(-21., 8., 0.),
                **sides(lambda k, s: {'hand_' + k: (s * 40., -24., 22.)}))
    settle = dict(root_off=(0, -11, 0), torso_scale=(1.03, .94, 1.03), head_off=(0, -3, 0), head_rot=(4, 0, 0),
                  foot_a=planted(21., 8., 0.), foot_b=planted(-21., 0., 0.))
    k0 = ready(**lean)
    lean0 = {**lean, 'root_off': (0, -10, 0), 'torso_rot': (-6, 0, 0), 'pelvis_rot': (0, 0, 0)}
    keys = [(0, ready(**lean0)), (3, k0), (6, ready(**{**lean, 'torso_rot': (-17, 0, 0)})),
            (11, ready(**over)), (13, ready(**settle)), (16, READY)]
    P = key_poses(keys, t)
    u0 = {key: windmill_phase(READY['hand_' + key]) for key in SIDE}
    if t <= 9:
        for key, s in SIDE.items():
            lag = 2 if s < 0 else 0
            u = max(t - lag, 0.) / 8.
            P['hand_' + key] = windmill(s, u0[key] + u)
            if t < 2:
                P['hand_' + key] = hand_lerp(READY['hand_' + key], P['hand_' + key], smooth(t / 2), s)
    else:
        end = {key: windmill(s, u0[key] + (9. - (2 if s < 0 else 0)) / 8.) for key, s in SIDE.items()}
        w = smooth((t - 9) / 7)
        for key, s in SIDE.items():
            P['hand_' + key] = hand_lerp(end[key], P['hand_' + key], w, s)
    return P


def turn(t):
    squash = ready(root_off=(0, -13, 0), torso_scale=(1.04, .92, 1.04), head_off=(0, -4, 0), head_rot=(5, 0, 0),
                   **sides(lambda k, s: {'hand_' + k: (s * 30., -30., 10.)}))
    hop = ready(root_off=(0, 7, 0), torso_scale=(.97, 1.05, .97), head_off=(0, 3, 0), head_rot=(-4, 0, 0),
                **sides(lambda k, s: {'hand_' + k: (s * 54., -6., 0.), 'foot_' + k: (s * 19., ANKLE_Y + 11, s * 2.),
                                      'fpitch_' + k: 20.}))
    land_ = ready(root_off=(0, -11, 0), torso_scale=(1.03, .94, 1.03), head_off=(0, -3, 0), head_rot=(3, 0, 0))
    keys = [(0, READY), (3, squash), (5, hop), (7, hop), (9, land_), (12, READY)]
    return key_poses(keys, t)


def run_turn(t):
    t = float(t)
    skid = dict(root_off=(0, -16, 0), pelvis_rot=(-8, 0, 0), torso_rot=(-14, 0, 0),
                torso_scale=(1.03, .94, 1.03), head_rot=(10, 0, 0), head_off=(0, -3, 0),
                foot_a=planted(19., 30., -14., 6.), fpitch_a=-14., foot_b=planted(-19., 16., -8., 6.),
                fpitch_b=-8., **sides(lambda k, s: {'fyaw_' + k: 6., 'epole_' + k: (s * .45, 0., 0.)}))
    crouch = dict(root_off=(0, -20, 0), torso_rot=(4, 0, 0), torso_scale=(1.05, .9, 1.05), head_off=(0, -6, 0),
                  head_rot=(4, 0, 0), foot_a=planted(20., 10., 0.), foot_b=planted(-20., -4., 0.),
                  **sides(lambda k, s: {'hand_' + k: (s * 36., -30., -6.)}))
    keys = [(0, run(0)), (3, ready(**skid)), (9, ready(**{**skid, 'torso_rot': (-20, 0, 0)})),
            (12, ready(**crouch))]
    if t <= 12:
        P = key_poses(keys, t)
        if t <= 11:
            start = run(0)
            for key, s in SIDE.items():
                lag = 2 if s < 0 else 0
                u = max(t - 1 - lag, 0.) / 10.
                w = smooth(t / 3) * (1 - smooth((t - 9) / 2.5))
                mill = windmill(s, windmill_phase(start['hand_' + key]) + u)
                P['hand_' + key] = hand_lerp(P['hand_' + key], mill, w, s)
        return P
    w = smooth((t - 12) / 6)
    return lerp_pose(key_poses(keys, 12.), run(t - 18 + 24), w)


CLIPS = dict(IDLE=idle, WALK=walk, RUN=run, DASH=dash, BRAKE=brake, TURN=turn, RUN_TURN=run_turn,
             JUMP_SQUAT=jump_squat, JUMP=jump, JUMP_AERIAL=jump_aerial, FALL=fall, LAND=land)


def frames(slot):
    n = CLIP_TICKS[slot]
    out = [CLIPS[slot](t) for t in range(n + 1)]
    if slot not in AIR:
        for P in out:
            for key in SIDE:
                f = np.array(P['foot_' + key], float)
                f[1] = sole_lift(f[1], P['fpitch_' + key])
                P['foot_' + key] = f
    return out


def solve_clip(rig, slot):
    return rig.values(frames(slot), 'pelvis' if slot in AIR else 'world')
