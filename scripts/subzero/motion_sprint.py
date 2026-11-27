"""Original Sub-Zero sprint: own4/14 contacts and visibly free foot recovery."""
import math


def linear(t, keys):
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b:
            return x + (y - x) * (t - a) / (b - a)
    return keys[-1][1]


def path(t, side, step):
    contact = 4 if side == 'L' else 14
    phase = (t - contact) % 20
    # First two intervals are exact measured backstroke, front -> center.
    # Recovery is unconstrained by world foot planting; native SetAir is not
    # invoked. The .46m peak stays near this own inherited body's .47m lift.
    keys = ((0, -2 * step, 0.), (2, 0., 0.), (3, .22, .14),
            (5, .42, .34), (7, .22, .46), (10, -.12, .40),
            (13, -.40, .23), (16, -.45, .10), (18, -.45, .035),
            (20, -2 * step, 0.))
    return dict(backstroke=linear(phase, [(t, y) for t, y, z in keys]),
                lift=linear(phase, [(t, z) for t, y, z in keys]),
                phase=phase, planted=0 <= phase <= 2)


def configuration(slot, tick, phase_tick, row):
    if row.get('source_sprint_path_version') != 1:
        raise ValueError('Unsupported explicit original sprint path version')
    if row['period'] != 20 or row['plant_phase'] != 5 or row['stance'] != 2:
        raise ValueError('The measured20-tick own sprint/4..6contact contract changed')
    paths = {s: path(phase_tick, s, row['backstroke_per_tick']) for s in 'LR'}
    compression = linear((phase_tick - 4) % 10,
        [(0, .105), (1, .095), (2, .075), (3, .025), (5, -.015), (7, .005), (8, .045), (10, .105)])
    lean = row['forward_lean_radians']
    if slot == 'RUN_BRAKE' and tick > 6:
        # Begin at the exact Run0, then place the recovering free foot and
        # brace into the existing friction skid. No new brake speed is added.
        start = {s: path(6, s, row['backstroke_per_tick']) for s in 'LR'}
        f = max(0., min(1., (tick - 6) / 8))
        f = f * f * (3 - 2 * f)
        paths = {s: dict(backstroke=v['backstroke'] * (1 - f), lift=v['lift'] * (1 - f),
                         phase=v['phase'], planted=False) for s, v in start.items()}
        compression = linear(tick, [(6, .075), (14, .055), (30, 0.)])
        lean = linear(tick, [(6, row['forward_lean_radians']), (14, -.04), (30, 0.)])
    return paths, compression, lean
