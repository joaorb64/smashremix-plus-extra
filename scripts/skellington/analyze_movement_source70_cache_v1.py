"""Bounded host analysis of the actual complete797 refusal archive.

No Blender/native replay, candidate, pose change or threshold relaxation.
Native angle steps are decoded values; local rotation comparison uses matrices
to avoid inventing a source Euler chart or declaring gimbal-equivalent words bad.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.skellington_humanoid.animation import decode_tracks, unpack_pose

FOLDER = ROOT/'artifacts/skellington/movement-full-geometry-witness-20261209-v1'
REPORT_SHA = 'e43c5c9f49c18faf36bd31160b249a87f260f0ce10ade7db184992786c09ae03'
ARCHIVE_SHA = 'cde8367aa10b319328f1207908b0ddceecd8fec4236f3e452209ce14af641680'
SLOTS = ('USP_GROUND', 'JUMP', 'JUMP_BACK', 'JUMP_AERIAL', 'JUMP_AERIAL_BACK')
DURATIONS = (38, 35, 40, 50, 35)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def need(value, message):
    if not value:
        raise ValueError(message)


def rotation(matrix):
    basis = matrix[:3, :3]
    return basis/np.linalg.norm(basis, axis=0)


def angle(a, b):
    return float(math.acos(float(np.clip((np.trace(rotation(a).T@rotation(b))-1)/2, -1, 1))))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    need(sha(FOLDER/'witness.json') == REPORT_SHA and sha(FOLDER/'observed797.npz') == ARCHIVE_SHA,
         'Exact actual full797 negative and archive required')
    report = json.loads((FOLDER/'witness.json').read_bytes())
    need(report['diagnostic_completed'] is True and report['pass_all'] is False
         and report['source_saved'] is False and len(report['full797_rows']) == 797,
         'Complete negative domain, not an accepted candidate required')
    with np.load(FOLDER/'observed797.npz', allow_pickle=False) as z:
        cache = {k: z[k].copy() for k in z.files}
    need(cache['source_worlds'].shape == cache['native_worlds'].shape == (797, 26, 4, 4)
         and cache['source_points'].shape == cache['native_vertices'].shape == (3502*3, 3)
         and cache['corner_owners'].shape == (3502*3,), 'Exact cached matrices/ordinary3502 geometry required')
    parent = ROOT/'artifacts/skellington/movement-recovery-private-20261209-v1/package'
    profile_path = parent/'profile.json'
    profile = json.loads(profile_path.read_bytes())
    stage_path = parent.parent/'movement-recovery-stage.json'
    need(sha(stage_path) == '4be2469954bf90df5e7c530bb225cb38b599e19a78a1718a873a0a34eaa51ded',
         'Exact actual private105 stage required')
    stage = json.loads(stage_path.read_bytes())
    need(sha(profile_path) == stage['private105_RAW']['profile.json'], 'Actual matching rig profile required')
    generated = ROOT/'artifacts/skellington/movement-source70-20261209-v3/generated'
    frozen_path = ROOT/'artifacts/skellington/movement-full-geometry-preparation-20261209-v1/readiness.json'
    need(sha(frozen_path) == '8cc2e58f8b105b27d5e80afe5858f1955deb60d2bf2ca9b5b677fc157771b88a',
         'Exact full refusal-map readset required')
    frozen = json.loads(frozen_path.read_bytes())['consumed_RAW']
    consumed = {str(profile_path.relative_to(ROOT)).replace('\\', '/'): sha(profile_path),
        str((FOLDER/'witness.json').relative_to(ROOT)).replace('\\', '/'): REPORT_SHA,
        str((FOLDER/'observed797.npz').relative_to(ROOT)).replace('\\', '/'): ARCHIVE_SHA,
        stage_path.relative_to(ROOT).as_posix(): sha(stage_path),
        frozen_path.relative_to(ROOT).as_posix(): sha(frozen_path)}
    need(np.array_equal(cache['identities'], np.asarray([[i, q/4] for i, d in enumerate(DURATIONS)
        for q in range(4*d+1)])), 'Exact797 archive identity correspondence required')
    summaries = {}
    index = 0
    for slot, duration in zip(SLOTS, DURATIONS):
        count = 4*duration+1
        rows = report['full797_rows'][index:index+count]
        need([(r['slot'], r['tick']) for r in rows] == [(slot, q/4) for q in range(count)],
             'Actual ordered archive row domain differs')
        path = generated/'animations'/(slot+'.bin')
        name = path.relative_to(ROOT).as_posix()
        need(sha(path) == frozen[name], 'Exact V3 emitted packet required')
        consumed[name] = sha(path)
        tracks = decode_tracks(path.read_bytes(), 26)
        joints = []
        for joint in profile['joints']:
            i, p = joint['index'], joint['parent']
            local_errors = []
            for offset, row in enumerate(rows):
                source, native = cache['source_worlds'][index+offset], cache['native_worlds'][index+offset]
                a = source[i] if p is None else np.linalg.inv(source[p])@source[i]
                b = native[i] if p is None else np.linalg.inv(native[p])@native[i]
                local_errors.append((angle(a, b), row['tick']))
            samples = [unpack_pose(tracks[i].sample(t)) for t in range(duration+1)]
            steps = [(max(abs(a[k]-b[k]) for k in range(3)), t)
                     for t, (a, b) in enumerate(zip(samples, samples[1:]))]
            physical_steps = []
            for tick in range(duration):
                a = cache['native_worlds'][index+4*tick]
                b = cache['native_worlds'][index+4*(tick+1)]
                la = a[i] if p is None else np.linalg.inv(a[p])@a[i]
                lb = b[i] if p is None else np.linalg.inv(b[p])@b[i]
                physical_steps.append((angle(la, lb), tick))
            max_error = max(local_errors)
            max_step = max(steps)
            max_physical = max(physical_steps)
            joints.append(dict(joint=i, name=joint['name'],
                maximum_source_vs_native_local_rotation_radians=max_error[0], local_rotation_peak_tick=max_error[1],
                maximum_native_Euler_component_step_radians=max_step[0], component_step_start_tick=max_step[1],
                maximum_native_local_orientation_step_radians=max_physical[0], orientation_step_start_tick=max_physical[1],
                component_step_over_pi=bool(max_step[0] > math.pi+1e-5)))
        summaries[slot] = dict(joints_by_local_rotation_error=sorted(joints,
            key=lambda row: row['maximum_source_vs_native_local_rotation_radians'], reverse=True),
            native_steps_by_component=sorted(joints, key=lambda row: row['maximum_native_Euler_component_step_radians'], reverse=True),
            all_integer_geometry_within2=all(r['geometry_pass'] for r in rows if r['tick'].is_integer()),
            all_integer_support_within2=all(r['support_pass'] for r in rows if r['tick'].is_integer()))
        index += count
    need(index == 797 and all(sha(ROOT/n) == h for n, h in consumed.items()), 'Read-only analysis changed an input')
    out = args.output.absolute()
    need(out == ROOT/'artifacts/skellington/movement-full-cache-analysis-20261209-v1.json'
         and not out.exists(), 'Fresh fixed cache analysis required')
    result = dict(schema='skellington-frozenV3-complete797-local-rotation-and-chart-analysis-v1',
        diagnostic_completed=True, candidate_or_visual_or_native_accepted=False,
        input_RAW=consumed, helper_sha256=sha(__file__), by_slot=summaries,
        limits=['Matrix source/native discrepancy does not by itself identify a better acting pose',
            'Large Euler component change may be chart-equivalent; actual orientation step retained separately',
            'These are unsaved frozenV3 observed source poses/failed native clips; no new candidate or source save'])
    out.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', newline='\n')
    print(json.dumps(dict(report=str(out), sha256=sha(out), top={s: v['joints_by_local_rotation_error'][:3]
        for s, v in summaries.items()})))


if __name__ == '__main__':
    main()
