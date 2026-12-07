"""Original Jet source -> GLTF -> actual native part/carry-state readback."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
from import_fighter import load_gltf
from scripts.bomberman.render_preview import native_fighter
from scripts.bomberman.inspect_jet_demo_hierarchies_v3 import local

LABELS = ['Texture', 'Gray', 'Red', 'Green']


def signature(role, positions, st, decimals=None):
    positions = np.asarray(positions)
    if decimals is not None:
        positions = np.round(positions, decimals)
    rows = [tuple(p) + tuple(t) for p, t in zip(positions, st)]
    choices = [tuple(rows[i:] + rows[:i]) for i in range(3)]
    index = min(range(3), key=choices.__getitem__)
    return (role, choices[index]), index


def semantic(triangle, geo):
    desc = geo.materials[triangle.material]
    return triangle.joint, tuple(triangle.corners), repr(sorted(desc.items()))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package', type=Path, required=True)
    p.add_argument('--work', type=Path, required=True)
    p.add_argument('--ledger', type=Path, required=True)
    p.add_argument('--image', type=Path, required=True)
    p.add_argument('--authoring', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh native asset gate required')
    ledger = json.loads(a.ledger.read_bytes())
    author = json.loads(a.authoring.read_bytes())
    manifest = json.loads((a.package / 'source-manifest.json').read_bytes())
    if not author['passed'] or author['candidate_scene_sha256'] != manifest['blend_sha256'] or len(author.get('saved_Float3_normal_rows', [])) != 6:
        raise ValueError('Actual saved Float3 source candidate required')
    image = np.asarray(Image.open(a.image).convert('RGBA'))
    if hashlib.sha256(image.tobytes()).hexdigest() != author['editor_preparation']['source_native_RGBA_sha256']:
        raise ValueError('Original native-row texture subject differs')
    F = local(author['source_to_torso_TRS'], [17, 19, 21, 52, 51, 53])
    W = np.eye(4)
    W[1, 3] = 110.5
    expected, packed = {}, {}
    for number, triangle in enumerate(ledger['triangles']):
        raw = np.array([c['raw'] for c in triangle['corners']], float)
        local_positions = (F @ np.column_stack([raw[:, :3], np.ones(3)]).T).T[:, :3]
        world = local_positions + [0, 110.5, 0]
        st = raw[:, 4:6] if triangle['program'] == 0 else np.zeros((3, 2))
        normal = np.array([c['signed_normal'] for c in triangle['corners']], float)
        normal = (np.linalg.inv(F[:3, :3]).T @ normal.T).T
        normal /= np.linalg.norm(normal, axis=1)[:, None]
        key, turn = signature(triangle['program'], world, st, 4)
        pkey, _ = signature(triangle['program'], np.rint(local_positions).astype(int), st)
        if key in expected or pkey in packed:
            raise ValueError('Ambiguous source triangle identities after declared quantization')
        expected[key] = (number, np.roll(normal, -turn, axis=0), pkey)
        packed[pkey] = number
    report = dict(passed=False, source_scene_sha256=manifest['blend_sha256'],
        prequantization_Float32_vector_error_limit=2e-6, rows=[],
        native_CPU_actor_or_GPU_or_gameplay_accepted=False)
    a.output.mkdir(parents=True)
    def save():
        (a.output / 'original-Jet.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    save()
    try:
        stage_normals, stage_seen = {}, Counter()
        maximum = 0.
        for obj in load_gltf(str(a.work / 'parts.gltf'), one_joint=True):
            if obj['name'] not in ('part1_hi_j02', 'part2_hi_j02', 'part1_lo_j02', 'part2_lo_j02'):
                continue
            if len(obj['tris']) == 0:
                continue
            for material, indices in obj['tris']:
                if not material.startswith('BomberJetHero'):
                    continue
                role = LABELS.index(material.removeprefix('BomberJetHero'))
                st = np.column_stack([obj['uv'][indices, 0], 1 - obj['uv'][indices, 1]]) * 512 if role == 0 else np.zeros((3, 2))
                key, turn = signature(role, obj['pos'][indices], st, 4)
                if key not in expected or np.any(obj['joint'][indices] != 2):
                    raise ValueError('Source geometry/ST/material/owner correspondence differs')
                actual = obj['nrm'][indices].astype(float)
                actual /= np.linalg.norm(actual, axis=1)[:, None]
                number, target, pkey = expected[key]
                actual = np.roll(actual, -turn, axis=0)
                error = float(np.linalg.norm(actual - target, axis=1).max())
                maximum = max(maximum, error)
                if error > 2e-6:
                    raise ValueError('Source normal transport exceeds declared Float32 path bound')
                # Canonical packed order may start at another corner after
                # position quantization. Rotate using the native-key ordering.
                raw_st = np.roll(st, -turn, axis=0)
                native_pos = np.rint(np.asarray(key[1])[:, :3] - [0, 110.5, 0]).astype(int)
                _, native_turn = signature(role, native_pos, raw_st)
                encoded = np.clip(np.rint(actual * 127), -127, 127).astype(int)
                stage_normals[obj['name'], pkey] = np.roll(encoded, -native_turn, axis=0)
                stage_seen[obj['name']] += 1
        if dict(stage_seen) != {f'part{v}_{d}_j02': 120 for v in (1, 2) for d in ('hi', 'lo')}:
            raise ValueError('Source part coverage differs')
        report['actual_source_to_GLTF_max_vector_error'] = maximum
        f = native_fighter(a.package)
        for field, target in f.char_int.items():
            if not 0 <= field <= len(f.char) - 4 or not 0 <= target <= len(f.char) - 4:
                raise ValueError('Native character pointer outside actual File')
        for detail_index, detail in enumerate(('hi', 'lo')):
            d = f.details[detail]
            baseline = None
            for variant in (0, 1, 2):
                part = f.modelparts[2][variant][detail_index]
                slots = MF.pointer_run(f.char_int, part['mobjsubs']) if part['mobjsubs'] is not None else []
                geo, _ = MF.decode_model(f, d['joints'], {2: slots}, [(2, part['dl'])])
                if len(geo.tris) != (42, 162, 218)[variant]:
                    raise ValueError('Native selector composition differs')
                count, actual_keys = Counter(), Counter()
                for triangle in geo.tris:
                    desc = geo.materials[triangle.material]
                    state = desc['state']
                    fc = state[(0xFC, 0)]
                    role = None
                    if desc['tex_on'] and desc['tile'] == (0, 2) and desc['size'] == (16, 16):
                        pixels = MF.decode_texture(f.char, desc['img'], 0, 2, 16, 16, None)
                        if not np.array_equal(pixels, image) or desc['wrap'] != (0, 0, 4, 4) or desc['ul'] != (0., 0.) or desc['scale'] != (1., 1.):
                            raise ValueError('Native source texture words/ST sampling contract differs')
                        if fc != (0xFC127E05, 0xFF17F3FF):
                            raise ValueError('Native texture adaptation shader differs')
                        role = 0
                    elif fc == (0xFCFFFFFF, 0xFFFE7D3E):
                        colors = (state[(0xDB, 0)][1] >> 8, state[(0xDB, 24)][1] >> 8)
                        lookup = {(p['VTX_light2_words'][0] >> 8, p['VTX_ambient3_words'][0] >> 8): p['index'] for p in ledger['programs'][1:]}
                        role = lookup[colors]
                    if role is None:
                        continue
                    program = ledger['programs'][role]
                    for offsets, source_word in [((0, 4), program['VTX_light2_words'][0]),
                                                 ((24, 28), program['VTX_ambient3_words'][0])]:
                        if any(state[(0xDB, offset)][1] >> 8 != source_word >> 8 for offset in offsets):
                            raise ValueError('Native paired light-color words differ from explicit source mapping')
                    if not desc['geom'] & MF.G_LIGHTING:
                        raise ValueError('Source prop lost its declared lighting mode')
                    corners = triangle.corners
                    st = np.array([c[3] for c in corners]) * 32 if role == 0 else np.zeros((3, 2))
                    key, turn = signature(role, [c[1] for c in corners], st)
                    if key not in packed:
                        raise ValueError('Emitted source positions/ST/winding correspondence differs')
                    actual_normal = np.roll(np.array([c[2] for c in corners]), -turn, axis=0)
                    if not np.array_equal(actual_normal, stage_normals[f'part{variant}_{detail}_j02', key]):
                        raise ValueError('Actual emitted normal bytes differ from writer input rounding')
                    actual_keys[key] += 1
                    count[role] += 1
                if variant and (count != Counter({0: 80, 1: 20, 2: 8, 3: 12}) or actual_keys != Counter({key: 1 for key in packed})):
                    raise ValueError('Native original120-triangle domain incomplete')
                # Static data replay carries actual state/cache across the whole
                # ordered joint stream, substituting the selected torso DL.
                mobjs = dict(d['mobjs'])
                mobjs[2] = slots
                full, _ = MF.decode_model(f, d['joints'], mobjs,
                    [(j.index, part['dl'] if j.index == 2 else j.dl) for j in d['joints']], carry_state=True)
                others = Counter(semantic(t, full) for t in full.tris if t.joint != 2)
                if baseline is None:
                    baseline = others
                elif others != baseline:
                    raise ValueError('Variant changes another joint through carried state/cache')
                report['rows'].append(dict(detail=detail, variant=variant, triangles=len(geo.tris),
                    source_program_counts=dict(count), MObj_slots=len(slots),
                    full_ordered_DL_state_and_cache_replayed=True, other_joint_triangles_exact=True))
        report.update(passed=True, actual_native_pixel_words_exact=256,
            actual_native_source_ST_and_normal_bytes_exact=True, original_prop_triangles_per_active_part=120,
            character_bytes=len(f.char), model_sha256=hashlib.sha256((a.package / 'character.bin').read_bytes()).hexdigest())
        save()
        print(json.dumps(report), flush=True)
    except BaseException:
        report['exception'] = traceback.format_exc()
        save()
        raise


if __name__ == '__main__':
    main()
