"""VPK0 two-sample encoder with optimal parsing.

The game decodes two VPK0 methods (src/sys/dma.c syDmaDecodeVpk0): method 0
("one sample", what vpk0.py writes) and method 1 ("two samples"), which codes
a backward distance d as 4*q + r - 8, so word-aligned data (structs, display
lists, vertices) costs fewer bits. Almost every vanilla file uses method 1.

Format of a method 1 reference (see SSB.py VPK.dec0):
    flag 1, then sample u from the offset tree;
    if u < 3:  r = u + 1, then a second sample u = q from the offset tree
    else:      r = 0, q = u
    distance d = 4*q + r - 8
    then the length from the length tree.
Samples are written as Huffman-coded bit widths followed by the value in
that many bits. A width leaf of 0 does not exist (the decoder treats value
0 as a reference node), so every value is written with at least 1 bit.

The parse is a shortest path over the file with the bit costs of the previous
iteration's Huffman trees (the trees themselves are rebuilt each pass).
"""

import heapq
from collections import Counter
from typing import Dict, List, Optional, Tuple

from .vpk0 import (_BitWriter, _build_huffman, _get_codes, _write_tree)

MIN_LEN = 2
MAX_LEN = 1023
WINDOW = 1 << 16
CHAIN_DEPTH = 24
GOOD_ENOUGH = 192       # a match this long is taken without looking further
CANDIDATES = 6          # (distance, longest length) pairs kept per position


def _width(value: int) -> int:
    return max(1, value.bit_length())


def _samples(d: int) -> Tuple[int, ...]:
    """The offset samples that code distance d."""
    v = d + 8
    r = v & 3
    q = v >> 2
    if r == 0:
        return (q,)
    return (r - 1, q)


