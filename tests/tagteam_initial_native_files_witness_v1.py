"""Observe initial TagTeam heap/File loading; no actor or RAM-reserve claim."""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests import tagteam_match_dependency_ledger_v2 as V
from tests.css_native_files import NativePreviewFiles

CASES = ((2,), (78,), (86,), (2, 78), (78, 2), (2, 86), (86, 2))


def write(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False)+'\n', encoding='utf-8', newline='\n')


def main():
    V.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing root resource lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--manifest-sha256', required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    V.need(V.sha(args.manifest) == args.manifest_sha256 and not args.output_dir.exists(),
           'Exact immutable capture and fresh output required')
    record = json.loads(args.manifest.read_text(encoding='utf-8'))
    paths, rom, labels, table, disk, table_info = V.capture(record)
    args.output_dir.mkdir(parents=True)
    result = dict(schema='tagteam-initial-native-heap-File-witness-v1', completed=False,
                  cases=[], capture_RAW_sha256=record['RAW_sha256'], File_table=table_info,
                  heap_size=V.CAP, actual_match_actor_or_full_RAM_reserve_accepted=False,
                  source_ROM_or_package_written=False,
                  fixture_boundaries=['8MiB mapped CPU fixture; initial task heap is the existing File fixture',
                                      'Actual common-File fragment, not the whole fighter-pool allocator',
                                      'VS player descriptors and initial queue inputs are seeded',
                                      'No CSS setup, stage, actor constructor, display, GPU or emulator',
                                      'ROM DMA, VPK decoding and particle registration remain services'])
    output = args.output_dir/'initial-native-heap-files.json'
    try:
        for fighters in CASES:
            fixture = NativePreviewFiles(rom, labels, screen=0x34)
            q = fixture.cpu
            row = dict(fighters=list(fighters), ports=[], completed=False)
            result['cases'].append(row)
            write(output, result)
            try:
                # Execute the real common-file portion of ftManagerAllocFighter.
                # No actor/parts-pool allocation is inferred from this fragment.
                for address, word in V.COMMON_WORDS.items():
                    V.need(rom.word(address) == word, 'Actual common-File instructions differ')
                q.run(0x800D745C, stop_at=0x800D74C4, limit=2000000)
                row['common_native_cache_count'] = q.read(0x800D62F8)
                q.write(labels['VsRemixMenu.vs_mode_flag'], 2)
                queue = labels['TagTeam.character_queues']
                for index in range(24):
                    q.write(queue+4*index, V.NONE, 1)
                    q.write(queue+4*index+1, 0, 1)
                    q.write(queue+4*index+2, 0, 1)
                    q.write(queue+4*index+3, 0, 1)
                for port, fighter in enumerate(fighters):
                    q.write(queue+port*24, fighter, 1)
                    q.write(labels['StockMode.stockmode_table']+4*port, 0)
                # A pointer used only by the original reset-hook delay-slot load.
                original_caller_word = 0x803C6000
                q.write(original_caller_word, 0)
                for port, fighter in enumerate(fighters):
                    desc = 0x803B1000+port*0x100
                    q.write(desc+0x22, 0, 1)
                    q.r[16], q.r[3], q.r[18] = port, desc, original_caller_word
                    q.run(labels['TagTeam.use_character_queues_on_load_'], limit=2000000)
                    slot = labels['CharacterSelect.dynamic_css.heap_slot_0']+port*16
                    heap = q.read(slot)
                    state = dict(port=port, requested_fighter=fighter,
                                 actual_descriptor_fighter=q.read(desc+0x23, 1),
                                 heap=heap, floor=q.read(heap+4), ceiling=q.read(heap+8),
                                 current_before=q.read(heap+12),
                                 alt_heap=q.read(labels['CharacterSelect.dynamic_css.alt_heap_pointer']),
                                 native_load_completed=False)
                    row['ports'].append(state)
                    write(output, result)
                    V.need(state['actual_descriptor_fighter'] == fighter and
                           state['ceiling']-state['floor'] == V.CAP,
                           'Actual initial hook must select its declared fighter/fixed capacity')
                    q.run(0x800D786C, a0=fighter, limit=2000000)
                    state.update(native_load_completed=True, current_after=q.read(heap+12),
                                 heap_increment=q.read(heap+12)-state['current_before'],
                                 native_cache_count=q.read(0x800D62F8),
                                 stayed_inside_declared_heap=state['floor'] <= q.read(heap+12) <= state['ceiling'])
                    q.r[16], q.r[18] = port, original_caller_word
                    q.run(labels['TagTeam.use_character_queues_on_load_._reset_alt_heap'], limit=2000000)
                    state['after_variants_current'] = q.read(heap+12)
                    state['after_variants_inside_heap'] = q.read(heap+12) <= state['ceiling']
                    state['alt_heap_reset'] = q.read(labels['CharacterSelect.dynamic_css.alt_heap_pointer']) == 0
                    write(output, result)
                row['completed'] = True
            except Exception:
                # A fault is recorded as an observation, never automatically
                # classified as a game crash, a capacity failure or a pass.
                row['exception'] = traceback.format_exc()
                row['native_fault_PC'] = hex(q.pc)
                row['heaps_at_fault'] = []
                for port in range(4):
                    slot = labels['CharacterSelect.dynamic_css.heap_slot_0']+port*16
                    heap = q.read(slot)
                    row['heaps_at_fault'].append(dict(port=port, heap=heap,
                                                       words=[q.read(heap+i*4) for i in range(4)]
                                                       if q.region(heap, 16) is not None else None))
            write(output, result)
        V.capture(record)
        result.update(completed=True, helper_sha256=V.sha(__file__),
                      all_seven_fixture_observations_completed=True,
                      no_automatic_crash_cause_or_fit_acceptance_from_exceptions=True)
        write(output, result)
    except BaseException:
        result['exception'] = traceback.format_exc()
        write(output, result)
        raise


if __name__ == '__main__':
    main()
