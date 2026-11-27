"""Bounded read-only whole-leg transport, with fixed actual hip/ankle endpoints."""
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
from scripts.blitz_humanoid.profile import chain, target
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.subzero.native_specials import triangles, local

PACKAGE = ROOT / 'extra_characters/SubZero'
SLOTS = ('WALK_MEDIUM', 'WALK_FAST', 'DASH', 'RUN', 'RUN_BRAKE')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def transport(first, last):
    """Minimal rotations mapping row-vector directions; antipodes are rejected."""
    a = first / np.linalg.norm(first, axis=1)[:, None]
    b = last / np.linalg.norm(last, axis=1)[:, None]
    cross, dot = np.cross(a, b), np.sum(a * b, axis=1)
    if np.any(dot < -.99):
        raise ValueError('Bounded knee plane unexpectedly reaches an antipodal transport')
    skew = np.zeros((len(a), 3, 3))
    skew[:, 0, 1], skew[:, 0, 2] = -cross[:, 2], cross[:, 1]
    skew[:, 1, 0], skew[:, 1, 2] = cross[:, 2], -cross[:, 0]
    skew[:, 2, 0], skew[:, 2, 1] = -cross[:, 1], cross[:, 0]
    return np.eye(3)[None, :, :] + skew + (skew @ skew) / (1 + dot[:, None, None])


