"""Read the actual current jump/Up B packets and lower-leg model trajectories.

Host Float64 reconstruction of the existing native16 channels, not native CPU,
RSP, source-scene evaluation, terrain, or gameplay. No threshold is invented.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
from scripts.skellington_humanoid.animation import decode_tracks, unpack_pose

SLOTS = ('USP_GROUND', 'USP_AIR', 'JUMP', 'JUMP_BACK', 'JUMP_AERIAL', 'JUMP_AERIAL_BACK')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def matrix(values):
    x, y, z = values[:3]
    sx, sy, sz = math.sin(x), math.sin(y), math.sin(z)
    cx, cy, cz = math.cos(x), math.cos(y), math.cos(z)
    result = np.eye(4)
    result[:3, :3] = np.asarray([
        [cy * cz, sx * sy * cz - cx * sz, cx * sy * cz + sx * sz],
        [cy * sz, sx * sy * sz + cx * cz, cx * sy * sz - sx * cz],
        [-sy, sx * cy, cx * cy]]) @ np.diag(values[6:9])
    result[:3, 3] = values[3:6]
    return result


def worlds(profile, tracks, clock):
    result = []
    for joint in profile['joints']:
        local = matrix(unpack_pose(tracks[joint['index']].sample(clock)))
        result.append(local if joint['parent'] is None else result[joint['parent']] @ local)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    package = args.package.resolve()
    if args.output.exists():
        raise FileExistsError('Fresh packet-motion report required')
    profile = json.loads((package / 'profile.json').read_bytes())
    bindings = json.loads((package / 'animation_sources.json').read_bytes())
    main_data = (package / 'main.bin').read_bytes()
    size = struct.unpack_from('>f', main_data, profile['engine']['attribute_offset'])[0]
    fighter = MF.load(package / 'main.bin', package / 'character.bin',
        profile['donor']['main']['table_head'], profile['donor']['main']['resource_head'],
        profile['donor']['character']['table_head'])
    hi = fighter.details['hi']
    geometry, _ = MF.decode_model(fighter, hi['joints'], hi['mobjs'], [(j.index, j.dl) for j in hi['joints']])
    names = {j['name']: j['index'] for j in profile['joints']}
    sides = {side: {names[part + '.' + side] for part in ('shin', 'ankle', 'foot')} for side in 'LR'}
    points = {}
    triangles = {side: 0 for side in 'LR'}
    for triangle in geometry.tris:
        owner = triangle.corners[0][0]
        for side, owners in sides.items():
            if owner in owners:
                triangles[side] += 1
                points.setdefault(owner, set()).update(tuple(corner[1]) for corner in triangle.corners)
    points = {owner: np.asarray(sorted(values), float) for owner, values in points.items()}
    if not all(triangles.values()):
        raise ValueError('Both actual lower-leg model groups required')
    consumed = {name: sha(package / name) for name in ('main.bin', 'character.bin', 'profile.json',
        'animation_sources.json', 'animations/IDLE.bin', *('animations/' + s + '.bin' for s in SLOTS))}
    def lower_bounds(frames, side):
        cloud = np.concatenate([points[owner] @ frames[owner][:3, :3].T + frames[owner][:3, 3]
                                for owner in sorted(sides[side]) if owner in points]) * size
        return dict(minimum=cloud.min(axis=0).tolist(), maximum=cloud.max(axis=0).tolist())
    idle = worlds(profile, decode_tracks((package / 'animations/IDLE.bin').read_bytes(), 26), 0)
    idle_bounds = {side: lower_bounds(idle, side) for side in 'LR'}
    rows, summaries = [], []
    for slot in SLOTS:
        tracks = decode_tracks((package / 'animations' / (slot + '.bin')).read_bytes(), 26)
        durations = {track.duration for track in tracks.values()}
        if len(durations) != 1:
            raise ValueError('One real packet duration required: ' + slot)
        duration = durations.pop()
        source_rows = []
        for quarter in range(4 * duration + 1):
            tick = quarter / 4
            frames = worlds(profile, tracks, tick)
            bounds = {side: lower_bounds(frames, side) for side in 'LR'}
            record = dict(slot=slot, tick=tick, lower_leg_bounds_world=bounds,
                lower_leg_minimum_height_above_Idle_world={side: bounds[side]['minimum'][1] -
                    idle_bounds[side]['minimum'][1] for side in 'LR'},
                root_body_translation_world=(frames[names['root']][:3, 3] * size).tolist(),
                pelvis_translation_world=(frames[names['pelvis']][:3, 3] * size).tolist(),
                foot_heads_world={side: (frames[names['foot.' + side]][:3, 3] * size).tolist() for side in 'LR'})
            rows.append(record)
            source_rows.append(record)
        summaries.append(dict(slot=slot, bound_action=bindings[slot]['action'], duration_ticks=duration,
            packet_sha256=consumed['animations/' + slot + '.bin'],
            maximum_lower_leg_minimum_rise_from_Idle_world={side: max(
                (dict(tick=r['tick'], rise=r['lower_leg_minimum_height_above_Idle_world'][side]) for r in source_rows),
                key=lambda item: item['rise']) for side in 'LR'}))
    if any(sha(package / name) != digest for name, digest in consumed.items()):
        raise ValueError('Read-only motion audit changed an input')
    report = dict(schema='skellington-current-packet-lower-leg-motion-diagnostic-v1', pass_all=True,
        package=str(package), source_inputs_RAW=consumed, total_decoded_triangles=len(geometry.tris),
        selected_lower_leg_triangles=triangles, selected_lower_leg_owners={s: sorted(v) for s, v in sides.items()},
        Size_applied_once=size, idle_bounds=idle_bounds, summaries=summaries, rows=rows,
        source_scene_evaluated=False, native_CPU_RSP_GPU_or_gameplay_accepted=False,
        description='Actual model pieces owned by shin/ankle/foot, not a newly classified anatomical sole; native16 Float64 host reconstruction')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    print(json.dumps(dict(report=str(args.output), sha256=sha(args.output), summaries=summaries)))


if __name__ == '__main__':
    main()
