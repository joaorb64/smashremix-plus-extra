"""Validate Bomberman's owned dependency graph in a full-roster ROM."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'tests')]
from tests.blitz_mips import symbols
from tests.css_native_files import compiled_file_table
from scripts.bomberman.probe_native_suit_materials_v9 import LocalRom
from scripts.bomberman.runtime.verify_native_heap import relocation_size


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    capture = args.capture
    build = json.loads((capture/'build.json').read_bytes())
    rom = LocalRom(capture/'ssb64asm_extra.z64')
    if sha(capture/'ssb64asm_extra.z64') != build['rom_sha256']:
        raise ValueError('Full-roster ROM identity differs')
    table = compiled_file_table(rom)
    labels = symbols(capture/'symbols.log')
    struct_at = labels['Character.BOMBERMAN_character_struct']
    ids = [rom.word(struct_at+off) for off in (0, 0x14, 0x18, 0x1C)]
    entry = table[ids[0]]
    raw = bytes(entry.extract('data'))
    if len(raw) != 1912 or len((capture/'inputs/main.bin').read_bytes()) != 1904:
        raise ValueError('Owned full-roster Main extension size differs')
    dependencies = list(struct.unpack('>'+str(len(entry.idx)//2)+'H', entry.idx))
    if dependencies[-2:] != ids[1:3]:
        raise ValueError('Main does not depend on the actual bomb and sprite Files')
    requests = [line.strip() for line in (capture/'inputs/main_reqlist.txt').read_text().splitlines()
                if line.strip() and not line.startswith('END OF')]
    if requests[-2:] != ['${FILE_6}', '${FILE_7}']:
        raise ValueError('Owned request roots are not the final two dependencies')
    config = yaml.safe_load((capture/'inputs/config.yaml').read_bytes())
    if config.get('extend_main_reqlist') != 2:
        raise ValueError('Owned Main extension declaration differs')
    seen, active = set(), set()

    def visit(fid):
        if fid in active:
            raise ValueError('Cycle in full-roster dependency closure')
        if fid in seen:
            return
        active.add(fid)
        item = table[fid]
        for child, in struct.iter_unpack('>H', item.idx):
            visit(child)
        active.remove(fid)
        seen.add(fid)

    visit(ids[0])
    resources = []
    for name, fid in zip(('bomb', 'sprites'), ids[1:3]):
        payload = bytes(table[fid].extract('data'))
        if payload != (capture/'inputs'/f'{name}.bin').read_bytes():
            raise ValueError('Owned full-roster resource payload differs: '+name)
        resources.append(dict(name=name, file_id=hex(fid), bytes=len(payload),
            sha256=hashlib.sha256(payload).hexdigest()))
    report = dict(schema='bomberman-compiled-owned-aux-root-graph-v1', passed=True,
        rom_sha256=build['rom_sha256'], source_Main_bytes=1904, processed_Main_bytes=1912,
        main_file_id=hex(ids[0]), exact_two_owned_roots=True,
        forward_closure_ids=[hex(fid) for fid in sorted(seen)], forward_closure_files=len(seen),
        new_aligned_closure_bytes=relocation_size(table, ids[0]), owned_resources=resources,
        full29_numeric_File_renumbering_handled=True,
        native_publication_or_cache_or_GPU_or_gameplay_accepted=False)
    args.output.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
