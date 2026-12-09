"""Cached causal attribution of the exact failed source41 LIN resources.

No Blender, fitting, export, source write, or native execution. Algebraic
rotation/T-S substitutions are diagnostics, never replacement acting/packets.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys

import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.zangief import drive41_lin_diagnostic_context_v1 as C
from scripts.zangief import render_ground_drive38_packed_prefix_v2 as P
from scripts.blitz_humanoid.animation import BITS, CHANNELS, unpack_pose

ARCHIVE = ROOT / 'artifacts/zangief/drive38-shin-clearance-preparation-v1/study-v1/source-and-baseline-clouds.npz'
ARCHIVE_SHA = '2f61a2981c901ed0fc7a36dda103c67b05da544a29dffb1edb892d3d5bb53c5a'
CASES = [('GROUND_RUN', 11.25), ('GROUND_DASH', 3.5), ('GROUND_BRAKE', 26.75)]
LEG = {'thigh.L', 'shin.L', 'foot.L', 'thigh.R', 'shin.R', 'foot.R'}


def rotation_error(a, b):
    u, _, v = np.linalg.svd(a)
    ra = u @ v
    u, _, v = np.linalg.svd(b)
    rb = u @ v
    return math.acos(float(np.clip((np.trace(ra.T @ rb) - 1) / 2, -1, 1)))


def rotation(a):
    u, _, v = np.linalg.svd(a)
    result = u @ v
    C.need(np.linalg.det(result) > 0, 'Proper local rotation required, no reflected chart fallback')
    return result


def localize(worlds, profile):
    return [w.copy() if j['parent'] is None else np.linalg.inv(worlds[j['parent']]) @ w
            for j, w in zip(profile['joints'], worlds)]


def forward(locals_, profile):
    worlds = []
    for j, matrix in zip(profile['joints'], locals_):
        worlds.append(matrix if j['parent'] is None else worlds[j['parent']] @ matrix)
    return worlds


def commands(data, index):
    pointers = [struct.unpack_from('>I', data, i * 4)[0] & 65535 for i in range(26)]
    start = pointers[index] * 4
    ends = sorted(v * 4 for v in pointers if v * 4 > start)
    end = ends[0] if ends else len(data)
    raw = data[start:end]
    cursor = elapsed = 0
    rows = []
    while cursor < len(raw):
        at = cursor
        word = struct.unpack_from('>H', raw, cursor)[0]
        cursor += 2
        opcode, flags, toggle = word >> 11, (word >> 1) & 1023, word & 1
        C.need(opcode in (0, 1, 2, 9, 10, 13), 'Unexpected opcode in the measured LIN subject')
        row = dict(packet_offset=start + at, track_offset=at, instruction_hex=format(word, '04X'),
                   opcode=opcode, flags=flags, start_tick=elapsed)
        if opcode in (0, 13):
            if opcode == 13:
                displacement = struct.unpack_from('>h', raw, cursor)[0]
                C.need(cursor + displacement == 0, 'Actual LOOP displacement must target initial STEP')
                row['loop_displacement_bytes'] = displacement
                cursor += 2
            row['end_tick'] = elapsed
            rows.append(row)
            C.need(not any(raw[cursor:]), 'Nonzero tail after measured terminal')
            break
        duration = struct.unpack_from('>H', raw, cursor)[0] if toggle else 0
        cursor += 2 if toggle else 0
        active = [i for i, bit in enumerate(BITS) if flags & (1 << bit)]
        values = list(struct.unpack_from('>' + 'h' * len(active), raw, cursor))
        cursor += 2 * len(active)
        row.update(duration=duration, channels=[CHANNELS[i] for i in active], target_codes=values)
        if opcode in (1, 2):
            elapsed += duration
        row['end_tick'] = elapsed
        rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    C.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Root existing sole lease required for cached array read')
    ready = C.read(args.readiness)
    for path, digest in ready['consumed_RAW'].items():
        C.need(C.sha(ROOT / path) == digest, 'Consumed attribution input changed: ' + path)
    study = ROOT / 'artifacts/zangief/drive41-whole-boot-contact-author-preparation-20261209-v1/candidate'
    audit_path = ROOT / 'artifacts/zangief/drive41-whole-boot-decoded319-preparation-20261209-v1/audit-v1/source-native-ground-audit.json'
    author, audit = C.require_diagnostic(study, 'e4ec6f6619bfe73e6cd1927afa399e3cb9152baf4f49ed17720caca79e86e23f', audit_path)
    out = args.output.absolute()
    C.need(out == ROOT / 'artifacts/zangief/drive41-failed-LIN-attribution-20261209-v1' and not os.path.lexists(out), 'Fresh fixed cached attribution output required')
    for path in (*reversed(out.parents), out):
        if os.path.lexists(path):
            stat = path.lstat()
            C.need(not path.is_symlink() and not getattr(stat, 'st_file_attributes', 0) & 0x400, 'Reparse attribution output rejected')
    profile = C.read(C.PACKAGE / 'profile.json')
    C.need(C.sha(ARCHIVE) == ARCHIVE_SHA, 'Exact original source/model local coordinates required')
    identity = C.read(study / 'point-identity.json')
    with np.load(ARCHIVE, allow_pickle=False) as archive:
        q64, qcanon, owners = (np.array(archive[k], copy=True) for k in ('source_local_float64', 'canonical_int16', 'owner_ids'))
    with np.load(study / 'contact-clouds.npz', allow_pickle=False) as archive:
        C.need(np.array_equal(qcanon, archive['canonical_int16']) and np.array_equal(owners, archive['owner_ids']), 'All unchanged original source/model point identities required')
    C.need(q64.shape == qcanon.shape == (12279, 3) and len(identity) == 12279, 'Complete4093-face source corners required')
    groups = {int(o): np.where(owners == o)[0] for o in set(owners.tolist())}
    size = audit['default_size_applied_once']
    def cloud(worlds, points):
        result = np.empty_like(q64)
        for owner, ids in groups.items():
            result[ids] = points[ids] @ worlds[owner][:3, :3].T + worlds[owner][:3, 3]
        return result * size
    native_tracks, packets, script_rows = {}, {}, {}
    for slot in C.MOTIONS:
        data = (study / 'animations' / (slot + '.bin')).read_bytes()
        packets[slot], native_tracks[slot] = data, P.decode_tracks(data, 26)
        script_rows[slot] = {i: commands(data, i) for i in range(26)}
    source_rows = {(r['slot'], r['tick']): r for r in author['rows']}
    source_readback_bound = max(r['solved_to_actual_rigid_world'] for r in author['reopened_source319']['rows'])
    all_rows, cached = [], {}
    for row in audit['quarters']:
        key = row['slot'], row['tick']
        source = np.asarray(source_rows[key]['candidate']['candidate_world_matrices'], float)
        native = np.asarray(P.worlds(profile, native_tracks[key[0]], key[1]), float)
        desired_cloud, native_cloud = cloud(source, q64), cloud(native, qcanon)
        errors = np.linalg.norm(desired_cloud - native_cloud, axis=1)
        reproduced = float(errors.max())
        delta = abs(reproduced - row['TOTAL'])
        C.need(delta <= source_readback_bound + 1e-7, 'Constructor approximation must reproduce actual audit within the measured saved-source correspondence')
        desired_local, native_local = localize(source, profile), localize(native, profile)
        joints = []
        for j, a, b in zip(profile['joints'], desired_local, native_local):
            joints.append(dict(index=j['index'], engine_joint=j['engine_id'], name=j['name'],
                               rotation_error_radians=rotation_error(a[:3, :3], b[:3, :3]),
                               translation_maximum=float(np.abs(a[:3, 3] - b[:3, 3]).max())))
        all_rows.append(dict(slot=key[0], tick=key[1], actual_audit_TOTAL=row['TOTAL'],
                             reconstructed_constructor_TOTAL=reproduced, approximation_delta=delta,
                             local_joint_errors=joints))
        if key in CASES:
            cached[key] = (source, native, desired_local, native_local, desired_cloud, native_cloud, errors)
    C.need(len(all_rows) == 319 and set(cached) == set(CASES), 'All319 actual quarters and three exact diagnostic times required')
    cases = []
    for key in CASES:
        source, native, desired_local, native_local, desired_cloud, native_cloud, errors = cached[key]
        worst = int(np.argmax(errors))
        def control(indices, part):
            local = [m.copy() for m in native_local]
            for i in indices:
                if part == 'rotation':
                    scale = np.linalg.norm(local[i][:3, :3], axis=0)
                    local[i][:3, :3] = rotation(desired_local[i][:3, :3]) @ np.diag(scale)
                else:
                    local[i][:3, 3] = desired_local[i][:3, 3]
            values = cloud(forward(local, profile), qcanon)
            distance = np.linalg.norm(desired_cloud - values, axis=1)
            return dict(full_cloud_maximum=float(distance.max()), original_worst_point_error=float(distance[worst]))
        local_errors = next(r['local_joint_errors'] for r in all_rows if (r['slot'], r['tick']) == key)
        single = []
        for joint in profile['joints']:
            i = joint['index']
            effective = key[1] % native_tracks[key[0]][i].duration if native_tracks[key[0]][i].loop else key[1]
            active = [r for r in script_rows[key[0]][i] if r['opcode'] in (1, 2) and r['start_tick'] <= effective < r['end_tick']]
            single.append(dict(index=i, name=joint['name'], local_error=local_errors[i],
                               actual_native_scalar_values=list(unpack_pose(native_tracks[key[0]][i].sample(key[1]))),
                               active_commands=active, source_rotation_only_control=control([i], 'rotation'),
                               source_translation_only_control=control([i], 'translation')))
        leg_indices = [j['index'] for j in profile['joints'] if j['name'] in LEG]
        cases.append(dict(slot=key[0], tick=key[1], original_maximum=float(errors.max()),
                          worst_source_point=dict(**identity[worst], index=worst, canonical_int16=qcanon[worst].astype(int).tolist(),
                                                  constructor_source=desired_cloud[worst].tolist(), actual_LIN=native_cloud[worst].tolist()),
                          single_joint_controls=single, six_leg_rotations_only_control=control(leg_indices, 'rotation'),
                          other20_rotations_only_control=control([i for i in range(26) if i not in leg_indices], 'rotation'),
                          all26_rotations_only_control=control(range(26), 'rotation'),
                          all26_translations_only_control=control(range(26), 'translation')))
    C.need(all(C.sha(ROOT / p) == h for p, h in ready['consumed_RAW'].items()), 'Read-only attribution changed an input')
    out.mkdir()
    result = dict(schema='zangief-source41-failed-LIN-cached-attribution-v1', passed=True,
                  actual_author_sha256='e4ec6f6619bfe73e6cd1927afa399e3cb9152baf4f49ed17720caca79e86e23f',
                  actual_failed_audit_sha256=C.AUDIT_SHA, helper_sha256=C.sha(__file__), consumed_RAW=ready['consumed_RAW'],
                  constructor_to_saved_source_measured_bound_world=source_readback_bound,
                  all319_reproduction_delta_maximum=max(r['approximation_delta'] for r in all_rows),
                  quarters=all_rows, cases=cases, exact_packet_command_rows=script_rows,
                  algebraic_controls_are_not_source_or_packet_candidates=True,
                  new_source_pose_export_fit_native_CPU_GPU_or_adoption_accepted=False)
    path = out / 'attribution.json'
    path.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(dict(passed=True, report=str(path), sha256=C.sha(path), quarters=319, cases=3)))


if __name__ == '__main__':
    main()
