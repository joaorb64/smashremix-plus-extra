"""Reachable compiled source53 grab descriptors and typed25 File structure.

This does not execute hidden-part insertion, the native parser or victim capture.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests'), str(ROOT / 'scripts/ssb64_model')]
from blitz_mips import CompiledRom, symbols
from SSB import N64, SSBtbl
import figatree as FT
from scripts.bomberman.prepare import load_folder
from scripts.bomberman.grab_data import TAKES, BOUND_ACTIONS, FLAGS


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def audit(read, own, custom, files, expected, extract, fighter, a8_expected):
    params, menus, count = read(own + 0x64), read(own + 0x68), read(own + 0x6C)
    if not params or not menus or not 0 < count <= 512:
        raise ValueError('Unbounded actual compiled descriptor arrays')
    if len(files) != 53 or len(set(files.values())) != 53:
        raise ValueError('Actual53 distinct own File identities required')
    excluded = {'GRAB', 'THROW_F', 'THROW_B', 'GRAB_WAIT_REFERENCE_V1'}
    wanted = {fid for slot, fid in files.items() if slot not in excluded}
    if len(wanted) != 49:
        raise ValueError('Expected49 active own identities')
    references, bindings, sentinels = {}, {}, []
    def motion(index):
        at = params + index * 12
        return dict(file_id=read(at), script=read(at + 4), flags=read(at + 8), parameter_index=index)
    for action in range(0xE6):
        address = 0x80128DD8 + action * 20 if action < 0xDC else custom + (action - 0xDC) * 20
        words = tuple(read(address + 4 * k) for k in range(5))
        raw_index = (words[0] >> 22) & 0x3FF
        index = raw_index - 0x400 if raw_index & 0x200 else raw_index
        if action == 0xA8 and (words != tuple(a8_expected) or raw_index not in (0x3FE, 0x3FF)):
            raise ValueError('Actual predecessor descriptorless A8 words changed')
        if raw_index in (0x3FE, 0x3FF):
            sentinels.append(action)
            continue
        if index < 0 or index >= count:
            raise ValueError('Invalid signed10 native parameter index')
        row = motion(index)
        references.setdefault(row['file_id'], []).append(dict(scope='battle', action=action, **row))
        for slot, target_action in BOUND_ACTIONS.items():
            if action != target_action:
                continue
            raw = extract(row['file_id'])
            if row['file_id'] != files[slot] or row['flags'] != FLAGS or sha(raw) != expected[slot]:
                raise ValueError('Wrong matching compiled grab File or flags: ' + slot)
            array, _ = FT.pointer_array(raw, FT.first_pointer_head(raw))
            if len(array) != 25 or FT.joint_order(fighter, row['flags']) != list(range(4, 29)):
                raise ValueError('Actual capture25 traversal differs')
            bindings[slot] = dict(action=action, entries=len(array), **row)
    if set(bindings) != set(BOUND_ACTIONS):
        raise ValueError('Missing one of four new grab descriptors')
    for menu in range(15):
        at = menus + menu * 12
        fid = read(at)
        references.setdefault(fid, []).append(dict(scope='menu', menu=menu, file_id=fid,
                                                   script=read(at + 4), flags=read(at + 8)))
    actual = set(references) & set(files.values())
    by_id = {fid: slot for slot, fid in files.items()}
    missing, unexpected = wanted - actual, actual - wanted
    return dict(passed=not missing and not unexpected, new_four=bindings,
                actual_active_own_identities=len(actual), expected_active_own_identities=49,
                missing_slots=sorted(by_id[fid] for fid in missing),
                unexpected_slots=sorted(by_id[fid] for fid in unexpected),
                references_by_slot={by_id[fid]: references[fid] for fid in actual},
                A8_words=list(a8_expected), sentinel_actions=sentinels,
                unused_parameter_rows_scanned=False, native_parser_or_hidden28_or_Wait_or_gameplay_executed=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--predecessor-rom', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    build = json.loads((a.capture / 'build.json').read_bytes())
    rom = CompiledRom(a.capture / 'ssb64asm_extra.z64')
    syms = symbols(a.capture / 'symbols.log')
    if sha(rom.data) != build['rom_sha256'] or sha((a.capture / 'symbols.log').read_bytes()) != build['symbols_sha256']:
        raise ValueError('Matching immutable compiled capture required')
    own = syms['Character.BOMBERMAN_character_struct']
    table = SSBtbl.fromROM(N64(rom.data))
    source = a.capture / 'inputs'
    owned = json.loads((source / 'animation_sources.json').read_bytes())['owned']
    constants = {name: int(value, 16) for name, value in re.findall(r'constant\s+(BOMBERMAN_\w+)\(0x([0-9A-Fa-f]+)\)', (a.capture / 'File.asm').read_text())}
    files = {slot: constants['BOMBERMAN_ANIM_' + slot] for slot in owned}
    expected = {slot: meta['sha256'] for slot, meta in owned.items()}
    fighter = load_folder(source)
    compiled_main = table[rom.word(own)].extract('data')
    attr = rom.word(own + 0x60)
    if int.from_bytes(compiled_main[attr + 0x334:attr + 0x338], 'big') != 28:
        raise ValueError('Actual compiled heavy attachment must be game28')
    old = CompiledRom(a.predecessor_rom)
    expected_a8 = struct.unpack('>5I', old.block(0x80128DD8 + 0xA8 * 20, 20))
    result = audit(rom.word, own, syms['Character.BOMBERMAN_action_array'], files, expected,
                   lambda fid: table[fid].extract('data'), fighter, expected_a8)
    # Corrupt copied metadata only, keeping ROM/resource inputs immutable.
    controls = []
    for name, action, replacement in [('ordinary_flags', 0xA6, 1), ('anim32_flags', 0xA7, 8)]:
        word0 = rom.word(0x80128DD8 + action * 20)
        field = rom.word(own + 0x64) + (word0 >> 22) * 12 + 8
        def read(address, field=field, replacement=replacement):
            return replacement if address == field else rom.word(address)
        try:
            audit(read, own, syms['Character.BOMBERMAN_action_array'], files, expected,
                  lambda fid: table[fid].extract('data'), fighter, expected_a8)
        except ValueError:
            controls.append(dict(name=name, rejected=True))
        else:
            raise ValueError('Corrupt motion flags accepted')
    result.update(schema='bomberman-compiled-source53-grab-bindings-v1', rom_sha256=build['rom_sha256'],
                  predecessor_rom_sha256=sha(a.predecessor_rom.read_bytes()), corruption_controls=controls)
    a.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k not in ('references_by_slot', 'sentinel_actions')}))
    raise SystemExit(0 if result['passed'] else 1)


if __name__ == '__main__':
    main()
