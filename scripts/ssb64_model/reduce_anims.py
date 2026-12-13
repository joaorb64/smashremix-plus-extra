"""Make fighter animations smaller without changing how they play.

    python3 reduce_anims.py <animation .bin or folder> ... [--dry-run]

Each joint script is played (figatree.simulate16) and rewritten with every track keyed on its own:
a constant track is set once, a moving one gets the fewest linear or cubic segments that follow it.
The new script is played again and kept only when it ends / loops on the same frame, every frame is
within TOL of the old one and it is smaller. Anything else (path tracks, 32-bit scripts, unknown
commands) is left as is.
"""
import argparse
import glob
import multiprocessing
import os
import struct

import numpy as np

import figatree as F

# rotation (radians: 0.23 degrees), translation (units), scale
TOL = {0: 0.004, 1: 0.25, 2: 0.002}

SIZES = {F.CUB: 2, F.CUB_BLOCK: 2, F.LIN: 1, F.LIN_BLOCK: 1, F.CUB0: 1, F.CUB0_BLOCK: 1,
         F.STEP: 1, F.STEP_BLOCK: 1, F.RATE: 1}


def parse(d, start, end):
    """(values the script holds, its length in bytes), or None when it has a command this
    can't rewrite or doesn't stop inside [start, end)."""
    p, values = start, 0
    while p + 2 <= end:
        w = F.u16(d, p)
        op, flags, toggle = w >> 11, (w >> 1) & 0x3FF, w & 1
        p += 2
        if op == F.END:
            return values, p - start
        if op == F.LOOP:
            return values, p + 2 - start
        if op not in SIZES and op != F.WAIT:
            return None
        if flags & ~0x3F7:                     # track 3: the interpolation path
            return None
        if toggle:
            p += 2
        n = bin(flags).count('1') * SIZES.get(op, 0)
        values += n
        p += 2 * n
    return None


def cubic_keys(V, tol, loop):
    """Keys and rates for cubics through V (1 x frames) with every frame within tol, or None."""
    n = V.shape[1]
    keys = [0, n - 1]
    for _ in range(n):
        rates, played = F._fit_rates(V, keys, loop)
        err = np.abs(played - V)[0]
        at = int(np.argmax(err))
        if err[at] <= tol:
            return keys, rates[0]
        if at in keys:
            i = keys.index(at)
            a, b = keys[max(i - 1, 0)], keys[min(i + 1, len(keys) - 1)]
            at = (a + at) // 2 if at - a > 1 else (at + b) // 2
            if at in keys:
                return None
        keys = sorted(keys + [at])
    return None


def encode(start, segments, last, loop):
    """One joint's script. start: {track: (value, rate or None)} at frame 0; segments:
    {(from, to): [(track, cubic, value, rate)]}, back to back up to frame `last` per moving track."""
    def cmd(op, tracks, payload=None):
        return F._cmd(op, sum(1 << t for t in tracks), payload)

    def q(t, v, scale):
        return struct.pack('>h', F._q(v, scale[F._kind(t)]))

    out = bytearray(cmd(F.STEP, sorted(start)))
    for t in sorted(start):
        out += q(t, start[t][0], F.VALUE_SCALE)
    rated = sorted(t for t in start if start[t][1] is not None)
    if rated:
        out += cmd(F.RATE, rated)
        for t in rated:
            out += q(t, start[t][1], F.RATE_SCALE)
    first = len(out)
    froms = sorted({a for a, _ in segments}) or [0]
    for i, a in enumerate(froms):
        gap = (froms[i + 1] if i + 1 < len(froms) else last) - a
        groups = sorted((b - a, cubic) for (s, b), v in segments.items() if s == a
                        for cubic in sorted({x[1] for x in v}))
        groups.sort(key=lambda g: g[0] == gap)          # one as long as the gap goes last: it waits
        for j, (length, cubic) in enumerate(groups):
            here = sorted(x for x in segments[(a, a + length)] if x[1] == cubic)
            block = j == len(groups) - 1 and length == gap
            op = (F.CUB_BLOCK if block else F.CUB) if cubic else (F.LIN_BLOCK if block else F.LIN)
            out += cmd(op, [x[0] for x in here], length)
            for t, _, value, rate in here:
                out += q(t, value, F.VALUE_SCALE)
                if cubic:
                    out += q(t, rate, F.RATE_SCALE)
        if not groups or groups[-1][0] != gap:
            out += cmd(F.WAIT, [], gap)
    if loop:
        here = len(out) + 2
        out += F._cmd(F.LOOP, 0) + struct.pack('>h', first - here)
    else:
        out += F._cmd(F.END, 0)
    while len(out) % 4:
        out += b'\0'
    return bytes(out)


