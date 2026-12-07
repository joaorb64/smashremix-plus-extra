"""Supply the native Item factory's disposable parent without changing visible geometry."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts.bomberman.runtime import hero_fireball_v7 as BASE


def create(source, output):
    source, output = Path(source), Path(output)
    if output.exists():
        raise ValueError('Fresh native Item tree output required')
    prior = BASE.create(source, output/'baseline-r7')
    old = (output/'baseline-r7/bomb.bin').read_bytes()
    if prior['sha256'] != '2506a9eeb60d29d4fb8807581bb5e76ff214b0a6f1628b60bed453812ce6ab7e':
        raise ValueError('Exact qualified R7 draw data required')
    pointers = BASE.BASE.M.chain(old, 0x40)
    original_desc = pointers[0x40]
    flight_dl = pointers[original_desc+4]
    if struct.unpack_from('>I', old, original_desc)[0] != 0 or len(old) != 24976 or len(old)%8:
        raise ValueError('Expected old one-root factory counterexample')
    raw = bytearray(old)
    desc = len(raw)
    identity = (0, 0, 0, 0, 0, 0, 1, 1, 1)
    raw.extend(struct.pack('>II9f', 0, 0, *identity))
    raw.extend(struct.pack('>II9f', 1, 0, *identity))
    raw.extend(struct.pack('>I', 0x12)+bytes(0x28))
    fields = dict(pointers)
    fields[0x40] = desc
    fields[desc+44+4] = flight_dl
    ordered = sorted(fields.items())
    for i, (at, target) in enumerate(ordered):
        nxt = ordered[i+1][0]//4 if i+1 < len(ordered) else 0xFFFF
        struct.pack_into('>HH', raw, at, nxt, target//4)
    if BASE.BASE.M.chain(raw, 0x40) != fields or len(raw) != 25108:
        raise ValueError('Native wrapper/child relocation graph differs')
    allowed = {0x42, 0x43, max(pointers), max(pointers)+1}
    changed = [i for i, (a,b) in enumerate(zip(old,raw)) if a != b]
    if not set(changed) <= allowed or len(raw)-source.stat().st_size > 16384:
        raise ValueError('Unrelated R7 bytes or incremental budget changed')
    (output/'bomb.bin').write_bytes(raw)
    layout = (output/'baseline-r7/bomb_fx_layout.asm').read_bytes().replace(b'RESOURCE_BYTES(0x6190)', b'RESOURCE_BYTES(0x6214)')
    (output/'bomb_fx_layout.asm').write_bytes(layout)
    report = dict(prior, schema='bomberman-owned-Hero-round-fireball-resource-v8',
        sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw), incremental_bytes=len(raw)-source.stat().st_size,
        original_prefix_and_ITAttrs_preserved=False, old_pointer_targets_preserved=False,
        R7_sha256=prior['sha256'], R7_changed_bytes=changed,
        native_Item_tree=dict(schema='native-disposable-parent-visible-child-v1', descriptor_offset=desc,
            disposable_parent_id=0, visible_child_id=1, sentinel=0x12, visible_child_DL=flight_dl,
            added_descriptor_bytes=132, added_vertex_or_texture_bytes=0,
            native_factory_or_dispatch_accepted=False))
    report['historical_parent_R7_resource']=prior
    report.pop('R6_changed_only_final_chain_link',None)
    (output/'resource.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    return report


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise RuntimeError('Use the existing shared resource lease')
    print(json.dumps(create(a.source,a.output)), flush=True)
