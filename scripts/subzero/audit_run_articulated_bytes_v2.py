"""Independent read-only V2 packet mutation/receipt coverage review.

Source claims remain attributed to the actual Blender author receipt. The
independent calculations here decode emitted bytes, reconstruct continuous FK,
check exact changed-channel scope, and verify recorded domain/bound coverage.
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
sys.path.insert(0, str(ROOT))
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.subzero.native_specials import local
from scripts.subzero.preview_run_articulated_study_v2 import verify

PACKAGE = ROOT / 'extra_characters/SubZero'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def number(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError('Finite number required')
    return float(value)


def vector(value):
    if not isinstance(value, list) or len(value) != 3:
        raise ValueError('Three actual vector components required')
    return np.asarray([number(v) for v in value])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    study, output = args.study_dir.resolve(), args.output.resolve()
    if output.exists() or not output.is_relative_to((ROOT / 'artifacts/subzero').resolve()):
        raise ValueError('Use a fresh ignored audit output')
    author = verify(study)
    prefix = json.loads((study / 'prefix.json').read_text())
    profile = json.loads((PACKAGE / 'profile.json').read_text())
    manifest = json.loads((PACKAGE / 'export-manifest.json').read_text())
    previous = decode_tracks((PACKAGE / 'animations/RUN.bin').read_bytes(), 26)
    candidate = decode_tracks((study / 'animations/RUN_ARTICULATED_V2.bin').read_bytes(), 26)
    allowed_joints = {2, 4, 5, 8, 10, 11}
    changes = []
    for index in range(26):
        channels = {}
        for channel in range(9):
            differences = []
            for step in range(81):
                tick = step / 4
                delta = number(candidate[index].sample(tick)[channel]) - number(previous[index].sample(tick)[channel])
                if delta:
                    differences.append((tick, delta))
            if differences:
                if index not in allowed_joints or channel >= 3:
                    raise ValueError('Unexpected joint/channel changed: ' + str((index, channel)))
                channels[str(channel)] = dict(quarter_rows=len(differences),
                    max_abs_packed_angle_grid_units=max(abs(v) for t, v in differences))
        if channels:
            changes.append(dict(index=index, name=profile['joints'][index]['name'], channels=channels))
    for index in range(26):
        for tick in (0, 20):
            if list(previous[index].sample(tick)) != list(candidate[index].sample(tick)):
                raise ValueError('An exact loop endpoint word changed')
    rows = prefix['rows']
    if [number(r['tick']) for r in rows] != [step / 4 for step in range(81)]:
        raise ValueError('Incomplete, duplicate or reordered quarter domain')
    integers = []
    for row in rows:
        if number(row['protected_source_matrix_error']) != 0 or number(row['protected_packed_error']) != 0:
            raise ValueError('Protected source/packed lowerbody changed')
        if number(row['body_floor_delta_native']) < -2 or min(number(v) for v in row['boot_sole_delta_native'].values()) < -2:
            raise ValueError('Original quarter floor/sole bound failed')
        if number(row['tick']).is_integer():
            integers.append(row)
            if max(number(row[k]) for k in ('source_packed_vertex_native', 'support_sole_native',
                    'actual_evaluated_source_packed_vertex_default')) > 2:
                raise ValueError('Original integer2-unit bound failed')
            if number(row['actual_evaluated_source_rigid_error_native']) > .002:
                raise ValueError('Actual source rigid ownership bound failed')
    old_hurt = manifest['motion_geometry']['hurtbox_coverage']
    hurt_order = [r['engine_joint'] for r in old_hurt[:11]]
    if len(set(hurt_order)) != 11:
        raise ValueError('Revisit authenticated original eleven-region domain')
    expected_hurt = [(tick, joint) for tick in range(21) for joint in hurt_order]
    actual_hurt = [(number(r['tick']), r['engine_joint']) for r in prefix['hurt_rows']]
    if actual_hurt != expected_hurt:
        raise ValueError('Incomplete or duplicated integer hurt domain')
    for row in prefix['hurt_rows']:
        inherited = number(row['inherited_maximum_outside_native'])
        bound = number(row['derived_source_packed_local_operator_bound_native'])
        if (number(row['new_source_outside_native']) > inherited + 1e-6
                or number(row['new_packed_outside_native']) > inherited + bound + 1e-6
                or number(row['actual_source_packed_local_point_delta_native']) > bound + 1e-6):
            raise ValueError('Original inherited exposure/operator predicate failed')
    ik = author['arm_IK_rows']
    if [(r['tick'], r['side']) for r in ik] != [(t, s) for t in range(1, 20) for s in ('L', 'R')]:
        raise ValueError('Incomplete or duplicated actual integer arm goals')
    for row in ik:
        a, b = number(row['a']), number(row['b'])
        s, e, w = vector(row['shoulder']), vector(row['actual_feasible_elbow']), vector(row['hand_goal'])
        distance = float(np.linalg.norm(w-s))
        if not abs(a-b) + 1e-6 < distance < a+b-1e-7:
            raise ValueError('Unreachable declared hand goal')
        if max(abs(float(np.linalg.norm(e-s))-a), abs(float(np.linalg.norm(w-e))-b)) > 5e-5:
            raise ValueError('Declared fixed links changed')
        if (row['target_changed_without_clamp'] is not True or number(row['plane_ratio']) <= 1e-4
                or number(row['reach_margin']) <= 0
                or max(number(row['actual_elbow_error']), number(row['actual_hand_error'])) > 5e-5):
            raise ValueError('Actual integer source IK witness failed')
    goal_ranges = {side: max(number(r['native_fore_aft_goal']) for r in ik if r['side'] == side)
                   - min(number(r['native_fore_aft_goal']) for r in ik if r['side'] == side) for side in ('L', 'R')}
    if any(abs(v-60) > 1e-5 for v in goal_ranges.values()):
        raise ValueError('Declared producer goal changed; this is not a visual approval metric')
    size = struct.unpack_from('>f', (PACKAGE / 'main.bin').read_bytes(), profile['engine']['attribute_offset'])[0]
    def worlds(tracks, step):
        result = []
        for joint in profile['joints']:
            matrix = np.asarray(local(unpack_pose(tracks[joint['index']].sample(step/4))), float)
            result.append(matrix if joint['parent'] is None else result[joint['parent']] @ matrix)
        return result
    velocity = author['wrist_endpoint_velocity_diagnostic']
    expected_velocity = [(side, dt, subject, relative) for side in ('L', 'R') for dt in (.25, 1.)
        for subject in ('original_source', 'candidate_source', 'original_packed_FK', 'candidate_packed_FK')
        for relative in (False, True)]
    if [(r['side'], r['interval_ticks'], r['subject'], r['shoulder_relative']) for r in velocity] != expected_velocity:
        raise ValueError('Incomplete or duplicated velocity diagnostic domain')
    for row in velocity:
        first, last, delta = (vector(row[k]) for k in ('first_native_units_per_tick',
            'last_native_units_per_tick', 'seam_velocity_delta_native'))
        if float(np.abs(first-last-delta).max()) > 1e-8 or row['diagnostic_only_no_C1_bound'] is not True:
            raise ValueError('Velocity diagnostic arithmetic/scope changed')
        if row['subject'].endswith('packed_FK'):
            track = previous if row['subject'] == 'original_packed_FK' else candidate
            shoulder, hand = (4, 6) if row['side'] == 'L' else (10, 12)
            step = round(row['interval_ticks'] * 4)
            def point(t):
                matrices = worlds(track, t)
                return matrices[hand][:3, 3] - matrices[shoulder][:3, 3] if row['shoulder_relative'] else matrices[hand][:3, 3]
            fresh_first = (point(step)-point(0))*size/row['interval_ticks']
            fresh_last = (point(80)-point(80-step))*size/row['interval_ticks']
            if max(float(np.abs(fresh_first-first).max()), float(np.abs(fresh_last-last).max())) > 1e-8:
                raise ValueError('Independent packed FK velocity differs')
    verify(study)
    result = dict(schema='subzero-run-articulated-independent-byte-review-v2', passed=True,
        source_candidate_sha256=author['candidate_sha256'], authoring_sha256=sha(study/'authoring.json'),
        prefix_sha256=sha(study/'prefix.json'), original_RUN_sha256=sha(PACKAGE/'animations/RUN.bin'),
        candidate_RUN_sha256=sha(study/'animations/RUN_ARTICULATED_V2.bin'), helper_sha256=sha(Path(__file__)),
        quarter_rows=81, integer_rows=21, hurt_rows=231, integer_IK_rows=38, velocity_rows=32,
        changed_joints=changes, only_declared_rotation_channels_changed=True,
        all26_endpoint_words_exact=True, protected81_source_matrix_error=0, protected81_packed_error=0,
        producer_goal_ranges_model_native=goal_ranges, goal_range_is_not_visual_approval=True,
        ordered_hurt_identity_sha256=hashlib.sha256(encode(actual_hurt)).hexdigest(),
        ordered_IK_identity_sha256=hashlib.sha256(encode([(r['tick'],r['side']) for r in ik])).hexdigest(),
        maximum_actual_source_hand_goal_error=max(r['actual_hand_error'] for r in ik),
        minimum_reach_margin=min(r['reach_margin'] for r in ik), minimum_plane_ratio=min(r['plane_ratio'] for r in ik),
        actual_source_witnesses_attributed_to_Bpy_author=True, native_parser_actor_RSP_GPU_visual_install_accepted=False)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf-8', newline='\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
