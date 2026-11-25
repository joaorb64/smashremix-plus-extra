"""Generate native Blitz events from 60 FPS saved Action pose markers.

Pose markers own timing; this module owns contact tuning. Build this resource
and the corresponding FigaTree tracks atomically so their windows cannot drift.
"""
from __future__ import annotations

import math

MELEE_ACTIONS = {'JAB1': 0xBE, 'JAB2': 0xBF, 'JAB3': 0xDC, 'DASH_ATTACK': 0xC0,
    'FTILT_HIGH': 0xC1, 'FTILT_MID_HIGH': 0xC2, 'FTILT': 0xC3,
    'FTILT_MID_LOW': 0xC4, 'FTILT_LOW': 0xC5, 'UTILT': 0xC7, 'DTILT': 0xC9,
    'FSMASH_HIGH': 0xCA, 'FSMASH_MID_HIGH': 0xCB, 'FSMASH': 0xCC,
    'FSMASH_MID_LOW': 0xCD, 'FSMASH_LOW': 0xCE,
    'USMASH': 0xCF, 'DSMASH': 0xD0, 'NAIR': 0xD1, 'FAIR': 0xD2,
    'BAIR': 0xD3, 'UAIR': 0xD4, 'DAIR': 0xD5,
    **{f'LANDING_AIR_{s}': 0xD6 + i for i, s in enumerate('NFBUD')},
    'GETUP_ATTACK_D': 0x4F, 'GETUP_ATTACK_U': 0x50,
    'LEDGE_ATTACK_QUICK_1': 0x5C, 'LEDGE_ATTACK_QUICK_2': 0x5D,
    'LEDGE_ATTACK_SLOW_1': 0x5E, 'LEDGE_ATTACK_SLOW_2': 0x5F}
JOINTS = {'hand.L': 10, 'hand.R': 16, 'head': 12, 'spine': 6,
          'pelvis': 5, 'foot.L': 23, 'foot.R': 28, 'root': 4}
HIT_BONES = {'JAB1': 'hand.L', 'JAB2': 'hand.L', 'JAB3': 'spine',
             'DASH_ATTACK': 'spine', 'UTILT': 'hand.R', 'DTILT': 'hand.R',
             'USMASH': 'hand.R', 'DSMASH': 'pelvis', 'NAIR': 'spine',
             'FAIR': 'spine', 'BAIR': 'hand.L', 'UAIR': 'hand.R', 'DAIR': 'pelvis'}
SPECIAL_MARKERS = {'NSP': ('BALL_SHOW', 'BALL_RELEASE', 'BALL_HIDE'),
                   'USP': ('LAUNCH', 'HIT_1_ON', 'HIT_1_OFF'),
                   'DSP': ('LAUNCH', 'HIT_1_ON', 'HIT_1_OFF', 'BRAKE')}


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
        raise ValueError('Move markers must be a dictionary')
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
        raise ValueError('Hit windows require inclusive-on/exclusive-off ordering')
    if 'CHAIN_OPEN' in found and found['CHAIN_OPEN'] < found['HIT_1_OFF']:
        raise ValueError('Jab continuation must follow hitbox clear')
    if 'LANDING_ON' in found and not (
            found['LANDING_ON'] <= found['HIT_1_ON'] < found['HIT_1_OFF'] <= found['LANDING_OFF']):
        raise ValueError('Aerial landing window must contain the attack window')
    return found


def hit_command(slot: str, *, bone: str | None = None, index: int = 0,
                offset: tuple[int, int, int] = (0, 0, 0), radius: int | None = None) -> str:
    smash = 'SMASH' in slot
    damage = {'JAB1': 5, 'JAB2': 4, 'JAB3': 7, 'DASH_ATTACK': 11, 'DAIR': 13}.get(slot, 15 if smash else 9)
    angle = 80 if slot in ('UTILT', 'USMASH', 'UAIR') else 270 if slot == 'DAIR' else 361
    bone = bone or HIT_BONES.get(slot, 'hand.R')
    radius = radius or (105 if smash else 85)
    x, y, z = offset
    return (f'Moveset.HITBOX({JOINTS[bone]}, {index}, 0, {x}, {y}, {z}, {radius}, '
            f'1, 1, {damage}, 0, 0, 1, {35 if smash else 25}, 0, '
            f'{90 if smash else 75}, {angle}, 0, {2 if smash else 1})')


