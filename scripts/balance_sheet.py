#!/usr/bin/env python3
"""Balance reference spreadsheet: fighter attributes and normal moves, read from a built ROM.

    python3 appender/scripts/balance_sheet.py [--rom ROM] [--log output.log] [--out balance.xlsx]
                                              [--chars NAME ...] [--remix]

The 12 vanilla fighters (the original game's) are the reference. Each extra character (default:
every folder in extra_characters/) is listed under them, and values outside the vanilla range are coloured.
Min / median / max are given for vanilla, Remix and extra characters; colours compare with vanilla.
--no-remix leaves Smash Remix's fighters out of the lists.

--log is the build log of that ROM (character IDs come from its "Added Character" lines).

What is read: each action's moveset script (hitboxes, timing, frame speed), animation (length),
throw data and the fighter's attributes. Anything a character does in custom ASM isn't seen.
"""
import argparse
import os
import re
import statistics
import struct
import sys
import zipfile
from xml.sax.saxutils import escape

APPENDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(APPENDER, 'scripts', 'ssb64_model'))
import figatree  # noqa: E402  (fighter animations)
sys.path.insert(0, APPENDER)
from SSB import SSBtbl, N64  # noqa: E402

STRUCT_TABLE = 0x92610
SHARED_ACTIONS = 0xA45D8
ACTION_TABLE = 0xA6F40
BLOB_RAM, BLOB_ROM = 0x80400000, 0x03C00000
VANILLA_RAM = 0x80084800
REMIX_ROM_BLOB = 0x02C00000
USE_TRANSN = 0x40000000        # motion flag: the animation moves the fighter
VANILLA = ['MARIO', 'FOX', 'DK', 'SAMUS', 'LUIGI', 'LINK', 'YOSHI', 'CAPTAIN', 'KIRBY', 'PIKACHU',
           'JIGGLYPUFF', 'NESS']
# character-specific actions, by base fighter
JAB3 = {'MARIO': 0xDC, 'LUIGI': 0xDC, 'LINK': 0xDC, 'CAPTAIN': 0xDC, 'NESS': 0xDC}
RAPID_JAB = {'FOX': 0xDD, 'LINK': 0xDE, 'CAPTAIN': 0xDE, 'KIRBY': 0xDD}

# Moves whose vanilla "set status" function updates the animation and script a second time on the
# frame the action starts (decomp ftcommon*.c, ftMainPlayAnimEventsAll): their first frame is never
# seen. Dash attack, ledge attacks and the rapid jab loop don't.
SKIP_FIRST_FRAME = {0xBE, 0xBF, 'jab3', 0xC3, 0xC7, 0xC9, 0xCC, 0xCF, 0xD0, 0xD1, 0xD2, 0xD3, 0xD4,
                    0xD5, 0xA6, 0xA9, 0xAA, 0x4F, 0x50,
                    0x9C, 0x9D, 0x4B, 0x4C, 0x4D, 0x4E,
                    0x56, 0x59, *range(0x64, 0x66), *range(0x68, 0x92)}

# decomp ftcommondata.c dFTCommonDataItemThrowDescs, from action 0x68 (drop) to 0x7D:
# (speed, angle, damage %)
ITEM_THROWS = [(36, 110, 50), (120, 10, 100), (60, 15, 100), (60, 15, 100), (65, 90, 100), (65, -70, 100),
               (110, 8, 100), (110, 8, 100), (110, 90, 100), (110, -70, 100), (75, 8, 100), (75, 8, 100),
               (80, 90, 100), (75, -90, 100), (120, 7, 100), (120, 7, 100), (120, 90, 100), (140, -90, 100),
               (70, 60, 100), (70, 60, 100), (90, 20, 100), (90, 20, 100)]
# (dFTCommonDataItemSwingAnimSpeeds, %: the ones that aren't 100)
SWING_SPEEDS = {0x84: 75, 0x86: 200, 0x87: 200, 0x88: 200}
DK_HEAVY_THROWS = {0x7A: 0xF6, 0x7B: 0xF7, 0x7C: 0xF8, 0x7D: 0xF9}      # DK's own versions

ITEM_MOVES = [('Item pickup', 0x64, 'pickup'), ('Heavy item pickup', 0x65, 'pickup'),
              ('Item drop', 0x68, 'itemthrow'), ('Item throw dash', 0x69, 'itemthrow')]
ITEM_MOVES += [(f'{label} {way}', first + i, 'itemthrow')
               for label, first in (('Item throw', 0x6A), ('Item smash throw', 0x6E), ('Item air throw', 0x72),
                                    ('Item air smash throw', 0x76))
               for i, way in enumerate(('fwd', 'back', 'up', 'down'))]
ITEM_MOVES += [('Heavy throw fwd', 0x7A, 'itemthrow'), ('Heavy throw back', 0x7B, 'itemthrow'),
               ('Heavy smash throw fwd', 0x7C, 'itemthrow'), ('Heavy smash throw back', 0x7D, 'itemthrow')]
ITEM_MOVES += [(f'{item} {way}', 0x7E + 4 * n + i, 'ground')
               for n, item in enumerate(('Sword', 'Bat', 'Fan', 'Star Rod'))
               for i, way in enumerate(('jab', 'tilt', 'smash', 'dash'))]
ITEM_MOVES += [('Ray Gun shot', 0x8E, 'shot'), ('Ray Gun air shot', 0x8F, 'shot'),
               ('Fire Flower', 0x90, 'shot'), ('Fire Flower air', 0x91, 'shot'), ('Hammer', 0x92, 'loop')]

# (sheet, action id or 'jab3' / 'rapid', kind)
MOVES = [
    ('Jab 1', 0xBE, 'ground'), ('Jab 2', 0xBF, 'ground'), ('Jab 3', 'jab3', 'ground'),
    ('Rapid jab', 'rapid', 'loop'), ('Dash attack', 0xC0, 'ground'),
    ('F tilt', 0xC3, 'ground'), ('U tilt', 0xC7, 'ground'), ('D tilt', 0xC9, 'ground'),
    ('F smash', 0xCC, 'ground'), ('U smash', 0xCF, 'ground'), ('D smash', 0xD0, 'ground'),
    ('Nair', 0xD1, 'air'), ('Fair', 0xD2, 'air'), ('Bair', 0xD3, 'air'), ('Uair', 0xD4, 'air'),
    ('Dair', 0xD5, 'air'), ('Grab', 0xA6, 'grab'), ('F throw', 0xA9, 'throw'), ('B throw', 0xAA, 'throw'),
    ('Getup atk (face down)', 0x4F, 'ground'), ('Getup atk (face up)', 0x50, 'ground'),
    # a ledge option plays three actions in a row: leaving the hang, then its two parts
    ('Ledge climb <100%', (0x56, 0x57, 0x58), 'tech'), ('Ledge climb 100%+', (0x59, 0x5A, 0x5B), 'tech'),
    ('Ledge atk <100%', (0x56, 0x5C, 0x5D), 'ground'), ('Ledge atk 100%+', (0x59, 0x5E, 0x5F), 'ground'),
    ('Ledge roll <100%', (0x56, 0x60, 0x61), 'tech'), ('Ledge roll 100%+', (0x59, 0x62, 0x63), 'tech'),
    ('Roll forward', 0x9C, 'roll'), ('Roll back', 0x9D, 'roll'),
    ('Getup (face down)', 0x47, 'tech'), ('Getup (face up)', 0x48, 'tech'),
    ('Getup roll fwd (face down)', 0x4B, 'roll'), ('Getup roll fwd (face up)', 0x4C, 'roll'),
    ('Getup roll back (face down)', 0x4D, 'roll'), ('Getup roll back (face up)', 0x4E, 'roll'),
    ('Tech in place', 0x51, 'tech'), ('Tech roll fwd', 0x49, 'roll'), ('Tech roll back', 0x4A, 'roll'),
]
MOVES += ITEM_MOVES

# FTAttributes (decomp ft/fttypes.h): (column, byte offset, description)
ATTRIBUTES = [
    ('weight', 0x68, 'knockback multiplier: HIGHER = lighter'),
    ('size', 0x00, 'model scale'),
    ('walk_speed', 0x20, 'walk speed multiplier'),
    ('traction', 0x24, ''),
    ('dash_speed', 0x28, 'initial dash speed'),
    ('dash_decel', 0x2C, ''),
    ('run_speed', 0x30, ''),
    ('dash_to_run', 0x70, 'frames before dash becomes run'),
    ('jumpsquat', 0x34, 'frames'),
    ('jump_vel_x', 0x38, 'horizontal speed multiplier of a jump'),
    ('jump_height_mul', 0x3C, 'stick part of jump height'),
    ('jump_height_base', 0x40, 'fixed part of jump height'),
    ('djump_vel_x', 0x44, ''),
    ('djump_height', 0x48, ''),
    ('jumps', 0x64, 'total jumps'),
    ('air_accel', 0x4C, ''),
    ('air_speed_max', 0x50, ''),
    ('air_friction', 0x54, ''),
    ('gravity', 0x58, ''),
    ('fall_speed', 0x5C, 'max fall speed'),
    ('fast_fall_speed', 0x60, ''),
    ('shield_size', 0x74, ''),
    ('itemthrow_vel_scale', 0xE4, 'thrown item speed, %'),
    ('itemthrow_damage_scale', 0xE6, 'thrown item damage, %'),
]

