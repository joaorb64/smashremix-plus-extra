"""Explicit retained48/typed-grab53 saved-source contract; no scene mutation."""
import re
from scripts.bomberman.grab_data import TAKES, FLAGS, BOUND_ACTIONS, markers


def exact_int(value,field):
    if type(value) is not int:
        raise ValueError(field+' must be an integer excluding bool')
    return value


def source_loop(value):
    if type(value) is bool:return value
    if type(value) is int and value in (0,1):return value==1
    raise ValueError('Source loop must be bool or exact integer0/1')


def source_flags(value):
    if type(value) is int:return value
    if type(value) is str and re.fullmatch(r'(?:0[xX])?[0-9a-fA-F]{1,8}',value):return int(value,16)
    raise ValueError('Source flags must be int or explicit hexadecimal text')


def validate_markers(slot, rows):
    if slot not in TAKES:
        return
    if isinstance(rows, dict):
        raise ValueError('Marker dict may conceal duplicates')
    actual = {}
    for name, frame in rows:
        if not isinstance(name, str) or type(frame) is not int or name in actual:
            raise ValueError('Invalid or duplicate source marker')
        actual[name] = frame
    if actual != markers(slot):
        raise ValueError('Source grab markers differ: ' + slot)


def action_metadata(slot, action, frames):
    if slot in LEGACY:
        ticks, loop = LEGACY[slot]
        flags, name = 1, 'BOMBERMAN_' + slot
    elif slot in TAKES:
        spec = TAKES[slot]
        ticks, loop, flags, name = spec['duration'], spec['loop'], FLAGS, spec['action']
    else:
        raise ValueError('Unknown source slot: ' + slot)
    raw_flags=source_flags(action.get('n64_flags',1 if slot in LEGACY else None))
    source_ticks=exact_int(action['bomberman_ticks'],'source ticks')
    frames=exact_int(frames,'sampled frames')
    source_loop_value=source_loop(action['bomberman_loop'])
    if raw_flags!=flags:
        raise ValueError('Source motion traversal differs: '+slot)
    if action.name!=name or source_ticks!=ticks or source_loop_value!=loop or frames!=ticks+1:
        raise ValueError('Source Action/duration/loop differs: '+slot)
    validate_markers(slot, [(m.name, m.frame) for m in action.pose_markers])
    row = dict(frames=frames, ticks=ticks, loop=loop, action=name, flags=flags)
    if slot in TAKES:
        row.update(native_action=BOUND_ACTIONS.get(slot), descriptorless_reference=bool(TAKES[slot].get('descriptorless_reference')))
    return row


def validate_clips(clips):
    if set(clips) == set(LEGACY):
        mode = 'legacy48'
    elif set(clips) == set(LEGACY) | set(TAKES):
        mode = 'grabs53'
    else:
        raise ValueError('Complete retained48 or typed-grab53 source required')
    if set(BOUND_ACTIONS.values()) != {0xA6, 0xA7, 0xA9, 0xAA}:
        raise ValueError('Exactly four native grab bindings; no A8 descriptor')
    for slot, row in clips.items():
        for field in ('frames','ticks','flags'):exact_int(row[field],'host '+field)
        if type(row['loop']) is not bool:raise ValueError('Host JSON loop must be bool')
        ticks, loop = LEGACY[slot] if slot in LEGACY else (TAKES[slot]['duration'], TAKES[slot]['loop'])
        flags = 1 if slot in LEGACY else FLAGS
        if row['flags'] != flags or row['ticks'] != ticks or row['loop'] != loop or row['frames'] != ticks + 1:
            raise ValueError('Extracted source contract differs: ' + slot)
        if slot in TAKES and (row.get('native_action') != BOUND_ACTIONS.get(slot) or bool(row.get('descriptorless_reference')) != bool(TAKES[slot].get('descriptorless_reference'))):
            raise ValueError('Native grab/reference role differs: ' + slot)
    return mode

LEGACY = {'IDLE': (120, True), 'WALK': (64, True), 'RUN': (32, True), 'DASH': (16, False), 'BRAKE': (16, False), 'TURN': (12, False), 'RUN_TURN': (18, False), 'JUMP_SQUAT': (4, False), 'JUMP': (28, False), 'JUMP_AERIAL': (24, False), 'FALL': (30, True), 'LAND': (12, False), 'CROUCH_DOWN': (7, False), 'CROUCH': (60, True), 'CROUCH_UP': (7, False), 'NSP_GROUND': (28, False), 'NSP_AIR': (28, False), 'DSP_GROUND': (26, False), 'DSP_AIR': (26, False), 'KICK_GROUND': (26, False), 'USP_GROUND': (52, False), 'USP_AIR': (52, False), 'FALL_SPECIAL': (30, True), 'LAND_SPECIAL': (18, False), 'JAB1': (18, False), 'JAB2': (22, False), 'JAB3': (28, False), 'DASH_ATTACK': (32, False), 'FTILT': (26, False), 'UTILT': (28, False), 'DTILT': (26, False), 'FSMASH': (38, False), 'USMASH': (40, False), 'DSMASH': (42, False), 'NAIR': (32, False), 'FAIR': (36, False), 'BAIR': (32, False), 'UAIR': (34, False), 'DAIR': (38, False), 'GRAB': (28, False), 'THROW_F': (36, False), 'THROW_B': (40, False), 'HURT': (24, False), 'DIZZY': (64, True), 'TAUNT': (72, False), 'VICTORY': (90, False), 'LOSE': (60, True), 'ENTRY': (45, False)}
