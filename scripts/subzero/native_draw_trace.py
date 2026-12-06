"""Read captured F3DEX2 commands; never execute or replace native drawing.

This records native fixed-point matrices and VTX cache provenance. It does not
claim RSP fixed-point multiplication, clipping, lighting or RDP/GPU execution.
F3DEX2 flags/encoding: n64decomp/sm64 include/PR/gbi.h (gSPMatrix,
gSPVertex, gSPPopMatrixN). Engine call order: native objdisplay.c and
ftdisplaymain.c preserved under artifacts/css-stability-audit-20261129/.
"""
from __future__ import annotations

import hashlib
import struct


def trace_draw(read, streams, nodes):
    """read(address, length)->bytes; streams are genuine native [begin,bytes]."""
    known = {row['dl']: row['joint'] for row in nodes if row.get('dl')}
    out = dict(schema='subzero-read-only-native-F3DEX2-provenance-v1',
               matrices=[], vertex_loads=[], triangles=[], own_DL_entries=[],
               commands=0, maximum_modelview_depth=0,
               RSP_fixed_point_transform_or_GPU_execution=False)
    active = set()

    for stream in streams:
        segments = {0: 0}
        cache = {}
        modelview = [[]]
        projection = []
        mv_known = False
        proj_known = False
        geometry = 0

        def address(pointer):
            if pointer >= 0x80000000:
                return 0x80000000 | (pointer & 0x1fffffff)
            seg, offset = pointer >> 24, pointer & 0xffffff
            if seg not in segments:
                raise ValueError('Undeclared actual GBI segment: ' + hex(pointer))
            result = segments[seg] + offset
            if not 0 <= result < 0x800000:
                raise ValueError('Actual GBI address outside captured8MB: ' + hex(result))
            return 0x80000000 | result

        def walk(start, end=None, owner=None):
            nonlocal geometry, projection, mv_known, proj_known
            start = address(start)
            if start in active or len(active) >= 32:
                raise ValueError('Recursive/unbounded actual GBI calls')
            active.add(start)
            if start in known:
                owner = known[start]
                out['own_DL_entries'].append(dict(joint=owner, address=start,
                    geometry=geometry, modelview_tokens=list(modelview[-1]),
                    projection_tokens=list(projection)))
            try:
                for pc in range(start, end if end is not None else start + 0x10000, 8):
                    out['commands'] += 1
                    if out['commands'] > 250000:
                        raise ValueError('Actual GBI command bound')
                    w0, w1 = struct.unpack('>II', read(pc, 8))
                    op = w0 >> 24
                    if op == 0xDA:
                        # F3DEX2 gSPMatrix encodes p XOR G_MTX_PUSH.
                        flags = (w0 & 0xff) ^ 1
                        if flags & ~7:
                            raise ValueError('Unsupported actual matrix flags')
                        pointer = address(w1)
                        raw = read(pointer, 64)
                        halves = struct.unpack('>32H', raw)
                        values = [(((hi << 16) | lo) - (0x100000000 if hi & 0x8000 else 0)) / 65536
                                  for hi, lo in zip(halves[:16], halves[16:])]
                        token = len(out['matrices'])
                        out['matrices'].append(dict(pc=pc, address=pointer, flags=flags,
                            raw_hex=raw.hex(), sha256=hashlib.sha256(raw).hexdigest(),
                            native_fixed_values=values))
                        if flags & 4:
                            if flags & 1:
                                raise ValueError('Projection push outside declared F3DEX2 scope')
                            if flags & 2:
                                projection = []
                                proj_known = True
                            projection = [*projection, token]
                        else:
                            if flags & 1:
                                modelview.append(list(modelview[-1]))
                            if flags & 2:
                                modelview[-1] = []
                                mv_known = True
                            modelview[-1].append(token)
                            out['maximum_modelview_depth'] = max(out['maximum_modelview_depth'], len(modelview))
                            if len(modelview) > 64:
                                raise ValueError('Unbounded captured modelview stack')
                    elif op == 0xD8:
                        if w1 % 64 or not 0 < w1 // 64 < len(modelview):
                            raise ValueError('Captured matrix stack underflow/invalid pop')
                        del modelview[-(w1 // 64):]
                    elif op == 0xDB:
                        index, offset = (w0 >> 16) & 255, w0 & 0xffff
                        if index == 6:
                            if offset % 4 or offset // 4 > 15:
                                raise ValueError('Invalid actual segment declaration')
                            segments[offset // 4] = w1 & 0x1fffffff
                        elif index == 0:
                            raise ValueError('Actual G_MW_MATRIX insertion needs explicit semantics')
                    elif op == 0xD9:
                        geometry = (geometry & (w0 & 0xffffff)) | w1
                    elif op == 1:
                        count, last = (w0 >> 12) & 255, (w0 >> 1) & 127
                        first = last - count
                        if not 1 <= count <= 32 or not 0 <= first < last <= 32:
                            raise ValueError('Actual VTX cache bounds')
                        if owner and (not mv_known or not proj_known):
                            raise ValueError('Own VTX before established native camera/matrices')
                        pointer = address(w1)
                        raw = read(pointer, count * 16)
                        token = len(out['vertex_loads'])
                        out['vertex_loads'].append(dict(pc=pc, joint=owner,
                            address=pointer, count=count, first=first,
                            raw_hex=raw.hex(), sha256=hashlib.sha256(raw).hexdigest(),
                            modelview_tokens=list(modelview[-1]), projection_tokens=list(projection)))
                        for i in range(count):
                            cache[first+i] = (token, i, owner)
                    elif op in (5, 6):
                        words = [w0] if op == 5 else [w0, w1]
                        if owner:
                            for word in words:
                                indices = [(word >> shift) & 255 for shift in (16, 8, 0)]
                                if any(index & 1 or index // 2 not in cache for index in indices):
                                    raise ValueError('Actual own TRI uses an uninitialized cache entry')
                                refs = [cache[index // 2] for index in indices]
                                if any(ref[2] != owner for ref in refs):
                                    raise ValueError('Rigid own TRI consumes another joint/cache owner')
                                out['triangles'].append(dict(pc=pc, joint=owner,
                                    cache_indices=[index//2 for index in indices],
                                    corners=[list(ref[:2]) for ref in refs], geometry=geometry))
                    elif op == 0xDE:
                        walk(w1, owner=owner)
                        if (w0 >> 16) & 255:
                            break
                    elif op == 0xDF:
                        break
                    elif op in (2, 3, 4, 0xDD):
                        raise ValueError('Actual stateful/conditional GBI opcode needs explicit scope: ' + hex(op))
                    # RDP commands, viewport/light MOVEMEM, texture and color
                    # state do not alter the recorded matrix/cache provenance.
                else:
                    if end is None:
                        raise ValueError('Unterminated actual GBI list')
            finally:
                active.remove(start)

        walk(stream['begin'], stream['begin'] + stream['bytes'])
    out['own_triangles'] = len(out['triangles'])
    out['own_vertex_loads'] = sum(row['joint'] is not None for row in out['vertex_loads'])
    return out
