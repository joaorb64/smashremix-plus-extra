"""Pack and measure the Bomberman 64 locomotion/air candidate (no Blender).

    python scripts/bomberman/bm64_locomotion_v1.py --out artifacts/bomberman/bm64-locomotion/candidate-v1

Writes `animations/<SLOT>.bin` packets, `metrics.json`, and a `package/` copy
of the installed Bomberman package in which every installed clip is unchanged
and each candidate is added as owned clip `BM64_<SLOT>`, so render_preview.py
can draw the delivered and candidate motion with one shared camera framing.
Nothing under extra_characters/ is modified.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import shutil
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import figatree as FT  # noqa: E402
import jointanim as JA  # noqa: E402
import model_files as MF  # noqa: E402
import shieldpose as SP  # noqa: E402
from scripts.bomberman import bm64_motion_v1 as B  # noqa: E402
from scripts.bomberman.compatibility import linear_animation  # noqa: E402

PACKAGE = ROOT / 'extra_characters/Bomberman'
PACKAGE_FILES = ('main.bin', 'character.bin', 'sprites.bin', 'main.asm', 'moves_data.asm', 'config.yaml',
                 'animation_sources.json', 'source-manifest.json')
JOINS = [('JUMP_SQUAT', 'JUMP', 'snap: squash releases into the takeoff stretch'),
         ('JUMP', 'FALL', None), ('JUMP_AERIAL', 'FALL', None), ('LAND', 'IDLE', None),
         ('BRAKE', 'IDLE', None), ('TURN', 'IDLE', None), ('DASH', 'RUN', None), ('RUN_TURN', 'RUN', None),
         ('IDLE', 'JUMP_SQUAT', None), ('FALL', 'LAND', 'snap: impact squash')]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def fighter_of(package):
    return MF.load(str(package / 'main.bin'), str(package / 'character.bin'), 0x420, 0, 8, {})


def decoded_worlds(f, raw):
    """Joint world matrices per frame from the packed bytes, as the game plays them."""
    p = FT.load(f, raw, None, 1)
    kids = SP.guard_tree(f, 1)
    parent = {c: g for g, cs in kids.items() for c in cs}
    joints = {f'joint_{j.index:02d}': j for j in f.details['hi']['joints']}
    out = []
    for t in range(p['frames']):
        W = {}
        for g in FT.joint_order(f, 1):
            nm = SP.joint_name(g)
            v = ({k: p['values'][nm][k][t] for k in JA.EDITABLE} if nm in p['values'] else JA.rest_values(joints[nm]))
            M = np.eye(4)
            M[:3, :3] = MF.rot_zyx(v['rx'], v['ry'], v['rz']) * np.array([v['sx'], v['sy'], v['sz']])
            M[:3, 3] = [v['tx'], v['ty'], v['tz']]
            W[g] = W.get(parent.get(g), np.eye(4)) @ M
        # Joints outside the motion's tree (joint 24) stay at rest.
        out.append([W.get(j.index + MF.JOINT_COMMON_START, np.array(j.world)) for j in f.details['hi']['joints']])
    return p, out


def sole_points(rig, W, s):
    """Toe, ball and heel sole points of one foot in world space."""
    F = B.LEGS[s][4]
    rest = rig.restW[F]
    ankle = rig.restW[B.LEGS[s][3]][:3, 3]
    pts = [ankle + np.array([0, -B.ANKLE_Y, dz]) for dz in (B.TOE, B.TOE * .5, 0., -B.HEEL)]
    M = W[F] @ np.linalg.inv(rest)
    return [(M @ np.append(p, 1.))[:3] for p in pts]


def head_top(W):
    return (W[8] @ np.array([0, B.HEIGHT - 191.25, 0, 1.]))[:3]


def yaw_of(R):
    f = R @ np.array([0, 0, 1.])
    return math.degrees(math.atan2(f[0], f[2]))


def static_runs(vals, n, loop):
    """Longest run (frames) any animated joint holds every track within tolerance."""
    worst = (0, None)
    for name, tracks in vals.items():
        series = np.array([tracks[k] for k in JA.EDITABLE])
        if np.ptp(series, axis=1).max() < 1e-6:
            continue
        run = best = 1
        for t in range(1, n):
            d = np.abs(series[:, t] - series[:, t - 1])
            tol = np.array([2e-4] * 3 + [.05] * 3 + [5e-4] * 3)
            run = run + 1 if (d <= tol).all() else 1
            best = max(best, run)
        if best > worst[0]:
            worst = (best, name)
    return worst


def measure(rig, slot, vals, W, miss, decoded):
    n = len(W)
    root_y = [w[0][1, 3] for w in W]
    top = [head_top(w)[1] for w in W]
    head_yaw = [yaw_of(w[8][:3, :3]) for w in W]
    soles = [min(p[1] for s in (1, -1) for p in sole_points(rig, w, s)) for w in W]
    # Joint 24 is outside every motion's joint tree, so the game never moves it.
    dev = max(np.linalg.norm(a[i][:3, 3] - b[i][:3, 3]) for a, b in zip(W, decoded) for i in range(rig.n - 1))
    m = dict(frames=n, ticks=n - 1, loop=slot in B.LOOPS,
             root_y_range=round(max(root_y) - min(root_y), 2),
             root_bounce_pct=round(100 * (max(root_y) - min(root_y)) / B.HEIGHT, 1),
             helmet_top_range=round(max(top) - min(top), 2),
             helmet_bounce_pct=round(100 * (max(top) - min(top)) / B.HEIGHT, 1),
             head_yaw_deg=[round(min(head_yaw), 1), round(max(head_yaw), 1)],
             lowest_sole_y=round(min(soles), 2),
             ik_max_miss=round(max(abs(v) for x in miss for v in x.values()), 3),
             packed_max_joint_deviation=round(float(dev), 3),
             fastest_local_turn_deg_frame_joint=fastest_turn(rig, W, slot in B.LOOPS))
    if slot in B.LOOPS:
        m['loop_closure_max'] = round(max(abs(tr[0] - tr[-1]) for v in vals.values() for tr in v.values()), 6)
        m['longest_static_run'] = list(static_runs(vals, n, True))
    if slot == 'WALK':
        lows = [t for t in range(1, n - 1) if root_y[t] <= root_y[t - 1] and root_y[t] <= root_y[t + 1]]
        m['walk_low_points'] = lows
        m['head_yaw_at_low_points'] = [round(head_yaw[t], 1) for t in lows]
    if slot == 'LAND':
        rest_y = W[-1][0][1, 3]
        m['land_root_offsets'] = [round(y - rest_y, 1) for y in root_y]
    return m


def fastest_turn(rig, W, loop):
    """Largest single-frame local rotation of any joint (degrees), and where.
    A limb that flips about its own axis shows up here."""
    def local(w, i):
        p = rig.parent[i]
        M = w[i] if p is None else np.linalg.inv(w[p]) @ w[i]
        R = M[:3, :3]
        return R / np.linalg.norm(R, axis=0)
    best = (0., None, None)
    pairs = list(zip(range(len(W) - 1), range(1, len(W))))
    for a, b in pairs:
        for i in range(rig.n - 1):
            Q, R = local(W[a], i), local(W[b], i)
            c = (np.trace(Q.T @ R) - 1) / 2
            g = math.degrees(math.acos(max(-1., min(1., c))))
            if g > best[0]:
                best = (round(g, 1), b, f'joint_{i:02d}')
    return list(best)


def joint_gap(A, Bw):
    return max(float(np.linalg.norm(A[i][:3, 3] - Bw[i][:3, 3])) for i in range(len(A) - 1))


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--package', type=Path, default=PACKAGE)
    args = ap.parse_args()
    out = args.out.resolve()
    if out.exists():
        raise SystemExit('Choose a fresh output directory')
    package = args.package.resolve()
    f = fighter_of(package)
    rig = B.Rig(f)
    (out / 'animations').mkdir(parents=True)
    metrics, worlds, packets = {}, {}, {}
    for slot in B.CLIPS:
        vals, W, miss = B.solve_clip(rig, slot)
        raw = linear_animation(f, 1, vals, slot in B.LOOPS)
        p, dec = decoded_worlds(f, raw)
        if p['note'] is not None or p['frames'] != len(W):
            raise ValueError(f'{slot}: packed frames differ ({p["note"]}, {p["frames"]} vs {len(W)})')
        (out / 'animations' / f'{slot}.bin').write_bytes(raw)
        packets[slot] = raw
        worlds[slot] = dec
        metrics[slot] = measure(rig, slot, vals, W, miss, dec)
        metrics[slot].update(bytes=len(raw), sha256=sha(raw))
    joins = []
    for a, b, note in JOINS:
        joins.append(dict(exit=a, entry=b, max_joint_gap=round(joint_gap(worlds[a][-1], worlds[b][0]), 2), note=note))
    # Candidate render package: installed files plus BM64_<SLOT> owned clips.
    stage = out / 'package'
    (stage / 'animations').mkdir(parents=True)
    for name in PACKAGE_FILES:
        shutil.copy2(package / name, stage / name)
    for path in (package / 'animations').glob('*.bin'):
        shutil.copy2(path, stage / 'animations' / path.name)
    inventory = json.loads((stage / 'animation_sources.json').read_text())
    manifest = json.loads((stage / 'source-manifest.json').read_text())
    for slot, raw in packets.items():
        name = 'BM64_' + slot
        (stage / 'animations' / f'{name}.bin').write_bytes(raw)
        inventory['owned'][name] = dict(action='BM64_' + slot, frames=metrics[slot]['frames'],
                                        ticks=metrics[slot]['ticks'], loop=slot in B.LOOPS, flags=1,
                                        bytes=len(raw), sha256=sha(raw))
        manifest['files'][f'animations/{name}.bin'] = sha(raw)
    (stage / 'animation_sources.json').write_text(json.dumps(inventory, indent=2) + '\n')
    (stage / 'source-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    report = dict(schema='bomberman-bm64-locomotion-candidate-v1', spec='Bomberman 64 animation and feel spec',
                  generator_sha256=sha(Path(B.__file__).read_bytes()), driver_sha256=sha(Path(__file__).read_bytes()),
                  package_inputs={n: sha((package / n).read_bytes()) for n in ('main.bin', 'character.bin')},
                  height=B.HEIGHT, clips=metrics, joins=joins, installed=False,
                  limits=['Offline game-space metrics and CPU decode; no native, GPU or controller evidence.',
                          'Antenna ball is a head-attached sprite: no follow-through in these clips.'])
    (out / 'metrics.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(out=str(out), clips={k: {x: v[x] for x in ('ticks', 'root_bounce_pct',
          'helmet_bounce_pct', 'head_yaw_deg', 'lowest_sole_y', 'packed_max_joint_deviation', 'bytes')}
          for k, v in metrics.items()}, joins=joins), indent=1))


if __name__ == '__main__':
    main()
