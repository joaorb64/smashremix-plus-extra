"""Typed read-only File/binding reader for an actual private no-car source62 capture.

This executes no MIPS, constructor, allocator, parser/player, RSP or GPU. It
does not call a legacy95 test initializer or modify shared fixture globals.
"""
import argparse
import copy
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
from scripts.subzero import entry_low_ready_private_contract_v1 as Q
C,P=Q.C,Q.P

BUILD_SCHEMA = 'subzero-entry-low-ready-private-source62-compiled-capture-v1'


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


class CapturedEntryLowReady102:
    def __init__(self, capture, baseline_capture):
        self.capture = Path(capture).resolve()
        self.build = C.read(C.safe(self.capture, 'build.json'))
        b = self.build
        if (b['schema'] != BUILD_SCHEMA or b['character'] != 'SubZero'
                or b['passed'] is not True or b['installed'] is not False
                or b['native_heap_player_GPU_or_gameplay_qualified'] is not False):
            raise ValueError('One typed actual private source62 no-car capture is required')
        self.package = self.capture/'inputs'
        self.view = Q.guard(self.package)
        self.view['manifest']=C.read(C.safe(self.package,'export-manifest.json'))
        predecessor=Q.validate_profile(self.view['profile'])
        projected=copy.deepcopy(predecessor);del projected[P.MARKER]
        run_profile=C.read(C.safe(self.package,C.PROFILE))
        self.view['historical95_manifest']=C.historical_manifest(projected,run_profile)
        if (b['active_owned_RUN_sha256'] != C.NEW_RUN or b['source60_sha256'] != C.SOURCE60
                or b['historical_source59_sha256'] != C.SOURCE59
                or b['canonical97_before_RAW'] != self.view['profile']['predecessor97_RAW']
                or b['source62_sha256']!=Q.SOURCE62 or b['source62_scene']!=Q.SCENE):
            raise ValueError('Compiled capture source/history roles differ')
        if self.view['RAW'] != b['source_inputs_sha256'] or len(b['source_inputs_sha256']) != 97+len(Q.ADDITIONS):
            raise ValueError('Complete captured private102 RAW ledger differs')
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
                or len(set(self.definitions.values())) != len(expected)
                or any(not 0 <= v < count for v in self.definitions.values())):
            raise ValueError('Exact distinct registered own File identities required')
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
        self.entry_rows=[self.entry_binding(action)for action in range(0xE0,0xE4)]
        self.verify_no_car_tables()
        self.compare_baseline(baseline_capture)

    def entry_binding(self,action):
        if action not in range(0xE0,0xE4):raise ValueError('Exact four owned entry actions required')
        slot='ENTRY_START'if action<0xE2 else'ENTRY_END'
        words=[self.rom.word(self.labels['Character.SUBZERO_action_array']+(action-0xDC)*20+4*i)for i in range(5)]
        index=words[0]>>22
        count=self.rom.word(self.struct+0x6C)  # Primary inline count, NOT menu count pointer.
        array=self.rom.word(self.struct+0x64)
        if index&0x200 or not 0<count<=512 or not 0<=index<count:
            raise ValueError('Actual entry parameter index/count differs')
        file,command,flags=[self.rom.word(array+index*12+4*i)for i in range(3)]
        expected_update=0x8013DF7C if action<0xE2 else 0x8013DA94
        physics=self.labels['SubZeroEntryLowReady.entry_physics_']
        if (file!=self.definitions['SUBZERO_ANIM_'+slot]or flags!=1
                or command!=self.labels['SubZeroEntryLowReady.entry_moveset']
                or words[1:]!=[expected_update,0,physics,0]):
            raise ValueError('Actual last-writer entry File/flags/callbacks/owned commands differ')
        return dict(action=action,slot=slot,descriptor_words=words,index=index,file=file,
            command=command,flags=flags,binary=bytes(self.table[file].extract('data')),
            ordinary25_body=True,actual_compiled_resource_only=True)

    def verify_no_car_tables(self):
        script=self.rom.word(self.labels['Character.entry_script.table']+4*self.fighter_id)
        pair=[self.rom.word(self.labels['Character.entry_action.table']+8*self.fighter_id+4*i)for i in range(2)]
        if script!=0x8013DD68 or pair!=[0xE0,0xE1]:raise ValueError('Actual own no-vehicle routing differs')
        command=self.labels['SubZeroEntryLowReady.entry_moveset']
        physics=self.labels['SubZeroEntryLowReady.entry_physics_']
        if [self.rom.word(command+4*i)for i in range(3)]!=[0x04000001,0x5C000001,0]:
            raise ValueError('Owned quiet WAIT1/SET_FLAG2/END bytes differ')
        expected=[0x8C880084,0x8D0908E8,0x8D0A0854,0xAD2A001C,0x8D0A0858,
                  0xAD2A0020,0x8D0A085C,0x03E00008,0xAD2A0024]
        if [self.rom.word(physics+4*i)for i in range(9)]!=expected:
            raise ValueError('Owned translation-only saved-entry-position physics differs')
        if len({r['index']for r in self.entry_rows})!=4 or len({r['file']for r in self.entry_rows})!=2:
            raise ValueError('Four distinct parameter roles/two distinct source packet Files required')
        self.no_car_tables=dict(entry_script=script,entry_action_pair=pair,quiet_command_pointer=command,
            quiet_command_words=[0x04000001,0x5C000001,0],own_physics_pointer=physics,
            own_physics_words=expected,car_or_audio_or_dust_statically_requested=False,
            zero_native_car_or_B4B5_runtime_calls_accepted=False)

    def compare_baseline(self,baseline_capture):
        base=Path(baseline_capture).resolve();b=C.read(C.safe(base,'build.json'))
        if (b['schema']!='subzero-run-articulated-public97-compiled-capture-v1'
                or b['passed']is not True or b['rom_sha256']!=P.ROM_SHA
                or b['symbols_sha256']!=P.SYMBOLS_SHA
                or P.guard(base/'inputs')['RAW']!=self.view['profile']['predecessor97_RAW']):
            raise ValueError('Actual unchanged predecessor public97 capture required')
        rompath=owned_path(base,b['captured_rom']);sympath=owned_path(base,b['captured_symbols'])
        if C.sha(rompath)!=P.ROM_SHA or C.sha(sympath)!=P.SYMBOLS_SHA:
            raise ValueError('Predecessor ROM/symbol bytes changed')
        rom=CompiledRom(rompath);labels=symbols(sympath)
        pos,count=b['file_table_rom_offset'],b['file_table_count']
        if (type(pos)is not int or type(count)is not int or not 0<count<0x10000
                or pos!=struct.unpack_from('>I',rom.data,0x41F08)[0]
                or (pos,count)!=(asm_value(rom.data,0x527E4,0x527F4),asm_value(rom.data,0x527E8,0x527F8))):
            raise ValueError('Actual predecessor File-table metadata differs')
        table=SSB.SSBtbl.fromROM(SSB.N64(rom.data),pos=pos,num=count)
        structure=labels['Character.SUBZERO_character_struct']
        oldmain=bytes(table[rom.word(structure)].extract('data'))
        oldmodel=bytes(table[rom.word(structure+12)].extract('data'))
        if self.model!=oldmodel:raise ValueError('Compiled model changed from predecessor; no HUD masking allowed')
        # Main may contain processed resource IDs. Report exact comparison;
        # source Main is protected97 RAW and current compiled Main is already
        # required to match its exact captured processed output above.
        main_diffs=[i for i in range(min(len(self.main),len(oldmain)))if self.main[i]!=oldmain[i]]
        for row in self.entry_rows:
            original=[rom.word(labels['Character.SUBZERO_action_array']+(row['action']-0xDC)*20+4*i)for i in range(5)]
            if row['descriptor_words'][0]!=original[0]:raise ValueError('Entry descriptor parameter/staling header changed')
        protected={n:self.view['RAW'][n]for n in ('main.bin','character.bin','animations/RUN.bin',C.SCENE,'subzero.blend')}
        if any(h!=self.view['profile']['predecessor97_RAW'][n]for n,h in protected.items()):
            raise ValueError('Protected source Main/model/currentRUN/old scenes changed')
        self.baseline_comparison=dict(build_sha256=C.sha(base/'build.json'),ROM_sha256=P.ROM_SHA,
            symbols_sha256=P.SYMBOLS_SHA,protected_source_resources_RAW=protected,
            entire_compiled_model_RAW_exact=True,current_RUN_payload_RAW_exact=True,
            compiled_Main_RAW_equal=self.main==oldmain,compiled_Main_bytes=[len(oldmain),len(self.main)],
            compiled_Main_different_common_byte_offsets=main_diffs,
            compiled_Main_semantic_equivalence_beyond_processed_correspondence_accepted=False)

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
        return dict(schema='subzero-entry-low-ready-private102-compiled-resource-binding-reader-v1',passed=True,
            build_sha256=C.sha(self.capture/'build.json'),ROM_sha256=C.sha(self.rom_path),
            symbols_sha256=C.sha(self.symbol_path),source102_manifest_sha256=self.build['source_manifest_sha256'],
            actual_fighter_id=self.fighter_id,actual_character_struct=self.struct,
            explicit_File_table_rom_offset=self.table_position,actual_File_table_count=self.table_count,
            resources=self.resource_rows+self.static_rows,active_animation_count=len(self.manifest['animations']),
            editable_source_actions=62,preserved_source60_actions=60,historical_source_actions=59,
            actual_RUN_binding=clean(self.run_binding),actual_Idle_binding=clean(self.idle_binding),
            actual_entry4_bindings=[clean(row)for row in self.entry_rows],
            actual_no_car_tables=self.no_car_tables,baseline_comparison=self.baseline_comparison,
            source62_sha256=Q.SOURCE62,
            source60_sha256=C.SOURCE60,historical_source59_sha256=C.SOURCE59,
            new_RUN_sha256=C.NEW_RUN,heap_native_parser_actor_cache_RSP_GPU_public_acceptance=False,
            processor_semantic_correctness_beyond_exact_processed_byte_correspondence_claimed=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--baseline-capture',type=Path,required=True)
    args=parser.parse_args()
    capture, output = args.capture.resolve(), args.output.resolve()
    if (output.exists() or not output.is_relative_to(capture.parent)
            or output.is_relative_to(capture)):
        raise ValueError('Fresh sibling readback only; never mutate captured inputs')
    reader=CapturedEntryLowReady102(capture,args.baseline_capture)
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('xb') as stream:
        stream.write(C.encode(reader.summary()))
    print(json.dumps(dict(passed=True,resources=len(reader.resource_rows)+len(reader.static_rows),fighter_id=reader.fighter_id,
        RUN_file=reader.run_binding['file'],flags=reader.run_binding['flags'],native_executed=False)))


if __name__=='__main__':main()
