"""Check translated old exhaust and reject a localized used source-UV mutation."""
import argparse
from collections import Counter
import copy
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
from import_fighter import load_gltf
from scripts.bomberman.render_preview import native_fighter
from scripts.bomberman.audit_original_jet_v1 import signature


def rows(work, detail):
    out = []
    for obj in load_gltf(str(work / 'parts.gltf'), one_joint=True):
        if obj['name'] != f'part2_{detail}_j02':
            continue
        for material, indices in obj['tris']:
            if material == 'BomberJetExhaust':
                if np.any(obj['joint'][indices] != 2):
                    raise ValueError('Exhaust rigid owner changed')
                out.append((obj['pos'][indices].astype(float), obj['nrm'][indices].astype(float), obj['uv'][indices].astype(float)))
    if len(out) != 56:
        raise ValueError('Expected the real56 exhaust triangles')
    return out


def key(pos, nrm, uv):
    # The old GLTF normal accessor has a separate short2 evaluation loss.
    # New Float3 normal transport is checked independently, never rounded into
    # this positional/UV correspondence or matched by a nearest normal.
    values = np.round(np.column_stack([pos, uv]), 4).tolist()
    return min(tuple(tuple(x) for x in values[k:] + values[:k]) for k in range(3))


def part_geo(f, detail, variant):
    index = ('hi', 'lo').index(detail)
    p = f.modelparts[2][variant][index]
    slots = MF.pointer_run(f.char_int, p['mobjsubs']) if p['mobjsubs'] is not None else []
    return MF.decode_model(f, f.details[detail]['joints'], {2: slots}, [(2, p['dl'])])[0]


def is_flame(desc):
    return (desc['state'].get((0xFC, 0)) == (0xFC327E05, 0xFF17FDFF)
            and not desc['tex_on'] and desc['prim'] == (255, 173, 39, 255))


def source_uv(geo):
    result = Counter()
    for t in geo.tris:
        d = geo.materials[t.material]
        if d['tex_on'] and d['tile'] == (0, 2) and d['size'] == (16, 16):
            result[signature(0, [c[1] for c in t.corners], np.array([c[3] for c in t.corners]) * 32)[0]] += 1
    if sum(result.values()) != 80:
        raise ValueError('Actual80 source-textured triangles required')
    return result


