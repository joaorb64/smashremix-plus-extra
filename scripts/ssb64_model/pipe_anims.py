"""Inside Blender: generate a fighter's pipe animations from his idle and walk (n64_panel.py: Action
Editor > N64 Animation > Generate Pipe Animations).

    EnterPipe (generated)     33 frames: idle turned to the screen, shrinking to fit, sinking into the pipe
    ExitPipe (generated)      41 frames: the same coming out, back to full size and to his idle
    ExitPipeWalk (generated)  41 frames: from 60% size behind the wall, walking out (whole walk cycles)

The game only turns the fighter (TopN: to the screen over 8 frames going in; facing the screen until
frame 30 coming out; sideways for the wall exit), so the animation does the moving, on joint_00, like
the vanilla files. The new actions are ordinary ones: edit them, then Save Animation .bin (flags 0).

The idle is turned so its shoulders face the screen (the head then the rest of the way); "square up"
turns it by the hips instead and then squares the chest (side-on stances twisted at the waist). He is
centred on the pipe and shrunk until the smallest circle round him fits the pipe's radius (what is
visible in the viewport is measured: hide what the game hides).
"""
import math
import os
import tempfile

import bpy
import numpy as np

import anim_load as AL
import blend_gamespace as BGS
import figatree as FT
import jointanim as JA
import jointattrs as JAT

ENTER, EXIT, WALK = 33, 41, 41          # the game's lengths
SHRINK_END, GROW_START = 22, 14
PIPE_RADIUS = 215.0                     # game units: Mushroom Kingdom's pipe (shaft 234, 216 at its flat sides)
MIN_SCALE = 0.5


# ---------------------------------------------------------------- math (poses: {joint: 4x4 local, game space})
def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def yaw_m(a):
    R = np.eye(4)
    R[:3, :3] = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    return R


def _quat(R):
    from mathutils import Matrix
    return np.array(Matrix(R.tolist()).to_quaternion())


def _qmat(q):
    from mathutils import Quaternion
    return np.array(Quaternion(q).to_matrix())


def blend(a, b, w):
    out = {}
    for j in a:
        A, B = a[j], b[j]
        sa, sb = np.linalg.norm(A[:3, :3], axis=0), np.linalg.norm(B[:3, :3], axis=0)
        qa, qb = _quat(A[:3, :3] / sa), _quat(B[:3, :3] / sb)
        d = float(qa @ qb)
        if d < 0:
            qb, d = -qb, -d
        if d > 0.9995:
            q = qa + w * (qb - qa)
        else:
            th = math.acos(d)
            q = (math.sin((1 - w) * th) * qa + math.sin(w * th) * qb) / math.sin(th)
        M = np.eye(4)
        M[:3, :3] = _qmat(q / np.linalg.norm(q)) * (sa * (1 - w) + sb * w)
        M[:3, 3] = A[:3, 3] * (1 - w) + B[:3, 3] * w
        out[j] = M
    return out


def shift(p, d):
    p = dict(p)
    p[0] = p[0].copy()
    p[0][:3, 3] += d
    return p


def shrink(p, s):
    """The whole fighter at size s (about the floor under the pipe's centre)."""
    p = dict(p)
    p[0] = np.diag([s, s, s, 1.0]) @ p[0]
    return p


