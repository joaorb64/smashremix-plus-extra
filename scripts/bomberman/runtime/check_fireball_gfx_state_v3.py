"""Stateful decoded-DL controls with explicit native visible-child selection; synthetic entry states, not native GPU evidence."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'scripts/ssb64_model')]
import model_files as MF

LIGHTING, CULL_BACK, TLUT = 0x20000, 0x400, 3 << 14
RM_MASK = 0xFFFFFFF8
FIRE_CC = (0xFC327E64, 0xFFFFF7FB)
EXIT_CC = (0xFC327E05, 0xFF17FDFF)  # independently checked against actual unchanged prop


def cc_fields(w0, w1):
    rgb = (((w0 >> 20) & 15, (w1 >> 28) & 15, (w0 >> 15) & 31, (w1 >> 15) & 7),
           ((w0 >> 5) & 15, (w1 >> 24) & 15, w0 & 31, (w1 >> 6) & 7))
    alpha = (((w0 >> 12) & 7, (w1 >> 12) & 7, (w0 >> 9) & 7, (w1 >> 9) & 7),
             ((w1 >> 21) & 7, (w1 >> 3) & 7, (w1 >> 18) & 7, w1 & 7))
    return rgb, alpha


def othermode(old, w0, w1):
    length = (w0 & 255) + 1
    shift = 32 - length - ((w0 >> 8) & 255)
    if not 1 <= length <= 32 or not 0 <= shift <= 32 - length:
        raise ValueError('Invalid F3DEX2 other-mode field')
    mask = ((1 << length) - 1) << shift
    return ((old & ~mask) | (w1 & mask)) & 0xFFFFFFFF


def walk(raw, pointers, start, state):
    cache, triangles, commands = [None] * 32, [], []
    count, since_sync = 0, False
    def run(pc, depth):
        nonlocal count, since_sync
        if depth > 8:
            raise ValueError('Display-list depth exceeds8')
        while True:
            if pc & 7 or not 0 <= pc <= len(raw) - 8 or count >= 10000:
                raise ValueError('Unavailable/unaligned Gfx or command budget')
            count += 1
            w0, w1 = struct.unpack_from('>II', raw, pc)
            op = w0 >> 24
            commands.append(dict(offset=pc, words=[w0, w1]))
            if op == 0x01:
                n, end = (w0 >> 12) & 255, (w0 >> 1) & 127
                first = end - n
                at = pointers.get(pc + 4)
                if not 1 <= n <= 30 or first < 0 or end > 32 or at is None or at & 7 or at + n * 16 > len(raw):
                    raise ValueError('Invalid actual owned VTX cache load')
                for i in range(n):
                    cache[first + i] = at + 16 * i
            elif op in (0x05, 0x06):
                for word in ([w0] if op == 0x05 else [w0, w1]):
                    encoded = [(word >> s) & 255 for s in (16, 8, 0)]
                    if any(i & 1 or i // 2 >= 32 or cache[i // 2] is None for i in encoded):
                        raise ValueError('Triangle consumes unavailable native vertex cache')
                    triangles.append(dict(offset=pc, state=copy.deepcopy(state)))
                since_sync = True
            elif op == 0xE7:
                if (w0, w1) != (0xE7000000, 0):
                    raise ValueError('Unsupported sync payload')
                since_sync = False
            elif op == 0xD9:
                state['geometry'] = ((state['geometry'] & (w0 & 0xFFFFFF)) | w1) & 0xFFFFFF
            elif op == 0xD7:
                state['texture_on'] = (w0 >> 1) & 127
                state['texture_command'] = (w0, w1)
            elif op in (0xFA, 0xFC, 0xE2, 0xE3):
                if since_sync:
                    raise ValueError('Material/other-mode change without pipe synchronization')
                if op == 0xFA:
                    state['primitive'] = tuple((w1 >> s) & 255 for s in (24, 16, 8, 0))
                    state['primitive_parameters'] = w0 & 0xFFFFFF
                elif op == 0xFC:
                    state['combine'] = (w0, w1)
                elif op == 0xE2:
                    state['other_lo'] = othermode(state['other_lo'], w0, w1)
                else:
                    state['other_hi'] = othermode(state['other_hi'], w0, w1)
            elif op == 0xDE:
                target = pointers.get(pc + 4)
                mode = (w0 >> 16) & 255
                if target is None or target & 7 or mode not in (0, 1):
                    raise ValueError('Invalid relocated DL call/branch')
                if mode:
                    pc = target
                    continue
                run(target, depth + 1)
            elif op == 0xDF:
                if (w0, w1) != (0xDF000000, 0):
                    raise ValueError('Unsupported ENDDL payload')
                return
            else:
                raise ValueError(f'Unsupported state/draw opcode {op:02X}')
            pc += 8
    run(start, 1)
    return triangles, commands


def check(raw, pointers, phase, index, entry):
    state = copy.deepcopy(entry)
    triangles, commands = walk(raw, pointers, phase['display_list_offset'], state)
    if len(triangles) != phase['core_triangles'] + phase['outer_triangles']:
        raise ValueError('Actual decoded phase triangle count differs')
    for i, row in enumerate(triangles):
        s = row['state']
        outer = i >= phase['core_triangles']
        alpha = round(phase['alpha'] * (.55 if outer else 1.) * 255)
        mode = 0x005049D8 if outer or index else 0x00552078
        if s['combine'] != FIRE_CC or cc_fields(*s['combine']) != (((3, 15, 4, 7),) * 2, ((7, 7, 7, 3),) * 2):
            raise ValueError('Actual RGB/alpha combiner differs')
        if s['primitive'] != (255, 255, 255, alpha) or s['texture_on'] or s['texture_command'] != (0xD7000000, 0) or s['primitive_parameters'] != 0:
            raise ValueError('Actual primitive alpha or texture state differs')
        if s['geometry'] != entry['geometry'] & ~LIGHTING:
            raise ValueError('Effect changes caller geometry beyond lighting')
        if s['other_lo'] & RM_MASK != mode & RM_MASK:
            raise ValueError('Actual render/depth/blend mode differs')
        for shade_alpha in (0, 1, 127, 255):
            sources = {3: alpha, 4: shade_alpha, 7: 0}
            for a, b, c, d in cc_fields(*s['combine'])[1]:
                if (sources[a] - sources[b]) * sources[c] / 255 + sources[d] != alpha:
                    raise ValueError('Fog/shade alpha contaminates primitive alpha')
    # The reference exit is decoded from the actual ordinary prop, not the
    # generic fighter material writer's opaque defaults.
    prop_entry=copy.deepcopy(entry)
    desc=pointers[0x40]
    if desc+4 not in pointers:
        if (hashlib.sha256(raw).hexdigest()!='e81797b91830bae461cabde2f925168a70f093577fbaf5338f87f3f5ca599f21'
                or desc!=24976 or struct.unpack_from('>II',raw,desc)!=(0,0)
                or struct.unpack_from('>I',raw,desc+44)[0]!=1
                or struct.unpack_from('>I',raw,desc+88)[0]!=0x12):
            raise ValueError('Unsupported visible-child Item resource contract')
        desc+=44
    prop_dl=pointers[desc+4]
    prop_triangles,_=walk(raw,pointers,prop_dl,prop_entry)
    if prop_entry['combine']!=EXIT_CC:
        raise ValueError('Actual original prop exit combiner changed')
    if state!=prop_entry:
        raise ValueError('Effect exit differs from the actual ordinary-prop exit')
    next_after_effect=copy.deepcopy(state);next_after_prop=copy.deepcopy(prop_entry)
    effect_follow,_=walk(raw,pointers,prop_dl,next_after_effect)
    baseline_follow,_=walk(raw,pointers,prop_dl,next_after_prop)
    if [r['state'] for r in effect_follow]!=[r['state'] for r in baseline_follow]:
        raise ValueError('Effect contaminates the following ordinary prop')
    if state['geometry'] != (entry['geometry'] & ~LIGHTING) | CULL_BACK or state['texture_on']:
        raise ValueError('Original prop geometry/texture exit contract differs')
    if state['combine'] != EXIT_CC or state['primitive'] != (255, 255, 255, 255) or state['other_lo'] & RM_MASK != 0xC4112078 & RM_MASK:
        raise ValueError('Opaque prop material exit contract differs')
    if state['other_hi'] != entry['other_hi'] & ~TLUT:
        raise ValueError('Effect leaked cycle/other-mode state beyond the original TLUT exit reset')
    if state['other_lo'] & ~RM_MASK != entry['other_lo'] & ~RM_MASK:
        raise ValueError('Effect changed inherited alpha-compare/Z-source bits')
    return dict(triangles=len(triangles), commands=len(commands), exit_state=state)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--resource', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    raw = (a.resource / 'bomb.bin').read_bytes()
    report = json.loads((a.resource / 'resource.json').read_bytes())
    if hashlib.sha256(raw).hexdigest() != report['sha256']:
        raise ValueError('Exact owned resource required')
    pointers, rows, failures = MF.chain(raw, 0x40), [], []
    for cycle,lowbits in ((0,0),(1,0),(0,7),(1,7)):
        entry = dict(geometry=LIGHTING | 0x10000 | CULL_BACK | 4, texture_on=1,
                     primitive=(7, 8, 9, 10), primitive_parameters=0x77, texture_command=(0xD7000002,0x12345678),
                     combine=(0, 0), other_lo=lowbits, other_hi=(cycle << 20) | (1 << 14))
        for index, phase in enumerate(report['phases']):
            try:
                row = check(raw, pointers, phase, index, entry)
                rows.append(dict(synthetic_entry_cycle=cycle,synthetic_low_mode_bits=lowbits, phase=index, **row))
            except ValueError as error:
                failures.append(dict(synthetic_entry_cycle=cycle,synthetic_low_mode_bits=lowbits, phase=index, error=str(error)))
    result = dict(schema='bomberman-synthetic-entry-decoded-Gfx-state-v2', passed=not failures,
                  resource_sha256=report['sha256'], rows=rows, failures=failures,
                  native_Gfx_submission_or_GPU_executed=False)
    a.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))
    raise SystemExit(0 if result['passed'] else 1)
