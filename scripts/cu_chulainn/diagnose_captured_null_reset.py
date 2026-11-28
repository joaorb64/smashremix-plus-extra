"""Observer-only replay of the preserved all250 reset counterexample.

No native result/branch/trap or source helper changes. Observe the real loader
entry and each actual NULL/non-NULL branch, then retain the original guard's
exception and nonzero exit. This diagnoses the invariant before any revision.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import struct
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from scripts.cu_chulainn import hurley_compiled as C
from scripts.cu_chulainn.hurley_native_math import CuNativeMathMips
from scripts.cu_chulainn.probe_captured_overload import overload
from scripts.rodman.kit_native_fixture import O, FP, TOP, NODES, AOBJS, PARTS, ARRAY


def peek(c, address, size=4):
    # Observation does not contaminate the engine's native read trace.
    match = c.region(address, size)
    return None if match is None else int.from_bytes(match[0][match[1]:match[1] + size], 'big')


class Observed(CuNativeMathMips):
    def __init__(self, rom):
        super().__init__(rom)
        self.loader_observations = []
        self.loop_observations = []

    def ordinary(self, pc):
        if pc == 0x800E766C:
            self.loader_observations.append(dict(pc=hex(pc), action=peek(self, FP + 0x24),
                s0=hex(self.r[16]), s1=hex(self.r[17]), sp=hex(self.r[29]),
                frame_begin_bits=hex(peek(self, self.r[29] + 0x98)),
                anim_speed_bits=hex(peek(self, self.r[29] + 0x9C)),
                saved_preservation_flags=hex(peek(self, self.r[29] + 0xA0)),
                actual_motion_flags=peek(self, FP + 0x198)))
        if pc in (0x800C8848, 0x800C884C, 0x800C8854, 0x800C8868):
            node = self.r[16]
            slot = (node - NODES) // 0x100 if NODES <= node < NODES + 25 * 0x100 else None
            part = peek(self, node + 0x84)
            self.loop_observations.append(dict(pc=hex(pc), action=peek(self, FP + 0x24),
                body_slot=slot, current_DObj=hex(node), current_FTParts=hex(part) if part is not None else None,
                s0_role='native current_DObj', s1=hex(self.r[17]), s2=hex(self.r[18]),
                actual_script_argument=hex(self.r[5]), native_NULL_branch=pc in (0x800C884C, 0x800C8868),
                node_anim_wait_before=hex(peek(self, node + 0x74)),
                all10_kind_bytes_before=[peek(self, AOBJS + (slot * 10 + t) * 0x24 + 5, 1) for t in range(10)] if slot is not None else None))
        return super().ordinary(pc)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='cu-actual-NULL-reset-guard-observer-v1', observation_completed=False,
        reset_guard_passed=False, native_result_or_kind_modified=False, fixture_guard_weakened=False,
        full_fresh_public_qualification=False)
    subject = None
    factory = C.CuNativeMathMips
    try:
        # Diagnostic instrumentation only: every instruction delegates to the
        # same preserved implementation and all existing traps remain exact.
        C.CuNativeMathMips = Observed
        subject = C.CapturedHurley(args.capture, args.baseline)
        result['unexpected_completed_overload_rows'] = overload(subject)
        raise ValueError('Preserved original all250 guard unexpectedly did not reproduce')
    except BaseException as error:
        result['exception'] = traceback.format_exc()
        if subject is not None:
            cpu = subject.capture_cpu
            rows = []
            for slot in range(25):
                node, part = NODES + slot * 0x100, PARTS + slot * 0x80
                kinds = [peek(cpu, AOBJS + (slot * 10 + t) * 0x24 + 5, 1) for t in range(10)]
                rows.append(dict(body_slot=slot, engine_joint=slot + 4, script_pointer=peek(cpu, ARRAY + slot * 4),
                    all10_kind_bytes=kinds, DObj_AObj_head=peek(cpu, node + 0x6C),
                    DObj_anim_wait_bits=hex(peek(cpu, node + 0x74)),
                    native_FTParts_is_have_anim=peek(cpu, part + 0xE, 1),
                    kind_histogram=dict(Counter(kinds))))
            nonzero = [dict(body_slot=slot, track=t, kind=kind) for slot, row in enumerate(rows)
                       for t, kind in enumerate(row['all10_kind_bytes']) if kind != 0]
            nulls = [r['body_slot'] for r in rows if r['script_pointer'] == 0]
            result.update(observation_completed='descriptor/AObj reset left poisoned state' in str(error),
                preserved_original_exception=str(error), rows=rows, actual_nonzero_kind_indices=nonzero,
                actual_nonzero_kind_count=len(nonzero), actual_NULL_body_slots=nulls,
                all_nonzero_kind_indices_are_NULL_slots=all(r['body_slot'] in nulls for r in nonzero),
                all_nonNULL250_minus_NULL_banks_cleared=all(not r['script_pointer'] or set(r['all10_kind_bytes']) == {0} for r in rows),
                loader_entry_observations=cpu.loader_observations, native_loop_observations=cpu.loop_observations,
                actual_NULL_literal_read_address='0x800D5E80',
                current_fixture_mapped_NULL_literal=hex(subject.rom.word(0x800D5E80)),
                correct_ovl0_ROM_offset='0x51860',
                captured_ovl0_ROM_literal=hex(struct.unpack_from('>I',subject.rom.data,0x51860)[0]),
                actual_ROM_sha256=subject.build['rom_sha256'], actual_symbols_sha256=subject.build['symbols_sha256'],
                actual_current_helpers={n:C.sha(ROOT / ('scripts/cu_chulainn/' + n)) for n in
                    ('hurley_compiled.py', 'hurley_player.py', 'hurley_native_math.py', 'probe_captured_overload.py', 'diagnose_captured_null_reset.py')})
        raise
    finally:
        C.CuNativeMathMips = factory
        (output / 'null-reset-diagnosis.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
