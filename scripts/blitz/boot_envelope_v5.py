"""Pure endpoint envelope and one deterministic quarter-constrained lift solve."""
from __future__ import annotations
import math


def need(ok, message):
    if not ok:
        raise ValueError(message)


def smooth(u):
    need(math.isfinite(u) and 0 <= u <= 1, 'Bounded envelope phase required')
    return u * u * (3 - 2 * u)


def envelope(t, first, last, y_first, y_last):
    need(first < last and first <= t <= last, 'Envelope tick outside declared endpoints')
    return y_first + (y_last - y_first) * smooth((t - first) / (last - first))


def solve(rows, first, last):
    """Integer linear lift keys satisfying every measured quarter constraint.

    Endpoint lifts are exactly zero. Start with each integer's actual deficit.
    Visit each interval once, raising both free ends by its largest remaining
    quarter deficit (or only its one free end divided by that endpoint's weight).
    Positive lifts cannot invalidate a previously satisfied lower bound.
    """
    expected = [n / 4 for n in range(first * 4, last * 4 + 1)]
    need(sorted(rows) == expected and all(math.isfinite(v) for v in rows.values()),
         'Complete finite quarter observations required')
    ys = rows[first], rows[last]
    target = {t: envelope(t, first, last, *ys) for t in expected}
    deficit = {t: max(0., target[t] - rows[t]) for t in expected}
    keys = {i: deficit[i] for i in range(first, last + 1)}
    keys[first] = keys[last] = 0.
    for i in range(first, last):
        for q in range(1, 4):
            u = q / 4; t = i + u
            missing = deficit[t] - ((1 - u) * keys[i] + u * keys[i + 1])
            if missing <= 0:
                continue
            if i == first:
                keys[i + 1] += missing / u
            elif i + 1 == last:
                keys[i] += missing / (1 - u)
            else:
                keys[i] += missing; keys[i + 1] += missing
    predicted = []
    for t in expected:
        i = min(last - 1, math.floor(t)); u = t - i
        lift = (1 - u) * keys[i] + u * keys[i + 1]
        predicted.append(dict(tick=t, original_boot_Y=rows[t], envelope_Y=target[t],
                              lift_Y=lift, lifted_boot_Y=rows[t] + lift))
    need(min(r['lifted_boot_Y'] - r['envelope_Y'] for r in predicted) >= -1e-9,
         'Analytic lift does not satisfy all quarter constraints')
    need(keys[first] == keys[last] == 0, 'Endpoint lift changed')
    return keys, predicted
