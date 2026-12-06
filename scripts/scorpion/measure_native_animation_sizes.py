"""Save the actual matching native all-fighter size scan, never a stale seed.

Runs only through the coordinator's existing heavy lease. File-size/dependency
calculation and fresh relocation setup are explicit services, as in the existing
Scorpion allocation verifier; the compiled native scan/order/table stores run.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from tests.blitz_mips import Mips,symbols
from tests.test_css_preview_runtime import CssRom
from tests.css_native_files import compiled_file_table
from scripts.scorpion.native_spear_capture import sha,validate_capture
from scripts.scorpion.verify_motion_heap import relocation_size


class ScanRom(CssRom):
    def offset(self,address):
        if 0x800C89BC<=address<0x800C8A58:
            return address-0x80084620
        return super().offset(address)


def measure(rom_path,symbol_path):
    rom=ScanRom(rom_path);labels=symbols(symbol_path);table=compiled_file_table(rom)
    start,end=labels['Character.SEGMENT_SIZE_TABLE'],labels['Character.SEGMENT_SIZE_TABLE_END']
    if end<=start or (end-start)%12 or not 12<=(end-start)//12<=256:
        raise ValueError('Invalid actual compiled fighter-size table extent')
    count=(end-start)//12;cpu=Mips(rom)
    cpu.map(start,bytes(end-start));cpu.map(0x80130D00,bytes(0x400))
    for fighter in range(count):
        pointer=rom.word(0x80116E10+fighter*4);data=rom.block(pointer,0x78)
        if len(data)!=0x78:raise ValueError('Truncated actual FTData')
        cpu.map(pointer,data);cell=struct.unpack_from('>I',data,0x28)[0]
        if not 0x80000000<=cell<0x80800000:raise ValueError('Invalid actual Main pointer cell')
        if cpu.region(cell,4) is None:cpu.map(cell,bytes(4))
        menu,menu_count=struct.unpack_from('>I',data,0x68)[0],struct.unpack_from('>I',data,0x70)[0]
        if 0x80390000<=menu_count<0x80400000:
            at=menu_count-0x80288A20;cpu.map(menu_count,rom.data[at:at+4])
        n=cpu.read(menu_count)
        if n>64:raise ValueError('Actual menu count exceeds bounded native inventory')
        if 0x80390000<=menu<0x80400000:
            at=menu-0x80288A20;cpu.map(menu,rom.data[at:at+n*12])
    requests=[];cache={}
    def get_size(c):
        resource=c.r[4]
        if resource not in cache:cache[resource]=relocation_size(table,resource)
        requests.append(resource);c.r[2]=cache[resource]
    cpu.traps[0x800CDF78]=lambda c:None
    cpu.traps[0x800CDBD0]=get_size
    cpu.run(0x800D6FE0,limit=2000000)
    raw=b''.join(cpu.read(at).to_bytes(4,'big')for at in range(start,end,4))
    rows=[]
    for fighter in range(count):
        pointer=rom.word(0x80116E10+fighter*4)
        main=relocation_size(table,cpu.read(pointer));maximum=0
        for kind,array,n in (('motion',cpu.read(pointer+0x64),cpu.read(pointer+0x6C)),
                             ('menu',cpu.read(pointer+0x68),cpu.read(cpu.read(pointer+0x70)))):
            for i in range(n):
                resource,flags=cpu.read(array+i*12),cpu.read(array+i*12+8)
                if resource and not flags&2:maximum=max(maximum,relocation_size(table,resource))
            expected=main if kind=='motion' else None
            at=start+fighter*12+(4 if kind=='motion' else 8)
            if cpu.read(at)!=maximum:raise ValueError(f'Actual native {kind} maximum differs for fighter{fighter}')
            if kind=='motion':motion=maximum
        if cpu.read(start+fighter*12)!=main:raise ValueError('Actual native Main dependency size differs')
        rows.append(dict(fighter=fighter,Main=main,motion=motion,menu_and_motion=maximum))
    return dict(schema='scorpion-native-animation-size-table-v1',pass_all=True,
        rom_sha256=sha(rom_path),symbols_sha256=sha(symbol_path),fighter_count=count,
        segment_begin=start,segment_end=end,native_size_table_hex=raw.hex(),
        native_size_table_sha256=hashlib.sha256(raw).hexdigest(),rows=rows,
        native_function='0x800D6FE0',actual_native_get_size_requests=len(requests),
        services=['fresh relocation setup','exact recursive aligned File dependency size'],
        actual_allocation_or_match_or_GPU_acceptance=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in('capture','rom','symbols','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing heavy lease required')
    if a.output.exists():raise FileExistsError('Preserve prior native scan')
    validate_capture(a.capture,a.rom,a.symbols)
    report=measure(a.rom,a.symbols);a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(pass_all=True,fighters=report['fighter_count'],output=str(a.output))))


if __name__=='__main__':main()
