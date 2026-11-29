"""Measure real cold ftManagerSetupFilesAllKind against Main's File closure.

This deliberately does not initialize CSS or TagTeam, construct an actor, or
claim a match capacity/lifetime result. File lookup, recursive relocation,
FTData publication and malloc execute native code. The existing fixture's ROM
I/O, VPK decoding and particle registration remain explicit service boundaries.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests import tagteam_match_dependency_ledger_v2 as V2
from tests.css_native_files import NativePreviewFiles


def measure(record):
    paths, rom, labels, table, disk, table_info = V2.capture(record)
    graph = V2.Graph(table, disk)
    rows = []
    for fighter in (2, 78, 86):
        fixture = NativePreviewFiles(rom, labels, screen=0x34)
        q = fixture.cpu
        ft = q.read(0x80116E10 + fighter * 4)
        main_id = q.read(ft)
        predicted = graph.load(main_id, set())
        before = q.read(0x800465F4)
        q.run(0x800D786C, a0=fighter, limit=2000000)
        after = q.read(0x800465F4)
        roots = []
        for index, role in enumerate(V2.ROLES):
            number = q.read(ft + index * 4)
            field = ft + 0x28 + index * 4
            cell = q.read(field)
            # Shield pose is a direct pointer; the other fields name cells.
            value = cell if index == 4 else q.read(cell) if cell else 0
            roots.append(dict(role=role, File=number, pointer_field=field,
                              published_cell=cell, published_address=value,
                              inside_8MiB=0x80000000 <= value < 0x80800000
                              if value else None))
        V2.need(0x80000000 <= before <= after <= 0x80800000,
                'Real native allocation escaped8MiB')
        rows.append(dict(fighter=fighter, FTData=ft,
                         predicted_Main_closure=predicted,
                         native_heap_before=before, native_heap_after=after,
                         actual_native_heap_increment=after - before,
                         native_increment_equals_Main_closure=
                             after - before == predicted['request_bytes'],
                         roots=roots, native_cached_File_count=q.read(0x800D62F8),
                         actual_DMA_reads=len(fixture.dma_reads),
                         actual_VPK_decodes=len(fixture.decompressions)))
    return dict(schema='native-cold-ftdata-publication-witness-v1',
                measurement_completed=True, input_RAW_sha256=record['RAW_sha256'],
                helper_sha256=V2.sha(__file__), File_table=table_info, rows=rows,
                CSS_initialize_or_load_executed=False,
                TagTeam_initialization_or_match_actor_executed=False,
                shared_cache_or_allocation_function_trapped=False,
                full_match_capacity_lifetime_or_gameplay_accepted=False)


def main():
    V2.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing root lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest', type=Path, required=True)
    p.add_argument('--manifest-sha256', required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args()
    V2.need(V2.sha(a.manifest) == a.manifest_sha256, 'Exact capture manifest SHA')
    V2.need(not a.output_dir.exists(), 'Preserve all prior witnesses')
    a.output_dir.mkdir(parents=True)
    result = dict(schema='native-cold-ftdata-publication-witness-v1',
                  measurement_completed=False)
    try:
        result = measure(json.loads(a.manifest.read_text(encoding='utf-8')))
    except BaseException:
        result['exception'] = traceback.format_exc()
        raise
    finally:
        (a.output_dir / 'native-cold-files-witness.json').write_text(
            json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
