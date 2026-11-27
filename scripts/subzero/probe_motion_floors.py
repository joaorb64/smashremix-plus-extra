"""Read all actual packed quarter poses once; identify cuffs, soles and reserves."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz_humanoid.profile import chain, target
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.subzero.native_specials import local, triangles

PACKAGE = ROOT / 'extra_characters/SubZero'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def probe(study, output):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use the coordinator existing lease')
    if output.exists():
        raise FileExistsError('Preserve previous floor/source attempts')
    output.mkdir(parents=True)
    report = dict(pass_all=False, poses=[], failures=[], per_slot={})
    def save():
        (output / 'floor-scan.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    try:
        author = json.loads((study / 'authoring.json').read_text(encoding='utf-8'))
        if sha(Path(author['candidate'])) != author['candidate_sha256'] or any(sha(PACKAGE / n) != h for n, h in author['baseline64_files'].items()):
            raise ValueError('Frozen candidate and all64 canonical files must remain exact')
        profile = json.loads((PACKAGE / 'profile.json').read_text(encoding='utf-8'))
        model = (PACKAGE / 'character.bin').read_bytes()
        fields = set(chain(model, profile['donor']['character']['table_head']))
        clouds, count = {}, 0
        for j in profile['joints']:
            field = profile['descriptor']['high_offset'] + j['index'] * profile['descriptor']['stride_bytes'] + 4
            if field not in fields:
                continue
            rows = triangles(model, target(model, field), profile['donor']['character']['table_head'])
            count += len(rows)
            if rows:
                clouds[j['index']] = np.asarray(sorted({p for t in rows for p, color in t}), float)
        if count != 741:
            raise ValueError('Retain all741 actual native faces')
        def worlds(tracks, tick):
            result = []
            for j in profile['joints']:
                m = np.asarray(local(unpack_pose(tracks[j['index']].sample(tick))))
                result.append(m if j['parent'] is None else result[j['parent']] @ m)
            return result
        def minima(matrices):
            result = {}
            for i, points in clouds.items():
                m = matrices[i]
                posed = points @ m[:3, :3].T + m[:3, 3]
                at = int(np.argmin(posed[:, 1]))
                result[i] = dict(lowest_y_native=float(posed[at, 1]), local_vertex=points[at].tolist(), bone=profile['joints'][i]['name'])
            return result
        baseline = minima(worlds(decode_tracks((PACKAGE / 'animations/IDLE.bin').read_bytes(), 26), 0))
        floor = min(v['lowest_y_native'] for v in baseline.values())
        size = next(iter(author['motion_tuning'].values()))['default_actor_size']
        report.update(source_sha256=author['candidate_sha256'], actual_native_faces=count,
                      model_sha256=sha(PACKAGE / 'character.bin'), original_idle0_minima=baseline,
                      baseline_whole_body_floor_native=floor, default_actor_size=size,
                      strict_floor_delta_native=-2, strict_planted_sole_delta_native=2,
                      source_and_native_saved=False, pass_all_means_measurement_complete_not_geometry_acceptance=True)
        for slot, row in author['motion_tuning'].items():
            path = study / 'animations' / (slot + '.bin')
            if sha(path) != author['actions'][slot]['sha256']:
                raise ValueError('Frozen candidate native clip changed')
            tracks = decode_tracks(path.read_bytes(), 26)
            summary = dict(minimum_body_floor_delta_native=float('inf'), minimum_pose=None,
                           maximum_planted_sole_delta_native=0., bad_quarter_poses=0)
            report['per_slot'][slot] = summary
            for step in range(row['duration_ticks'] * 4 + 1):
                tick = step / 4
                values = minima(worlds(tracks, tick))
                i = min(values, key=lambda i: values[i]['lowest_y_native'])
                worst = values[i]
                delta = (worst['lowest_y_native'] - floor) * size
                soles = {str(f): (values[f]['lowest_y_native'] - baseline[f]['lowest_y_native']) * size for f in (19, 24)}
                lo, hi = int(tick), min(int(tick) + 1, row['duration_ticks'])
                left = next(g for g in author['source_support_guides'] if g['slot'] == slot and g['frame'] == lo)
                right = next(g for g in author['source_support_guides'] if g['slot'] == slot and g['frame'] == hi)
                support = sorted(set(left['support']) & set(right['support']))
                support_error = max((abs(soles[str(f)]) for f, side in ((19, 'L'), (24, 'R')) if side in support), default=0.)
                entry = dict(slot=slot, frame=tick, body_floor_delta_native=delta, worst_body_joint=i,
                             worst_body_vertex=worst, sole_delta_native=soles, support=support,
                             maximum_planted_sole_delta_native=support_error)
                report['poses'].append(entry)
                if delta < summary['minimum_body_floor_delta_native']:
                    summary.update(minimum_body_floor_delta_native=delta, minimum_pose=entry)
                summary['maximum_planted_sole_delta_native'] = max(summary['maximum_planted_sole_delta_native'], support_error)
                if delta < -2 or support_error > 2:
                    report['failures'].append(entry)
                    summary['bad_quarter_poses'] += 1
        report.update(pass_all=True, actual_quarter_poses=len(report['poses']),
                      geometry_passes_unchanged_floor_and_support_limits=not report['failures'],
                      helper_sha256=sha(Path(__file__)))
        save()
        print(json.dumps(dict(measurement_pass=True, quarter_poses=len(report['poses']), failures=len(report['failures']), per_slot=report['per_slot'])))
    except Exception:
        save()
        (output / 'exception.txt').write_text(traceback.format_exc(), encoding='utf-8')
        raise


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--study-dir', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args()
    probe(a.study_dir.resolve(), a.output_dir.resolve())
