"""Bounded in-place foot paths; world speed is an externally measured input.

The native engine moves TopN. Positive source-Y backstroke counteracts that
motion; this helper never writes a root transform or a gameplay attribute.
"""
import math


def smooth(value):
    value=max(0.,min(1.,value))
    return value*value*value*(value*(value*6.-15.)+10.)


def foot_path(frame, *, period, stance, backstroke_per_tick, offset=0., lift=.03,tangent_ticks=.25):
    """Return Y backstroke, Z lift and an exact, finite planted interval.

    A short tangent segment slows the foot smoothly after toe-off and before
    heel-strike. Its excursion is bounded by speed*blend/2; the middle return
    is quintic. No long cubic tangent extrapolation on a short-legged rig.
    """
    if not 0 < stance < period or backstroke_per_tick < 0:
        raise ValueError('Use an actual positive duration and measured speed')
    phase=(frame-offset)%period
    signed=(phase+period/2)%period-period/2
    half=stance/2
    if abs(signed)<=half+1e-10:
        return dict(backstroke=backstroke_per_tick*signed,lift=0.,planted=True,
                    signed_stance_tick=signed,phase=phase)
    travel=period-stance
    elapsed=phase-half
    blend=min(tangent_ticks,travel/6)
    amplitude=backstroke_per_tick*half
    tangent=backstroke_per_tick*blend/2
    if elapsed<blend:
        backstroke=amplitude+backstroke_per_tick*(elapsed-elapsed*elapsed/(2*blend))
    elif elapsed>travel-blend:
        t=elapsed-(travel-blend)
        backstroke=-amplitude-tangent+backstroke_per_tick*t*t/(2*blend)
    else:
        t=(elapsed-blend)/(travel-2*blend)
        backstroke=(amplitude+tangent)*(1-2*smooth(t))
    height=lift*math.sin(math.pi*elapsed/travel)**2
    return dict(backstroke=backstroke,lift=height,planted=False,
                signed_stance_tick=None,phase=phase)


def reach_limited_lift(*, hip, foot, requested_lift, minimum_distance, reserve=.001):
    """Coordinate the authored lift with actual calibrated fixed-link reach.

    Return a lower source lift before solving, rather than relying on an IK
    solver's silent target clipping. The caller must still test the evaluated
    source target and real boot surface, at integer and fractional times.
    """
    horizontal=(hip[0]-foot[0])**2+(hip[1]-foot[1])**2
    vertical=math.sqrt(max(0.,(minimum_distance+reserve)**2-horizontal))
    available=hip[2]-foot[2]-vertical
    if available < -1e-8:
        raise ValueError('Actual hip/foot rest target is outside the lower reach shell')
    return max(0.,min(requested_lift,available))


def hip_sway(paths,*,period,stance,gain,center_offset,bound,weight=1.):
    """Weighted foot midpoint, with bounded extra share during an actual plant.

    Both feet define the support width; following a separate sawtooth can
    send the pelvis away from both short legs. The midpoint keeps both reach
    shells feasible. The bias follows the support foot smoothly and stays
    periodic, with no accumulated actor/world displacement.
    """
    envelopes={}
    for side,path in paths.items():
        signed=(path['phase']+period/2)%period-period/2
        envelopes[side]=1-smooth((abs(signed)-stance/2)/.5)
    left=.5+(gain-.5)*(envelopes['L']-envelopes['R'])
    value=(center_offset+left*paths['L']['backstroke']+(1-left)*paths['R']['backstroke'])*weight
    return max(-bound,min(bound,value))
