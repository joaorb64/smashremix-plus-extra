"""One fixed two-link elbow-circle/shoulder-plane branch; no source or I/O.

The minus algebraic branch is fixed for the whole take. Actual carried axes
must confirm that it remains below the shoulder and behind the other branch.
There is no per-sample nearest-branch choice, reach clamp, or fallback.
"""
import math

import numpy as np


def _v(value):
    result = np.asarray(value, dtype=np.float64)
    if result.shape != (3,) or not np.isfinite(result).all():
        raise ValueError('Explicit finite three-component vectors are required')
    return result.copy()


def elbow(shoulder, wrist, a, b, outward, right, forward, up):
    s, w, n, r, f, z = map(_v, (shoulder, wrist, outward, right, forward, up))
    if any(not math.isfinite(v) or v <= 0 for v in (a, b)):
        raise ValueError('Positive finite fixed source links are required')
    axes = (n, r, f, z)
    if max(abs(float(np.linalg.norm(v))-1.) for v in axes) > 2e-5:
        raise ValueError('Actual carried unit axes required')
    n, r, f, z = (v/np.linalg.norm(v) for v in axes)
    if (max(abs(float(x@y)) for x,y in ((r,f),(r,z),(f,z))) > 2e-5 or
        float(np.linalg.norm(np.cross(r,z)-f)) > 2e-5 or
        abs(abs(float(n@r))-1.) > 2e-5):
        raise ValueError('Actual carried right/forward/up and mirrored outward disagree')
    delta = w-s
    distance = float(np.linalg.norm(delta))
    if not abs(a-b)+1e-6 < distance < a+b-1e-7:
        raise ValueError('Exact current wrist is unreachable; no clamp')
    direction = delta/distance
    along = (a*a-b*b+distance*distance)/(2*distance)
    height = math.sqrt(a*a-along*along)
    center = s+along*direction
    projected_normal = n-direction*float(n@direction)
    normal_in_circle = float(np.linalg.norm(projected_normal))
    if height <= 1e-7 or normal_in_circle <= 1e-7:
        raise ValueError('Degenerate circle/plane; no fallback')
    unit_normal = projected_normal/normal_in_circle
    cosine = -along*float(n@direction)/(height*normal_in_circle)
    if not math.isfinite(cosine) or abs(cosine) >= 1:
        raise ValueError('Two distinct exact plane intersections required')
    tangent = np.cross(direction, r)
    tangent_length = float(np.linalg.norm(tangent))
    if tangent_length <= 1e-7:
        raise ValueError('Fixed algebraic branch direction is degenerate')
    tangent /= tangent_length
    radial = math.sqrt(1-cosine*cosine)
    middle = center+height*(cosine*unit_normal-radial*tangent)
    other = center+height*(cosine*unit_normal+radial*tangent)
    backward_gap = float((other-middle)@f)
    up_offset = float((middle-s)@z)
    if backward_gap <= 0 or up_offset >= 0:
        raise ValueError('Fixed minus branch is not lower/backward in actual carried frame')
    errors = dict(upper_link=abs(float(np.linalg.norm(middle-s))-a),
                  lower_link=abs(float(np.linalg.norm(w-middle))-b),
                  shoulder_plane=abs(float((middle-s)@n)))
    if max(errors.values()) > 1e-10:
        raise ValueError('Exact plane intersection failed its own equations')
    return middle.tolist(), dict(
        fixed_algebraic_branch=-1, no_per_sample_nearest_branch=True,
        outward=n.tolist(), carried_right=r.tolist(), carried_forward=f.tolist(), carried_up=z.tolist(),
        circle_center=center.tolist(), circle_radius=height,
        plane_circle_cosine=cosine,
        feasibility_margin=height*normal_in_circle-abs(along*float(n@direction)),
        other_branch_elbow=other.tolist(),
        other_minus_selected_carried_forward=backward_gap,
        selected_carried_up_offset=up_offset,
        exact_equation_errors=errors,
        no_wrist_or_reach_clamp=True)
