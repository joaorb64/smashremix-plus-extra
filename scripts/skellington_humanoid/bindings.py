"""Skellington's explicit animation slots and generated outputs."""
from __future__ import annotations

import json
import math
from pathlib import Path

SLOTS = (
    'IDLE', 'TAUNT', 'WALK', 'RUN', 'DASH', 'RUN_BRAKE', 'TURN', 'TURN_RUN',
    'JUMP_SQUAT', 'JUMP', 'JUMP_BACK', 'JUMP_AERIAL', 'JUMP_AERIAL_BACK', 'FALL', 'LANDING',
    'NSP_GROUND', 'NSP_AIR', 'USP_GROUND', 'USP_AIR', 'DSP_GROUND', 'DSP_AIR', 'THROW_F',
    'JAB1', 'JAB2', 'JAB3', 'DASH_ATTACK', 'FTILT_HIGH', 'FTILT_MID_HIGH', 'FTILT',
    'FTILT_MID_LOW', 'FTILT_LOW', 'UTILT', 'DTILT', 'FSMASH_HIGH', 'FSMASH', 'FSMASH_LOW',
    'USMASH', 'DSMASH', 'NAIR', 'FAIR', 'BAIR', 'UAIR', 'DAIR', 'LANDING_AIR_N',
    'LANDING_AIR_F', 'LANDING_AIR_B', 'LANDING_AIR_U', 'LANDING_AIR_D',
    'FALL_SPECIAL', 'LANDING_SPECIAL', 'ENTRY', 'CSS', 'VICTORY', 'CLAP',
    'CROUCH', 'CROUCH_IDLE', 'CROUCH_END', 'SHIELD_ON', 'SHIELD',
    'SHIELD_OFF', 'SHIELD_STUN', 'ROLL_F', 'ROLL_B',
)
ANIMATION_SLOTS = {slot: slot in {'IDLE', 'WALK', 'RUN', 'FALL_SPECIAL',
                                'CSS', 'CLAP', 'CROUCH_IDLE', 'SHIELD'} for slot in SLOTS}
OUTPUTS = ('main.bin', 'character.bin', *(f'animations/{slot}.bin' for slot in SLOTS),
           'shield_pose.bin', 'model_data.asm', 'moves_data.asm')
TIMING_FIELDS = {'start', 'end', 'duration_ticks'}
EVENT_SLOTS = {'NSP_GROUND', 'NSP_AIR', 'USP_GROUND', 'USP_AIR', 'DSP_GROUND', 'DSP_AIR', 'THROW_F'}


def load_bindings(path: Path) -> dict:
    bindings = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(bindings, dict) or set(bindings) != set(ANIMATION_SLOTS):
        raise ValueError('Skellington requires exactly ' + ', '.join(SLOTS) + ' source bindings')
    for slot, loop in ANIMATION_SLOTS.items():
        binding = bindings[slot]
        if (not isinstance(binding, dict) or not {'action', 'loop'} <= set(binding)
                or set(binding) - {'action', 'loop'} - TIMING_FIELDS):
            raise ValueError(f'{slot} requires action and loop, with optional start/end/duration_ticks')
        if not isinstance(binding['action'], str) or not binding['action'].strip():
            raise ValueError(f'{slot} must name a Blender Action')
        if type(binding['loop']) is not bool or binding['loop'] != loop:
            raise ValueError(f'{slot} must {"loop" if loop else "be a one-shot"}')
        if ('start' in binding) != ('end' in binding):
            raise ValueError(f'{slot} source ranges require both start and end')
        for field in ('start', 'end'):
            if field in binding and (type(binding[field]) not in (int, float) or not math.isfinite(binding[field])):
                raise ValueError(f'{slot} {field} must be finite')
        if 'start' in binding and binding['end'] <= binding['start']:
            raise ValueError(f'{slot} source end must be after source start')
        if 'duration_ticks' in binding and (type(binding['duration_ticks']) is not int or not 1 <= binding['duration_ticks'] <= 65535):
            raise ValueError(f'{slot} duration_ticks must be a positive native tick count')
        if slot in EVENT_SLOTS and TIMING_FIELDS & set(binding):
            raise ValueError(f'{slot} event timeline cannot be cropped or retimed')
    return {slot: bindings[slot] for slot in SLOTS}


def build_model_data(profile: dict, report: dict) -> bytes:
    """Expose generated offsets; runtime never guesses Blender geometry layout."""
    joints = {joint['name']: joint for joint in profile['joints']}
    constants = {
        'HEAD_DISPLAY': report['normal_head_display'],
        'RIGHT_HAND_DISPLAY': report['normal_hand_display'],
        'HELD_HEAD_DISPLAY': report['held_head_display'],
        'SCARE_HEAD_DISPLAY': report['scare_head_display'],
        'EMPTY_DISPLAY': report['empty_display'],
        'HEAD_STRUCT_OFFSET': 0x8E8 + 4 * joints['head']['engine_id'],
        'HAND_STRUCT_OFFSET': 0x8E8 + 4 * joints['hand.R']['engine_id'],
        'HEAD_JOINT': joints['head']['engine_id'],
        'HAND_JOINT': joints['hand.R']['engine_id'],
        'HEAD_PROJECTILE_ATTRIBUTES': report['head_projectile_attributes'],
        'PROJECTILE_HEAD_DISPLAY': report['projectile_head_display'],
        'PROJECTILE_HEAD_MATRIX': report['projectile_translation_matrix'],
    }
    if any(type(value) is not int or value < 0 for value in constants.values()):
        raise ValueError('Skellington requires the normal/held/scary head and projectile displays')
    if set(report['variants']) != {'held_head', 'scare_head'}:
        raise ValueError('Skellington requires exactly held_head and scare_head alternatives')
    lines = ['// Generated from the authored model; do not edit.', 'scope SkellingtonModelData {']
    lines.extend(f'    constant {name}(0x{value:X})' for name, value in constants.items())
    return ('\n'.join([*lines, '}', ''])).encode('ascii')
