"""Prospective Mises-owned7 player successor with actual A0C lifecycle.

Source25, final879, owned1267 and crouch145 are immutable actual inputs.
Private resource/DObj construction and independent common-cancel/catch
availability are declared services. Native constructors, body/event clocks,
callback stores/dispatch, input predicates and the two real disabled jab
predicate tables execute; no compiled new File or physical-victim pass follows.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests'), str(ROOT / 'scripts/ssb64_model')]
from tests.blitz_mips import symbols, float_word, word_float
from scripts.rodman.kit_native_fixture import (KitRom, KitMips, O, FP, TOP, ATTR, NODES,
    body_pose, actor_size, dispatch_callbacks, map_contact_reset_arrays, fault_context)
from scripts.rodman.kit_compiled_fixture import load_actual_body
from scripts.mises.source_contract import PACKAGE, display_triangles
from scripts.mises.normal_layer import move_data, native_bindings
from scripts.mises.attack_data import ATTACKS
from scripts.mises.normal_status_lifecycle import before_resource_load
from scripts.mises.battle_stale_environment import initialize as initialize_stale_environment
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose

BASE = ROOT / 'artifacts/mises/attacks-20261128'
CAPTURE = ROOT / 'artifacts/mises/builds/20261126-195539-340'
CODE, DATA, BATTLE = 0x81600000, 0x81260000, 0x81708000
NORMAL = BASE / 'planted-cubic879-v1'
DTILT = BASE / 'dtilt-cubic145-v1'
SOURCE = BASE / 'dtilt-source25-v1'
BODY = BASE / 'planted-body-boxes-v1'
CROUCH = ROOT / 'artifacts/mises/crouch-20261128/source-v3'
PINS = {
    NORMAL / 'source-packed-quarter.json': 'e04dcc449de063ba84fb3f05f4e85e3048d844967b567c3960ad2180be9af65a',
    DTILT / 'source-packed-quarter.json': 'b94c975dca39d127fea9345b75aacdcbf30ecb35940d40a9deb1f1307cf687ee',
    SOURCE / 'authoring.json': '10024032ce695730e76914ec41d11862278e71db189b25ebb0fdfcea6226352a',
    SOURCE / 'mises-dtilt-crouch.blend': 'b66a0414c8709150542c445c59379f83603b9de5f83e5d72e965843e029ac251',
    BODY / 'body-hurtboxes.json': '55d9e0506f1fde20224698ba32c5dab07fe0a5e68908185058a3cea7c128e1b1',
    BODY / 'main.bin': '011c5b72e0dab1aa7fa8bc4eb2961a327093dd5be8052e13bb0995e1f0f61cab',
    BASE / 'native-final879-v1/native-quarter-playback.json': '4598d6bb4e45ff889908f922ab3190f87e416b2750080c7a4622ab4303146975',
    BASE / 'native-final879-v1/root-codec-review-v1.json': 'adf23dedce14f0fa94d377a0d94cec6d7ebabbc83ea8064e8712309c54d90292',
    BASE / 'crouch-native-endpoints-v1/native-crouch-transitions.json': 'd98da1befd926d75f9c178cf67851f8e8dab95a08754a5b73eafe18fd8ce8734',
    CAPTURE / 'ssb64asm_extra.z64': 'b9a5a400ae19534d4b1de54eb8184c65160b254d4e1e323d8e38c48a0a94ed97',
}
ROUTES = {0xBE: 'JAB_1', 0xBF: 'JAB_2', 0xC1: 'FTILT_HIGH', 0xC2: 'FTILT_HIGH', 0xC3: 'FTILT',
          0xC4: 'FTILT_LOW', 0xC5: 'FTILT_LOW', 0xC7: 'UTILT', 0xC9: 'DTILT',
          0xA: 'IDLE', 0x1C: 'CROUCH_START', 0x1D: 'CROUCH_WAIT', 0x1E: 'CROUCH_END'}
CONSTRUCTORS = dict(JAB_1=0x8014EA44, JAB_2=0x8014EAD8, FTILT=0x8014F760,
                    UTILT=0x8014FA50, DTILT=0x8014FD14)
INPUTS = dict(JAB_1=0x8014EC78, FTILT=0x8014F8C0, UTILT=0x8014FB1C, DTILT=0x8014FD70)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def need(value, message):
    if not value:
        raise ValueError(message)


class NormalRom(KitRom):
    @staticmethod
    def offset(address):
        # Exact resident atan2 path used by the real native directional input.
        # Missing dependencies fail closed; no supplied Python angle result.
        if (0x80018514 <= address < 0x8001873C or
                0x8003E350 <= address < 0x8003E378):
            return address - 0x7FFFF400
        return KitRom.offset(address)


class NormalPlayer:
    def __init__(self, output):
        self.output = Path(output)
        need(all(sha(p) == h for p, h in PINS.items()), 'Exact actual Mises source/codec/body/endpoint inputs required')
        self.normals, self.dtilt, self.author, self.body = (read(p) for p in
            (NORMAL / 'source-packed-quarter.json', DTILT / 'source-packed-quarter.json',
             SOURCE / 'authoring.json', BODY / 'body-hurtboxes.json'))
        proof = read(BASE / 'native-final879-v1/native-quarter-playback.json')
        need(proof['pass_codec_playback'] and len(proof['rows']) == 879 and self.body['pass_all'] and
             self.body['actual_pose_rows'] == 1267 and self.dtilt['pass_all_original_physical_guards'],
             'Actual final879/native, owned1267 and own-crouch145 passes required')
        self.original = self.normals['canonical27_RAW']
        self.unchanged()
        self.profile = read(PACKAGE / 'profile.json')
        self.book = self.author['actual_book']
        self.rom = NormalRom(CAPTURE / 'ssb64asm_extra.z64')
        build = read(CAPTURE / 'build.json')
        self.labels = symbols(build['symbols'])
        need(sha(build['symbols']) == build['symbols_sha256'], 'Actual Mises symbol capture changed')
        self.own_id = self.rom.fighter_id(self.labels['Character.MISES_character_struct'])
        main, model = (BODY / 'main.bin').read_bytes(), (PACKAGE / 'character.bin').read_bytes()
        attr = self.profile['engine']['attribute_offset']
        self.attributes = main[attr:attr + self.profile['engine']['attribute_size']]
        self.size = struct.unpack_from('>f', self.attributes)[0]
        need(self.size == self.book['actual_default_size'] and self.book['native_actual_faces_matched'] == 48,
             'Actual default Size and owned48-face book required')
        start = self.profile['descriptor']['high_offset']
        self.descriptor = model[start:start + 27 * 44]
        field = start + self.book['joint_index'] * 44 + 4
        dl = (struct.unpack_from('>I', model, field)[0] & 65535) * 4
        vertices = set(map(tuple, self.book['local_vertices']))
        book_faces = [tri for tri in display_triangles(model, dl) if all(tuple(v[:3]) in vertices for v in tri)]
        need(len(book_faces) == 48, 'Actual original native display must retain all48 selected book faces')
        self.book_vertices = np.asarray(sorted(vertices), float)
        self.expected, self.packets, reports = {}, {}, {}
        for slot, spec in ATTACKS.items():
            source_slot, folder, record = ('DTILT_CROUCH', DTILT, self.dtilt['clips']['DTILT_CROUCH']) if slot == 'DTILT' else (slot, NORMAL, self.normals['clips'][slot])
            packet = folder / 'animations' / (source_slot + '.bin')
            surface = folder / (source_slot + '-actual-quarter-surfaces.npz')
            need(sha(packet) == record['sha256'] and sha(surface) == record['surface_npz_sha256'], 'Actual accepted packet/surface archive changed')
            self.packets[slot] = packet.read_bytes()
            self.expected[slot] = np.load(surface, allow_pickle=False)['local_native_values'][::4]
            reports[slot] = dict(duration_ticks=record['duration'], source_fps=60, loop=False, markers=record['markers'])
        crouch = read(CROUCH / 'authoring.json')
        for slot, path in {'IDLE': PACKAGE / 'animations/IDLE.bin',
                           **{s: CROUCH / 'animations' / (s + '.bin') for s in ('CROUCH_START', 'CROUCH_WAIT', 'CROUCH_END')}}.items():
            if slot != 'IDLE':
                need(sha(path) == crouch['animation_reports'][slot]['sha256'], 'Actual owned crouch reference changed')
            packet = path.read_bytes()
            tracks = decode_tracks(packet, 26)
            duration = tracks[0].duration
            self.packets[slot] = packet
            self.expected[slot] = np.asarray([[unpack_pose(tracks[j].sample(t)) for j in range(26)] for t in range(duration + 1)])
        need(np.array_equal(self.expected['JAB_1'][14], self.expected['IDLE'][0]), 'Actual all26 Jab1 combo14 Idle join must remain exact')
        self.events, self.payload = self.assemble(move_data(reports, self.book))
        self.rows = {}
        for action, slot in ROUTES.items():
            address = 0x80128DD8 + action * 20
            words = struct.unpack('>5I', self.rom.block(address, 20))
            self.rows[action] = dict(action=action, slot=slot, index=words[0] >> 22, flags=1,
                binary=self.packets[slot], callbacks=words[1:], row_address=address,
                events=self.events[slot] if slot in ATTACKS else self.events['QUIET'])
        hook = self.labels['Character.on_action_changed.table'] + self.own_id * 4
        need(self.rom.word(hook) == 0, 'Existing nonzero own action-change hook needs explicit preservation')
        self.parameter_array = self.rom.word(self.labels['Character.MISES_character_struct'] + 0x64)
        self.disabled_cells = {self.labels['Character.jab_3.table'] + self.own_id * 4: 0x8014F0B4,
                               self.labels['Character.rapid_jab.table'] + self.own_id * 4: 0x8014F65C}

    def unchanged(self):
        need(len(self.original) == 27 and {p.relative_to(PACKAGE).as_posix(): sha(p) for p in PACKAGE.rglob('*') if p.is_file()} == self.original,
             'Every canonical27 physical file must remain exact')

    def assemble(self, events):
        primary, macros = (ROOT / 'src/Moveset.asm').read_text(), []
        for name in ('WAIT', 'HITBOX', 'END_HITBOXES', 'END'):
            match = re.search(r'^    macro ' + name + r'\([^\n]*\) \{\n.*?^    \}', primary, re.M | re.S)
            need(match is not None, 'Exact existing Moveset macro required: ' + name)
            macros.append(match.group())
        asm, binary = self.output / 'normal-events.asm', self.output / 'normal-events.bin'
        include = Path(os.path.relpath(ROOT / 'smashremix/assembler/N64.inc', self.output)).as_posix()
        asm.write_text('arch n64.cpu\nendian msb\ninclude "' + include + '"\norigin 0\nbase ' + str(CODE) +
            '\nscope Moveset {\n' + '\n'.join(macros) + '\n}\n' + events.decode('ascii') +
            '\nquiet:; dw 0\ndw ' + ','.join('MisesAttacksData.' + s.lower() for s in ATTACKS) + ',quiet\n', encoding='ascii')
        with (self.output / 'bass.stdout.log').open('w') as out, (self.output / 'bass.stderr.log').open('w') as err:
            result = subprocess.run([str(ROOT / 'smashremix/assembler/bass.exe'), '-o', str(binary), str(asm)],
                cwd=ROOT, stdout=out, stderr=err, timeout=30, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        need(result.returncode == 0, 'Actual proposed event assembly failed; preserve direct logs')
        payload = binary.read_bytes()
        addresses = struct.unpack('>8I', payload[-32:])
        need(all(CODE <= p < CODE + len(payload) - 32 for p in addresses), 'Actual assembled event label bounds differ')
        (self.output / 'prospective-normal-bindings.asm').write_bytes(native_bindings())
        return dict(zip([*ATTACKS, 'QUIET'], addresses)), payload

    def callbacks(self, c, row, previous):
        saved = c.r.copy(), c.f.copy(), c.hi, c.lo, c.condition
        try:
            c.r[29] -= 0x180
            c.r[17], c.r[16] = FP, row['row_address']
            c.run(0x800E7A30, stop_at=0x800E7AA4, limit=160000)
            c.write(c.r[29] + 0x94, row['action'])
            c.write(c.r[29] + 0x50, previous)
            c.run(0x800E7AA4, stop_at=0x800E7AAC, limit=160000)
            need(tuple(c.read(FP + o) for o in (0x9D4, 0x9DC, 0x9E0, 0x9E4)) == row['callbacks'], 'Real original common callback stores differ')
        finally:
            c.r[:], c.f[:], c.hi, c.lo, c.condition = saved

    def fixture(self, action=0xA, facing=1, factor=1.):
        c = KitMips(self.rom)
        c.map(O, bytes(0x10000))
        c.map(ATTR, self.attributes)
        c.map(CODE, self.payload)
        c.write(O, 0x3E8)
        c.write(O + 0x84, FP)
        c.write(O + 0x74, TOP)
        c.write(FP + 4, O)
        c.write(FP + 8, self.own_id)
        c.write(FP + 0x9C8, ATTR)
        c.write(FP + 0x44, facing & 0xFFFFFFFF)
        c.write(FP + 0x1B4, 0x8000, 2)
        c.write(FP + 0x1B6, 0x4000, 2)
        c.write(FP + 0x8E8, TOP)
        c.write(TOP + 4, O)
        c.write(TOP + 0x14, 1)
        c.write(TOP + 0x84, 0x8100E000)
        c.write(FP + 0x78, TOP + 0x1C)
        map_contact_reset_arrays(self, c)
        actor_size(self, c, factor)
        c.map(0x80130D94, bytes(2))
        c.map(0x80130D96, bytes(2))
        c.map(0x800A50E8, struct.pack('>I', BATTLE))
        c.map(BATTLE, bytes(10))  # Explicit fresh non1P/non-team header.
        for off, length in ((0x54, 4), (0xD0, 4), (0xE4, 8)):
            c.map(BATTLE + off, bytes(length))
        initialize_stale_environment(self,c)
        c.map(0x800466FC, struct.pack('>I', O))
        c.map(0x80046700, bytes(4))  # No external item object in this controlled actor fixture.
        c.map(0x801311A0, bytes(32))
        for address, value in self.disabled_cells.items():
            c.map(address, struct.pack('>I', value))  # Exact two proposed own predicate bindings only.
        c.traps[0x800EB648] = lambda state: None  # Declared DObj/GPU matrix cache service, not a new animation flag.
        for entry in (0x80149E24, 0x80146064):
            c.traps[entry] = lambda state: state.r.__setitem__(2, 0)  # Independent catch/common-cancel availability.
        c.status_requests, c.current, c.facing, c.factor = [], self.rows[action], facing, factor
        c.status_lifecycle = []
        def status(state):
            requested = state.r[5]
            need(requested in self.rows and state.r[4] == O and
                 (word_float(state.r[6]), word_float(state.r[7]), state.read(state.r[29] + 0x10)) == (0., 1., 0),
                 'Unprovided prospective status/resource or changed constructor ABI')
            previous = state.read(FP + 0x24)
            state.status_requests.append(dict(previous=previous, action=requested, slot=self.rows[requested]['slot'],
                source_clock_before=state.float_at(O + 0x78), actual_ready_before=state.read(FP + 0x180),
                actual_buffer_before=state.read(FP + 0xB18), source_pose_before=body_pose(state)))
            row = self.rows[requested]
            before_resource_load(self, state, row, 0)
            load_actual_body(self, state, row, row['events'], state.facing)
            self.callbacks(state, row, previous)
            state.current = row
            state.status_requests[-1].update(native_loaded_first_pose=body_pose(state),
                native_loaded_first_clock=state.float_at(O + 0x78),
                actual_pending_status_lifecycle=state.status_lifecycle[-1])
        need(status.__code__.co_freevars == ('self',), 'New Mises status service captures immutable player only')
        c.traps[0x800E6F24] = status
        load_actual_body(self, c, c.current, c.current['events'], facing)
        self.callbacks(c, c.current, 0xA)
        c.map(DATA, self.rom.block(self.labels['Character.MISES_character_struct'], 0x78))
        c.write(DATA + 0x64, self.parameter_array)
        c.write(FP + 0x9C4, DATA)
        return c

    def advance(self, c, tap=0, held=0, release=0, callbacks=True):
        c.write(FP + 0x1BE, tap, 2)
        c.write(FP + 0x1BC, held, 2)
        c.write(FP + 0x1C0, release, 2)
        c.run(0x800E07D4, a0=O, limit=160000)
        c.run(0x800E02A8, a0=O, limit=160000)
        if callbacks:
            dispatch_callbacks(self, c)

    def expected_pose(self, slot, tick):
        poses = self.expected[slot]
        if slot in ('IDLE', 'CROUCH_WAIT'):
            tick %= len(poses) - 1
        return poses[min(tick, len(poses) - 1), :25]
