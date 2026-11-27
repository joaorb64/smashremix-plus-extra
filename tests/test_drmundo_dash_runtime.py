"""Actual own captured C0 hidden tree/cubic carrier/physical contact checks."""
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import unittest
import numpy as np
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tests import test_drmundo_recovery_runtime as native
from tests.blitz_mips import float_word, word_float, CompiledRom
from scripts.blitz_humanoid.animation import unpack_pose
from scripts.drmundo.dash_data import DASH, split_body
from scripts.drmundo.native_recovery import local, multiply, triangles
from scripts.blitz_humanoid.profile import chain, target
from scripts.drmundo.dash_native_fixture import root_fixture, hidden_transition, detach_transn, TRANS, PARTS, AOBJS, SCRIPT
from scripts.drmundo.probe_grab_anchor import AnchorMips

CONFIG=None
PROTOTYPE = None
O, FP, TOP, ATTR = native.O, native.FP, native.TOP, native.ATTR
BODY = 0x81008600
TOP_PARTS=0x81012400


class DashMips(AnchorMips):
    """The same character-owned native ABS/CVT/DIVU instruction semantics."""
    def write(self,address,value,size=4):
        try:return super().write(address,value,size)
        except AssertionError as error:
            raise AssertionError(f'{error}; actualPC={self.pc:#x} a0..a3={list(map(hex,self.r[4:8]))} ra={self.r[31]:#x} sp={self.r[29]:#x}')from error


class DashRom(CompiledRom):
    @staticmethod
    def offset(address):
        # Actual resident animation parser/playback text and its immutable
        # constants, ROM1000 loaded at RAM80000400. The entry at8000CCBC
        # is the captured canonical16-bit parser jump, not a service trap.
        if 0x8000BFE8 <= address < 0x8000E008 or 0x8003DDE0 <= address < 0x8003E000:
            return address-0x7FFFF400
        return CompiledRom.offset(address)


