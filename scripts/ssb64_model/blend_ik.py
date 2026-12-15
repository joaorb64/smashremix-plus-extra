"""Easy IK for the fighter armature (arms and legs): control bones the animator drags, switched on per limb.

build(arm) (the export, build_blend.py) finds each limb's three pivots (shoulder / elbow / wrist, hip / knee / ankle) and adds
  IK_<limb>        a control at the wrist / ankle (its orientation = the hand / foot's: rotate it to turn the hand)
  IK_<limb>_pole   where the elbow / knee points
with constraints 'N64 IK' (a 2-bone IK on the forearm / shin) and 'N64 IK Rot' (hand / foot copy the control's
rotation) on the game's bones, both driven by the control's custom property "ik" (0 = off: the game bones play their own
keys as before, 1 = on). Switching on jumps the limb to the control: "Snap IK" (snap()) first puts the control and the
pole where the limb is now. Save Animation samples the solved pose (blend_gamespace.keep leaves 'N64 IK' constraints on),
so the saved .bin has plain rotations. The controls are not game joints: the import never sees them (strip()).

Which limbs: legs from the fighter's foot IK thigh joints (Armature > N64 Fighter Joints), arms from the light item joint
(the right hand's holder; the other arm is its mirror). Limbs whose bones don't make a clean 3-pivot chain are skipped."""
import json
import math
import re

import bpy
import mathutils

V = mathutils.Vector
TOL = 2.0
MIN_SEG = 25.0                 # shorter segments are not limbs
NAME = 'N64 IK'
JOINT = re.compile(r'joint_\d\d$')


def _game(arm):
    return {b.name: b for b in arm.data.bones if JOINT.match(b.name)}


def _same(a, b, tol=TOL):
    return (a - b).length <= tol


def _subtree_depth(b):
    return 1 + max([_subtree_depth(c) for c in b.children] or [0])


def _chain(leaf):
    """A leaf bone's limb: the tip, the pivot before it and the one before that -> dict, or None. The path up from the leaf
    is read as distinct pivots (stacked zero-offset joints are one pivot); a leaf with a real length ends at its tail."""
    path = [leaf]
    while path[-1].parent is not None and len(path) < 12:
        path.append(path[-1].parent)
    piv = []                                     # (point, [bones at it, leaf side first])
    for b in path:
        if piv and _same(piv[-1][0], b.head_local):
            piv[-1][1].append(b)
        else:
            piv.append((b.head_local.copy(), [b]))
    pts = piv                                    # (a leaf's tail is only a display stub: the tip is its head)
    if len(pts) < 3:
        return None
    (W, wb), (E, eb), (S, sb) = pts[0], pts[1], pts[2]
    if (S - E).length < MIN_SEG or (E - W).length < MIN_SEG:
        return None
    ik, start = eb[0], sb[-1]                    # the deepest bone at the elbow; the shallowest at the shoulder
    if start.parent is None or not JOINT.match(start.parent.name):
        return None
    n = 1
    b = ik
    while b.name != start.name:
        b = b.parent
        n += 1
        if b is None:
            print('IK chain broken at', leaf.name, ik.name, start.name)
            return None
    return dict(ik=ik.name, start=start.name, count=n, wrist=wb[0].name if wb else None, S=S, E=E, W=W, leaf=leaf.name)


def find_limbs(arm):
    """Every leaf bone with two segments above it gets a limb (arms, legs, wings, tails...); -> {name: limb}."""
    game = _game(arm)
    res, used = {}, set()
    for b in sorted(game.values(), key=lambda b: b.name):
        if any(c.name in game and not (c.children == () or not any(g.name in game for g in c.children))
               or c.name in game and (c.head_local - b.head_local).length >= MIN_SEG for c in b.children):
            continue                             # (a bone with only a short childless stub, like an item joint, is still a tip)
        lb = _chain(b)
        if lb is None or lb['ik'] in used:
            continue
        used.add(lb['ik'])
        res[lb['leaf'].replace('joint_', 'j')] = lb
    return res


def _kind(S, W):
    return 'leg' if W.z < S.z - 40 else 'arm'


def _bend(S, E, W, kind):
    """Which way the elbow / knee points (a unit vector): its rest offset from the S-W line, else back for arms and
    forward for legs (the fighter faces -Y)."""
    d = (W - S).normalized()
    off = (E - S) - d * (E - S).dot(d)
    if off.length > 2.0:
        return off.normalized()
    return V((0, 1, 0)) if kind == 'arm' else V((0, -1, 0))


def _driver(target_arm, con, ctrl):
    fc = con.driver_add('influence')
    drv = fc.driver
    drv.type = 'AVERAGE'
    v = drv.variables.new()
    v.name = 'ik'
    v.type = 'SINGLE_PROP'
    v.targets[0].id = target_arm
    v.targets[0].data_path = f'pose.bones["{ctrl}"]["ik"]'


