"""Prospective actual63 engine with supplied same-source16 body/events.

Resource/DObj/cache construction is explicit. Native constructors, input,
player/parser, common finite callbacks and the existing Rodman hook execute.
No row, selector, callback, hook cell or native-value override is supplied.
"""
import math
import os
from pathlib import Path
import re
import struct
import subprocess

from tests.blitz_mips import signed, float_word, word_float
from scripts.rodman import tilt_contract as C
from scripts.rodman.tilt_data import TILTS
from scripts.rodman.kit_compiled_resources import CapturedKit, post_compiled_hook
from scripts.rodman.kit_compiled_fixture import load_actual_body, MOTION
from scripts.rodman.kit_native_fixture import (KitRom, KitMips, O, FP, TOP, ATTR,
    NODES, actor_size, map_contact_reset_arrays, body_pose, dispatch_callbacks)
from scripts.blitz_humanoid.animation import decode_tracks

ROOT = Path(__file__).resolve().parents[2]
CODE = 0x81600000
REFERENCE = 'ae1b86b7ae634f58aa7123830d5c5bcb79e3ac00ca626ebf323028da280df33e'
NEW_ACTIONS = {action: slot for slot, row in TILTS.items() for action in row['native_actions']}
STICKS = ((0xC1,80,80),(0xC2,80,25),(0xC3,80,0),(0xC4,80,-25),(0xC5,80,-80),(0xC7,0,80))


class TiltRom(KitRom):
    @staticmethod
    def offset(address):
        # Exact primary resident ArcTan/ArcTan2/ArcSin text and referenced
        # polynomial/quadrant literals, as independently used by native ctor.
        if 0x80018514 <= address < 0x800188C0 or 0x8003E350 <= address < 0x8003E398:
            return address - 0x7FFFF400
        return KitRom.offset(address)


class TiltMips(KitMips):
    def ordinary(self, pc):
        word = self.read(pc, instruction=True)
        op, rs, rt = word >> 26, word >> 21 & 31, word >> 16 & 31
        if op in (0x35, 0x3D):
            self.pc = pc
            address = (self.r[rs] + signed(word & 65535, 16)) & 0xFFFFFFFF
            if address % 8 or rt % 2:
                raise AssertionError('Native ldc1/sdc1 pair alignment differs')
            if op == 0x35:
                self.f[rt], self.f[rt+1] = self.read(address), self.read(address+4)
            else:
                self.write(address, self.f[rt])
                self.write(address+4, self.f[rt+1])
        else:
            super().ordinary(pc)


