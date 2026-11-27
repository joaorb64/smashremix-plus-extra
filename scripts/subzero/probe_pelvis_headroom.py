"""One-cell necessary feasibility certificate for flat-foot pelvisY correction."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.blitz_humanoid.profile import target
from scripts.subzero.native_specials import triangles, local
from scripts.subzero.probe_cuff_intervals import intervals

PACKAGE = ROOT / 'extra_characters/SubZero'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def probe(study, calibration, construction, output):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use coordinator existing lease')
    if output.exists():
        raise FileExistsError('Preserve earlier analytical evidence')
    author = json.loads((study / 'authoring.json').read_text(encoding='utf-8'))
    first = json.loads(construction.read_text(encoding='utf-8'))
    if sha(Path(author['candidate'])) != author['candidate_sha256'] or any(sha(PACKAGE / n) != h for n, h in author['baseline64_files'].items()):
        raise ValueError('Current accepted source or frozen study changed')
    if any(sha(calibration / (s + '.bin')) != h for s, h in first['provisional_native_sha256'].items()):
        raise ValueError('Actual provisional native bank changed')
    profile = json.loads((PACKAGE / 'profile.json').read_text(encoding='utf-8'))
    model = (PACKAGE / 'character.bin').read_bytes()
    scale = author['motion_tuning']['RUN']['source_to_native_scale']
    size = author['motion_tuning']['RUN']['default_actor_size']
    keys = [next(g for g in author['source_support_guides'] if g['slot'] == 'RUN' and g['frame'] == t) for t in (5, 6)]
    if any('L' not in g['support'] or g['source_weight'] != 1 for g in keys):
        raise ValueError('Both bracketing source keys must actually plant the measured foot')
    solver = (ROOT / 'scripts/subzero/author_attacks.py').read_text(encoding='utf-8')
    if "if (end.head-actual_target).length>5e-5:" not in solver:
        raise ValueError('Re-establish actual source endpoint error bound')
    heel_m = author['motion_tuning']['RUN']['source_heel_clearance_m'] + .002
    flat_clearance = heel_m * scale * size
    numeric_endpoint_bound = 5e-5 * scale * size
    source_headroom = 2 - flat_clearance + numeric_endpoint_bound
    grid_step = .25 * size
    grid_headroom = math.floor(source_headroom / grid_step + 1e-12) * grid_step
    tracks = decode_tracks((calibration / 'RUN.bin').read_bytes(), 26)
    def world(data, tick):
        result = []
        for j in profile['joints']:
            m = np.asarray(local(unpack_pose(data[j['index']].sample(tick))))
            result.append(m if j['parent'] is None else result[j['parent']] @ m)
        return result
    baseline = world(decode_tracks((PACKAGE / 'animations/IDLE.bin').read_bytes(), 26), 0)
    # The original all-body floor is sealed by the completed actual741-face scan.
    floor_scan = json.loads((study.parent / 'floor-scan-v1/floor-scan.json').read_text(encoding='utf-8'))
    if not floor_scan['pass_all'] or floor_scan['source_sha256'] != author['candidate_sha256']:
        raise ValueError('Use the completed exact baseline body-floor measurement')
    floor = floor_scan['baseline_whole_body_floor_native']
    current = world(tracks, 5.5)
    field = profile['descriptor']['high_offset'] + 17 * profile['descriptor']['stride_bytes'] + 4
    rows = triangles(model, target(model, field), profile['donor']['character']['table_head'])
    points = np.asarray(sorted({p for t in rows for p, rgba in t}), float)
    origin = current[17][:3, 3]
    axis = current[19][:3, 3] - origin
    axis /= np.linalg.norm(axis)
    delta = points @ current[17][:3, :3].T
    parallel = (delta @ axis)[:, None] * axis
    radial = delta - parallel
    constant, cosine, sine = origin[1] + parallel[:, 1], radial[:, 1], np.cross(axis, radial)[:, 1]
    checks = []
    for target_floor in (-2., -1.5):
        for kind, maximum_shift in (('continuous_source_upper_bound', source_headroom), ('actual_native_translation_grid_upper_bound', grid_headroom)):
            required = floor + (target_floor - maximum_shift) / size
            angles = intervals(constant, cosine, sine, required, math.radians(15))
            checks.append(dict(target_floor_default_native=target_floor, bound_kind=kind,
                maximum_possible_quarter_shift_default_native=maximum_shift,
                feasible_calf_angle_intervals=angles, local_necessary_condition_feasible=bool(angles)))
    result = dict(measurement_complete=True, source_saved=False, candidate_accepted=False,
        slot='RUN', critical_clock=5.5, calf='L', bracketing_planted_keys=[5, 6],
        v3_provisional_sha256=first['provisional_native_sha256']['RUN'],
        original_body_sha256=sha(PACKAGE / 'character.bin'), construction_receipt_sha256=sha(construction),
        source_constant_flat_sole_clearance_m=heel_m, source_flat_sole_clearance_default_native=flat_clearance,
        conservative_existing_solver_endpoint_bound_default_native=numeric_endpoint_bound,
        source_keyed_positive_headroom_default_native=source_headroom,
        translation_quantum_default_native=grid_step, allowed_grid_key_headroom_default_native=grid_headroom,
        checks=checks, no_per_pose_or_native_source_modified=True,
        interpretation='An empty exact continuous interval at the maximal allowed key shift disproves this fixed-flat-foot pelvis-only correction before any author. Original loop/Idle/Dash joins only restrict it further.',
        shared_physics_TopN_ECB_unchanged=True, helper_sha256=sha(Path(__file__)))
    output.mkdir(parents=True)
    (output / 'pelvis-headroom.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--study-dir', type=Path, required=True)
    p.add_argument('--calibration-dir', type=Path, required=True)
    p.add_argument('--construction', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args()
    probe(a.study_dir.resolve(), a.calibration_dir.resolve(), a.construction.resolve(), a.output_dir.resolve())