# ---- movement: how high each jump goes and how far a dash carries (decomp ftcommon jump / dash code)
# vertical speed of each ground jump: the stick's height (53 to 80); C buttons give less at an angle
JUMP_SPEEDS = [('stick_max', 'Stick jump (max)', 80), ('stick_min', 'Stick jump (min)', 53),
               ('c_full', 'C full hop', 77), ('c_full_angled', 'C full hop (angled)', 63),
               ('c_short', 'C short hop', 45), ('c_short_angled', 'C short hop (angled)', 36)]
MOVEMENT_COLUMNS = [(k, h) for k, h, _ in JUMP_SPEEDS] + [
    ('double', 'Double jump'), ('air_jumps', 'Air jumps'), ('air_total', 'All air jumps'),
    ('dash_frames', 'Dash frames'), ('dash_run', 'Dash distance (to run)'),
    ('dash_slide', 'Dash + slide (stick let go)')]
MOVEMENT_NOTES = [
    'Jump heights are in game units, from the jump to its highest point.',
    'Stick jumps depend only on how far up the stick goes during jumpsquat, so angling one changes nothing.'
    ' C button jumps are lower when the stick is held to the side.',
    'The double jump is always the same height. "All air jumps" adds every air jump, each started at the top of'
    ' the one before. Yoshi and Ness style double jumps follow their animation.',
    'Dash distance (to run): holding the stick, up to the frame the run starts.',
    'Dash + slide: stick let go, the whole dash and the slide after it, on normal ground.',
    'Jumps or dashes changed by custom ASM are not seen.',
]
DASH, JUMP_AERIAL_F = 0x0F, 0x18
# air jumps whose height comes from the animation
ANIMATED_DOUBLE_JUMP = ('YOSHI', 'NYOSHI', 'JYOSHI', 'NESS', 'NNESS', 'JNESS', 'LUCAS', 'NLUCAS', 'MTWO',
                        'NMTWO', 'PEACH', 'NPEACH')
# vertical speeds of the 2nd air jump onwards (Kirby / Jigglypuff style)
MULTI_JUMPS = {**dict.fromkeys(('KIRBY', 'NKIRBY', 'JKIRBY'), (60, 52, 47, 40, 0)),
               **dict.fromkeys(('JIGGLY', 'JIGGLYPUFF', 'PUFF', 'NJIGGLY', 'NPUFF', 'JPUFF', 'EPUFF'),
                               (60, 40, 20, 0, 0)),
               **dict.fromkeys(('DEDEDE', 'NDEDEDE'), (68, 58, 52, 0, 0))}
GROUND_FRICTION = 4.0       # the default floor material, times the fighter's traction


