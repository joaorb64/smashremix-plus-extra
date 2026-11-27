"""Periodic source foot paths driven by measured native speed, never actor carry."""
import math


def smooth(value):
    value = max(0., min(1., value))
    return value**3 * (10. - 15. * value + 6. * value**2)


def foot_path(frame, *, period, stance, backstroke_per_tick, offset, lift, tangent_ticks=.35):
    if not 0 < stance < period or backstroke_per_tick < 0:
        raise ValueError('A measured positive native duration/speed is required')
    phase = (frame - offset) % period
    signed = (phase + period / 2) % period - period / 2
    half = stance / 2
    if abs(signed) <= half + 1e-10:
        return dict(backstroke=backstroke_per_tick * signed, lift=0., planted=True,
                    signed_stance_tick=signed, phase=phase)
    travel = period - stance
    elapsed = phase - half
    blend = min(tangent_ticks, travel / 6)
    amplitude = backstroke_per_tick * half
    tangent = backstroke_per_tick * blend / 2
    if elapsed < blend:
        value = amplitude + backstroke_per_tick * (elapsed - elapsed**2 / (2 * blend))
    elif elapsed > travel - blend:
        t = elapsed - (travel - blend)
        value = -amplitude - tangent + backstroke_per_tick * t**2 / (2 * blend)
    else:
        t = (elapsed - blend) / (travel - 2 * blend)
        value = (amplitude + tangent) * (1 - 2 * smooth(t))
    return dict(backstroke=value, lift=lift * math.sin(math.pi * elapsed / travel)**2,
                planted=False, signed_stance_tick=None, phase=phase)
