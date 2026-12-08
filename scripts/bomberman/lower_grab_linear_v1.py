"""Pure private lower-Grab writer; exact P5 function, no shared tolerance changes."""
import numpy as np
import figatree as FT
import jointanim as JA
import shieldpose as SP


def linear_plateau_animation(f, flags, values, loop=False):
    scripts = []
    joints = {f'joint_{j.index:02d}': j for j in f.details['hi']['joints']}
    for game in FT.joint_order(f, flags):
        name = SP.joint_name(game)
        v = values.get(name)
        rest = JA.rest_values(joints[name]) if name in joints else dict(rx=0.0, ry=0.0, rz=0.0, tx=0.0, ty=0.0, tz=0.0, sx=1.0, sy=1.0, sz=1.0)
        if not v:
            scripts.append(None)
            continue
        tracks = {JA.NAMES.index(k): seq for k, seq in v.items() if max((abs(float(x) - rest[k]) for x in seq)) > FT.WRITE_TOL[FT._kind(JA.NAMES.index(k))] / 4}
        if not tracks:
            scripts.append(None)
            continue
        tr = sorted(tracks)
        V = np.array([tracks[t] for t in tr])
        tol = np.array([FT.WRITE_TOL[FT._kind(t)] for t in tr])[:, None]
        keys = FT._linear_keys(V, tol * 0.6, [])
        keys = sorted(set(keys) | {8, 11})
        scripts.append(FT.encode_linear(tracks, keys, loop=loop))
    if all((s is None for s in scripts)):
        seq = next(iter(values.values()))
        n = len(next(iter(seq.values())))
        game = FT.joint_order(f, flags)[0]
        name = SP.joint_name(game)
        value = JA.rest_values(joints[name])['rx'] if name in joints else 0.0
        scripts[0] = FT.encode_linear({0: [value] * n}, [0, n - 1], loop)
    return FT.write_file(scripts)
