"""Read-only two-link/shoulder-plane feasibility from authenticated source63 IK.

No Blender, pose authoring, packet fitting, native execution, or source writes.
The reported branches are mathematical candidates, not accepted source poses.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
AUTHOR_SHA = '4d9696065130d0586a7ab004da68a853c91b7254083c20584dd6432f23d9a11a'
FIT_SHA = 'f67568b6df1527ab44d2009e89b93595bcc3d1df5f093e7d8b1794af89e50892'
SAVED_SHA = 'fa2b74fb2538ed54b3c119a0a89bebbe21ddcaead65ea3297c932dc7dca483b0'
SAVED_AUTHOR_SHA = '469110e7a92cbcc84d1affb85e1c7a8c8e22f7d9d7f09498ee23a3165d47b134'
FORWARD = np.array((0., -1., 0.))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def vector(value):
    if not isinstance(value, list) or len(value) != 3:
        raise ValueError('An explicit three-component ledger vector is required')
    if any(type(v) not in (int, float) or not math.isfinite(v) for v in value):
        raise ValueError('Finite numeric ledger components are required')
    return np.array(value, dtype=np.float64)


def solve(row):
    """Intersect the elbow circle with n.(E-S)=0, with an independent solve."""
    s, old, w, normal = (vector(row[k]) for k in
                         ('shoulder', 'actual_feasible_elbow', 'hand_goal', 'outward'))
    a, b = row['a'], row['b']
    if any(type(v) not in (int, float) or not math.isfinite(v) or v <= 0 for v in (a, b)):
        raise ValueError('Positive finite actual links are required')
    normal_length = float(np.linalg.norm(normal))
    if abs(normal_length - 1.) > 1e-5:
        raise ValueError('Captured carried outward axis is not a unit direction')
    n = normal / normal_length  # Float64 analysis only; never written to source.
    delta = w - s
    d = float(np.linalg.norm(delta))
    if not abs(a-b) < d < a+b:
        raise ValueError('The captured wrist must be strictly reachable without a clamp')
    u = delta / d
    along = (a*a - b*b + d*d) / (2*d)
    height = math.sqrt(a*a - along*along)
    center = s + along*u
    projected_n = n - u*float(n @ u)
    m = float(np.linalg.norm(projected_n))
    if m <= 1e-12 or height <= 1e-12:
        raise ValueError('Degenerate circle/plane case requires separate evidence')
    nh = projected_n / m
    cosine = -along*float(n @ u)/(height*m)
    margin = height*m - abs(along*float(n @ u))
    result = dict(tick=row['tick'], side=row['side'], normal_length=normal_length,
                  circle_center=center.tolist(), circle_radius=height,
                  plane_circle_cosine=cosine, feasibility_margin=margin,
                  existing_elbow_signed_plane_residual=float(n @ (old-s)),
                  feasible=bool(abs(cosine) <= 1.))
    if not result['feasible']:
        return result
    # A single algebraic orientation per arm for the WHOLE loop. There is no
    # per-row closest-candidate selection and no branch sign switching.
    right = n * (1. if row['side'] == 'L' else -1.)
    tangent = np.cross(u, right)
    tangent /= np.linalg.norm(tangent)
    radial = math.sqrt(1. - cosine*cosine)
    branches = {name: center + height*(cosine*nh + sign*radial*tangent)
                for name, sign in (('minus', -1.), ('plus', 1.))}
    # Independent derivation: intersect |E-S|=a with the plane, then use
    # E.(W-S)=(a*a+|W-S|**2-b*b)/2. No elbow-circle quantities reused.
    projected_w = delta - n*float(delta @ n)
    length = float(np.linalg.norm(projected_w))
    k = (a*a+d*d-b*b)/2.
    line_center = projected_w * (k/(length*length))
    line_radius = math.sqrt(a*a-k*k/(length*length))
    line_tangent = np.cross(n, projected_w)/length
    alternate = [s+line_center+sign*line_radius*line_tangent for sign in (-1., 1.)]
    cross_error = max(min(float(np.linalg.norm(e-v)) for v in alternate)
                      for e in branches.values())
    if cross_error > 1e-10:
        raise ValueError('Independent plane/two-sphere solutions disagree')
    checks = {}
    for name, e in branches.items():
        checks[name] = dict(elbow=e.tolist(),
            upper_link_error=abs(float(np.linalg.norm(e-s))-a),
            lower_link_error=abs(float(np.linalg.norm(w-e))-b),
            plane_error=abs(float(n @ (e-s))),
            author_up_offset=float((e-s)[2]),
            author_forward_offset=float((e-s) @ FORWARD))
    if max(v[k] for v in checks.values() for k in
           ('upper_link_error', 'lower_link_error', 'plane_error')) > 1e-10:
        raise ValueError('Algebraic candidate failed its own geometric equations')
    gap = float((branches['plus']-branches['minus']) @ FORWARD)
    if gap <= 0:
        raise ValueError('Fixed branch labels are not consistent with author forward')
    result.update(branches=checks, independent_two_sphere_error=cross_error,
                  plus_minus_author_forward_gap=gap)
    return result


def continuity(rows):
    answer = {}
    for side in ('L', 'R'):
        selected = [r for r in rows if r['side'] == side]
        answer[side] = {}
        for name in ('minus', 'plus'):
            points = [np.array(r['branches'][name]['elbow']) for r in selected]
            steps = [float(np.linalg.norm(b-a)) for a, b in zip(points, points[1:])]
            velocities = [(b-a)*4 for a, b in zip(points, points[1:])]
            answer[side][name] = dict(
                fixed_algebraic_branch_sign=-1 if name == 'minus' else 1,
                maximum_adjacent_quarter_displacement=max(steps),
                maximum_adjacent_at=[selected[i+1]['tick'] for i,v in enumerate(steps)
                                     if v == max(steps)],
                total_variation=sum(steps),
                loop_endpoint_displacement=float(np.linalg.norm(points[-1]-points[0])),
                start_velocity=velocities[0].tolist(),
                end_velocity=velocities[-1].tolist(),
                seam_velocity_difference=float(np.linalg.norm(velocities[-1]-velocities[0])),
                author_up_offset_range=[min(r['branches'][name]['author_up_offset'] for r in selected),
                                        max(r['branches'][name]['author_up_offset'] for r in selected)],
                author_forward_offset_range=[min(r['branches'][name]['author_forward_offset'] for r in selected),
                                             max(r['branches'][name]['author_forward_offset'] for r in selected)])
    return answer


def assess(candidate):
    files = {name:(candidate/name).read_bytes() for name in
             ('authoring.json', 'fit-report.json', 'saved-source-codec-readback.json')}
    expected = dict(zip(files, (AUTHOR_SHA, FIT_SHA, SAVED_SHA)))
    if {k:sha(v) for k,v in files.items()} != expected:
        raise ValueError('Use the exact saved source63 authorities')
    helper = ROOT/'scripts/subzero/author_run_cubic_compact_source63_v1.py'
    if sha(helper.read_bytes()) != SAVED_AUTHOR_SHA:
        raise ValueError('The authenticated exact source0/20 seam guard changed')
    author, fit, saved = (json.loads(files[n]) for n in files)
    if (author['passed'] is not True or saved['passed'] is not True or
        author['all81_saved_source_matrices_exact'] is not True or
        author['fit_report_sha256'] != FIT_SHA or
        author['saved_source_readback_sha256'] != SAVED_SHA):
        raise ValueError('Complete saved-source authority is required')
    rows = fit['source_quarter_IK_rows']
    if [(r['tick'], r['side']) for r in rows] != [(i/4,s) for i in range(80) for s in ('L','R')]:
        raise ValueError('Exact160 explicit IK row identities are required')
    result = [solve(r) for r in rows]
    # Tick20 is not an invented ledger sample. The pinned author passed an
    # exact full-source0/20 matrix guard and saved/reopened all81 poses.
    for side in ('L', 'R'):
        r = dict(next(r for r in result if r['tick'] == 0 and r['side'] == side))
        r.update(tick=20., endpoint_origin='derived from authenticated exact saved source0/20 seam')
        result.append(r)
    result.sort(key=lambda r:(r['tick'],r['side']))
    all_feasible = all(r['feasible'] for r in result)
    summary = dict(all81_quarters_both_sides_plane_intersection_feasible=all_feasible,
        maximum_absolute_plane_circle_cosine=max(abs(r['plane_circle_cosine']) for r in result),
        minimum_feasibility_margin=min(r['feasibility_margin'] for r in result),
        maximum_existing_elbow_plane_residual=max(abs(r['existing_elbow_signed_plane_residual']) for r in result))
    if all_feasible:
        summary.update(minimum_author_forward_branch_separation=min(r['plus_minus_author_forward_gap'] for r in result),
            maximum_independent_two_sphere_error=max(r['independent_two_sphere_error'] for r in result),
            branch_continuity=continuity(result))
    return dict(schema='subzero-source63-exact-elbow-plane-readonly-assessment-v1',
        inputs_RAW=expected, saved_author_helper_sha256=SAVED_AUTHOR_SHA,
        source63_sha256=author['candidate_sha256'], explicit_IK_rows=160,
        seam_derived_endpoint_rows=2, total_analysis_rows=162,
        units='author-space metres; no actor-size transform or source edit', summary=summary, rows=result,
        branch_frame_scope='Plane normals are captured carried outward axes. Minus/plus signs are fixed using mirrored right. Forward/back names are diagnostic author -Y only; a new author must separately validate actual carried forward at all81 samples.',
        no_pose_packet_or_native_execution=True, no_body_penetration_or_visual_branch_acceptance=True,
        source65_execution_held=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--candidate', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    candidate, output = args.candidate.resolve(), args.output.resolve()
    if output.exists() or output.parent.exists() or not output.is_relative_to((ROOT/'artifacts/subzero').resolve()):
        raise ValueError('Fresh disjoint SubZero report directory required')
    if output.is_relative_to(candidate):
        raise ValueError('Do not write into the saved candidate')
    before = {p:sha(p.read_bytes()) for p in candidate.iterdir() if p.is_file()}
    report = assess(candidate)
    if before != {p:sha(p.read_bytes()) for p in before}:
        raise ValueError('Read-only candidate inputs changed')
    report.update(helper_sha256=sha(Path(__file__).read_bytes()), candidate_inputs_unchanged=True)
    raw = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False)+'\n').encode()
    output.parent.mkdir(parents=True, exist_ok=False)
    output.write_bytes(raw)
    print(json.dumps(dict(report=str(output), sha256=sha(raw), summary=report['summary']), allow_nan=False))


if __name__ == '__main__':
    main()