def _common_prefix(data: bytes, a: int, b: int, limit: int) -> int:
    """Length of the common prefix of data[a:] and data[b:] up to limit,
    where a < b and the match may overlap itself (run length style)."""
    d = b - a
    if d >= limit:
        if data[a:a + limit] == data[b:b + limit]:
            return limit
        lo, hi = 0, limit - 1       # lo matches, hi may not
        while lo < hi:
            mid = (lo + hi + 1) >> 1
            if data[a:a + mid] == data[b:b + mid]:
                lo = mid
            else:
                hi = mid - 1
        return lo
    period = data[a:b]
    ref = (period * (limit // d + 1))[:limit]
    tail = data[b:b + limit]
    if tail == ref[:len(tail)]:
        return len(tail)
    lo, hi = 0, len(tail) - 1
    while lo < hi:
        mid = (lo + hi + 1) >> 1
        if tail[:mid] == ref[:mid]:
            lo = mid
        else:
            hi = mid - 1
    return lo


def _find_matches(data: bytes) -> List[List[Tuple[int, int]]]:
    """For each position: up to CANDIDATES (distance, longest length) pairs,
    longest first, each with a distinct length."""
    n = len(data)
    heads: Dict[bytes, List[int]] = {}
    out: List[List[Tuple[int, int]]] = [[] for _ in range(n)]
    skip_until = -1
    for pos in range(n):
        if pos + 3 <= n:
            key = data[pos:pos + 3]
            chain = heads.get(key)
        else:
            key = None
            chain = None
        if chain and pos + MIN_LEN <= n:
            limit = min(MAX_LEN, n - pos)
            found: List[Tuple[int, int]] = []
            best = 0
            tried = 0
            for start in reversed(chain):
                d = pos - start
                if d > WINDOW:
                    break
                tried += 1
                length = _common_prefix(data, start, pos, limit)
                if length > best:
                    best = length
                    found.append((d, length))
                    if length >= GOOD_ENOUGH or length == limit:
                        break
                elif length >= MIN_LEN and len(found) < CANDIDATES and \
                        _width(d) < _width(found[-1][0]):
                    found.append((d, length))      # shorter distance, shorter match
                if tried >= CHAIN_DEPTH:
                    break
            found.sort(key=lambda x: -x[1])
            out[pos] = found[:CANDIDATES]
        if key is not None:
            lst = heads.get(key)
            if lst is None:
                heads[key] = [pos]
            else:
                lst.append(pos)
                if len(lst) > 4 * CHAIN_DEPTH:
                    del lst[:len(lst) - 2 * CHAIN_DEPTH]
    return out


def _length_options(max_len: int) -> List[int]:
    """Lengths worth trying for a match: the cost depends only on the bit
    width of the length, so the largest of each width plus the maximum."""
    opts = {max_len}
    k = 2
    while (1 << k) - 1 <= max_len:
        opts.add((1 << k) - 1)
        opts.add(1 << (k - 1))
        k += 1
    return sorted(o for o in opts if o >= MIN_LEN)


def _code_lengths(freqs: Counter, default: int) -> Dict[int, int]:
    tree = _build_huffman(freqs)
    codes = _get_codes(tree)
    return {sym: ln for sym, (_c, ln) in codes.items()}


def _parse(data: bytes, matches, off_cost: Dict[int, int], len_cost: Dict[int, int]):
    n = len(data)
    INF = 1 << 60
    cost = [INF] * (n + 1)
    cost[n] = 0
    choice: List[Optional[Tuple[int, int]]] = [None] * n
    off_default = max(off_cost.values(), default=4) + 2
    len_default = max(len_cost.values(), default=4) + 2

    def offset_bits(d: int) -> int:
        total = 0
        for s in _samples(d):
            w = _width(s)
            total += off_cost.get(w, off_default) + w
        return total

    ob_cache: Dict[int, int] = {}
    for pos in range(n - 1, -1, -1):
        best = cost[pos + 1] + 9               # literal: flag + 8 bits
        pick = None
        for d, max_len in matches[pos]:
            ob = ob_cache.get(d)
            if ob is None:
                ob = ob_cache[d] = offset_bits(d)
            base = 1 + ob
            for length in _length_options(max_len):
                w = _width(length)
                c = base + len_cost.get(w, len_default) + w + cost[pos + length]
                if c < best:
                    best = c
                    pick = (d, length)
        cost[pos] = best
        choice[pos] = pick
    tokens = []
    pos = 0
    while pos < n:
        pick = choice[pos]
        if pick is None:
            tokens.append(data[pos])
            pos += 1
        else:
            tokens.append(pick)
            pos += pick[1]
    return tokens


def _encode(data: bytes, tokens) -> bytes:
    off_freqs: Counter = Counter()
    len_freqs: Counter = Counter()
    for tok in tokens:
        if isinstance(tok, tuple):
            d, length = tok
            for s in _samples(d):
                off_freqs[_width(s)] += 1
            len_freqs[_width(length)] += 1
    off_tree = _build_huffman(off_freqs)
    len_tree = _build_huffman(len_freqs)
    off_codes = _get_codes(off_tree)
    len_codes = _get_codes(len_tree)

    bw = _BitWriter()
    bw.write_bits(1, 8)                 # method 1: two samples
    _write_tree(bw, off_tree)
    _write_tree(bw, len_tree)
    for tok in tokens:
        if isinstance(tok, int):
            bw.write_bit(0)
            bw.write_bits(tok, 8)
            continue
        d, length = tok
        bw.write_bit(1)
        for s in _samples(d):
            w = _width(s)
            code, code_len = off_codes[w]
            bw.write_bits(code, code_len)
            bw.write_bits(s, w)
        w = _width(length)
        code, code_len = len_codes[w]
        bw.write_bits(code, code_len)
        bw.write_bits(length, w)
    return b"vpk0" + len(data).to_bytes(4, "big") + bw.flush()


def compress(data: bytes, passes: int = 3) -> bytes:
    """Two-sample VPK0 with an optimal parse, or b"" for empty input."""
    data = bytes(data)
    if not data:
        return b""
    matches = _find_matches(data)
    off_cost = {w: 5 for w in range(1, 20)}
    len_cost = {w: 4 for w in range(1, 12)}
    best_out = None
    for _ in range(passes):
        tokens = _parse(data, matches, off_cost, len_cost)
        out = _encode(data, tokens)
        if best_out is None or len(out) < len(best_out):
            best_out = out
        # costs for the next pass from this parse's actual statistics
        off_freqs: Counter = Counter()
        len_freqs: Counter = Counter()
        for tok in tokens:
            if isinstance(tok, tuple):
                for s in _samples(tok[0]):
                    off_freqs[_width(s)] += 1
                len_freqs[_width(tok[1])] += 1
        if off_freqs:
            off_cost = _code_lengths(off_freqs, 5)
        if len_freqs:
            len_cost = _code_lengths(len_freqs, 4)
    return best_out
