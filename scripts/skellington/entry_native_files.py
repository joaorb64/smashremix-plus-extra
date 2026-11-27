"""Run captured native recursive GetFileSize/load/relocation and FTData binding.

Only DMA/decompression and the general allocator are bounded services. Native
size traversal, resource dependency resolution, pointer relocation and status
lookup execute. The allocator maps exactly the real request, so an overrun is
a fault rather than extra hidden fixture capacity. No ROM mutation/emulator.
"""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from SSB import N64,SSBtbl,fetch,NALE,NALEnum
from scripts.skellington import entrance_study as base
from scripts.skellington.entry_mips import EntryMips
from scripts.skellington.probe_entry_placement import MatrixRom
from test_skellington_humanoid_runtime import symbols


class FileRom(MatrixRom):
    @staticmethod
    def offset(a):
        if 0x800CD000<=a<0x800CE100:return a-0x80084620
        return MatrixRom.offset(a)


def recursive_size(table,file_id):
    seen=set()
    def visit(i):
        if i in seen:return 0
        seen.add(i);e=table[i];size=struct.unpack_from('>I',e.data,4)[0]if e.data[:4]==b'vpk0'else len(e.data)
        return ((size+15)&~15)+sum(visit(v[0])for v in struct.iter_unpack('>H',e.idx))
    return visit(file_id),seen