def _events(lines: list[str], events: list[tuple[int, int, str]]) -> None:
    frame = 0
    for tick, _, command in sorted(events):
        if tick > frame:
            lines.append(f'    Moveset.WAIT({tick - frame})')
        lines.append('    ' + command)
        frame = tick
    lines.append('    Moveset.END()')


def build_move_data(animation_reports: dict, model_report: dict) -> bytes:
    from pathlib import Path
    from scripts.blitz_humanoid.profile import load_profile
    profile = load_profile(Path(__file__).resolve().parents[2] / 'extra_characters/Blitz/profile.json')
    ids = {joint['name']: joint['engine_id'] for joint in profile['joints']}
    if any(ids.get(name) != value for name, value in JOINTS.items()):
        raise ValueError('Contact joints differ from the verified native skeleton')
    lines = ['// Generated from Blitz Actions; do not edit.', 'scope BlitzMovesData {',
             '    align(4)', '    empty_moveset:', '    Moveset.END()']
    if 'RUN' in animation_reports:
        run = schedule(animation_reports['RUN'], ('RUN_STEP_LEFT', 'RUN_STEP_RIGHT'))
        if not run['RUN_STEP_LEFT'] == 0 < run['RUN_STEP_RIGHT']:
            raise ValueError('Run contacts must start at zero and alternate in order')
        lines.extend([f'    constant {"RUN_DURATION" if name == "DURATION" else name}({tick})' for name, tick in run.items()])
        lines.extend(['    RUN_moveset:', '    Moveset.SLOPE_CONTOUR(3)', '    run_cycle:',
                      '    Moveset.SFX(0x006A)', f"    Moveset.WAIT({run['RUN_STEP_RIGHT']})",
                      '    Moveset.SFX(0x006A)', '    dw 0x94000000', '    Moveset.GO_TO(run_cycle)'])
    if 'DASH_ATTACK' in animation_reports:
        dash = schedule(animation_reports['DASH_ATTACK'], ('HIT_1_ON', 'HIT_1_OFF'))
        lines += [f"    constant DASH_ATTACK_HIT_1_ON({dash['HIT_1_ON']})",
                  f"    constant DASH_ATTACK_HIT_1_OFF({dash['HIT_1_OFF']})",
                  '    align(4)', '    dash_charge_speed:', '    float32 58.0']
    for slot in MELEE_ACTIONS:
        if slot not in animation_reports:
            continue
        lines.extend(['    align(4)', f'    {slot}_moveset:', '    Moveset.END_HITBOXES()'])
        if slot.startswith('LANDING_') or slot in ('LEDGE_ATTACK_QUICK_1', 'LEDGE_ATTACK_SLOW_1'):
            lines.append('    Moveset.END()')
            continue
        names = ['HIT_1_ON', 'HIT_1_OFF']
        if slot in ('JAB1', 'JAB2'):
            names.append('CHAIN_OPEN')
        if slot in ('NAIR', 'FAIR', 'BAIR', 'UAIR', 'DAIR'):
            names += ['LANDING_ON', 'LANDING_OFF']
        timing = schedule(animation_reports[slot], tuple(names))
        events = [(timing['HIT_1_ON'], 1, 'Moveset.SFX(0x002B)'),
                  (timing['HIT_1_ON'], 2, hit_command(slot)),
                  (timing['HIT_1_OFF'], 0, 'Moveset.END_HITBOXES()')]
        # A low root-owned contact follows the planted forward palm/shoulder.
        # Native coordinates rotate with facing. Shared group zero prevents a
        # tall and short contact from striking the same victim twice.
        if slot == 'JAB1' or slot == 'DASH_ATTACK' or slot.startswith(('FTILT', 'FSMASH')):
            events.append((timing['HIT_1_ON'], 3,
                hit_command(slot, bone='root', index=1, offset=(0, 170, 180), radius=100)))
        if slot == 'NAIR':
            events.append((timing['HIT_1_ON'], 3, hit_command(slot, bone='hand.L', index=1)))
        if slot.startswith('GETUP_ATTACK'):
            events += [(timing['HIT_1_ON'], 3, hit_command(slot, bone='root', index=1,
                                                         offset=(0, 120, -150), radius=115)),
                       (timing['HIT_1_ON'], 4, hit_command(slot, bone='root', index=2,
                                                         offset=(0, 120, 150), radius=115))]
        if 'CHAIN_OPEN' in timing:
            events.append((timing['CHAIN_OPEN'], 1, 'Moveset.SET_FLAG(1)'))
        if 'LANDING_ON' in timing:
            events += [(timing['LANDING_ON'], 1, 'dw 0x58000001'),
                       (timing['LANDING_OFF'], 1, 'dw 0x58000000')]
        _events(lines, events)
    for slot in ('THROW_F', 'THROW_B'):
        if slot not in animation_reports:
            continue
        timing = schedule(animation_reports[slot], ('THROW_RELEASE',))
        lines.extend(['    align(4)', f'    {slot}_hit_data:',
                      f'    dw 0x34, 11, {45 if slot == "THROW_F" else 135}, 75, 0, 55, 0',
                      f'    {slot}_moveset:', f'    Moveset.THROW_DATA({slot}_hit_data)',
                      f"    Moveset.WAIT({timing['THROW_RELEASE']})",
                      '    dw 0x5C000002', '    Moveset.END()'])
    if 'CATCH' in animation_reports:
        grab = schedule(animation_reports['CATCH'], ('GRAB_ON', 'GRAB_OFF'))
        if grab['GRAB_ON'] >= grab['GRAB_OFF']:
            raise ValueError('Grab activation must precede its clear marker')
        lines += ['    align(4)', '    grab_release_data:',
                  '    dw 0x34, 6, 361, 100, 0, 30, 0',
                  '    CATCH_moveset:', '    Moveset.END_HITBOXES()',
                  '    Moveset.THROW_DATA(grab_release_data)']
        # The native Grab status routes this attack through its capture
        # callback. Angle281/ground-only is the native catch contact ABI.
        _events(lines, [(grab['GRAB_ON'], 1, 'Moveset.HITBOX(16, 0, 0, 0, 0, 0, 130, 1, 0, 1, 0, 0, 1, 0, 0, 100, 281, 0, 1)'),
                        (grab['GRAB_ON'], 2, 'Moveset.HITBOX(4, 1, 0, 0, 160, 160, 110, 1, 0, 1, 0, 0, 1, 0, 0, 100, 281, 0, 1)'),
                        (grab['GRAB_OFF'], 0, 'Moveset.END_HITBOXES()')])
    if any(f'{family}_{suffix}' in animation_reports for family in SPECIAL_MARKERS for suffix in ('GROUND', 'AIR')):
        schedules = {}
        for family, names in SPECIAL_MARKERS.items():
            ground, air = (schedule(animation_reports[f'{family}_{s}'], names) for s in ('GROUND', 'AIR'))
            if ground != air:
                raise ValueError(f'{family} ground and air event timelines must agree')
            schedules[family] = ground
        n, u, d = (schedules[k] for k in ('NSP', 'USP', 'DSP'))
        if not n['BALL_SHOW'] < n['BALL_RELEASE'] <= n['BALL_HIDE']:
            raise ValueError('Football show/release/hide markers must be ordered')
        if not u['LAUNCH'] <= u['HIT_1_ON'] < u['HIT_1_OFF']:
            raise ValueError('Pass-catching launch must precede its attack')
        if not d['LAUNCH'] <= d['HIT_1_ON'] < d['HIT_1_OFF'] <= d['BRAKE']:
            raise ValueError('Spear impulse/contact/braking markers must be ordered')
        for family, timing in schedules.items():
            lines += [f'    constant {family}_{name}({tick})' for name, tick in timing.items()]
        grip = model_report.get('variants', {}).get('football', {}).get('grip', [0, 0, 0])
        if len(grip) != 3 or any(type(v) not in (int, float) or not math.isfinite(v) for v in grip):
            raise ValueError('Football requires a finite hand-local grip point')
        lines += ['    align(4)', '    launch_velocity:', '    float32 16.0, 79.12',
                  '    tackle_velocity:', '    float32 76.0, -8.0',
                  '    fall_drift:', '    float32 0.65', '    landing_speed:', '    float32 0.5',
                  '    constant USP_LAUNCH_SFX(0x005E)', '    constant USP_CATCH_SFX(0x003C)',
                  '    constant USP_CATCH_FX_STRENGTH(18)',
                  '    constant BALL_LIFETIME(48)', '    ball_speed:', '    float32 140.0',
                  '    ball_initial_y:', '    float32 -8.0',
                  '    ball_gravity:', '    float32 0.45, 150.0',
                  '    ball_spin_step:', f'    float32 {math.pi / 7:.12f}',
                  '    ball_grip:', '    float32 ' + ', '.join(str(float(v)) for v in grip),
                  '    NSP_moveset:', '    Moveset.END_HITBOXES()', '    Moveset.END()',
                  '    USP_moveset:', '    Moveset.END_HITBOXES()']
        _events(lines, [(u['HIT_1_ON'], 2, 'Moveset.HITBOX(6, 0, 0, 0, 0, 0, 115, 1, 1, 11, 0, 0, 1, 40, 0, 80, 78, 0, 2)'),
                       (u['HIT_1_ON'], 3, 'Moveset.HITBOX(16, 1, 0, 0, 0, 0, 95, 1, 1, 11, 0, 0, 1, 40, 0, 80, 78, 0, 2)'),
                       (u['HIT_1_OFF'], 0, 'Moveset.END_HITBOXES()')])
        lines += ['    DSP_moveset:', '    Moveset.END_HITBOXES()']
        _events(lines, [(d['HIT_1_ON'], 1, 'Moveset.SFX(0x002B)'),
                       (d['HIT_1_ON'], 2, 'Moveset.HITBOX(6, 0, 0, 0, 0, 0, 120, 1, 1, 14, 0, 0, 1, 45, 0, 85, 35, 0, 2)'),
                       (d['HIT_1_ON'], 3, 'Moveset.HITBOX(4, 1, 0, 0, 140, 210, 120, 1, 1, 14, 0, 0, 1, 45, 0, 85, 35, 0, 2)'),
                       (d['HIT_1_OFF'], 0, 'Moveset.END_HITBOXES()')])
    return ('\n'.join([*lines, '}', ''])).encode('ascii')


