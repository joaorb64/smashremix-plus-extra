"""Recover all120 Jet prop triangles' VTX-load light programs, not guessed RGB."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import struct


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--textures', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh source-program ledger required')
    raw = (a.source / 'decoded-source-bank.bin').read_bytes()
    ledger = json.loads((a.textures / 'textures.json').read_bytes())
    if not ledger['passed'] or hashlib.sha256(raw).hexdigest() != ledger['decoded_bank_sha256']:
        raise ValueError('Exact qualified original source bank required')
    comp = ledger['components'][2]
    if comp['component'] != 2 or len(comp['meshes']) != 1 or comp['instance_triangles'] != 120:
        raise ValueError('Exact single-mesh120-triangle original prop required')
    base = 0x1A860
    source = raw[base:]
    cache, writes, lights, triangles, programs = [None] * 32, [], {}, [], {}
    combiner, enabled = None, False
    pending_pairs, VTX_loads, loaded_vertices = set(), 0, 0
    expected = comp['meshes'][0]['triangles']
    for cmd in comp['original_primitive_commands']:
        pc, w0, w1 = cmd['pc'], cmd['w0'], cmd['w1']
        if struct.unpack_from('>II', source, pc) != (w0, w1):
            raise ValueError('Recorded command no longer matches original bytes')
        op = w0 >> 24
        if op == 0xFC:
            combiner = (w0, w1)
        elif op == 0xBB:
            enabled = bool(w0 & 255)
        elif op == 0xBC and w0 & 255 == 0xA:
            offset = w0 >> 8 & 65535
            if offset not in (0x20, 0x24, 0x40, 0x44):
                raise ValueError('Previously unproved source light slot modified')
            lights[offset] = w1
            if offset in (0x20, 0x40):
                pending_pairs.add(offset)
            elif offset - 4 not in pending_pairs:
                raise ValueError('Source light duplicate word lacks its first paired write')
            else:
                pending_pairs.remove(offset - 4)
            writes.append(dict(pc=pc, w0=w0, w1=w1, source_bank_pc=base + pc))
        elif op == 4:
            if pending_pairs:
                raise ValueError('Source VTX observes an incomplete light pair')
            count, first = w0 >> 10 & 63, (w0 >> 16 & 255) // 2
            if w1 >> 24 != 2 or not 0 < count <= 32 or first + count > 32:
                raise ValueError('Unproved original VTX addressing')
            at = w1 & 0xFFFFFF
            VTX_loads += 1
            loaded_vertices += count
            for i in range(count):
                offset = at + 16 * i
                values = struct.unpack_from('>hhhHhh4B', source, offset)
                cache[first + i] = dict(vertex_offset=offset, raw=list(values),
                    signed_normal=[x if x < 128 else x - 256 for x in values[6:9]],
                    VTX_pc=pc, VTX_light_words=dict(lights))
        elif op in (0xB1, 0xBF):
            for word in ((w0, w1) if op == 0xB1 else (w1,)):
                indices = [(word >> shift & 255) // 2 for shift in (16, 8, 0)]
                if any(index >= 32 or cache[index] is None for index in indices):
                    raise ValueError('Unloaded source corner')
                corners = [cache[index] for index in indices]
                if [corner['raw'] for corner in corners] != expected[len(triangles)]['vertices']:
                    raise ValueError('Original triangle/raw corner order changed')
                states = [corner['VTX_light_words'] for corner in corners]
                if any(state != states[0] for state in states[1:]):
                    raise ValueError('Triangle mixes source VTX light programs; no majority substitution')
                state = states[0]
                if set(state) != {0x20, 0x24, 0x40, 0x44} or state[0x20] != state[0x24] or state[0x40] != state[0x44]:
                    raise ValueError('Missing/mismatched paired source light writes on used VTX')
                actual_texture = expected[len(triangles)]['texture']
                if enabled != bool(actual_texture):
                    raise ValueError('Original texture-enabled state differs')
                program = dict(combiner=list(combiner), texture=actual_texture,
                    VTX_light2_words=[state[0x20], state[0x24]],
                    VTX_ambient3_words=[state[0x40], state[0x44]])
                key = json.dumps(program, sort_keys=True)
                number = programs.setdefault(key, len(programs))
                triangles.append(dict(source_TRI_pc=pc, program=number, corners=corners))
    if len(triangles) != 120:
        raise ValueError('Original prop triangle domain changed')
    records = [dict(index=index, **json.loads(key), triangles=Counter(t['program'] for t in triangles)[index])
               for key, index in programs.items()]
    colors = {(r['VTX_light2_words'][0], r['VTX_ambient3_words'][0]) for r in records}
    if colors != {(0xFFFFFF00, 0x7F7F7F00), (0x3C3C3C00, 0x1E1E1E00),
                  (0xD9000000, 0x6C000000), (0x48931C00, 0x24490E00)}:
        raise ValueError('Unexpected source gray/red/green/textured-white programs')
    report = dict(schema='original-Jet-prop-all120-VTX-light-programs-v1', passed=True,
        source_bank_sha256=ledger['decoded_bank_sha256'], component=2, source_base=base,
        source_command_count=len(comp['original_primitive_commands']),
        VTX_loads=VTX_loads, loaded_vertices=loaded_vertices,
        triangle_corners=360, mixed_or_uninitialized_or_pending_used_programs=0,
        original_triangle_corner_order_exact=True, programs=records, triangles=triangles,
        exact_paired_light_writes=writes, original_source_light_count=2,
        light_count_primary='bmhero a07c57e src/boot/17930.c func_800183E8 and func_80018794',
        light1_runtime_color_and_direction_measured=False,
        destination_mapping_or_GPU_or_original_composition_accepted=False)
    a.output.mkdir(parents=True)
    (a.output / 'materials.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(passed=True, triangles=len(triangles), programs=records)), flush=True)


if __name__ == '__main__':
    main()
