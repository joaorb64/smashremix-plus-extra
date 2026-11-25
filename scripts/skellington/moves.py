"""Generate Skellington's native move scripts from exported Action markers.

Only native hitbox tuning lives here; pose and event timing live in the saved
Blender Actions. The output is installed atomically with those Action tracks.
"""
from __future__ import annotations

import math


MELEE_ACTIONS = {
    'JAB1': 0xBE, 'JAB2': 0xBF, 'JAB3': 0xDC, 'DASH_ATTACK': 0xC0,
    'FTILT_HIGH': 0xC1, 'FTILT_MID_HIGH': 0xC2, 'FTILT': 0xC3,
    'FTILT_MID_LOW': 0xC4, 'FTILT_LOW': 0xC5, 'UTILT': 0xC7, 'DTILT': 0xC9,
    'FSMASH_HIGH': 0xCA, 'FSMASH': 0xCC, 'FSMASH_LOW': 0xCE,
    'USMASH': 0xCF, 'DSMASH': 0xD0, 'NAIR': 0xD1, 'FAIR': 0xD2,
    'BAIR': 0xD3, 'UAIR': 0xD4, 'DAIR': 0xD5,
    **{f'LANDING_AIR_{s}': 0xD6 + i for i, s in enumerate('NFBUD')},
}
JOINTS = {'hand.L': 10, 'head': 12, 'hand.R': 16, 'foot.L': 23, 'foot.R': 28,
          'spine': 6}
HIT_BONES = {'JAB1': 'hand.R', 'JAB2': 'hand.L', 'JAB3': 'foot.R',
             'DASH_ATTACK': 'hand.R', 'UTILT': 'hand.R', 'DTILT': 'foot.R',
             'USMASH': 'hand.R', 'DSMASH': 'foot.R', 'NAIR': 'hand.R',
             'FAIR': 'foot.R', 'BAIR': 'foot.L', 'UAIR': 'foot.R', 'DAIR': 'foot.R'}
SPECIAL_MARKERS = {
    'NSP': ('HEAD_TAKE', 'HEAD_RELEASE', 'HEAD_RETURN'),
    'USP': ('LAUNCH', 'HIT_1_ON', 'HIT_1_OFF'),
    'DSP': ('SCARE_ON', 'HIT_1_ON', 'HIT_1_OFF', 'SCARE_OFF'),
}
HEAD_MARKERS = ('HEAD_TAKE', 'HEAD_RELEASE', 'HEAD_RETURN')


def schedule(report: dict, required: tuple[str, ...]) -> dict[str, int]:
    duration = report.get('duration_ticks')
    if type(duration) is not int or not 1 <= duration <= 65535:
        raise ValueError('Move requires an integer native duration')
    start = report.get('source_start', 0)
    end = report.get('source_end', start + duration)
    if not all(type(v) in (float, int) and math.isfinite(v) for v in (start, end)) or end <= start:
        raise ValueError('Move requires a finite source range')
    markers = report.get('markers', {})
    if not isinstance(markers, dict):
        raise ValueError('Move marker report must be a dictionary')
    found = {'DURATION': duration}
    for name in required:
        frame = markers.get(name)
        if type(frame) not in (float, int) or not math.isfinite(frame):
            raise ValueError(f'Missing or invalid Action marker {name}')
        tick = (frame - start) * duration / (end - start)
        integer = round(tick)
        if abs(tick - integer) > 1e-5 or not 0 <= integer < duration:
            raise ValueError(f'{name} must map to an integer tick before the endpoint')
        found[name] = integer
    if 'HIT_1_ON' in found and found['HIT_1_ON'] >= found['HIT_1_OFF']:
        raise ValueError('Hit windows use inclusive-on/exclusive-off ordering')
    if 'CHAIN_OPEN' in found and found['CHAIN_OPEN'] < found['HIT_1_OFF']:
        raise ValueError('Jab continuation must follow hitbox clear')
    if 'LANDING_ON' in found and not (
        found['LANDING_ON'] <= found['HIT_1_ON'] < found['HIT_1_OFF'] <= found['LANDING_OFF']):
        raise ValueError('Aerial landing window must contain the attack window')
    return found


def taunt_head_schedule(report: dict) -> dict[str, int]:
    """Optional head presentation only; taunts never dispatch weapon events."""
    markers = report.get('markers', {})
    present = set(HEAD_MARKERS).intersection(markers)
    if not present:
        timing = schedule(report, ())
        return dict(timing, **{name: 0 for name in HEAD_MARKERS})
    timing = schedule(report, HEAD_MARKERS)
    if not timing['HEAD_TAKE'] < timing['HEAD_RELEASE'] <= timing['HEAD_RETURN']:
        raise ValueError('Taunt head take/release/return markers must be ordered')
    return timing


