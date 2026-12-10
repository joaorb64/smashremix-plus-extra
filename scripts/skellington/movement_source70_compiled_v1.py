"""Read-only typed107 capture for the exact private movement70 subject.

No legacy entry/source65 initializer is applied to107. This reader establishes
source/processed/compiled resource identity and actual binding domains only;
native allocation, parser, actor, physics, RSP/GPU and gameplay remain separate.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'tests')]
from SSB import N64, SSBtbl, fetch, NALE, NALEnum
from scripts.skellington.entry_native_files import FileRom
from test_skellington_humanoid_runtime import symbols
from scripts.skellington import movement_source70_preview_context_v2 as SOURCE
from scripts.skellington import movement_rotation_cubic_v1 as CODEC

AUTHOR_SHA = 'b84332ee19a7524341ee1b30853d890f6dd19dc28e93e35cdd304b4bda9e62c1'
BUILD_SCHEMA = 'skellington-private-movement-source70-compiled-v1'
ACTIONS = dict(USP_GROUND=0xEB, JUMP=0x16, JUMP_BACK=0x17,
               JUMP_AERIAL=0x18, JUMP_AERIAL_BACK=0x19)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


class CapturedMovement107:
    def __init__(self, capture, study):
        self.capture = SOURCE.safe(capture)
        self.source = SOURCE.require_study(study, AUTHOR_SHA)
        self.build = b = json.loads(SOURCE.safe(self.capture/'build.json').read_text(encoding='utf-8-sig'))
        if (b['schema'] != BUILD_SCHEMA or b['source_author_sha256'] != AUTHOR_SHA
                or b['installed'] is not False or b['native_or_gameplay_accepted'] is not False):
            raise ValueError('Actual uninstalled source70/107 capture authority required')
        self.package, self.processed = self.capture/'inputs', self.capture/'package'
        if SOURCE.inventory(self.package) != self.source['RAW'] or b['package_sha256'] != self.source['RAW']:
            raise ValueError('Entire captured107 input set differs from saved source')
        self.processed_RAW = SOURCE.inventory(self.processed)
        self.rom_path = SOURCE.safe(Path(b['captured_rom']))
        self.symbol_path = SOURCE.safe(self.capture/'symbols.log')
        if (not self.rom_path.is_relative_to(self.capture)
                or SOURCE.sha(self.rom_path).lower() != b['rom_sha256'].lower()
                or SOURCE.sha(self.symbol_path).lower() != b['symbols_sha256'].lower()
                or (self.capture/'InputDelay.asm').read_bytes() != (self.capture/'canonical-InputDelay.asm').read_bytes()):
            raise ValueError('Owned matching ROM/symbols and canonical InputDelay required')
        self.rom, self.labels = FileRom(self.rom_path), symbols(self.symbol_path)
        n64 = N64(self.rom.data)
        self.table_position = fetch(n64, NALE[0][1][0])
        self.table_count = n64.getASMvalue(NALEnum[0][0], NALEnum[0][1])
        if (self.table_position != struct.unpack_from('>I', self.rom.data, 0x41F08)[0]
                or self.table_position != n64.getASMvalue(0x527E4, 0x527F4)
                or self.table_count != n64.getASMvalue(0x527E8, 0x527F8)
                or not 0 < self.table_count < 0x10000
                or not 0 < self.table_position < len(self.rom.data)-(self.table_count+1)*12):
            raise ValueError('Actual File table metadata differs from native code/data')
        self.table = SSBtbl.fromROM(n64, pos=self.table_position, num=self.table_count)
        file_text = SOURCE.safe(self.capture/'File.asm').read_text()
        pairs = re.findall(r'constant\s+(SKELLINGTON_\w+)\((0x[\dA-Fa-f]+|\d+)\)', file_text)
        self.definitions = {n:int(v,0) for n,v in pairs}
        self.struct = self.labels['Character.SKELLINGTON_character_struct']
        self.fighter_id = self.rom.fighter_id(self.struct)
        stated = int(b['fighter_id'],0) if type(b['fighter_id']) is str else b['fighter_id']
        if type(stated) is not int or self.fighter_id != stated:
            raise ValueError('Actual FTData fighter ID differs from capture metadata')
        expected = {'SKELLINGTON_MAIN':'main.bin', 'SKELLINGTON_CHARACTER':'character.bin'}
        expected.update({'SKELLINGTON_ANIM_'+s:'animations/'+s+'.bin'
                         for s in (*self.source['bindings'], 'ENTRY_HILL')})
        for field, path in ((0x10,'shield_pose.bin'), (0x14,'entry_hill.bin')):
            fid = self.rom.word(self.struct+field)
            names = [n for n,v in self.definitions.items() if v == fid]
            if len(names) != 1:
                raise ValueError('Actual shield/prop File lacks one unaliased declaration')
            expected[names[0]] = path
        if (len(pairs) != len(self.definitions) or len(expected) != 68
                or set(self.definitions) != set(expected)
                or len(set(self.definitions.values())) != 68
                or any(not 0 <= v < self.table_count for v in self.definitions.values())):
            raise ValueError('Exactly68 unaliased Skellington resource roles required')
        self.resource_rows = []
        for name,path in expected.items():
            fid = self.definitions[name]
            entry = self.table[fid]
            raw = bytes(entry.extract('data'))
            if raw != SOURCE.safe(self.processed/path).read_bytes():
                raise ValueError('Entire compiled/processed resource differs: '+name)
            if path not in ('main.bin','character.bin') and raw != SOURCE.safe(self.package/path).read_bytes():
                raise ValueError('Protected source/compiled payload differs: '+name)
            if path.startswith('animations/') and (entry.tbl,entry.res) != (0,None):
                raise ValueError('Ordinary animation relocation heads differ: '+name)
            self.resource_rows.append(dict(name=name, path=path, File=fid,
                bytes=len(raw), sha256=digest(raw)))
        if (self.rom.word(self.struct), self.rom.word(self.struct+12)) != (
                self.definitions['SKELLINGTON_MAIN'], self.definitions['SKELLINGTON_CHARACTER']):
            raise ValueError('Actual FTData Main/model File mapping differs')
        self.profile = json.loads((self.package/'profile.json').read_bytes())
        self.bindings = {slot:self.binding(slot) for slot in ACTIONS}
        self.readset = {str(p):SOURCE.sha(p) for p in (self.capture/'build.json',
            self.capture/'File.asm', self.rom_path, self.symbol_path,
            self.capture/'InputDelay.asm',self.capture/'canonical-InputDelay.asm')}

    def binding(self, slot):
        action = ACTIONS[slot]
        address = (self.labels['Character.SKELLINGTON_action_array']+20*(action-0xDC)
                   if action >= 0xDC else 0x80128DD8+20*action)
        words = [self.rom.word(address+4*i) for i in range(5)]
        index = words[0] >> 22
        count, array = self.rom.word(self.struct+0x6C), self.rom.word(self.struct+0x64)
        if index & 0x200 or not 0 < count <= 512 or not 0 <= index < count:
            raise ValueError('Actual inline primary count/nonnegative parameter index required')
        fid, command, flags = [self.rom.word(array+12*index+4*i) for i in range(3)]
        if fid != self.definitions['SKELLINGTON_ANIM_'+slot] or flags != 1:
            raise ValueError('Actual last-writer File/flags1 binding differs: '+slot)
        raw = bytes(self.table[fid].extract('data'))
        CODEC.decode_mixed(slot,raw)  # Exact opt-in scope, all26 explicit nine-channel scripts.
        return dict(slot=slot,action=action,descriptor_words=words,index=index,
                    file=fid,command=command,flags=flags,binary=raw)

    def unchanged(self):
        SOURCE.unchanged(self.source)
        if (SOURCE.inventory(self.package) != self.source['RAW']
                or SOURCE.inventory(self.processed) != self.processed_RAW
                or any(SOURCE.sha(Path(p)) != h for p,h in self.readset.items())):
            raise ValueError('Actual captured source/processed/ROM/read set changed')

    def summary(self):
        return dict(schema='skellington-private107-typed-resource-reader-v1', passed=True,
            source_author_sha256=AUTHOR_SHA, source107_RAW=self.source['RAW'],
            captured_build_sha256=self.readset[str(self.capture/'build.json')],
            rom_sha256=self.build['rom_sha256'], symbols_sha256=self.build['symbols_sha256'],
            fighter_id=self.fighter_id, File_table_offset=self.table_position,
            File_table_count=self.table_count, resources=self.resource_rows,
            bindings=[{k:v for k,v in row.items() if k != 'binary'} for row in self.bindings.values()],
            native_parser_allocation_actor_physics_GPU_or_manual_accepted=False)


def main():
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--capture',type=Path,required=True)
    p.add_argument('--source-study',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args = p.parse_args()
    output,capture,study = map(SOURCE.safe,(args.output,args.capture,args.source_study))
    if (os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1' or output.exists()
            or output.is_relative_to(capture) or not output.is_relative_to(capture.parent)
            or output.is_relative_to(study)):
        raise ValueError('Existing lease and fresh sibling static-read report required')
    report = dict(schema='skellington-private107-typed-resource-reader-v1',passed=False)
    error,view = None,None
    try:
        view = CapturedMovement107(capture,study)
        view.unchanged()
        report = view.summary()
    except BaseException as exc:
        error = exc
        report.update(exception_type=type(exc).__name__,exception=str(exc))
    finally:
        if view is not None:
            try:
                view.unchanged()
                report['finally_all_readsets_unchanged'] = True
            except BaseException as exc:
                report.update(passed=False,finally_all_readsets_unchanged=False,
                    preservation_exception=str(exc))
                if error is None:
                    error = exc
        output.parent.mkdir(parents=True,exist_ok=True)
        with output.open('xb') as stream:
            stream.write((json.dumps(report,indent=2,allow_nan=False)+'\n').encode())
    if error is not None:
        raise error.with_traceback(error.__traceback__)
    print(json.dumps(dict(passed=True,resources=len(report['resources']),fighter_id=report['fighter_id'])))


if __name__ == '__main__':
    main()
