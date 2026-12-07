"""Extend the qualified round fireball with two immutable, shared-geometry fade tails."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts.bomberman.runtime import hero_fireball_v6 as BASE


def create(source, output):
    source, output = Path(source), Path(output)
    if output.exists():
        raise ValueError('Fresh uninstalled fireball tail candidate required')
    prior = BASE.create(source, output / 'baseline-r6')
    if prior['sha256'] != 'b22d0855492d10e5c250117a1c5daed73b6bba9a3f909f1f472c1612c1638b11':
        raise ValueError('Exact qualified R6 baseline required')
    original = (output / 'baseline-r6/bomb.bin').read_bytes()
    pointers = BASE.M.chain(original, 0x40)
    start = prior['phases'][3]['display_list_offset']
    end = start
    while end + 8 <= len(original):
        w0, w1 = struct.unpack_from('>II', original, end)
        end += 8
        if w0 >> 24 == 0xDF:
            break
        if end - start > 4096:
            raise ValueError('Unexpected phase3 command span')
    else:
        raise ValueError('Unterminated actual R6 phase3')
    commands = original[start:end]
    colors = [i for i in range(0, len(commands), 8) if commands[i] == 0xFA]
    if len(colors) != 3 or [struct.unpack_from('>I', commands, i+4)[0] for i in colors] != [0xFFFFFF1F, 0xFFFFFF11, 0xFFFFFFFF]:
        raise ValueError('Exact actual R6 phase3 core/outer/restore alpha contract required')
    if any(commands[i:i+4] == bytes.fromhex('FC327E64') and commands[i+4:i+8] != bytes.fromhex('FFFFF7FB') for i in range(0, len(commands), 8)):
        raise ValueError('Tail shader alpha must remain primitive-only')
    copied_pointers = [(field-start, target) for field, target in pointers.items() if start <= field < end]
    if not copied_pointers or any(commands[field-4] != 1 or start <= target < end for field, target in copied_pointers):
        raise ValueError('Only original external-to-this-DL VTX references may be shared')
    raw = bytearray(original)
    fields = list(pointers.items())
    phases = [dict(row) for row in prior['phases']]
    phases[3]['stop_age'] = 16
    for index, age, alpha in ((4, 16, .06), (5, 17, .015)):
        if len(raw) % 8:
            raise ValueError('Unexpected DL alignment')
        target = len(raw)
        clone = bytearray(commands)
        for at, scale in zip(colors[:2], (1., .55)):
            struct.pack_into('>I', clone, at+4, 0xFFFFFF00 | round(alpha*scale*255))
        raw.extend(clone)
        fields.extend((target+field, old_target) for field, old_target in copied_pointers)
        phases.append(dict(index=index, first_age=age, stop_age=age+1, nominal_radius=242,
            alpha=alpha, display_list_offset=target, core_triangles=96, outer_triangles=120,
            shared_R6_phase3_vertex_data=True))
    fields.sort()
    if len({field for field, target in fields}) != len(fields):
        raise ValueError('Duplicate actual relocation field')
    for i, (field, target) in enumerate(fields):
        if field % 4 or target % 4 or not 0 <= target < len(raw):
            raise ValueError('Invalid shared tail relocation')
        following = fields[i+1][0] // 4 if i+1 < len(fields) else 0xFFFF
        struct.pack_into('>HH', raw, field, following, target//4)
    decoded = BASE.M.chain(raw, 0x40)
    if decoded != dict(fields) or any(decoded[k] != v for k,v in pointers.items()):
        raise ValueError('Original R6 pointer targets changed')
    changed = [i for i,(a,b) in enumerate(zip(original,raw)) if a != b]
    if not set(changed) <= {max(pointers), max(pointers)+1}:
        raise ValueError('An original R6 byte changed beyond its final chain link')
    if len(raw)-source.stat().st_size > 16*1024 or len(raw) >= 0x8000:
        raise ValueError('Original16KiB incremental budget exceeded')
    (output / 'bomb.bin').write_bytes(raw)
    layout = ['// Matched immutable six-phase Hero fireball offsets.', 'scope BombermanBombFX {',
        f'constant RESOURCE_BYTES(0x{len(raw):X})', 'constant VISUAL_TICKS(18)',
        'constant DAMAGE_TICKS(3)', 'constant ACTIVE_RADIUS(220)']
    layout += [f"constant PHASE{row['index']}_DL(0x{row['display_list_offset']:X})" for row in phases]
    (output / 'bomb_fx_layout.asm').write_bytes(('\n'.join(layout+['}', ''])).encode('ascii'))
    report = dict(schema='bomberman-owned-Hero-round-fireball-resource-v7',
        source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw), incremental_bytes=len(raw)-source.stat().st_size,
        internal_head='0040', external_head='3FFFC', phases=phases,
        original_prefix_and_ITAttrs_preserved=True, old_pointer_targets_preserved=True,
        R6_changed_only_final_chain_link=changed, R6_phase3_DL_bytes=len(commands),
        new_tail_vertex_bytes=0, new_objects_per_frame=0, texture_bytes=0,
        active_damage_radius=220, visual_ticks=18, damage_ticks=3,
        runtime_or_native_or_visual_accepted=False)
    (output / 'resource.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Existing sole lease required')
    print(json.dumps(create(a.source, a.output)), flush=True)
