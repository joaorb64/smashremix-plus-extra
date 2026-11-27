"""Actual own captured C0 hidden tree/cubic carrier/physical contact checks."""
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import unittest
import numpy as np
from tests import test_subzero_ice as ice
from tests import test_subzero_special_runtime as special
from tests import test_subzero_attacks_runtime as attacks
from tests.blitz_mips import float_word, word_float, CompiledRom
from scripts.blitz_humanoid.animation import unpack_pose
from scripts.subzero.dash_data import DASH, split_body
from scripts.subzero.native_specials import local, multiply, triangles
from scripts.blitz_humanoid.profile import chain, target
from scripts.subzero.dash_native_fixture import root_fixture, hidden_transition, detach_transn, TRANS, PARTS, AOBJS, SCRIPT

PROTOTYPE = None
O, FP, TOP, ATTR = special.O, special.FP, special.TOP, special.ATTR
BODY = 0x81008600


class DashMips(special.SpecialMips):
    def ordinary(self, pc):
        word = self.read(pc, instruction=True)
        if word >> 26 == 17 and (word >> 21) & 31 == 16 and word & 63 == 5:
            self.pc = pc; self.f[(word >> 6) & 31] = self.f[(word >> 11) & 31] & 0x7fffffff
        else:
            super().ordinary(pc)


class DashRom(CompiledRom):
    @staticmethod
    def offset(address):
        # Actual resident animation parser/playback text and its immutable
        # constants, ROM1000 loaded at RAM80000400. The entry at8000CCBC
        # is the captured canonical16-bit parser jump, not a service trap.
        if 0x8000BFE8 <= address < 0x8000E008 or 0x8003DDE0 <= address < 0x8003E000:
            return address-0x7FFFF400
        return CompiledRom.offset(address)


