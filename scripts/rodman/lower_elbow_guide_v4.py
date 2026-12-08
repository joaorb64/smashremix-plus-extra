"""Phase-led defensive elbow plane; original wrist targets and endpoints fixed."""
import math


def lower_defensive_guide(guide,outward,forward,up,weight):
    if isinstance(weight,bool)or not math.isfinite(weight)or not 0<=weight<=1:
        raise ValueError('Elbow weight must be finite in0..1')
    original=guide['pole'];length=original.length
    if not math.isfinite(length)or length<=1e-12:raise ValueError('Degenerate original elbow pole')
    for vector in(original,outward,forward,up):
        if len(vector)!=3 or not all(math.isfinite(v)for v in vector):raise ValueError('Invalid elbow guide vector')
    axes=[v.normalized()for v in(outward,forward,up)]
    if any(v.length<.99999 for v in axes)or any(abs(axes[i].dot(axes[j]))>1e-5 for i in range(3)for j in range(i+1,3)):
        raise ValueError('Expected orthogonal Idle-reference directions')
    result=dict(guide)
    if weight==0:
        result['pole']=original.copy();return result
    start=original/length
    lower=(axes[0]*.25+axes[1]*.20-axes[2]).normalized()
    wider=(axes[0]+axes[1]*.20-axes[2]*.45).normalized()
    midpoint=lower+wider
    if midpoint.length<=1e-6:raise ValueError('Undefined antipodal elbow midpoint')
    target=midpoint.normalized()
    cosine=max(-1.,min(1.,start.dot(target)))
    if cosine<=-1+1e-6:raise ValueError('Antipodal elbow poles need a reviewed path')
    plane_weight=min(1.,weight/.35)
    t=plane_weight*plane_weight*(3-2*plane_weight)
    if plane_weight==1:direction=target
    elif cosine>=1-1e-8:direction=(start*(1-t)+target*t).normalized()
    else:
        angle=math.acos(cosine);denominator=math.sin(angle)
        direction=(start*(math.sin((1-t)*angle)/denominator)+target*(math.sin(t*angle)/denominator)).normalized()
    result['pole']=direction*length
    return result


def require_stable_plane(pole_world,hand_direction):
    if not all(math.isfinite(v)for vector in(pole_world,hand_direction)for v in vector):raise ValueError('Nonfinite elbow plane')
    if pole_world.length<=1e-12 or hand_direction.length<=1e-12:raise ValueError('Degenerate elbow plane')
    direction=hand_direction.normalized();projected=pole_world-direction*pole_world.dot(direction)
    ratio=projected.length/pole_world.length
    if ratio<1e-4:raise ValueError('Near-parallel elbow plane; no fallback')
    return ratio
