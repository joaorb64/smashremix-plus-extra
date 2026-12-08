"""Source65-only fixed-wrist elbow-circle blend toward exact-plane RUN.

Pure geometry, no authoring or I/O. The old elbow and declared minus target
share one fixed-link circle. Normalizing their chord preserves that circle.
"""
import math

import numpy as np

from scripts.subzero.exact_elbow_plane_v1 import elbow as exact_elbow


def weight(slot, tick):
    if type(tick) not in (int, float) or not math.isfinite(tick):
        raise ValueError('Finite source clock required')
    def smooth(t):
        return t*t*(3.-2.*t)
    if slot == 'DASH' and 0 <= tick <= 29:
        return smooth(tick/16) if tick < 16 else (1. if tick <= 17 else 1.-smooth((tick-17)/12))
    if slot == 'RUN_BRAKE' and 0 <= tick <= 30:
        return 1.-smooth(tick/20) if tick < 20 else 0.
    raise ValueError('Only declared DASH29/BRAKE30 clocks are supported')


def elbow(slot, tick, shoulder, old_elbow, wrist, a, b, outward, right, forward, up):
    w = weight(slot, tick)
    s, old, end = (np.asarray(v, dtype=np.float64).copy() for v in (shoulder,old_elbow,wrist))
    if any(v.shape != (3,) or not np.isfinite(v).all() for v in (s,old,end)):
        raise ValueError('Finite actual old-source shoulder/elbow/wrist required')
    if max(abs(float(np.linalg.norm(old-s))-a),abs(float(np.linalg.norm(end-old))-b)) > 2e-6:
        raise ValueError('Old actual source no longer has the fixed rest links')
    if w == 0:
        return old.tolist(),dict(weight=0.,retain_original_arm_curve_values=True)
    target, plane = exact_elbow(s,end,a,b,outward,right,forward,up)
    target = np.asarray(target)
    if w == 1:
        return target.tolist(),dict(weight=1.,exact_minus_plane_target=True,plane=plane)
    delta = end-s
    distance = float(np.linalg.norm(delta))
    direction = delta/distance
    along = (a*a-b*b+distance*distance)/(2*distance)
    center = s+along*direction
    height = math.sqrt(a*a-along*along)
    old_radial = old-center
    old_radial -= direction*float(old_radial@direction)
    target_radial = target-center
    target_radial -= direction*float(target_radial@direction)
    old_length,target_length = float(np.linalg.norm(old_radial)),float(np.linalg.norm(target_radial))
    if min(old_length,target_length,height) <= 1e-7:
        raise ValueError('Degenerate actual elbow circle; no fallback')
    start_direction,target_direction = old_radial/old_length,target_radial/target_length
    cosine = float(start_direction@target_direction)
    if cosine <= -1.+1e-6:
        raise ValueError('Antipodal old/new pole; no branch or coefficient search')
    chord = (1.-w)*start_direction+w*target_direction
    ratio = float(np.linalg.norm(chord))
    if ratio <= 1e-4:
        raise ValueError('Degenerate transition pole; no fallback')
    result = center+height*chord/ratio
    if max(abs(float(np.linalg.norm(result-s))-a),abs(float(np.linalg.norm(end-result))-b)) > 1e-10:
        raise ValueError('Blended circle target changed a fixed link')
    return result.tolist(),dict(weight=w,plane=plane,old_target_pole_cosine=cosine,
                               normalized_chord_ratio=ratio,no_wrist_or_reach_clamp=True)
