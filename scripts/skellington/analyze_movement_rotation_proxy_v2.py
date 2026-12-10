"""Cached V4 measured six forearm/wrist rotation counterfactual and operand bounds.

No packet, Action, source scene, native execution or accepted codec is created.
The optional Hermite math is one analytic estimate of native CUB operands, not
an engine result. Existing finite RATE/CUB/END grammar is cited as provenance.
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

STUDY = ROOT/'artifacts/skellington/movement-source70-20261209-v4'
REPORT_SHA = '5aeb22dc8eb4b24399be1b80813359c071f90f6d789b50f22e793134a5ea0a2a'
ARCHIVE_SHA = '29e4e83043e7c2cfe74cb566ea9f61f8144e5ebfe4def56289c4b17cff5e8627'
SLOTS = ('USP_GROUND', 'JUMP', 'JUMP_BACK', 'JUMP_AERIAL', 'JUMP_AERIAL_BACK')
DURATIONS = (38, 35, 40, 50, 35)
ROTATIONS = {'USP_GROUND': (12,), 'JUMP': (5, 11), 'JUMP_BACK': (5, 11),
         'JUMP_AERIAL': (), 'JUMP_AERIAL_BACK': (6,)}


def need(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def xyz(values):
    x, y, z = values
    sx, sy, sz, cx, cy, cz = math.sin(x), math.sin(y), math.sin(z), math.cos(x), math.cos(y), math.cos(z)
    return np.asarray([[cy*cz, sx*sy*cz-cx*sz, cx*sy*cz+sx*sz],
        [cy*sz, sx*sy*sz+cx*cz, cx*sy*sz-sx*cz], [-sy, sx*cy, cx*cy]])


def proper_rotation(matrix):
    u, _, vt = np.linalg.svd(matrix[:3, :3])
    result = u@vt
    need(np.linalg.det(result) > .999999, 'No reflected source/native local rotation allowed')
    return result


def source_angles(matrix, reference):
    r = proper_rotation(matrix)
    cy = float(math.hypot(r[0, 0], r[1, 0]))
    # Fail closed on a genuine singular chart; never invent its missing axis.
    need(cy > 1e-8, 'Exact source nativeXYZ chart singularity needs separate authority')
    a = np.asarray([math.atan2(r[2, 1], r[2, 2]), math.atan2(-r[2, 0], cy), math.atan2(r[1, 0], r[0, 0])])
    choices = [a, np.asarray([a[0]+math.pi, math.pi-a[1], a[2]+math.pi])]
    choices = [x+2*math.pi*np.rint((reference-x)/(2*math.pi)) for x in choices]
    result = min(choices, key=lambda x: float(np.linalg.norm(x-reference)))
    need(np.max(np.abs(xyz(result)-r)) < 1e-9, 'Compatible XYZ branch does not reconstruct source rotation')
    return result, cy


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    need(sha(STUDY/'authoring.json') == REPORT_SHA and sha(STUDY/'observed797.npz') == ARCHIVE_SHA,
         'Exact V4 complete797 negative/cache required')
    report = json.loads((STUDY/'authoring.json').read_bytes())
    need(report['pass_all'] is False and report['source_saved'] is False
         and len(report['geometry_rows']) == 797 and len(report['joins']) == 10
         and report['per_slot']['JUMP_AERIAL']['geometry_failures'] == 0
         and report['per_slot']['USP_GROUND']['support_failures'] == 0,
         'Actual improved but unaccepted V4 subject required')
    with np.load(STUDY/'observed797.npz', allow_pickle=False) as z:
        a = {k: z[k].copy() for k in z.files}
    need(a['source_worlds'].shape == a['native_worlds'].shape == (797, 26, 4, 4)
        and a['source_points'].shape == a['native_vertices'].shape == (10506, 3), 'Exact797/3502 geometry required')
    parent = ROOT/'artifacts/skellington/movement-recovery-private-20261209-v1/package'
    profile_path = parent/'profile.json'
    need(sha(profile_path) == '1ab900b6d35774f0093397f865258220f903fddede22909da2ad7e89d2a690af', 'Matching fixed rig required')
    profile = json.loads(profile_path.read_bytes())
    size = float(np.linalg.norm(np.asarray(profile['authoring_to_runtime'], float)[:, 0]))
    # The actual default Size comes from the generated native attribute field.
    import struct
    main_path = STUDY/'generated/main.bin'
    size = struct.unpack_from('>f', main_path.read_bytes(), profile['engine']['attribute_offset'])[0]
    points, rounded, owners = a['source_points'], a['native_vertices'], a['corner_owners']
    groups = {int(i): np.where(owners == i)[0] for i in set(owners.tolist())}
    input_files = [STUDY/'authoring.json', STUDY/'observed797.npz', profile_path, main_path,
        ROOT/'scripts/skellington_humanoid/animation.py',
        ROOT/'scripts/subzero/rotation_cubic_v1.py', ROOT/'scripts/subzero/finite_rotation_cubic_v1.py']
    consumed = {p.relative_to(ROOT).as_posix(): sha(p) for p in input_files}
    parents = [j['parent'] for j in profile['joints']]
    def locals_(world):
        return [world[i].copy() if p is None else np.linalg.inv(world[p])@world[i] for i, p in enumerate(parents)]
    def world_(local):
        result = []
        for i, p in enumerate(parents):
            result.append(local[i] if p is None else result[p]@local[i])
        return np.asarray(result)
    def cloud(world, q):
        result = np.empty_like(points)
        for i, ids in groups.items():
            result[ids] = q[ids]@world[i, :3, :3].T+world[i, :3, 3]
        return result*size
    result = dict(schema='skellington-V4-six-measured-forearm-wrist-rotation-cached-counterfactual-v2',
        diagnostic_completed=False, packet_source_codec_native_or_visual_accepted=False,
        source_saved=False, input_RAW=consumed, selected_joint_scripts=ROTATIONS,
        joint_rows=[], rows=[], by_slot={}, all_native_T_S_and_other_joint_locals_retained=True,
        signed16_value_and_rate_factor=512,
        math_only_native_grammar='Existing SET9(op10), RATE3(op6), CUB3(duration1,op4), finite END(op0); no script written',
        limits=['Closest proper source rotation uses Float64 polar decomposition; no RSP/native bit-exact claim',
            'Ideal source-local rotation substitution is a counterfactual, not an implemented codec',
            'One fixed-endpoint two-rate least-squares Hermite solve estimates bounds only; no rate search/saturation',
            'Actual native parser/fractional PlayAnim and source/decoded movies remain mandatory'])
    cursor = 0
    cached_locals, desired = {}, {}
    for si, (slot, duration) in enumerate(zip(SLOTS, DURATIONS)):
        path = STUDY/'generated/animations'/(slot+'.bin')
        consumed[path.relative_to(ROOT).as_posix()] = sha(path)
        tracks = decode_tracks(path.read_bytes(), 26)
        count = 4*duration+1
        for q in range(count):
            need(tuple(a['identities'][cursor+q]) == (si, q/4), 'Exact archive identity required')
            cached_locals[cursor+q] = (locals_(a['source_worlds'][cursor+q]), locals_(a['native_worlds'][cursor+q]))
        for joint in ROTATIONS[slot]:
            desired_values, cosines = [], []
            for q in range(count):
                local = cached_locals[cursor+q][0][joint]
                reference = np.asarray(unpack_pose(tracks[joint].sample(q/4))[:3])
                angles, cy = source_angles(local, reference)
                desired_values.append(angles)
                cosines.append(cy)
            desired_values = np.asarray(desired_values)
            endpoints = np.asarray([tracks[joint].sample(t)[:3] for t in range(duration+1)])
            nonrot = [tracks[joint].sample(t)[3:] for t in range(duration+1)]
            need(all(tuple(v) == tuple(nonrot[0]) for v in nonrot), 'Rotation-only CUB needs unchanged static T/S')
            fitted = np.empty_like(desired_values)
            all_rates = []
            for tick in range(duration):
                t = np.asarray([.25, .5, .75])
                design = np.column_stack((t**3-2*t*t+t, t**3-t*t))
                fixed = (2*t**3-3*t*t+1)[:, None]*(endpoints[tick]/512)+(-2*t**3+3*t*t)[:, None]*(endpoints[tick+1]/512)
                rates = np.linalg.lstsq(design, desired_values[4*tick+1:4*tick+4]-fixed, rcond=None)[0]
                rate_codes = np.rint(rates*512)
                all_rates.append(rate_codes)
                for k, x in enumerate((0., .25, .5, .75, 1.)):
                    fitted[4*tick+k] = (2*x**3-3*x*x+1)*(endpoints[tick]/512)+(-2*x**3+3*x*x)*(endpoints[tick+1]/512) + (x**3-2*x*x+x)*(rate_codes[0]/512)+(x**3-x*x)*(rate_codes[1]/512)
            rates = np.asarray(all_rates)
            desired[slot, joint] = fitted
            result['joint_rows'].append(dict(slot=slot, joint=joint, name=profile['joints'][joint]['name'],
                endpoint_value_code_min= endpoints.min(axis=0).tolist(), endpoint_value_code_max=endpoints.max(axis=0).tolist(),
                required_rate_code_min=rates.min(axis=(0, 1)).tolist(), required_rate_code_max=rates.max(axis=(0, 1)).tolist(),
                signed16_value_and_rate_bounds=bool((endpoints >= -32768).all() and (endpoints <= 32767).all() and (rates >= -32768).all() and (rates <= 32767).all()),
                smallest_source_cos_Y=min(cosines), closest_gimbal_tick=cosines.index(min(cosines))/4,
                source_compatible_chart_maximum_quarter_component_step=float(np.abs(np.diff(desired_values, axis=0)).max()),
                maximum_math_fit_component_error_radians=float(np.abs(fitted-desired_values).max()),
                static_all6_nonrotation_fields_exact=True))
        for q in range(count):
            index, tick = cursor+q, q/4
            source_local, native_local = cached_locals[index]
            recomposed = world_(native_local)
            need(np.allclose(recomposed, a['native_worlds'][index], atol=1e-9, rtol=1e-12), 'Cache local/world reconstruction differs')
            src = cloud(a['source_worlds'][index], points)
            original = cloud(recomposed, rounded)
            original_error = float(np.linalg.norm(src-original, axis=1).max())
            need(abs(original_error-report['geometry_rows'][index]['source_native_world_maximum']) <= 1e-6, 'Actual V4 geometry not reproduced')
            proxies = {}
            for kind in ('ideal_source_rotation_only', 'rounded_Hermite_math_only'):
                local = [v.copy() for v in native_local]
                for joint in ROTATIONS[slot]:
                    scale = np.linalg.norm(native_local[joint][:3, :3], axis=0)
                    r = proper_rotation(source_local[joint]) if kind == 'ideal_source_rotation_only' else xyz(desired[slot, joint][q])
                    local[joint][:3, :3] = r@np.diag(scale)
                proxy = cloud(world_(local), rounded)
                errors = np.linalg.norm(src-proxy, axis=1)
                corner = int(errors.argmax())
                proxies[kind] = dict(maximum_geometry=float(errors.max()), pass_original2=bool(errors.max() <= 2),
                    worst_corner=corner, worst_owner=int(owners[corner]), worst_owner_name=profile['joints'][int(owners[corner])]['name'])
                if slot == 'USP_GROUND':
                    boot = np.isin(owners, [17, 18, 19, 22, 23, 24])
                    proxies[kind]['maximum_boot_change_world'] = float(np.linalg.norm(proxy[boot]-original[boot], axis=1).max())
                    need(proxies[kind]['maximum_boot_change_world'] <= 1e-6, 'Arm proxy may not change earned native support')
                if slot == 'JUMP_AERIAL':
                    need(np.array_equal(proxy, original), 'Earned AirJump must remain entirely untouched')
            result['rows'].append(dict(slot=slot, tick=tick, actual_geometry=original_error, proxies=proxies))
        cursor += count
    need(cursor == 797 and all(sha(ROOT/n) == h for n, h in consumed.items()), 'Complete797/read-only inputs required')
    for slot in SLOTS:
        rows = [r for r in result['rows'] if r['slot'] == slot]
        result['by_slot'][slot] = {kind: dict(maximum_geometry=max(r['proxies'][kind]['maximum_geometry'] for r in rows),
            failures=sum(not r['proxies'][kind]['pass_original2'] for r in rows))
            for kind in ('ideal_source_rotation_only', 'rounded_Hermite_math_only')}
    result.update(diagnostic_completed=True, helper_sha256=sha(__file__), all797_observed=True,
        original_V4_geometry_reproduced=True, native_ground_support_and_AirJump_untouched=True)
    out = args.output.absolute()
    need(out == ROOT/'artifacts/skellington/movement-V4-six-rotation-proxy-20261209-v2.json' and not out.exists(), 'Fresh fixed report required')
    out.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', newline='\n')
    print(json.dumps(dict(report=str(out), sha256=sha(out), by_slot=result['by_slot'], operands=result['joint_rows'])))


if __name__ == '__main__':
    main()
