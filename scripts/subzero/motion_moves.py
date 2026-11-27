"""Parameter-only own seven-motion bindings; keep every native callback/event."""
import json
from scripts.subzero.motion_data import SLOTS


def move_data(clips, author):
    if set(author['motion_tuning']) != set(SLOTS):
        raise ValueError('All seven measured motion bindings are required')
    lines = ['// Original guarded Sub-Zero acting; native physics/input/events retained.',
             '// -1 preserves actual inherited footstep/Turn command pointers.',
             '// Ordinary flag1: body4..28 plus constant unused compatibility29; no TransN.']
    for slot in SLOTS:
        row, clip = author['motion_tuning'][slot], clips[slot]['report']
        if clip['duration_ticks'] != row['duration_ticks'] or clip['loop'] != row['loop'] or clip['pointer_count'] != 26:
            raise ValueError('Actual own native motion tree/clock differs: ' + slot)
        if row['flags'] != 0 or row['native_command_override'] != -1 or not row['native_callbacks_unchanged']:
            raise ValueError('Keep inherited native movement events and callbacks: ' + slot)
        lines.append(f"Character.edit_action_parameters(SUBZERO,0x{row['action']:02X},File.SUBZERO_ANIM_{slot},-1,0x00000001)")
    return ('\n'.join(lines) + '\n').encode('ascii')


def expected_main(reference):
    text = reference['main.asm'].replace('\r\n', '\n')
    anchor, added = 'include "./dash_data.asm"', 'include "./motions_data.asm"'
    if text.count(anchor) != 1 or added in text:
        raise ValueError('Use the exact qualified64-file dash baseline main')
    return text.replace(anchor, anchor + '\n' + added)


def expected_bindings(reference, author):
    result = json.loads(reference['animation_sources.json'])
    if any(slot in result for slot in SLOTS):
        raise ValueError('Do not overwrite an already accepted owned ground motion')
    result.update({slot: dict(action=author['motion_tuning'][slot]['action_name'],
                              loop=author['motion_tuning'][slot]['loop']) for slot in SLOTS})
    result['_status'] = ('Forty-three owned clips; original guarded ninja ground acting, measured native '
                         'clocks/speeds/callbacks/events retained; exact original idle/36 clips and '
                         'blue MK4 body/Freeze/voice; live gameplay acceptance pending.')
    return result
