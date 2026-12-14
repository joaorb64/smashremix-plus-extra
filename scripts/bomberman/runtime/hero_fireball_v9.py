"""Double the live bomb body while preserving the matched Hero blast resource."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts.bomberman.runtime import hero_fireball_v8 as BASE

R8_SHA256 = 'e81797b91830bae461cabde2f925168a70f093577fbaf5338f87f3f5ca599f21'
R6_SHA256 = 'e01d550bc0d41601c3d0dec53d5d36202cb5f29f962247b69c99385577d1761e'


def create(source, output):
    source, output = Path(source), Path(output)
    if output.exists():
        raise ValueError('Fresh doubled-bomb output required')
    prior = BASE.create(source, output/'baseline-r8')
    if prior['sha256'] != R8_SHA256:
        raise ValueError('Exact R6/R8 bomb resource required')
    raw = bytearray((output/'baseline-r8/bomb.bin').read_bytes())
    struct.pack_into('>4h', raw, 0x40+0x2A, 105, -53, -53, 53)
    if hashlib.sha256(raw).hexdigest() != R6_SHA256:
        raise ValueError('R6 playtest clearance differs from the matched resource')
    pointers = BASE.BASE.BASE.M.chain(raw, 0x40)
    child = prior['native_Item_tree']['descriptor_offset'] + 44
    flight_dl = pointers[child+4]
    flight_end = flight_dl
    while flight_end + 8 <= len(raw):
        if raw[flight_end] == 0xDF:
            flight_end += 8
            break
        flight_end += 8
    else:
        raise ValueError('Unterminated live-bomb display list')
    vertex_fields = sorted(field for field in pointers if flight_dl <= field < flight_end)
    vertex_targets = []
    for field in vertex_fields:
        command = flight_dl
        found = False
        while command + 8 <= len(raw):
            w0, w1 = struct.unpack_from('>II', raw, command)
            if w0 >> 24 == 0xDF:
                break
            if command + 4 == field and w0 >> 24 == 0x01:
                count = (w0 >> 12) & 0xFF
                target = pointers[field]
                if count not in (12, 30) or target % 16:
                    raise ValueError('Unexpected live-bomb vertex batch')
                vertex_targets.append((target, count))
                found = True
                break
            command += 8
        if not found:
            raise ValueError('Live-bomb relocation is not a direct VTX pointer')
    if len(vertex_targets) != 18:
        raise ValueError('Complete live-bomb vertex inventory required')
    for target, count in vertex_targets:
        for index in range(count):
            at = target + index*16
            xyz = struct.unpack_from('>3h', raw, at)
            scaled = tuple(value*2 for value in xyz)
            if any(not -32768 <= value <= 32767 for value in scaled):
                raise ValueError('Doubled live-bomb coordinate overflow')
            struct.pack_into('>3h', raw, at, *scaled)
    struct.pack_into('>4h', raw, 0x40+0x2A, 210, -106, -106, 106)
    if BASE.BASE.BASE.M.chain(raw, 0x40) != pointers:
        raise ValueError('Doubling changed the native relocation graph')
    (output/'bomb.bin').write_bytes(raw)
    (output/'bomb_fx_layout.asm').write_bytes((output/'baseline-r8/bomb_fx_layout.asm').read_bytes())
    report = dict(prior, schema='bomberman-owned-Hero-round-fireball-resource-v9',
        sha256=hashlib.sha256(raw).hexdigest(), source_sha256=prior['sha256'],
        R8_sha256=prior['sha256'], radius=60, R6_radius=30,
        visible_diameter_multiplier=2, playtest_map_bounds=[210, -106, -106, 106],
        contact_radius=96, scaled_vertex_batches=len(vertex_targets),
        scaled_vertices=sum(count for _, count in vertex_targets),
        blast_geometry_changed=False, native_factory_or_dispatch_accepted=False)
    report.pop('historical_parent_R7_resource', None)
    (output/'resource.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use the existing shared resource lease')
    print(json.dumps(create(args.source, args.output), indent=2), flush=True)
