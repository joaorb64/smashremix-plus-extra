"""Phase-aware saved Action inventory for Blitz's native 26-joint package."""
from __future__ import annotations

import json
import math
from pathlib import Path

PHASE1_SLOTS = ('IDLE', 'WALK', 'RUN', 'JUMP_SQUAT', 'JUMP', 'JUMP_BACK',
                'JUMP_AERIAL', 'JUMP_AERIAL_BACK', 'FALL', 'LANDING')
MELEE_SLOTS = ('JAB1', 'JAB2', 'JAB3', 'DASH_ATTACK', 'FTILT_HIGH',
               'FTILT_MID_HIGH', 'FTILT', 'FTILT_MID_LOW', 'FTILT_LOW',
               'UTILT', 'DTILT', 'FSMASH_HIGH', 'FSMASH_MID_HIGH', 'FSMASH', 'FSMASH_MID_LOW', 'FSMASH_LOW',
               'USMASH', 'DSMASH', 'NAIR', 'FAIR', 'BAIR', 'UAIR', 'DAIR',
               'LANDING_AIR_N', 'LANDING_AIR_F', 'LANDING_AIR_B',
               'LANDING_AIR_U', 'LANDING_AIR_D', 'THROW_F', 'THROW_B', 'CATCH',
               'GETUP_ATTACK_D', 'GETUP_ATTACK_U', 'LEDGE_ATTACK_QUICK_1',
               'LEDGE_ATTACK_QUICK_2', 'LEDGE_ATTACK_SLOW_1', 'LEDGE_ATTACK_SLOW_2')
SPECIAL_SLOTS = ('NSP_GROUND', 'NSP_AIR', 'USP_GROUND', 'USP_AIR',
                 'DSP_GROUND', 'DSP_AIR', 'FALL_SPECIAL', 'LANDING_SPECIAL')
SUPPORT_SLOTS = ('TAUNT', 'DASH', 'RUN_BRAKE', 'TURN', 'TURN_RUN', 'ENTRY',
                 'CSS', 'VICTORY', 'CLAP', 'CROUCH', 'CROUCH_IDLE', 'CROUCH_END',
                 'SHIELD_ON', 'SHIELD', 'SHIELD_OFF', 'SHIELD_STUN', 'ROLL_F', 'ROLL_B')
SLOTS = (*PHASE1_SLOTS, *MELEE_SLOTS, *SPECIAL_SLOTS, *SUPPORT_SLOTS)
LOOPS = {'IDLE', 'WALK', 'RUN', 'FALL_SPECIAL', 'CSS', 'CLAP', 'CROUCH_IDLE', 'SHIELD'}
ANIMATION_SLOTS = {slot: slot in LOOPS for slot in SLOTS}
OUTPUTS = ('main.bin', 'character.bin', 'model_data.asm', 'moves_data.asm',
           'main_reqlist.txt', 'uniforms.bin', 'uniforms_reqlist.txt', 'uniform_data.asm', 'uniforms.json')
TIMING_FIELDS = {'start', 'end', 'duration_ticks'}
EVENT_SLOTS = {*MELEE_SLOTS, *SPECIAL_SLOTS} - {'FALL_SPECIAL', 'LANDING_SPECIAL'}


def output_files(bindings: dict) -> tuple[str, ...]:
    return (*OUTPUTS, *(f'animations/{slot}.bin' for slot in SLOTS if slot in bindings),
            *(('shield_pose.bin',) if 'SHIELD' in bindings else ()))


def load_bindings(path: Path) -> dict:
    bindings = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(bindings, dict) or set(bindings) - set(SLOTS):
        raise ValueError('Blitz bindings contain an unknown Action slot')
    if not set(PHASE1_SLOTS) <= set(bindings):
        raise ValueError('Blitz requires every Phase 1 locomotion binding')
    for group, label in ((MELEE_SLOTS, 'melee'), (SPECIAL_SLOTS, 'special')):
        present = set(group) & set(bindings)
        if present and present != set(group):
            raise ValueError(f'Blitz {label} bindings must be installed together')
    for slot, binding in bindings.items():
        if (not isinstance(binding, dict) or not {'action', 'loop'} <= set(binding)
                or set(binding) - {'action', 'loop'} - TIMING_FIELDS):
            raise ValueError(f'{slot} requires action/loop and optional source timing')
        if not isinstance(binding['action'], str) or not binding['action'].strip():
            raise ValueError(f'{slot} must name a saved Blender Action')
        if type(binding['loop']) is not bool or binding['loop'] != ANIMATION_SLOTS[slot]:
            raise ValueError(f'{slot} has incorrect loop semantics')
        if ('start' in binding) != ('end' in binding):
            raise ValueError(f'{slot} needs both source endpoints')
        if any(type(binding[k]) not in (int, float) or not math.isfinite(binding[k])
               for k in ('start', 'end') if k in binding):
            raise ValueError(f'{slot} source range must be finite')
        if 'start' in binding and binding['end'] <= binding['start']:
            raise ValueError(f'{slot} source end must follow source start')
        if 'duration_ticks' in binding and (type(binding['duration_ticks']) is not int
                                           or not 1 <= binding['duration_ticks'] <= 65535):
            raise ValueError(f'{slot} duration must be an integer native tick count')
        if slot in EVENT_SLOTS and TIMING_FIELDS & set(binding):
            raise ValueError(f'{slot} events cannot be cropped or retimed independently')
    return {slot: bindings[slot] for slot in SLOTS if slot in bindings}


def build_model_data(profile: dict, report: dict) -> bytes:
    """Expose only offsets produced by the model serializer, never guesses."""
    joints = {j['name']: j for j in profile['joints']}
    constants = {'HAND_JOINT': joints['hand.R']['engine_id'],
                 'HAND_STRUCT_OFFSET': 0x8E8 + 4 * joints['hand.R']['engine_id'],
                 'LEFT_HAND_STRUCT_OFFSET': 0x8E8 + 4 * joints['hand.L']['engine_id']}
    fields = {'FOOTBALL_PROJECTILE_ATTRIBUTES': 'football_projectile_attributes',
              'HELD_FOOTBALL_DISPLAY': 'held_football_display',
              'PROJECTILE_FOOTBALL_DISPLAY': 'projectile_football_display',
              'RIGHT_HAND_DISPLAY': 'normal_hand_display', 'EMPTY_DISPLAY': 'empty_display'}
    football_fields = {'football_projectile_attributes', 'held_football_display', 'projectile_football_display'}
    if any(report.get(field) is not None for field in football_fields):
        if any(report.get(field) is None for field in fields.values()):
            raise ValueError('Football model runtime offsets must be generated together')
        constants.update({symbol: report[field] for symbol, field in fields.items()})
        if 'football' not in report.get('variants', {}):
            raise ValueError('Football offsets require the authored football variant')
    if any(type(value) is not int or not 0 <= value < 0x3FFFC or value % 4 for value in constants.values()):
        raise ValueError('Blitz model offsets must be aligned native resource offsets')
    lines = ['// Generated from blitz.blend; do not edit.', 'scope BlitzModelData {']
    lines.extend(f'    constant {name}(0x{value:X})' for name, value in constants.items())
    return ('\n'.join([*lines, '}', ''])).encode('ascii')