def run(a):
    rom=FileRom(a.rom);labels=symbols(a.symbols);char=a.character.upper();structure=labels[f'Character.{char}_character_struct'];own=rom.fighter_id(structure)
    n64=N64(rom.data);table=SSBtbl.fromROM(n64);table_lo=fetch(n64,NALE[0][1][0]);count=n64.getASMvalue(NALEnum[0][0],NALEnum[0][1]);table_hi=table_lo+(count+1)*12
    descriptors=[struct.unpack_from('>I4H',rom.data,table_lo+i*12)for i in range(count)]
    streams={table_hi+(r[0]&0x7FFFFFFF):i for i,r in enumerate(descriptors)}
    c=EntryMips(rom);c.map(0x800D6000,bytes(0x1000));c.map(0x80040000,bytes(0x10000));c.map(0x80130000,bytes(0x3000));c.map(structure,rom.block(structure,0x78))
    # Remix's real native-load hook clears its named boot-DMA-backed extended
    # file table. Preserve the exact captured initial bytes and symbol extent;
    # this is writable metadata, not extra capacity for the requested heap.
    moved_table=labels['file_table'];heap_cell=labels['custom_heap_address']
    if heap_cell-moved_table!=0x800:raise ValueError('Review changed native extended file-table extent')
    c.map(moved_table,rom.block(moved_table,heap_cell-moved_table+4))
    SETUP,STATUS=0x81002000,0x81003000;c.map(SETUP,bytes(64));c.map(STATUS,bytes(0x1000))
    for i,v in enumerate((table_lo,count,0,0,STATUS,512,0,0)):c.write(SETUP+i*4,v)
    c.run(0x800CDF78,a0=SETUP)
    dma=[];decompress=[];allocations=[]
    def copy_to(cpu,address,data):
        match=cpu.region(address,len(data))
        if match is None:raise ValueError(f'Native DMA/decoder wrote beyond exact allocation: {address:#x}+{len(data)}')
        block,offset=match;block[offset:offset+len(data)]=data
    def transfer(cpu):
        source,dest,size=cpu.r[4:7]
        if source+size>len(rom.data):raise ValueError('Native DMA reads outside immutable ROM')
        copy_to(cpu,dest,rom.data[source:source+size]);dma.append(dict(rom=source,ram=dest,bytes=size))
    def decode(cpu):
        source,dest=cpu.r[4:6]
        if source not in streams:raise ValueError('Native decoder did not request an actual captured resource start')
        i=streams[source];data=bytes(table[i].extract('data'));copy_to(cpu,dest,data);decompress.append(dict(file=i,ram=dest,bytes=len(data)))
    next_heap=0x81400000
    def malloc(cpu):
        nonlocal next_heap
        size,alignment=cpu.r[4:6]
        if alignment!=16 or not 0<size<=0x800000:raise ValueError('Unexpected native file-heap allocation')
        address=(next_heap+15)&~15;next_heap=address+size;c.map(address,bytes(size));allocations.append(dict(ram=address,bytes=size,alignment=alignment));cpu.r[2]=address
    c.traps[0x80002CA0]=transfer;c.traps[0x80003690]=decode;c.traps[0x80004980]=malloc
    # Particle-bank APIs are unrelated to resource residency; leave their real
    # decision/arguments in the native FTData loader and bound only allocation.
    c.traps[0x801159F8]=lambda cpu:cpu.r.__setitem__(2,0)
    c.traps[0x801159B0]=lambda cpu:cpu.r.__setitem__(2,0)
    pointer_cells=[]
    for field in (0x28,0x2C,0x30,0x34,0x3C,0x40,0x44,0x48,0x5C):
        pointer=c.read(structure+field)
        if pointer:
            if c.region(pointer,4)is None:c.map(pointer,bytes(4))
            pointer_cells.append(pointer)
    main=rom.word(structure);expected,dependencies=recursive_size(table,main)
    # Real GetFileSize, NOT a precomputed-size service, then real caller malloc.
    c.run(0x800CDBD0,a0=main,limit=1000000)
    if c.r[2]!=expected:raise ValueError(f'Actual native recursive size differs: {c.r[2]} vs {expected}')
    c.run(0x800D7694,a0=own,limit=2000000)
    if len(allocations)!=1 or allocations[0]['bytes']!=expected:raise ValueError('Native main allocation request does not fit complete actual dependency graph')
    c.run(0x800D7710,a0=own,limit=2000000)
    main_pointer=c.read(c.read(structure+0x28));heap=allocations[0];end=c.read(0x800D6348)
    if main_pointer!=heap['ram'] or not heap['ram']<=end<=heap['ram']+heap['bytes']:raise ValueError('Real native relocation exceeded requested heap')
    rows=[]
    for index in range(9):
        file=rom.word(structure+index*4)
        if not file:continue
        c.run(0x800CD678,a0=file)
        if not c.r[2]:raise ValueError(f'Native status lookup missing required File{index+1}: {file}')
        if index==4:bound=c.read(structure+0x38)
        else:bound=c.read(c.read(structure+0x28+index*4))
        if bound!=c.r[2]:raise ValueError(f'Actual FTData File{index+1} binding differs from real native status lookup')
        rows.append(dict(slot=index+1,file_id=file,pointer=bound))
    hill=next((r for r in rows if r['slot']==6),None)
    if a.require_entry:
        if hill is None or hill['file_id']not in dependencies:raise ValueError('Owned hill is not resident in real main dependency graph')
        if bytes(table[hill['file_id']].extract('data'))!=(a.package/'entry_hill.bin').read_bytes():raise ValueError('Captured File6 resource differs from matched source')
        if c.read(hill['pointer'])!=0x48494C32 or c.read(hill['pointer']+8)!=hill['pointer']+64:raise ValueError('Native relocated hill header/table pointer differs')
        for t in range(61):
            if c.read(hill['pointer']+64+t*4)!=hill['pointer']+3328+t*4112:raise ValueError('Actual native hill pose relocation differs')
    result=dict(schema='skellington-real-native-file-capacity-reference-v1',pass_all=True,rom_sha256=base.sha(a.rom),symbols_sha256=base.sha(a.symbols),fighter_id=hex(own),character=char,
        helper_sha256=base.sha(Path(__file__)),actual_native_functions=['0x800CDF78','0x800CDBD0','0x800D7694','0x800D7710','0x800CD678'],
        actual_recursive_dependency_size=expected,unique_resident_files=len(dependencies),requested_allocations=allocations,real_native_heap_end=end,allocated_end=heap['ram']+heap['bytes'],
        native_file_bindings=rows,all_native_resource_pointer_fields_exact=True,actual_hill_required=a.require_entry,dma_transfers=len(dma),bounded_vpk_decompressions=decompress,
        actual_native_size_and_pointer_relocation_executed=True,no_extra_unrequested_heap_capacity=True,
        captured_writable_metadata=dict(file_table=moved_table,bytes=heap_cell-moved_table,custom_heap_address_cell=heap_cell,original_boot_dma_bytes_retained=True),
        explicit_boundaries=['DMA copies actual immutable ROM bytes; VPK decompression uses exact captured resource stream via existing locked decoder',
            'General allocator supplies exactly the real native requested block; full scene global-memory competition/live GPU remain manual',
            'Particle bank allocation is unrelated and bounded; no character ID is inferred from source constants'])
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('rom','symbols','output'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--character',default='SKELLINGTON');p.add_argument('--require-entry',action='store_true');p.add_argument('--package',type=Path,default=ROOT/'extra_characters/Skellington');a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing heavy-resource lease')
    try:run(a)
    except BaseException:
        a.output.parent.mkdir(parents=True,exist_ok=True);a.output.with_suffix('.exception.txt').write_text(traceback.format_exc());raise
