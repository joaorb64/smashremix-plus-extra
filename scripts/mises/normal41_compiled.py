"""Actual captured41/19-File reader; old7 remain a named subset of all17.

Never maps prospective parameter cells, event buffers or actor-kind overrides.
Source25, first source export and actual native prerequisite pins are mandatory.
"""
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from SSB import N64, SSBtbl
from tests.blitz_mips import symbols
from scripts.blitz.boot_check import audit as boot_audit
from scripts.blitz_humanoid.profile import chain
from scripts.mises import normal41_contract as C
from scripts.mises import normal41_processing as PROCESS
from scripts.mises.normals_native_context import NormalRom, ROUTES
from scripts.mises.attack_data import ATTACKS
from scripts.mises.signature_data import SLOTS

OLD_ACTIONS = {'IDLE': 0xA, 'NSP_GROUND': 0xE4, 'NSP_AIR': 0xE5, 'USP_GROUND': 0xEB,
    'USP_AIR': 0xEE, 'FALL_SPECIAL': 0x3A, 'LANDING_SPECIAL': 0x3B}


def event_bytes(slot, book):
    """Independent primary Moveset HITBOX/WAIT/flag encoding, no BASS payload."""
    spec = ATTACKS[slot]
    words = [0x18000000] + ([0x58000000] if slot.startswith('JAB_') else []) + [0x04000000 | spec['on']]
    data = bytearray(struct.pack('>' + 'I' * len(words), *words))
    x, y, z = book['hitbox_center']
    half = (0x0C00 + (10 >> 3), (10 << 13) + (spec['damage'] << 5) + 0x10,
        book['hitbox_radius'] << 1, x, y, z, (spec['angle'] << 6) + (70 >> 4),
        (70 << 12) + 3, 0x20, 20 << 7)
    data.extend(struct.pack('>10H', *(v & 65535 for v in half)))
    data.extend(struct.pack('>2I', 0x04000000 | (spec['off'] - spec['on']), 0x18000000))
    if 'combo' in spec:
        data.extend(struct.pack('>2I', 0x04000000 | (spec['combo'] - spec['off']), 0x58000001))
    data.extend(bytes(4))
    return bytes(data)


