"""Gated material/owner plates from already evaluated scratch contact clouds.

All821 original boot faces remain. Source-polygon/full-native-XYZUV mapping
supplies materials; no source pose, native CPU, scene, or packet is generated.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.zangief import render_drive38_boot_surface_v2 as BASE

P = BASE.P
STUDY = ROOT / 'artifacts/zangief/drive38-whole-boot-contact-preparation-20261209-v3/study-v1'
REPORT_SHA = 'bfd95894a680a73632916ea5fbe36f1608c54827958166fa9b6b16b9b2f1031c'
POSES = [('GROUND_DASH', 0), ('GROUND_RUN', 5), ('GROUND_RUN', 15)]


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Root existing sole lease required')
    need(type(REPORT_SHA) is str and len(REPORT_SHA) == 64, 'Actual numerical receipt remains pending')
    ready = P.read(args.readiness)
    for path, digest in ready['consumed_RAW'].items():
        need(sha(ROOT / path) == digest, 'Consumed cached cloud/material input changed: ' + path)
    report_path = STUDY / 'whole-boot-contact.json'
    need(sha(report_path) == REPORT_SHA, 'Exact complete scratch numerical receipt required')
    report = P.read(report_path)
    need(report['schema'] == 'zangief-source38-whole-boot-contact-feasibility-v3' and
         report['diagnostic_completed'] and len(report['rows']) == 87 and
         report['all87_scratch_contact_and_instantaneous_storage_guards'] and
         report['old38_source_current43_assets_and_all_historical_actions_exact'] and
         not report['source_Action_scene_packet_model_or_weights_saved'] and
         not report['full319_1347_temporal_codec_native_visual_or_adoption_accepted'], 'Only actual complete numerical feasibility permits these diagnostic plates')
    need(sha(STUDY / 'contact-clouds.npz') == report['cloud_sha256'] and
         sha(STUDY / 'point-identity.json') == report['point_identity_sha256'] and
         sha(STUDY / 'boot-source-face-map.json') == report['boot_source_face_map_sha256'], 'All actual cached source-point/polygon subjects required')
    out = args.output.absolute()
    need(out == ROOT / 'artifacts/zangief/drive38-whole-boot-contact-materials-20261209-v2' and
         not os.path.lexists(out), 'Fresh fixed diagnostic output required')
    for path in (*reversed(out.parents), out):
        if os.path.lexists(path):
            stat = path.lstat()
            need(not path.is_symlink() and not getattr(stat, 'st_file_attributes', 0) & 0x400, 'Reparse output rejected')
    package = P.PACKAGE
    before = BASE.inventory(package)
    author = P.read(P.D.STUDY / 'authoring.json')
    need(len(before) == 43 and before == author['canonical43_RAW'] and
         sha(author['candidate']) == report['source_sha256'] == BASE.SOURCE_SHA, 'Unchanged original source38/current43 required')
    profile, manifest = P.read(package / 'profile.json'), P.read(package / 'export-manifest.json')
    fighter = P.MF.load(package / 'main.bin', package / 'character.bin',
                        main_int_head=profile['donor']['main']['table_head'],
                        main_ext_head=profile['donor']['main']['resource_head'],
                        char_int_head=profile['donor']['character']['table_head'])
    hi = fighter.details['hi']
    geometry, _ = P.MF.decode_model(fighter, hi['joints'], hi['mobjs'], [(j.index, j.dl) for j in hi['joints']])
    tris = list(geometry.tris)
    need(len(tris) == 4093, 'Whole original4093 model required')
    materials, tiles = {}, {}
    for key, row in geometry.materials.items():
        if not row['tex_on']:
            materials[key] = None
            continue
        width, height = P.MF.texture_dimensions(row['size'], row['wrap'])
        fmt, bits = row['tile']
        offset = row['img']
        need((fmt, bits, width, height) == (0, 2, 64, 32), 'Original RGBA16 four-tile layout required')
        materials[key] = P.MF.decode_texture(fighter.char, offset, fmt, bits, width, height, row['pal'])
        tiles[offset] = dict(offset=offset, width=width, height=height,
                             sha256=hashlib.sha256(fighter.char[offset:offset + width * height * 2]).hexdigest())
    expected = {r['offset']: r for r in manifest['model']['textures']}
    need(len(tiles) == 4 and set(tiles) == set(expected) and
         all(all(row[k] == expected[offset][k] for k in ('width', 'height', 'sha256')) for offset, row in tiles.items()), 'Exact four original selected skin payloads required')
    face_map = P.read(STUDY / 'boot-source-face-map.json')
    identity = P.read(STUDY / 'point-identity.json')
    need(len(face_map) == 821 and sum(r['generated_closure'] for r in face_map) == 485 and len(identity) == 12279,
         'All821 boot faces, both provenance classes and full original point identities required')
    with np.load(STUDY / 'contact-clouds.npz', allow_pickle=False) as archive:
        qcanon, owners = np.array(archive['canonical_int16'], copy=True), np.array(archive['owner_ids'], copy=True)
        clouds = {}
        for slot, tick in POSES:
            matches = [i for i, row in enumerate(report['rows']) if (row['slot'], row['tick']) == (slot, tick)]
            need(len(matches) == 1, 'Unique actual saved-pose sample required')
            i = matches[0]
            for state, suffix in (('evaluated-scratch-source', 'contact_source'),
                                  ('instantaneous-native16', 'contact_instantaneous_native16')):
                clouds[slot, tick, state] = np.array(archive[f'row{i}_{suffix}'], copy=True)
    need(qcanon.shape == (12279, 3) and all(q.shape == (12279, 3) and np.isfinite(q).all() for q in clouds.values()), 'Complete finite actual cached clouds required')
    def triangle_signature(t):
        return (repr(t.material), tuple(t.tile_ul), tuple(sorted((c[0], tuple(c[1]), tuple(c[3]), tuple(c[4])) for c in t.corners)))
    mapped = []
    for row in face_map:
        indices = row['compiled_native_triangle_indices']
        need(indices and all(type(i) is int and 0 <= i < len(tris) for i in indices), 'Exact compiled triangle correspondence required')
        need(len({triangle_signature(tris[i]) for i in indices}) == 1, 'Ambiguous material correspondence cannot render as exact source')
        t = tris[indices[0]]
        colors, uvs = [], []
        for point in row['point_indices']:
            matches = [c for c in t.corners if c[0] == int(owners[point]) and tuple(c[1]) == tuple(qcanon[point])]
            need(len(matches) == 1, 'Each actual source corner must map to one full native material corner')
            c = matches[0]
            colors.append(c[4])
            uvs.append((c[3][0] - t.tile_ul[0], c[3][1] - t.tile_ul[1]))
        mapped.append((row, np.asarray(colors, float), np.asarray(uvs, float), materials[t.material]))
    names = {j['name']: j['index'] for j in profile['joints']}
    boot_points = sorted({i for row in face_map for i in row['point_indices']})
    all_points = np.concatenate([q[boot_points] for q in clouds.values()])
    low, high = all_points.min(axis=0), all_points.max(axis=0)
    low[1], high[1] = min(float(low[1]) - 5., -10.), float(high[1]) + 5.
    def contacts(cloud):
        result = {}
        for side in 'LR':
            side_owners = {names[n + '.' + side] for n in ('shin', 'ankle', 'foot')}
            result[side] = {}
            for cap, label in ((False, 'authentic-exterior'), (True, 'generated-closure')):
                points = sorted({i for r in face_map if r['owner'] in side_owners and r['generated_closure'] == cap for i in r['point_indices']})
                i = min(points, key=lambda p: float(cloud[p, 1]))
                result[side][label] = dict(point_index=i, point=cloud[i].tolist(), minimum_world_y=float(cloud[i, 1]))
        return result
    out.mkdir()
    records, boards = [], []
    for pose_index, (slot, tick) in enumerate(POSES):
        images = []
        for state_index, state in enumerate(('evaluated-scratch-source', 'instantaneous-native16')):
            cloud = clouds[slot, tick, state]
            markers = contacts(cloud)
            for view in ('front', 'side', 'underside'):
                axes = (0, 1, 2) if view == 'front' else (2, 1, 0) if view == 'side' else (0, 2, 1)
                view_cloud, vl, vh = cloud.copy(), low.copy(), high.copy()
                if view == 'underside':
                    view_cloud[:, 1] *= -1
                    vl[1], vh[1] = -high[1], -low[1]
                for mode in ('material', 'owner'):
                    rows = []
                    for row, color, uv, texture in mapped:
                        if mode == 'owner':
                            rgb = BASE.OWNER_RGB[profile['joints'][row['owner']]['name']]
                            color, texture = np.tile(np.asarray((*rgb, 255), float), (3, 1)), None
                        rows.append((view_cloud[row['point_indices']], color, uv, texture))
                    path = out / f'{pose_index}-{slot}-{tick:g}-{state}-{view}-{mode}.png'
                    P.raster(rows, path, axes, vl, vh, f'{slot} {tick:g} / {state} / {view} / {mode}')
                    image = Image.open(path).convert('RGB')
                    draw = ImageDraw.Draw(image)
                    center = (vl + vh) / 2
                    scale = min(320 / max(vh[axes[0]] - vl[axes[0]], 1), 290 / max(vh[axes[1]] - vl[axes[1]], 1))
                    def project(point):
                        p = np.asarray(point).copy()
                        if view == 'underside': p[1] *= -1
                        return (384 / 2 + (p[axes[0]] - center[axes[0]]) * scale,
                                384 / 2 + 7 - (p[axes[1]] - center[axes[1]]) * scale)
                    if view != 'underside':
                        for y, color in ((0., (250, 225, 150)), (-2., (250, 90, 90))):
                            py = project((0, y, 0))[1]
                            draw.line((32, py, 352, py), fill=color, width=1)
                    for side, labels in markers.items():
                        for label, marker in labels.items():
                            px, py = project(marker['point'])
                            rgb = (100, 255, 130) if label == 'authentic-exterior' else (255, 195, 70)
                            draw.ellipse((px - 3, py - 3, px + 3, py + 3), outline=rgb, width=1)
                            draw.text((px + 4, py - 8), ('E' if label == 'authentic-exterior' else 'C') + side, fill=rgb)
                    summary = 'Y: ' + ' / '.join(side + ' E' + format(labels['authentic-exterior']['minimum_world_y'], '.1f') +
                                                ' C' + format(labels['generated-closure']['minimum_world_y'], '.1f')
                                                for side, labels in markers.items())
                    draw.text((8, 24), summary, fill=(235, 240, 245))
                    draw.rectangle((0, 350, 384, 384), fill=(29, 36, 47))
                    draw.text((6, 352), 'E authentic exterior / C generated closure minimum', fill=(220, 235, 240))
                    draw.text((6, 367), 'Cached scratch poses only; no scene/packet/CPU/GPU', fill=(185, 200, 215))
                    image.save(path)
                    images.append((state_index, view, mode, image))
                    records.append(dict(slot=slot, tick=tick, state=state, view=view, mode=mode,
                                        image=path.name, sha256=sha(path), cloud_sha256=P.digest(cloud), contacts=markers))
        board = Image.new('RGB', (1152, 1536), (255, 255, 255))
        for state_index, view, mode, image in images:
            board.paste(image, (('front', 'side', 'underside').index(view) * 384,
                               (state_index * 2 + ('material', 'owner').index(mode)) * 384))
        path = out / f'board-{pose_index}-{slot}-{tick:g}.png'
        board.save(path)
        boards.append(dict(path=path.name, sha256=sha(path)))
    need(BASE.inventory(package) == before and sha(author['candidate']) == report['source_sha256'], 'Original source38/current43 changed')
    need(all(sha(ROOT / p) == h for p, h in ready['consumed_RAW'].items()), 'Consumed cached cloud/material readset changed')
    result = dict(schema='zangief-source38-scratch-whole-boot-contact-material-witness-v2', passed=True,
                  source_sha256=report['source_sha256'], actual_contact_receipt_sha256=REPORT_SHA,
                  helper_sha256=sha(__file__), consumed_RAW=ready['consumed_RAW'], rendered_boot_faces=821,
                  acquired_exterior_faces=336, generated_closure_faces=485, poses=POSES, rows=records, boards=boards,
                  RAW_PNGs=39, all4_original_RGBA16_tiles=list(tiles.values()), fixed_bounds=[low.tolist(), high.tolist()],
                  new_pose_source_scene_packet_model_or_weights_generated=False,
                  sole_joint_gap_visual_or_temporal_codec_native_CPU_GPU_or_adoption_accepted=False,
                  scope='Actual cached evaluated-source and instantaneous storage poses; complete boot subset, original material correspondence and explicit fixed projection only.')
    path = out / 'material-witness.json'
    path.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(dict(passed=True, report=str(path), sha256=sha(path), RAW_PNGs=39)))


if __name__ == '__main__':
    main()