def write_authoring_inventories(package=None):
    """Regenerate readable design reports; runtime never reads these reports."""
    import json
    from pathlib import Path
    from scripts.blitz.bindings import MELEE_SLOTS, SPECIAL_SLOTS
    from scripts.blitz.create_actions import TIMELINES, source_for
    package = Path(package) if package else Path(__file__).resolve().parents[2] / 'extra_characters/Blitz'
    actions = dict(MELEE_ACTIONS, CATCH=0xA6, THROW_F=0xA9, THROW_B=0xAA,
                   NSP_GROUND=0xE4, NSP_AIR=0xE5, DSP_GROUND=0xE6, DSP_AIR=0xE7,
                   USP_GROUND=0xEB, USP_AIR=0xEE, FALL_SPECIAL=0x3A, LANDING_SPECIAL=0x3B)
    for name, slots in (('melee.json', MELEE_SLOTS), ('specials.json', SPECIAL_SLOTS)):
        value = dict(schema='blitz-generated-move-inventory-v1', generated_report_only=True,
            regenerate='python -m scripts.blitz.moves --write-inventories',
            authority='Saved Blender Action markers own timing; scripts/blitz/moves.py owns native contact and physics tuning. This file is an authoring inventory, not an editable input.',
            moves={slot: dict(action='BLITZ_' + slot, native_action=hex(actions[slot]),
                source_action='SOURCE_' + source_for(slot),
                authoring_duration_ticks=TIMELINES[slot][0], authoring_markers=TIMELINES[slot][1])
                for slot in slots})
        (package / name).write_text(json.dumps(value, indent=2) + '\n')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write-inventories', action='store_true')
    args = parser.parse_args()
    if args.write_inventories:
        write_authoring_inventories()
