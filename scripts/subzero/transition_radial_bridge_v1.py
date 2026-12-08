"""Fixed RUN0 radial transported onto each DASH/BRAKE wrist circle.

Pure source geometry. Intermediate circles need not meet a sagittal plane.
No per-sample branch selection, target/reach clamp, or coefficient search.
"""
import math

import numpy as np

from scripts.subzero.transition_elbow_plane_v1 import weight


def vec(value):
    result=np.asarray(value,dtype=np.float64)
    if result.shape!=(3,)or not np.isfinite(result).all():raise ValueError('Actual finite three-component vector required')
    return result.copy()


def circle(shoulder,wrist,a,b):
    s,w=vec(shoulder),vec(wrist)
    if any(not math.isfinite(v)or v<=0 for v in(a,b)):raise ValueError('Positive finite unchanged links required')
    delta=w-s;distance=float(np.linalg.norm(delta))
    if not abs(a-b)+1e-6<distance<a+b-1e-7:raise ValueError('Actual wrist unreachable; no clamp')
    direction=delta/distance;along=(a*a-b*b+distance*distance)/(2*distance)
    height=math.sqrt(a*a-along*along)
    if height<=1e-7:raise ValueError('Degenerate elbow circle; no fallback')
    return s,w,direction,s+along*direction,height


def reference(shoulder,actual_elbow,wrist,a,b):
    """Derive the one radial from ACTUAL accepted RUN0, not a fitted new pole."""
    s,w,u,c,h=circle(shoulder,wrist,a,b);e=vec(actual_elbow)
    if max(abs(float(np.linalg.norm(e-s))-a),abs(float(np.linalg.norm(w-e))-b))>2e-6:
        raise ValueError('Actual accepted RUN0 links differ')
    raw=(e-c)/h;projected=raw-u*float(raw@u);norm=float(np.linalg.norm(projected))
    if norm<=1e-4:raise ValueError('Actual RUN0 reference radial is degenerate')
    radial=projected/norm;reconstructed=c+h*radial;error=float(np.linalg.norm(reconstructed-e))
    if error>5e-5:raise ValueError('Actual RUN0 radial does not reconstruct the accepted elbow')
    return dict(radial=radial.tolist(),shoulder=s.tolist(),actual_elbow=e.tolist(),wrist=w.tolist(),a=a,b=b,
        circle_center=c.tolist(),circle_radius=h,raw_R0_norm=float(np.linalg.norm(raw)),
        raw_R0_dot_wrist_direction=float(raw@u),reference_projection_norm=norm,
        reconstructed_elbow=reconstructed.tolist(),actual_reference_reconstruction_error=error)


def elbow(slot,tick,shoulder,old_elbow,wrist,a,b,transported_radial):
    amount=weight(slot,tick);s,e,w=map(vec,(shoulder,old_elbow,wrist))
    if max(abs(float(np.linalg.norm(e-s))-a),abs(float(np.linalg.norm(w-e))-b))>2e-6:
        raise ValueError('Original fixed source links changed')
    if amount==0:return e.tolist(),dict(weight=0.,retain_original_arm_curve_values=True)
    s,w,u,c,h=circle(s,w,a,b);transported=vec(transported_radial);transported_norm=float(np.linalg.norm(transported))
    if abs(transported_norm-1.)>2e-5:raise ValueError('Actual carried reference must remain unit length')
    projected=transported-u*float(transported@u);projection_norm=float(np.linalg.norm(projected))
    if projection_norm<=1e-4:raise ValueError('Carried radial parallel to current wrist; no fallback')
    target_radial=projected/projection_norm;target=c+h*target_radial
    old_radial=e-c;old_radial-=u*float(old_radial@u);old_norm=float(np.linalg.norm(old_radial))
    if old_norm<=1e-7:raise ValueError('Original current elbow radial is degenerate')
    old_radial/=old_norm;cosine=float(old_radial@target_radial)
    if cosine<=-1.+1e-6:raise ValueError('Antipodal bridge; no branch or rate search')
    chord=(1.-amount)*old_radial+amount*target_radial;chord_norm=float(np.linalg.norm(chord))
    if chord_norm<=1e-4:raise ValueError('Bridge normalization degenerate; no fallback')
    result=target if amount==1 else c+h*chord/chord_norm
    errors=dict(upper_link=abs(float(np.linalg.norm(result-s))-a),lower_link=abs(float(np.linalg.norm(w-result))-b))
    if max(errors.values())>1e-10:raise ValueError('Bridge target does not retain exact fixed links')
    return result.tolist(),dict(weight=amount,transported_R0=transported.tolist(),transported_R0_norm=transported_norm,
        current_circle_center=c.tolist(),current_circle_radius=h,transported_projection_norm=projection_norm,
        target_radial=target_radial.tolist(),target_elbow=target.tolist(),old_target_radial_cosine=cosine,
        old_radial_norm=old_norm,blend_chord_norm=chord_norm,exact_equation_errors=errors,
        intermediate_sagittal_plane_required=False,no_wrist_or_reach_clamp=True,no_branch_selection=True)