# ---------------------------------------------------------------- the fighter
class Rig:
    def __init__(self, f):
        J = f.details['hi']['joints']
        self.parent = {j.index: j.parent for j in J}
        self.rest = {}
        for j in J:
            L = JA.matrix(JA.rest_values(j))
            self.rest[j.index] = L if j.parent is None else self.rest[j.parent] @ L
        at = JAT.joint_attrs(f)
        lock = at['animlock']
        self.locked = {i for i in range(64) if lock[i // 32] >> (31 - i % 32) & 1}
        hidden = {0} | {h[0] - 4 for h in at['hidden'] if h[0] >= 4}
        self.limbs = self._limbs(hidden | {at['item_heavy'] - 4, at['item_light'] - 4})

    def depth(self, j):
        d = 0
        while self.parent.get(j) is not None:
            j, d = self.parent[j], d + 1
        return d

    def world(self, pose):
        W = {}
        for j in sorted(self.parent, key=self.depth):
            p = self.parent[j]
            W[j] = pose[j] if p is None else W[p] @ pose[j]
        return W

    def _limbs(self, hidden):
        """{'armL', 'armR', 'legL', 'legR': joints from the torso out, 'head'}: from the leaves of the joint
        tree (feet the lowest, one per side; hands the most lateral of the others). None if it has no such."""
        pos = {j: M[:3, 3] for j, M in self.rest.items()}
        kids = {j: [k for k, p in self.parent.items() if p == j and k not in hidden] for j in self.parent}
        leaves = [j for j in self.parent if not kids[j] and j not in hidden and self.parent[j] not in (None, 0)]

        def above(a, b):
            while self.parent.get(b) is not None:
                b = self.parent[b]
                if b == a:
                    return True
            return False
        try:
            feet = sorted(leaves, key=lambda j: pos[j][1])
            fl = [[j for j in feet if pos[j][0] > 0][0], [j for j in feet if pos[j][0] < 0][0]]
            rest = [j for j in leaves if j not in fl and pos[j][1] > min(pos[k][1] for k in fl) + 30]
            ends = fl + [max((j for j in rest if pos[j][0] > 0), key=lambda j: pos[j][0]),
                         min((j for j in rest if pos[j][0] < 0), key=lambda j: pos[j][0])]
        except (IndexError, ValueError):
            return None

        def chain(leaf):
            c, j = [leaf], leaf
            while self.parent[j] is not None:
                p = self.parent[j]
                if any(e != leaf and above(p, e) for e in ends):
                    break
                c.append(p)
                j = p
            return c[::-1]
        out = dict(legL=chain(ends[0]), legR=chain(ends[1]), armL=chain(ends[2]), armR=chain(ends[3]))
        used = {j for c in out.values() for j in c}
        torso = [j for j in self.parent if j not in used and j not in hidden and abs(pos[j][0]) < 30]
        out['head'] = max(torso, key=lambda j: pos[j][1]) if torso else None
        return out

    def turn_joint(self, p, j, a):
        if j is None or j in self.locked or self.parent[j] is None:
            return p
        W = self.world(p)
        M = W[j].copy()
        M[:3, :3] = yaw_m(a)[:3, :3] @ M[:3, :3]
        p = dict(p)
        p[j] = np.linalg.inv(W[self.parent[j]]) @ M
        return p

    def line_yaw(self, W, a, b):
        """The turn that brings the line between the second joints of limbs a and b onto +x."""
        L = self.limbs
        v = W[L[a][min(1, len(L[a]) - 1)]][:3, 3] - W[L[b][min(1, len(L[b]) - 1)]][:3, 3]
        return math.atan2(v[2], v[0])


def sample(gs, act):
    """Every frame of an action as poses {joint index: local 4x4}."""
    gs.use(act)
    f0, f1 = BGS.key_range(act)
    out = []
    for fr in range(f0, f1 + 1):
        s = gs.sample(fr)
        out.append({int(b[6:]): L for b, L in s.items() if b.startswith('joint_')})
    return out


def mesh_points(gs, act, frames=24):
    """(points seen from above (x, z), height at the first frame) of the visible meshes over the action,
    game space (unscaled)."""
    arm = gs.arm
    meshes = [o for o in bpy.context.view_layer.objects if o.type == 'MESH' and o.visible_get()
              and any(m.type == 'ARMATURE' and m.object == arm for m in o.modifiers)]
    if not meshes:
        raise RuntimeError('no visible mesh on the fighter')
    gs.use(act)
    f0, f1 = BGS.key_range(act)
    inv = np.array(arm.matrix_world.inverted())
    pts, top = [], None
    for fr in range(f0, f1 + 1, max(1, (f1 - f0 + 1) // frames)):
        bpy.context.scene.frame_set(fr)
        dg = bpy.context.evaluated_depsgraph_get()
        P = []
        for o in meshes:
            e = o.evaluated_get(dg)
            me = e.to_mesh()
            co = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get('co', co)
            M = inv @ np.array(e.matrix_world)
            P.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
            e.to_mesh_clear()
        P = np.concatenate(P)
        P = np.stack([P[:, 0], P[:, 2], -P[:, 1]], axis=1)          # Blender -> game (Y up)
        pts.append(P[:, [0, 2]])
        if top is None:
            top = float(P[:, 1].max())
    return np.concatenate(pts), top


def enclosing_circle(P):
    c = (P.min(0) + P.max(0)) / 2
    for k in range(1, 400):
        far = P[np.argmax(np.linalg.norm(P - c, axis=1))]
        c = c + (far - c) / (k + 1)
    return c, float(np.linalg.norm(P - c, axis=1).max())


def front_idle(rig, idle, square_up, extra_turn):
    """-> (the idle's poses turned to the screen, the turn)."""
    L = rig.limbs
    yaw, chest_yaw, head_yaw, chest, head = math.radians(extra_turn), 0.0, 0.0, None, None
    if L is not None:
        W = rig.world(idle[0])
        shoulders = rig.line_yaw(W, 'armL', 'armR')
        body = shoulders
        if square_up:
            body = rig.line_yaw(W, 'legL', 'legR')
            chest, chest_yaw = rig.parent[L['armL'][0]], shoulders - body
        yaw += body
        head = L['head']
        if head is not None:
            gaze = (yaw_m(body + chest_yaw)[:3, :3] @ W[head][:3, :3] @ np.linalg.inv(rig.rest[head][:3, :3])) \
                @ np.array([0.0, 0.0, 1.0])
            head_yaw = -math.atan2(gaze[0], gaze[2])
    out = []
    for p in idle:
        p = dict(p)
        p[0] = yaw_m(yaw) @ p[0]
        if chest_yaw:
            p = rig.turn_joint(p, chest, chest_yaw)
        p = rig.turn_joint(p, head, head_yaw)
        out.append(p)
    return out, yaw


# ---------------------------------------------------------------- the animations
def enter_pipe(front, idle0, sc, depth):
    out = []
    for k in range(ENTER):
        p = blend(idle0, front[k % len(front)], smooth(k / 7.0))
        p = shrink(p, 1.0 + (sc - 1.0) * smooth(k / SHRINK_END))
        u = min(max((k - 7) / (ENTER - 1 - 7), 0.0), 1.0)
        out.append(shift(p, np.array([0.0, -depth * u ** 1.5, 0.0])))
    return out


def exit_pipe(front, idle0, sc, depth):
    out = []
    for k in range(EXIT):
        p = front[k % len(front)]
        if k > 29:                                       # the game turns him sideways from here
            p = blend(p, idle0, smooth((k - 29) / (EXIT - 1 - 29)))
        p = shrink(p, sc + (1.0 - sc) * smooth((k - GROW_START) / (EXIT - 1 - GROW_START)))
        out.append(shift(p, np.array([0.0, -depth * (1.0 - min(k / 28.0, 1.0)) ** 1.7, 0.0])))
    return out


def exit_pipe_walk(rig, walk, distance):
    n = max(len(walk) - 1, 1)
    end, s0, loops = WALK - 1, 0.6, 1
    if rig.limbs is not None:
        W = [rig.world(p) for p in walk]
        stride = np.mean([np.ptp([w[rig.limbs[k][-1]][2, 3] for w in W]) for k in ('legL', 'legR')])
        if stride > 1:                                    # whole cycles, nearest to the feet not sliding
            loops = max(1, round(distance / 0.8 / (2.0 * stride / n) / n))
    out = []
    for k in range(WALK):
        u = (k * loops * n / end) % n
        i = int(u)
        p = blend(walk[i], walk[min(i + 1, len(walk) - 1)], u - i)
        p = shrink(p, s0 + (1.0 - s0) * smooth(k / end))
        out.append(shift(p, np.array([0.0, 0.0, -distance * (1.0 - k / end)])))
    return out


def to_action(f, rig, arm, export_dir, poses, name):
    """Poses -> a new action (through the animation file format, like Load Animation .bin)."""
    in_file = {g - 4 for g in FT.joint_order(f, 0) if g >= 4}
    vals, prev = {}, {}
    for pose in poses:
        for j, L in pose.items():
            if j in rig.locked or j not in in_file:
                continue
            d = prev[j] = JA.decompose(L, prev.get(j))
            for k in JA.EDITABLE:
                vals.setdefault(f'joint_{j:02d}', {}).setdefault(k, []).append(float(d[k]))
    data = FT.encode_animation(f, FT.written_flags(0), vals, len(poses))
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, 'a.bin')
        with open(path, 'wb') as fh:
            fh.write(data)
        old = bpy.data.actions.get(name)
        if old is not None:
            bpy.data.actions.remove(old)
        act = AL.load_bin(arm, path, export_dir, 0, name)[0]
    del act['n64_source']                                 # (a temporary file: not where to save it)
    return act


def make(export_dir, idle_act, walk_act, square_up=False, extra_turn=0.0, radius=PIPE_RADIUS,
         distance=400.0):
    """-> ([new actions], size in the pipe). walk_act None: no ExitPipeWalk."""
    f = AL.load_fighter(export_dir)
    gs = BGS._GameSpace.make(export_dir)
    if gs is None:
        raise RuntimeError('no N64 fighter armature, or the export has no model.gltf')
    rig = Rig(f)
    restore = gs.keep()
    try:
        idle = sample(gs, idle_act)
        walk = sample(gs, walk_act) if walk_act is not None else None
        pts, top = mesh_points(gs, idle_act)
    finally:
        restore()
    size = struct_size(f)
    c, r = enclosing_circle(pts)
    sc = max(MIN_SCALE, min(1.0, radius / (r * size)))
    front, yaw = front_idle(rig, idle, square_up, extra_turn)
    cx, _, cz = yaw_m(yaw)[:3, :3] @ np.array([c[0], 0.0, c[1]])
    front = [shift(p, np.array([-cx, 0.0, -cz])) for p in front]
    depth = top * sc + 60.0                               # all of him below the pipe's rim
    made = [('EnterPipe (generated)', enter_pipe(front, idle[0], sc, depth)),
            ('ExitPipe (generated)', exit_pipe(front, idle[0], sc, depth))]
    if walk is not None:
        made.append(('ExitPipeWalk (generated)', exit_pipe_walk(rig, walk, distance)))
    return [to_action(f, rig, gs.arm, export_dir, poses, name) for name, poses in made], sc


def struct_size(f):
    """attr->size: the game draws the fighter that much bigger than his model."""
    import struct
    v = struct.unpack_from('>f', f.main, f.attr)[0]
    return v if 0.01 < v < 100 else 1.0
