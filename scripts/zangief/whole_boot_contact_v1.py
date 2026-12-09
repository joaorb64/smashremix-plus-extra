"""One vertical assembled-boot contact equation on the saved knee-plane branch.

Source-space Z is vertical. No pole/dip/pose family is selected here. Returned
roots are feasibility observations, not a proof of global root uniqueness.
"""
import math
from mathutils import Matrix, Vector

CONTACT_TOLERANCE_WORLD = .003  # Existing source-to-rigid correspondence bound.
MAX_BISECTIONS = 28


class ContactRefusal(ValueError):
    pass


def frames(head, guide, raise_m, ankle_relative):
    target = guide['foot_target'] + Vector((0, 0, raise_m))
    delta = target - head
    distance = delta.length
    a, b = guide['upper_length_m'], guide['lower_length_m']
    if not abs(a - b) + 1e-6 < distance <= a + b + 5e-6:
        raise ContactRefusal('Original fixed-link reach domain exceeded')
    d = min(a + b, distance)  # Same already-qualified numerical endpoint policy.
    axis = delta.normalized()
    along = (a * a - b * b + d * d) / (2 * d)
    radial = guide['axis'].rotation_difference(axis) @ guide['pole']
    radial -= axis * radial.dot(axis)
    if radial.length <= 1e-6:
        raise ContactRefusal('Saved knee-plane transport is degenerate')
    radial.normalize()
    knee = head + axis * along + radial * math.sqrt(max(0., a * a - along * along))
    flex = math.pi - math.acos(max(-1., min(1., (a * a + b * b - d * d) / (2 * a * b))))
    if flex > math.radians(100):
        raise ContactRefusal('Original100-degree knee-flex domain exceeded')
    upper_q = guide['upper_direction'].rotation_difference((knee - head).normalized()) @ guide['upper_q']
    lower_q = guide['lower_direction'].rotation_difference((target - knee).normalized()) @ guide['lower_q']
    lower = Matrix.LocRotScale(knee, lower_q, (1, 1, 1))
    return dict(upper=Matrix.LocRotScale(head, upper_q, (1, 1, 1)), lower=lower,
                ankle=lower @ ankle_relative, foot=Matrix.LocRotScale(target, guide['foot_q'], (1, 1, 1)),
                flex=flex, target=target)


def physical_upper_raise(head, guide):
    """Retain the below-hip leg branch and original reach/flex restrictions."""
    target = guide['foot_target']
    a, b = guide['upper_length_m'], guide['lower_length_m']
    horizontal2 = (target.x - head.x) ** 2 + (target.y - head.y) ** 2
    minimum_distance2 = max((abs(a - b) + 1e-6) ** 2,
                            a * a + b * b + 2 * a * b * math.cos(math.radians(100)))
    remaining_vertical = math.sqrt(max(0., minimum_distance2 - horizontal2))
    # Keep strictly inside the original flex/reach boundary, not a new allowance.
    limit = float(head.z - target.z - remaining_vertical - 1e-5)
    if not math.isfinite(limit) or limit <= 0:
        raise ContactRefusal('No positive vertical domain below hip within original flex/reach')
    return limit


def solve_contact(height, target_world, upper_raise_m, observation):
    """One bracketed positive-contact-slope root; no acting candidate search."""
    if not math.isfinite(target_world) or upper_raise_m <= 0:
        raise ContactRefusal('Invalid contact target or physical vertical domain')
    evaluations = observation.setdefault('root_evaluations', [])
    def evaluate(u, label):
        row = dict(label=label, raise_source_m=float(u), target_world_y=float(target_world))
        evaluations.append(row)
        try:
            value = float(height(u))
        except Exception as failure:
            row['failure'] = str(failure)
            raise
        if not math.isfinite(value):
            raise ContactRefusal('Nonfinite whole-boot support height')
        row.update(minimum_world_y=value, residual_world=float(value - target_world))
        return value, row
    lower, upper = 0., float(upper_raise_m)
    low_value, _ = evaluate(lower, 'unchanged-height')
    if low_value >= target_world - CONTACT_TOLERANCE_WORLD:
        observation.update(correction_source_m=0., bracket_source_m=[0., 0.], already_supported=True)
        return 0.
    high_value, _ = evaluate(upper, 'original-physical-limit')
    if high_value < target_world - CONTACT_TOLERANCE_WORLD:
        raise ContactRefusal('Whole-boot contact has no bracket within original flex/reach domain')
    for iteration in range(MAX_BISECTIONS):
        u = (lower + upper) / 2
        value, row = evaluate(u, 'contact-bisection')
        h = min(1e-5, upper_raise_m / 8)
        left, right = max(0., u - h), min(upper_raise_m, u + h)
        vl, _ = evaluate(left, 'contact-derivative-left')
        vr, _ = evaluate(right, 'contact-derivative-right')
        slope = (vr - vl) / (right - left)
        row['contact_derivative_world_per_source_m'] = float(slope)
        row['bracket_before_source_m'] = [float(lower), float(upper)]
        if not math.isfinite(slope) or slope <= 0:
            raise ContactRefusal('Contact branch has a nonpositive observed height derivative')
        if value >= target_world:
            upper = u
        else:
            lower = u
        if abs(value - target_world) <= CONTACT_TOLERANCE_WORLD and upper - lower <= 1e-5:
            value, _ = evaluate(upper, 'chosen-supported-bracket-end')
            if value < target_world - CONTACT_TOLERANCE_WORLD:
                raise ContactRefusal('Chosen contact root lost its support bracket')
            observation.update(correction_source_m=float(upper), bracket_source_m=[float(lower), float(upper)],
                               actual_contact_world_y=value, iterations=iteration + 1,
                               positive_derivative_at_all_evaluated_root_samples=True,
                               global_uniqueness_or_all_time_continuity_proved=False)
            return upper
    raise ContactRefusal('Bounded contact root did not converge at existing rigid precision')
