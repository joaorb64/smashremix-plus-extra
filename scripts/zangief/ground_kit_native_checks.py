"""Focused captured native checks for Zangief's owned crouch/tilt layer.

Uses the existing ordinary26-rig machine harness for construction only; every
attribute, File, body, event and callback comes from this captured Zangief set.
No old prospective event buffer, other fighter body, GPU or live claim.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import sys
import traceback
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'tests'), str(ROOT/'scripts/ssb64_model')]
from SSB import N64, SSBtbl
import model_files as MF
import figatree as FT
from tests.blitz_mips import symbols, float_word, word_float
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.blitz_humanoid.profile import chain
from scripts.zangief import ground_kit_contract as contract
from scripts.zangief.ground_kit_moves import TUNING
from scripts.zangief.pose_coverage import worlds
from scripts.zangief.crouch_data import CROUCH
from scripts.zangief.tilt_data import TILTS
# Reuse only common native26-DObj/AObj construction/interpreter machinery.
from scripts.rodman.kit_native_fixture import (KitRom, KitMips, install_body,
    map_contact_reset_arrays, actor_size, body_pose, fault_context,
    O, FP, TOP, ATTR, NODES, PARTS)

CONFIG = None
RESULT = {}
NEW_ACTIONS = {r['native_action']: s for s, r in CROUCH.items()}
NEW_ACTIONS.update({a: s for s, r in TILTS.items() for a in r['native_actions']})


def read(path):
    return json.loads(Path(path).read_bytes().decode('utf-8-sig'))


def require(condition, message):
    if not condition:
        raise AssertionError(message)


class CapturedGroundKit:
    def __init__(self, capture, baseline):
        self.capture = Path(capture).resolve(); self.baseline = Path(baseline).resolve()
        self.build = read(self.capture/'build.json'); self.old_build = read(self.baseline/'build.json')
        self.package = self.capture/'source-inputs'; self.processed = self.capture/'package'
        self.proof, self.manifest = contract.guard(self.package)
        for name, key in (('File.asm', 'file_definitions_sha256'), ('source-inputs/export-manifest.json', 'source_manifest_sha256')):
            require(contract.sha(self.capture/name) == self.build[key], 'Captured source/File evidence changed')
        for build in (self.build, self.old_build):
            for name, key in (('rom', 'rom_sha256'), ('symbols', 'symbols_sha256')):
                require(contract.sha(build[name]).lower() == build[key].lower(), 'Immutable native capture changed')
        self.rom = KitRom(Path(self.build['rom'])); self.old_rom = KitRom(Path(self.old_build['rom']))
        self.labels = symbols(Path(self.build['symbols'])); self.old_labels = symbols(Path(self.old_build['symbols']))
        self.struct = self.labels['Character.ZANGIEF_character_struct']
        self.old_struct = self.old_labels['Character.ZANGIEF_character_struct']
        self.own_id = self.rom.fighter_id(self.struct)
        require(self.own_id == int(self.build['fighter_id'], 16), 'Printed and actual primary Zangief ID disagree')
        self.table = SSBtbl.fromROM(N64(self.rom.data)); self.old_table = SSBtbl.fromROM(N64(self.old_rom.data))
        self.profile = read(self.package/'profile.json')
        self.files = {name: int(value, 16) for name, value in re.findall(r'constant\s+(ZANGIEF_(?:MAIN|CHARACTER|ANIM_\w+))\((?:0x)?([0-9A-Fa-f]+)\)', (self.capture/'File.asm').read_text())}
        require(set(self.files) == {'ZANGIEF_MAIN', 'ZANGIEF_CHARACTER', *('ZANGIEF_ANIM_'+s for s in self.proof['animations'])} and len(set(self.files.values())) == 19, 'Nineteen distinct actual captured resources required')
        self.resource_rows = []
        for name, index in self.files.items():
            relative = 'main.bin' if name == 'ZANGIEF_MAIN' else 'character.bin' if name == 'ZANGIEF_CHARACTER' else 'animations/'+name[len('ZANGIEF_ANIM_'):]+'.bin'
            binary = bytes(self.table[index].extract('data'))
            require(binary == (self.processed/relative).read_bytes(), 'Actual compiled resource differs from processed capture: '+name)
            if relative.startswith('animations/'):
                require(binary == (self.package/relative).read_bytes(), 'Compiled source model/clip changed: '+name)
            self.resource_rows.append(dict(name=name, actual_File=index, bytes=len(binary), sha256=hashlib.sha256(binary).hexdigest()))
        self.main = bytes(self.table[self.files['ZANGIEF_MAIN']].extract('data'))
        old_main = bytes(self.old_table[self.old_rom.word(self.old_struct)].extract('data'))
        require(self.main == old_main, 'Native ground kit changed old processed Main/attributes')
        self.model = bytes(self.table[self.files['ZANGIEF_CHARACTER']].extract('data'))
        old_model = bytes(self.old_table[self.old_rom.word(self.old_struct+12)].extract('data'))
        require(self.model == old_model, 'Ground kit changed original actual processed model/HUD payload')
        for kind in ('main', 'character'):
            tokens = [line.split()[0] for line in (self.processed/(kind+'_reqlist.txt')).read_text().splitlines() if line.strip() and line.strip() != 'END OF REQ LIST']
            wanted = [self.files['ZANGIEF_CHARACTER'] if token == '${CHARACTER}' else int(token, 16) for token in tokens]
            entry = self.table[self.files['ZANGIEF_'+kind.upper()]]
            self_dependencies = [v[0] for v in struct.iter_unpack('>H', entry.idx)]
            self_blob = self.main if kind == 'main' else self.model
            require(self_dependencies == wanted and len(wanted) == len(chain(self_blob, self.profile['donor'][kind]['resource_head'])), 'Complete captured native resource dependency chain changed: '+kind)
        require(self.rom.word(self.struct) == self.files['ZANGIEF_MAIN'] and self.rom.word(self.struct+12) == self.files['ZANGIEF_CHARACTER'], 'Native character struct selects wrong model/main')
        self.motion = bytes(self.table[self.rom.word(self.struct+4)].extract('data'))
        require(self.motion == bytes(self.old_table[self.old_rom.word(self.old_struct+4)].extract('data')), 'Original native motion/event resource changed')
        offset = self.profile['engine']['attribute_offset']; self.attributes = self.main[offset:offset+self.profile['engine']['attribute_size']]
        self.size = struct.unpack_from('>f', self.attributes)[0]
        self.descriptor = self.model[self.profile['descriptor']['high_offset']:]
        self.rows = {a: self.binding(self.rom, self.struct, self.table, a, self.labels) for a in NEW_ACTIONS}
        self.old_rows = {a: self.binding(self.old_rom, self.old_struct, self.old_table, a, self.old_labels) for a in (*NEW_ACTIONS, 0xA, 0xC6, 0xC8)}
        self.idle = self.binding(self.rom, self.struct, self.table, 0xA, self.labels)
        array = self.labels['Character.ZANGIEF_action_array']
        hold = [0xDC+i for i in range(64) if self.rom.word(array+i*20+4) == self.labels['ZangiefSPD.hold_main_']]
        require(len(hold) == 1, 'Exactly one actual owned native SPD hold action required')
        old_actions = {0xA: 'IDLE', 0xE4: 'SPD_START', 0xE5: 'SPD_AIR_WHIFF', hold[0]: 'SPD_HOLD', hold[0]+1: 'SPD_RECOVERY', 0xEB: 'LARIAT_GROUND', 0xEE: 'LARIAT_AIR', 0x3A: 'FALL_SPECIAL', 0x3B: 'LANDING_SPECIAL'}
        self.old_owned = {a: dict(self.binding(self.rom, self.struct, self.table, a, self.labels), slot=slot) for a, slot in old_actions.items()}
        self.tracks = {s: decode_tracks((self.package/'animations'/(s+'.bin')).read_bytes(), 26) for s in self.proof['animations']}
        self.fighter = MF.load(self.processed/'main.bin', self.processed/'character.bin',
            main_int_head=self.profile['donor']['main']['table_head'], main_ext_head=self.profile['donor']['main']['resource_head'],
            char_int_head=self.profile['donor']['character']['table_head'])
        hi = self.fighter.details['hi']; geometry, _ = MF.decode_model(self.fighter, hi['joints'], hi['mobjs'], [(j.index, j.dl) for j in hi['joints']])
        self.clouds = {}
        for triangle in geometry.tris:
            self.clouds.setdefault(triangle.corners[0][0], set()).update(tuple(c[1]) for c in triangle.corners)
        self.clouds = {j: np.asarray(sorted(points), float) for j, points in self.clouds.items()}

    @staticmethod
    def binding(rom, char, table, action, labels):
        address = 0x80128DD8+action*20 if action < 0xDC else labels['Character.ZANGIEF_action_array']+(action-0xDC)*20
        words = struct.unpack('>5I', rom.block(address, 20)); index = words[0]>>22
        file, event, flags = struct.unpack('>3I', rom.block(rom.word(char+0x64)+index*12, 12))
        return dict(action=action, index=index, file=file, event=event, flags=flags,
            callbacks=words[1:], row_words=words, binary=bytes(table[file].extract('data')))

    def event_pointer(self, row, c):
        event = row['event']
        if event == 0x80000000:
            return 0
        if event >= 0x80000000:
            return event
        require(event < len(self.motion), 'Actual original motion offset exceeds its captured File')
        base = 0x81250000; c.map(base, self.motion)
        return base+event

    def fixture(self, action, facing=1, factor=1.):
        row = self.idle if action == 0xA else self.rows[action]
        c = KitMips(self.rom); c.map(O, bytes(0x10000)); c.map(ATTR, self.attributes)
        c.write(O+0x84, FP); c.write(O+0x74, TOP); c.write(FP+4, O); c.write(FP+8, self.own_id)
        c.write(FP+0x9C8, ATTR); c.write(FP+0x44, facing&0xFFFFFFFF); c.write(FP+0x1B4, 0x8000, 2)
        c.write(FP+0x8E8, TOP); c.write(TOP+4, O); c.write(TOP+0x14, 1); c.write(TOP+0x84, 0x8100E000)
        c.write(FP+0x78, TOP+0x1C); map_contact_reset_arrays(self, c); actor_size(self, c, factor)
        c.traps[0x800EB648] = lambda cpu: None  # Matrix/GPU cache construction boundary.
        c.traps[0x800EA54C] = lambda cpu: cpu.r.__setitem__(2, cpu.r[5])  # Stale-stat selection boundary.
        c.traps[0x80146064] = lambda cpu: cpu.r.__setitem__(2, 0)  # Independent item interrupt unavailable.
        c.status_requests = []; c.facing = facing; c.factor = factor
        def status(cpu):
            requested = cpu.r[5]
            require(cpu.r[4] == O and requested in {0xA, *NEW_ACTIONS}, 'Unexpected actual native status route')
            require((word_float(cpu.r[6]), word_float(cpu.r[7]), cpu.read(cpu.r[29]+0x10)) == (0., 1., 0), 'Native status argument ABI changed')
            selected = self.idle if requested == 0xA else self.rows[requested]
            c.status_requests.append(dict(action=requested, actual_File=selected['file'], event=selected['event'], flags=selected['flags']))
            install_body(self, cpu, selected['binary'], requested, selected['index'], self.event_pointer(selected, cpu), facing)
        c.traps[0x800E6F24] = status
        install_body(self, c, row['binary'], action, row['index'], self.event_pointer(row, c), facing)
        return c

    def advance(self, c):
        c.run(0x800E07D4, a0=O, limit=160000)
        c.run(0x800E02A8, a0=O, limit=160000)


@unittest.skipUnless(CONFIG, 'Explicit fresh43 capture required')
class ZangiefGroundKitNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.context = CapturedGroundKit(CONFIG.capture, CONFIG.baseline)
        c = cls.context
        RESULT.update(source_sha256=c.proof['source_sha256'], rom_sha256=c.build['rom_sha256'],
            symbols_sha256=c.build['symbols_sha256'], fighter_id=hex(c.own_id), resource_rows=c.resource_rows,
            boundaries=['Actual immutable captured19 File/parameter/event identities; no current canonical or ignored study fallback',
                'Existing common26-rig harness supplies DObj/AObj/resource construction only, using this Zangief profile/body/attributes',
                'Native reset/load/body player/script parser and actual ordinary callbacks execute; GPU cache construction, item availability and stale-stat selection are explicit services',
                'Nonzero native joint point API executes using actual decoded model/body transforms and native Size; matrix cache population is supplied',
                'Native group bookkeeping API is tested directly; live collision selection, damage, manual gameplay and full heap/UI allocation remain separate'], cases={})

    def setUp(self):
        self.cpu = None; self.rows = []

    def tearDown(self):
        RESULT['cases'][self.id()] = self.rows
        if self.cpu is not None:
            RESULT['last_native_context'] = fault_context(self.cpu, 'last focused native fixture state')

    def fixture(self, *args, **kwargs):
        self.cpu = self.context.fixture(*args, **kwargs)
        return self.cpu

    def test_01_actual19_resources_10_new_bindings_and_unowned_rows(self):
        x = self.context
        for action, slot in NEW_ACTIONS.items():
            row = x.rows[action]; old = x.old_rows[action]
            self.assertEqual((row['file'], row['flags']), (x.files['ZANGIEF_ANIM_'+slot], 1))
            self.assertEqual(row['binary'], (x.package/'animations'/(slot+'.bin')).read_bytes())
            self.assertEqual(row['callbacks'], old['callbacks'])
            if slot in CROUCH:
                self.assertEqual(row['event'], old['event'])
            else:
                self.assertEqual(row['event'], x.labels['ZangiefGroundKitData.'+slot.lower()])
                self.assertEqual(x.rom.word(row['event']), 0x18000000)
            decoded = FT.load(x.fighter, row['binary'], x.table[row['file']].tbl, row['flags'])
            self.assertEqual((decoded['frames']-1, decoded['loop']), (contract.NEW_SLOTS[slot]['duration'], slot == 'CROUCH_WAIT'))
            self.rows.append(dict(action=action, slot=slot, actual_File=row['file'], flags=1, native_frames=decoded['frames'], callbacks=list(row['callbacks'])))
        for action in (0xC6, 0xC8):
            row = x.binding(x.rom, x.struct, x.table, action, x.labels)
            self.assertEqual(row, x.old_rows[action])
        for action, row in x.old_owned.items():
            slot = row['slot']
            self.assertEqual((row['file'], row['flags']), (x.files['ZANGIEF_ANIM_'+slot], 1))
            self.assertEqual(row['binary'], (x.package/'animations'/(slot+'.bin')).read_bytes())
            self.rows.append(dict(original_action=action, slot=slot, actual_File=row['file'], flags=1, old_binding_exact=True))
        self.assertEqual(len(x.resource_rows), 19)

    def test_02_actual_native_body_player_and_all_new_event_windows(self):
        x = self.context
        representatives = {slot: action for action, slot in NEW_ACTIONS.items()}
        for slot, action in representatives.items():
            c = self.fixture(action); duration = contract.NEW_SLOTS[slot]['duration']; worst = 0.
            for tick in range(duration+1):
                if tick:
                    x.advance(c)
                sample_tick = tick % duration if slot == 'CROUCH_WAIT' else tick
                expected = np.asarray([unpack_pose(x.tracks[slot][i].sample(sample_tick)) for i in range(25)])
                error = float(np.abs(np.asarray(body_pose(c))-expected).max()); worst = max(worst, error)
                self.assertLessEqual(error, 1e-4)
                if slot in TILTS:
                    on, off = TILTS[slot]['markers']['HIT_ON'], TILTS[slot]['markers']['HIT_OFF']
                    boxes = x.proof['hand_spheres'][slot]; active = on <= tick < off
                    for i in range(4):
                        hit = FP+0x294+i*0xC4
                        self.assertEqual(bool(c.read(hit)), active and i < len(boxes))
                        if active and i < len(boxes):
                            self.assertEqual((c.read(hit+4), c.read(hit+8), c.read(hit+12)), (0, boxes[i]['joint'], TUNING[slot]['damage']))
                            self.assertAlmostEqual(c.float_at(hit+0x24), boxes[i]['radius'], places=4)
            self.rows.append(dict(slot=slot, actual_native_frames=duration+1, maximum25_TRS_error=worst, native_script_windows_exact=True))

    def test_03_actual_hand_point_API_source_surfaces_and_Size_once(self):
        x = self.context
        for slot, data in TILTS.items():
            action = data['native_actions'][0]; tick = data['markers']['HIT_ON']
            for facing in (-1, 1):
                for factor in (.5, 1., 2.):
                    c = self.fixture(action, facing, factor)
                    for _ in range(tick):
                        x.advance(c)
                    matrices = [np.asarray(m) for m in worlds(x.profile, x.tracks[slot], tick)]
                    angle = facing*math.pi/2; scale = x.size*factor
                    prefix = np.asarray([[math.cos(angle)*scale, 0, math.sin(angle)*scale, 700], [0, scale, 0, 300], [-math.sin(angle)*scale, 0, math.cos(angle)*scale, 20], [0, 0, 0, 1]])
                    for i, box in enumerate(x.proof['hand_spheres'][slot]):
                        hit = FP+0x294+i*0xC4; joint = box['joint']-4; node = c.read(hit+0x14); cache = PARTS+joint*0x80
                        self.assertEqual(node, c.read(FP+0x8E8+box['joint']*4))
                        matrix = prefix@matrices[joint]; c.write(node+4, O); c.write(node+0x84, cache); c.write(cache+5, 1, 1)
                        for r in range(4):
                            for col in range(4):
                                c.float_at(cache+0x50+(col*4+r)*4, float(matrix[r, col]))
                        for axis in range(3):
                            c.write(hit+0x44+axis*4, c.read(hit+0x18+axis*4))
                        c.r[5] = hit+0x44; c.run(0x800EDF24, a0=node, limit=160000)
                        center = np.asarray([c.float_at(hit+0x44+i*4) for i in range(3)])
                        cloud = x.clouds[joint]@matrix[:3, :3].T+matrix[:3, 3]
                        self.assertLessEqual(float(np.linalg.norm(cloud-center, axis=1).max()), c.float_at(hit+0x24)+1e-4)
                    self.rows.append(dict(slot=slot, tick=tick, facing=facing, Size_factor=factor, actual_nonzero_point_API=True, actual_hand_surfaces_inside_native_radius=True))

    def test_04_actual_shared_Up_group_victim_record_once(self):
        x = self.context; data = TILTS['TILT_U']; c = self.fixture(data['native_actions'][0])
        for _ in range(data['markers']['HIT_ON']):
            x.advance(c)
        victim = 0x8100E800; clang = x.labels['PokemonAnnouncer.clang_announcement_']; toggle = x.labels['PokemonAnnouncer.toggle_announcer_']
        self.assertEqual(x.rom.word(0x800E26D8), 0x08000000|((clang>>2)&0x03FFFFFF))
        self.assertEqual([x.rom.word(p) for p in (0x800E283C, 0x800E2840, 0x800E284C, 0x800E2854)], [0x3C018013, 0x3C018013, 0xAC2011A0, 0xAC2011B0])
        c.map(0x801311A0, struct.pack('>8I', *(0xA1000000+i for i in range(8))))
        def announcer_off(cpu):
            self.assertEqual(cpu.r[31], clang+0x10); cpu.r[2] = 1
        c.traps[toggle] = announcer_off
        for _ in range(2):
            c.r[4:8] = [FP, 0, victim, 0]; c.write(c.r[29]+0x10, 0); c.write(c.r[29]+0x14, 0)
            c.run(0x800E26BC, limit=160000)
        for i in range(2):
            record = FP+0x294+i*0xC4+0x5C
            self.assertEqual([c.read(record+j*8) for j in range(4)], [victim, 0, 0, 0])
            self.assertTrue(c.read(record+4)&0x80000000)
        self.assertEqual([c.read(0x801311A0+i*4) for i in range(8)], [0, 0]+[0xA1000000+i for i in range(2, 8)])
        self.rows.append(dict(actual_native_bookkeeping_calls=2, shared_group=0, active_hands=2, one_victim_record_per_hand=True, live_damage_claimed=False))

    def test_05_actual_finite_mains_return_to_owned_Idle_or_CrouchWait(self):
        x = self.context
        for action, slot in NEW_ACTIONS.items():
            if slot == 'CROUCH_WAIT':
                continue
            for clock in (1., 0., -1.):
                c = self.fixture(action); c.float_at(O+0x78, clock)
                c.write(FP+0x180, 0); c.write(FP+0xB18, 0)
                callback = x.rows[action]['callbacks'][0]
                self.assertNotEqual(callback, 0)
                c.run(callback, a0=O, limit=160000)
                wanted = [] if clock > 0 else [0x1D if slot in ('CROUCH_DOWN', 'TILT_D') else 0xA]
                self.assertEqual([r['action'] for r in c.status_requests], wanted)
                if wanted:
                    self.assertEqual(c.status_requests[-1]['actual_File'], x.files['ZANGIEF_ANIM_'+('CROUCH_WAIT' if wanted[0] == 0x1D else 'IDLE')])
                self.rows.append(dict(action=action, slot=slot, native_clock=clock, actual_status=c.status_requests))

    def test_06_actual_Dtilt_repeat_fresh_held_and_optional_turn(self):
        x = self.context; toggle = x.labels['Toggles.entry_RunningTilts']
        attr100 = struct.unpack_from('>I', x.attributes, 0x100)[0]; enabled = bool(attr100&0x04000000)
        for facing in (-1, 1):
            for flag, fresh, held in ((0, 0x8000, 0), (1, 0x8000, 0), (1, 0, 0x8000), (1, 0x4000, 0)):
                c = self.fixture(0xC9, facing); c.write(FP+0x180, flag); c.write(FP+0xB18, 0)
                c.write(FP+0x1BE, fresh, 2); c.write(FP+0x1BC, held, 2)
                c.run(x.rows[0xC9]['callbacks'][1], a0=O, limit=160000)
                wanted = [0xC9] if enabled and flag and fresh == 0x8000 else []
                self.assertEqual([r['action'] for r in c.status_requests], wanted)
                self.rows.append(dict(facing=facing, flag=flag, fresh=fresh, held=held, own_repeat_enabled=enabled, actual_status=c.status_requests))
            for mode in (0, 1):
                for stick in (-80, 0, 80):
                    c = self.fixture(0xC9, facing); c.map(toggle, x.rom.block(toggle, 8)); c.write(toggle+4, mode)
                    c.write(FP+0x1C2, stick&255, 1); c.run(0x8014FD14, a0=O, limit=160000)
                    lr = (-1 if stick <= -6 else 1 if stick >= 6 else facing) if mode else facing
                    self.assertEqual(c.read(FP+0x44), lr&0xFFFFFFFF)
                    self.assertEqual([r['action'] for r in c.status_requests], [0xC9])
                    self.rows.append(dict(facing=facing, toggle=mode, stick_x=stick, actual_LR=c.read(FP+0x44), actual_status=c.status_requests))


def main():
    global CONFIG
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer lease required')
    p = argparse.ArgumentParser(); p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--baseline', type=Path, default=ROOT/'artifacts/zangief/builds/20261126-162903-154990')
    p.add_argument('--output', type=Path, required=True); CONFIG = p.parse_args()
    if CONFIG.output.exists():
        raise FileExistsError('Fresh focused native qualification output required')
    CONFIG.output.mkdir(parents=True); ZangiefGroundKitNativeTests.__unittest_skip__ = False
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ZangiefGroundKitNativeTests)
    try:
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        RESULT.update(pass_all=result.wasSuccessful() and result.testsRun == 6 and not result.skipped,
            actual_native_cases=result.testsRun, skipped=result.skipped, helper_sha256=contract.sha(__file__), live_gameplay_verified=False,
            failures=[(str(case), detail) for case, detail in result.failures+result.errors])
    except BaseException:
        RESULT.update(pass_all=False, exception=traceback.format_exc())
    (CONFIG.output/'native-ground-kit.json').write_bytes(contract.encode(RESULT))
    if not RESULT['pass_all']:
        raise RuntimeError('Focused native ground-kit qualification failed; inspect preserved direct result')
    print(json.dumps(dict(pass_all=True, native_cases=6, live_gameplay_verified=False)))


if __name__ == '__main__':
    main()
