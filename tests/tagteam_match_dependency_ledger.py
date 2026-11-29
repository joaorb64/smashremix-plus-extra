"""Read an actual compiled match dependency graph; never resize a heap.

Root-only bounded metadata job. The isolated-slot ledger follows the native
16-byte recursive File-size sum, exact own queue preload closure, ordered
variant loads and shared Main-pointer cells. It is not execution of File DMA,
four-fighter load order, particle allocation, native heap or gameplay.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from SSB import N64, SSBtbl
from test_tagteam_match_pool_runtime import TagTeamRom
from blitz_mips import symbols

CAPACITY = 0x4C000
NONE = 0x1C


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def need(value, message):
    if not value:
        raise ValueError(message)


def closure(table, first, seen):
    """Same byte rule as native lbRelocGetExternBytesNum / existing heap audit."""
    rows = []

    def visit(resource):
        if resource in seen:
            return 0
        need(0 <= resource < len(table), 'Actual dependency ID outside captured File table')
        seen.add(resource)
        entry = table[resource]
        raw = entry.data
        length = struct.unpack_from('>I', raw, 4)[0] if raw[:4] == b'vpk0' else len(raw)
        need(len(entry.idx) % 2 == 0, 'Odd actual external request list')
        size = (length + 15) & ~15
        rows.append(dict(file_id=resource, decompressed_bytes=length, aligned_bytes=size,
                         actual_stored_payload_sha256=hashlib.sha256(raw).hexdigest(),
                         ordered_requests=[v[0] for v in struct.iter_unpack('>H', entry.idx)]))
        return size + sum(visit(v[0]) for v in struct.iter_unpack('>H', entry.idx))

    return visit(first), rows


def measure(a):
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Root existing resource lease required')
    need(not a.output_dir.exists(), 'Fresh outside-package ledger required')
    rom, labels = TagTeamRom(a.rom), symbols(a.symbols)
    table = SSBtbl.fromROM(N64(rom.data))
    count = (labels['Character.SEGMENT_SIZE_TABLE_END'] - labels['Character.SEGMENT_SIZE_TABLE']) // 12
    need(12 <= count <= 256, 'Actual compiled fighter table extent required')
    # All four aliases are actual byte entries; do not infer an equivalence class.
    variant_table = labels['Character.variants_with_same_model.table']
    preload_map, extra_end = labels['TagTeam.preload_map'], labels['custom_heap']
    entries = []
    for fighter in range(count):
        if fighter in (0x1B, NONE):
            continue
        data = rom.word(0x80116E10 + fighter * 4)
        main = rom.word(data)
        need(0 <= main < len(table), 'Actual Main File missing')
        family = [fighter]
        for value in rom.block(variant_table + fighter * 4, 4):
            if value == NONE:
                break
            need(value < count, 'Actual variant outside fighter table')
            family.append(value)
        preload_ids = []
        pointer = rom.word(preload_map + fighter * 4)
        if pointer:
            need(0x80400000 <= pointer < extra_end, 'Preload list outside compiled extra-data extent')
            for i in range(256):
                need(pointer + 2 <= extra_end, 'Unterminated captured preload list')
                file_id = int.from_bytes(rom.block(pointer, 2), 'big')
                pointer += 2
                if file_id == 0:
                    break
                need(file_id < len(table), 'Actual queue preload File missing')
                preload_ids.append(file_id)
            else:
                raise ValueError('Captured preload list exceeds bounded256 entries')
        outside, preloads = set(), []
        for file_id in preload_ids:
            size, rows = closure(table, file_id, outside)
            preloads.append(dict(file_id=file_id, new_outside_bytes=size, files=rows))
        scenarios = []
        for name, initially_seen in [('cold_no_outside_files', set()), ('exact_own_queue_preloads_outside', outside)]:
            seen, cells, loads, total = set(initially_seen), set(), [], 0
            for member in family:
                ftdata = rom.word(0x80116E10 + member * 4)
                file_id, cell = rom.word(ftdata), rom.word(ftdata + 0x28)
                if cell in cells:
                    loads.append(dict(fighter=member, main_file=file_id, main_pointer_cell=cell,
                                      skipped_shared_already_nonNULL_Main_cell=True, bytes=0, files=[]))
                    continue
                size, rows = closure(table, file_id, seen)
                cells.add(cell)
                loads.append(dict(fighter=member, main_file=file_id, main_pointer_cell=cell,
                                  skipped_shared_already_nonNULL_Main_cell=False, bytes=size, files=rows))
                total += size
            scenarios.append(dict(name=name, ordered_main_loads=loads, slot_bytes=total,
                                  capacity=CAPACITY, fits_fixed_slot=total <= CAPACITY,
                                  file_ids_owned_after_load=sorted(seen - set(initially_seen))))
        entries.append(dict(fighter=fighter, ordered_family=family, actual_preload_ids=preload_ids,
                            preload_program=preloads, scenarios=scenarios))
    a.output_dir.mkdir(parents=True, exist_ok=False)
    result = dict(schema='tagteam-captured-isolated-match-dependency-ledger-v1', measurement_completed=True,
        rom_sha256=sha(a.rom), symbols_sha256=sha(a.symbols), helper_sha256=sha(__file__),
        actual_compiled_fighter_count=count, fixed_match_heap_count=4, fixed_per_slot_capacity=CAPACITY,
        unchanged_pool_reservation=4 * CAPACITY, entries=entries,
        exact_own_queue_preload_over_capacity=[r['fighter'] for r in entries if not r['scenarios'][1]['fits_fixed_slot']],
        source_assumptions=['Fresh match FTData Main cells initially cleared by ftManagerAllocFighter',
          'Only this fighter occupies all selected queue entries; its exact preload closure is outside match heaps',
          'Prior other-match-heap Files are forced not-found by TagTeam.load_all_files_',
          'Ordered family is exactly base plus its four non-recursive table entries up to NONE',
          'Sixteen-byte recursive File-size/de-duplication rule preserves current stored dependency order'],
        not_measured=['Real native loader/DMA and shared four-fighter queue combinations',
          'Particle-bank/preload/custom AV allocation and File-status capacity',
          'Four largest animation heaps, FTStruct/parts, items, projectiles, UI and actual full heap high-water',
          'Live Tag Team replacement/HUD/stock behavior'],
        source_or_package_written=False, heap_size_changed=False, native_allocation_or_gameplay_positive=None)
    (a.output_dir / 'match-dependency-ledger.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom', type=Path, required=True)
    p.add_argument('--symbols', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    measure(p.parse_args())