def rise(speed, gravity):
    """Height gained from a vertical speed: gravity is taken off before each frame's movement."""
    n = int(speed // gravity)
    return n * speed - gravity * n * (n + 1) / 2


def rise_formula(speed, gravity):
    n = f'INT({speed}/{gravity})'
    return f'ROUND({n}*{speed}-{gravity}*{n}*({n}+1)/2,0)'


# (key, header)
HIT_COLUMNS = [
    ('startup', 'First active frame'), ('active', 'Active frames'), ('windows', 'Active windows'),
    ('hits', 'Hits'), ('duration', 'Total frames'), ('endlag', 'Frames after last active'),
    ('damage', 'Damage (first hit)'), ('last_damage', 'Damage (last hit)'),
    ('total_damage', 'Damage (all hits)'), ('angle', 'Angle'),
    ('bkb', 'Base KB'), ('kbg', 'KB growth'), ('setkb', 'Set KB'), ('kb0', 'KB at 0%'),
    ('kb100', 'KB at 100%'), ('armor', 'Armor'),
]
AIR_COLUMNS = [('landing', 'Landing lag')]
THROW_COLUMNS = [('release', 'Release frame'), ('duration', 'Total frames'), ('damage', 'Damage'),
                 ('angle', 'Angle'), ('bkb', 'Base KB'), ('kbg', 'KB growth'), ('setkb', 'Set KB'),
                 ('kb0', 'KB at 0%'), ('kb100', 'KB at 100%')]
GRAB_COLUMNS = [('startup', 'First active frame'), ('active', 'Active frames'),
                ('windows', 'Active windows'), ('duration', 'Total frames'),
                ('endlag', 'Frames after last active')]


NOTE_COLUMN = [('note', 'Note')]
DODGE_COLUMNS = [('startup', 'First intangible frame'), ('active', 'Intangible frames'),
                 ('windows', 'Intangible windows'), ('duration', 'Total frames'),
                 ('endlag', 'Frames after last intangible')]
DISTANCE_COLUMN = [('distance', 'Distance')]
ITEM_THROW_COLUMNS = [('release', 'Release frame'), ('duration', 'Total frames'),
                      ('endlag', 'Frames after release'), ('item_damage', "Item damage %"),
                      ('speed', 'Throw speed'), ('angle', 'Angle')]
PICKUP_COLUMNS = [('release', 'Pickup frame'), ('duration', 'Total frames'), ('endlag', 'Frames after pickup')]
SHOT_COLUMNS = [('release', 'First shot frame'), ('duration', 'Total frames'), ('endlag', 'Frames after shot')]
LOOP_COLUMNS = [('startup', 'First active frame'), ('interval', 'Frames between hits'),
                ('damage', 'Damage per hit'), ('angle', 'Angle'), ('bkb', 'Base KB'), ('kbg', 'KB growth'),
                ('setkb', 'Set KB'), ('kb0', 'KB at 0%'), ('kb100', 'KB at 100%')]


def columns_for(kind):
    if kind == 'throw':
        return THROW_COLUMNS + NOTE_COLUMN
    if kind == 'grab':
        return GRAB_COLUMNS + NOTE_COLUMN
    if kind in ('itemthrow', 'pickup', 'shot'):
        return {'itemthrow': ITEM_THROW_COLUMNS, 'pickup': PICKUP_COLUMNS, 'shot': SHOT_COLUMNS}[kind] + NOTE_COLUMN
    if kind == 'tech':
        return DODGE_COLUMNS + NOTE_COLUMN
    if kind == 'roll':
        return DODGE_COLUMNS + DISTANCE_COLUMN + NOTE_COLUMN
    if kind == 'loop':
        return LOOP_COLUMNS + NOTE_COLUMN
    return HIT_COLUMNS + (AIR_COLUMNS if kind == 'air' else []) + NOTE_COLUMN


def knockback(percent, damage, scale, set_kb, base, weight=1.0):
    """ftParamGetCommonKnockback at 1x damage ratio, no handicap."""
    if set_kb:
        add = 1 + 10.0 * set_kb * 0.05
    else:
        total = percent + damage
        add = total * 0.1 + total * damage * 0.05
    return min(2500.0, (add * weight * 1.4 + 18.0) * (scale * 0.01) + base)


def half_up(x):
    """Round as the spreadsheet's ROUND does."""
    return int(x + 0.5)


def sext(value, bits):
    return value - (1 << bits) if value >> (bits - 1) else value


class Rom:
    def __init__(self, path):
        self.data = open(path, 'rb').read()
        self.table = SSBtbl.fromROM(N64(self.data))
        self.files = {}
        self.externs = {}          # id(file data) -> {offset of a pointer into another file: where}
        # Remix's code block: RAM 0x80400000, wherever the build put it
        self.blob = self.find_blob()
        # the relocated action array table (Kirby's entry is patched, so match the ones before it)
        original = self.data[ACTION_TABLE:ACTION_TABLE + 8 * 4]
        at = self.data.find(original, 0x100000)
        if at < 0:
            raise SystemExit('action array table not found: is this a Smash Remix build?')
        self.action_table = at

    def external_chain(self, data, entry):
        """{field offset: (file id, offset in it)} of a file's pointers into other files."""
        out, at, ids = {}, entry.res, entry.idx
        if at is None or not ids:
            return out
        for i in range(len(ids) // 2):
            if at + 4 > len(data):
                break
            following, target = struct.unpack_from('>2H', data, at)
            out[at] = (struct.unpack_from('>H', ids, 2 * i)[0], target * 4)
            if following == 0xFFFF:
                break
            at = following * 4
        return out

    def replacements(self, cid, table):
        """{action: replacement action} of a character (Character.action_replace_map)."""
        out = {}
        if table is None:
            return out
        pointer = self.u32(self.offset(table) + 4 * cid)
        if pointer < 0x80000000:
            return out
        at = self.offset(pointer)
        for _ in range(64):
            old, new = struct.unpack_from('>2H', self.data, at)
            if old == 0xFFFF:
                break
            out.setdefault(old, new)
            at += 4
        return out

    def u32(self, off):
        return struct.unpack_from('>I', self.data, off)[0]

    def find_blob(self):
        """ROM offset of RAM 0x80400000: a Remix character struct is 0x80 bytes, followed by the
        parameter array its +0x64 points to."""
        for cid in range(29, 40):
            p = self.u32(STRUCT_TABLE + 4 * cid)
            if p < BLOB_RAM:
                continue
            needle, at = struct.pack('>I', p + 0x80), 0x100000
            while True:
                at = self.data.find(needle, at + 1)
                if at < 0:
                    break
                base = (at - 0x64) - (p - BLOB_RAM)
                if base % 0x10000 == 0:
                    return base
        return BLOB_ROM

    def offset(self, ram):
        return ram - BLOB_RAM + self.blob if ram >= BLOB_RAM else ram - VANILLA_RAM

    def file(self, fid):
        if fid not in self.files:
            known = 0 < fid < len(self.table)
            data = self.files[fid] = bytes(self.table[fid].extract()) if known else b''
            if known:
                self.externs[id(data)] = self.external_chain(data, self.table[fid])
        return self.files[fid]


class Script:
    """A moveset script: either in a game file (pointers are file-relative) or in RAM."""

    def __init__(self, rom, pointer, moveset_file):
        self.rom = rom
        if pointer >= 0x80000000:
            self.data, self.pos, self.ram = rom.data, rom.offset(pointer), True
        else:
            self.data, self.pos, self.ram = moveset_file, pointer, False

    def resolve(self, word, data, at):
        """A pointer word, found at data[at:] -> (data, position)."""
        external = self.rom.externs.get(id(data), {}).get(at)
        if external:
            fid, target = external
            return self.rom.file(fid), target
        if word >= 0x80000000:
            return self.rom.data, self.rom.offset(word)
        return data, (word & 0xFFFF) * 4


# command lengths in words (decomp ftmain.c; Remix command.asm for 0xD0+)
LONG_COMMANDS = {3: 5, 4: 5, 12: 2, 13: 2, 31: 4, 34: 2, 36: 2, 38: 4, 39: 4, 46: 2}
CUSTOM_LENGTHS = {0xD6: 2, 0xD9: 2, 0xDC: 2}


def run_script(script, anim_frames, speed=1.0, limit=600, skip_first=False):
    """Play a script update by update. Frame 1 is the first one the action is seen on: its first
    update, or with skip_first the second (both happen on the frame it starts).
    -> dict(windows=[[hitbox state per active frame]], throw=desc, flag1=[(frame, value)],
            armor, end=last frame)"""
    boxes = {}
    made = {}                     # every hitbox set so far, cleared ones too (a refresh brings them back)
    state = dict(new_group=False)
    result = dict(windows=[], throw=None, flag1=[], armor=0.0, end=0, release=None, safe=[], flag0=None, throw_damage=0, throw_motion=0,
                  anim_frames=[])
    status = {27: 1, 29: 1}       # hit status of all parts / the fighter (1 = can be hit)
    anim, script_speed, anim_speed = 0.0, speed, speed
    next_script, next_anim = speed, speed
    current = 0

    def thread(data, pos):
        return dict(data=data, pos=pos, stack=[], loops=[], wait=0.0, done=False)

    threads = [thread(script.data, script.pos)] if script else []

    def resolve(data, pos, word):
        """Where the pointer after the command at pos leads."""
        return script.resolve(word, data, pos + 4)

    def same_frame_speed(value, animation_only):
        """0xDF: like 0xD0, but the step into the current frame also uses the new speed."""
        nonlocal anim, script_speed, anim_speed, next_script, next_anim
        if frame:                       # nothing has advanced yet on the first update
            anim += value - anim_speed
            result['anim_frames'][-1] = anim
            if not animation_only:
                for i, other in enumerate(threads[:current + 1]):
                    if other['done'] or other['wait'] == float('inf'):
                        continue
                    wait = other['wait'] - (value - script_speed)
                    other['wait'] = min(wait, 0.0) if i == current else wait
        anim_speed = next_anim = value
        if not animation_only:
            script_speed = next_script = value

    def step(t):
        """Run a thread's commands that are due this frame."""
        nonlocal next_script, next_anim
        for _ in range(2000):
            if t['done'] or t['wait'] > 0:
                return
            data, pos = t['data'], t['pos']
            if pos < 0 or pos + 4 > len(data):
                t['done'] = True
                return
            word = struct.unpack_from('>I', data, pos)[0]
            byte, op = word >> 24, word >> 26
            if byte >= 0xD0:
                if byte in (0xD0, 0xD1, 0xDF):
                    value = struct.unpack('>f', struct.pack('>I', (word & 0xFFFF) << 16))[0]
                    if byte == 0xD1:
                        result['armor'] = max(result['armor'], value)
                    elif byte == 0xDF and value > 0:
                        same_frame_speed(value, (word >> 16) & 0xFF)
                    elif value > 0:
                        next_anim = value
                        if not (word >> 16) & 0xFF:
                            next_script = value
                elif byte == 0xDB:
                    t['done'] = True
                t['pos'] += 4 * CUSTOM_LENGTHS.get(byte, 1)
                continue
            argument = word & 0x3FFFFFF
            target = struct.unpack_from('>I', data, pos + 4)[0] if op in (12, 34, 36, 46) else 0
            t['pos'] += 4 * LONG_COMMANDS.get(op, 1)
            if op == 0:
                t['done'] = True
            elif op == 1:
                t['wait'] += argument
            elif op == 2:
                t['wait'] = argument - anim
            elif op in (3, 4):
                w = struct.unpack_from('>5I', data, pos)
                box = dict(id=(w[0] >> 23) & 7, damage=(w[0] >> 5) & 0xFF, angle=sext(w[3] >> 22, 10),
                           kbg=(w[3] >> 12) & 0x3FF, setkb=(w[3] >> 2) & 0x3FF, bkb=(w[4] >> 7) & 0x3FF)
                boxes[box['id']] = made[box['id']] = box
            elif op == 5:
                boxes.pop(argument & 7, None)
            elif op == 6:
                boxes.clear()
                state['new_group'] = True
            elif op == 8:
                i = (word >> 23) & 7
                if i in made:
                    made[i] = dict(made[i], damage=(word >> 15) & 0xFF)
                    if i in boxes:
                        boxes[i] = made[i]
            elif op == 11:                  # refresh: the hitbox is on again and can hit again
                if argument in made:
                    boxes[argument] = made[argument]
                    state['new_group'] = True
            elif op == 12:
                where, at = resolve(data, pos, target)
                if at + 28 <= len(where):
                    desc = struct.unpack_from('>7i', where, at)
                    result['throw'] = dict(damage=desc[1], angle=desc[2], kbg=desc[3], setkb=desc[4],
                                           bkb=desc[5])
            elif op == 21:
                if argument and result['flag0'] is None:
                    result['flag0'] = shown()
            elif op == 22:
                result['throw_damage'] = argument & 0xFFFFFF or result['throw_damage']
                result['flag1'].append((shown(), argument))
            elif op == 23:
                result['throw_motion'] = argument & 0xFFFFFF or result['throw_motion']
                if argument and result['release'] is None:
                    result['release'] = shown()
            elif op in status:
                status[op] = argument
            elif op == 32:
                t['loops'].append([t['pos'], argument])
            elif op == 33 and t['loops']:
                t['loops'][-1][1] -= 1
                if t['loops'][-1][1] > 0:
                    t['pos'] = t['loops'][-1][0]
                else:
                    t['loops'].pop()
            elif op == 34:
                t['stack'].append((data, t['pos']))
                t['data'], t['pos'] = resolve(data, pos, target)
            elif op == 35:
                if t['stack']:
                    t['data'], t['pos'] = t['stack'].pop()
                else:
                    t['done'] = True
            elif op == 36:
                t['data'], t['pos'] = resolve(data, pos, target)
            elif op == 37:
                t['wait'] = float('inf')
            elif op == 46 and len(threads) == 1:
                threads.append(thread(*resolve(data, pos, target)))

    def shown():
        """The frame number of the current update."""
        return max(1, frame if skip_first else frame + 1)

    previous_active = False
    frame = 0
    while frame < limit:
        if anim_frames is not None and anim >= anim_frames:
            break
        result['anim_frames'].append(anim)
        if frame:
            for t in threads:
                t['wait'] -= script_speed
        i = 0
        while i < len(threads):
            current = i
            step(threads[i])
            i += 1
        # the frame that runs a speed command (0xD0) has already been stepped at the old speed: the
        # new speed applies from the next step
        script_speed, anim_speed = next_script, next_anim
        if skip_first and frame == 0:
            pass                    # replaced by the second update before anything is tested
        elif boxes:
            if not previous_active or state['new_group']:
                result['windows'].append([])
            result['windows'][-1].append((shown(), [dict(b) for b in boxes.values()]))
        if not (skip_first and frame == 0) and any(v != 1 for v in status.values()):
            result['safe'].append(shown())
        if not (skip_first and frame == 0):
            previous_active, state['new_group'] = bool(boxes), False
        frame += 1
        anim += anim_speed
        if anim_frames is None and all(t['done'] for t in threads):
            break
    result['end'] = frame - 1 if skip_first else frame
    return result


def anim_length(data):
    """Length in frames of a fighter animation (16-bit figatree scripts): the longest joint."""
    if len(data) < 8:
        return None
    # (only the joint array: a spline's own pointers come after the first script)
    joints, _ = figatree.pointer_array(data, figatree.first_pointer_head(data))
    pointers = [p for p in joints if p is not None]
    longest = 0
    for ptr in pointers:
        total = 0
        while ptr + 2 <= len(data):
            w = struct.unpack_from('>H', data, ptr)[0]
            op, flags, toggle = w >> 11, (w >> 1) & 0x3FF, w & 1
            ptr += 2
            if op == 0 or op == 13 or op > 14:
                break
            payload = 0
            if 1 <= op <= 11 or op == 14:
                if toggle:
                    payload = struct.unpack_from('>H', data, ptr)[0]
                    ptr += 2
            if 2 <= op <= 10:
                values = 2 if op in (4, 5) else 1
                ptr += 2 * values * bin(flags).count('1')
            if op in (1, 2, 4, 7, 9, 14):
                total += payload
            if op == 12:
                ptr += 2                    # offset of the spline the root moves along
        longest = max(longest, total)
    return longest or None


class Fighter:
    def __init__(self, rom, cid, name, base, group, replace_table=None, names=None):
        self.replace = rom.replacements(cid, replace_table)
        self.names = names or {}
        self.rom, self.cid, self.name, self.base, self.group = rom, cid, name, base, group
        self.multi_jumps = None   # own air jump speeds, from a config's kirby_jumps
        s = rom.offset(rom.u32(STRUCT_TABLE + 4 * cid))
        self.main_id, self.moveset_id = rom.u32(s), rom.u32(s + 4)
        self.attr_offset = rom.u32(s + 0x60)
        self.params = rom.offset(rom.u32(s + 0x64))
        self.count = rom.u32(s + 0x6C)
        if self.count >= 0x80000000:
            self.count = rom.u32(rom.offset(self.count))

    def attributes(self):
        data = self.rom.file(self.main_id)
        out = {}
        for name, off, _ in ATTRIBUTES:
            at = self.attr_offset + off
            if at + 4 > len(data):
                return {}
            if name.startswith('itemthrow'):
                out[name] = struct.unpack_from('>H', data, at)[0]
            elif name == 'jumps':
                out[name] = struct.unpack_from('>i', data, at)[0]
            else:
                out[name] = round(struct.unpack_from('>f', data, at)[0], 3)
        return out

    def double_jump_motion(self):
        """Height of an animation-driven double jump, or None."""
        found = self.action(JUMP_AERIAL_F)
        size = self.attributes().get('size')
        if not found or not size:
            return None
        anim, _, flags = found
        pointers, ptrs = figatree.pointer_array(anim, figatree.first_pointer_head(anim))
        if not pointers or pointers[0] is None:
            return None
        rest = dict(rx=0.0, ry=0.0, rz=0.0, tx=0.0, ty=0.0, tz=0.0, sx=1.0, sy=1.0, sz=1.0)
        y = figatree.play(anim, ptrs, pointers[0], rest,
                          anim_joint=bool(flags & figatree.FLAG_ANIMJOINT))['samples']['ty']
        self.anim_rise = max(y) - y[0]     # unscaled, for the sheet's formula
        return half_up((max(y) - y[0]) * size)

    def dash_positions(self):
        """The Dash action's animation frame on each game frame (its script can change speed)."""
        found = self.action(DASH)
        if not found:
            return None
        anim, script, _ = found
        length = anim_length(anim)
        return run_script(script, length, speed=1.0)['anim_frames'] if length else None

    def movement(self):
        """{MOVEMENT_COLUMNS key: value}."""
        a = self.attributes()
        if not a or a['gravity'] <= 0:
            return {}
        g, mul, base = a['gravity'], a['jump_height_mul'], a['jump_height_base']
        out = {key: half_up(rise(speed * mul + base, g)) for key, _, speed in JUMP_SPEEDS}
        count = max(0, a['jumps'] - 1)
        out['air_jumps'] = count
        double = None
        if count:
            if self.name in ANIMATED_DOUBLE_JUMP:
                double = self.double_jump_motion()
            else:
                double = half_up(rise((80 * mul + base) * a['djump_height'], g))
        out['double'] = double
        later = self.multi_jumps or MULTI_JUMPS.get(self.name)
        if double is not None:
            out['air_total'] = (double + sum(half_up(rise(v, g)) for v in later[:count - 1]) if later
                                else double * count)

        positions = self.dash_positions()
        if positions:
            speed, decel = a['dash_speed'], a['dash_decel']

            def speed_at(frame):
                return max(0.0, speed - decel * max(0.0, frame - 6)) if frame >= 7 else speed

            # friction is taken off every game frame from animation frame 7
            velocity, travelled = speed, []
            for frame in positions:
                if frame >= 7:
                    velocity = max(0.0, velocity - decel)
                travelled.append(velocity)
            before_run = [v for frame, v in zip(positions, travelled) if frame < a['dash_to_run']]
            out['dash_frames'] = len(positions)
            self.dash_anim = positions
            out['dash_run'] = half_up(sum(before_run))
            velocity, slide = travelled[-1] * 0.75, 0.0
            friction = GROUND_FRICTION * a['traction']
            while friction > 0 and velocity > friction:
                velocity -= friction
                slide += velocity
            out['dash_slide'] = half_up(sum(travelled) + slide)
        return out

    def action(self, action):
        return self.raw_action(self.replace.get(action, action))

    def raw_action(self, action):
        """(animation bytes, Script or None, motion flags), or None when the fighter has no such action."""
        if action < 0xDC:
            entry = SHARED_ACTIONS + 0x14 * action
        else:
            array = self.rom.u32(self.rom.action_table + 4 * self.cid)
            if array < 0x80000000:
                return None
            entry = self.rom.offset(array) + 0x14 * (action - 0xDC)
        index = struct.unpack_from('>H', self.rom.data, entry)[0] >> 6
        if index == 0x3FF or index >= self.count:
            return None
        anim, command, flags = struct.unpack_from('>3I', self.rom.data, self.params + 12 * index)
        if not 0 < anim < len(self.rom.table):
            return None
        script = None
        if command != 0x80000000:
            script = Script(self.rom, command, self.rom.file(self.moveset_id))
        return self.rom.file(anim), script, flags

    def landing_lag(self, move_action, result):
        """Frames of the landing animation (not z-cancelled) after an aerial."""
        flag = max((v for _, v in result['flag1']), default=0)
        if not flag:
            return None
        own = self.action(0xD6 + move_action - 0xD1)
        if own:
            return anim_length(own[0])
        generic = self.action(0xDB)
        length = generic and anim_length(generic[0])
        return round(length / (flag / 100.0)) if length else None

    def move(self, action, kind):
        # a base fighter's jab 3 / rapid jab slot can hold something else on a character without one
        optional = action in ('jab3', 'rapid')
        skip_first = action in SKIP_FIRST_FRAME      # (a ledge option: per part, in move_row)
        if action == 'jab3':
            action = JAB3.get(self.base)
        elif action == 'rapid':
            action = RAPID_JAB.get(self.base)
        if action is None:
            return None
        if self.base == 'DK' and action in DK_HEAVY_THROWS:
            row = self.move_row(DK_HEAVY_THROWS[action], kind, True, throw=action)
        else:
            row = self.move_row(action, kind, skip_first, throw=action)
        if optional and row is not None and 'startup' not in row:
            return None
        replaced = [a for a in (action if isinstance(action, tuple) else [action]) if a in self.replace]
        if row is not None and replaced:
            name = self.names.get(replaced[0])
            row['note'] = f'replaced by {name}' if name else 'replaced by a custom action'
            if kind in ('ground', 'air', 'loop') and 'startup' not in row:
                row['note'] += ': no moveset hitbox (projectile / ASM)'
                row.pop('duration', None)      # (often only the start of the move)
        return row

    def item_row(self, kind, result, action):
        duration = result['end']
        if kind == 'pickup':
            release = result['flag1'][0][0] if result['flag1'] else None
        else:
            release = result['flag0']
        if release is None:
            return None
        row = dict(release=release, duration=duration, endlag=duration - release)
        if kind == 'itemthrow':
            speed, angle, damage = ITEM_THROWS[action - 0x68]
            attrs = self.attributes()
            motion = result['throw_motion']
            script_speed = (motion >> 12) or 100
            if motion and sext(motion & 0xFFF, 12) != 361:
                angle = sext(motion & 0xFFF, 12)
            row.update(angle=angle,
                       speed=half_up(speed * script_speed * attrs.get('itemthrow_vel_scale', 100) / 10000),
                       item_damage=half_up(damage * (result['throw_damage'] or 100)
                                           * attrs.get('itemthrow_damage_scale', 100) / 10000))
        return row

    def dodge_row(self, anim, flags, kind, result):
        """A roll or tech: when it can't be hit, and how far it moves."""
        duration, safe = result['end'], result['safe']
        row = dict(duration=duration, active=len(safe))
        if safe:
            spans = []
            for f in safe:
                if spans and f == spans[-1][1] + 1:
                    spans[-1][1] = f
                else:
                    spans.append([f, f])
            row.update(startup=safe[0], endlag=duration - safe[-1],
                       windows=', '.join(f'{a}' if a == b else f'{a}-{b}' for a, b in spans))
        if kind == 'roll':
            row['distance'] = self.distance(anim, flags)
        return row

    def distance(self, anim, flags):
        """How far the animation's root motion carries the fighter (TransN's forward translation
        at the end, times the fighter's scale)."""
        size = self.attributes().get('size')
        if not flags & USE_TRANSN or not size or len(anim) < 8:
            return None
        pointers, ptrs = figatree.pointer_array(anim, figatree.first_pointer_head(anim))
        if not pointers or pointers[0] is None:
            return None                     # (TransN, the root, comes first)
        if struct.unpack_from('>H', anim, pointers[0])[0] >> 11 == 12:
            return None                     # moves along a spline (Samus's rolls): not read
        rest = dict(rx=0.0, ry=0.0, rz=0.0, tx=0.0, ty=0.0, tz=0.0, sx=1.0, sy=1.0, sz=1.0)
        z = figatree.play(anim, ptrs, pointers[0], rest,
                          anim_joint=bool(flags & figatree.FLAG_ANIMJOINT))['samples']['tz']
        return half_up(abs(z[-1] - z[0]) * size)

    def play(self, actions, kind, skips):
        """Actions played one after the other -> (run_script's result over all of them, and the
        first one's animation and flags), or None when one is missing."""
        total, first = None, None
        for action, skip_first in zip(actions, skips):
            found = self.action(action)
            if not found:
                return None
            anim, script, flags = found
            if kind == 'loop':
                result = run_script(script, None, limit=240)
            else:
                result = run_script(script, anim_length(anim), speed=SWING_SPEEDS.get(action, 100) / 100,
                                    skip_first=skip_first)
            if total is None:
                total, first = result, (anim, flags)
                continue
            before = total['end']
            total['windows'] += [[(f + before, boxes) for f, boxes in w] for w in result['windows']]
            total['safe'] += [f + before for f in result['safe']]
            total['armor'] = max(total['armor'], result['armor'])
            total['end'] = before + result['end']
        return (total,) + first

    def move_row(self, action, kind, skip_first, throw=None):
        if isinstance(action, tuple):
            found = self.play(action, kind, [a in SKIP_FIRST_FRAME for a in action])
        else:
            found = self.play([action], kind, [skip_first])
        if not found:
            return None
        result, anim, flags = found
        duration = result['end'] if kind != 'loop' else None

        if kind in ('itemthrow', 'pickup', 'shot'):
            return self.item_row(kind, result, throw)

        if kind == 'throw':
            t = result['throw']
            if not t:
                return None
            row = dict(release=result['release'], duration=duration, damage=t['damage'], angle=t['angle'],
                       bkb=t['bkb'], kbg=t['kbg'], setkb=t['setkb'] or None)
            for key, percent in (('kb0', 0), ('kb100', 100)):
                row[key] = half_up(knockback(percent, t['damage'], t['kbg'], t['setkb'], t['bkb']))
            return row

        if kind in ('roll', 'tech'):
            return self.dodge_row(anim, flags, kind, result)

        windows = result['windows']
        armor = result['armor']
        row = dict(duration=duration, armor=('super' if armor >= 2000 else armor) or None)
        if windows:
            frames = [f for w in windows for f, _ in w]
            row['startup'] = frames[0]
            row['active'] = len(frames)
            row['windows'] = ', '.join(f'{w[0][0]}' if len(w) == 1 else f'{w[0][0]}-{w[-1][0]}'
                                       for w in windows)
            row['endlag'] = duration - frames[-1] if duration else None
            starts = [w[0][0] for w in windows]
            if len(starts) > 1:
                row['interval'] = statistics.median_low([b - a for a, b in zip(starts, starts[1:])])
        if kind == 'grab':
            return row
        if windows:
            def strongest(window):
                return max((b for _, boxes in window for b in boxes),
                           key=lambda b: (knockback(100, b['damage'], b['kbg'], b['setkb'], b['bkb']),
                                          b['damage']))
            per_hit = [max(b['damage'] for _, boxes in w for b in boxes) for w in windows]
            # knockback is the last hit's (a repeating loop: each hit's own), with the damage of
            # the hits before it already on the target
            main = strongest(windows[0] if kind == 'loop' else windows[-1])
            earlier = 0 if kind == 'loop' or len(windows) == 1 else sum(per_hit[:-1])
            row.update(hits=len(windows), damage=per_hit[0], last_damage=main['damage'],
                       total_damage=earlier + (per_hit[0] if len(windows) == 1 else main['damage']),
                       angle=main['angle'], bkb=main['bkb'], kbg=main['kbg'], setkb=main['setkb'] or None)
            if kind == 'loop':
                row['damage'] = main['damage']
            for key, percent in (('kb0', 0), ('kb100', 100)):
                row[key] = half_up(knockback(percent + earlier, main['damage'], main['kbg'], main['setkb'],
                                             main['bkb']))
        if kind == 'air':
            row['landing'] = self.landing_lag(action, result)
        return row


# ---------------------------------------------------------------------------------- spreadsheet

PLAIN, HEADER, LOW, HIGH, REFERENCE, TITLE, WRAP, REMIX = range(8)
STYLES = """<?xml version="1.0" encoding="UTF-8"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<fonts count="3"><font><sz val="11"/><name val="Calibri"/></font>
<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>
<font><b/><sz val="13"/><name val="Calibri"/></font></fonts>
<fills count="7"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FF37474F"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFB3D4FC"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFFFCC99"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFEEEEEE"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFDCEDC8"/></patternFill></fill></fills>
<borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs>
<cellXfs count="8"><xf/><xf fontId="1" fillId="2" applyFont="1" applyFill="1"><alignment wrapText="1" vertical="center"/></xf>
<xf fillId="3" applyFill="1"/><xf fillId="4" applyFill="1"/><xf fillId="5" applyFill="1"/>
<xf fontId="2" applyFont="1"/><xf applyAlignment="1"><alignment wrapText="1" vertical="top"/></xf>
<xf fillId="6" applyFill="1"/></cellXfs>
<dxfs count="2"><dxf><fill><patternFill patternType="solid"><bgColor rgb="FFB3D4FC"/></patternFill></fill></dxf>
<dxf><fill><patternFill patternType="solid"><bgColor rgb="FFFFCC99"/></patternFill></fill></dxf></dxfs>
</styleSheet>"""


def col_name(i):
    name = ''
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        name = chr(65 + r) + name
    return name


class Sheet:
    def __init__(self, name, widths, freeze=None, filter_row=False):
        self.name, self.widths, self.freeze, self.filter_row = name, widths, freeze, filter_row
        self.rows = []
        self.notes = {}         # cell -> comment text
        self.formats = []       # (cell range, condition formula, 0 blue / 1 orange)

    def add(self, cells):
        """cells: a value, (value, style) or (value, style, formula); the value is what the formula
        gives now (shown until the application recalculates). Returns the row's number."""
        row = []
        for c in cells:
            c = c if isinstance(c, tuple) else (c, PLAIN)
            row.append(c if len(c) == 3 else c + (None,))
        self.rows.append(row)
        return len(self.rows)

    def colour(self, first_row, last_row, first_col, last_col, low, high):
        """Blue / orange while a cell is under / over the cell in row `low` / `high` of its column."""
        if last_row < first_row:
            return
        a, b = col_name(first_col), col_name(last_col)
        cells = f'{a}{first_row}:{b}{last_row}'
        top = f'{a}{first_row}'
        for ref_row, test, style in ((low, '<', 0), (high, '>', 1)):
            self.formats.append((cells, f'AND(ISNUMBER({top}),ISNUMBER({a}${ref_row}),'
                                        f'{top}{test}{a}${ref_row})', style))

    def xml(self):
        out = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
               'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">']
        if self.freeze:
            r, c = self.freeze
            out.append(f'<sheetViews><sheetView workbookViewId="0"><pane xSplit="{c}" ySplit="{r}" '
                       f'topLeftCell="{col_name(c)}{r + 1}" state="frozen"/></sheetView></sheetViews>')
        out.append('<cols>' + ''.join(f'<col min="{i + 1}" max="{i + 1}" width="{w}" customWidth="1"/>'
                                      for i, w in enumerate(self.widths)) + '</cols><sheetData>')
        for r, row in enumerate(self.rows, 1):
            out.append(f'<row r="{r}">')
            for c, (value, style, formula) in enumerate(row):
                ref = f'{col_name(c)}{r}'
                f = f'<f>{escape(formula)}</f>' if formula else ''
                if isinstance(value, (int, float)):
                    out.append(f'<c r="{ref}" s="{style}">{f}<v>{value}</v></c>')
                elif formula:
                    out.append(f'<c r="{ref}" s="{style}" t="str">{f}<v>{escape(str(value or ""))}</v></c>')
                elif value is None or value == '':
                    out.append(f'<c r="{ref}" s="{style}"/>')
                else:
                    out.append(f'<c r="{ref}" s="{style}" t="inlineStr"><is><t>{escape(str(value))}</t></is></c>')
            out.append('</row>')
        out.append('</sheetData>')
        if self.filter_row and self.rows:
            out.append(f'<autoFilter ref="A1:{col_name(len(self.rows[0]) - 1)}{len(self.rows)}"/>')
        for i, (cells, condition, style) in enumerate(self.formats, 1):
            out.append(f'<conditionalFormatting sqref="{cells}"><cfRule type="expression" dxfId="{style}" '
                       f'priority="{i}"><formula>{escape(condition)}</formula></cfRule></conditionalFormatting>')
        if self.notes:
            out.append('<legacyDrawing r:id="rId2"/>')
        out.append('</worksheet>')
        return ''.join(out)

    def comments_xml(self):
        return ('<?xml version="1.0" encoding="UTF-8"?><comments xmlns="http://schemas.openxmlformats.org/'
                'spreadsheetml/2006/main"><authors><author>balance_sheet.py</author></authors><commentList>'
                + ''.join(f'<comment ref="{ref}" authorId="0"><text><t>{escape(text)}</t></text></comment>'
                          for ref, text in self.notes.items()) + '</commentList></comments>')

    def vml(self):
        """The (hidden until hovered) boxes spreadsheet applications want for the comments."""
        shapes = []
        for i, ref in enumerate(self.notes):
            letters, row = re.match(r'([A-Z]+)(\d+)', ref).groups()
            col = 0
            for ch in letters:
                col = col * 26 + ord(ch) - 64
            shapes.append(f'<v:shape id="_x0000_s{1025 + i}" type="#_x0000_t202" style="position:absolute;'
                          'width:220pt;height:60pt;visibility:hidden" fillcolor="#ffffe1">'
                          '<x:ClientData ObjectType="Note"><x:MoveWithCells/><x:SizeWithCells/>'
                          f'<x:AutoFill>False</x:AutoFill><x:Row>{int(row) - 1}</x:Row>'
                          f'<x:Column>{col - 1}</x:Column></x:ClientData></v:shape>')
        return ('<xml xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office" '
                'xmlns:x="urn:schemas-microsoft-com:office:excel"><v:shapetype id="_x0000_t202" '
                'coordsize="21600,21600" o:spt="202" path="m,l,21600r21600,l21600,xe"/>'
                + ''.join(shapes) + '</xml>')


def save_xlsx(path, sheets):
    ns = 'http://schemas.openxmlformats.org'
    kind = 'application/vnd.openxmlformats-officedocument.spreadsheetml'
    rel = f'{ns}/officeDocument/2006/relationships'
    package = f'{ns}/package/2006/relationships'
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', f'<?xml version="1.0"?><Types xmlns="{ns}/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/>'
                   '<Default Extension="vml" ContentType="application/vnd.openxmlformats-officedocument.vmlDrawing"/>'
                   f'<Override PartName="/xl/workbook.xml" ContentType="{kind}.sheet.main+xml"/>'
                   f'<Override PartName="/xl/styles.xml" ContentType="{kind}.styles+xml"/>'
                   + ''.join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="{kind}.worksheet+xml"/>'
                             + (f'<Override PartName="/xl/comments{i}.xml" ContentType="{kind}.comments+xml"/>'
                                if s.notes else '')
                             for i, s in enumerate(sheets, 1)) + '</Types>')
        z.writestr('_rels/.rels', f'<?xml version="1.0"?><Relationships xmlns="{package}">'
                   f'<Relationship Id="rId1" Type="{rel}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/workbook.xml', f'<?xml version="1.0"?><workbook xmlns="{ns}/spreadsheetml/2006/main" '
                   f'xmlns:r="{rel}"><sheets>'
                   + ''.join(f'<sheet name="{escape(s.name)}" sheetId="{i}" r:id="rId{i}"/>'
                             for i, s in enumerate(sheets, 1)) + '</sheets><calcPr fullCalcOnLoad="1"/></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels', f'<?xml version="1.0"?><Relationships xmlns="{package}">'
                   + ''.join(f'<Relationship Id="rId{i}" Type="{rel}/worksheet" '
                             f'Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1))
                   + f'<Relationship Id="rId{len(sheets) + 1}" Type="{rel}/styles" Target="styles.xml"/>'
                   '</Relationships>')
        z.writestr('xl/styles.xml', STYLES)
        for i, s in enumerate(sheets, 1):
            z.writestr(f'xl/worksheets/sheet{i}.xml', s.xml())
            if s.notes:
                z.writestr(f'xl/comments{i}.xml', s.comments_xml())
                z.writestr(f'xl/drawings/vmlDrawing{i}.vml', s.vml())
                z.writestr(f'xl/worksheets/_rels/sheet{i}.xml.rels',
                           f'<?xml version="1.0"?><Relationships xmlns="{package}">'
                           f'<Relationship Id="rId1" Type="{rel}/comments" Target="../comments{i}.xml"/>'
                           f'<Relationship Id="rId2" Type="{rel}/vmlDrawing" '
                           f'Target="../drawings/vmlDrawing{i}.vml"/></Relationships>')


# ---------------------------------------------------------------------------------- report

def character_ids(log):
    lines = open(log, 'rb').read().decode('latin1').splitlines()
    ids = {}
    for i, line in enumerate(lines):
        if line.startswith('Added Character:') and i + 1 < len(lines):
            m = re.search(r'ID: 0x([0-9A-Fa-f]+)', lines[i + 1])
            if m:
                ids[line.split(':', 1)[1].strip()] = int(m.group(1), 16)
    return ids


def config_multi_jumps(root, name):
    """Air jump speeds 2 onwards from extra_characters/<name>/config.yaml's kirby_jumps, or None."""
    folder = os.path.join(root, 'extra_characters')
    for entry in os.listdir(folder) if os.path.isdir(folder) else []:
        config = os.path.join(folder, entry, 'config.yaml')
        if entry.upper() == name and os.path.exists(config):
            block = re.search(r'^kirby_jumps:[^\n]*\n((?:[ \t]+[^\n]*\n|[ \t]*\n)+)',
                              open(config, encoding='utf-8').read().replace('\r', ''), re.M)
            if block:
                values = dict(re.findall(r'height_multiplier_(\d):\s*([\d.]+)', block.group(1)))
                return tuple(float(values.get(str(i), 100)) for i in range(3, 7))
    return None


def base_fighters(root):
    """{character name: base fighter} from Character.asm and the extra characters' config.yaml."""
    bases = {}
    asm = os.path.join(APPENDER, 'smashremix', 'src', 'Character.asm')
    if os.path.exists(asm):
        for line in open(asm, encoding='utf-8', errors='replace'):
            m = re.match(r'\s*define_character\((\w+),\s*(\w+)', line)
            if m:
                bases[m.group(1)] = m.group(2)
    folder = os.path.join(root, 'extra_characters')
    own = []
    for entry in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        config = os.path.join(folder, entry, 'config.yaml')
        if entry.startswith('_') or not os.path.exists(config):
            continue
        m = re.search(r'base_character:\s*"?(\w+)', open(config, encoding='utf-8').read())
        if m:
            bases[entry.upper()] = m.group(1).upper()
            own.append(entry.upper())
    # a character based on another Remix fighter inherits that one's base
    for name in list(bases):
        seen = set()
        while bases[name] not in VANILLA and bases[name] in bases and bases[name] not in seen:
            seen.add(bases[name])
            bases[name] = bases[bases[name]]
    return bases, own


def replaced_names(root, name):
    """{shared action id: custom action name} from a character's main.asm replacement map."""
    ids = {}
    path = os.path.join(APPENDER, 'smashremix', 'src', 'Action.asm')
    if os.path.exists(path):
        for m in re.finditer(r'^    constant (\w+)\((0x[0-9A-Fa-f]+)\)', open(path, encoding='utf-8').read(), re.M):
            ids.setdefault(m.group(1), int(m.group(2), 16))
    folder = os.path.join(root, 'extra_characters')
    out = {}
    for entry in os.listdir(folder) if os.path.isdir(folder) else []:
        asm = os.path.join(folder, entry, 'main.asm')
        if entry.upper() == name and os.path.exists(asm):
            text = open(asm, encoding='utf-8', errors='replace').read()
            for m in re.finditer(r'dh (?:Action\.(\w+)|(0x[0-9A-Fa-f]+)); dh \w+\.Action\.(\w+)', text):
                old = ids.get(m.group(1)) if m.group(1) else int(m.group(2), 16)
                out[old] = m.group(3)
    return out


def replace_table_address(symbols):
    """RAM address of Character.action_replace_map.table, from bass's -sym file."""
    for line in open(symbols, encoding='latin1'):
        if line.rstrip().endswith(' Character.action_replace_map.table'):
            return int(line.split()[0], 16)
    return None


def matches_rom(rom, symbols, ids):
    """Whether the symbol file's character structs are where the ROM's table says."""
    wanted = {f' Character.{name}_character_struct': cid for name, cid in ids.items()}
    for line in open(symbols, encoding='latin1'):
        address, _, label = line.rstrip().partition(' ')
        cid = wanted.get(' ' + label)
        if cid is not None and rom.u32(STRUCT_TABLE + 4 * cid) != int(address, 16):
            return False
    return True


def numbers(values):
    return [v for v in values if isinstance(v, (int, float))]


def stats(values):
    v = numbers(values)
    if not v:
        return None
    # whole-number stats (frames, damage...) keep a real value as the median: there's no frame 4.5
    whole = all(float(x).is_integer() for x in v)
    median = statistics.median_low(v) if whole else round(statistics.median(v), 3)
    return dict(min=min(v), median=median, max=max(v))


def outside(value, ref):
    """'below' / 'above' the reference range, or None."""
    if ref is None or not isinstance(value, (int, float)):
        return None
    return 'below' if value < ref['min'] else 'above' if value > ref['max'] else None


LEGEND = ('Colours (they follow your edits): BLUE = below the vanilla minimum, ORANGE = above the vanilla '
          'maximum (the "vanilla min / max" rows at the bottom). Name shading: grey = vanilla, '
          'green = Remix, none = extra characters.')


def stat_formula(stat, cells, ref):
    """A min / median / max cell over `cells`."""
    if stat == 'median':
        whole = all(float(ref[k]).is_integer() for k in ('min', 'median', 'max'))
        body = f'SMALL({cells},INT((COUNT({cells})+1)/2))' if whole else f'MEDIAN({cells})'
    else:
        body = f'{stat.upper()}({cells})'
    return f'IF(COUNT({cells})=0,"",{body})'


def knockback_formula(percent, damage, total, kbg, setkb, bkb):
    """knockback() as a cell formula; the arguments are cell names."""
    percent_all = f'({percent}+{total})'
    return (f'IF(ISNUMBER({damage}),ROUND(MIN(2500,(IF(N({setkb})>0,1+N({setkb})*0.5,'
            f'{percent_all}*0.1+{percent_all}*{damage}*0.05)*1.4+18)*{kbg}*0.01+{bkb}),0),"")')


def row_formulas(data, cols, row, kind):
    """{column key: formula} of a move row's calculated cells."""
    at = {key: f'{col_name(i)}{row}' for i, (key, _) in enumerate(cols, 1)}
    out = {}
    if data.get('endlag') is not None and data.get('duration'):
        out['endlag'] = f"{at['duration']}-{data['duration'] - data['endlag']}"
    if data.get('kb0') is None:
        return out
    if kind == 'throw':
        damage = total = at['damage']
    elif kind == 'loop':
        damage, total = at['damage'], '0'
    else:
        damage, total = at['last_damage'], at['total_damage']
        if data['hits'] == 1:
            out['total_damage'] = at['damage']
            if data['last_damage'] == data['damage']:
                out['last_damage'] = at['damage']
            # (else the hitbox that launches furthest isn't the most damaging: its own input)
            total = damage
        else:
            middle = data['total_damage'] - data['damage'] - data['last_damage']
            out['total_damage'] = f"{at['damage']}+{middle}+{damage}"
    for key, percent in (('kb0', 0), ('kb100', 100)):
        # (a loop's hit: its own damage on top of the percent)
        out[key] = knockback_formula(percent, damage, damage if kind == 'loop' else total,
                                     at['kbg'], at['setkb'], at['bkb'])
    return out


GROUPS = (('vanilla', 'Vanilla'), ('remix', 'Remix'), ('own', 'Extra'))
NAME_STYLE = {'vanilla': REFERENCE, 'own': PLAIN, 'remix': REMIX}
STAT_NAMES = ('min', 'median', 'max')


def build(fighters, out, list_remix):
    attrs = {f.name: f.attributes() for f in fighters}
    moves = {name: {f.name: f.move(action, kind) for f in fighters} for name, action, kind in MOVES}
    outliers = []
    members = {g: [f.name for f in fighters if f.group == g] for g, _ in GROUPS}
    listed = [f for f in fighters if list_remix or f.group != 'remix']
    holders = {}

    def group_stats(value):
        """{group: min / median / max} of value(fighter name)."""
        return {g: stats(value(n) for n in members[g]) for g, _ in GROUPS}

    def footer(sheet, refs, keys, group_rows):
        """The min / median / max rows of each group -> {(group, stat): row number}."""
        numbers_of = {}
        for g, label in GROUPS:
            sheet.add([])
            for stat in STAT_NAMES:
                cells = [(f'{label.lower()} {stat}', HEADER)]
                for i, k in enumerate(keys, 1):
                    ref = refs[k][g]
                    formula = None
                    if ref and g in group_rows:
                        first, last = group_rows[g]
                        formula = stat_formula(stat, f'{col_name(i)}{first}:{col_name(i)}{last}', ref)
                    cells.append((ref and ref[stat], HEADER, formula))
                numbers_of[g, stat] = sheet.add(cells)
        return numbers_of

    def note(sheet, row, col, value, ref, value_of):
        """A comment saying why a cell is coloured; value_of: {vanilla name: value}."""
        side = outside(value, ref)
        if not side:
            return
        bound = ref['min'] if side == 'below' else ref['max']
        who = [n for n, v in value_of.items() if v == bound]
        who = ', '.join(who[:3]) + (f' +{len(who) - 3}' if len(who) > 3 else '')
        colour = 'Blue: below' if side == 'below' else 'Orange: above'
        end = 'lowest' if side == 'below' else 'highest'
        sheet.notes[f'{col_name(col)}{row}'] = (f'{colour} the vanilla range. Vanilla {end} is {bound} ({who}), '
                                                f'median {ref["median"]}. (Note written when generated.)')

    def colour(sheet, group_rows, foot, width):
        for g in ('remix', 'own'):
            if g in group_rows:
                sheet.colour(*group_rows[g], 1, width, foot['vanilla', 'min'], foot['vanilla', 'max'])

    def track(group_rows, group, row):
        group_rows[group] = (group_rows.get(group, (row, row))[0], row)

    readme = Sheet('Read me', [110])
    readme.add([('Balance reference: vanilla SSB64 ranges and where each character sits', TITLE)])
    for text in [
        'Grey names are the 12 vanilla fighters: they are the reference. Green names are Remix fighters, plain'
        ' names this repo\'s extra characters.',
        'BLUE cell = below the vanilla range, ORANGE = above it. Hover an extra character\'s coloured cell to see'
        ' the vanilla value it is past.',
        'Min / median / max are given for each of the three groups, at the bottom of every tab and in "Ranges".',
        'Outside the range is not automatically wrong, it is a thing to check. "Outliers" lists them all per extra character.',
        'TRY CHANGES: edit damage, angle, base KB, KB growth, set KB, total frames or attributes. Knockback, frames'
        ' after last active, ranges, colours and the Outliers values recalculate. Which rows are listed in Outliers'
        ' and the cell comments are from when the file was made. Regenerating the file discards edits.',
        'Frames count from 1 = the first frame the move is seen. "Total frames" is how long it lasts.',
        'Most attacks update twice on the frame they start, so they skip the animation\'s first frame;'
        ' dash attack, ledge attacks and the rapid jab loop don\'t. The sheet accounts for it.',
        'Landing lag is without z-cancel. Blank = lands normally.',
        'KB at 0% / 100% = knockback on a weight 1.0 target (Mario) that had that percent before the move, no staling.'
        ' Multi-hit moves: the LAST hit\'s (angle, base KB and growth too), with the earlier hits\' damage added'
        ' to the percent.',
        'Hitstun is about KB / 1.875 frames.',
        'Weight is a knockback MULTIPLIER: a higher number means a lighter character that flies further.',
        'Ledge options are counted from the input: leaving the hang plus both parts of the option.',
        'Items: "Item damage %" and "Throw speed" are what the fighter\'s throw gives the item (the item\'s own'
        ' damage and knockback come on top). Item swings show the hitboxes of the fighter\'s own script.',
        'Rolls, getups and techs: "intangible" = the move script makes the fighter intangible or invincible. Distance is'
        ' in game units (the animation\'s own movement, ignoring walls and ledges).',
        'Active frames are those with any hitbox out. "Damage (all hits)" adds the strongest hitbox of each window.',
        'Set KB: when set, knockback ignores the victim percent.',
        'Note "replaced by": the character swaps that normal for a custom action, and the row shows that one.'
        ' Follow-up actions and projectiles are not included.',
        'Only moveset data is read: behaviour done in custom ASM (specials, custom jabs...) is not seen.',
    ]:
        readme.add([(text, WRAP)])

    ranges = Sheet('Ranges', [22, 26] + [14] * 9, freeze=(1, 2))
    ranges.add([(h, HEADER) for h in ['Move', 'Value'] +
                [f'{label} {stat}' for _, label in GROUPS for stat in STAT_NAMES]])

    def add_range(move, value, refs, sheet, column, foot):
        if any(refs.values()):
            ranges.add([move, value] +
                       [(refs[g] and refs[g][stat], PLAIN,
                         f"'{sheet.name}'!{col_name(column)}{foot[g, stat]}" if refs[g] else None)
                        for g, _ in GROUPS for stat in STAT_NAMES])

    # ---- attributes
    attr_names = [a[0] for a in ATTRIBUTES]
    attribute_refs = {a: group_stats(lambda n: attrs[n].get(a)) for a in attr_names}
    attributes_sheet = Sheet('Attributes', [20] + [14] * len(attr_names), freeze=(1, 1))
    attributes_sheet.add([('Character', HEADER)] + [(a, HEADER) for a in attr_names])
    attributes_sheet.notes['A1'] = LEGEND
    group_rows, cell_of = {}, {}
    for f in listed:
        row = attributes_sheet.add([(f.name, NAME_STYLE[f.group])] + [attrs[f.name].get(a) for a in attr_names])
        track(group_rows, f.group, row)
        cell_of[f.name] = row
    attribute_row = dict(cell_of)
    foot = footer(attributes_sheet, attribute_refs, attr_names, group_rows)
    colour(attributes_sheet, group_rows, foot, len(attr_names))
    for i, a in enumerate(attr_names, 1):
        ref = attribute_refs[a]['vanilla']
        value_of = {n: attrs[n].get(a) for n in members['vanilla']}
        for name in members['own']:
            v = attrs[name].get(a)
            note(attributes_sheet, cell_of[name], i, v, ref, value_of)
            if outside(v, ref):
                outliers.append((name, 'Attributes', a, v, ref, None, attributes_sheet, i, cell_of[name], foot))
        add_range('Attributes', a, attribute_refs[a], attributes_sheet, i, foot)
    attributes_sheet.add([])
    for a, _, text in ATTRIBUTES:
        if text:
            attributes_sheet.add([a, text])

    # ---- movement
    movement = {f.name: f.movement() for f in fighters}
    keys = [k for k, _ in MOVEMENT_COLUMNS]
    movement_refs = {k: group_stats(lambda n: movement[n].get(k)) for k in keys}
    movement_sheet = Sheet('Movement', [20] + [15] * len(keys), freeze=(1, 1))
    movement_sheet.add([('Character', HEADER)] + [(h, HEADER) for _, h in MOVEMENT_COLUMNS])
    movement_sheet.notes['A1'] = LEGEND
    group_rows, cell_of = {}, {}

    def jump_formulas(f):
        """Jump heights from the Attributes tab's cells, so that edits there show here."""
        row = attribute_row[f.name]

        def at(attribute):
            return f"Attributes!{col_name(attr_names.index(attribute) + 1)}{row}"

        mul, base, g = at('jump_height_mul'), at('jump_height_base'), at('gravity')
        formulas = {k: rise_formula(f'({v}*{mul}+{base})', g) for k, _, v in JUMP_SPEEDS}
        if f.name not in ANIMATED_DOUBLE_JUMP and movement[f.name].get('double') is not None:
            formulas['double'] = rise_formula(f"((80*{mul}+{base})*{at('djump_height')})", g)
        elif movement[f.name].get('double') is not None:   # animation: only the size changes it
            formulas['double'] = f"ROUND(ROUND({f.anim_rise!r}*{at('size')},6),0)"

        r = len(movement_sheet.rows) + 1

        def mine(key):
            return f'{col_name(keys.index(key) + 1)}{r}'

        count = mine('air_jumps')
        formulas['air_jumps'] = f"MAX(0,{at('jumps')}-1)"
        if movement[f.name].get('air_total') is not None:
            later = f.multi_jumps or MULTI_JUMPS.get(f.name)
            formulas['air_total'] = (
                '+'.join([mine('double')] + [f'IF({count}>{i},{rise_formula(v, g)},0)'
                                             for i, v in enumerate(later, 1)])
                if later else f"{mine('double')}*{count}")

        positions = getattr(f, 'dash_anim', None)
        if positions:
            speed, decel = at('dash_speed'), at('dash_decel')
            total, early = len(positions), sum(p < 7 for p in positions)   # no friction before anim frame 7

            def travelled(frames):
                slowing = f'MAX(0,{frames}-{early})'
                j = f'IF({decel}>0,MIN({slowing},INT({speed}/{decel})),{slowing})'
                return f'MIN({frames},{early})*{speed}+{j}*{speed}-{decel}*{j}*({j}+1)/2'

            anim = ','.join(f'{p:g}' for p in positions)
            to_run = f"SUMPRODUCT(--({{{anim}}}<{at('dash_to_run')}))"
            formulas['dash_run'] = f'ROUND(ROUND({travelled(to_run)},6),0)'
            v = f'(MAX(0,{speed}-{decel}*{total - early})*0.75)'
            friction = f"({GROUND_FRICTION}*{at('traction')})"
            k = f'MAX(0,-INT(-{v}/{friction})-1)'
            formulas['dash_slide'] = (f'ROUND(ROUND({travelled(total)}+IF({friction}>0,'
                                      f'{k}*{v}-{friction}*{k}*({k}+1)/2,0),6),0)')
        return formulas

    for f in listed:
        formulas = jump_formulas(f) if movement[f.name] else {}
        row = movement_sheet.add([(f.name, NAME_STYLE[f.group])] +
                                 [(movement[f.name].get(k), PLAIN, formulas.get(k)) for k in keys])
        track(group_rows, f.group, row)
        cell_of[f.name] = row
    foot = footer(movement_sheet, movement_refs, keys, group_rows)
    colour(movement_sheet, group_rows, foot, len(keys))
    for i, (key, header) in enumerate(MOVEMENT_COLUMNS, 1):
        ref = movement_refs[key]['vanilla']
        value_of = {n: movement[n].get(key) for n in members['vanilla']}
        for name in members['own']:
            v = movement[name].get(key)
            note(movement_sheet, cell_of[name], i, v, ref, value_of)
            if outside(v, ref):
                outliers.append((name, 'Movement', header, v, ref, None, movement_sheet, i, cell_of[name], foot))
        add_range('Movement', header, movement_refs[key], movement_sheet, i, foot)
    movement_sheet.add([])
    for text in MOVEMENT_NOTES:
        movement_sheet.add([text])

    # ---- moves
    move_sheets = []
    for name, _, kind in MOVES:
        cols = columns_for(kind)
        keys = [k for k, _ in cols]
        all_refs = {key: group_stats(lambda n: (moves[name][n] or {}).get(key)) for key in keys}
        sheet = Sheet(name[:31], [20] + [{'windows': 24, 'note': 48}.get(k, 13) for k in keys], freeze=(1, 1))
        sheet.add([('Character', HEADER)] + [(h, HEADER) for _, h in cols])
        sheet.notes['A1'] = LEGEND
        group_rows, cell_of = {}, {}
        for f in listed:
            data = moves[name][f.name]
            if data is None:
                continue
            number = len(sheet.rows) + 1
            formulas = row_formulas(data, cols, number, kind)
            sheet.add([(f.name, NAME_STYLE[f.group])] + [(data.get(k), PLAIN, formulas.get(k)) for k in keys])
            track(group_rows, f.group, number)
            cell_of[f.name] = number
        foot = footer(sheet, all_refs, keys, group_rows)
        colour(sheet, group_rows, foot, len(keys))
        for i, (key, header) in enumerate(cols, 1):
            ref = all_refs[key]['vanilla']
            value_of = {n: (moves[name][n] or {}).get(key) for n in members['vanilla']}
            for who in members['own']:
                if who not in cell_of:
                    continue
                data = moves[name][who]
                v = data.get(key)
                note(sheet, cell_of[who], i, v, ref, value_of)
                if outside(v, ref):
                    outliers.append((who, name, header, v, ref, data.get('note'), sheet, i, cell_of[who], foot))
            add_range(name, header, all_refs[key], sheet, i, foot)
        move_sheets.append(sheet)

    # ---- outliers: linked to the cells, so edits show here
    flags = Sheet('Outliers', [20, 24, 26, 10, 12, 14, 12, 14, 48], freeze=(1, 1), filter_row=True)
    flags.add([(h, HEADER) for h in ('Character', 'Move', 'Value', 'Theirs', 'Vanilla min',
                                     'Vanilla median', 'Vanilla max', 'Side', 'Note')])
    flags.notes['D1'] = ('BLUE = below the vanilla minimum, ORANGE = above the vanilla maximum. The values follow '
                         'edits made in the other tabs; "ok" = now inside the range.')
    order = {f.name: i for i, f in enumerate(fighters)}
    for who, move, what, value, ref, remark, sheet, column, at, foot in sorted(outliers, key=lambda o: order[o[0]]):
        n = len(flags.rows) + 1
        source = f"'{sheet.name}'!{col_name(column)}"
        side = outside(value, ref)
        flags.add([who, move, what, (value, PLAIN, f'{source}{at}'),
                   (ref['min'], PLAIN, f"{source}{foot['vanilla', 'min']}"),
                   (ref['median'], PLAIN, f"{source}{foot['vanilla', 'median']}"),
                   (ref['max'], PLAIN, f"{source}{foot['vanilla', 'max']}"),
                   (side, PLAIN, f'IF(D{n}<E{n},"below",IF(D{n}>G{n},"above","ok"))'), remark])
    if outliers:
        last = len(flags.rows)
        flags.formats += [(f'D2:D{last}', 'D2<E2', 0), (f'D2:D{last}', 'D2>G2', 1)]

    save_xlsx(out, [readme, flags, ranges, attributes_sheet, movement_sheet] + move_sheets)
    return len(outliers)


def main():
    root = os.path.dirname(APPENDER)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--rom', help='built ROM (default: ssb64asm_extra.z64 next to the log)')
    ap.add_argument('--log', help="that build's output.log (default: the repo's)")
    ap.add_argument('--out', default='balance.xlsx')
    ap.add_argument('--chars', nargs='*', help='extra characters to list (default: all in extra_characters/)')
    ap.add_argument('--no-remix', dest='remix', action='store_false',
                    help="don't list Smash Remix's fighters (their ranges are still given)")
    ap.add_argument('--sym', help="that build's symbol file (default: logfile.log next to the log)")
    args = ap.parse_args()

    logs = [p for d in (root, APPENDER) for p in [os.path.join(d, 'output.log')] if os.path.exists(p)]
    log_path = args.log or (max(logs, key=os.path.getmtime) if logs else None)
    # the build writes ssb64asm_extra.z64 next to its output.log and logfile.log
    rom_path = args.rom
    if not rom_path and log_path:
        built = os.path.join(os.path.dirname(os.path.abspath(log_path)), 'ssb64asm_extra.z64')
        rom_path = built if os.path.exists(built) else None
    if not rom_path or not log_path:
        ap.error('no built ROM / output.log found: build first, or give --rom and --log')

    rom = Rom(rom_path)
    ids = character_ids(log_path)
    bases, own = base_fighters(root)
    extra = set(own)
    if args.chars:
        own = [c.upper() for c in args.chars]
        extra |= set(own)
    symbols = args.sym or os.path.join(os.path.dirname(os.path.abspath(log_path)), 'logfile.log')
    table = replace_table_address(symbols) if os.path.exists(symbols) else None
    if table is not None and not matches_rom(rom, symbols, ids):
        ap.error(f'{symbols} is from another build than {rom_path}: give the matching --rom / --log / --sym')
    if table is None:
        print(f'warning: no action_replace_map symbol in {symbols}: replaced normals are not followed')
    fighters = [Fighter(rom, i, n, n, 'vanilla') for i, n in enumerate(VANILLA)]
    for name in own:
        if name in ids:
            fighters.append(Fighter(rom, ids[name], name, bases.get(name), 'own', table,
                                    replaced_names(root, name)))
            fighters[-1].multi_jumps = config_multi_jumps(root, name)
        else:
            print(f'{name}: not in {log_path}, skipped')
    for name, cid in ids.items():
        base = bases.get(name)
        # (polygons and RANDOM are left out)
        if name in extra or name == 'RANDOM' or base not in VANILLA or (name.startswith('N') and name[1:] in ids):
            continue
        fighters.append(Fighter(rom, cid, name, base, 'remix', table))
    # listed in the groups' order: vanilla, Remix, extra
    order = [g for g, _ in GROUPS]
    fighters.sort(key=lambda f: order.index(f.group))
    print(f'ROM {rom_path}\nlog {log_path}')
    count = build(fighters, args.out, args.remix)
    listed = sum(args.remix or f.group != 'remix' for f in fighters)
    print(f'{args.out}: {listed} fighters listed, {count} values outside the vanilla range')


if __name__ == '__main__':
    main()
