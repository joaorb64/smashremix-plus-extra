"""Closest fixed-link elbow to the endpoint anchor; no wrist/timing edits."""
import math
from scripts.rodman.lower_elbow_guide_v3 import lower_defensive_guide as endpoint_guide
from scripts.rodman.lower_elbow_guide_v3 import require_stable_plane


def lower_defensive_guide(guide,outward,forward,up,weight,a,b,current_offset,destination):
    if any(isinstance(x,bool)or not isinstance(x,(int,float))or not math.isfinite(x)for x in(weight,a,b))or not 0<=weight<=1 or min(a,b)<=0:raise ValueError('Finite original weight and positive own links required')
    # Use the actual old helper for bit-identical endpoint arithmetic and axes validation.
    full=endpoint_guide(guide,outward,forward,up,1.)
    if weight==0:return endpoint_guide(guide,outward,forward,up,0.)
    if weight==1:return full
    for v in(current_offset,destination,guide['upper_direction']):
        if len(v)!=3 or not all(math.isfinite(x)for x in v):raise ValueError('Invalid Idle-reference anchor vector')
    if abs(guide['upper_direction'].length-1)>1e-5:raise ValueError('Original Idle upper direction must be normalized')
    def circle(offset):
        actual=offset.length
        if not abs(a-b)+1e-6<actual<=a+b+5e-6:raise ValueError('Actual wrist exceeds unchanged solver reach policy')
        distance=min(a+b,actual);direction=offset/actual
        along=(a*a-b*b+distance*distance)/(2*distance);height=math.sqrt(max(0.,a*a-along*along))
        return direction,direction*along,height
    direction,center,height=circle(destination)
    full_plane=full['pole']-direction*full['pole'].dot(direction)
    if full_plane.length/full['pole'].length<1e-4:raise ValueError('Degenerate endpoint elbow plane')
    endpoint=center+full_plane.normalized()*height
    desired=(guide['upper_direction']*a).lerp(endpoint,weight)
    direction,center,height=circle(current_offset);radial=desired-center
    projected=radial-direction*radial.dot(direction);ratio=projected.length/max(a,b)
    if not math.isfinite(ratio)or ratio<=1e-4:raise ValueError('Closest elbow anchor is non-unique or unstable')
    result=dict(guide);result['pole']=projected.normalized()*guide['pole'].length;result['closest_anchor_ratio']=ratio
    return result