def build(arm):
    """Add the controls and constraints; -> the limb names built."""
    strip(arm)
    limbs = find_limbs(arm)
    if not limbs:
        return []
    ad = arm.data
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = ad.edit_bones
    try:
        col = ad.collections.get('IK Controls') or ad.collections.new('IK Controls')
    except AttributeError:
        col = None
    info = {}
    for name, lb in limbs.items():
        ctrl, pole = f'IK_{name}', f'IK_{name}_pole'
        wr = eb[lb['wrist']] if lb['wrist'] else eb[lb['ik']]
        root = eb[lb['start']].parent
        c = eb.new(ctrl)
        y = (wr.tail - wr.head).normalized() if wr.length > 0.01 else V((0, 0, -1))
        c.head = lb['W']
        c.tail = lb['W'] + y * 20.0
        c.roll = wr.roll
        c.parent = root
        bend = _bend(lb['S'], lb['E'], lb['W'], _kind(lb['S'], lb['W']))
        dist = max((lb['E'] - lb['S']).length, 40.0)
        p = eb.new(pole)
        p.head = lb['E'] + bend * dist
        p.tail = p.head + V((0, 0, 12))
        p.parent = root
        if col is not None:
            col.assign(c)
            col.assign(p)
        info[name] = dict(ctrl=ctrl, pole=pole, ik=lb['ik'], start=lb['start'], count=lb['count'], wrist=lb['wrist'],
                          kind=_kind(lb['S'], lb['W']), S=list(lb['S']), E=list(lb['E']), W=list(lb['W']))
    bpy.ops.object.mode_set(mode='POSE')
    for name, d in info.items():
        pb_c, pb_p = arm.pose.bones[d['ctrl']], arm.pose.bones[d['pole']]
        pb_c['ik'] = 0.0
        pb_c.id_properties_ui('ik').update(min=0.0, max=1.0, description='Easy IK on (1) / off (0): "Snap IK" first')
        pb_c.custom_shape_scale_xyz = (1, 1, 1)
        ik = arm.pose.bones[d['ik']].constraints.new('IK')
        ik.name = NAME
        ik.target, ik.subtarget = arm, d['ctrl']
        ik.pole_target, ik.pole_subtarget = arm, d['pole']
        ik.chain_count = d['count']
        ik.use_tail = True
        ik.use_stretch = False
        ik.influence = 0.0
        _driver(arm, ik, d['ctrl'])
        if d['wrist']:
            cr = arm.pose.bones[d['wrist']].constraints.new('COPY_ROTATION')
            cr.name = NAME + ' Rot'
            cr.target, cr.subtarget = arm, d['ctrl']
            cr.target_space = cr.owner_space = 'WORLD'
            cr.influence = 0.0
            _driver(arm, cr, d['ctrl'])
        _calibrate(arm, d, ik)
    bpy.ops.object.mode_set(mode='OBJECT')
    arm['n64_ik_limbs'] = json.dumps(info)
    return list(info)


def _calibrate(arm, d, ik):
    """Pole angle that keeps the limb at rest with the control at the wrist: the one with the knee / elbow nearest its rest spot."""
    pb = arm.pose.bones[d['ctrl']]
    pb['ik'] = 1.0
    best = (1e9, 0.0)
    elbow = arm.pose.bones[d['ik']]
    E = V(d['E'])
    for k in range(4):
        ik.pole_angle = k * math.pi / 2
        bpy.context.view_layer.update()
        err = (arm.matrix_world @ elbow.head - arm.matrix_world @ E).length
        best = min(best, (err, ik.pole_angle))
    ik.pole_angle = best[1]
    pb['ik'] = 0.0
    bpy.context.view_layer.update()


def limbs(arm):
    try:
        return json.loads(arm.get('n64_ik_limbs') or '{}')
    except ValueError:
        return {}


def snap(arm, name):
    """Put the control (and the pole) where the limb is now, so switching IK on changes nothing."""
    d = limbs(arm).get(name)
    if d is None:
        return False
    pc, pp = arm.pose.bones[d['ctrl']], arm.pose.bones[d['pole']]
    was = pc['ik']
    pc['ik'] = 0.0
    bpy.context.view_layer.update()
    wr = arm.pose.bones[d['wrist'] or d['ik']]
    S = arm.matrix_world @ arm.pose.bones[d['start']].head
    E = arm.matrix_world @ arm.pose.bones[d['ik']].head
    W = arm.matrix_world @ arm.pose.bones[d['ik']].tail
    m = wr.matrix.copy()
    m.translation = W if not d['wrist'] else wr.head
    pc.matrix = arm.matrix_world.inverted() @ (arm.matrix_world @ m) if False else m
    bpy.context.view_layer.update()
    bend = _bend(S, E, W, d['kind'])
    dist = max((E - S).length, 40.0)
    pm = pp.matrix.copy()
    pm.translation = arm.matrix_world.inverted() @ (E + bend * dist)
    pp.matrix = pm
    bpy.context.view_layer.update()
    pc['ik'] = was
    return True


def strip(arm):
    """Remove the controls and constraints (before the glTF export: they aren't game joints)."""
    info = limbs(arm)
    names = {'IK_' + k for k in info} | {'IK_' + k + '_pole' for k in info}
    for pb in arm.pose.bones:
        for c in list(pb.constraints):
            if c.name.startswith(NAME):
                try:
                    pb.constraints.remove(c)
                except RuntimeError:
                    pass
    for fc in list(arm.animation_data.drivers) if arm.animation_data else []:
        if 'n64_ik' in fc.data_path or '"ik"' in str(fc.driver.variables[0].targets[0].data_path if fc.driver.variables else ''):
            arm.animation_data.drivers.remove(fc)
    if not names:
        return
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    for n in names:
        b = arm.data.edit_bones.get(n)
        if b is not None:
            arm.data.edit_bones.remove(b)
    bpy.ops.object.mode_set(mode='OBJECT')
    if 'n64_ik_limbs' in arm.keys():
        del arm['n64_ik_limbs']
