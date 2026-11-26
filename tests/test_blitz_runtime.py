"""Execute compiled Blitz callbacks offline with explicit engine boundaries.

Run with a freshly matched --rom/--symbols pair. This validates actual compiled
MIPS, native event parsing, lifetime and reflection; it does not establish live
emulator acceptance, stage feel or visual quality.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from blitz_mips import CompiledRom, Mips, STOP, symbols, float_word, word_float
from SSB import N64, SSBtbl
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.blitz_humanoid.profile import load_profile, target
from scripts.blitz.moves import MELEE_ACTIONS, schedule
from scripts.blitz.bindings import SLOTS

CONFIG = None
PACKAGE = ROOT / 'extra_characters/Blitz'
GOBJ, PLAYER, HEAD, HAND = 0x81000000, 0x81001000, 0x81003000, 0x81003200
TOP, ATTR = 0x81003400, 0x81003800
WP_GOBJ, WP, WP_DOBJ, MODEL = 0x81005000, 0x81005400, 0x81005800, 0x81200000
ATTACKS, STRIDE, SCRIPT = 0x294, 0xC4, 0x868


def constants(name):
    return {key: int(value, 0) for key, value in re.findall(
        r'constant\s+(\w+)\((0x[0-9A-Fa-f]+|\d+)\)', (PACKAGE / name).read_text())}


def matrix_product(left, right):
    return [[sum(left[row][k]*right[k][col] for k in range(4))
             for col in range(4)] for row in range(4)]


def native_matrix(translation=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1)):
    rx, ry, rz = rotation
    sx, sy, sz = math.sin(rx), math.sin(ry), math.sin(rz)
    cx, cy, cz = math.cos(rx), math.cos(ry), math.cos(rz)
    rows = [[cy*cz, sx*sy*cz-cx*sz, cx*sy*cz+sx*sz, translation[0]],
            [cy*sz, sx*sy*sz+cx*cz, cx*sy*sz-sx*cz, translation[1]],
            [-sy, sx*cy, cx*cy, translation[2]], [0, 0, 0, 1]]
    return [[value*(scale[col] if col < 3 else 1) for col, value in enumerate(row)]
            for row in rows]


@unittest.skipUnless(CONFIG, 'Requires a freshly built ROM and matching symbols')
class BlitzCompiledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        capture = json.loads((CONFIG.rom.parent / 'build.json').read_text(encoding='utf-8-sig'))
        for path, field in ((CONFIG.rom, 'rom_sha256'), (CONFIG.symbols, 'symbols_sha256')):
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != capture[field].lower():
                raise AssertionError(f'{path.name} SHA256 differs from companion build manifest')
        cls.rom = CompiledRom(CONFIG.rom)
        cls.labels = symbols(CONFIG.symbols)
        cls.own_struct = cls.labels['Character.BLITZ_character_struct']
        cls.own_id = cls.rom.fighter_id(cls.own_struct)
        cls.md, cls.moves = constants('model_data.asm'), constants('moves_data.asm')
        export = json.loads(Path(capture['export_manifest']).read_text(encoding='utf-8-sig'))
        cls.export_report = json.loads(Path(export['exporter_report']).read_text())
        cls.reports = cls.export_report['animations']
        if set(cls.reports) != set(SLOTS):
            raise AssertionError('Final compiled runtime tests require all 73 exported Action slots')
        cls.table = SSBtbl.fromROM(N64(cls.rom.data))

    def label(self, scope, name):
        label = f'Blitz{scope}.{name}'
        self.assertIn(label, self.labels, f'Final full-phase build is missing {label}')
        return self.labels[label]

    def fixture(self, *, action=0xA, facing=1):
        cpu = Mips(self.rom)
        cpu.map(GOBJ, bytes(0x10000))
        cpu.write(GOBJ + 0x84, PLAYER)
        cpu.write(GOBJ + 0x74, TOP)
        cpu.write(PLAYER + 4, GOBJ)
        cpu.write(PLAYER + 8, self.own_id)
        cpu.write(PLAYER + 0x24, action)
        cpu.write(PLAYER + 0x44, facing)
        cpu.write(PLAYER + 0x9C8, ATTR)
        cpu.write(ATTR + 0x64, 2)
        for joint in range(30):
            cpu.write(PLAYER + 0x8E8 + joint*4, 0x81008000 + joint*0x100)
        cpu.write(PLAYER + 0x8E8, TOP)
        cpu.write(PLAYER + 0x8E8 + 12*4, HEAD)
        cpu.write(PLAYER + self.md['HAND_STRUCT_OFFSET'], HAND)
        cpu.write(HEAD + 0x50, 0x81800010)
        cpu.write(HAND + 0x50, 0x81800020)
        cpu.float_at(GOBJ + 0x78, 1)
        cpu.write(WP_GOBJ + 0x84, WP)
        cpu.write(WP_GOBJ + 0x74, WP_DOBJ)
        cpu.write(WP + 0x2A0, GOBJ)
        slot = self.rom.word(self.own_struct + 0x34)
        cpu.map(slot, struct.pack('>I', MODEL))
        return cpu

    def boundaries(self, cpu):
        changes = []
        def status(state):
            gobj, action, frame, speed = state.r[4:8]
            changes.append((action, word_float(frame), word_float(speed)))
            state.write(state.read(gobj + 0x84) + 0x24, action)
            state.write(gobj + 0x78, frame)
        cpu.traps[0x800E6F24] = status
        cpu.traps[0x800DEE54] = lambda state: changes.append(('wait/fall',))
        cpu.traps[0x800DEE98] = lambda state: state.write(state.r[4] + 0x14C, 0)
        cpu.traps[0x800DEEC8] = lambda state: state.write(state.r[4] + 0x14C, 1)
        self.effect_boundaries(cpu)
        return changes

    def effect_boundaries(self, cpu):
        """Graphics/audio submission is a boundary; dispatch/timing are real."""
        events = []
        def point(state):
            return tuple(state.float_at(state.r[4] + i*4) for i in range(3))
        def ring(state):
            events.append(('ring', state.float_at(GOBJ + 0x78), point(state),
                           state.r[5], word_float(state.r[6])))
            state.r[2] = 0 # allocation failure is safe; caller stores no handle
        def flash(state):
            events.append(('flash', state.float_at(GOBJ + 0x78), point(state),
                           state.r[5], state.r[6], state.r[7]))
            state.r[2] = 0
        def joint(state):
            right = cpu.read(PLAYER + self.md['HAND_STRUCT_OFFSET'])
            left = cpu.read(PLAYER + self.md['LEFT_HAND_STRUCT_OFFSET'])
            self.assertIn(state.r[4], (right, left))
            value = (130., 700., 12.) if state.r[4] == right else (110., 730., -12.)
            for i, component in enumerate(value):
                state.float_at(state.r[5] + i*4, component)
        cpu.traps[0x800FF3F4], cpu.traps[0x800FDC04] = ring, flash
        cpu.traps[0x800EDF24] = joint
        cpu.traps[0x800269C0] = lambda state: events.append(
            ('sound', state.float_at(GOBJ + 0x78), state.r[4]))
        return events

    def script_fixture(self, slot, *, action=0xE6, facing=1):
        cpu = self.fixture(action=action, facing=facing)
        for name, size in (('hitbox_direction_.apply_direction_.hitbox_dir_table', 80),
                           ('set_hitbox_fgm_.apply_fgm_.hitbox_fgm_table', 48),
                           ('set_hitbox_hitlag_mul.player_table', 48),
                           ('set_hitbox_di_mul.player_table', 48)):
            address = self.labels['Command.' + name]
            cpu.map(address, self.rom.block(address, size))
        cpu.traps[0x800269C0] = lambda state: None # native audio submission
        cpu.traps[0x800EA54C] = lambda state: state.r.__setitem__(2, state.r[5])
        cpu.map(0x801311A0, bytes(0x20))
        toggle = self.labels.get('PokemonAnnouncer.toggle_announcer_')
        if toggle:
            cpu.traps[toggle] = lambda state: state.r.__setitem__(2, 1)
        cpu.float_at(TOP + 0x78, 1)
        cpu.float_at(PLAYER + SCRIPT, 1)
        script = 'BlitzMovesData.' + slot + '_moveset'
        self.assertIn(script, self.labels, f'Final full-phase build is missing {slot}')
        cpu.write(PLAYER + SCRIPT + 4, self.labels[script])
        return cpu

    def test_native_scripts_obey_every_saved_hit_window_and_share_victim_group(self):
        candidates = [(slot, slot, action) for slot, action in MELEE_ACTIONS.items()
                      if slot in self.reports and 'HIT_1_ON' in self.reports[slot]['markers']]
        candidates += [('USP', 'USP_GROUND', 0xEB), ('DSP', 'DSP_GROUND', 0xE6)]
        for script, slot, action in candidates:
            cpu = self.script_fixture(script, action=action)
            markers = schedule(self.reports[slot], ('HIT_1_ON', 'HIT_1_OFF'))
            duration = markers['DURATION']
            for frame in range(duration):
                cpu.float_at(GOBJ + 0x78, frame)
                cpu.run(0x800E02A8, a0=GOBJ) # real native events/timer/parser
                active = markers['HIT_1_ON'] <= frame < markers['HIT_1_OFF']
                hit = PLAYER + ATTACKS
                self.assertEqual(bool(cpu.read(hit)), active, (slot, frame))
                if active:
                    self.assertEqual(cpu.read(hit + 4), 0, (slot, frame))
                    for index in range(1, 3):
                        other = hit + index*STRIDE
                        if cpu.read(other):
                            self.assertEqual(cpu.read(other + 4), 0, (slot, frame, index))

    def test_low_stiff_arm_and_spear_contacts_reach_short_target_in_both_facings(self):
        # Execute native hitbox-vs-hurtbox collision against a short torso
        # spanning native Y49..231. Its forward target is180 units away.
        for script, slot, action in (('JAB1', 'JAB1', 0xBE), ('DASH_ATTACK', 'DASH_ATTACK', 0xC0),
                                    ('DSP', 'DSP_GROUND', 0xE6)):
            for facing in (-1, 1):
                cpu = self.script_fixture(script, action=action, facing=facing)
                timing = schedule(self.reports[slot], ('HIT_1_ON', 'HIT_1_OFF'))
                for frame in range(timing['HIT_1_ON'] + 1):
                    cpu.run(0x800E02A8, a0=GOBJ)
                hit = PLAYER + ATTACKS + STRIDE # deliberate low contact
                joint = cpu.read(hit + 0x14)
                parts, hurt, hurt_joint, hurt_parts = 0x81007000, 0x81007400, 0x81007600, 0x81007800
                # Cached joint transform: native local+Z becomes facing+X.
                lr = float(facing)
                matrix = ((0., 0., lr, 0.), (0., 1., 0., 0.),
                          (-lr, 0., 0., 0.), (0., 0., 0., 1.))
                cpu.write(joint + 4, GOBJ)
                cpu.write(joint + 0x84, parts)
                cpu.write(parts + 5, 1, 1)
                for row in range(4):
                    for col in range(4):
                        cpu.float_at(parts + 0x50 + (col*4 + row)*4, matrix[row][col])
                cpu.write(hurt + 8, hurt_joint)
                cpu.write(hurt_joint + 0x84, hurt_parts)
                for offset in (5, 6, 7):
                    cpu.write(hurt_parts + offset, 1, 1)
                for axis, half in enumerate((91., 91., 91.)):
                    cpu.float_at(hurt + 0x14 + axis*4, 0.)
                    cpu.float_at(hurt + 0x20 + axis*4, half)
                    cpu.float_at(hurt_parts + 0x90 + axis*4, 1.)
                inverse = ((1., 0., 0., -lr*180), (0., 1., 0., -140.),
                           (0., 0., 1., 0.), (0., 0., 0., 1.))
                for row in range(4):
                    for col in range(4):
                        cpu.float_at(hurt_parts + 0x9C + (col*4 + row)*4, inverse[row][col])
                for axis in range(3):
                    cpu.write(hit + 0x44 + axis*4, cpu.read(hit + 0x18 + axis*4))
                cpu.r[5] = hit + 0x44
                cpu.run(0x800EDF24, a0=joint)
                cpu.write(hit, 2)
                cpu.r[5] = hurt
                cpu.run(0x800EFBA4, a0=hit)
                self.assertTrue(cpu.r[2], (slot, facing))

    def test_all_six_special_dispatches_are_owned(self):
        for side in ('ground', 'air'):
            for family, scope in (('nsp', 'Special'), ('dsp', 'DSP'), ('usp', 'USP')):
                method = f'initial_nsp_{side}_' if family == 'nsp' else f'initial_{side}_'
                expected = self.label(scope, method)
                table = self.labels[f'Character.{side}_{family}.table']
                self.assertEqual(self.rom.word(table + self.own_id*4), expected)

    def test_action_change_dispatch_overrides_shared_moves_only_for_blitz(self):
        hook = self.label('Melee', 'on_action_changed_')
        table = self.labels['Character.on_action_changed.table']
        self.assertEqual(self.rom.word(table + self.own_id*4), hook)
        entry = self.labels['Character.on_action_changed.on_action_changed_hook']
        continuation = self.labels['Character.on_action_changed.on_action_changed_hook._return']
        charge = self.labels['ChargeSmashAttacks.smash_attack_start']
        cpu = self.fixture()
        cpu.r[17] = PLAYER # actual SetStatus dispatch uses s1=FTStruct
        cpu.traps[charge] = lambda state: None # unrelated charged-smash bookkeeping
        expected = {0xBF: (self.label('Melee', 'jab2_main_'), None),
                    0xC0: (None, self.label('Melee', 'dash_physics_')),
                    0x13: (None, self.label('Locomotion', 'turn_run_physics_')),
                    0xA9: (None, 0x800D8BB4), 0xAA: (None, 0x800D8BB4)}
        # Execute the actual compiled per-fighter dispatch, including its delay
        # slots. SetStatus's callback installation is an explicit boundary:
        # restore the real shared-row values before each new action hook.
        for action in (0xBF, 0xC0, 0x13, 0xA9, 0xAA, 0x0A, 0xC3, 0x25, 0x16):
            row = self.rom.data[0xA45D8 + action*20:0xA45D8 + (action+1)*20]
            _, native_main, _, native_physics, _ = struct.unpack('>5I', row)
            cpu.write(PLAYER + 0x9D4, native_main)
            cpu.write(PLAYER + 0x9E0, native_physics)
            cpu.write(PLAYER + 0x17C, 0x12345678)
            cpu.write(cpu.r[29] + 0x94, action)
            cpu.write(cpu.r[29] + 0x1C, STOP)
            cpu.run(entry, a0=PLAYER, stop_at=continuation)
            override_main, override_physics = expected.get(action, (None, None))
            self.assertEqual(cpu.read(PLAYER + 0x9D4),
                             native_main if override_main is None else override_main, hex(action))
            self.assertEqual(cpu.read(PLAYER + 0x9E0),
                             native_physics if override_physics is None else override_physics, hex(action))
            self.assertEqual(cpu.read(PLAYER + 0x17C), 0 if action == 0x13 else 0x12345678)
            if action in (0xA9, 0xAA):
                self.assertEqual(native_physics, 0x800D8CCC) # shared rows were not patched
        # A different fighter with no package hook retains its freshly
        # installed callbacks even for the same shared throw action.
        other_id = next(index for index in range(12) if self.rom.word(table + index*4) == 0)
        cpu.write(PLAYER + 8, other_id)
        cpu.write(PLAYER + 0x9D4, 0x81110000)
        cpu.write(PLAYER + 0x9E0, 0x81110004)
        cpu.write(cpu.r[29] + 0x94, 0xA9)
        cpu.run(entry, a0=PLAYER, stop_at=continuation)
        self.assertEqual(cpu.read(PLAYER + 0x9D4), 0x81110000)
        self.assertEqual(cpu.read(PLAYER + 0x9E0), 0x81110004)

    def test_neutral_release_is_once_through_hitlag_and_skipped_ticks(self):
        main, fire = self.label('Special', 'main_'), self.label('Football', 'fire_')
        release = self.moves['NSP_BALL_RELEASE']
        for action in (0xE4, 0xE5):
            for frames in ((1, release-1, release, release, release+1, release+8),
                           (1, release+5, release+5, release+8)):
                cpu = self.fixture(action=action)
                fired = []
                cpu.traps[fire] = lambda state: fired.append(state.float_at(GOBJ + 0x78))
                self.boundaries(cpu)
                for frame in frames:
                    cpu.float_at(GOBJ + 0x78, frame)
                    cpu.run(main, a0=GOBJ)
                self.assertEqual(fired, [next(f for f in frames if f >= release)])
                self.assertEqual(cpu.read(PLAYER + 0x17C), 1)

    def test_neutral_interruption_clears_cursor_but_preserves_owned_weapon(self):
        cpu = self.fixture(action=0xE4)
        changes = self.boundaries(cpu)
        cpu.run(self.label('Special', 'initial_nsp_ground_'), a0=GOBJ)
        self.assertEqual(changes, [(0xE4, 0., 1.)])
        self.assertEqual(cpu.read(PLAYER + 0xA0C), self.label('Special', 'cleanup_'))
        cpu.write(PLAYER + 0x17C, 1)
        cpu.write(PLAYER + 0xADC, WP_GOBJ)
        cpu.run(self.label('Special', 'cleanup_'), a0=GOBJ)
        self.assertEqual(cpu.read(PLAYER + 0x17C), 0)
        self.assertEqual(cpu.read(PLAYER + 0xADC), WP_GOBJ)

    def test_football_allocation_sets_native_owner_and_one_active_limit(self):
        fire = self.label('Football', 'fire_')
        for facing in (-1, 1):
            cpu = self.fixture(action=0xE4, facing=facing)
            allocated = []
            def position(state):
                self.assertEqual(state.r[4], HAND)
                for i, value in enumerate((400., 225., 7.)):
                    state.float_at(state.r[5] + i*4, value)
            def constructor(state):
                self.assertEqual(state.r[4], GOBJ)
                self.assertEqual(state.r[17], PLAYER)
                self.assertEqual(state.r[5], self.label('Football', 'projectile'))
                allocated.append(tuple(state.float_at(state.r[6] + i*4) for i in range(3)))
                state.write(WP + 0x18, facing)
                state.r[2] = WP_GOBJ
            cpu.traps[0x800EDF24], cpu.traps[0x801655C8] = position, constructor
            cpu.run(fire, a0=GOBJ)
            self.assertEqual(allocated, [(400., 225., 0.)])
            self.assertEqual(cpu.read(PLAYER + 0xADC), WP_GOBJ)
            self.assertEqual(cpu.read(WP + 0x2A0), GOBJ)
            self.assertEqual(cpu.read(WP + 0x298), self.label('Football', 'hit_'))
            self.assertEqual(cpu.read(WP + 0x268), self.moves['BALL_LIFETIME'])
            self.assertEqual(cpu.float_at(WP + 0x20), facing*140.)
            self.assertEqual(cpu.float_at(WP + 0x24), -8.)
            cpu.run(fire, a0=GOBJ)
            self.assertEqual(len(allocated), 1)

    def test_native_football_process_is_a_fast_level_pass_with_midrange_short_targets(self):
        fire = self.label('Football', 'fire_')
        profile = load_profile(PACKAGE / 'profile.json')
        main = bytes(self.table[self.rom.word(self.own_struct)].extract('data'))
        # Main can append resident custom dependencies beyond FTAttributes.
        # Read the actual compiled FTData.o_attributes, never infer its start
        # from the resource's tail (which would read walk length as size).
        own_attributes = self.rom.word(self.own_struct + 0x60)
        self.assertEqual(own_attributes, profile['engine']['attribute_offset'])
        own_size = struct.unpack_from('>f', main, own_attributes)[0]
        model = bytes(self.table[self.rom.word(self.own_struct + 0xC)].extract('data'))
        radius = struct.unpack_from('>H', model, self.md['FOOTBALL_PROJECTILE_ATTRIBUTES'] + 0x24)[0]*.5
        kirby = bytes(self.table[0xE5].extract('data'))
        attrs = len(kirby) - 0x348
        short_size = struct.unpack_from('>f', kirby, attrs)[0]
        desc = struct.unpack_from('>iii6f', kirby, attrs + 0x104 + 36)
        self.assertEqual(desc[:3], (6, 2, 1))
        common = target(kirby, attrs + 0x2D4)
        descriptors = target(kirby, common)
        short_model = bytes(self.table[0x148].extract('data'))
        bind_y = sum(struct.unpack_from('>9f', short_model, descriptors + index*44 + 8)[1]
                     for index in range(3))
        for action, slot in ((0xE4, 'NSP_GROUND'), (0xE5, 'NSP_AIR')):
            record = self.rom.block(self.labels['Character.BLITZ_action_array'] + (action - 0xDC)*20, 20)
            index = struct.unpack_from('>H', record)[0] >> 6
            animation_id = self.rom.word(self.rom.word(self.own_struct + 0x64) + index*12)
            tracks = decode_tracks(bytes(self.table[animation_id].extract('data')), 26)
            timing = schedule(self.reports[slot], ('BALL_RELEASE',))
            worlds = []
            for joint in profile['joints']:
                pose = unpack_pose(tracks[joint['index']].sample(timing['BALL_RELEASE']))
                local = native_matrix(pose[3:6], pose[:3], pose[6:])
                worlds.append(local if joint['parent'] is None else matrix_product(worlds[joint['parent']], local))
            hand_index = next(j['index'] for j in profile['joints'] if j['name'] == 'hand.R')
            for facing in (-1, 1):
                cpu = self.script_fixture('DSP', action=action, facing=facing)
                for _ in range(self.moves['DSP_HIT_1_ON'] + 1):
                    cpu.run(0x800E02A8, a0=GOBJ)
                # This native-created attack record is a collision probe only.
                # Its sphere will use actual weapon-process world coordinates.
                hit = PLAYER + ATTACKS + STRIDE
                cpu.float_at(hit + 0x10, radius)
                hand_world = matrix_product(native_matrix(rotation=(0, facing*math.pi/2, 0),
                                                           scale=(own_size,)*3), worlds[hand_index])
                parts = 0x81007000
                cpu.write(HAND + 4, GOBJ)
                cpu.write(HAND + 0x84, parts)
                cpu.write(parts + 5, 1, 1)
                for row in range(4):
                    for col in range(4):
                        cpu.float_at(parts + 0x50 + (col*4 + row)*4, hand_world[row][col])
                spawned = []
                def constructor(state):
                    point = tuple(state.float_at(state.r[6] + axis*4) for axis in range(3))
                    spawned.append(point)
                    for axis, value in enumerate(point):
                        state.float_at(WP_DOBJ + 0x1C + axis*4, value)
                    state.write(WP + 0x18, facing)
                    state.r[2] = WP_GOBJ
                cpu.traps[0x801655C8] = constructor # allocation is the only spawn boundary
                cpu.run(fire, a0=GOBJ) # actual native hand transform and compiled launch
                self.assertEqual(len(spawned), 1)
                # Use the real braced forward-throw pose. Its chest-height
                # release still comes directly from the hand, without offsets.
                self.assertGreaterEqual(spawned[0][1], 380.)
                self.assertLessEqual(spawned[0][1], 440.)
                cpu.write(WP + 0x278, self.label('Football', 'main_'))
                cpu.write(WP + 0x27C, self.label('Football', 'stage_'))
                cpu.write(WP + 0xFC, 1)
                cpu.map(0x80131300, struct.pack('>I', 0x81007A00))
                for offset, bound in ((0x74, 20000), (0x76, -20000), (0x78, 20000), (0x7A, -20000)):
                    cpu.write(0x81007A00 + offset, bound, 2)
                cpu.traps[0x8000DF34] = lambda state: None # graphics animation
                cpu.traps[0x80167A58] = lambda state: state.write(WP + 0x82, 0, 2) # open stage geometry
                cpu.traps[0x8016800C] = lambda state: self.fail('Football expired before target')
                hurt, hurt_joint, hurt_parts = 0x81007400, 0x81007600, 0x81007800
                cpu.write(hurt + 8, hurt_joint)
                cpu.write(hurt_joint + 0x84, hurt_parts)
                for offset in (5, 6, 7):
                    cpu.write(hurt_parts + offset, 1, 1)
                for axis in range(3):
                    cpu.float_at(hurt + 0x14 + axis*4, desc[3 + axis])
                    cpu.float_at(hurt + 0x20 + axis*4, desc[6 + axis]/2)
                    cpu.float_at(hurt_parts + 0x90 + axis*4, short_size)
                intersections, path = {1000: [], 1400: [], 1800: []}, []
                for tick in range(1, 13):
                    cpu.run(0x801662BC, a0=WP_GOBJ) # actual native weapon process integrates motion
                    point = tuple(cpu.float_at(WP_DOBJ + 0x1C + axis*4) for axis in range(3))
                    path.append(point)
                    cpu.write(hit, 2)
                    for axis, value in enumerate(point):
                        cpu.float_at(hit + 0x44 + axis*4, value)
                    for distance in intersections:
                        inverse = native_matrix(translation=(-facing*distance/short_size, -bind_y, 0),
                                                scale=(1/short_size,)*3)
                        for row in range(4):
                            for col in range(4):
                                cpu.float_at(hurt_parts + 0x9C + (col*4 + row)*4, inverse[row][col])
                        cpu.r[5] = hurt
                        cpu.run(0x800EFBA4, a0=hit) # actual native sphere-vs-Kirby hurtbox math
                        if cpu.r[2]:
                            intersections[distance].append(tick)
                details = (slot, facing, radius, spawned, path, intersections)
                self.assertGreaterEqual(sum(bool(ticks) for ticks in intersections.values()), 2, details)
                travel = facing*(path[-1][0] - spawned[0][0])
                descent = spawned[0][1] - path[-1][1]
                self.assertGreater(travel, 1500., details)
                self.assertLess(travel, 1800., details)
                self.assertGreater(descent, 100., details)
                self.assertLess(descent, 160., details)
                self.assertGreater(path[-1][1], 220., details)

    def test_native_football_expiry_clears_original_owner_and_keeps_newer_handle(self):
        cpu = self.fixture()
        main = self.label('Football', 'main_')
        cpu.write(PLAYER + 0xADC, WP_GOBJ)
        cpu.write(WP + 0x268, 2)
        cpu.run(main, a0=WP_GOBJ)
        self.assertEqual((cpu.r[2], cpu.read(WP + 0x268)), (0, 1))
        cpu.run(main, a0=WP_GOBJ)
        self.assertEqual((cpu.r[2], cpu.read(PLAYER + 0xADC)), (1, 0))
        cpu.write(PLAYER + 0xADC, WP_GOBJ + 0x100)
        cpu.run(self.label('Football', 'hit_'), a0=WP_GOBJ)
        self.assertEqual(cpu.read(PLAYER + 0xADC), WP_GOBJ + 0x100)

    def test_owner_death_replacement_and_every_stage_contact_finish_pass(self):
        main, stage = self.label('Football', 'main_'), self.label('Football', 'stage_')
        for action, owner in ((0, self.own_id), (7, self.own_id), (0xA, 7)):
            cpu = self.fixture(action=action)
            cpu.write(PLAYER + 8, owner)
            cpu.write(PLAYER + 0xADC, WP_GOBJ)
            cpu.run(main, a0=WP_GOBJ)
            self.assertEqual((cpu.r[2], cpu.read(PLAYER + 0xADC)), (1, 0))
        for mask in (1, 0x20, 0x400, 0x800):
            cpu = self.fixture()
            cpu.write(PLAYER + 0xADC, WP_GOBJ)
            cpu.traps[0x80167A58] = lambda state: state.write(WP + 0x82, mask, 2)
            cpu.run(stage, a0=WP_GOBJ)
            self.assertEqual((cpu.r[2], cpu.read(PLAYER + 0xADC)), (1, 0))

    def test_native_reflection_keeps_pose_and_original_owner_cleanup(self):
        cpu = self.fixture(facing=-1)
        reflect = self.label('Football', 'reflect_')
        before = (.125, -.25, .5)
        for i, value in enumerate(before):
            cpu.float_at(WP_DOBJ + 0x30 + i*4, value)
        cpu.float_at(WP + 0x20, 92.)
        cpu.float_at(WP + 0x24, 5.)
        cpu.write(WP + 8, GOBJ) # native hit routing installs reflecting fighter
        cpu.write(WP + 0x18, -1)
        cpu.write(PLAYER + 0x850, 0x81007C00)
        cpu.write(0x81007C02, 1, 2)
        cpu.traps[0x8001863C] = lambda state: state.f.__setitem__(0,
            float_word(math.atan2(word_float(state.f[12]), word_float(state.f[14]))))
        cpu.run(reflect, a0=WP_GOBJ)
        self.assertEqual(cpu.float_at(WP + 0x20), -92.)
        self.assertEqual(cpu.float_at(WP + 0x24), 5.)
        self.assertEqual(tuple(cpu.float_at(WP_DOBJ + 0x30 + i*4) for i in range(3)), before)
        self.assertEqual(cpu.read(WP + 0x2A0), GOBJ)
        cpu.write(PLAYER + 0xADC, WP_GOBJ)
        cpu.run(self.label('Football', 'hit_'), a0=WP_GOBJ)
        self.assertEqual(cpu.read(PLAYER + 0xADC), 0)

    def test_held_football_window_restores_hand_head_and_item_displays(self):
        display = self.label('Visuals', 'display_')
        for action in (0xE4, 0xE5, 0xE6, 0xEB, 0xBD, 0x25, 0):
            for frame in (0, self.moves['NSP_BALL_SHOW'], self.moves['NSP_BALL_RELEASE']-1,
                          self.moves['NSP_BALL_RELEASE'], self.moves['NSP_DURATION']):
                cpu = self.fixture(action=action)
                cpu.float_at(GOBJ + 0x78, frame)
                item = cpu.read(PLAYER + 0x8E8 + 17*4)
                cpu.write(item + 0x50, 0x81800030)
                expected = MODEL + self.md['HELD_FOOTBALL_DISPLAY'] if (
                    action in (0xE4, 0xE5) and self.moves['NSP_BALL_SHOW'] <= frame < self.moves['NSP_BALL_RELEASE']) else 0x81800020
                observed = []
                cpu.traps[0x800F293C] = lambda state: observed.append(state.read(HAND + 0x50))
                cpu.run(display, a0=GOBJ)
                self.assertEqual(observed, [expected])
                self.assertEqual((cpu.read(HAND + 0x50), cpu.read(HEAD + 0x50), cpu.read(item + 0x50)),
                                 (0x81800020, 0x81800010, 0x81800030))

    def test_ground_air_transitions_keep_event_and_single_hit_records(self):
        for action in (0xE4, 0xE5, 0xE6, 0xE7):
            cpu = self.fixture(action=action)
            self.boundaries(cpu)
            cpu.write(PLAYER + 0x17C, 1)
            cpu.write(PLAYER + ATTACKS, 0xAABBCCDD)
            for procedure, kinetics in (('depart_', 1), ('land_', 0)):
                cpu.run(self.label('Special', procedure), a0=GOBJ)
                self.assertEqual(cpu.read(PLAYER + 0x14C), kinetics)
                self.assertEqual(cpu.read(PLAYER + 0x17C), 1)
                self.assertEqual(cpu.read(PLAYER + ATTACKS), 0xAABBCCDD)
                self.assertEqual(cpu.read(PLAYER + 0x24), action)

    def test_spear_launch_and_brake_fire_once_and_preserve_air_kinetics(self):
        main = self.label('DSP', 'main_')
        for facing in (-1, 1):
            for airborne in (0, 1):
                cpu = self.fixture(action=0xE7 if airborne else 0xE6, facing=facing)
                self.boundaries(cpu)
                cpu.write(PLAYER + 0x14C, airborne)
                cpu.float_at(GOBJ + 0x78, self.moves['DSP_LAUNCH'])
                cpu.run(main, a0=GOBJ)
                self.assertEqual(cpu.float_at(PLAYER + 0x48), facing*76.)
                self.assertEqual(cpu.float_at(PLAYER + 0x60), 76.)
                self.assertEqual(cpu.read(PLAYER + 0x14C), airborne)
                cpu.float_at(PLAYER + 0x48, 123.)
                cpu.run(main, a0=GOBJ)
                self.assertEqual(cpu.float_at(PLAYER + 0x48), 123.)
                cpu.float_at(GOBJ + 0x78, self.moves['DSP_BRAKE'] + 1)
                cpu.run(main, a0=GOBJ)
                self.assertEqual(cpu.float_at(PLAYER + 0x48), 0.)
                self.assertEqual(cpu.float_at(PLAYER + 0x60), 0.)
                self.assertEqual(cpu.read(PLAYER + 0x17C), 2)
                cpu.run(self.label('DSP', 'cleanup_'), a0=GOBJ)
                self.assertEqual(cpu.read(PLAYER + 0x17C), 0)

    def test_pass_catch_launch_is_once_and_commits_jumps(self):
        for facing in (-1, 1):
            for side, action in (('ground', 0xEB), ('air', 0xEE)):
                cpu = self.fixture(facing=facing)
                changes = self.boundaries(cpu)
                cpu.run(self.label('USP', f'initial_{side}_'), a0=GOBJ)
                self.assertEqual(changes, [(action, 0., 1.)])
                self.assertEqual(cpu.read(PLAYER + 0x148, 1), 2)
                self.assertEqual(cpu.read(PLAYER + 0xA0C), self.label('USP', 'cleanup_'))
                cpu.float_at(GOBJ + 0x78, self.moves['USP_LAUNCH'] + 1)
                cpu.run(self.label('USP', 'main_'), a0=GOBJ)
                self.assertEqual(cpu.float_at(PLAYER + 0x48), facing*16.)
                self.assertAlmostEqual(cpu.float_at(PLAYER + 0x4C), 79.12, places=4)
                self.assertEqual(cpu.read(PLAYER + 0x14C), 1)
                cpu.float_at(PLAYER + 0x4C, 15.)
                cpu.run(self.label('USP', 'main_'), a0=GOBJ)
                self.assertEqual(cpu.float_at(PLAYER + 0x4C), 15.)
                cpu.run(self.label('USP', 'cleanup_'), a0=GOBJ)
                self.assertEqual(cpu.read(PLAYER + 0x17C), 0)
                self.assertEqual(cpu.read(PLAYER + 0x180), 0)

    def test_pass_catch_finishes_helpless_and_lands_with_authored_lag(self):
        cpu = self.fixture(action=0xEB)
        main = self.label('USP', 'main_')
        changes = self.boundaries(cpu)
        falls = []
        cpu.traps[0x801438F0] = lambda state: falls.append((word_float(state.r[5]),
            state.read(state.r[29] + 0x10), word_float(state.read(state.r[29] + 0x14))))
        cpu.float_at(GOBJ + 0x78, self.moves['USP_DURATION'])
        cpu.write(PLAYER + 0x17C, 2)
        cpu.run(main, a0=GOBJ)
        self.assertEqual(len(falls), 1)
        self.assertAlmostEqual(falls[0][0], .65, places=6)
        self.assertEqual(falls[0][1:], (1, .5))
        cpu.run(self.label('USP', 'land_'), a0=GOBJ)
        self.assertEqual(changes[-1], (0x3B, 0., .5))

    def test_catch_ring_flash_and_audio_follow_markers_once_even_with_hitlag_or_skips(self):
        launch, contact = self.moves['USP_LAUNCH'], self.moves['USP_HIT_1_ON']
        sequences = ((1, launch-1, launch, launch, contact-1, contact, contact, contact+2),
                     (1, contact+2, contact+2, contact+3))
        for action in (0xEB, 0xEE):
            for facing in (-1, 1):
                for frames in sequences:
                    cpu = self.fixture(action=action, facing=facing)
                    self.boundaries(cpu)
                    events = self.effect_boundaries(cpu)
                    for axis, value in enumerate((100., 200., 0.)):
                        cpu.float_at(TOP + 0x1C + axis*4, value)
                    for frame in frames:
                        cpu.float_at(GOBJ + 0x78, frame)
                        cpu.run(self.label('USP', 'main_'), a0=GOBJ)
                    ring_tick = next(frame for frame in frames if frame >= launch)
                    catch_tick = next(frame for frame in frames if frame >= contact)
                    self.assertEqual([event for event in events if event[0] == 'ring'],
                                     [('ring', float(ring_tick), (100., 200., 0.), 1, 1.)])
                    self.assertEqual([event for event in events if event[0] == 'flash'],
                                     [('flash', float(catch_tick), (120., 715., 0.), 0,
                                       self.moves['USP_CATCH_FX_STRENGTH'], 0)])
                    self.assertEqual([event for event in events if event[0] == 'sound'],
                                     [('sound', float(ring_tick), self.moves['USP_LAUNCH_SFX']),
                                      ('sound', float(catch_tick), self.moves['USP_CATCH_SFX'])])
                    self.assertEqual(cpu.read(PLAYER + 0x17C), 2)

    def test_catch_interruption_clears_event_cursor_and_suppresses_late_flash(self):
        for launch_first in (False, True):
            cpu = self.fixture(action=0xEB)
            self.boundaries(cpu)
            events = self.effect_boundaries(cpu)
            if launch_first:
                cpu.float_at(GOBJ + 0x78, self.moves['USP_LAUNCH'])
                cpu.run(self.label('USP', 'main_'), a0=GOBJ)
            cpu.run(self.label('USP', 'cleanup_'), a0=GOBJ)
            self.assertEqual(cpu.read(PLAYER + 0x17C), 0)
            self.assertEqual(cpu.read(PLAYER + 0x180), 0)
            cpu.write(PLAYER + 0x24, 0x25) # damage status already replaced the callback
            before = list(events)
            cpu.float_at(GOBJ + 0x78, self.moves['USP_HIT_1_ON'] + 5)
            cpu.run(self.label('USP', 'main_'), a0=GOBJ) # deliberate stale-call probe
            self.assertEqual(events, before)
            self.assertFalse(any(event[0] == 'flash' for event in events))
            self.assertEqual(cpu.read(PLAYER + 0x17C), 0)
            # Re-entry owns a fresh cursor and may dispatch both effects once.
            cpu.run(self.label('USP', 'initial_ground_'), a0=GOBJ)
            events.clear()
            cpu.float_at(GOBJ + 0x78, self.moves['USP_HIT_1_ON'] + 1)
            cpu.run(self.label('USP', 'main_'), a0=GOBJ)
            self.assertEqual([event[0] for event in events], ['ring', 'sound', 'flash', 'sound'])
            self.assertEqual(cpu.read(PLAYER + 0x17C), 2)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom', type=Path, required=True)
    parser.add_argument('--symbols', type=Path, required=True)
    CONFIG = parser.parse_args()
    BlitzCompiledTests.__unittest_skip__ = False
    print(f'ROM SHA256: {hashlib.sha256(CONFIG.rom.read_bytes()).hexdigest()}')
    run = unittest.main(argv=[__file__], verbosity=2, exit=False)
    result = run.result
    print(json.dumps(dict(tests_run=result.testsRun, skipped=len(result.skipped),
                          failures=len(result.failures), errors=len(result.errors),
                          successful=result.wasSuccessful())))
    raise SystemExit(0 if result.wasSuccessful() and not result.skipped else 1)