def build(values, loop, margin):
    """values: {track: [per frame]} -> script bytes."""
    start, segments, last = {}, {}, 0
    for t, seq in values.items():
        V = np.array([seq], float)
        last = V.shape[1] - 1
        tol = TOL[F._kind(t)]
        start[t] = (seq[0], None)
        if V.max() - V.min() <= tol * margin:
            continue
        keys = F._linear_keys(V, np.array([[tol * margin]]), [])
        cub = cubic_keys(V, tol * margin, loop)
        if cub is not None and 2 * (len(cub[0]) - 1) + 1 < len(keys) - 1:
            start[t] = (seq[0], float(cub[1][0]))
            for i, (a, b) in enumerate(zip(cub[0], cub[0][1:])):
                segments.setdefault((a, b), []).append((t, True, seq[b], float(cub[1][i + 1])))
        else:
            for a, b in zip(keys, keys[1:]):
                segments.setdefault((a, b), []).append((t, False, seq[b], 0.0))
    return encode(start, segments, last, loop)


def reduce_script(d, start, end):
    """The joint script at d[start:] rewritten, or None to keep it."""
    old = parse(d, start, end)
    if old is None:
        return None
    info = {}
    out, stop = F.simulate16(d, start, 3600, info=info, stop=True)
    if stop is None or stop < 1:
        return None
    loop = bool(info.get('looped'))
    tracks = sorted(out[0])
    if not tracks or any(sorted(v) != tracks for v in out):
        return None
    values = {t: [frame[t] for frame in out[:stop + 1]] for t in tracks}
    frames = stop * 3 + 2 if loop else stop + 4          # a few loops / past the end
    a, _ = F.simulate16(d, start, frames)
    for margin in (0.75, 0.5, 0.3):
        new = build(values, loop, margin)
        if len(new) >= old[1]:
            return None
        got_info = {}
        _, got_stop = F.simulate16(new, 0, 3600, info=got_info, stop=True)
        if got_stop != stop or bool(got_info.get('looped')) != loop:
            continue
        b, _ = F.simulate16(new, 0, frames)
        if all(sorted(va) == sorted(vb) and all(abs(va[t] - vb[t]) <= TOL[F._kind(t)] for t in va)
               for va, vb in zip(a, b)):
            return new
    return None


def reduce_file(path, dry_run=False):
    """-> (bytes before, bytes after, values before, values after, scripts rewritten, scripts)."""
    d = open(path, 'rb').read()
    same = (len(d), len(d), 0, 0, 0, 0)
    try:
        ptrs, chain = F.pointer_array(d, F.first_pointer_head(d))
    except Exception:
        return same
    if not ptrs or any(k >= 4 * len(ptrs) for k in chain):      # 32-bit scripts relocate inside
        return same
    starts = sorted({p for p in ptrs if p is not None})
    ends = dict(zip(starts, starts[1:] + [len(d)]))
    scripts, done, before, after = {}, 0, 0, 0
    for p in starts:
        old = parse(d, p, ends[p])
        if old is None:                                         # keep the file whole
            return same
        new = reduce_script(d, p, ends[p])
        done += new is not None
        before += old[0]
        after += old[0] if new is None else parse(new, 0, len(new))[0]
        scripts[p] = new if new is not None else d[p:p + old[1]]
    if not done:
        return same
    # scripts shared by several joints stay shared
    first = {}
    for i, p in enumerate(ptrs):
        first.setdefault(p, i)
    shared = [(i, first[p]) for i, p in enumerate(ptrs) if p is not None and first[p] != i]
    per_joint = [None if p is None else scripts[p] for p in ptrs]
    for i, _ in shared:
        per_joint[i] = b'\0\0\0\0'
    data = bytearray(F.write_file(per_joint))
    for i, j in shared:
        data[4 * i + 2:4 * i + 4] = data[4 * j + 2:4 * j + 4]
    while len(data) % 16:
        data += b'\0'
    if len(data) >= len(d):
        return same
    if not dry_run:
        with open(path, 'wb') as f:
            f.write(data)
    return (len(d), len(data), before, after, done, len(starts))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('paths', nargs='+')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()
    with multiprocessing.Pool(max(1, (os.cpu_count() or 2) - 2)) as pool:
        for path in args.paths:
            files = sorted(glob.glob(os.path.join(path, '*.bin'))) if os.path.isdir(path) else [path]
            rows = pool.starmap(reduce_file, [(f, args.dry_run) for f in files])
            b, a, vb, va, done, n = (sum(c) for c in zip(*rows)) if rows else (0,) * 6
            print('%s: %d files, %d of %d scripts rewritten, %d KB -> %d KB, values %.0f%%' % (
                path, len(files), done, n, b // 1024, a // 1024, 100 * va / vb if vb else 100), flush=True)


if __name__ == '__main__':
    main()