class TiltPlayback:
    def __init__(self, capture, exported, proof, reference, out):
        if C.sha(reference) != REFERENCE:
            raise ValueError('Actual original six native tilt rows/63 contract required')
        self.context = CapturedKit(capture)
        self.rom = TiltRom(self.context.rom_path)
        self.context.rom = self.rom
        self.profile, self.labels, self.own_id = self.context.profile, self.context.labels, self.context.own_id
        if C.inventory(self.context.package) != proof['predecessor63_RAW']:
            raise ValueError('Actual qualified63 source snapshot differs')
        source, model = (exported / 'main.bin').read_bytes(), (exported / 'character.bin').read_bytes()
        off = self.profile['engine']['attribute_offset']
        self.attributes = source[off:off+self.profile['engine']['attribute_size']]
        self.size = struct.unpack_from('>f', self.attributes)[0]
        self.descriptor = model[self.profile['descriptor']['high_offset']:][:27*44]
        self.motion = bytes(self.context.table[self.rom.word(self.context.struct+4)].extract('data'))
        self.proof = proof
        self.rows = {0xA: self.context.binding_rows[0xA]}
        self.tracks = {}
        primary = (ROOT / 'src/Moveset.asm').read_text()
        macros = []
        for name in ('WAIT','END','HITBOX','END_HITBOXES'):
            match = re.search(r'^    macro ' + name + r'\([^\n]*\) \{\n.*?^    \}', primary, re.M | re.S)
            if not match:
                raise ValueError('Actual primary native event macro missing: ' + name)
            macros.append(match.group())
        commands = C.validate_base(proof)[1]
        if commands != (exported / 'tilt_data.asm').read_bytes():
            raise ValueError('Actual source-derived tilt commands differ')
        include = Path(os.path.relpath(ROOT / 'smashremix/assembler/N64.inc', out)).as_posix()
        asm, binary = out / 'tilt-native-fixture.asm', out / 'tilt-native-fixture.bin'
        asm.write_text('arch n64.cpu\nendian msb\ninclude "' + include + '"\norigin 0\nbase ' + str(CODE)
                       + '\nscope Moveset {\n' + '\n'.join(macros) + '\n}\n' + commands.decode()
                       + '\ndw ' + ','.join('RodmanTiltData.' + s.lower() for s in TILTS) + '\n', encoding='ascii', newline='\n')
        with (out / 'bass.stdout.log').open('w') as stdout, (out / 'bass.stderr.log').open('w') as stderr:
            done = subprocess.run([str(ROOT / 'smashremix/assembler/bass.exe'), '-o', str(binary), str(asm)],
                                  cwd=ROOT, stdout=stdout, stderr=stderr, timeout=30,
                                  creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if done.returncode:
            raise RuntimeError('Actual native event fixture assembly failed')
        self.payload = binary.read_bytes()
        self.assembled_sha256 = C.sha(binary)
        events = dict(zip(TILTS, struct.unpack('>4I', self.payload[-16:])))
        measured = {r['action']: r for r in C.read(reference)['rows'] if r['action'] in NEW_ACTIONS}
        for action, slot in NEW_ACTIONS.items():
            at = 0x80128DD8 + action*20
            words = struct.unpack('>5I', self.rom.block(at, 20))
            old = measured[action]
            if (at != int(old['actual_row'],16) or list(words[1:]) != old['native_callbacks']
                    or words[1:] != (0x800D94C4,0,0x800D8CCC,0x800DDF44) or words[0] != old['native_word0']):
                raise ValueError('Actual untouched native tilt row/staling/callback changed')
            self.rows[action] = dict(action=action, slot=slot, row_address=at, index=words[0]>>22,
                                     file=None, event=events[slot], flags=0, callbacks=words[1:],
                                     binary=(exported / 'animations' / (slot+'.bin')).read_bytes())
            self.tracks[slot] = decode_tracks(self.rows[action]['binary'],26)
        for pc, word in {0x8014F760:0x27BDFFD8,0x8014F8A0:0x0C039BC9,0x8014F8A8:0x0C03820C,
                         0x8014FA50:0x27BDFFE0,0x8014FAFC:0x0C039BC9,0x8014FB04:0x0C03820C,
                         0x8014F8C0:0x27BDFFE0,0x8014FA20:0x0C053DD8,
                         0x8014FB1C:0x27BDFFE0,0x8014FBC0:0x0C053E94}.items():
            if self.rom.word(pc) != word:
                raise ValueError('Actual primary tilt input/constructor instruction differs: ' + hex(pc))

    def event_pointer(self, row):
        event = row['event']
        return 0 if event == 0x80000000 else event if event >= 0x80000000 else MOTION+event

    def fixture(self, action=0xA, facing=1, factor=1.):
        c = TiltMips(self.rom)
        c.map(O,bytes(0x10000));c.map(ATTR,self.attributes);c.map(NODES,bytes(0x10000))
        c.map(CODE,self.payload);c.map(MOTION,self.motion)
        c.write(O,0x3E8);c.write(O+0x84,FP);c.write(O+0x74,TOP);c.write(FP+4,O);c.write(FP+8,self.own_id)
        c.write(FP+0x9C8,ATTR);c.write(FP+0x44,facing&0xFFFFFFFF);c.write(FP+0x1B4,0x8000,2)
        c.write(FP+0x8E8,TOP);c.write(TOP+4,O);c.write(TOP+0x14,1);c.write(TOP+0x84,0x8100E000);c.write(FP+0x78,TOP+0x1C)
        map_contact_reset_arrays(self,c);actor_size(self,c,factor)
        c.map(0x80046700,bytes(4));c.map(0x800466FC,struct.pack('>I',O));c.map(0x80046704,struct.pack('>I',0x6D7E8192))
        c.map(0x80130D94,struct.pack('>H',0x173));c.map(0x80130D96,struct.pack('>H',0x2A7))
        c.map(0x800A50E8,struct.pack('>I',0x81700000));c.map(0x81700000,b'\0')
        c.traps[0x800EB648] = lambda state: None # supplied FTParts/GPU matrix cache; no draw claim
        c.traps[0x800EA54C] = lambda state: state.r.__setitem__(2,state.r[5]) # supplied fresh-unstaled damage input
        c.status_requests=[];c.current=self.rows[action];c.facing=facing;c.factor=factor
        def status(state):
            row = self.rows.get(state.r[5])
            if (state.r[4] != O or row is None or
                    (word_float(state.r[6]),word_float(state.r[7]),state.read(state.r[29]+0x10)) != (0.,1.,0)):
                raise ValueError('Unsupplied native constructor/status resource ABI')
            previous=state.read(FP+0x24)
            c.status_requests.append(dict(previous=previous,action=row['action'],source_clock_before=state.float_at(O+0x78),
                                          source_pose_before=body_pose(state),native_caller=hex(state.r[31]-8)))
            load_actual_body(self,state,row,self.event_pointer(row),facing)
            post_compiled_hook(self.context,state,row,previous)
            if tuple(state.read(FP+off)for off in(0x9D4,0x9DC,0x9E0,0x9E4)) != row['callbacks']:
                raise ValueError('Existing Rodman hook changed ordinary new tilt/Idle callbacks')
            c.current=row
        c.traps[0x800E6F24]=status
        load_actual_body(self,c,c.current,self.event_pointer(c.current),facing)
        post_compiled_hook(self.context,c,c.current,0xA)
        data=0x8101F000;c.map(data,bytes(0x68));c.write(data+0x64,self.rom.word(self.context.struct+0x64));c.write(FP+0x9C4,data)
        return c

    def advance(self,c,tap=0,held=0,callbacks=True):
        c.write(FP+0x1BE,tap,2);c.write(FP+0x1BC,held,2)
        c.run(0x800E07D4,a0=O,limit=160000);c.run(0x800E02A8,a0=O,limit=160000)
        if callbacks:
            dispatch_callbacks(self,c)
