"""Add descriptor-derived animation maxima to the immutable V2 File ledger.

Compiled SEGMENT_SIZE_TABLE words are boot-initialized zeros. They are not an
animation reserve. This remains a read-only sizing prediction, not free RAM or
a native TagTeam lifecycle test.
"""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests import tagteam_match_dependency_ledger_v2 as V2


class MenuRom(V2.TagTeamRom):
    def offset(self, address):
        if 0x80390000 <= address < 0x80400000:
            return address - 0x80288A20
        return super().offset(address)


def animation_scan(record):
    paths, unused, labels, table, disk, unused_info = V2.capture(record)
    image = MenuRom(paths['rom'])
    source = paths['Character.asm'].read_text(encoding='utf-8')
    V2.need('menu_array - 0x80288A20' in source and
            'parent_menu_array_ptr - 0x80288A20' in source,
            'Captured Character menu-overlay ROM mapping differs')
    start = labels['Character.SEGMENT_SIZE_TABLE']
    end = labels['Character.SEGMENT_SIZE_TABLE_END']
    V2.need((end - start) % 12 == 0, 'Actual segment-table extent')
    count = (end - start) // 12
    V2.need(29 <= count <= 128, 'Actual fighter table extent')
    graph = V2.Graph(table, disk)
    sizes = {}
    def file_size(number):
        if number not in sizes:
            sizes[number] = graph.load(number, set())
        return sizes[number]
    rows = []
    for fighter in range(count):
        ft = image.word(0x80116E10 + fighter * 4)
        main, menu = image.word(ft + 0x64), image.word(ft + 0x68)
        main_count = image.word(ft + 0x6C)
        menu_count_ptr = image.word(ft + 0x70)
        menu_count = image.word(menu_count_ptr) if menu_count_ptr else 0
        V2.need(main_count <= 1024 and menu_count <= 64,
                'Descriptor count or actual menu-overlay mapping differs')
        maxima = []
        witnesses = []
        for family, array, length in (('main', main, main_count),
                                      ('menu', menu, menu_count)):
            maximum = 0
            witness = None
            V2.need(array or not length, 'Nonempty descriptor array is NULL')
            for index in range(length):
                number, unused_word, flags = struct.unpack(
                    '>3I', image.block(array + index * 12, 12))
                if number and not flags & 2:
                    size = file_size(number)
                    if size['request_bytes'] > maximum:
                        maximum = size['request_bytes']
                        witness = dict(family=family, index=index,
                                       File=number, flags=flags, **size)
            maxima.append(maximum)
            witnesses.append(witness)
        rows.append(dict(fighter=fighter, FTData=ft,
                         main_descriptor_count=main_count,
                         menu_descriptor_count=menu_count,
                         main_maximum=maxima[0],
                         menu_inclusive_maximum=max(maxima),
                         maximum_witnesses=witnesses,
                         initial_segment_words=[image.word(start + fighter * 12 + j)
                                                for j in (4, 8)]))
    return dict(rows=rows,
                main_maximum=max(r['main_maximum'] for r in rows),
                menu_inclusive_maximum=max(r['menu_inclusive_maximum'] for r in rows),
                File_size_scratch50_exceeded=[s for s in sizes.values()
                                             if s['native_size_scratch50_would_exceed']],
                mapping_source='Captured Character.asm menu_array_origin macros',
                menu_ROM_delta=0x80288A20,
                exact_native_global_80130D9C_after_boot=None,
                actual_full_match_free_RAM=None)


def main():
    V2.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing root heavy lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest', type=Path, required=True)
    p.add_argument('--manifest-sha256', required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args()
    V2.need(V2.sha(a.manifest) == a.manifest_sha256, 'Actual matching manifest SHA')
    V2.need(not a.output_dir.exists(), 'Preserve all previous results')
    a.output_dir.mkdir(parents=True)
    result = dict(schema='tagteam-banked96-match-File-animation-ledger-v3',
                  measurement_completed=False)
    try:
        record = json.loads(a.manifest.read_text(encoding='utf-8'))
        result = V2.measure(record)
        scan = animation_scan(record)
        result.update(schema='tagteam-banked96-match-File-animation-ledger-v3',
                      helper_sha256=V2.sha(__file__),
                      preserved_V2_helper_sha256=V2.sha(V2.__file__),
                      boot_initialized_segment_words_are_not_reserve=True,
                      descriptor_animation_scan=scan,
                      conservative_four_largest_animation_reserve=
                          4 * scan['menu_inclusive_maximum'],
                      largest_both_motion_flag_animation=None,
                      upper_bound_both_motion_descriptor_maximum=scan['menu_inclusive_maximum'],
                      exact_native_global_80130D9C_after_boot=None,
                      measurement_completed=True)
    except BaseException:
        result['measurement_completed'] = False
        result['exception'] = traceback.format_exc()
        raise
    finally:
        (a.output_dir / 'match-dependency-ledger.json').write_text(
            json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
