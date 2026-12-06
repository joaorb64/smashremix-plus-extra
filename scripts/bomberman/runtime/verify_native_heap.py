"""Execute actual compiled native animation-size scan/allocation for Bomberman.

Engine allocation/DMA services are explicit bounded traps. The native loops,
file-ID/flag selection, maximum scan, FTData+0x74 assignment and malloc request
execute from the captured ROM. This is CPU evidence, not live gameplay.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
from SSB import N64,SSBtbl
from blitz_mips import CompiledRom,Mips,symbols


class NativeRom(CompiledRom):
    @staticmethod
    def offset(address):
        if 0x80000400<=address<0x80050000:return address-0x7ffff400
        if 0x800C89BC<=address<0x800C8A58:return address-0x80084620
        return CompiledRom.offset(address)


def relocation_size(table,file_id):
    seen=set()
    def visit(resource):
        if resource in seen:return 0
        if not 0<=resource<len(table):raise ValueError('Native scan requested an absent resource')
        seen.add(resource);entry=table[resource];data=entry.data
        length=struct.unpack_from('>I',data,4)[0] if data[:4]==b'vpk0' else len(data)
        if len(entry.idx)%2:raise ValueError('Odd dependency list')
        return ((length+15)&~15)+sum(visit(i[0]) for i in struct.iter_unpack('>H',entry.idx))
    return visit(file_id)


def verify(rom_path,symbol_path):
    rom=NativeRom(rom_path);labels=symbols(symbol_path);table=SSBtbl.fromROM(N64(rom.data))
    rom_sha=hashlib.sha256(rom.data).hexdigest();symbols_sha=hashlib.sha256(Path(symbol_path).read_bytes()).hexdigest()
    metadata=json.loads((Path(rom_path).parent/'build.json').read_text())
    if rom_sha!=metadata['rom_sha256']or symbols_sha!=metadata['symbols_sha256']:
        raise ValueError('Native heap gate requires the matching immutable capture ROM and symbols')
    segment=labels['Character.SEGMENT_SIZE_TABLE'];end=labels['Character.SEGMENT_SIZE_TABLE_END'];count=(end-segment)//12
    if not 0<count<=256 or (end-segment)%12:raise ValueError('Native segment-size table is not bounded')
    bomberman=labels['Character.BOMBERMAN_character_struct'];fighter=rom.fighter_id(bomberman);cpu=Mips(rom)
    # Fail before executing the all-fighter initializer if the owned producer
    # has written a menu row over Character.define_character's count word.
    menu,menu_count_pointer=rom.word(bomberman+0x68),rom.word(bomberman+0x70)
    own_menu_count=rom.word(menu_count_pointer)
    if menu_count_pointer-menu!=15*12 or own_menu_count!=15:
        raise ValueError('Bomberman menu count must describe exactly its15 allocated descriptor rows')
    own_motion_count=rom.word(bomberman+0x6c)
    if not 0<own_motion_count<=512:raise ValueError('Bomberman native motion table is not bounded')
    cpu.map(segment,bytes(end-segment));cpu.map(0x80130D00,bytes(0x400))
    # The installed announcer's match-start hook clears this one-byte history
    # during AllocFighter. Preserve that actual compiled branch and map its
    # explicitly named writable cell rather than skipping the native function.
    history=labels.get('PokemonAnnouncer.dig_match_history')
    if history is not None:cpu.map(history,rom.block(history,1))
    structs=[]
    for i in range(count):
        pointer=rom.word(0x80116E10+i*4);data=rom.block(pointer,0x78);cpu.map(pointer,data);structs.append(pointer)
        cell=struct.unpack_from('>I',data,0x28)[0]
        if not 0x80000000<=cell<0x80800000:raise ValueError('Native fighter main pointer cell is not RAM')
        if cpu.region(cell,4) is None:cpu.map(cell,bytes(4))
        # Native submotion arrays are linked for their actual menu overlay RAM,
        # whose ROM delta differs from the battle/fighter overlay.
        menu,menu_count=struct.unpack_from('>I',data,0x68)[0],struct.unpack_from('>I',data,0x70)[0]
        if 0x80390000<=menu_count<0x80400000:
            off=menu_count-0x80288A20;cpu.map(menu_count,rom.data[off:off+4])
        n=cpu.read(menu_count)
        if n>64:raise ValueError('Native menu count outside expected bounded table')
        if 0x80390000<=menu<0x80400000:
            off=menu-0x80288A20;cpu.map(menu,rom.data[off:off+n*12])
    requested=[];cache={}
    def get_size(c):
        resource=c.r[4]
        if resource not in cache:cache[resource]=relocation_size(table,resource)
        requested.append(resource);c.r[2]=cache[resource]
    cpu.traps[0x800CDF78]=lambda c:None # lbRelocInitSetup: fresh status buffer, no allocations.
    cpu.traps[0x800CDBD0]=get_size
    cpu.run(0x800D6FE0,limit=2000000)
    main,mainmotion,submotion=(cpu.read(segment+fighter*12+i*4) for i in range(3))
    expected_main=expected_sub=0;ids=[]
    for kind,array,n in (('motion',cpu.read(bomberman+0x64),cpu.read(bomberman+0x6c)),
                         ('menu',cpu.read(bomberman+0x68),cpu.read(cpu.read(bomberman+0x70)))):
        maximum=0
        for index in range(n):
            resource=cpu.read(array+index*12);flags=cpu.read(array+index*12+8)
            if resource and not flags&2:
                actual=relocation_size(table,resource);maximum=max(maximum,actual)
                ids.append(dict(kind=kind,index=index,resource=resource,allocated_bytes=actual))
        if kind=='motion':expected_main=maximum
        else:expected_sub=max(expected_main,maximum)
    if (mainmotion,submotion)!=(expected_main,expected_sub):raise ValueError('Native runtime maxima differ from independently enumerated current bindings')
    if main!=relocation_size(table,cpu.read(bomberman)):raise ValueError('Native main/dependency size scan differs')
    allocations=[];next_address=0x81400000
    def malloc(c):
        nonlocal next_address
        size,alignment=c.r[4],c.r[5]
        if not 0<size<=0x1000000 or alignment not in (8,16):raise ValueError('Unexpected native allocation request')
        next_address=(next_address+alignment-1)&-alignment;address=next_address;next_address+=size
        cpu.map(address,bytes(size));allocations.append(dict(bytes=size,alignment=alignment,address=address));c.r[2]=address
    def bzero(c):
        region=cpu.region(c.r[4],c.r[5])
        if region is None:raise ValueError('bzero target was not explicitly allocated')
        block,offset=region;block[offset:offset+c.r[5]]=bytes(c.r[5])
    cpu.traps[0x80004980]=malloc;cpu.traps[0x800315B0]=bzero
    cpu.traps[0x800CDC88]=lambda c:c.r.__setitem__(2,c.r[5]) # DMA/relocate not needed for allocation arithmetic.
    cpu.traps[0x803904E0]=lambda c:None # menu lighting, unrelated to allocation.
    results=[]
    for flags in (2,1,3):
        cpu.r[5]=2;cpu.run(0x800D7194,a0=flags,limit=2000000)
        expected=mainmotion if flags==2 else submotion
        actual=cpu.read(bomberman+0x74)
        if actual!=expected:raise ValueError('Actual FTData.file_anim_size does not fit selected complete bank')
        before=len(allocations);cpu.run(0x800D78B4,a0=fighter)
        if len(allocations)!=before+1 or allocations[-1]['bytes']!=expected or allocations[-1]['alignment']!=16:
            raise ValueError('Actual native animation malloc request differs from computed heap')
        results.append(dict(flags=flags,ftdata_0x74=actual,malloc=allocations[-1]))
    return dict(schema='bomberman-native-allocation-cpu-v1',rom_sha256=rom_sha,fighter_id=hex(fighter),
        symbols_sha256=symbols_sha,capture_identity_verified=True,native_menu_count=own_menu_count,
        fixture_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        native_fighters_scanned=count,native_get_size_requests=len(requested),main_with_dependencies=main,
        complete_motion_heap_bytes=mainmotion,menu_and_motion_heap_bytes=submotion,animation_routes=ids,allocations=results,
        native_functions_executed=['0x800D6FE0','0x800D7194','0x800D78B4'],
        explicit_service_traps=['relocation table/recursive aligned file size','malloc/bzero/DMA','menu lighting'],
        all_motion_and_menu_bindings_accounted=True,live_gameplay_verified=False)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('rom','symbols','output'):ap.add_argument('--'+name,type=Path,required=True)
    ap.add_argument('--candidate-dir',type=Path,help='Optional uninstalled source proposal, compared honestly to actual captured allocation')
    args=ap.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing heavy_resource.py lease for complete compiled allocation scan')
    result=verify(args.rom,args.symbols)
    if args.candidate_dir:
        candidates={p.name:dict(bytes=p.stat().st_size,required_aligned_bytes=(p.stat().st_size+15)&~15,sha256=hashlib.sha256(p.read_bytes()).hexdigest())for p in (args.candidate_dir/'animations').glob('*.bin')}
        if not candidates:raise ValueError('No source proposal clips')
        required=max(r['required_aligned_bytes']for r in candidates.values());result.update(candidate_animation_files=candidates,candidate_required_aligned_bytes=required,candidate_fits_captured_motion_heap=required<=result['complete_motion_heap_bytes'],candidate_fits_captured_menu_heap=required<=result['menu_and_motion_heap_bytes'],candidate_not_assumed_installed=True)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(fighter_id=result['fighter_id'],motion_heap=result['complete_motion_heap_bytes'],menu_heap=result['menu_and_motion_heap_bytes'])))
