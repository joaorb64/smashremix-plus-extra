"""Read-only, actual-capture reader for the closed source65/private104 trial.

No legacy102 initializer is called on104. No native execution, size/allocation,
actor, RSP, GPU, public or manual acceptance is supplied by this reader.
"""
import argparse
import json
from pathlib import Path
import re
import struct
import sys

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
import SSB
from tests.blitz_mips import CompiledRom, symbols
from scripts.subzero import ground_compact_private_contract_v1 as Q
from scripts.subzero.compiled_entry_low_ready_private_v1 import integer, owned_path, asm_value

C, P = Q.C, Q.P
BUILD_SCHEMA = 'subzero-ground-compact-private104-compiled-capture-v1'
ACTIONS = {'DASH': 0xF, 'RUN': 0x10, 'RUN_BRAKE': 0x11, 'IDLE': 0xA}


def table_metadata(rom, build):
    pos = integer(build['file_table_rom_offset'], 'File table offset')
    count = integer(build['file_table_count'], 'File table count')
    if not (0 < count < 0x10000 and 0 < pos < len(rom.data)-(count+1)*12):
        raise ValueError('Actual bounded File table metadata required')
    if (pos != struct.unpack_from('>I', rom.data, 0x41F08)[0]
            or (pos, count) != (asm_value(rom.data, 0x527E4, 0x527F4),
                                asm_value(rom.data, 0x527E8, 0x527F8))):
        raise ValueError('File table metadata differs from matching native code/data')
    table = SSB.SSBtbl.fromROM(SSB.N64(rom.data), pos=pos, num=count)
    if len(table) != count:
        raise ValueError('Actual File table decode extent differs')
    return pos, count, table


