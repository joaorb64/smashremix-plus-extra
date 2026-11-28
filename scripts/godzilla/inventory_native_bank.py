"""Read the actual Giga Bowser action/menu bank before whole-bank retargeting.

Uses an immutable previously captured scoped ROM containing the native roster.
No source fitting, animation replacement, ROM patching or player simulation.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from SSB import N64, SSBtbl
import model_files as MF
import figatree as FT

ROM = '6874c45f14439c993f31564793461757fd21fa438ac8bbd758f4e33956026bf3'
SYMBOLS = '4659dbd0b027ecef226e4cb91a26a039a398920b5924ab20aedc8360ae5dd228'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--donor-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    capture, donor, output = args.capture.resolve(), args.donor_dir.resolve(), args.output_dir.resolve()
    if output.exists():
        raise FileExistsError('Preserve every original native-bank inventory')
    build = json.loads((capture / 'build.json').read_text())
    rom_path, symbols_path = Path(build['captured_rom']), Path(build['symbols'])
    if sha(rom_path) != ROM or sha(symbols_path) != SYMBOLS:
        raise ValueError('Exact immutable native-roster engine capture required')
    labels = {parts[1]: int(parts[0], 16) for line in symbols_path.read_text().splitlines()
              if len(parts := line.split()) == 2}
    raw = rom_path.read_bytes()

    def word(address):
        if 0x80400000 <= address < 0x80800000:
            offset = 0x2C00000 + address - 0x80400000
        elif 0x80084800 <= address < 0x80400000:
            offset = address - 0x80084800
        else:
            raise ValueError('Native bank pointer outside captured table segments: ' + hex(address))
        return struct.unpack_from('>I', raw, offset)[0]

    descriptor = json.loads((donor / 'manifest.json').read_text())
    files = descriptor['fighter_files']
    native = MF.load(donor / files['main'], donor / files['char'],
                     main_int_head=files['main_int_head'], main_ext_head=files['main_ext_head'],
                     char_int_head=files['char_int_head'])
    table = SSBtbl.fromROM(N64(raw))
    if bytes(table[0xA80].extract('data')) != native.main or bytes(table[0xA81].extract('data')) != native.char:
        raise ValueError('The actual captured Giga donor must equal the matched extracted pair')
    own = labels['Character.GBOWSER_character_struct']
    if word(0x80084800 + 0x92610 + 0x35 * 4) != own:
        raise ValueError('Actual native Giga Bowser slot35 must own the selected struct')
    params, special, menu = (labels['Character.GBOWSER_' + name]
                             for name in ('param_array', 'action_array', 'menu_array'))
    count, menu_count = word(own + 0x6C), word(word(own + 0x70))
    if not 1 <= count <= 512 or menu_count != 15 or word(own + 0x64) != params or word(own + 0x68) != menu:
        raise ValueError('Actual complete native parameter/menu ABI required')
    parameters = [[word(params + i * 12 + o) for o in (0, 4, 8)] for i in range(count)]
    action_rows = []
    for action in range(0xDC + 0x118 // 20):
        address = 0x80128DD8 + action * 20 if action < 0xDC else special + (action - 0xDC) * 20
        record = [word(address + o) for o in range(0, 20, 4)]
        index = record[0] >> 22
        action_rows.append(dict(action=action, actual_record_address=address, actual_record=record,
                                parameter_index=index if index < count else None,
                                actual_parameters=parameters[index] if index < count else None))
    menus = [dict(slot=i, actual_record_address=menu + i * 12,
                  actual_parameters=[word(menu + i * 12 + o) for o in (0, 4, 8)])
             for i in range(menu_count)]
    wanted = sorted({tuple(row['actual_parameters']) for row in (*action_rows, *menus)
                     if row['actual_parameters'] is not None})
    output.mkdir(parents=True)
    (output / 'original-resources').mkdir()
    resources, notes = {}, []
    for file_id, command, flags in wanted:
        if not 0 <= file_id < len(table):
            notes.append(dict(file_id=file_id, flags=flags, reason='No ordinary animation File in actual descriptor'))
            continue
        entry = table[file_id]
        data = bytes(entry.extract('data'))
        path = output / 'original-resources' / (format(file_id, '04X') + '.bin')
        if not path.exists():
            path.write_bytes(data)
        if path.read_bytes() != data:
            raise ValueError('Conflicting actual bytes for one native resource')
        row = dict(file_id=file_id, flags=flags, command_offset=command,
                   binary_sha256=hashlib.sha256(data).hexdigest(), bytes=len(data),
                   internal_head=entry.tbl, external_head=entry.res,
                   dependencies_hex=bytes(entry.idx).hex(), binary=str(path))
        try:
            decoded = FT.load(native, data, entry.tbl, flags)
            row.update(parser_frames=decoded['frames'], parser_duration=decoded['frames'] - 1,
                       parser_loop=decoded['loop'], parser_note=decoded['note'],
                       actual_pointer_entries=decoded['entries'],
                       actual_joint_order=FT.joint_order(native, flags))
            if decoded['note']:
                notes.append(dict(file_id=file_id, flags=flags, reason=decoded['note']))
        except (ValueError, KeyError, IndexError, struct.error) as error:
            row['parser_error'] = str(error)
            notes.append(dict(file_id=file_id, flags=flags, reason=str(error)))
        resources[format(file_id, '04X') + '-' + format(flags, '08X')] = row
    result = dict(native_roster_ROM_sha256=ROM, symbols_sha256=SYMBOLS,
                  actual_GBowser_slot=0x35, actual_struct=own, actual_parameter_count=count,
                  actual_parameter_rows=parameters, actual_menu_count=menu_count,
                  native_action_rows=action_rows, native_menu_rows=menus,
                  original_resources=resources, unresolved_format_records=notes,
                  native_body_joint_count=len(native.details['hi']['joints']),
                  whole_bank_retarget_pending=True, native_player_simulation=False,
                  source_or_production_changed=False, gameplay_acceptance=False)
    (output / 'native-bank.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(actual_parameters=count, actions=len(action_rows), menus=menu_count,
                          unique_File_flags=len(resources), unresolved_formats=len(notes),
                          source_or_production_changed=False)))


if __name__ == '__main__':
    main()