@unittest.skipUnless(ice.ROM and ice.SYMBOLS, 'Set matching SUBZERO_ICE_ROM and SUBZERO_ICE_SYMBOLS')
class SubZeroDashCompiledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        special.SubZeroSpecialCompiledTests.setUpClass.__func__(cls)
        cls.rom = DashRom(ice.ROM)
        cls.profile = json.loads((cls.package/'profile.json').read_text())
        cls.main = (cls.package/'main.bin').read_bytes()
        cls.attrs = cls.rom.word(cls.labels['Character.SUBZERO_character_struct']+0x60)
        cls.size = struct.unpack_from('>f', cls.main, cls.attrs)[0]
        if PROTOTYPE:
            study = Path(PROTOTYPE); cls.author = json.loads((study/'authoring.json').read_text())
            cls.reference = cls.author['native_reference']; cls.native = (study/'animations/DASH_ATTACK.bin').read_bytes()
            cls.body = (study/'body-animation.bin').read_bytes(); cls.geometry = json.loads((study/'packed-dash-audit.json').read_text())
        else:
            if not cls.manifest.get('own_dash'):
                raise unittest.SkipTest('Historical capture predates own dash')
            cls.author = cls.manifest['dash_authoring']; cls.reference = cls.author['native_reference']
            cls.native = (cls.package/'animations/DASH_ATTACK.bin').read_bytes()
            cls.body = bytes.fromhex(cls.manifest['dash_body_animation_hex']); cls.geometry = cls.manifest['dash_geometry']
        cls.tracks, cls.root = split_body(cls.native, cls.body, cls.reference)
        cls.root_values = cls.reference['root_values']['tz']; cls.native_root_trace = []

    def fixture(self, facing=1, size=1.):
        original = ice.IceMips; ice.IceMips = DashMips
        try:
            c = special.SubZeroSpecialCompiledTests.fixture(self)
        finally:
            ice.IceMips = original
        c.write(FP+0x24, 0xC0); c.write(FP+0x184, 0); c.write(FP+0xA0C, 0); c.write(FP+0x44, facing & 0xffffffff)
        for engine in range(4, 30):
            c.write(FP+0x8E8+engine*4, 0x81006100+engine*0x80)
        # Actual800E284C/2854 clear one of two four-word collision-search
        # scratch arrays after recording a victim. These are writable runtime
        # work arrays, not ROM text at the overlay's unrelated numeric alias.
        # Seed distinct nonzero controls; only the active group0 indices in
        # the selected array may be cleared by the real native instructions.
        c.map(0x801311A0, struct.pack('>8I', *(0xA1000000+i for i in range(8))))
        c.float_at(self.labels['Size.multiplier_table'], size)
        return c

    def actor_size(self, c, factor):
        address = self.labels['Size.multiplier_table']; c.map(address, self.rom.block(address, 0x60))
        for name in ('KirbyHats.magic_hat_on', 'KirbyHats.taunt_loses_power', 'KirbyHats.spawn_with_hat'):
            c.map(self.labels[name], bytes(16))
        c.r[3] = FP; c.r[10] = 0x8100F000; c.f[0] = float_word(self.size)
        c.run(self.labels['Size.initialize_base_multiplier_table_'])
        c.float_at(address, factor); c.r[17] = FP; c.r[25] = FP+0x80
        c.run(self.labels['Size.adjust_top_joint_and_ecb_'])
        actual = tuple(c.float_at(TOP+0x40+i*4) for i in range(3))
        for value in actual:
            self.assertAlmostEqual(value, self.size*factor, places=5)
        return actual

    def root_actor(self, facing=1, size=1.):
        c = self.fixture(facing, size); actual = self.actor_size(c, size); c.float_at(TOP+0x34, facing*math.pi/2)
        events = root_fixture(self, c, self.main, self.attrs, O=O, FP=FP, TOP=TOP, root_script=self.root)
        c.traps[0x800EB648] = lambda cpu: None  # Only FTParts transform-cache refresh.
        hidden_transition(self, c, FP, self.reference['owned_flags']); self.assertEqual(c.read(FP+0x8EC), TRANS)
        detach_transn(self, c, FP, TOP, BODY)
        c.write(TRANS+0x74, 0xFEFFFFFF); c.float_at(TRANS+0x7C, 0); c.write(TRANS+0x70, SCRIPT); c.write(TRANS+0x6C, AOBJS)
        return c, events, actual

    def test_actual_hidden_selector_reuse_detach_eject_and_lock_clear(self):
        c, events, unused = self.root_actor(); self.assertEqual(events, [('gc_allocate', TRANS)])
        c.run(0x800EB7F4, a0=FP); self.assertEqual(c.read(PARTS+0x100), 0); self.assertEqual(c.read(PARTS+0x205, 1), 0)
        hidden_transition(self, c, FP, self.reference['owned_flags']); self.assertEqual(c.read(TOP+0x10), TRANS)
        detach_transn(self, c, FP, TOP, BODY); hidden_transition(self, c, FP, 1)
        self.assertEqual(c.read(FP+0x8EC), 0); self.assertEqual(c.read(TOP+0x10), BODY); self.assertEqual(c.read(BODY+8), 0)
        self.assertEqual(events[-1], ('gc_eject', TRANS)); self.assertEqual(sum(e[0] == 'gc_allocate' for e in events), 1)

    def test_actual_cubic_carrier_and_native_physics_once_both_facings_sizes(self):
        for facing in (-1, 1):
            for factor in (.5, 1., 2.):
                with self.subTest(facing=facing, size=factor):
                    c, events, actual = self.root_actor(facing, factor); previous = total = 0.
                    hook = self.labels['Command.translation_multiplier_.apply_ground_z_']
                    giant, poison = self.rom.word(hook+0x54), self.rom.word(hook+0x6C)
                    self.assertEqual((giant, poison), (0x3C093F19, 0x3C093FCC))
                    compensation = word_float(((poison if factor < 1 else giant) & 65535) << 16) if factor != 1 else 1.
                    multiplier = c.float_at(self.labels['Command.translation_multiplier_.multiplier_table']+c.read(FP+0xD, 1)*4)
                    self.assertEqual(multiplier, 1.)
                    native_factor = actual[2]*multiplier*compensation
                    for tick in range(41):
                        c.run(0x800E07D4, a0=O)
                        value = c.float_at(TRANS+0x24); self.assertAlmostEqual(value, self.root_values[tick], delta=.003)
                        self.assertAlmostEqual(c.float_at(FP+0x1A4), previous, delta=.003)
                        top_before = tuple(c.read(TOP+offset) for offset in (0x1C, 0x20, 0x24))
                        c.run(0x800D8C14, a0=O)
                        self.assertAlmostEqual(c.float_at(FP+0x60), (value-previous)*native_factor, delta=.004)
                        self.assertAlmostEqual(c.float_at(FP+0x48), (value-previous)*native_factor*facing, delta=.004)
                        self.assertEqual(top_before, tuple(c.read(TOP+off) for off in (0x1C, 0x20, 0x24)))
                        self.assertEqual(c.read(BODY+0x14), TOP); self.assertEqual(c.read(TRANS+0x10), 0)
                        total += c.float_at(FP+0x48); previous = value
                        self.native_root_trace.append(dict(frame=tick, facing=facing, optional_size=factor,
                            actual_top_scale=actual, transn_z=value, local_ground_speed=c.float_at(FP+0x60),
                            world_x_velocity=c.float_at(FP+0x48), cumulative_velocity=total, position_integration_executed=False))
                    self.assertAlmostEqual(total, self.root_values[-1]*native_factor*facing, delta=.02)

    def test_compiled_binding_keeps_native_callbacks_and_exact_mixed_tree(self):
        status = 0x80128DD8+0xC0*20
        self.assertEqual([self.rom.word(status+i*4) for i in range(1, 5)], self.reference['callbacks'])
        params = self.labels['Character.SUBZERO_param_array']+(self.rom.word(status) >> 22)*12
        file_id, script, flags = [self.rom.word(params+i*4) for i in range(3)]
        ids = {name: int(value, 16) for name, value in re.findall(r'constant SUBZERO_ANIM_(\w+)\(0x([\da-fA-F]+)\)', (self.package.parent/'File.asm').read_text())}
        self.assertEqual((file_id, script, flags), (ids['DASH_ATTACK'], self.labels['SubZeroDashData.dash_attack'], 0x40000001))
        from SSB import N64, SSBtbl
        self.assertEqual(bytes(SSBtbl.fromROM(N64(self.rom.data))[file_id].extract('data')), self.native)

    def test_real_parser_actual_shoulder_forearm_surfaces_shared_hitgroup_and_size(self):
        fields = set(chain((self.package/'character.bin').read_bytes(), self.profile['donor']['character']['table_head']))
        model = (self.package/'character.bin').read_bytes()
        for facing in (-1, 1):
            for factor in (.5, 1., 2.):
                c = self.fixture(facing, factor); actual = self.actor_size(c, factor)
                c.float_at(FP+0x868, 1); c.write(FP+0x86C, self.labels['SubZeroDashData.dash_attack'])
                for tick in range(41):
                    c.float_at(O+0x78, tick); c.run(0x800E02A8, a0=O)
                    worlds = []
                    for j in self.profile['joints']:
                        m = np.asarray(local(unpack_pose(self.tracks[j['index']].sample(tick))))
                        worlds.append(m if j['parent'] is None else worlds[j['parent']] @ m)
                    for index, name in enumerate(('upper_arm.R', 'forearm.R')):
                        hit = FP+0x294+index*0xC4; active = DASH['on'] <= tick < DASH['off']
                        self.assertEqual(bool(c.read(hit)), active)
                        if not active:
                            continue
                        box = self.geometry['physical_bounds'][name]; joint = box['joint_index']; node = c.read(FP+0x8E8+box['engine_joint']*4)
                        self.assertEqual(c.read(hit+0x14), node); self.assertAlmostEqual(c.float_at(hit+0x24), box['radius_native']*factor)
                        self.assertEqual((c.read(hit+4), c.read(hit+0x10), c.read(hit+0x28)), (0, 0, DASH['angle']))
                        if factor == 1:
                            self.assertEqual(c.read(hit+0xC), DASH['damage'])
                        field = self.profile['descriptor']['high_offset']+joint*self.profile['descriptor']['stride_bytes']+4
                        self.assertIn(field, fields)
                        points = np.asarray([p for tri in triangles(model, target(model, field), self.profile['donor']['character']['table_head']) for p, color in tri])
                        prefix = np.asarray(local([0, facing*math.pi/2, 0, 700, 300, 20, *actual])); matrix = prefix @ worlds[joint]
                        cache = 0x8100D000+index*0x100; c.write(node+4, O); c.write(node+0x84, cache); c.write(cache+5, 1, 1)
                        for r in range(4):
                            for col in range(4):
                                c.float_at(cache+0x50+(col*4+r)*4, float(matrix[r, col]))
                        for axis in range(3):
                            c.write(hit+0x44+axis*4, c.read(hit+0x18+axis*4))
                        c.r[5] = hit+0x44; c.run(0x800EDF24, a0=node)
                        center = np.asarray([c.float_at(hit+0x44+i*4) for i in range(3)])
                        cloud = points @ matrix[:3, :3].T+matrix[:3, 3]
                        self.assertLessEqual(float(np.linalg.norm(cloud-center, axis=1).max()), c.float_at(hit+0x24))
                    self.assertTrue(all(c.read(FP+0x294+i*0xC4) == 0 for i in (2, 3)))
                    if tick == DASH['on']:
                        victim = 0x8100E000; c.r[4:8] = [FP, 0, victim, 0]
                        c.write(c.r[29]+0x10, 0); c.write(c.r[29]+0x14, 0); c.run(0x800E26BC)
                        c.r[4:8] = [FP, 0, victim, 0]; c.run(0x800E26BC)
                        for index in range(2):
                            record = FP+0x294+index*0xC4+0x5C
                            self.assertEqual([c.read(record+i*8) for i in range(4)], [victim, 0, 0, 0])
                            self.assertTrue(c.read(record+4) & 0x80000000)
                        self.assertEqual([c.read(0x801311A0+i*4) for i in range(8)],
                                         [0, 0, *[0xA1000000+i for i in range(2, 8)]])
                self.assertFalse(any(c.read(self.labels['Freeze.entries']+i, 1) for i in range(8*0x3C)))

    def test_native_finite_end_map_and_interruption_reset(self):
        c = self.fixture(); calls = []; c.traps[0x8013E1C8] = lambda cpu: calls.append('wait')
        for tick in (40., 1.):
            c.float_at(O+0x78, tick); c.run(0x800D94C4, a0=O); self.assertEqual(calls, [])
        c.float_at(O+0x78, 0); c.run(0x800D94C4, a0=O); self.assertEqual(calls, ['wait'])
        for floor in (0, 1):
            c = self.fixture(); calls = []; c.traps[0x800DDE50] = lambda cpu: cpu.r.__setitem__(2, floor)
            c.traps[0x8013F9E0] = lambda cpu: calls.append('fall'); c.run(0x800DDF44, a0=O)
            self.assertEqual(calls, [] if floor else ['fall'])
        c = self.fixture(); c.float_at(FP+0x868, 1); c.write(FP+0x86C, self.labels['SubZeroDashData.dash_attack'])
        for tick in range(10):
            c.float_at(O+0x78, tick); c.run(0x800E02A8, a0=O)
        self.assertTrue(c.read(FP+0x294)); c.write(FP+0x24, 0x34); c.run(0x800E8518, a0=O)
        self.assertTrue(all(c.read(FP+0x294+i*0xC4) == 0 for i in range(4)))
