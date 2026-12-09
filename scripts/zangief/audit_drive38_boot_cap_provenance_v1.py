"""Classify existing boot faces against authenticated generated joint closures.

No poses, meshes, weights, packets, or renders are generated. The three saved
material-witness poses and the eight already archived negatives remain subjects.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
import os
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.zangief import render_ground_drive38_packed_prefix_v2 as P

SURFACE = ROOT / 'artifacts/zangief/drive38-boot-surface-witness-20261209-v2/surface-witness.json'
REFINEMENT = ROOT / 'artifacts/zangief/refinement/combined-v2/leg-refinement.json'
PINS = {
    SURFACE: '7f145fc1746323734655e70babdf85c59ba1e86b207ca8bf84b5a1cf2fab2790',
    REFINEMENT: 'e26385d4793802e5712207e2739e06c281a120fbdfd782f243b4448ac2d487d7',
    ROOT / 'scripts/zangief/refine_legs.py': '7e40de8080c568854e2c3dccae2b6836075e49aed86857decab9a7444c265f14',
    ROOT / 'scripts/zangief/refine_cuts.py': 'd3bda5bc8a799b2864de84598153916abdbae741080c0ae36e990a24eb648958',
}
BOOT_NAMES = ('shin.L', 'ankle.L', 'foot.L', 'shin.R', 'ankle.R', 'foot.R')


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()


def local_matrix(bind):
    x, y, z = bind['rotation_radians']
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    rx = np.array(((1, 0, 0), (0, cx, -sx), (0, sx, cx)))
    ry = np.array(((cy, 0, sy), (0, 1, 0), (-sy, 0, cy)))
    rz = np.array(((cz, -sz, 0), (sz, cz, 0), (0, 0, 1)))
    result = np.eye(4)
    result[:3, :3] = rz @ ry @ rx @ np.diag(bind['scale'])
    result[:3, 3] = bind['translation']
    return result


def closure_faces(profile, refinement):
    """Replay only the recorded rounded-contour construction, not source fitting."""
    worlds = []
    for joint in profile['joints']:
        local = local_matrix(joint['bind_local'])
        worlds.append(local if joint['parent'] is None else worlds[joint['parent']] @ local)
    conversion = np.eye(4)
    conversion[:3, :3] = profile['authoring_to_runtime']
    names = {j['name']: j['index'] for j in profile['joints']}
    rows, removed = [], []
    for cut_name, cut in refinement['cut_contours'].items():
        name, side = cut_name.split('.')
        parent = {'HIP': 'pelvis', 'KNEE': 'thigh.' + side, 'ANKLE': 'shin.' + side}[name]
        child = {'HIP': 'thigh.', 'KNEE': 'shin.', 'ANKLE': 'foot.'}[name] + side
        pivot, axis = np.asarray(cut['pivot']), np.asarray(cut['axis'])
        uv_by_point = {}
        for edge in cut['source_boundary_edges']:
            for point, uv in zip(edge['points'], edge['uvs']):
                uv_by_point.setdefault(tuple(round(v, 5) for v in point), np.asarray(uv, dtype=np.float32))
        for ring in cut['contours']:
            need(ring['mode'] == 'rounded_source_ring_at_native_pivot', 'Unreviewed closure grammar')
            points = np.asarray(ring['points'])
            uvs = [uv_by_point[tuple(round(v, 5) for v in p)] for p in points]
            radial = points - pivot
            radial -= np.outer(radial @ axis, axis)
            for owner, direction in ((parent, 1), (child, -1)):
                height, old, generated = ring['owner_cap_heights'][owner], points, []
                for angle in (math.pi / 6, math.pi / 3):
                    new = pivot + radial * math.cos(angle) + axis * (direction * height * math.sin(angle))
                    for i in range(len(points)):
                        n = (i + 1) % len(points)
                        generated.extend((((old[i], uvs[i]), (old[n], uvs[n]), (new[n], uvs[n])),
                                          ((old[i], uvs[i]), (new[n], uvs[n]), (new[i], uvs[i]))))
                    old = new
                tip = pivot + axis * direction * height
                for i in range(len(points)):
                    n = (i + 1) % len(points)
                    generated.append(((old[i], uvs[i]), (old[n], uvs[n]), (tip, (uvs[i] + uvs[n]) / 2)))
                matrix = np.linalg.inv(worlds[names[owner]]) @ conversion
                for index, triangle in enumerate(generated):
                    raw = np.asarray([(matrix @ np.asarray((*p, 1)))[:3] for p, uv in triangle])
                    q = np.rint(raw).astype(int)
                    corners = tuple(sorted((tuple(v), (round(float(uv[0]) * 64 * 32),
                                                       round((1 - float(uv[1])) * 32 * 32)))
                                           for v, (point, uv) in zip(q, triangle)))
                    n = len(points)
                    material_index = (index % (2 * n)) // 2 if index < 4 * n else index - 4 * n
                    row = dict(cut=cut_name, owner=names[owner], owner_name=owner, local_triangle=index,
                               source_material=ring['materials'][material_index], key=(names[owner], corners))
                    (removed if np.all(np.cross(q[1] - q[0], q[2] - q[0]) == 0) else rows).append(row)
    need(len(rows) == 1094 and len(removed) == 6, 'Authenticated 1100 closures minus six zero-area faces differ')
    return rows, removed


def adjacent_key(owner, face):
    return owner, tuple(sorted((tuple(point), tuple(round(float(v) * 32) for v in uv))
                              for point, uv in zip(face['canonical_vertices'], face['UV'])))


def read_subjects():
    for path, digest in PINS.items():
        need(digest is not None and sha(path) == digest, 'Pending or changed provenance pin: ' + str(path))
    surface, refinement = P.read(SURFACE), P.read(REFINEMENT)
    consumed = {ROOT / p: digest for p, digest in surface['consumed_RAW'].items()}
    consumed.update(PINS)
    for path, digest in consumed.items():
        need(sha(path) == digest, 'Consumed source/model/pose/helper changed: ' + str(path))
    profile = P.read(P.PACKAGE / 'profile.json')
    manifest = P.read(P.PACKAGE / 'export-manifest.json')
    need(manifest['geometry_refinement']['evidence_sha256'] == PINS[REFINEMENT] and
         sha(P.PACKAGE / 'character.bin') == refinement['native_model']['sha256'], 'Whole matched model/refinement identity differs')
    closures, removed = closure_faces(profile, refinement)
    by_key = defaultdict(list)
    for row in closures:
        by_key[row['key']].append(row)
    adjacent = []
    for item in surface['known_extreme_face_adjacency']:
        for face in item['adjacent_actual_faces']:
            matches = by_key[adjacent_key(item['source_identity']['owner'], face)]
            need(len(matches) == 1 and matches[0]['cut'].startswith('ANKLE.'), 'Known extreme is not a unique full XYZ/UV ankle closure')
            row = matches[0]
            adjacent.append(dict(source_identity=item['source_identity'], native_triangle=face['native_triangle'],
                                 closure={k: row[k] for k in ('cut', 'owner_name', 'local_triangle')},
                                 full_packed_XYZ_and_UV_exact=True, material=face['material']))
    need(len(adjacent) == 18, 'All eighteen previously recorded adjacent-face entries required')
    return surface, refinement, profile, closures, removed, adjacent, consumed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--preflight-only', action='store_true')
    args = parser.parse_args()
    surface, refinement, profile, closures, removed, adjacent, consumed = read_subjects()
    if args.preflight_only:
        print(json.dumps(dict(passed=True, generated_nonzero_closures=len(closures), zero_area_removed=len(removed),
                              exact_adjacent_XYZ_UV_entries=len(adjacent), model_or_archive_opened=False, output_created=False)))
        return
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Root existing sole lease required for the saved model/archive pass')
    need(args.output is not None, 'Fresh output file required')
    output = args.output.absolute()
    need(output == ROOT / 'artifacts/zangief/drive38-boot-cap-provenance-20261209-v1/provenance.json' and
         not os.path.lexists(output.parent), 'Fresh fixed disjoint owned artifact output required')
    for p in (*reversed(output.parents), output):
        if os.path.lexists(p):
            st = p.lstat()
            need(not p.is_symlink() and not getattr(st, 'st_file_attributes', 0) & 0x400, 'Reparse output rejected')
    fighter = P.MF.load(P.PACKAGE / 'main.bin', P.PACKAGE / 'character.bin',
                        main_int_head=profile['donor']['main']['table_head'],
                        main_ext_head=profile['donor']['main']['resource_head'],
                        char_int_head=profile['donor']['character']['table_head'])
    hi = fighter.details['hi']
    geometry, _ = P.MF.decode_model(fighter, hi['joints'], hi['mobjs'], [(j.index, j.dl) for j in hi['joints']])
    tris = list(geometry.tris)
    need(len(tris) == 4093, 'Complete original 4093-face model required')
    native_keys = [(t.corners[0][0], tuple(sorted((tuple(c[1]), tuple(round(float(v) * 32) for v in c[3]))
                                              for c in t.corners))) for t in tris]
    actual, expected = Counter(native_keys), Counter(r['key'] for r in closures)
    need(all(actual[k] == count for k, count in expected.items()), 'Every full generated XYZ/UV triangle must match, with no ambiguous exterior duplicate')
    closure_by_key = defaultdict(list)
    for row in closures:
        closure_by_key[row['key']].append(row)
    caps = [i for i, key in enumerate(native_keys) if key in expected]
    names = {j['name']: j['index'] for j in profile['joints']}
    boot_owners = {names[n] for n in BOOT_NAMES}
    boot = [i for i, t in enumerate(tris) if t.corners[0][0] in boot_owners]
    boot_caps, exterior = [i for i in boot if i in caps], [i for i in boot if i not in caps]
    need(len(boot) == 821 and len(caps) == 1094 and boot_caps and exterior, 'No boot face may be omitted')
    def point_set(indices):
        return {(c[0], tuple(c[1])) for i in indices for c in tris[i].corners}
    cap_points, exterior_points = point_set(boot_caps), point_set(exterior)
    material_map = defaultdict(set)
    for i in caps:
        for row in closure_by_key[native_keys[i]]:
            material_map[row['source_material']].add(repr(tris[i].material))
    author = P.read(P.D.STUDY / 'authoring.json')
    prefix_path = ROOT / 'artifacts/zangief/ground-drive-source38-prefix18-v2/source-native-ground-audit.json'
    prefix = P.read(prefix_path)
    size = prefix['default_size_applied_once']
    tracks = {slot: P.decode_tracks((P.PACKAGE / 'animations/IDLE.bin' if slot == 'IDLE' else
                                    P.D.STUDY / 'animations' / (slot + '.bin')).read_bytes(), 26)
              for slot in ('IDLE', *P.D.MOTIONS)}
    def floor(indices, cloud):
        choices = [(float(cloud[i][j, 1]), i, j) for i in indices for j in range(3)]
        value, i, j = min(choices)
        return dict(minimum_world_y=value, native_triangle=i, corner=j, owner=tris[i].corners[j][0],
                    canonical_int16=list(tris[i].corners[j][1]), generated_closure=i in caps)
    poses = []
    samples = [('IDLE', 0.)] + [(r['slot'], r['tick']) for r in prefix['violations']]
    for slot, tick in samples:
        matrices = P.worlds(profile, tracks[slot], tick)
        cloud = [np.asarray([(np.asarray(matrices[c[0]]) @ np.asarray((*c[1], 1)))[:3] * size for c in t.corners]) for t in tris]
        row = dict(slot=slot, tick=tick, whole_boot=floor(boot, cloud), generated_boot_closures=floor(boot_caps, cloud),
                   acquired_cut_exterior=floor(exterior, cloud))
        if slot != 'IDLE':
            old = next(r for r in prefix['violations'] if (r['slot'], r['tick']) == (slot, tick))
            need(abs(row['whole_boot']['minimum_world_y'] - old['absolute_floor']) <= 2e-5, 'Original packed negative not reproduced')
        poses.append(row)
    cloud_base = ROOT / 'artifacts/zangief/drive38-shin-clearance-preparation-v1/study-v1'
    identities = P.read(cloud_base / 'point-identity.json')
    archived_rows = []
    with np.load(cloud_base / 'source-and-baseline-clouds.npz', allow_pickle=False) as archive:
        owners, q = archive['owner_ids'], archive['canonical_int16']
        need(q.shape == (12279, 3) and len(identities) == 12279, 'Complete original source point identity required')
        cap_ids = [i for i, (owner, v) in enumerate(zip(owners, q)) if (int(owner), tuple(v)) in cap_points]
        exterior_ids = [i for i, (owner, v) in enumerate(zip(owners, q)) if (int(owner), tuple(v)) in exterior_points]
        boot_ids = [i for i, owner in enumerate(owners) if int(owner) in boot_owners]
        need(set(boot_ids) == set(cap_ids) | set(exterior_ids), 'Every archived boot point must belong to cap or acquired exterior')
        def archived_minimum(points, ids):
            i = min(ids, key=lambda k: float(points[k, 1]))
            return dict(minimum_world_y=float(points[i, 1]), **identities[i])
        for i, old in enumerate(prefix['violations']):
            points = archive[f'row{i}_saved_source']
            archived_rows.append(dict(slot=old['slot'], tick=old['tick'],
                                      whole_boot=archived_minimum(points, boot_ids),
                                      generated_boot_closures=archived_minimum(points, cap_ids),
                                      acquired_cut_exterior=archived_minimum(points, exterior_ids)))
    need(all(sha(p) == digest for p, digest in consumed.items()), 'Consumed readset changed')
    result = dict(schema='zangief-drive38-generated-boot-closure-provenance-v1', passed=True,
                  helper_sha256=sha(__file__), consumed_RAW={str(p.relative_to(ROOT)): h for p, h in consumed.items()},
                  source_sha256=surface['source_sha256'], actual_model_faces=len(tris),
                  matched_generated_closure_faces=len(caps), zero_area_closure_faces_removed=len(removed),
                  boot_faces=len(boot), generated_boot_closure_faces=len(boot_caps), acquired_cut_boot_exterior_faces=len(exterior),
                  owner_groups={str(names[n]): n for n in BOOT_NAMES},
                  closure_material_correspondence={str(k): sorted(v) for k, v in material_map.items()},
                  exact_known_extreme_adjacency=adjacent, packed_saved_pose_rows=poses, archived_evaluated_source_rows=archived_rows,
                  source_mesh_weights_poses_packets_or_gait_changed=False,
                  fit_or_gait_correction_or_new_floor_acceptance=False, native_CPU_GPU_or_manual_accepted=False,
                  scope='Full packed XYZ/UV closure correspondence and original saved negative attribution; no new source or pose.')
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('xb') as stream:
        stream.write(encoded(result))
    print(json.dumps(dict(passed=True, output=str(output), sha256=sha(output), model_faces=len(tris),
                          generated_boot_closure_faces=len(boot_caps), acquired_cut_boot_exterior_faces=len(exterior))))


if __name__ == '__main__':
    main()