def reachable_vertices(f, start):
    found, active = set(), set()
    def visit(pc, depth):
        if depth > 8 or pc in active:
            raise ValueError('Unexpected source DL recursion')
        active.add(pc)
        initial = pc
        for _ in range(4096):
            w0, w1 = struct.unpack_from('>II', f.char, pc)
            op = w0 >> 24
            if op == 1:
                at = f.char_int[pc + 4]
                found.update(at + 16 * i for i in range((w0 >> 12) & 255))
            elif op == 0xDE:
                visit(f.char_int[pc + 4], depth + 1)
                if (w0 >> 16) & 255:
                    break
            elif op == 0xDF:
                break
            pc += 8
        else:
            raise ValueError('Unterminated source display list')
        active.remove(initial)
    visit(start, 0)
    return sorted(found)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('package', 'old-package', 'work', 'old-work', 'authoring', 'output'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh gate required')
    author = json.loads(a.authoring.read_bytes())
    delta = {int(r['side']): np.array(r['translation_only_delta']) for r in author['flame_placement']}
    f, old = native_fighter(a.package), native_fighter(a.old_package)
    report = dict(passed=False, source_scene_sha256=author['candidate_scene_sha256'], rows=[],
                  CPU_actor_or_GPU_or_gameplay_accepted=False)
    for detail in ('hi', 'lo'):
        old_rows, new_rows = rows(a.old_work, detail), rows(a.work, detail)
        # The saved author explicitly resets unused UVs for this untextured
        # flame. Check that declared normalization separately; never apply it
        # to the source-textured prop/ST negative below.
        if any(not np.array_equal(uv, np.tile([0., 1.], (3, 1))) for _pos, _nrm, uv in new_rows):
            raise ValueError('Untextured new exhaust UV normalization differs')
        expected = Counter(key(pos + delta[int(np.sign(pos[:, 0].mean()))], nrm, np.zeros((3, 2))) for pos, nrm, uv in old_rows)
        if expected != Counter(key(pos, nrm, np.zeros((3, 2))) for pos, nrm, uv in new_rows):
            raise ValueError('Source exhaust shape/winding differs beyond declared translation')
        g, og = part_geo(f, detail, 2), part_geo(old, detail, 2)
        actual = [t for t in g.tris if is_flame(g.materials[t.material])]
        originals = [t for t in og.tris if is_flame(og.materials[t.material])]
        if len(actual) != 56 or len(originals) != 56:
            raise ValueError('Native flame material/triangle domain differs')
        if Counter(repr(sorted(g.materials[t.material].items())) for t in actual) != Counter(repr(sorted(og.materials[t.material].items())) for t in originals):
            raise ValueError('Exhaust material state changed')
        inverse = np.linalg.inv(f.details[detail]['joints'][2].world)
        packed = Counter()
        normal_rows = {}
        for pos, nrm, _uv in new_rows:
            local = (inverse @ np.column_stack([pos, np.ones(3)]).T).T[:, :3]
            normal = (inverse[:3, :3] @ nrm.T).T
            normal /= np.linalg.norm(normal, axis=1)[:, None]
            pkey, turn = signature(0, np.rint(local).astype(int), np.zeros((3, 2)))
            if pkey in normal_rows:
                raise ValueError('Ambiguous exhaust triangle after actual native quantization')
            normal_rows[pkey] = np.roll(np.clip(np.rint(normal * 127), -127, 127).astype(int), -turn, axis=0)
            packed[pkey] += 1
        observed = Counter(signature(0, [c[1] for c in t.corners], np.zeros((3, 2)))[0] for t in actual)
        if packed != observed or any(t.joint != 2 for t in actual):
            raise ValueError('Native exhaust does not match single quantization of actual new writer input')
        for t in actual:
            pkey, turn = signature(0, [c[1] for c in t.corners], np.zeros((3, 2)))
            if not np.array_equal(np.roll(np.array([c[2] for c in t.corners]), -turn, axis=0), normal_rows[pkey]):
                raise ValueError('Native exhaust normal differs from actual corrected Float3 writer input')
            if any(c[3] != (0., 0.) for c in t.corners):
                raise ValueError('Untextured exhaust native ST normalization differs')
        flame_top = max(c[1][1] for t in actual for c in t.corners)
        if flame_top != -28:
            raise ValueError('Packed wide exhaust rim differs')
        report['rows'].append(dict(detail=detail, source_and_native_flames=56,
            translation_only_shape_winding_exact=True, material_state_exact=True,
            unused_untextured_UV_explicitly_normalized=True,
            new_Float3_writer_input_normal_bytes_exact=True,
            writer_input_quantized_once_exact=True, packed_flame_rim_local_Y=flame_top))
    baseline = part_geo(f, 'hi', 1)
    target = source_uv(baseline)
    selected = next(c for t in baseline.tris if baseline.materials[t.material]['size'] == (16, 16)
                    for c in t.corners if round(c[3][1] * 32) != 256)
    raw = struct.pack('>hhhHhh4B', *selected[1], 0, round(selected[3][0] * 32), round(selected[3][1] * 32), *selected[4])
    part = f.modelparts[2][1][0]
    addresses = [at for at in reachable_vertices(f, part['dl']) if f.char[at:at + 16] == raw]
    if not addresses:
        raise ValueError('Used original source texture vertex not located in reachable VTX records')
    offset = addresses[0]
    mutated = copy.copy(f)
    mutated.char = bytearray(f.char)
    old_t = struct.unpack_from('>h', f.char, offset + 10)[0]
    new_t = 512 - old_t
    struct.pack_into('>h', mutated.char, offset + 10, new_t)
    changed = [i for i, (x, y) in enumerate(zip(f.char, mutated.char)) if x != y]
    if not changed or any(i not in (offset + 10, offset + 11) for i in changed):
        raise ValueError('Negative control changed anything beyond the chosen T word')
    rejected = source_uv(part_geo(mutated, 'hi', 1)) != target
    if not rejected:
        raise ValueError('Used source-ST negative was not rejected')
    report.update(passed=True, model_sha256=hashlib.sha256((a.package / 'character.bin').read_bytes()).hexdigest(),
        source_ST_negative=dict(rejected=True, predicate='native source position/ST/winding correspondence',
            reachable_vertex_offset=offset, original_T=old_t, mutated_T=new_t, changed_byte_offsets=changed,
            SHA_gate_not_used=True, candidate_unchanged=True))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
