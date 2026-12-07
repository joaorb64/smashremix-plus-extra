"""Append an owned round fireball to the unchanged Hero bomb prop.

Four immutable display lists share the bomb's existing Item/DObj lifetime.
No texture memory, extra scene object or per-frame vertex writes are needed.
Render-mode bits follow include/PR/gbi.h in the local primary-source snapshot.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import gbi_writer as G
import model_files as M

PHASES = ((0, 3, 220, 1.), (3, 8, 231, .75),
          (8, 13, 242, .42), (13, 18, 242, .12))
# AA, depth compare, image read, wrap coverage, clear-on-coverage, force blend,
# translucent depth mode; input-alpha / 1-input-alpha in both blender cycles.
XLU_MODE = 0x005049D8
OPAQUE_MODE = 0x00552078


def sphere(radius, nlon, nlat):
    def point(i, j):
        t, p = math.pi * i / nlat, math.tau * j / nlon
        return (radius * math.sin(t) * math.cos(p), radius * math.cos(t),
                radius * math.sin(t) * math.sin(p))
    rows = []
    for i in range(nlat):
        for j in range(nlon):
            a, b, c, d = point(i, j), point(i + 1, j), point(i + 1, j + 1), point(i, j + 1)
            if i:
                rows.append((a, d, b))
            if i < nlat - 1:
                rows.append((d, c, b))
    return rows


def emit_faces(dl, faces, color):
    # Reuse exact native vertex records within the32-slot RSP cache. Colors,
    # UVs and normals are part of the key; position-only dedup is forbidden.
    rows = []
    dl.wedges = {}
    for tri in faces:
        row = []
        for point in tri:
            vertex = G.vertex(point, (0, 0, 1), (0, 0), rgba=color(point))
            dl.wedges[vertex] = vertex
            row.append(vertex)
        rows.append(tuple(row))
    G.emit_tris(dl, {None: rows}, lambda *_: None, 30)


def create(source, output):
    source, output = Path(source), Path(output)
    if output.exists():
        raise ValueError('Fresh owned fireball study required')
    original = source.read_bytes()
    old_ptrs = M.chain(original, 0x40)
    if len(original) != 9504 or original[:0x40] != bytes(0x40):
        raise ValueError('Exact current primitive bomb resource required')
    blob = G.Blob(0)
    blob.b = bytearray(original)
    blob.ptrs = list(old_ptrs.items())
    rows = []
    for index, (first, stop, radius, alpha) in enumerate(PHASES):
        dl = G.DLWriter(blob, G.g(0xE7000000))
        if dl.cmds[1] != G.g(0xD9FFFBFF, 0):
            raise ValueError('DLWriter implicit cull-state contract changed')
        del dl.cmds[1]  # preserve caller cull bits; owned spheres face outward
        # Match the prop's lighting-only geometry change. Preserve caller fog,
        # culling and shading bits. Alpha comes from our primitive color, so a
        # fog-generated vertex alpha cannot replace the fireball's fade.
        dl.raw(G.g(0xD9FDFFFF, 0))
        dl.raw(G.g(0xD7000000, 0))
        # Both combine/blend cycles agree; preserve the caller cycle type.
        dl.raw(G.g(0xFA000000, 0xFFFFFF00 | round(alpha * 255)))
        # Both cycles: RGB=PRIMITIVE*SHADE; alpha=PRIMITIVE. No ENV/TEX input.
        dl.raw(G.g(0xFC327E64, 0xFFFFF7FB))
        dl.raw(G.g(0xE200001C, OPAQUE_MODE if index == 0 else XLU_MODE))
        core = sphere(radius * .60, 12, 5)
        emit_faces(dl, core, lambda p: (1., .98, .90, alpha))
        dl.raw(G.g(0xE7000000))
        dl.raw(G.g(0xE200001C, XLU_MODE))
        dl.raw(G.g(0xFA000000, 0xFFFFFF00 | round(alpha * .55 * 255)))
        outer = sphere(radius, 12, 6)
        def outer_color(p):
            height = max(0., min(1., (p[1] / radius + 1.) / 2.))
            return (1., .20 + .25 * height, .015, 1.)
        emit_faces(dl, outer, outer_color)
        # Restore the existing opaque state before the next ordinary item.
        dl.raw(G.g(0xE7000000))
        dl.raw(G.g(0xE200001C, 0xC4112078))
        dl.raw(G.g(0xFA000000, 0xFFFFFFFF))
        dl.raw(G.g(0xFC327E05, 0xFF17FDFF))  # exact unchanged prop exit combiner
        offset = dl.finish()
        rows.append(dict(index=index, first_age=first, stop_age=stop, nominal_radius=radius,
                         alpha=alpha, display_list_offset=offset,
                         core_triangles=len(core), outer_triangles=len(outer)))
    fields = sorted(blob.ptrs)
    if len({a for a, _ in fields}) != len(fields):
        raise ValueError('Duplicate internal relocation field')
    raw = bytearray(blob.b)
    for i, (field, target) in enumerate(fields):
        if field % 4 or target % 4 or target >= len(raw):
            raise ValueError('Invalid owned graphics relocation')
        next_word = fields[i + 1][0] // 4 if i + 1 < len(fields) else 0xFFFF
        struct.pack_into('>HH', raw, field, next_word, target // 4)
    parsed = M.chain(raw, 0x40)
    if parsed != dict(fields) or any(parsed[k] != v for k, v in old_ptrs.items()):
        raise ValueError('Old prop or new effect pointer semantics changed')
    changed_old = [i for i, (a, b) in enumerate(zip(original, raw)) if a != b]
    tail = max(old_ptrs)
    if not set(changed_old) <= {tail, tail + 1} or raw[:0x40] != original[:0x40]:
        raise ValueError('Only the old chain-tail link may change in the original resource')
    if len(raw) - len(original) > 16 * 1024 or len(raw) >= 0x8000:
        raise ValueError(f'Owned graphics exceed budget: total={len(raw)}, added={len(raw)-len(original)}')
    output.mkdir(parents=True)
    (output / 'bomb.bin').write_bytes(raw)
    lines = ['// Generated matched offsets; never reuse with another bomb resource.',
             'scope BombermanBombFX {', f'constant RESOURCE_BYTES(0x{len(raw):X})',
             'constant VISUAL_TICKS(18)', 'constant DAMAGE_TICKS(3)', 'constant ACTIVE_RADIUS(220)']
    lines += [f"constant PHASE{r['index']}_DL(0x{r['display_list_offset']:X})" for r in rows]
    lines += ['}', '']
    (output / 'bomb_fx_layout.asm').write_text('\n'.join(lines), encoding='ascii')
    report = dict(schema='bomberman-owned-Hero-round-fireball-resource-v6',
                  source_sha256=hashlib.sha256(original).hexdigest(),
                  sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw), incremental_bytes=len(raw) - len(original),
                  internal_head='0040', external_head='3FFFC', original_prefix_and_ITAttrs_preserved=True,
                  old_pointer_targets_preserved=True, changed_original_byte_offsets=changed_old,
                  new_objects_per_frame=0, texture_bytes=0, phases=rows,
                  active_damage_radius=220, runtime_or_native_or_visual_accepted=False)
    (output / 'resource.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if __import__('os').getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Existing sole lease required')
    print(json.dumps(create(a.source, a.output)))
