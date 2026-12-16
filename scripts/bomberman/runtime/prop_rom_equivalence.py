"""Prove that rebuilding with one changed native item retains game code and every other resource."""
from collections import Counter
import hashlib
import re
import struct

from SSB import NALE, NALEnum, N64, fetch, process
from tests.blitz_mips import symbols
from tests.css_native_files import compiled_file_table, compiled_fighter_count
from tests.test_css_preview_runtime import CssRom


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def word(data, at):
    return struct.unpack_from('>I', data, at)[0]


def layout(rom):
    image = N64(rom.data)
    count = image.getASMvalue(*NALEnum[0])
    banks = {name: fetch(image, pointers[0]) for name, pointers in NALE}
    table = banks['filetable.bin']
    data = table + (count+1)*12
    require(count == 8351 and banks['spr_bank-1'] == data + word(rom.data, table+12*count),
            'Unexpected native File count, sentinel, or data end')
    return table, data, banks


def prefix(a, b, old_banks, banks, table):
    # Reproduce only registered ROM address immediates or pointers. process()
    # preserves the opcodes, registers and non-address bits of the original.
    expected = N64(bytearray(a[:table]))
    current = N64(b[:table])
    expected.rom[0x10:0x18] = b[0x10:0x18]  # independently verified by the CIC boot gate
    references = 0
    for name, pointers in NALE:
        for at in pointers:
            old, new = fetch(expected, at), fetch(current, at)
            if old == new:
                continue
            require((old, new) == (old_banks[name], banks[name]), f'Unexpected native pointer to {name}')
            process(expected, at, new-old)
            references += 1
    require(expected.rom == b[:table], 'Unaccounted engine or header bytes before native File table')
    return references


def sound_banks(a, b, old_banks, banks):
    counts = Counter()
    names = list(old_banks)
    for name, following in zip(names[1:], names[2:]):
        start, stop, new = old_banks[name], old_banks[following], banks[name]
        section, other = bytearray(a[start:stop]), b[new:banks[following]]
        require(len(section) == len(other), 'Native bank length changed: ' + name)
        if name == 'S1_music.sbk':
            magic, count = struct.unpack_from('>2sH', section)
            require(magic == b'S1' and 4+count*8 <= len(section), 'Bad native sequence table')
            for i in range(count):
                at = 4+8*i
                before, after = word(section, at), word(other, at)
                if before == after:
                    continue
                require(start+before == new+after and start+before < len(a),
                        'MIDI sequence target changed')
                struct.pack_into('>I', section, at, after)
                counts['MIDI_sequence_offsets'] += 1
        require(section == other, 'Unexpected change to a relocated native asset bank: ' + name)
        counts['compared_banks'] += 1
    return counts


def tail(old, new, old_banks, banks, labels):
    a, b = old.data, new.data
    end, next_end = old_banks['EOF'], banks['EOF']
    start = (max(end, next_end)+15) & ~15
    pattern = bytes.fromhex('B655239530EC2B8D')
    for image, eof in ((a,end),(b,next_end)):
        aligned = (eof+15) & ~15
        require(image[eof:aligned] == bytes(pattern[i % 8] for i in range(eof, aligned))
                and set(image[aligned:start]) <= {255}, 'Unexpected bytes in post-bank alignment padding')
    require(len(a) == len(b), 'Full ROM extent changed')
    expected = bytearray(a[start:])
    changes = Counter()

    def record(at, value, kind):
        require(start <= at <= len(a)-4, 'Resolved relocation outside expanded cartridge region')
        struct.pack_into('>I', expected, at-start, value)
        changes[kind] += 1

    def sample(virtual, bank, kind):
        at = old.offset(virtual)
        before, after = word(a, at), word(b, at)
        if before == after:
            return
        target, size = old_banks[bank]+before, word(a, at+4)
        require(target == banks[bank]+after and size == word(b, at+4) and 0 < size <= len(a)-target,
                'A relocated sound-bank sample changed destination or length')
        record(at, after, kind)

    for label, address in labels.items():
        if re.fullmatch(r'MIDI\.instrument_block_\d+_\d+', label):
            sample(address+0x10, 'B1_sounds1.tbl', 'instrument_sample_offsets')
        if re.fullmatch(r'Character\.\w+_character_struct', label):
            for offset in (0x50, 0x54, 0x58, 0x5C):
                at = old.offset(address+offset)
                before, after = word(a, at), word(b, at)
                if before != after:
                    require(any(before == old_banks[k] and after == banks[k] for k in old_banks
                                if k.startswith(('spr_bank-', 'img_bank-'))),
                            'Fighter resource reference changed target')
                    record(at, after, 'fighter_effect_bank_pointers')
    begin, end = labels['FGM.predictors_extended'], labels['FGM.sfx_fgm_table_extended']
    for addr in range(begin+0x90, end-4, 0xA8):
        sample(addr, 'B1_sounds2.tbl', 'sound_sample_offsets')
    require(expected == b[start:], 'Unaccounted expanded code or asset bytes after native banks')
    return changes