class CapturedNormals:
    def __init__(self, capture):
        self.capture = Path(capture).resolve()
        self.build = C.read(self.capture / 'build.json')
        self.package, self.processed = self.capture / 'source-inputs', self.capture / 'package'
        self.rom_path, self.symbol_path = Path(self.build['rom']), Path(self.build['symbols'])
        C.need(self.package.is_dir() and self.processed.is_dir(), 'Actual full41 snapshot and processed package required')
        self.record, self.raw = C.guard(self.package, self.capture / 'production-prerequisites.json')
        C.need(self.raw == self.build['source41_RAW'] and len(self.raw) == 41,
               'Actual all41 current capture differs from start-frozen source')
        for path, key in [(self.rom_path, 'rom_sha256'), (self.symbol_path, 'symbols_sha256'),
                          (self.capture / 'File.asm', 'file_definitions_sha256')]:
            C.need(C.sha(path) == self.build[key], 'Actual immutable capture changed: ' + str(path))
        self.profile = C.read(self.package / 'profile.json')
        self.labels = symbols(self.symbol_path)
        self.rom = NormalRom(self.rom_path)
        self.struct = self.labels['Character.MISES_character_struct']
        self.own_id = self.rom.fighter_id(self.struct)
        printed = re.findall(r'^MISES ID:\s*(0x[0-9A-Fa-f]+)', (self.capture / 'output.log').read_text(), re.M)
        C.need(len(printed) == 1 and int(printed[0], 16) == self.own_id == int(self.build['fighter_id'], 16),
               'Actual fresh printed/compiled Mises identity differs')
        self.table = SSBtbl.fromROM(N64(self.rom.data))
        self.files = {name: int(value, 16) for name, value in re.findall(
            r'constant\s+(MISES_(?:MAIN|CHARACTER|ANIM_\w+))\((?:0x)?([0-9A-Fa-f]+)\)',
            (self.capture / 'File.asm').read_text())}
        C.need(set(self.files) == set(C.resources()) and len(set(self.files.values())) == 19,
               'Exactly all19 actual File definitions required; no nine-File projection')
        expected_main, expected_model, expected_req, self.processing = PROCESS.expected(self.package,
            prerequisite_path=self.capture / 'production-prerequisites.json')
        self.resource_rows = []
        for name, relative in C.resources().items():
            file = self.files[name]
            data = bytes(self.table[file].extract('data'))
            C.need(data == (self.processed / relative).read_bytes(), 'Actual File differs from processed capture: ' + name)
            if relative == 'main.bin':
                self.main_processing = PROCESS.equal_except_external(data, expected_main,
                    self.profile['donor']['main']['resource_head'], 'Actual Mises Main/HUD/mutes')
            elif relative == 'character.bin':
                self.model_processing = PROCESS.equal_except_external(data, expected_model,
                    self.profile['donor']['character']['resource_head'], 'Actual Mises original model/HUD/stock')
            else:
                C.need(data == (self.package / relative).read_bytes() and (self.table[file].tbl, self.table[file].res) == (0, None),
                       'Actual native animation File/format differs: ' + name)
            self.resource_rows.append(dict(name=name, actual_File=file, bytes=len(data), sha256=C.digest(data)))
        self.main = bytes(self.table[self.files['MISES_MAIN']].extract('data'))
        self.model = bytes(self.table[self.files['MISES_CHARACTER']].extract('data'))
        C.need(self.rom.word(self.struct) == self.files['MISES_MAIN'] and
               self.rom.word(self.struct + 0xC) == self.files['MISES_CHARACTER'], 'Actual FTData Main/model File identity differs')
        self.attrs = self.rom.word(self.struct + 0x60)
        C.need(self.attrs == self.profile['engine']['attribute_offset'], 'Actual owned attribute offset differs')
        self.book = self.record['actual_book']
        C.need(struct.unpack_from('>f', self.main, self.attrs)[0] == self.book['actual_default_size'],
               'Actual own default Size must remain exact')
        self._dependencies('main', expected_req)
        self._dependencies('character', (self.package / 'character_reqlist.txt').read_text().splitlines())
        self.boot = boot_audit(self.rom_path, self.symbol_path)
        self.resident_limit = int(self.boot['boot_dma']['custom_heap'], 16)
        self.parameter_array = self.rom.word(self.struct + 0x64)
        # This historical capture has25 inputs, not a complete27 snapshot.
        # Its immutable ROM may support original shared rows/native fall only.
        old = C.HISTORICAL_CAPTURE
        C.need(C.sha(old / 'ssb64asm_extra.z64') == C.HISTORICAL_ROM and
               C.sha(old / 'logfile.log') == C.HISTORICAL_SYMBOLS,
               'Actual original native Mises capture required for unchanged shared rows')
        old_raw = C.inventory(old / 'inputs')
        C.need(len(old_raw) == 25 and all(self.record['original27_RAW'].get(n) == h for n, h in old_raw.items()),
               'Historical25 must remain the exact named subset; complete27 backup is separately required')
        self.old_rom = NormalRom(old / 'ssb64asm_extra.z64')
        self.old_labels = symbols(old / 'logfile.log')
        self.old_struct = self.old_labels['Character.MISES_character_struct']
        self.old_table = SSBtbl.fromROM(N64(self.old_rom.data))
        self.normal_rows = {action: self.binding(action, slot) for action, slot in ROUTES.items()}
        self.old_rows = {action: self.binding(action, slot) for slot, action in OLD_ACTIONS.items()}
        self.rows = {**self.old_rows, **self.normal_rows}
        C.need(len(self.rows) == 19 and len({r['slot'] for r in self.rows.values()}) == 17,
               'All19 actual parameter states/all17 source clips required')
        for action, row in self.normal_rows.items():
            C.need(self.rom.block(row['row_address'], 20) == self.old_rom.block(row['row_address'], 20),
                   'Original shared action/callback/staling row changed; only own parameters are authorized')
            C.need(row['flags'] == 1, 'Existing ordinary flags1 policy changed')
            wanted = event_bytes(row['slot'], self.book) if row['slot'] in ATTACKS else bytes(4)
            if action != 0xA:
                label = 'MisesAttacksData.' + row['slot'].lower() if row['slot'] in ATTACKS else 'MisesNormals.quiet'
                C.need(row['event'] == self.labels[label] and 0x80400000 <= row['event'] < self.resident_limit and
                       self.rom.block(row['event'], len(wanted)) == wanted, 'Actual compiled resident normal events differ')
        for slot, action in OLD_ACTIONS.items():
            row = self.old_rows[action]
            C.need(row['flags'] == 1, 'Original7 native flags changed')
            if slot != 'IDLE':
                label = 'NSP_moveset' if slot.startswith('NSP_') else 'USP_moveset' if slot.startswith('USP_') else 'empty_moveset'
                C.need(row['event'] == self.labels['MisesMovesData.' + label], 'Retained B/UpB events changed')
        for family in ('nsp', 'usp'):
            for side in ('ground', 'air'):
                C.need(self.rom.word(self.labels['Character.' + side + '_' + family + '.table'] + 4 * self.own_id) ==
                       self.labels['MisesSpecial.initial_' + family + '_' + side + '_'], 'Retained original B/UpB input route changed')
        self.disabled_cells = {}
        for table, expected in [('jab_3', 0x8014F0B4), ('rapid_jab', 0x8014F65C)]:
            address = self.labels['Character.' + table + '.table'] + self.own_id * 4
            C.need(self.rom.word(address) == expected, 'Actual own disabled generic jab predicate differs')
            self.disabled_cells[address] = expected
        hook = self.labels['Character.on_action_changed.table'] + self.own_id * 4
        C.need(self.rom.word(hook) == 0, 'No new own-hook policy is authorized for this normal layer')
        self.native_end_bindings = {action: self.native_fall(action) for action in (0x1A, 0x1B)}

    def _dependencies(self, kind, lines):
        tokens = [line.split()[0] for line in lines if line.strip() and not line.startswith('END OF')]
        expected = [self.files['MISES_CHARACTER'] if token == '${CHARACTER}' else int(token, 16) for token in tokens]
        entry = self.table[self.files['MISES_' + kind.upper()]]
        actual = [r[0] for r in struct.iter_unpack('>H', entry.idx)]
        C.need(actual == expected, 'Actual complete resource dependency order differs: ' + kind)

    def binding(self, action, slot):
        address = 0x80128DD8 + action * 20 if action < 0xDC else self.labels['Character.MISES_action_array'] + (action - 0xDC) * 20
        words = struct.unpack('>5I', self.rom.block(address, 20))
        index = words[0] >> 22
        file, event, flags = struct.unpack('>3I', self.rom.block(self.parameter_array + index * 12, 12))
        data = bytes(self.table[file].extract('data'))
        C.need(file == self.files['MISES_ANIM_' + slot] and data == (self.package / 'animations' / (slot + '.bin')).read_bytes(),
               'Actual native action binds a different File: ' + slot)
        return dict(action=action, slot=slot, row_address=address, index=index, file=file,
            event=event, events=event, flags=flags, callbacks=words[1:], binary=data)

    def native_fall(self, action):
        address = 0x80128DD8 + action * 20
        C.need(self.rom.block(address, 20) == self.old_rom.block(address, 20), 'Actual inherited native Fall callbacks changed')
        words = struct.unpack('>5I', self.rom.block(address, 20))
        index = words[0] >> 22
        current = struct.unpack('>3I', self.rom.block(self.parameter_array + index * 12, 12))
        previous = struct.unpack('>3I', self.old_rom.block(self.old_rom.word(self.old_struct + 0x64) + index * 12, 12))
        file, event, flags = current
        data = bytes(self.table[file].extract('data'))
        C.need(current == previous and flags == 0 and data == bytes(self.old_table[file].extract('data')) and
               (self.table[file].tbl, self.table[file].res) == (0, None),
               'Actual retained native Fall File/event/flags differ; no owned Idle fallback')
        return dict(action=action, slot='NATIVE_FALL' if action == 0x1A else 'NATIVE_FALL_AERIAL',
            row_address=address, index=index, file=file, event=event, events=event, flags=flags,
            callbacks=words[1:], binary=data, inherited_native_end=True)


def main():
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    C.need(not a.output.exists(), 'Fresh actual19 File audit output required')
    context = CapturedNormals(a.capture)
    result = dict(schema='mises-normal41-actual19-resource-binding-audit-v1', pass_all=True,
        actual_resources=context.resource_rows, actual_resource_count=19, actual_native_clips=17,
        actual_parameter_bindings=19, source_Actions=25, complete41_RAW=context.raw,
        actual_bindings=[{k: v for k, v in row.items() if k != 'binary'} for row in context.rows.values()],
        model_processing=context.model_processing, main_processing=context.main_processing,
        all_original7_resources_inside_full19=True, all_source_normal_events_resident_and_exact=True,
        rom_sha256=context.build['rom_sha256'], symbols_sha256=context.build['symbols_sha256'],
        fighter_id=hex(context.own_id), boot=context.boot, helper_sha256=C.sha(__file__),
        native_CPU_playback_executed=False, GPU_or_live_gameplay_verified=False)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_bytes(C.encode(result))
    print(C.encode(dict(pass_all=True, resources=19, clips=17, parameter_bindings=19)).decode())


if __name__ == '__main__':
    main()
