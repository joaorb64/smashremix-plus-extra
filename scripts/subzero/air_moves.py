"""Unbound air parameter overlay: ten files, eleven measured native routes.

No input/physics/command/callback replacement. Hidden trees are serialized by
air_layout, never by OR-ing a flag onto an ordinary body pointer array.
"""
import json
from scripts.subzero.air_data import SLOTS
from scripts.subzero.air_layout import hidden_record


def move_data(clips, author, reference):
    if set(clips) != set(SLOTS) or set(author['motion_tuning']) != set(SLOTS):
        raise ValueError('Complete ten-clip air group required')
    lines = [
        '// Original Sub-Zero air acting; native physics/input/callbacks unchanged.',
        '// -1 retains actual original commands, including measured phase flags.',
        '// TransN/Root2 spans and mixed tree orders are validated independently.',
        '// Shared JumpSquat14/15 uses one body file; source3/4 takeoff hold.']
    actions = []
    for slot in SLOTS:
        row, report = author['motion_tuning'][slot], clips[slot]['report']
        original = reference['routes'][slot]
        root = hidden_record(slot, reference)
        if (report['duration_ticks'], report['loop'], report['pointer_count']) != (row['duration_ticks'], row['loop'], 26):
            raise ValueError('Measured air clock/body pointer contract differs: ' + slot)
        if row['original_native_flags'] != original['flags'] or row['native_flags'] != original['flags'] | 1:
            raise ValueError('Preserve original hidden-root bits and explicit owned low flag: ' + slot)
        if not row['original_native_callbacks_unchanged'] or not row['original_native_commands_unchanged'] or row['body_world_carry_baked']:
            raise ValueError('Do not replace native air callbacks/events or bake world carry')
        if bool(root) != bool(original['flags'] & 0xC0000000):
            raise ValueError('Actual inherited mixed-root layout differs: ' + slot)
        expected_actions = [original['action']]
        if slot == 'JUMP_SQUAT':
            alias = reference['routes']['SHIELD_JUMP_SQUAT']
            if alias['sha256'] != original['sha256'] or alias['flags'] != original['flags']:
                raise ValueError('Actual shared squat alias differs')
            expected_actions.append(alias['action'])
        if row['native_actions'] != expected_actions:
            raise ValueError('Measured native action slots differ: ' + slot)
        for action in expected_actions:
            lines.append(f'Character.edit_action_parameters(SUBZERO,0x{action:02X},File.SUBZERO_ANIM_{slot},-1,0x{row["native_flags"]:08X})')
            actions.append(action)
    if len(actions) != 11 or len(set(actions)) != 11:
        raise ValueError('Exactly eleven distinct measured air routes required')
    return ('\n'.join(lines) + '\n').encode('ascii')


def expected_main(reference):
    text = reference['main.asm'].replace('\r\n', '\n')
    anchor, added = 'include "./motions_data.asm"', 'include "./air_data.asm"'
    if text.count(anchor) != 1 or added in text:
        raise ValueError('Exact qualified72 ground-motion main required')
    return text.replace(anchor, anchor + '\n' + added)


def expected_bindings(reference, author):
    result = json.loads(reference['animation_sources.json'])
    if sum(isinstance(v, dict) and 'action' in v for v in result.values()) != 43 or any(s in result for s in SLOTS):
        raise ValueError('Preserve exact old43 bindings without an existing air overlay')
    result.update({slot: dict(action=author['motion_tuning'][slot]['action_name'],
                              loop=author['motion_tuning'][slot]['loop']) for slot in SLOTS})
    result['_status'] = ('Fifty-three owned clips; original physical ninja ground/air acting, measured '
                         'native clocks/root spans/callbacks/events/physics retained; all original43 '
                         'clips, blue MK4 body/Freeze/voice preserved; live gameplay acceptance pending.')
    return result