def hit_command(slot: str, *, bone: str | None = None, index: int = 0) -> str:
    smash = 'SMASH' in slot
    damage = (15 if smash else 8)
    if slot in ('JAB1', 'JAB2', 'JAB3'):
        damage = {'JAB1': 3, 'JAB2': 3, 'JAB3': 6}[slot]
    angle = 80 if slot in ('UTILT', 'USMASH', 'UAIR') else (270 if slot == 'DAIR' else 361)
    bone = bone or HIT_BONES.get(slot, 'foot.R')
    radius = 90 if smash else 72
    return (f'Moveset.HITBOX({JOINTS[bone]}, {index}, 0, 0, 0, 0, {radius}, '
            f'1, 1, {damage}, 0, 0, 1, {35 if smash else 20}, 0, '
            f'{90 if smash else 70}, {angle}, 0, {2 if smash else 1})')


def _events(lines: list[str], events: list[tuple[int, int, str]]) -> None:
    frame = 0
    for tick, _, command in sorted(events):
        if tick > frame:
            lines.append(f'    Moveset.WAIT({tick - frame})')
        lines.append('    ' + command)
        frame = tick
    lines.append('    Moveset.END()')


def build_move_data(animation_reports: dict, model_report: dict) -> bytes:
    from scripts.skellington_humanoid.profile import load_profile
    native_ids = {joint['name']: joint['engine_id'] for joint in load_profile()['joints']}
    if any(native_ids.get(name) != value for name, value in JOINTS.items()):
        raise ValueError('Move hitbox owners differ from the verified native skeleton contract')
    lines = ['// Generated from skellington.blend Actions. Do not edit.',
             'scope SkellingtonMovesData {']
    schedules = {}
    for family, names in SPECIAL_MARKERS.items():
        ground, air = (schedule(animation_reports[f'{family}_{suffix}'], names) for suffix in ('GROUND', 'AIR'))
        if ground != air:
            raise ValueError(f'{family} ground and air event timelines must agree')
        schedules[family] = ground
    n, u, d = (schedules[x] for x in ('NSP', 'USP', 'DSP'))
    schedules['TAUNT'] = taunt_head_schedule(animation_reports['TAUNT'])
    if not n['HEAD_TAKE'] < n['HEAD_RELEASE'] <= n['HEAD_RETURN']:
        raise ValueError('Head take/release/return markers must be ordered')
    if not u['LAUNCH'] <= u['HIT_1_ON'] < u['HIT_1_OFF']:
        raise ValueError('Rise launch must precede its hit window')
    if not d['SCARE_ON'] <= d['HIT_1_ON'] < d['HIT_1_OFF'] <= d['SCARE_OFF']:
        raise ValueError('Fright hit window must fit the enlarged head display')
    for family, timing in schedules.items():
        for key, tick in timing.items():
            lines.append(f'    constant {family}_{key}({tick})')
    held_bounds = model_report.get('variants', {}).get('held_head', {}).get('bounds', {})
    head_grip = [(a + b) / 2 for a, b in zip(held_bounds.get('min', [0, -22, 0]), held_bounds.get('max', [0, -22, 0]))]
    lines.extend(['    align(4)', '    launch_velocity:', '    float32 14.0, 85.0',
                  '    fall_drift:', '    float32 0.65', '    landing_speed:',
                  '    float32 0.5', '    constant LANDING_LAG_TICKS(24)',
                  '    constant HEAD_LIFETIME(36)', '    head_speed:', '    float32 90.0',
                  '    head_initial_y:', '    float32 -52.0',
                  '    head_gravity:', '    float32 3.0, 150.0',
                  '    head_bounce_y:', '    float32 28.0',
                  '    head_roll_step:', f'    float32 {math.pi / 6:.12f}',
                  '    head_grip:', '    float32 ' + ', '.join(str(float(v)) for v in head_grip),
                  '    align(4)', '    empty_moveset:', '    Moveset.END()',
                  '    NSP_moveset:', '    Moveset.END_HITBOXES()', '    Moveset.END()',
                  '    USP_moveset:', '    Moveset.END_HITBOXES()'])
    _events(lines, [(u['HIT_1_ON'], 1, 'Moveset.SFX(0x0033)'),
                    (u['HIT_1_ON'], 2, 'Moveset.HITBOX(6, 0, 0, 0, 0, 0, 120, 1, 1, 10, 0, 3, 1, 40, 0, 75, 78, 0, 2)'),
                    (u['HIT_1_OFF'], 0, 'Moveset.END_HITBOXES()')])
    lines.extend(['    DSP_moveset:', '    Moveset.END_HITBOXES()'])
    # Keep literal head contact, plus a short forward fright region below the
    # face. The head sphere alone is above short grounded fighters. Both
    # spheres share native group 0, so an opponent receives one hit per move.
    bounds = model_report.get('variants', {}).get('scare_head', {}).get('bounds', {})
    low, high = bounds.get('min'), bounds.get('max')
    if low is not None and high is not None:
        center = [round((a + b) / 2) for a, b in zip(low, high)]
        radius = max(80, math.ceil(max(b - a for a, b in zip(low, high)) / 2))
    else:
        center, radius = [0, 0, 0], 125
    x, y, z = center
    _events(lines, [(d['HIT_1_ON'], 1, 'Moveset.SFX(0x0034)'),
                    (d['HIT_1_ON'], 2, f'Moveset.HITBOX(12, 0, 0, {x}, {y}, {z}, {radius}, 1, 1, 13, 0, 0, 1, 45, 0, 90, 40, 0, 2)'),
                    (d['HIT_1_ON'], 3, 'Moveset.HITBOX(0, 1, 0, 0, 310, 170, 130, 1, 1, 13, 0, 0, 1, 45, 0, 90, 40, 0, 2)'),
                    (d['HIT_1_OFF'], 0, 'Moveset.END_HITBOXES()')])
    for slot in MELEE_ACTIONS:
        lines.extend(['    align(4)', f'    {slot}_moveset:', '    Moveset.END_HITBOXES()'])
        if slot.startswith('LANDING_'):
            lines.append('    Moveset.END()')
            continue
        names = ['HIT_1_ON', 'HIT_1_OFF']
        if slot in ('JAB1', 'JAB2'):
            names.append('CHAIN_OPEN')
        if slot in ('NAIR', 'FAIR', 'BAIR', 'UAIR', 'DAIR'):
            names += ['LANDING_ON', 'LANDING_OFF']
        timing = schedule(animation_reports[slot], tuple(names))
        events = [(timing['HIT_1_ON'], 0, 'Moveset.ATTACK_VOICE()'),
                  (timing['HIT_1_ON'], 1, 'Moveset.SFX(0x002B)'),
                  (timing['HIT_1_ON'], 2, hit_command(slot)),
                  (timing['HIT_1_OFF'], 0, 'Moveset.END_HITBOXES()')]
        if slot == 'NAIR':
            events.append((timing['HIT_1_ON'], 3, hit_command(slot, bone='hand.L', index=1)))
        if 'CHAIN_OPEN' in timing:
            events.append((timing['CHAIN_OPEN'], 1, 'Moveset.SET_FLAG(1)'))
        if 'LANDING_ON' in timing:
            events.extend([(timing['LANDING_ON'], 1, 'dw 0x58000001'),
                           (timing['LANDING_OFF'], 1, 'dw 0x58000000')])
        _events(lines, events)
    thrown = schedule(animation_reports['THROW_F'], ('THROW_RELEASE',))
    lines.extend(['    align(4)', '    throw_hit_data:',
                  '    dw 0x34, 10, 45, 70, 0, 55, 0',
                  '    THROW_F_moveset:', '    Moveset.THROW_DATA(throw_hit_data)',
                  f"    Moveset.WAIT({thrown['THROW_RELEASE']})",
                  '    dw 0x5C000001 // damage-facing is -lr, so launch forward',
                  '    Moveset.END()', '    THROW_B_moveset:',
                  '    Moveset.THROW_DATA(throw_hit_data)',
                  f"    Moveset.WAIT({thrown['THROW_RELEASE']})",
                  '    dw 0x5C000002 // damage-facing is +lr, so launch backward',
                  '    Moveset.END()', '    align(4)', '    RUN_moveset:',
                  '    Moveset.SLOPE_CONTOUR(3)', '    run_cycle:',
                  '    Moveset.SFX(0x006A)'])
    run = schedule(animation_reports['RUN'], ('RUN_STEP_LEFT', 'RUN_STEP_RIGHT'))
    if not run['RUN_STEP_LEFT'] == 0 < run['RUN_STEP_RIGHT']:
        raise ValueError('Run foot contacts must be ordered with first contact at zero')
    lines.extend([f"    constant RUN_DURATION({run['DURATION']})",
                  f"    constant RUN_STEP_LEFT({run['RUN_STEP_LEFT']})",
                  f"    constant RUN_STEP_RIGHT({run['RUN_STEP_RIGHT']})",
                  f"    Moveset.WAIT({run['RUN_STEP_RIGHT']})", '    Moveset.SFX(0x006A)',
                  '    dw 0x94000000', '    Moveset.GO_TO(run_cycle)', '}', ''])
    return '\n'.join(lines).encode('ascii')
