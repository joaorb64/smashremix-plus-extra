"""Observe native malloc's actual refusal branch before its fatal logger."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests import tagteam_initial_native_files_witness_v1 as CORE


class NativeHeapRefusal(RuntimeError):
    pass


INSTANCES = []


class ObservedFiles(CORE.NativePreviewFiles):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.allocations = []
        INSTANCES.append(self)
        cpu = self.cpu
        original_read = cpu.read
        # These instructions are the allocator's real capacity branch and
        # fatal-report path. No allocation/result function is trapped.
        for pc, word in {0x80006CEC: 0x27BDFFE8, 0x80006D24: 0x0322082B,
                         0x80006D28: 0x10200007, 0x80006D30: 0x3C048004,
                         0x80006D38: 0x0C008D89, 0x80006D40: 0x1000FFFF}.items():
            CORE.V.need(self.rom.word(pc) == word, 'Native allocator/refusal instructions changed')

        def observe(address, size=4, *, instruction=False):
            value = original_read(address, size, instruction=instruction)
            if instruction and address == 0x80006CEC:
                heap, requested, alignment = cpu.r[4:7]
                current, ceiling = original_read(heap+12), original_read(heap+8)
                aligned = ((current+alignment-1) & -alignment) if alignment else current
                self.allocations.append(dict(heap=heap, debug_ID=original_read(heap),
                                             floor=original_read(heap+4), ceiling_before=ceiling,
                                             current_before=current, requested_bytes=requested,
                                             alignment=alignment, aligned_start=aligned,
                                             requested_end=aligned+requested,
                                             caller=cpu.r[31]-8, allocator_instructions=[]))
            if instruction and 0x80006CEC <= address < 0x80006D54 and self.allocations:
                row = self.allocations[-1]
                row['allocator_instructions'].append([address, value])
                if address == 0x80006D28:
                    row.update(actual_failure_flag_after_native_hook=cpu.r[1],
                               current_after_native_hook=original_read(row['heap']+12),
                               ceiling_after_native_hook=original_read(row['heap']+8),
                               native_return_start=cpu.r[3])
                if address == 0x80006D30:
                    CORE.V.need(row.get('actual_failure_flag_after_native_hook') != 0,
                                'Fatal path must follow the genuine capacity refusal')
                    row['actual_native_refusal_branch_entered'] = True
                    row['refusal_PC'] = address
                    # The native allocator has refused. Its logger needs a
                    # console/task setup absent from this File-only fixture;
                    # stop at that declared error boundary, never return a fit.
                    raise NativeHeapRefusal('Native malloc refused heap allocation before fatal logger')
            return value

        cpu.read = observe


def main():
    output = Path(sys.argv[sys.argv.index('--output-dir')+1])/'initial-native-heap-files.json'
    original = CORE.NativePreviewFiles
    CORE.NativePreviewFiles = ObservedFiles
    try:
        CORE.main()
    finally:
        CORE.NativePreviewFiles = original
        if output.exists():
            data = json.loads(output.read_text(encoding='utf-8'))
            data['schema'] = 'tagteam-initial-native-allocation-trace-v2'
            data['instrumentation_helper_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
            data['actual_native_allocator_observations'] = [v.allocations for v in INSTANCES]
            data['native_heap_File_lookup_relocation_or_allocation_results_replaced'] = False
            data['fatal_logger_only_is_a_declared_error_boundary'] = True
            CORE.write(output, data)


if __name__ == '__main__':
    main()
