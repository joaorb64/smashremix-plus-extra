"""Root-only genuine native arithmetic controls, separate from fighter proof."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import time
import traceback
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tests.blitz_mips import Mips, STACK
from scripts.trex import point_kernel_f32_v1 as K
from scripts.trex.study_point_kernel_saved_calls_v1 import frozen, read, sha

ROM = ROOT/'artifacts/subzero/builds/20261127-225356-018341/ssb64asm_extra.z64'
ROM_SHA = '6874c45f14439c993f31564793461757fd21fa438ac8bbd758f4e33956026bf3'
MATRIX, VECTOR = 0x81200000, 0x81200100


class ClosedKernelRom:
    def __init__(self):
        K.need(sha(ROM) == ROM_SHA, 'Actual unchanged captured ROM')
        self.data = ROM.read_bytes()

    def block(self, address, length):
        K.need(type(length) is int and length > 0 and
               any(a <= address and address+length <= b for a, b in (
                   (K.KERNEL_START, K.KERNEL_END), (K.WALK_START, K.WALK_END))),
               'Only exact verified native arithmetic/walk code is readable')
        offset = address-0x80084800
        return self.data[offset:offset+length]


class KernelMips(Mips):
    def __init__(self, rom):
        super().__init__(rom)
        self.instruction_fetches = []

    def read(self, address, size=4, *, instruction=False):
        if instruction:
            K.need(K.KERNEL_START <= address < K.KERNEL_END and size == 4,
                   'Native arithmetic control must stay inside its real function')
        value = super().read(address, size, instruction=instruction)
        if instruction:
            self.instruction_fetches.append((address, value))
        return value


def cases():
    rows = []
    # Deliberately synthetic arithmetic inputs, never fighter poses/matrices.
    for matrix_sign in (0, 0x80000000):
        for point_sign in (0, 0x80000000):
            for translation_sign in (0, 0x80000000):
                m = np.full((4, 4), matrix_sign, dtype=np.uint32)
                m[3, :3] = translation_sign
                rows.append(dict(name=f'signed_zero_{matrix_sign:X}_{point_sign:X}_{translation_sign:X}',
                                 kind='declared synthetic signed-zero arithmetic', matrix_words=m.ravel().tolist(),
                                 point_words=[point_sign]*3))
    for sign in (1., -1.):
        m = np.zeros((4, 4), dtype=np.float32)
        m[0, :3] = sign
        m[1, :3] = -sign
        m[2, :3] = np.float32(-0.)
        m[3, :3] = np.float32(-0.)
        for x in (1., 1.+2**-23, 4096.):
            v = np.asarray([x, x, 0.], dtype=np.float32)
            rows.append(dict(name=f'cancellation_{sign}_{x}', kind='declared synthetic cancellation arithmetic',
                             matrix_words=m.view(np.uint32).ravel().tolist(), point_words=v.view(np.uint32).tolist()))
    saved = read(ROOT/'artifacts/trex/normalized-native-endpoint-whole-prefix-v3/native-end-angles.json')
    graph = saved['rows'][-1]['after_bases']['graph']
    K.graph_contract(graph)
    for game in (0, 4, 12, 19, 21, 30, 36):
        for index, v in enumerate(([0., 0., 0.], [-0., -0., -0.], [1., -1., .25], [2**-20, -2**-20, 2**-10])):
            rows.append(dict(name=f'actual_cache_game{game}_input{index}',
                             kind='actual captured local matrix with declared arithmetic input vector',
                             matrix_words=graph['nodes'][str(game)]['native_local_matrix_words'],
                             point_words=np.asarray(v, dtype=np.float32).view(np.uint32).tolist()))
    return rows


def main():
    K.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Root existing shared resource helper only')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--readiness', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    ready = read(a.readiness)
    frozen(ready)
    K.need(ready['actual_saved_call_comparison_sha256'] is not None,
           'Held until exact read-only all-available-call comparison exists')
    study_path = ROOT/ready['actual_saved_call_comparison_path']
    study = read(study_path)
    K.need(sha(study_path) == ready['actual_saved_call_comparison_sha256'] and
           study['completed'] and study['all_available_saved_call_words_match'] and
           study['derived_vectors_compared'] == 41280 and
           study['actual_native_CPU_calls_executed_by_this_study'] == 0,
           'Exact saved-call replay prerequisite, never native execution credit')
    K.need(not a.output.exists() and a.output.resolve().is_relative_to(ROOT/'artifacts/trex'),
           'Fresh bounded arithmetic-control output')
    a.output.mkdir(parents=True)
    output = a.output/'native-kernel-controls.json'
    result = dict(schema='trex-genuine-native-point-arithmetic-edge-controls-v1', completed=False,
                  cases=[], actual_native_kernel_calls=0, actual_native_negative_zero_outputs=0,
                  actual_native_positive_zero_outputs=0, full866_or_derived_geometry_accepted=False,
                  full866_native_budget=None, no_native_parser_player_cache_replacement=True)
    cpu = None
    started = time.perf_counter()

    def save():
        output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf-8', newline='\n')

    try:
        rom = ClosedKernelRom()
        K.code_guard(rom)
        for case in cases():
            result['active_control'] = case['name']
            save()
            cpu = KernelMips(rom)
            matrix = K.word_matrix(case['matrix_words'])
            point = np.asarray(case['point_words'], dtype=np.uint32).view(np.float32)
            expected = K.transform(matrix, point.reshape(1, 3))[0].view(np.uint32)
            matrix_bytes = struct.pack('>16I', *case['matrix_words'])
            cpu.map(MATRIX, matrix_bytes)
            cpu.map(VECTOR, struct.pack('>3I', *case['point_words']))
            cpu.r[5] = VECTOR
            cpu.run(K.KERNEL_START, a0=MATRIX, limit=128)
            actual = [cpu.read(VECTOR+4*i) for i in range(3)]
            K.need(not cpu.traps and cpu.r[29] == STACK and
                   cpu.region(MATRIX, 64)[0] == bytearray(matrix_bytes),
                   'No traps, altered input matrix, allocator, or escaped stack')
            K.need({pc for pc, word in cpu.instruction_fetches} == set(range(K.KERNEL_START, K.KERNEL_END, 4)),
                   'The complete actual52-word arithmetic routine including JR delay slot must execute')
            permitted_writes = {VECTOR+4*i for i in range(3)} | {STACK-16+4*i for i in (1, 2, 3)}
            K.need(all(address in permitted_writes and size == 4 for address, size in cpu.writes) and
                   len(cpu.writes) == 6, 'Only three genuine temporary and three actual vector stores')
            K.need(actual == expected.tolist(), 'Actual native edge-control Float32 words differ')
            result['actual_native_kernel_calls'] += 1
            result['actual_native_negative_zero_outputs'] += actual.count(0x80000000)
            result['actual_native_positive_zero_outputs'] += actual.count(0)
            result['cases'].append(dict(**case, actual_words=actual, derived_words=expected.tolist(),
                                        all_coordinate_words_exact=True,
                                        complete_native_instruction_fetches=cpu.instruction_fetches))
        K.need(result['actual_native_kernel_calls'] == 42 and
               result['actual_native_negative_zero_outputs'] > 0 and
               result['actual_native_positive_zero_outputs'] > 0,
               'All42 controls must actually include both signs of native zero')
        frozen(ready)
        result.update(completed=True, pass_native_arithmetic_controls_only=True,
                      actual_saved_comparison_sha256=sha(study_path),
                      actual_readiness_sha256=sha(a.readiness), seconds=time.perf_counter()-started)
        save()
    except BaseException:
        result['exception'] = traceback.format_exc()
        result['seconds'] = time.perf_counter()-started
        if cpu is not None:
            result['fault_before_any_cleanup'] = dict(pc=cpu.pc, registers=cpu.r, floating_words=cpu.f,
                                                     reads=cpu.reads, writes=cpu.writes,
                                                     instruction_fetches=cpu.instruction_fetches)
        save()
        raise


if __name__ == '__main__':
    main()
