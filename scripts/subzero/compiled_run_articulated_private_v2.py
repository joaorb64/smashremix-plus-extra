"""Typed read-only File/binding reader for one actual private97 capture.

This executes no MIPS, constructor, allocator, parser/player, RSP or GPU. It
does not call a legacy95 test initializer or modify shared fixture globals.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import SSB
from tests.blitz_mips import CompiledRom, symbols
from scripts.subzero import run_articulated_private_contract_v1 as C

BUILD_SCHEMA = 'subzero-run-articulated-private97-compiled-capture-v1'


def integer(value, name):
    if type(value) is not int:
        raise ValueError(name + ' must be an integer, excluding bool')
    return value


def owned_path(capture, text):
    if type(text) is not str:
        raise ValueError('An actual captured path is required')
    path = Path(text)
    path = path.resolve() if path.is_absolute() else (capture/path).resolve()
    if not path.is_relative_to(capture):
        raise ValueError('Captured input escapes its immutable capture directory')
    C.safe(capture, path.relative_to(capture).as_posix())
    return path


def asm_value(data, upper, lower):
    a, b = (struct.unpack_from('>I', data, off)[0] for off in (upper, lower))
    if a >> 26 != 15 or b >> 26 not in (9, 13) or (b >> 21) & 31 != (a >> 16) & 31:
        raise ValueError('Actual native File-table LUI/immediate pair changed')
    low = b & 0xFFFF
    if b >> 26 == 9 and low & 0x8000:
        low -= 0x10000
    return ((a & 0xFFFF) << 16) + low


class CapturedRun97:
    def __init__(self, capture):
        self.capture = Path(capture).resolve()
        self.build = C.read(C.safe(self.capture, 'build.json'))
        b = self.build
        if (b['schema'] != BUILD_SCHEMA or b['character'] != 'SubZero'
                or b['passed'] is not True or b['installed'] is not False
                or b['native_heap_player_GPU_or_gameplay_qualified'] is not False):
            raise ValueError('One typed actual private97 capture is required')
        self.package = self.capture/'inputs'
        self.view = C.guard(self.package)
        if (b['active_owned_RUN_sha256'] != C.NEW_RUN or b['source60_sha256'] != C.SOURCE60
                or b['historical_source59_sha256'] != C.SOURCE59
                or b['canonical95_before_RAW'] != self.view['profile']['predecessor95_RAW']):
            raise ValueError('Compiled capture source/history roles differ')
        if self.view['RAW'] != b['source_inputs_sha256'] or len(b['source_inputs_sha256']) != 97:
            raise ValueError('Complete captured source97 RAW ledger differs')
        if C.sha(C.safe(self.package,'export-manifest.json')) != b['source_manifest_sha256']:
            raise ValueError('Captured source manifest differs')
        self.rom_path = owned_path(self.capture,b['captured_rom'])
        self.symbol_path = owned_path(self.capture,b['captured_symbols'])
        if C.sha(self.rom_path) != b['rom_sha256'] or C.sha(self.symbol_path) != b['symbols_sha256']:
            raise ValueError('Actual captured ROM/symbol bytes differ')
        definitions_path = C.safe(self.capture,'File.asm')
        if C.sha(definitions_path) != b['file_definitions_sha256']:
            raise ValueError('Actual generated File definitions differ')
        processed = Path(b['processed_package'])
        if processed.is_absolute() or '..' in processed.parts:
            raise ValueError('Processed package must be capture-relative')
        self.processed = (self.capture/processed).resolve()
        if not self.processed.is_relative_to(self.capture):
            raise ValueError('Processed package escapes capture')
        if C.inventory(self.processed) != b['processed_inputs_sha256']:
            raise ValueError('Complete captured processed runtime tree differs')
        self.rom = CompiledRom(self.rom_path)
        self.labels = symbols(self.symbol_path)
        pos = integer(b['file_table_rom_offset'],'file_table_rom_offset')
        count = integer(b['file_table_count'],'file_table_count')
        if pos <= 0 or count <= 0 or pos+(count+1)*12 > len(self.rom.data):
            raise ValueError('Actual compiled File-table bounds are invalid')
        pointer = struct.unpack_from('>I', self.rom.data,0x41F08)[0]
        pointer_asm = asm_value(self.rom.data,0x527E4,0x527F4)
        count_asm = asm_value(self.rom.data,0x527E8,0x527F8)
        if (pos,count) != (pointer_asm,count_asm) or pointer != pos:
            raise ValueError('Captured File-table metadata disagrees with actual native pointers/count')
        self.table = SSB.SSBtbl.fromROM(SSB.N64(self.rom.data),pos=pos,num=count)
        if len(self.table) != count:
            raise ValueError('Explicit File-table decode count differs')
        self.table_position, self.table_count = pos, count
        pairs = re.findall(r'constant\s+(SUBZERO_[A-Za-z0-9_]+)\(0x([0-9A-Fa-f]+)\)',
            definitions_path.read_text(encoding='utf-8'))
        self.definitions = {name.upper():int(value,16) for name,value in pairs}
        expected = {'SUBZERO_MAIN','SUBZERO_CHARACTER','SUBZERO_FILE_ICE_SHOT'} | {
            'SUBZERO_ANIM_'+s for s in self.view['manifest']['animations']}
        if (len(pairs) != len(self.definitions) or set(self.definitions) != expected
                or len(set(self.definitions.values())) != 62
                or any(not 0 <= v < count for v in self.definitions.values())):
            raise ValueError('Exact62 unique own registered File identities required')
        self.struct = self.labels['Character.SUBZERO_character_struct']
        self.fighter_id = self.rom.fighter_id(self.struct)
        expected_id = int(b['fighter_id'],16) if type(b['fighter_id']) is str else integer(b['fighter_id'],'fighter_id')
        if self.fighter_id != expected_id:
            raise ValueError('Actual native struct/fighter-ID mapping differs')
        if (self.rom.word(self.struct),self.rom.word(self.struct+0xC)) != (
                self.definitions['SUBZERO_MAIN'],self.definitions['SUBZERO_CHARACTER']):
            raise ValueError('Actual Main/model File publications differ')
        self.profile = C.read(C.safe(self.package,'profile.json'))
        self.manifest = self.view['manifest']
        self.resource_rows = []
        for slot in sorted(self.manifest['animations']):
            name = 'SUBZERO_ANIM_'+slot
            file_id = self.definitions[name]
            entry = self.table[file_id]
            data = bytes(entry.extract('data'))
            source = C.safe(self.package,'animations/'+slot+'.bin').read_bytes()
            processed_data = C.safe(self.processed,'animations/'+slot+'.bin').read_bytes()
            if data != source or data != processed_data or (entry.tbl,entry.res) != (0,None):
                raise ValueError('Actual compiled/processed/source animation differs: '+slot)
            self.resource_rows.append(dict(slot=slot,file=file_id,bytes=len(data),sha256=C.digest(data),
                table_head=entry.tbl,resource_head=entry.res,new_RUN_subject=slot=='RUN'))
        cfg = yaml.safe_load(C.safe(self.processed,'config.yaml').read_text(encoding='utf-8'))
        def heads(row):
            values = [int(str(v),16) for v in row]
            return tuple(None if v == 0x3FFFC else v for v in values)
        self.static_rows = []
        for definition,name,offsets in (
                ('SUBZERO_MAIN','main.bin',cfg['offsets']['main']),
                ('SUBZERO_CHARACTER','character.bin',cfg['offsets']['character']),
                ('SUBZERO_FILE_ICE_SHOT','ice_shot.bin',cfg['files'][0][1:3])):
            entry = self.table[self.definitions[definition]]
            data = bytes(entry.extract('data'))
            if data != C.safe(self.processed,name).read_bytes() or (entry.tbl,entry.res) != heads(offsets):
                raise ValueError('Actual compiled processed resource/relocation metadata differs: '+name)
            self.static_rows.append(dict(name=name,file=self.definitions[definition],bytes=len(data),
                sha256=C.digest(data),table_head=entry.tbl,resource_head=entry.res))
        self.main = bytes(self.table[self.definitions['SUBZERO_MAIN']].extract('data'))
        self.model = bytes(self.table[self.definitions['SUBZERO_CHARACTER']].extract('data'))
        self.run_binding = self.binding('RUN')
        self.idle_binding = self.binding('IDLE')

    def binding(self,slot):
        if slot not in ('RUN','IDLE'):
            raise ValueError('This bounded reader exposes only RUN and neutral control bindings')
        action = 0x10 if slot=='RUN' else 0xA
        words = [self.rom.word(0x80128DD8+action*20+i*4) for i in range(5)]
        index = words[0] >> 22
        if index & 0x200:
            raise ValueError('RUN/Idle must have an actual nonnegative parameter index')
        array = self.rom.word(self.struct+0x64)
        count = self.rom.word(self.struct+0x6C)  # Native primary count is inline; menu+0x70 is a pointer.
        if not 0 < count <= 512 or not 0 <= index < count:
            raise ValueError('Actual parameter index/count is outside bounded ABI')
        file_id,command,flags = [self.rom.word(array+index*12+i*4) for i in range(3)]
        if file_id != self.definitions['SUBZERO_ANIM_'+slot] or flags != 1:
            raise ValueError('Actual File/flag1 binding differs')
        if slot=='RUN':
            historical = self.view['historical95_manifest']['motion_authoring']['motion_tuning']['RUN']
            if index != historical['index'] or command != historical['command'] or words[1:] != historical['callbacks']:
                raise ValueError('RUN index/event/native callbacks changed')
        return dict(slot=slot,action=action,descriptor_words=words,index=index,file=file_id,
            command=command,flags=flags,binary=bytes(self.table[file_id].extract('data')),
            actual_compiled_resource_only=True)

    def summary(self):
        clean = lambda row:{k:v for k,v in row.items() if k!='binary'}
        return dict(schema='subzero-private97-compiled-resource-binding-reader-v2',passed=True,
            build_sha256=C.sha(self.capture/'build.json'),ROM_sha256=C.sha(self.rom_path),
            symbols_sha256=C.sha(self.symbol_path),source97_manifest_sha256=self.build['source_manifest_sha256'],
            actual_fighter_id=self.fighter_id,actual_character_struct=self.struct,
            explicit_File_table_rom_offset=self.table_position,actual_File_table_count=self.table_count,
            resources62=self.resource_rows+self.static_rows,active_animation_count=59,
            editable_source_actions=60,historical_source_actions=59,
            actual_RUN_binding=clean(self.run_binding),actual_Idle_binding=clean(self.idle_binding),
            source60_sha256=C.SOURCE60,historical_source59_sha256=C.SOURCE59,
            new_RUN_sha256=C.NEW_RUN,heap_native_parser_actor_cache_RSP_GPU_public_acceptance=False,
            processor_semantic_correctness_beyond_exact_processed_byte_correspondence_claimed=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    capture, output = args.capture.resolve(), args.output.resolve()
    if (output.exists() or not output.is_relative_to(capture.parent)
            or output.is_relative_to(capture)):
        raise ValueError('Fresh sibling readback only; never mutate captured inputs')
    reader=CapturedRun97(capture)
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('xb') as stream:
        stream.write(C.encode(reader.summary()))
    print(json.dumps(dict(passed=True,resources=62,fighter_id=reader.fighter_id,
        RUN_file=reader.run_binding['file'],flags=reader.run_binding['flags'],native_executed=False)))


if __name__=='__main__':main()
