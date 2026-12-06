"""Bounded source/data audit for the Bomberman runtime draft; no ROM build.

Checks native field-store evidence from the local ROM and independently reads
the generated Item as the repository's general model reader would. Does not
execute our unassembled callbacks, native collision geometry or live gameplay.
"""
from pathlib import Path
import hashlib
import json
import struct
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as M
from scripts.bomberman.runtime.build_bomb import create


def audit():
    out=ROOT/'artifacts/bomberman/runtime-draft'
    report=create(out,ROOT/'smashremix/roms/original.z64')
    f=M.load_object(str(out/'bomb.bin'),attr_int_head=0x40,attr_ext_head=0x3FFFC,attr_offset=0x40)
    joints=f.details['hi']['joints']
    assert len(joints)==1 and joints[0].parent is None
    geo,_=M.decode_model(f,joints,{},[(0,joints[0].dl)])
    assert len(geo.tris)==report['triangle_count']==174
    points=[corner[1] for t in geo.tris for corner in t.corners]
    bounds=[[min(float(v[k]) for v in points),max(float(v[k]) for v in points)] for k in range(3)]
    assert bounds[0]==[-29.0,29.0] and bounds[1]==[-30.0,60.0] and bounds[2]==[-29.0,29.0],bounds
    assert all(len(t.corners)==3 and all(c[0]==0 for c in t.corners) for t in geo.tris)
    assert all(t.material[0]=='prim' for t in geo.tris)
    data=(out/'bomb.bin').read_bytes()
    fields=M.chain(data,0x40)
    assert len(fields)==report['relocations'] and all(0<=t<len(data) for t in fields.values())
    assert struct.unpack_from('>hhhhH',data,0x40+0x2A)==(60,0,-30,30,440)
    assert data[0x44:0x50]==bytes(12) # no inherited material or animation pointers
    # Compile-independent ABI evidence: actual native constructor SW locations.
    native=(ROOT/'smashremix/roms/original.z64').read_bytes()
    stores=[]
    for pos in range(0xE8BB4,0xE8BB4+0x900,4):
        word=struct.unpack_from('>I',native,pos)[0]
        if word>>26==43 and (word>>21&31)==16:
            stores.append((pos+0x800855C0,word&65535))
    for field in (0x2D4,0x378,0x37C,0x380,0x384,0x388,0x38C,0x390,0x394,0x398):
        assert any(off==field for _,off in stores),hex(field)
    source=ROOT/'scripts/bomberman/runtime/BombermanSpecial.asm'
    text=source.read_text(encoding='utf-8')
    for name,slot in [('ThrowGround','DF'),('ThrowAir','E0'),('JetGround','E1'),('JetAir','E2'),('DropGround','E3'),('DropAir','E4'),('KickGround','E5')]:
        block=text.split('scope Bomberman'+name+' {',1)[1].split('\n}',1)[0]
        for label in ('initial_','main_','physics_','collision_'):
            assert 'scope '+label+':' in block
        assert 'lli a1, 0x'+slot in block
    # Descriptor validation is called before the scanner reads ownership.
    scanner=text.split('scope release_: {',1)[1].split('\n}\nItem.add_item',1)[0]
    assert scanner.index('jal eligible_')<scanner.index('lw t1, 8(t0)')
    # No native Link fixed-file helpers may leak into our Item state machine.
    for forbidden in ('0x801859C0','0x80185FD8','0x80186368','0x801863AC','0x801864E8','0x80186524'):
        assert forbidden not in text
    # No allocation or particle family is repeated from blast_main.
    blast=text.split('scope blast_main_: {',1)[1].split('\n    }',1)[0]
    assert 'jal eligible_' in blast and '0x2C0' in blast
    assert 'jal explode_' not in blast and '0x801005C8' not in blast
    result=dict(schema='bomberman-runtime-draft-audit-v1',result='pass',
                source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),bomb=report,
                decoded_triangles=len(geo.tris),decoded_bounds=bounds,
                native_constructor_field_offsets=[hex(x) for x in (0x2D4,0x378,0x37C,0x398)],
                wrapper_count=7,
                limitations=['source callbacks not assembled or executed',
                            'full native map/item scheduler not executed',
                            'prop visual review pending','live gameplay pending'])
    (out/'draft-audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':audit()
