"""Original finite basketball checks fitted to the accepted V5 hand clouds.

The contact windows come from the new saved source, not inherited kick events.
Damage/KB are reversible first-pass defaults; no source-game tuning is claimed.
"""
import math

from scripts.rodman.tilt_data import TILTS

TUNING = {
    'FTILT_HIGH': dict(damage=7, angle=60, base=28, scaling=70),
    'FTILT': dict(damage=7, angle=45, base=28, scaling=70),
    'FTILT_LOW': dict(damage=7, angle=30, base=28, scaling=70),
    'UP_TILT': dict(damage=8, angle=85, base=35, scaling=70),
}


def move_data(audit):
    if (not audit['pass_all'] or (audit['quarter_rows'], audit['hurt_rows_count'], audit['join_rows']) != (524, 5764, 12)
            or audit['maximum_TOTAL'] > 2 or audit['maximum_motion'] > 2
            or audit['maximum_source_shoulder_gap'] > .05 or audit['maximum_native_shoulder_gap'] > 2
            or audit['maximum_absolute_sole'] > 2 or audit['maximum_sole_delta'] > 2):
        raise ValueError('Actual unchanged full524 world/ground/contact bounds required')
    size = audit['default_size_applied_once']
    if not 1.04999 < size < 1.05001:
        raise ValueError('Actual Rodman default Size must be applied once')
    rows = audit['active_hand_surface_rows']
    expected = [(slot, q / 4, side) for slot, row in TILTS.items()
                for q in range(row['markers']['HIT_ON'] * 4, row['markers']['HIT_OFF'] * 4)
                for side in row['sides']]
    if [(r['slot'], r['tick'], r['side']) for r in rows] != expected or len(rows) != 96:
        raise ValueError('All96 actual same-source hand/contact quarter rows required')
    lines = ['// Original finite open-hand basketball checks; no Hangtime motion/tuning claim.',
             '// Ordinary flags0/shared group0; no ready/chain, projectile, armor or new input.',
             'scope RodmanTiltData {']
    contacts = {}
    for slot, row in TILTS.items():
        on, off = row['markers']['HIT_ON'], row['markers']['HIT_OFF']
        lines += ['    ' + slot.lower() + ':', '    Moveset.END_HITBOXES()']
        if slot.startswith('FTILT'):
            lines += ['    dw 0xBC000002 // retained original forward-tilt slope-contour command']
        lines += ['    Moveset.WAIT(%d)' % on]
        contacts[slot] = []
        for index, side in enumerate(row['sides']):
            samples = [r for r in rows if r['slot'] == slot and r['side'] == side]
            joint = 10 if side == 'L' else 16
            centers = [r['actual_native_local_center'] for r in samples]
            if any(r['actual_engine_joint'] != joint for r in samples) or any(c != centers[0] for c in centers):
                raise ValueError('Actual hand joint or stable local center changed')
            center = list(map(round, centers[0]))
            measured = max(r['actual_native_local_surface_radius'] + math.dist(center, r['actual_native_local_center']) for r in samples)
            radius = math.ceil(measured * size) + 4
            if not 0 < radius <= 255:
                raise ValueError('Actual hand cloud exceeds packed native radius')
            box = dict(joint=joint, index=index, group=0, side=side, center=center, radius=radius,
                       measured_unscaled_surface_and_rounding_radius=measured, default_Size_applied_once=size,
                       minimum_default_radial_margin=radius - measured * size, **TUNING[slot])
            contacts[slot].append(box)
            lines += ['    Moveset.HITBOX(%d,%d,0,%d,%d,%d,%d,1,1,%d,0,0,1,%d,0,%d,%d,0,1)' %
                      (joint, index, *center, radius, box['damage'], box['base'], box['scaling'], box['angle'])]
        lines += ['    Moveset.WAIT(%d)' % (off - on), '    Moveset.END_HITBOXES()',
                  '    Moveset.WAIT(%d)' % (row['duration'] - off), '    Moveset.END()']
    lines += ['}', '']
    return '\n'.join(lines).encode('ascii'), contacts


def integration_source():
    lines = ['// Original finite basketball-melee A tilts; native callbacks/input remain unchanged.',
             'include "./tilt_data.asm"']
    for slot, row in TILTS.items():
        for action in row['native_actions']:
            lines.append('Character.edit_action_parameters(RODMAN,0x%X,File.RODMAN_ANIM_%s,RodmanTiltData.%s,0x0)' %
                         (action, slot, slot.lower()))
    return ('\n'.join(lines) + '\n').encode('ascii')
