"""Render actual exported photo-study body/ball and unchanged native clips.

Character-owned packed actor preview; no compiled File, GPU, world projectile
or manual gameplay acceptance is implied. Source coordinates are not rendered.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.rodman.render_kit_packed import raster
from scripts.rodman.signature_data import TIMINGS
from scripts.rodman.visual_takes import select, metadata


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer heavy lease required')
    p = argparse.ArgumentParser(); p.add_argument('--study', type=Path, required=True)
    p.add_argument('--export', dest='export_dir', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--action', choices=('IDLE', 'PASS_GROUND', 'DUNK_GROUND', 'LANDING_SPECIAL'), required=True)
    p.add_argument('--view', choices=('front', 'side', 'three-quarter'), required=True); a = p.parse_args()
    study, exported, output = a.study.resolve(), a.export_dir.resolve(), a.output.resolve()
    if output.exists():
        raise FileExistsError('Fresh actual packed preview required')
    source = json.loads((study/'visual-study.json').read_text())
    proof = json.loads((exported/'model-report.json').read_text())
    if not proof['pass_all'] or proof['candidate_sha256'] != source['candidate_sha256'] or proof['visual_author_sha256'] != sha(study/'visual-study.json'):
        raise ValueError('Exact exported saved visual study required')
    bindings, source_actions, expected_clips, _ = select(source, study, ROOT/'extra_characters/Rodman')
    if sha(exported/'animations'/(a.action+'.bin')) != expected_clips[a.action]:
        raise ValueError('Actual packed clip differs from declared source/grounding/interpolation receipt')
    if any(sha(exported/n) != row['sha256'] for n, row in proof['files'].items()):
        raise ValueError('Actual native export changed')
    profile = json.loads((ROOT/'extra_characters/Rodman/profile.json').read_text())
    fighter = MF.load(exported/'main.bin', exported/'character.bin',
        main_int_head=profile['donor']['main']['table_head'], main_ext_head=profile['donor']['main']['resource_head'],
        char_int_head=profile['donor']['character']['table_head'])
    hi = fighter.details['hi']; size = struct.unpack_from('>f', (exported/'main.bin').read_bytes(), profile['engine']['attribute_offset'])[0]
    held = proof['model_report']['held_football_display']; geometries = {}
    for visible in (False, True):
        geometry, _ = MF.decode_model(fighter, hi['joints'], hi['mobjs'],
            [(j.index, held if visible and j.index == 12 else j.dl) for j in hi['joints']])
        expected = source['total_triangles'] if visible else source['body_triangles']
        if len(geometry.tris) != expected:
            raise ValueError('Actual exported body/held source triangle counts differ')
        materials = {}
        for key, desc in geometry.materials.items():
            if not desc['tex_on']:
                materials[key] = None; continue
            width, height = MF.texture_dimensions(desc['size'], desc['wrap'])
            fmt, bits = desc['tile']
            if (fmt, bits) != (0, 2) or width*height > 2048:
                raise ValueError('Actual native RGBA16 texture contract changed')
            materials[key] = MF.decode_texture(fighter.char, desc['img'], fmt, bits, width, height, desc['pal'])
        geometries[visible] = dict(
            points=np.asarray([c[1] for t in geometry.tris for c in t.corners], float),
            owners=np.asarray([c[0] for t in geometry.tris for c in t.corners], int),
            colors=[np.asarray([c[4] for c in t.corners], float) for t in geometry.tris],
            uv=[np.asarray([(c[3][0]-t.tile_ul[0], c[3][1]-t.tile_ul[1]) for c in t.corners], float) for t in geometry.tris],
            textures=[materials[t.material] for t in geometry.tris])
    tracks = decode_tracks((exported/'animations'/(a.action+'.bin')).read_bytes(), 26)
    duration, markers = TIMINGS[a.action]

    def cloud(tick):
        visible = 'BALL_SHOW' in markers and markers['BALL_SHOW'] <= tick < markers['BALL_RELEASE']
        geometry = geometries[visible]; worlds = []
        for j in profile['joints']:
            values = unpack_pose(tracks[j['index']].sample(tick)); local = np.eye(4)
            local[:3, :3] = MF.rot_zyx(*values[:3])@np.diag(values[6:]); local[:3, 3] = values[3:6]
            worlds.append(local if j['parent'] is None else worlds[j['parent']]@local)
        points = np.empty_like(geometry['points'])
        for owner in set(geometry['owners'].tolist()):
            ids = np.where(geometry['owners'] == owner)[0]
            points[ids] = (geometry['points'][ids]@worlds[owner][:3, :3].T+worlds[owner][:3, 3])*size
        return points, visible

    def projection(points):
        if a.view != 'three-quarter':
            return points
        # Source camera+authorX/-authorY maps to native+X/+Z; use
        # orthonormal right/up/depth rows, retaining genuine native depth.
        c, s = 2/np.sqrt(5), 1/np.sqrt(5)
        return points@np.asarray([[c, 0, -s], [0, 1, 0], [s, 0, c]]).T

    bounds = [projection(cloud(tick)[0]) for tick in range(duration+1)]
    low = np.min([q.min(axis=0) for q in bounds], axis=0); high = np.max([q.max(axis=0) for q in bounds], axis=0)
    output.mkdir(parents=True); rows = []
    for tick in range(duration+1):
        points, visible = cloud(tick); geometry = geometries[visible]
        triangles = projection(points).reshape((-1, 3, 3))
        surfaces = [(tri, geometry['colors'][i], geometry['uv'][i], geometry['textures'][i]) for i, tri in enumerate(triangles)]
        path = output/(a.action.lower()+'-'+a.view+'-'+f'{tick:03d}'+'.png')
        margin = raster(surfaces, path, (2, 1, 0) if a.view == 'side' else (0, 1, 2), low, high,
                        f'Rodman actual packed / {a.action} / {tick}')
        feet = {}
        for side, owner in [('L', 19), ('R', 24)]:
            ids = np.where(geometry['owners'] == owner)[0]
            feet[side] = float(points[ids, 1].min())
        rows.append(dict(action='RODMAN_'+a.action, tick=tick, view='native-'+a.view,
                         image=path.name, sha256=sha(path), held_ball_visible=visible,
                         whole_native_soles=feet, margin_pixels=margin))
    result = dict(pass_all=True, source_sha256=source['candidate_sha256'], export_sha256=sha(exported/'model-report.json'),
                  source_fps=60, duration_ticks=duration, actual_model_sha256=sha(exported/'character.bin'),
                  actual_clip_sha256=sha(exported/'animations'/(a.action+'.bin')), default_size_applied_once=size,
                  source_coordinates_rendered=False, actor_and_phase_held_ball_only=True, frames=rows,
                  loop=bindings[a.action]['loop'], actual_source_Action_count=len(source_actions),
                  live_gameplay_verified=False)
    result.update(metadata(source, study))
    (output/'preview.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(dict(pass_all=True, action=a.action, frames=len(rows), actual_packed=True)))


if __name__ == '__main__':
    main()