def probe(study, calibration, construction_path, output):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use coordinator existing lease')
    if output.exists():
        raise FileExistsError('Keep previous bounded measurements')
    output.mkdir(parents=True)
    report = dict(pass_all=False, sides={})
    def save():
        (output / 'knee-plane.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    try:
        author = json.loads((study / 'authoring.json').read_text(encoding='utf-8'))
        construction = json.loads(construction_path.read_text(encoding='utf-8'))
        if sha(Path(author['candidate'])) != author['candidate_sha256'] or any(sha(PACKAGE / n) != h for n, h in author['baseline64_files'].items()):
            raise ValueError('Frozen qualified source/package changed')
        identities = construction['provisional_native_sha256']
        if any(sha(calibration / (s + '.bin')) != h for s, h in identities.items()):
            raise ValueError('Actual provisional new-height/reach bank changed')
        profile = json.loads((PACKAGE / 'profile.json').read_text(encoding='utf-8'))
        data = (PACKAGE / 'character.bin').read_bytes()
        fields = set(chain(data, profile['donor']['character']['table_head']))
        clouds, face_count = {}, {}
        for joint in profile['joints']:
            field = profile['descriptor']['high_offset'] + joint['index'] * profile['descriptor']['stride_bytes'] + 4
            if field in fields:
                rows = triangles(data, target(data, field), profile['donor']['character']['table_head'])
                if rows:
                    clouds[joint['index']] = np.asarray(sorted({p for t in rows for p, color in t}), float)
                    face_count[joint['index']] = len(rows)
        if sum(face_count.values()) != 741:
            raise ValueError('Keep the exact whole741-face body')
        def world(tracks, tick):
            result = []
            for j in profile['joints']:
                m = np.asarray(local(unpack_pose(tracks[j['index']].sample(tick))))
                result.append(m if j['parent'] is None else result[j['parent']] @ m)
            return result
        base = world(decode_tracks((PACKAGE / 'animations/IDLE.bin').read_bytes(), 26), 0)
        baseline = min(float((p @ base[i][:3, :3].T + base[i][:3, 3])[:, 1].min()) for i, p in clouds.items())
        sole0 = {i: float((clouds[i] @ base[i][:3, :3].T + base[i][:3, 3])[:, 1].min()) for i in (19, 24)}
        size = author['motion_tuning']['RUN']['default_actor_size']
        guides = {(g['slot'], g['frame']): g for g in author['source_support_guides']}
        samples, sides, sole_rows = [], {s: [] for s in 'LR'}, []
        for slot in SLOTS:
            tracks = decode_tracks((calibration / (slot + '.bin')).read_bytes(), 26)
            end = author['motion_tuning'][slot]['duration_ticks']
            for step in range(end * 4 + 1):
                tick = step / 4
                matrices = world(tracks, tick)
                lo, hi, f = int(tick), min(int(tick) + 1, end), tick - int(tick)
                weight = guides[slot, lo]['source_weight'] * (1 - f) + guides[slot, hi]['source_weight'] * f
                support = sorted(set(guides[slot, lo]['support']) & set(guides[slot, hi]['support']))
                samples.append(dict(slot=slot, frame=tick, finite_weight=weight, support=support))
                for side, upper, shin, foot in (('L', 16, 17, 19), ('R', 21, 22, 24)):
                    sides[side].append((matrices[upper], matrices[shin], matrices[foot]))
                    sole = float((clouds[foot] @ matrices[foot][:3, :3].T + matrices[foot][:3, 3])[:, 1].min())
                    sole_rows.append(dict(slot=slot, frame=tick, side=side, support=side in support, sole_delta_native=(sole - sole0[foot]) * size))
        weights = np.asarray([r['finite_weight'] for r in samples])
        calf_angles = np.radians(np.arange(-15, 15.001, .5))
        plane_angles = np.radians(np.arange(-10, 10.001, .5))
        report.update(first_source_sha256=author['candidate_sha256'], calibration_native_sha256=identities,
            construction_receipt_sha256=sha(construction_path), body_sha256=sha(PACKAGE / 'character.bin'),
            actual_changed_quarter_poses=len(samples), plane_angle_bound_degrees=10, calf_angle_bound_degrees=15,
            strict_floor=-2, distinct_construction_target=-1.5, sole_rows=sole_rows,
            maximum_actual_planted_sole_delta_native=max(abs(r['sole_delta_native']) for r in sole_rows if r['support']),
            source_saved=False, candidate_accepted=False, interpolation_after_source_rebake_not_established=True)
        for side, upper, shin, foot in (('L', 16, 17, 19), ('R', 21, 22, 24)):
            matrices = np.asarray(sides[side])
            hu, kl, ankle = matrices[:, 0, :3, 3], matrices[:, 1, :3, 3], matrices[:, 2, :3, 3]
            original_upper, original_lower = kl - hu, ankle - kl
            axis = ankle - hu
            axis /= np.linalg.norm(axis, axis=1)[:, None]
            parallel = np.sum(original_upper * axis, axis=1)[:, None] * axis
            radial = original_upper - parallel
            cross = np.cross(axis, radial)
            foot_cloud = np.einsum('nij,kj->nki', matrices[:, 2, :3, :3], clouds[foot]) + ankle[:, None, :]
            foot_min = foot_cloud[:, :, 1].min(1)
            trials, best_per_pose = [], np.full(len(samples), -np.inf)
            zero_error = link_error = 0.
            for plane in plane_angles:
                angle = plane * weights
                knee = hu + parallel + radial * np.cos(angle)[:, None] + cross * np.sin(angle)[:, None]
                ru = transport(original_upper, knee - hu)
                rl = transport(original_lower, ankle - knee)
                upper_rotation, lower_rotation = ru @ matrices[:, 0, :3, :3], rl @ matrices[:, 1, :3, :3]
                top_cloud = np.einsum('nij,kj->nki', upper_rotation, clouds[upper]) + hu[:, None, :]
                top_min = top_cloud[:, :, 1].min(1)
                points = np.einsum('nij,kj->nki', lower_rotation, clouds[shin])
                lower_axis = ankle - knee
                lower_axis /= np.linalg.norm(lower_axis, axis=1)[:, None]
                along = np.sum(points * lower_axis[:, None, :], axis=2)[:, :, None] * lower_axis[:, None, :]
                lateral, crossed = points - along, np.cross(lower_axis[:, None, :], points - along)
                constant, cosine, sine = knee[:, 1, None] + along[:, :, 1], lateral[:, :, 1], crossed[:, :, 1]
                angles = calf_angles[:, None, None] * weights[None, :, None]
                ys = constant[None, :, :] + cosine[None, :, :] * np.cos(angles) + sine[None, :, :] * np.sin(angles)
                minima = np.minimum(np.minimum(ys.min(2), top_min[None, :]), foot_min[None, :])
                floors = (minima - baseline) * size
                best_per_pose = np.maximum(best_per_pose, floors.max(0))
                for i, calf in enumerate(calf_angles):
                    at = int(np.argmin(floors[i]))
                    trials.append(dict(knee_plane_radians=float(plane), calf_axis_radians=float(calf),
                        minimum_whole_leg_floor_delta_native=float(floors[i, at]), worst_pose=samples[at]))
                link_error = max(link_error, float(np.abs(np.linalg.norm(knee - hu, axis=1) - np.linalg.norm(original_upper, axis=1)).max()), float(np.abs(np.linalg.norm(ankle - knee, axis=1) - np.linalg.norm(original_lower, axis=1)).max()))
                if abs(plane) < 1e-12:
                    zero_error = max(float(np.abs(knee - kl).max()), float(np.abs(upper_rotation - matrices[:, 0, :3, :3]).max()), float(np.abs(lower_rotation - matrices[:, 1, :3, :3]).max()))
            if zero_error > 1e-9 or link_error > 1e-9:
                raise ValueError('Zero-plane reconstruction/endpoints/fixed links changed')
            ordered = sorted(trials, key=lambda r: (abs(r['knee_plane_radians']) + abs(r['calf_axis_radians']), abs(r['knee_plane_radians'])))
            construction = [r for r in ordered if r['minimum_whole_leg_floor_delta_native'] >= -1.5]
            strict = [r for r in ordered if r['minimum_whole_leg_floor_delta_native'] >= -2]
            report['sides'][side] = dict(actual_leg_triangles=sum(face_count[i] for i in (upper, shin, foot)),
                zero_plane_reconstruction_error=zero_error, maximum_link_length_error_native=link_error,
                smallest_sampled_constant_pair_construction=construction[0] if construction else None,
                smallest_sampled_constant_pair_strict=strict[0] if strict else None,
                best_sampled_constant_pair=max(trials, key=lambda r:r['minimum_whole_leg_floor_delta_native']),
                sampled_individually_strict_infeasible=[dict(**samples[i], best_floor=float(v)) for i,v in enumerate(best_per_pose) if v < -2],
                trials=trials)
            save()
        report.update(pass_all=True, helper_sha256=sha(Path(__file__)), no_per_angle_blender_updates=True,
                      ankle_endpoints_and_foot_matrices_unchanged_in_this_proxy=True,
                      new_source_bake_packed_floor_sole_hurt_and_worldplant_still_required=True)
        save()
        print(json.dumps(dict(measurement_pass=True, source_saved=False, planted_sole=report['maximum_actual_planted_sole_delta_native'], sides={s:{k:v for k,v in r.items() if k!='trials'} for s,r in report['sides'].items()})))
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