class CapturedGroundCompact104:
    def __init__(self, capture, baseline_capture):
        self.capture = Path(capture).resolve()
        b = self.build = C.read(C.safe(self.capture, 'build.json'))
        if (b['schema'] != BUILD_SCHEMA or b['character'] != 'SubZero'
                or b['passed'] is not True or b['installed'] is not False
                or b['native_heap_player_GPU_or_gameplay_qualified'] is not False):
            raise ValueError('Actual uninstalled private104 build capture required')
        self.package = self.capture/'inputs'
        self.view = Q.guard(self.package)
        self.manifest = C.read(C.safe(self.package, 'export-manifest.json'))
        if (self.view['RAW'] != b['source_inputs_sha256']
                or len(self.view['RAW']) != 104
                or C.sha(C.safe(self.package, 'export-manifest.json')) != b['source_manifest_sha256']):
            raise ValueError('Complete captured104 source/manifest ledger differs')
        self.rom_path = owned_path(self.capture, b['captured_rom'])
        self.symbol_path = owned_path(self.capture, b['captured_symbols'])
        if (C.sha(self.rom_path) != b['rom_sha256']
                or C.sha(self.symbol_path) != b['symbols_sha256']):
            raise ValueError('Matching captured ROM/symbol RAW required')
        relative = Path(b['processed_package'])
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError('Processed tree must be capture-relative')
        self.processed = (self.capture/relative).resolve()
        if (not self.processed.is_relative_to(self.capture)
                or C.inventory(self.processed) != b['processed_inputs_sha256']):
            raise ValueError('Complete processed runtime tree differs')
        self.rom, self.labels = CompiledRom(self.rom_path), symbols(self.symbol_path)
        self.table_position, self.table_count, self.table = table_metadata(self.rom, b)
        definitions = C.safe(self.capture, 'File.asm')
        if C.sha(definitions) != b['file_definitions_sha256']:
            raise ValueError('Matching generated File definitions RAW required')
        pairs = re.findall(r'constant\s+(SUBZERO_[A-Za-z0-9_]+)\(0x([0-9A-Fa-f]+)\)',
                           definitions.read_text(encoding='utf-8'))
        self.definitions = {name.upper(): int(value, 16) for name, value in pairs}
        expected = {'SUBZERO_MAIN', 'SUBZERO_CHARACTER', 'SUBZERO_FILE_ICE_SHOT'} | {
            'SUBZERO_ANIM_'+slot for slot in self.manifest['animations']}
        if (len(self.manifest['animations']) != 61 or len(expected) != 64
                or len(pairs) != len(self.definitions) or set(self.definitions) != expected
                or len(set(self.definitions.values())) != len(expected)
                or any(not 0 <= fid < self.table_count for fid in self.definitions.values())):
            raise ValueError('Exact64 unaliased registered resources/61 active clips required')
        self.struct = self.labels['Character.SUBZERO_character_struct']
        self.fighter_id = self.rom.fighter_id(self.struct)
        stated = int(b['fighter_id'], 16) if type(b['fighter_id']) is str else integer(b['fighter_id'], 'fighter ID')
        if (self.fighter_id != stated
                or (self.rom.word(self.struct), self.rom.word(self.struct+12)) !=
                   (self.definitions['SUBZERO_MAIN'], self.definitions['SUBZERO_CHARACTER'])):
            raise ValueError('Actual fighter/FTData/File mapping differs')
        self.profile = C.read(C.safe(self.package, 'profile.json'))
        self.resource_rows = []
        for slot in sorted(self.manifest['animations']):
            fid = self.definitions['SUBZERO_ANIM_'+slot]
            entry = self.table[fid]
            raw = bytes(entry.extract('data'))
            if (raw != C.safe(self.package, 'animations/'+slot+'.bin').read_bytes()
                    or raw != C.safe(self.processed, 'animations/'+slot+'.bin').read_bytes()
                    or (entry.tbl, entry.res) != (0, None)):
                raise ValueError('Compiled/source/processed clip or relocation heads differ: '+slot)
            self.resource_rows.append(dict(slot=slot, file=fid, bytes=len(raw), sha256=C.digest(raw)))
        cfg = yaml.safe_load(C.safe(self.processed, 'config.yaml').read_text(encoding='utf-8'))
        self.static_rows = []
        for definition, name, offsets in (
                ('SUBZERO_MAIN', 'main.bin', cfg['offsets']['main']),
                ('SUBZERO_CHARACTER', 'character.bin', cfg['offsets']['character']),
                ('SUBZERO_FILE_ICE_SHOT', 'ice_shot.bin', cfg['files'][0][1:3])):
            fid = self.definitions[definition]
            entry = self.table[fid]
            heads = tuple(None if int(str(value), 16) == 0x3FFFC else int(str(value), 16) for value in offsets)
            raw = bytes(entry.extract('data'))
            if raw != C.safe(self.processed, name).read_bytes() or (entry.tbl, entry.res) != heads:
                raise ValueError('Actual compiled/processed static resource differs: '+name)
            self.static_rows.append(dict(name=name, file=fid, bytes=len(raw), sha256=C.digest(raw)))
        self.main = bytes(self.table[self.definitions['SUBZERO_MAIN']].extract('data'))
        self.model = bytes(self.table[self.definitions['SUBZERO_CHARACTER']].extract('data'))
        self.bindings = {slot: self.binding(slot) for slot in ACTIONS}
        for slot, row in Q.MOTIONS.items():
            raw = self.bindings[slot]['binary']
            if len(raw) != row['bytes'] or C.digest(raw) != row['sha256']:
                raise ValueError('Typed compact motion subject differs: '+slot)
        self.compare_baseline(baseline_capture)

    def binding(self, slot):
        if slot not in ACTIONS:
            raise ValueError('Only three ground roles and neutral control are exposed')
        action = ACTIONS[slot]
        words = [self.rom.word(0x80128DD8+20*action+4*i) for i in range(5)]
        index = words[0] >> 22
        count, array = self.rom.word(self.struct+0x6C), self.rom.word(self.struct+0x64)
        if index & 0x200 or not 0 < count <= 512 or not 0 <= index < count:
            raise ValueError('Actual inline primary count/nonnegative motion index required')
        fid, command, flags = [self.rom.word(array+12*index+4*i) for i in range(3)]
        if fid != self.definitions['SUBZERO_ANIM_'+slot] or flags != 1:
            raise ValueError('Actual last-writer File/flags1 binding differs')
        return dict(slot=slot, action=action, descriptor_words=words, index=index,
                    file=fid, command=command, flags=flags,
                    binary=bytes(self.table[fid].extract('data')))

    def compare_baseline(self, capture):
        base = Path(capture).resolve()
        self.baseline_capture = base
        b = C.read(C.safe(base, 'build.json'))
        self.baseline_RAW = P.guard(base/'inputs')['RAW']
        if (b['schema'] != 'subzero-entry-low-ready-public102-compiled-capture-v1'
                or b['passed'] is not True or b['rom_sha256'] != P.ROM_SHA
                or b['symbols_sha256'] != P.SYMBOLS_SHA
                or self.baseline_RAW != self.view['profile']['predecessor102_RAW']):
            raise ValueError('Explicit exact authenticated public102 baseline capture required')
        rp, sp = owned_path(base, b['captured_rom']), owned_path(base, b['captured_symbols'])
        if C.sha(rp) != P.ROM_SHA or C.sha(sp) != P.SYMBOLS_SHA:
            raise ValueError('Public102 baseline ROM/symbol bytes changed')
        rom, labels = CompiledRom(rp), symbols(sp)
        _, _, table = table_metadata(rom, b)
        definitions = C.safe(base, 'File.asm')
        if C.sha(definitions) != b['file_definitions_sha256']:
            raise ValueError('Explicit baseline generated File definitions changed')
        definition_text = definitions.read_text(encoding='utf-8')
        self.baseline_readset = {str(path): C.sha(path) for path in (base/'build.json', definitions, rp, sp)}
        at = labels['Character.SUBZERO_character_struct']
        if (self.main != bytes(table[rom.word(at)].extract('data'))
                or self.model != bytes(table[rom.word(at+12)].extract('data'))):
            raise ValueError('Entire processed Main/model changed; no masked correspondence accepted')
        protected = []
        for name, fid in self.definitions.items():
            old_id = rom.word(at) if name == 'SUBZERO_MAIN' else rom.word(at+12) if name == 'SUBZERO_CHARACTER' else None
            if old_id is None:
                match = re.search(r'constant\s+'+re.escape(name)+r'\(0x([0-9A-Fa-f]+)\)',
                                  definition_text)
                if match is None:
                    raise ValueError('Baseline lacks matching resource role: '+name)
                old_id = int(match.group(1), 16)
            if name not in {'SUBZERO_ANIM_'+slot for slot in Q.MOTIONS}:
                if bytes(self.table[fid].extract('data')) != bytes(table[old_id].extract('data')):
                    raise ValueError('Protected registered resource differs: '+name)
                protected.append(name)
        if len(protected) != 61:
            raise ValueError('Exact61 unchanged registered resources required')
        for row in self.bindings.values():
            old = [rom.word(0x80128DD8+20*row['action']+4*i) for i in range(5)]
            old_array = rom.word(at+0x64)
            old_record = [rom.word(old_array+12*(old[0]>>22)+4*i) for i in range(3)]
            if row['descriptor_words'] != old or [row['command'], row['flags']] != old_record[1:]:
                raise ValueError('Native status descriptor/callback/event/flag semantics changed')
        self.baseline_comparison = dict(build_sha256=C.sha(base/'build.json'),
            rom_sha256=P.ROM_SHA, symbols_sha256=P.SYMBOLS_SHA,
            entire_processed_Main_and_model_RAW_exact=True,
            protected61_registered_resources=sorted(protected), common4_descriptors_RAW_exact=True,
            ground3_events_callbacks_flags_unchanged=True)

    def summary(self):
        return dict(schema='subzero-private104-source65-compiled-reader-v1', passed=True,
            build_sha256=C.sha(self.capture/'build.json'), rom_sha256=C.sha(self.rom_path),
            symbols_sha256=C.sha(self.symbol_path), source104_manifest_sha256=self.build['source_manifest_sha256'],
            fighter_id=self.fighter_id, table_offset=self.table_position, table_count=self.table_count,
            resources=self.resource_rows+self.static_rows,
            bindings=[{k:v for k,v in row.items() if k != 'binary'} for row in self.bindings.values()],
            baseline=self.baseline_comparison,
            native_consumer_real_heap_GC_actor_RSP_GPU_public_manual_accepted=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--baseline-capture', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    out, cap = a.output.resolve(), a.capture.resolve()
    if out.exists() or out.is_relative_to(cap) or not out.is_relative_to(cap.parent):
        raise ValueError('Fresh sibling read-only report required')
    view = CapturedGroundCompact104(cap, a.baseline_capture)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('xb') as stream:
        stream.write(C.encode(view.summary()))
    print(json.dumps(dict(passed=True, resources=64, fighter_id=view.fighter_id, native_executed=False)))


if __name__ == '__main__':
    main()
