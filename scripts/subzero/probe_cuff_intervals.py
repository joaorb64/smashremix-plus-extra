"""Actual provisional calf clouds: exact bounded per-pose angular intervals.

This read-only measurement distinguishes a conflicting constant fit from an
individually impossible pose. The -1.5 construction reserve and -2 final floor
are reported separately. No candidate is accepted or edited by this script.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.blitz_humanoid.profile import chain, target
from scripts.subzero.native_specials import triangles, local

PACKAGE = ROOT / 'extra_characters/SubZero'
CHANGED = ('WALK_MEDIUM', 'WALK_FAST', 'DASH', 'RUN', 'RUN_BRAKE')
BOUND = math.radians(15)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def intervals(constant, cosine, sine, threshold, bound):
    """Intersect exact sinusoid half-spaces; no sampled-angle feasibility claim."""
    if bound < 1e-12:
        return [[0., 0.]] if all(a + b >= threshold - 1e-10 for a, b in zip(constant, cosine)) else []
    valid = [(-bound, bound)]
    for a, b, c in zip(constant, cosine, sine):
        radius = math.hypot(b, c)
        if radius < 1e-12:
            if a < threshold - 1e-10:
                return []
            continue
        value = (threshold - a) / radius
        if value > 1 + 1e-12:
            return []
        if value <= -1:
            continue
        phase, width = math.atan2(c, b), math.acos(max(-1., min(1., value)))
        cuts = [-bound, bound]
        for k in range(-2, 3):
            for point in (phase - width + k * math.tau, phase + width + k * math.tau):
                if -bound < point < bound:
                    cuts.append(point)
        cuts = sorted(set(cuts))
        own = [(x, y) for x, y in zip(cuts, cuts[1:]) if a + b * math.cos((x + y) / 2) + c * math.sin((x + y) / 2) >= threshold - 1e-10]
        # A zero-width physical tangent is retained explicitly, not rounded
        # into a false interval. It is inadequate for a robust saved motion.
        for x in cuts:
            if abs(a + b * math.cos(x) + c * math.sin(x) - threshold) <= 1e-9:
                own.append((x, x))
        valid = [(max(x, a), min(y, b)) for x, y in valid for a, b in own if max(x, a) <= min(y, b) + 1e-12]
        if not valid:
            return []
    merged = []
    for a, b in sorted(valid):
        if merged and a <= merged[-1][1] + 1e-10:
            merged[-1][1] = max(b, merged[-1][1])
        else:
            merged.append([a, b])
    return merged


def probe(study, calibration, construction_path, output):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use coordinator existing lease')
    if output.exists():
        raise FileExistsError('Preserve earlier source/measurement attempts')
    output.mkdir(parents=True)
    result = dict(pass_all=False, rows=[], per_side={s: dict(strict_infeasible=[], construction_infeasible=[]) for s in 'LR'})
    def save():
        (output / 'cuff-intervals.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    try:
        author = json.loads((study / 'authoring.json').read_text(encoding='utf-8'))
        construction = json.loads(construction_path.read_text(encoding='utf-8'))
        if sha(Path(author['candidate'])) != author['candidate_sha256'] or any(sha(PACKAGE / n) != h for n, h in author['baseline64_files'].items()):
            raise ValueError('Frozen baseline source/package changed')
        expected = construction['provisional_native_sha256']
        if set(expected) != set(author['motion_tuning']) or any(sha(calibration / (s + '.bin')) != h for s, h in expected.items()):
            raise ValueError('Use the exact failed author provisional native bank')
        profile = json.loads((PACKAGE / 'profile.json').read_text(encoding='utf-8'))
        model = (PACKAGE / 'character.bin').read_bytes()
        fields = set(chain(model, profile['donor']['character']['table_head']))
        clouds = {}
        for j in profile['joints']:
            field = profile['descriptor']['high_offset'] + j['index'] * profile['descriptor']['stride_bytes'] + 4
            if field in fields:
                rows = triangles(model, target(model, field), profile['donor']['character']['table_head'])
                if rows:
                    clouds[j['index']] = np.asarray(sorted({p for t in rows for p, rgba in t}), float)
        def worlds(data, tick):
            world = []
            for j in profile['joints']:
                m = np.asarray(local(unpack_pose(data[j['index']].sample(tick))))
                world.append(m if j['parent'] is None else world[j['parent']] @ m)
            return world
        old = worlds(decode_tracks((PACKAGE / 'animations/IDLE.bin').read_bytes(), 26), 0)
        baseline = min(float((p @ old[i][:3, :3].T + old[i][:3, 3])[:, 1].min()) for i, p in clouds.items())
        size = author['motion_tuning']['RUN']['default_actor_size']
        guides = {(g['slot'], g['frame']): g for g in author['source_support_guides']}
        result.update(first_source_sha256=author['candidate_sha256'], calibration_native_sha256=expected,
                      construction_receipt_sha256=sha(construction_path), original_body_sha256=sha(PACKAGE / 'character.bin'),
                      angle_bound_radians=BOUND, default_actor_size=size, baseline_floor_native=baseline,
                      actual_source_fade='Original finite acting envelope, linearly interpolated between keyed weights',
                      final_strict_floor_default_native=-2., separate_construction_target_default_native=-1.5,
                      source_or_native_saved=False, candidate_accepted=False)
        grid = np.linspace(-BOUND, BOUND, 121)
        for slot in CHANGED:
            data = decode_tracks((calibration / (slot + '.bin')).read_bytes(), 26)
            end = author['motion_tuning'][slot]['duration_ticks']
            for step in range(end * 4 + 1):
                tick = step / 4
                world = worlds(data, tick)
                lo, hi, f = int(tick), min(int(tick) + 1, end), tick - int(tick)
                weight = guides[slot, lo]['source_weight'] * (1 - f) + guides[slot, hi]['source_weight'] * f
                for side, shin, foot in (('L', 17, 19), ('R', 22, 24)):
                    origin = world[shin][:3, 3]
                    axis = world[foot][:3, 3] - origin
                    axis /= np.linalg.norm(axis)
                    points = clouds[shin] @ world[shin][:3, :3].T
                    parallel = (points @ axis)[:, None] * axis
                    radial = points - parallel
                    constant, cosine, sine = origin[1] + parallel[:, 1], radial[:, 1], np.cross(axis, radial)[:, 1]
                    bound = BOUND * weight
                    strict = intervals(constant, cosine, sine, baseline - 2 / size, bound)
                    reserve = intervals(constant, cosine, sine, baseline - 1.5 / size, bound)
                    ys = constant[None, :] + cosine[None, :] * np.cos(grid[:, None] * weight) + sine[None, :] * np.sin(grid[:, None] * weight)
                    minima = (ys.min(1) - baseline) * size
                    best = int(np.argmax(minima))
                    vertex = int(np.argmin(ys[best]))
                    row = dict(slot=slot, frame=tick, side=side, weight=weight,
                               feasible_effective_angle_intervals_strict=strict,
                               feasible_effective_angle_intervals_construction=reserve,
                               sampled_best_effective_angle_radians=float(grid[best] * weight),
                               sampled_best_floor_delta_native=float(minima[best]),
                               sampled_best_limiting_vertex=clouds[shin][vertex].tolist())
                    result['rows'].append(row)
                    if not strict:
                        result['per_side'][side]['strict_infeasible'].append(row)
                    if not reserve:
                        result['per_side'][side]['construction_infeasible'].append(row)
        result.update(pass_all=True, calf_pose_rows=len(result['rows']), all_individual_poses_feasible_at_strict_floor=all(not r['strict_infeasible'] for r in result['per_side'].values()),
                      all_individual_poses_feasible_at_construction_target=all(not r['construction_infeasible'] for r in result['per_side'].values()),
                      smooth_or_keyed_phasewise_fit_not_established=True,
                      exact_intervals_use_all_actual_calf_vertices=True, helper_sha256=sha(Path(__file__)))
        save()
        print(json.dumps(dict(measurement_pass=True, rows=len(result['rows']), per_side={s:{k:len(v) for k,v in r.items()} for s,r in result['per_side'].items()}, strict_feasible=result['all_individual_poses_feasible_at_strict_floor'], construction_feasible=result['all_individual_poses_feasible_at_construction_target'])))
    except Exception:
        save()
        (output / 'exception.txt').write_text(traceback.format_exc(), encoding='utf-8')
        raise


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--study-dir', type=Path, required=True)
    p.add_argument('--calibration-dir', type=Path, required=True)
    p.add_argument('--construction', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args()
    probe(a.study_dir.resolve(), a.calibration_dir.resolve(), a.construction.resolve(), a.output_dir.resolve())
