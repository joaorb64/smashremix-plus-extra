"""Prospective qualified63 engine with actual source33/20 body/event payloads.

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
from scripts.rodman import crouch33_contract_v1 as C
from scripts.rodman.tilt_data import TILTS
from scripts.rodman.crouch33_contract_v1 import TAKES
from scripts.rodman.crouch_moves import NATIVE_ACTIONS,CALLBACKS,native_parameter_contract
# Artifact-only successor: load its exact sibling without editing the live namespace.
import importlib.util as _local_import
_lifecycle_path=Path(__file__).with_name('crouch_native_lifecycle_v12.py')
_lifecycle_spec=_local_import.spec_from_file_location('_rodman_crouch_lifecycle_v12',_lifecycle_path)
LIFECYCLE=_local_import.module_from_spec(_lifecycle_spec)
_lifecycle_spec.loader.exec_module(LIFECYCLE)
before_resource_load=LIFECYCLE.before_resource_load
from scripts.rodman.crouch_battle_stale_v3 import initialize as initialize_stale_environment
from scripts.rodman.crouch_av_service_v11 import install as install_original_AV, EffectContextMixin, report as effect_report
from scripts.rodman.kit_compiled_resources import CapturedKit, post_compiled_hook
from scripts.rodman.kit_compiled_fixture import load_actual_body, MOTION
from scripts.rodman.kit_native_fixture import (KitRom, KitMips, O, FP, TOP, ATTR,
    NODES, actor_size, map_contact_reset_arrays, body_pose, dispatch_callbacks)
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.rodman import crouch_native_lookup_v10 as LOOKUP

ROOT = next(p for p in Path(__file__).resolve().parents if (p/'Pipfile').is_file() and (p/'scripts/rodman').is_dir())
CODE = 0x81600000
REFERENCE = 'ae1b86b7ae634f58aa7123830d5c5bcb79e3ac00ca626ebf323028da280df33e'
TILT_ACTIONS = {action:slot for slot,row in TILTS.items() for action in row['native_actions']}
CROUCH_ACTIONS = {action:slot for slot,action in NATIVE_ACTIONS.items()}
NEW_ACTIONS = {**TILT_ACTIONS,**CROUCH_ACTIONS}
STICKS = ((0xC1,80,80),(0xC2,80,25),(0xC3,80,0),(0xC4,80,-25),(0xC5,80,-80),(0xC7,0,80))


class TiltRom(KitRom):
    @staticmethod
    def offset(address):
        mapped=LOOKUP.offset(address)
        if mapped is not None:return mapped
        # Exact primary resident ArcTan/ArcTan2/ArcSin text and referenced
        # polynomial/quadrant literals, as independently used by native ctor.
        if 0x80018514 <= address < 0x800188C0 or 0x8003E350 <= address < 0x8003E398:
            return address - 0x7FFFF400
        return KitRom.offset(address)


class TiltMips(EffectContextMixin,KitMips):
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


class CrouchPlayback:
    def __init__(self, capture, exported, proof, reference, out, source_export_sha256):
        if C.sha(reference) != REFERENCE:
            raise ValueError('Actual original six native tilt rows/63 contract required')
        receipt=C.read(exported/'crouch-export.json');C.validate_base(proof)
        if (C.sha(exported/'crouch-export.json')!=source_export_sha256 or not receipt['pass_all'] or
                receipt['helper_sha256']!='ef53594a0794471110cd2b945a2c07c5feb804bcb5a31ce2c991715f26c9c208' or
                (receipt['source_Actions'],receipt['native_clips'])!=(33,20) or receipt['source_sha256']!=C.SOURCE or
                C.sha(exported/'crouch-proof-base.json')!=receipt['source_base_proof_sha256'] or
                any(C.sha(exported/name)!=r['sha256']for name,r in receipt['files'].items())):
            raise ValueError('Actual complete source33/native20 source export prerequisite required')
        self.source_export_sha256=source_export_sha256
        self.source_resources={name:receipt['files'][name]for name in ['main.bin','character.bin','basketball.bin',
            *('animations/'+slot+'.bin'for slot in proof['animations'])]}
        if len(self.source_resources)!=23:raise ValueError('All23 owned source resource payloads required; no new compiled File claim')
        self.context = CapturedKit(capture)
        self.rom = TiltRom(self.context.rom_path)
        self.native_lookup_mapping_contract=LOOKUP.contract(self.rom)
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
        self.proof = proof;self.tilt_proof=C.read_raw(proof['tilt_base_RAW'])
        self.rows={**self.context.binding_rows,**self.context.native_end_bindings}
        self.tracks={slot:decode_tracks((exported/'animations'/(slot+'.bin')).read_bytes(),26)for slot in proof['animations']}
        self.model_slot=self.rom.word(self.context.struct+0x34)
        primary = (ROOT / 'src/Moveset.asm').read_text()
        macros = []
        for name in ('WAIT','END','HITBOX','END_HITBOXES'):
            match = re.search(r'^    macro ' + name + r'\([^\n]*\) \{\n.*?^    \}', primary, re.M | re.S)
            if not match:
                raise ValueError('Actual primary native event macro missing: ' + name)
            macros.append(match.group())
        crouch_commands=C.validate_base(proof)[1];tilt_commands=C.T.validate_base(self.tilt_proof)[1]
        if (crouch_commands!=(exported/'crouch_data.asm').read_bytes() or tilt_commands!=(exported/'tilt_data.asm').read_bytes()):
            raise ValueError('Actual same-source combined commands differ')
        commands=tilt_commands+crouch_commands
        include = Path(os.path.relpath(ROOT / 'smashremix/assembler/N64.inc', out)).as_posix()
        asm, binary = out / 'tilt-native-fixture.asm', out / 'tilt-native-fixture.bin'
        asm.write_text('arch n64.cpu\nendian msb\ninclude "' + include + '"\norigin 0\nbase ' + str(CODE)
                       + '\nscope Moveset {\n' + '\n'.join(macros) + '\n}\n' + commands.decode()
                       + '\ndw ' + ','.join(['RodmanTiltData.'+s.lower()for s in TILTS]+['RodmanCrouchData.down_tilt']) + '\n', encoding='ascii', newline='\n')
        with (out / 'bass.stdout.log').open('w') as stdout, (out / 'bass.stderr.log').open('w') as stderr:
            done = subprocess.run([str(ROOT / 'smashremix/assembler/bass.exe'), '-o', str(binary), str(asm)],
                                  cwd=ROOT, stdout=stdout, stderr=stderr, timeout=30,
                                  creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if done.returncode:
            raise RuntimeError('Actual native event fixture assembly failed')
        self.payload = binary.read_bytes()
        self.assembled_sha256 = C.sha(binary)
        events=dict(zip([*TILTS,'DOWN_TILT'],struct.unpack('>5I',self.payload[-20:])))
        measured = {r['action']: r for r in C.read(reference)['rows'] if r['action'] in NEW_ACTIONS}
        reference_value=C.read(reference);native_parameter_contract(reference_value)
        for action,slot in NEW_ACTIONS.items():
            at=0x80128DD8+action*20;words=struct.unpack('>5I',self.rom.block(at,20));old=measured[action]
            expected=(0x800D94C4,0,0x800D8CCC,0x800DDF44)if action in TILT_ACTIONS else CALLBACKS[slot]
            if (at!=int(old['actual_row'],16) or list(words[1:])!=old['native_callbacks'] or
                    words[1:]!=expected or words[0]!=old['native_word0']):
                raise ValueError('Actual untouched native shared row/staling/callback changed')
            event=events[slot]if slot in events else old['events']
            self.rows[action]=dict(action=action,slot=slot,row_address=at,index=words[0]>>22,file=None,
                event=event,flags=0,callbacks=words[1:],binary=(exported/'animations'/(slot+'.bin')).read_bytes(),
                source_resource_only=True)
        for row in self.context.binding_rows.values():
            if row['binary']!=(exported/'animations'/(row['slot']+'.bin')).read_bytes():
                raise ValueError('Original12 native/source payload changed in combined export')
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
        self.last_fixture_cpu=c
        self.last_fixture_subject=dict(action=action,facing=facing,factor=factor)
        c.map(O,bytes(0x10000));c.map(ATTR,self.attributes);c.map(NODES,bytes(0x10000))
        c.map(CODE,self.payload);c.map(MOTION,self.motion)
        c.write(O,0x3E8);c.write(O+0x84,FP);c.write(O+0x74,TOP);c.write(FP+4,O);c.write(FP+8,self.own_id)
        c.write(FP+0x9C8,ATTR);c.write(FP+0x44,facing&0xFFFFFFFF);c.write(FP+0x1B4,0x8000,2)
        c.write(FP+0x8E8,TOP);c.write(TOP+4,O);c.write(TOP+0x14,1);c.write(TOP+0x84,0x8100E000);c.write(FP+0x78,TOP+0x1C)
        map_contact_reset_arrays(self,c);actor_size(self,c,factor)
        c.map(0x80046700,bytes(4));c.map(0x800466FC,struct.pack('>I',O));c.map(0x80046704,struct.pack('>I',0x6D7E8192))
        c.map(0x80130D94,struct.pack('>H',0x173));c.map(0x80130D96,struct.pack('>H',0x2A7))
        c.map(0x800A50E8,struct.pack('>I',0x81706000));c.map(0x81706000,bytes(10))
        for off,n in ((0x54,4),(0xD0,4),(0xE4,8)):c.map(0x81706000+off,bytes(n))
        initialize_stale_environment(self,c)
        c.map(0x801311A0,bytes(32));c.map(0x801311C0,bytes(4));c.map(0x801311C8,bytes(10*28))
        c.traps[0x800EB648] = lambda state: None # supplied FTParts/GPU matrix cache; no draw claim
        c.status_requests=[];c.status_lifecycle=[];c.current=self.rows[action];c.facing=facing;c.factor=factor
        install_original_AV(self,c)
        def status(state):
            row = self.rows.get(state.r[5])
            preserve=state.read(state.r[29]+0x10)
            if (state.r[4]!=O or row is None or state.read(O+0x84)!=FP or state.read(FP+4)!=O or
                    (word_float(state.r[6]),word_float(state.r[7]))!=(0.,1.) or
                    (preserve!=0 and row['action']not in self.context.native_end_bindings)):
                raise ValueError('Unsupplied native constructor/status resource ABI')
            previous=state.read(FP+0x24)
            state.status_requests.append(dict(previous=previous,action=row['action'],source_clock_before=state.float_at(O+0x78),
                                          source_pose_before=body_pose(state),native_caller=hex(state.r[31]-8)))
            before_resource_load(self,state,row,preserve)
            load_actual_body(self,state,row,self.event_pointer(row),state.facing)
            post_compiled_hook(self.context,state,row,previous)
            actual_callbacks=tuple(state.read(FP+off)for off in(0x9D4,0x9DC,0x9E0,0x9E4))
            expected_callbacks=row['callbacks']
            if row['action']==0xBE:
                if row['slot']!='JAB_1' or row['row_address']!=self.context.binding_rows[0xBE]['row_address']:
                    raise ValueError('Preserved actual Jab1 native row identity changed')
                # Native row stores were already checked by post_compiled_hook.
                # Its real per-character hook then installs the qualified own jab callbacks.
                expected_callbacks=(self.labels['RodmanKit.main_'],self.labels['RodmanKit.queue_interrupt_'],0x800D8BB4,0x800DDF44)
            state.status_requests[-1].update(actual_callbacks_after_compiled_hook=list(actual_callbacks),
                expected_callbacks_after_compiled_hook=list(expected_callbacks),
                native_row_callbacks_before_owned_hook=list(row['callbacks']),
                actual_owned_Jab1_hook_contract=row['action']==0xBE)
            if actual_callbacks != expected_callbacks:
                raise ValueError('Actual post-hook callbacks differ from exact ordinary-row or preserved ownJab1 contract')
            state.current=row
            state.status_requests[-1].update(native_loaded_first_clock=state.float_at(O+0x78),native_loaded_first_pose=body_pose(state),pending_status_lifecycle=state.status_lifecycle[-1])
        if status.__code__.co_freevars!=('self',):raise ValueError('New status service must capture immutable player context only')
        c.traps[0x800E6F24]=status
        load_actual_body(self,c,c.current,self.event_pointer(c.current),facing)
        post_compiled_hook(self.context,c,c.current,0xA)
        data=0x8101F000;c.map(data,bytes(0x68));c.write(data+0x64,self.rom.word(self.context.struct+0x64));c.write(FP+0x9C4,data)
        c.effect_context_report=effect_report(c)
        return c

    def advance(self,c,tap=0,held=0,callbacks=True,release=0):
        c.write(FP+0x1BE,tap,2);c.write(FP+0x1BC,held,2);c.write(FP+0x1C0,release,2)
        c.run(0x800E07D4,a0=O,limit=160000);c.run(0x800E02A8,a0=O,limit=160000)
        if callbacks:
            dispatch_callbacks(self,c)
        c.effect_context_report=effect_report(c)
