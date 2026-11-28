"""Draft original crouch/tilt binding and physical events from strict hand proof.

No installed package mutation. The caller must first supply the accepted exact
saved-source/packed visual review and a passed complete geometry audit. Existing
SPD/lariat gameplay and all ordinary native callbacks remain unchanged.
"""
import math
from scripts.zangief.crouch_data import CROUCH
from scripts.zangief.tilt_data import TILTS

# Reversible first-pass Smash tuning, not claimed extracted Street Fighter data.
TUNING = {
    'TILT_F_HIGH': dict(damage=10, angle=65, base=35, growth=75),
    'TILT_F': dict(damage=10, angle=45, base=35, growth=75),
    'TILT_F_LOW': dict(damage=10, angle=30, base=35, growth=75),
    'TILT_U': dict(damage=12, angle=85, base=40, growth=80),
    'TILT_D': dict(damage=9, angle=35, base=30, growth=75),
}


def hand_spheres(audit, visual):
    """Keep every active quarter's real native hand vertex inside its sphere."""
    if not audit.get('pass_all') or (audit.get('quarter_rows'), audit.get('hurt_rows_count'), audit.get('join_rows')) != (649, 7139, 10):
        raise ValueError('Complete passed exact649 source/native audit required')
    if not visual.get('accepted_for_native_ground_kit') or visual.get('source_sha256') != audit['source_sha256']:
        raise ValueError('Exact same-source full source/packed visual acceptance required')
    rows = audit['active_hand_surface_rows']
    size = audit['default_size_applied_once']
    if not math.isfinite(size) or not 0 < size < 10:
        raise ValueError('Measured actual actor default Size required')
    result = {}
    for slot, timing in TILTS.items():
        hands = ('L', 'R') if slot == 'TILT_U' else ('R',)
        result[slot] = []
        for index, side in enumerate(hands):
            selected = [r for r in rows if r['slot'] == slot and r['side'] == side]
            expected_ticks = [q/4 for q in range(timing['markers']['HIT_ON']*4, timing['markers']['HIT_OFF']*4)]
            if [r['tick'] for r in selected] != expected_ticks:
                raise ValueError('Every active quarter hand surface required: '+slot+side)
            centers = [r['provisional_native_local_surface_sphere_center'] for r in selected]
            if any(c != centers[0] for c in centers):
                raise ValueError('Rigid native local hand surface changed during the clip')
            center = [round(c) for c in centers[0]]
            shift = math.sqrt(sum((a-b)**2 for a, b in zip(center, centers[0])))
            # Joint-local offsets follow the real joint point API; script
            # radii include this actor's authored default Size exactly once.
            surface = max(r['actual_native_local_surface_radius'] for r in selected)
            radius = math.ceil((surface+shift)*size)+3
            joints = {r['actual_engine_joint'] for r in selected}
            if len(joints) != 1 or radius > 255 or radius <= 0:
                raise ValueError('Bounded actual engine-joint hand sphere required')
            result[slot].append(dict(joint=joints.pop(), index=index, group=0,
                                     offset=center, radius=radius,
                                     source_surface_rows=len(selected), side=side,
                                     default_size_applied_once=size,
                                     minimum_radial_padding=radius-(surface+shift)*size))
    return result


def move_data(audit, visual):
    spheres = hand_spheres(audit, visual)
    lines = ['// Generated original wrestling tilts; preserved native callbacks.',
             '// Reversible first-pass damage/KB; original source hand surfaces.',
             'scope ZangiefGroundKitData {']
    for slot, timing in TILTS.items():
        on, off = timing['markers']['HIT_ON'], timing['markers']['HIT_OFF']
        tuning = TUNING[slot]
        lines.extend(['    '+slot.lower()+':', '    Moveset.END_HITBOXES()', f'    Moveset.WAIT({on})'])
        for sphere in spheres[slot]:
            lines.append('    Moveset.HITBOX(%d,%d,0,%d,%d,%d,%d,1,1,%d,0,0,1,%d,0,%d,%d,0,1)' %
                         (sphere['joint'], sphere['index'], *sphere['offset'], sphere['radius'],
                          tuning['damage'], tuning['base'], tuning['growth'], tuning['angle']))
        lines.extend([f'    Moveset.WAIT({off-on})', '    Moveset.END_HITBOXES()', '    Moveset.END()'])
    lines.extend(['}', ''])
    return '\n'.join(lines).encode('ascii'), spheres


def integration_source():
    lines = ['// Owned original crouch and five wrestling tilts.', 'include "./tilt_data.asm"']
    for slot, row in CROUCH.items():
        lines.append('Character.edit_action_parameters(ZANGIEF, 0x%X, File.ZANGIEF_ANIM_%s, -1, 0x1)' % (row['native_action'], slot))
    for slot, row in TILTS.items():
        for action in row['native_actions']:
            lines.append('Character.edit_action_parameters(ZANGIEF, 0x%X, File.ZANGIEF_ANIM_%s, ZangiefGroundKitData.%s, 0x1)' % (action, slot, slot.lower()))
    return ('\n'.join(lines)+'\n').encode('ascii')