def compare(old_rom, new_rom, labels_path, package, expected_old_bomb, expected_bomb):
    old, new = CssRom(old_rom), CssRom(new_rom)
    old_symbols = old_rom.parent/'symbols.log'
    require(old_symbols.read_bytes() == labels_path.read_bytes(), 'Bass symbol addresses changed')
    labels = symbols(labels_path)
    require(compiled_fighter_count(labels) == 126, 'Unexpected compiled fighter count')
    old_table, old_data, old_banks = layout(old)
    table, data, banks = layout(new)
    require((table,data) == (old_table,old_data) and new.source == old.source, 'Native tables or DMA base moved')
    fighter = labels['Character.BOMBERMAN_character_struct']
    item = new.word(fighter+0x14)
    require(old.word(fighter+0x14) == item, 'Fighter points to a different item File')
    file_count, changed, stored = 8351, [], None
    old_files, files = compiled_file_table(old), compiled_file_table(new)
    require(len(files) == len(old_files) == file_count, 'Short native table readback')
    delta = banks['spr_bank-1']-old_banks['spr_bank-1']
    require(all(banks[k]-old_banks[k] == delta for k in list(banks)[1:]), 'Unrelated native bank relocation')
    for i in range(file_count+1):
        at = table+i*12
        oa, ot, oc, ore, olen = struct.unpack_from('>I4H', old.data, at)
        na, nt, nc, nre, nlen = struct.unpack_from('>I4H', new.data, at)
        require((ot,ore,olen,oa>>31) == (nt,nre,nlen,na>>31)
                and (na&0x7FFFFFFF)-(oa&0x7FFFFFFF) == (delta if i>item else 0),
                f'Unexpected native File table relocation at {i:#x}')
        if i == item:
            prior, current = old_files[i], files[i]
            require(oa>>31 == 1 and not prior.idx and not current.idx and (nc-oc)*4 == delta,
                    'Item must remain one dependency-free VPK0 File')
            raw, packed = bytes(current.extract('data')), bytes(current.data)
            require(sha(bytes(prior.extract('data'))) == expected_old_bomb and sha(raw) == expected_bomb
                    and raw == (package/'bomb.bin').read_bytes(), 'Compiled item differs from the matched geometry')
            old_begin, new_begin = old_data+(oa&0x7FFFFFFF), data+(na&0x7FFFFFFF)
            old_end, new_end = old_begin+4*oc, new_begin+4*nc
            require(old.data[old_data:old_begin] == new.data[data:new_begin] and
                    old.data[old_end:old_banks['spr_bank-1']] == new.data[new_end:banks['spr_bank-1']],
                    'Unrelated packed native File data changed')
            stored = dict(File=i, raw_bytes=len(raw), raw_sha256=sha(raw), compressed_sha256=sha(packed),
                          previous_stored_bytes=4*oc, stored_bytes=4*nc, ROM_offset=new_begin)
        else:
            require(oc == nc, f'Unrelated packed resource changed length at File {i:#x}')
        if i<file_count and old_files[i].data != files[i].data:
            changed.append(i)
    require(changed == [item], 'Expected precisely one different native File')
    reloc = sound_banks(old.data, new.data, old_banks, banks)
    reloc.update(tail(old, new, old_banks, banks, labels))
    reloc['native_bank_pointers'] = prefix(old.data, new.data, old_banks, banks, table)
    return dict(passed=True, schema='bomberman-whole-rom-prop-equivalence-v1',
                R13_ROM_SHA256=sha(old.data), R14_ROM_SHA256=sha(new.data),
                native_File_count=file_count, unchanged_native_Files=file_count-1, changed_native_Files=changed,
                fighter_id=hex(new.fighter_id(fighter)), changed_item=stored, relocation_bytes=delta,
                verified_relocations=dict(reloc), equal_symbol_map_SHA256=sha(labels_path.read_bytes()),
                all_other_ROM_bytes_accounted_for=True, identical_game_code_after_address_relocation=True)
