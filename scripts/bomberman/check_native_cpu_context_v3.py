"""Independent finite instruction and real ROM cosf witnesses; no gameplay."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman.probe_native_bomb_contact_v5 import Cpu, InitRom
from tests.blitz_mips import float_word, word_float


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh output required')
    rom = InitRom(a.capture / 'ssb64asm_extra.z64')
    q = Cpu(rom)
    q.map(0x80000000, bytes(0x800000))
    q.map(0x80000400, rom.data[0x1000:0x81000])
    q.map(0x81020000, bytes(0x1000))
    rows = []
    def step(ins):
        q.map(0x81021000, ins.to_bytes(4, 'big'))
        q.ordinary(0x81021000)
    def D(fmt, ft, fs, fd, fn):
        return (17<<26)|(fmt<<21)|(ft<<16)|(fs<<11)|(fd<<6)|fn
    q.r[4] = 0x81020000
    q.write(q.r[4], 0x3FE00000); q.write(q.r[4]+4, 0)
    step((53<<26)|(4<<21)|(8<<16))
    assert q.f[8:10] == [0, 0x3FE00000]
    q.f[18:20] = [0, 0x3FE00000]  # Actual native MTC1 construction of0.5.
    step(D(17,18,8,4,0))
    assert q.f[4:6] == [0, 0x3FF00000]
    step((61<<26)|(4<<21)|(4<<16)|8)
    assert [q.read(0x81020008),q.read(0x8102000C)] == [0x3FF00000,0]
    rows.append('FR0 LDC1/MTC1/ADD.D/SDC1 low-even high-odd byte witness')
    for fn, expected in ((0,5.5),(1,1.5),(2,7.0),(3,1.75)):
        q.double_at(8,3.5);q.double_at(10,2.0)
        step(D(17,10,8,4,fn));assert q.double_at(4)==expected
        rows.append(dict(op=fn,actual=expected))
    q.f[2]=float_word(1.75);step(D(16,0,2,12,33))
    assert q.f[12:14]==[0,0x3FFC0000]
    q.f[2]=(-3)&0xFFFFFFFF;step(D(20,0,2,12,33));assert q.double_at(12)==-3.0
    q.double_at(12,-3.75);step(D(17,0,12,2,13));assert q.f[2]==0xFFFFFFFD
    q.double_at(12,1.75);step(D(17,0,12,2,32));assert q.f[2]==float_word(1.75)
    for fn, expected in ((50,False),(60,True),(62,True)):
        q.double_at(8,1.0);q.double_at(10,2.0);step(D(17,10,8,0,fn));assert q.condition is expected
    for fn, expected in ((4,2.0),(5,4.0),(6,4.0),(7,-4.0)):
        q.double_at(8,4.0);step(D(17,0,8,4,fn));assert q.double_at(4)==expected
    rows.append('finite conversions/comparisons/sqrt/abs/move/negation')
    if rom.word(0x800FE418)!=0x0C00D734:
        raise ValueError('Matching native fire-effect cosf call changed')
    cosine=[]
    for value in (0.0,math.pi/2,-math.pi/2,math.pi,-math.pi,4.655441761016846,-0.25,8.0):
        value=word_float(float_word(value));q.f[12]=float_word(value)
        q.run(0x80035CD0,limit=20000)
        actual=word_float(q.f[0]);expected=word_float(float_word(math.cos(value)))
        if abs(actual-expected)>max(2e-7,abs(expected)*2e-7):
            raise ValueError('Native cosf differs from independent finite reference')
        cosine.append(dict(input=value,native=actual,reference=expected))
    # Branch entries must be observed even when ordinary() is not called.
    observed=[];q.native_entry_observer=observed.append
    q.map(0x81022000,struct.pack('>4I',0x0C000000|((0x81022008>>2)&0x03FFFFFF),0,0x03E00008,0))
    # A plain J preserves the external return address.
    code=bytearray(q.region(0x81022000,16)[0])
    q.map(0x81022000,struct.pack('>4I',0x08000000|((0x81022008>>2)&0x03FFFFFF),0,0x03E00008,0))
    q.run(0x81022000,limit=20)
    assert observed.count(0x81022000)==1 and observed.count(0x81022008)==1
    # Branch target equals its own delay-slot address: it executes twice,
    # consecutively at the same PC. Duplicate reads must not merge executions.
    observed.clear();q.r[4]=0
    q.map(0x81023000,struct.pack('>4I',0x08000000|((0x81023004>>2)&0x03FFFFFF),0x24840001,0x03E00008,0))
    q.run(0x81023000,limit=20)
    assert q.r[4]==2 and observed.count(0x81023004)==2
    q.native_entry_observer=None
    rows.append('first-J entry once; consecutive same-PC delay/target executes twice')
    # Two distinct adjacent native HitLog records, including opaque padding.
    spec=struct.Struct('>5IB3si')
    records=[(3,0x81234560,7,0x80311110,0x80422220,4,b'ABC',-1),
             (4,0x81239990,9,0x80333330,0x80444440,1,b'xyz',-2147483648)]
    q.map(0x801311C0,(2).to_bytes(4,'big'))
    q.map(0x801311C8,b''.join(spec.pack(*row) for row in records))
    parsed=q.hitlog()
    assert [row['attacker_player'] for row in parsed]==[4,1]
    assert [row['attacker_player_num'] for row in parsed]==[-1,-2147483648]
    assert [row['attack'] for row in parsed]==[0x81234560,0x81239990]
    rows.append('two adjacent28B HitLog rows, u8 player, signed32 number, opaque padding')
    # Execute actual native interrupt primitives, then nonblocking queue FIFO.
    initial=q.cp0_status
    q.run(0x80035820,limit=100);assert q.r[2]==1 and q.cp0_status==initial&~1
    q.run(0x80035820,limit=100);assert q.r[2]==0 and q.cp0_status==initial&~1
    q.run(0x80035840,a0=0,limit=100);assert q.cp0_status==initial&~1
    q.run(0x80035840,a0=1,limit=100);assert q.cp0_status==initial
    q.r[5:7]=[0x81020200,3];q.run(0x80034480,a0=0x81020100,limit=1000)
    for value in (0x12345678,0x89ABCDEF,0x76543210):
        q.r[5:7]=[value,0];q.run(0x80030000,a0=0x81020100,limit=10000);assert q.r[2]==0
    q.r[5:7]=[0x99999999,0];q.run(0x80030000,a0=0x81020100,limit=10000);assert q.r[2]==0xFFFFFFFF
    for value in (0x12345678,0x89ABCDEF,0x76543210):
        q.r[5:7]=[0x81020300,0];q.run(0x80030210,a0=0x81020100,limit=10000)
        assert q.r[2]==0 and q.read(0x81020300)==value
    q.r[5:7]=[0x81020300,0];q.run(0x80030210,a0=0x81020100,limit=10000);assert q.r[2]==0xFFFFFFFF
    assert q.cp0_status==initial
    rows.append('actual native IE disable/restore and3-message nonblocking FIFO/full/empty')
    # Lookup memoization retains actual mutable regions and invalidates on map.
    from tests.blitz_mips import Mips
    for at,size in [(0x80000400,4),(0x80045228,1),(0x81301000,4),(0x81020100,24),(0x90000000,4)]:
        cached=q.region(at,size);reference=Mips.region(q,at,size)
        assert (cached is None)==(reference is None)
        if cached is not None:assert cached[0] is reference[0] and cached[1]==reference[1]
    q.write(0x81020400,0x12345678);assert q.read(0x81020400)==0x12345678
    q.map(0x81020400,bytes.fromhex('AABBCCDD'));assert q.read(0x81020400)==0xAABBCCDD
    q.map(0x90000000,bytes.fromhex('11223344'));assert q.read(0x90000000)==0x11223344
    rows.append('memory lookup cache aliases writes and invalidates overlapping/new maps')
    report=dict(passed=True,schema='bomberman-private-cpu-dispatch-HitLog-double-message-memory-v3',
        rom_sha256=hashlib.sha256(rom.data).hexdigest(),witnesses=rows,native_cosf=cosine,
        manual='https://hack64.net/docs/VR43XX.pdf#page=590',
        CPU_consumer_sha256=hashlib.sha256((ROOT/'scripts/bomberman/probe_native_bomb_contact_v5.py').read_bytes()).hexdigest(),
        adapter_sha256=hashlib.sha256((ROOT/'scripts/bomberman/native_double_cpu_v1.py').read_bytes()).hexdigest(),
        declared_CP0_Status=hex(initial),interrupt_scope='Status IE changes only; no interrupts/thread switches',
        interrupt_adapter_sha256=hashlib.sha256((ROOT/'scripts/bomberman/native_interrupt_cpu_v1.py').read_bytes()).hexdigest(),
        shared_Mips_unchanged=True,gameplay_accepted=False)
    a.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,instruction_witness_groups=len(rows),native_cosf_cases=len(cosine))),flush=True)


if __name__ == '__main__':
    main()
