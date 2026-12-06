"""Generate Bomberman's own untextured sphere/fuse Item resource (no Blender).

Only the primitive prop is authored here; the fighter uses the supplied mesh.
The native ITAttributes packed-layout template comes from the user's local
Smash64 Link Main resource. Model pointers, geometry and map bounds are owned.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from SSB import N64, SSBtbl
import gbi_writer as G
import model_files as M

FOOTER = 0x40
RADIUS = 30


def create(output: Path, rom: Path) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    table = SSBtbl.fromROM(N64(rom.read_bytes()))
    donor = table[0xE1].extract('data')
    footer = bytearray(donor[0x40:0x88])
    if len(footer) != 0x48:
        raise ValueError('Missing native ITAttributes layout')
    # Clear all source model/material/animation pointers; install own DObj tree.
    footer[:0x10] = bytes(0x10)
    struct.pack_into('>I', footer, 0x10, 0x18000000)  # opaque, normal tree, light
    # Two hitbox offsets, hurtbox offset/size =zero; runtime disables hurtbox.
    footer[0x14:0x2A] = bytes(0x16)
    struct.pack_into('>hhhhH', footer, 0x2A, 60, 0, -RADIUS, RADIUS, 440)
    blob = G.Blob(0)
    blob.add(bytes(FOOTER) + footer)
    # DObjDesc root, identity pose; no MObj means per-vertex unlit colors.
    desc = blob.add(struct.pack('>II9f', 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1), 8)
    blob.add(struct.pack('>I', 0x12) + bytes(0x28), 4)
    blob.ptr(FOOTER, desc)
    # Disable lighting/texture and use shade color in both cycles.
    dl = G.DLWriter(blob, G.g(0xE7000000))
    dl.raw(G.g(0xE200001C, 0xC4112078))
    dl.raw(G.g(0xD9FDFFFF, 0))
    dl.raw(G.g(0xD7000000, 0))
    dl.raw(G.g(0xFA000000, 0xFFFFFFFF))
    dl.raw(G.g(0xFC327E05, 0xFF17FDFF))  # same prim*shade as repo material writer
    faces = []
    nlon, nlat = 12, 7

    def point(i, j):
        t = math.pi * i / nlat
        p = 2 * math.pi * j / nlon
        return (RADIUS * math.sin(t) * math.cos(p),
                RADIUS * math.cos(t), RADIUS * math.sin(t) * math.sin(p))

    def shade(v):
        # Restrained baked highlight preserves a black sphere at native size.
        light = max(0, (-.25*v[0] + .65*v[1] + .7*v[2]) / RADIUS)
        c = (18 + 46 * light) / 255
        return (c, c, min(1, c*1.08), 1)

    for i in range(nlat):
        for j in range(nlon):
            a, b, c, d = point(i,j), point(i+1,j), point(i+1,j+1), point(i,j+1)
            if i:
                faces.append(((a,b,d), None))
            if i < nlat-1:
                faces.append(((d,b,c), None))
    # Short tan fuse with a small orange/yellow ember; no extra moving effect.
    for y0,y1,r,color in [(28,51,3,(.78,.65,.38,1)),
                         (51,60,4,(1,.46,.03,1))]:
        for j in range(6):
            t0,t1 = 2*math.pi*j/6, 2*math.pi*(j+1)/6
            a=(r*math.cos(t0),y0,r*math.sin(t0))
            b=(r*math.cos(t1),y0,r*math.sin(t1))
            c=(r*math.cos(t1),y1,r*math.sin(t1))
            d=(r*math.cos(t0),y1,r*math.sin(t0))
            faces.extend([((a,b,c),color),((a,c,d),color)])
            if y1==60:
                faces.append((((0,y1,0),d,c),(1,.84,.12,1)))
    # One batch <=30 unique vertices. Flat prop topology stays simple and cheap.
    for start in range(0,len(faces),10):
        batch=faces[start:start+10]
        verts=[]
        for tri,col in batch:
            for p in tri:
                verts.append(G.vertex(p,(0,0,1),(0,0),rgba=col or shade(p)))
        dl.vtx(verts,0)
        dl.tris([(i*3,i*3+1,i*3+2) for i in range(len(batch))])
    dlptr=dl.finish()
    blob.ptr(desc+4,dlptr)
    fields=sorted(blob.ptrs)
    raw=bytearray(blob.b)
    for i,(field,target) in enumerate(fields):
        if field%4 or target%4:
            raise ValueError('Unaligned relocation')
        nxt=fields[i+1][0]//4 if i+1<len(fields) else 0xFFFF
        struct.pack_into('>HH',raw,field,nxt,target//4)
    head=fields[0][0]
    parsed=M.chain(raw,head)
    if parsed != dict(fields):
        raise ValueError('Generated relocation chain differs')
    (output/'bomb.bin').write_bytes(raw)
    (output/'bomb_reqlist.txt').write_text('END OF REQ LIST\n',encoding='utf-8')
    report=dict(schema='bomberman-bomb-v1',bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
                internal_head=f'{head:04X}',external_head='3FFFC',footer=f'{FOOTER:04X}',
                triangle_count=len(faces),radius=RADIUS,descriptor=desc,
                relocations=len(fields),native_layout_resource='Link Main0xE1 @0x40',
                native_layout_sha256=hashlib.sha256(donor[0x40:0x88]).hexdigest(),
                config_files_entry=['bomb',f'{head:04X}','3FFFC'],
                rendering='opaque vertex colors; single DObj identity; no external textures',
                pending=['compiled render pointer audit','visual prop review','live gameplay'])
    (output/'bomb-report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return report


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,default=ROOT/'artifacts/bomberman/runtime-draft')
    ap.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64')
    args=ap.parse_args()
    print(json.dumps(create(args.output,args.rom),indent=2))