@unittest.skipUnless(CONFIG, 'Requires the matching own captured --rom and --symbols')
class MundoDashCompiledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        native.MundoRecoveryCompiledTests.setUpClass.__func__(cls)
        cls.rom = DashRom(CONFIG.rom)
        cls.profile = json.loads((cls.package/'profile.json').read_text())
        cls.main = (cls.package/'main.bin').read_bytes()
        cls.attrs = cls.rom.word(cls.labels['Character.DRMUNDO_character_struct']+0x60)
        cls.size = struct.unpack_from('>f', cls.main, cls.attrs)[0]
        if PROTOTYPE:
            study = Path(PROTOTYPE); cls.author = json.loads((study/'authoring.json').read_text())
            cls.reference = cls.author['native_reference']; cls.native = (study/'animations/DASH_ATTACK.bin').read_bytes()
            cls.body = (study/'body-animation.bin').read_bytes(); cls.geometry = json.loads((study/'packed-dash-audit.json').read_text())
            if not cls.geometry['pass_all']or hashlib.sha256(Path(cls.author['candidate']).read_bytes()).hexdigest()!=cls.author['candidate_sha256']:raise ValueError('Strict saved-source/native audit identity required')
            if any(hashlib.sha256((cls.package/name).read_bytes()).hexdigest()!=expected for name,expected in cls.author['baseline229_files'].items()):raise ValueError('Prototype requires exact own229 captured source files')
        else:
            if not cls.manifest.get('own_dash'):
                raise unittest.SkipTest('Historical capture predates own dash')
            cls.author = cls.manifest['dash_authoring']; cls.reference = cls.author['native_reference']
            cls.native = (cls.package/'animations/DASH_ATTACK.bin').read_bytes()
            cls.body = bytes.fromhex(cls.manifest['dash_body_animation_hex']); cls.geometry = cls.manifest['dash_geometry']
        cls.tracks, cls.root = split_body(cls.native, cls.body, cls.reference)
        cls.root_values = cls.reference['root_values']['tz']; cls.native_root_trace = []

    def fixture(self, facing=1, size=1.):
        c = native.MundoRecoveryCompiledTests.fixture(self);c.__class__=DashMips;c.rom=self.rom
        c.map(0x81010000,bytes(0x4000));c.write(FP+0x24, 0xC0); c.write(FP+0x184, 0); c.write(FP+0xA0C, 0); c.write(FP+0x44, facing & 0xffffffff)
        # Bone0 already is the real TopN. Native800EDF40 first reads that
        # DObj's owner at+4, then its FP at owner+84; the earlier fault was
        # this missing owner, not a missing/fabricated hand joint.
        self.assertEqual(c.read(FP+0x8E8),TOP)
        c.write(TOP+4,O);c.write(TOP+0x14,1);c.write(TOP+0x84,TOP_PARTS)
        c.write(FP+0x78,TOP+0x1C) # real coll_data.p_translate, as in the own grab fixture
        for engine in range(4, 30):
            c.write(FP+0x8E8+engine*4, 0x81006100+engine*0x80)
        # Actual800E284C/2854 clear one of two four-word collision-search
        # scratch arrays after recording a victim. These are writable runtime
        # work arrays, not ROM text at the overlay's unrelated numeric alias.
        # Seed distinct nonzero controls; only the active group0 indices in
        # the selected array may be cleared by the real native instructions.
        c.map(0x801311A0, struct.pack('>8I', *(0xA1000000+i for i in range(8))))
        c.float_at(self.labels['Size.multiplier_table'], size)
        c.random_requests=[];c.sound_requests=[];c.effect_requests=[]
        # Global.asm pins these services. Native motion opcodes, attribute
        # selection, contact parsing and all collision/root instructions run.
        # Only RNG selection and sound playback are deterministic AV boundaries.
        def random_int(cpu,target):
            count=cpu.r[4];caller=cpu.r[31]-8
            self.assertGreater(count,0);self.assertLessEqual(count,0x7FFFFFFF)
            self.assertEqual(self.rom.word(caller),0x0C000000|((target>>2)&0x3FFFFFF))
            if caller==0x800DF9D4:
                self.assertEqual(count,3);self.assertEqual(self.rom.word(caller+4),0x24040003)
            c.random_requests.append(dict(frame=cpu.float_at(O+0x78),target=hex(target),caller=hex(caller),range=count,result=0))
            cpu.r[2]=0
        for target in (0x80018994,0x80018A30):c.traps[target]=lambda cpu,target=target:random_int(cpu,target)
        def sound(cpu):
            self.assertLessEqual(cpu.r[4],0xFFFF)
            c.sound_requests.append(dict(frame=cpu.float_at(O+0x78),fgm=cpu.r[4]));cpu.r[2]=0
        c.traps[0x800269C0]=sound
        def effect(cpu):
            # Original native GFX opcode/argument decoding still executes;
            # ParamMakeEffect's particle allocation/graphics output is IO.
            self.assertEqual(self.rom.word(0x800DFBBC),0x0C03AAF7)
            self.assertEqual((cpu.r[31],cpu.r[4],cpu.r[5],cpu.r[6]),(0x800DFBC4,O,19,0)) # joint INDEX0; FP+8E8 below is its genuineTopN
            self.assertEqual(cpu.float_at(O+0x78),6.)
            self.assertEqual((cpu.read(FP+0x8E8),cpu.read(TOP+4),cpu.read(TOP+0x14)),(TOP,O,1))
            offset=[cpu.float_at(cpu.r[7]+axis*4)for axis in range(3)]
            range_ptr=cpu.read(cpu.r[29]+0x10);scatter=[cpu.float_at(range_ptr+axis*4)for axis in range(3)]
            self.assertEqual((offset,scatter),([0.,0.,0.],[0.,0.,0.]))
            self.assertEqual([cpu.read(cpu.r[29]+value)for value in (0x14,0x18,0x1C)],[cpu.read(FP+0x44),0,0])
            c.effect_requests.append(dict(frame=6,effect=19,bone=0,genuine_topn=hex(TOP),local_offset=offset,range=scatter,facing=cpu.read(FP+0x44),allocated=False))
            cpu.r[2]=0
        c.traps[0x800EABDC]=effect
        effect_owner=self.labels['Accessibility.ParamMakeEffect.gobj']
        self.assertEqual(self.rom.word(effect_owner),0)
        c.map(effect_owner,self.rom.block(effect_owner,4))
        c.effect_owner=effect_owner
        c.effect_neighbor_sentinels={address:self.rom.word(address)for address in (effect_owner-4,effect_owner+4)}
        # Every caller, including finite/interruption-only cases, requires a
        # constructed actor. Previously only the contact case initialized its
        # native Size/TRS cache, leaving the finite case on an invalid zero
        # cache/scale path through an unrelated unmapped trig helper.
        c.actual_top_scale=self.actor_size(c,size)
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
        # Same explicit cached-transform boundary as the actual contact DObjs:
        # cache the existing TopN's real TRS after the native Size constructor.
        # All native point-transform instructions still execute.
        matrix=np.asarray(local(tuple(c.float_at(TOP+offset)for offset in (0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48))))
        c.write(TOP_PARTS+5,1,1)
        for row in range(4):
            for column in range(4):c.float_at(TOP_PARTS+0x50+(column*4+row)*4,float(matrix[row,column]))
        point=0x81012700;source=np.array((11.,17.,23.))
        for axis,value in enumerate(source):c.float_at(point+axis*4,float(value))
        c.r[5]=point;c.run(0x800EDF24,a0=TOP)
        expected=matrix[:3,:3]@source+matrix[:3,3]
        self.assertLess(float(np.linalg.norm(np.array([c.float_at(point+axis*4)for axis in range(3)])-expected)),.0001)
        return actual

    def root_actor(self, facing=1, size=1.):
        c = self.fixture(facing, size); actual = c.actual_top_scale; c.float_at(TOP+0x34, facing*math.pi/2)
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
        params = self.labels['Character.DRMUNDO_param_array']+(self.rom.word(status) >> 22)*12
        file_id, script, flags = [self.rom.word(params+i*4) for i in range(3)]
        ids = {name: int(value, 16) for name, value in re.findall(r'constant DRMUNDO_ANIM_(\w+)\(0x([\da-fA-F]+)\)', (CONFIG.rom.parent/'File.asm').read_text())}
        self.assertEqual((file_id, script, flags), (ids['DASH_ATTACK'], self.labels['DrMundoDashData.dash_attack'], 0x40000001))
        from SSB import N64, SSBtbl
        self.assertEqual(bytes(SSBtbl.fromROM(N64(self.rom.data))[file_id].extract('data')), self.native)

    def test_real_parser_actual_cleaver_shoulder_surfaces_shared_hitgroup_and_size(self):
        fields = set(chain((self.package/'character.bin').read_bytes(), self.profile['donor']['character']['table_head']))
        model = (self.package/'character.bin').read_bytes()
        for facing in (-1, 1):
            for factor in (.5, 1., 2.):
                c = self.fixture(facing, factor); actual = c.actual_top_scale
                c.float_at(FP+0x868, 1); c.write(FP+0x86C, self.labels['DrMundoDashData.dash_attack'])
                for tick in range(41):
                    c.float_at(O+0x78, tick); c.run(0x800E02A8, a0=O)
                    self.assertEqual(c.read(c.effect_owner),0)
                    for address,value in c.effect_neighbor_sentinels.items():self.assertEqual(c.read(address),value)
                    worlds = []
                    for j in self.profile['joints']:
                        m = np.asarray(local(unpack_pose(self.tracks[j['index']].sample(tick))))
                        worlds.append(m if j['parent'] is None else worlds[j['parent']] @ m)
                    for index, name in enumerate(('cleaver', 'shoulder')):
                        hit = FP+0x294+index*0xC4; active = DASH['on'] <= tick < DASH['off']
                        self.assertEqual(bool(c.read(hit)), active)
                        if not active:
                            continue
                        box = self.geometry['physical_bounds'][name]; joint = box['joint_index']; node = c.read(FP+0x8E8+box['engine_joint']*4)
                        self.assertEqual(c.read(hit+0x14), node); self.assertAlmostEqual(c.float_at(hit+0x24), box['radius_native']*factor)
                        self.assertEqual((c.read(hit+4), c.read(hit+0x10), c.read(hit+0x28)), (0, 0, DASH['angle']))
                        if factor == 1:
                            self.assertEqual(c.read(hit+0xC), DASH['damage'] if name=='cleaver' else DASH['shoulder_damage'])
                        field = self.profile['descriptor']['high_offset']+joint*self.profile['descriptor']['stride_bytes']+4
                        self.assertIn(field, fields)
                        actual_triangles=triangles(model,target(model,field),self.profile['donor']['character']['table_head'])
                        if name=='cleaver':
                            from collections import Counter
                            expected=Counter(tuple(sorted(tuple(p)for p in face))for face in self.geometry['saved_source_held_weapon_triangles_native']);available=Counter(tuple(sorted(tuple(p)for p,color in face))for face in actual_triangles)
                            self.assertFalse(expected-available);self.assertEqual(sum(expected.values()),104)
                            points=np.asarray(self.geometry['saved_source_held_weapon_triangles_native'],float).reshape(-1,3)
                        else:points=np.asarray([p for face in actual_triangles for p,color in face])
                        prefix = np.asarray(local([0, facing*math.pi/2, 0, 700, 300, 20, *actual])); matrix = prefix @ worlds[joint]
                        cache = 0x81012000+index*0x100; c.write(node+4, O); c.write(node+0x84, cache); c.write(cache+5, 1, 1)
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
                self.assertEqual(c.heals,[])
                self.assertEqual(len(c.effect_requests),1)
                self.assertTrue(c.random_requests)
                self.assertEqual((c.random_requests[0]['frame'],c.random_requests[0]['caller'],c.random_requests[0]['range']),(0.,'0x800df9d4',3))

    def test_native_finite_end_map_and_interruption_reset(self):
        c = self.fixture(); calls = []; c.traps[0x8013E1C8] = lambda cpu: calls.append('wait')
        for tick in (40., 1.):
            c.float_at(O+0x78, tick); c.run(0x800D94C4, a0=O); self.assertEqual(calls, [])
        c.float_at(O+0x78, 0); c.run(0x800D94C4, a0=O); self.assertEqual(calls, ['wait'])
        for floor in (0, 1):
            c = self.fixture(); calls = []; c.traps[0x800DDE50] = lambda cpu: cpu.r.__setitem__(2, floor)
            c.traps[0x8013F9E0] = lambda cpu: calls.append('fall'); c.run(0x800DDF44, a0=O)
            self.assertEqual(calls, [] if floor else ['fall'])
        c = self.fixture(); c.float_at(FP+0x868, 1); c.write(FP+0x86C, self.labels['DrMundoDashData.dash_attack'])
        for tick in range(10):
            c.float_at(O+0x78, tick); c.run(0x800E02A8, a0=O)
        self.assertTrue(c.read(FP+0x294)); c.write(FP+0x24, 0x34); c.run(0x800E8518, a0=O)
        self.assertTrue(all(c.read(FP+0x294+i*0xC4) == 0 for i in range(4)))


if __name__=='__main__':
    import argparse,sys
    parser=argparse.ArgumentParser();parser.add_argument('--rom',type=Path,required=True);parser.add_argument('--symbols',type=Path,required=True)
    CONFIG,rest=parser.parse_known_args();native.CONFIG=CONFIG
    MundoDashCompiledTests.__unittest_skip__=False
    unittest.main(argv=[sys.argv[0],*rest])
