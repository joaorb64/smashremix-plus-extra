"""Derived point replay from actual native local-cache words, never native calls.

The ordinary unlocked 800EDF24 path walks local matrices, applying the closed
800ED3C0 routine at each ancestor.  Every operation below is a separate float32
ufunc: no world-matrix composition, dot/BLAS, FMA, TRS synthesis, or lookup math.
"""
import hashlib
import numpy as np

KERNEL_START, KERNEL_END = 0x800ED3C0, 0x800ED490
KERNEL_SHA = '3a3c7ae87f2b39cf01e02e98c0334c8f0a5687a61e84ce4a08a0de8c6a8b1d3f'
WALK_START, WALK_END = 0x800EDF24, 0x800EE018
WALK_SHA = '79b236e66efd91645f482d8b30d4078e9cc281ab5facd6818a937869628380ed'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def code_guard(rom):
    for a, b, expected in ((KERNEL_START, KERNEL_END, KERNEL_SHA),
                           (WALK_START, WALK_END, WALK_SHA)):
        need(hashlib.sha256(rom.block(a, b-a)).hexdigest() == expected,
             'Exact captured native point arithmetic and parent-walk bytes')


def word_matrix(words):
    need(isinstance(words, list) and len(words) == 16 and
         all(type(w) is int and 0 <= w <= 0xFFFFFFFF for w in words),
         'Exactly sixteen typed captured uint32 local-cache words')
    m = np.asarray(words, dtype=np.uint32).view(np.float32).reshape(4, 4)
    need(np.isfinite(m).all(), 'Finite actual native matrix words')
    return m.copy()


def transform(matrix_native_order, points):
    """Replay D3C0..D490 on one matrix and many independent input vectors.

    Native memory order is mtx[column][coordinate].  Native code computes all
    coordinates before copying the temporary product over the input vector.
    Final ADD operand order is translation + partial at D3F8/D430/D468.
    """
    m = np.asarray(matrix_native_order)
    v = np.asarray(points, dtype=np.float32)
    need(m.shape == (4, 4) and m.dtype == np.float32 and
         v.ndim == 2 and v.shape[1] == 3 and np.isfinite(m).all() and
         np.isfinite(v).all(), 'Finite native-order float32 matrix/vectors')
    out = np.empty_like(v)
    with np.errstate(over='raise', invalid='raise', under='ignore'):
        for coordinate in range(3):
            x = np.multiply(m[0, coordinate], v[:, 0], dtype=np.float32)
            y = np.multiply(m[1, coordinate], v[:, 1], dtype=np.float32)
            z = np.multiply(m[2, coordinate], v[:, 2], dtype=np.float32)
            xy = np.add(x, y, dtype=np.float32)
            xyz = np.add(xy, z, dtype=np.float32)
            out[:, coordinate] = np.add(m[3, coordinate], xyz, dtype=np.float32)
    need(np.isfinite(out).all(), 'Derived point replay overflow/nonfinite')
    return out


def graph_contract(graph):
    need(graph['is_use_animlocks_bit'] is False and graph['motion_flags'] == 8,
         'Only observed ordinary flags8 / no-animlocks parent walk is covered')
    nodes = graph['nodes']
    need(isinstance(nodes, dict) and all(type(k) is str and k.isdecimal() and
         str(int(k)) == k for k in nodes) and
         set(nodes) == {str(i) for i in [0, *range(4, 37)]},
         'Exact actual TopN plus33-node graph, no missing/projected nodes')
    matrices, chains = {}, {}
    for k, row in nodes.items():
        need(type(row['native_transform_mode']) is int and
             row['native_transform_mode'] == 1 and
             type(row['native_transform_aux_word']) is int and
             row['native_transform_aux_word'] == 0,
             'Actual native per-frame cache mode1/aux0 required; no cache synthesis')
        matrices[int(k)] = word_matrix(row['native_local_matrix_words'])
    for k in nodes:
        chain, current = [], int(k)
        while True:
            need(current not in chain and str(current) in nodes,
                 'No missing parent or cyclic actual native graph')
            chain.append(current)
            parent = nodes[str(current)]['parent']
            if parent == 'GObj-root':
                need(current == 0, 'Actual observed TopN terminal parent required')
                break
            need(type(parent) is int and str(parent) in nodes,
                 'Exact native parent game ID, no synthesized parenting')
            current = parent
        chains[int(k)] = tuple(chain)
    return matrices, chains


def replay(graph, games, points):
    """Derived points only; callers must keep actual and derived counts separate."""
    matrices, chains = graph_contract(graph)
    games = np.asarray(games)
    points = np.asarray(points, dtype=np.float32)
    need(games.ndim == 1 and games.dtype.kind in 'iu' and
         points.shape == (len(games), 3) and np.isfinite(points).all() and
         set(map(int, games)) <= set(chains), 'Typed actual game IDs/input vectors')
    out = np.empty_like(points)
    for game in sorted(set(map(int, games))):
        rows = np.flatnonzero(games == game)
        v = points[rows].copy()
        for ancestor in chains[game]:
            v = transform(matrices[ancestor], v)
        out[rows] = v
    return out
