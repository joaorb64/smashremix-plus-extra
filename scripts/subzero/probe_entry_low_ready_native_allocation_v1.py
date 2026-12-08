"""Actual FT roster sizing and guarded allocation REQUESTS on private entry102.

Native FT initializer/allocation branches execute. Recursive File sizes and
malloc/bzero/DMA/menu-lighting are declared services. The synthetic allocator
is not an8MiB reserve, cold File residency, parser/AObj or actor proof.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from tests.blitz_mips import CompiledRom,Mips
from scripts.subzero.compiled_entry_low_ready_private_v1 import CapturedEntryLowReady102
from scripts.subzero import entry_low_ready_private_contract_v1 as Q
C=Q.C
from scripts.bomberman.runtime.verify_native_heap import relocation_size


class SizingRom(CompiledRom):
    @staticmethod
    def offset(address):
        if 0x80000400<=address<0x8003FAD0:
            return address-0x7FFFF400
        if 0x800C89BC<=address<0x800C8A58:
            return address-0x80084620
        if 0x803903E0<=address<0x803929D0:
            return address-0x80288A20
        return CompiledRom.offset(address)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--baseline-capture',type=Path,required=True)
    parser.add_argument('--compiled-reader',type=Path,required=True)
    args=parser.parse_args()
    capture,output=args.capture.resolve(),args.output.resolve()
    if (os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1' or output.exists()
            or not output.is_relative_to(capture.parent) or output.is_relative_to(capture)):
        raise ValueError('Existing sole lease and fresh sibling receipt required')
    result=dict(schema='subzero-private102-entry-native-FT-size-allocation-requests-v1',passed=False,
        actual8Mi_reserve_File_residency_parser_AObj_actor_RSP_GPU_or_public_accepted=False)
    failure=None;cpu=None;view=None;protected={}
    try:
        view=CapturedEntryLowReady102(capture,args.baseline_capture)
        reader=C.read(args.compiled_reader)
        if (reader['schema']!='subzero-entry-low-ready-private102-compiled-resource-binding-reader-v1'
                or reader['passed']is not True or reader['build_sha256']!=C.sha(capture/'build.json')
                or reader['ROM_sha256']!=view.build['rom_sha256']
                or reader['symbols_sha256']!=view.build['symbols_sha256']
                or reader['source102_manifest_sha256']!=view.build['source_manifest_sha256']):
            raise ValueError('Actual matching typed102 compiled readback required')
        module=sys.modules[CapturedEntryLowReady102.__module__]
        protected={str(path.resolve()):C.sha(path)for path in (
            Path(__file__),Path(module.__file__),Path(Q.__file__),Path(Q.P.__file__),
            ROOT/'tests/blitz_mips.py',ROOT/'scripts/bomberman/runtime/verify_native_heap.py',
            args.compiled_reader,capture/'build.json',view.rom_path,view.symbol_path)}
        rom,labels,table=SizingRom(view.rom_path),view.labels,view.table
        segment,end=labels['Character.SEGMENT_SIZE_TABLE'],labels['Character.SEGMENT_SIZE_TABLE_END']
        if end<=segment or (end-segment)%12:
            raise ValueError('Actual native size-table extent is invalid')
        count=(end-segment)//12
        if not 0<count<=256 or not 0<=view.fighter_id<count:
            raise ValueError('Actual roster/owned index is not bounded')
        cpu=Mips(rom)
        poison=bytes.fromhex('D3D3D3D3')
        cpu.map(segment,poison*3*count)
        # Pinned US initialized extents: no ROM bytes masquerade as BSS and no
        # blanket live-RAM seed. This is a size-only context, not scene startup.
        bss=[('SYS',0x8003FAD0,0x800A1980),('SC',0x800A44D0,0x800C7840),
             ('ovl0',0x800D62B0,0x800D6490),('ovl2',0x80130D40,0x80131B00),
             ('battle',0x8018CF80,0x8018D0C0)]
        for name,begin,finish in bss:
            cpu.map(begin,bytes(finish-begin))
        history=labels.get('PokemonAnnouncer.dig_match_history')
        if history is not None:
            cpu.map(history,rom.block(history,1))
        own=view.struct
        for index in range(count):
            pointer=rom.word(0x80116E10+index*4)
            if not 0x80000000<=pointer<0x80800000:
                raise ValueError('Absent native fighter data in declared roster')
            data=rom.block(pointer,0x78)
            if len(data)!=0x78:
                raise ValueError('Truncated native fighter struct')
            cpu.map(pointer,data)
            cell=struct.unpack_from('>I',data,0x28)[0]
            if not 0x80000000<=cell<0x80800000:
                raise ValueError('Native main publication cell is not RAM')
            if cpu.region(cell,4) is None:
                cpu.map(cell,bytes(4))
            menu,menu_count_ptr=struct.unpack_from('>I',data,0x68)[0],struct.unpack_from('>I',data,0x70)[0]
            if 0x80390000<=menu_count_ptr<0x80400000:
                if not 0x803903E0<=menu_count_ptr<=0x803929D0-4:
                    raise ValueError('Menu count is outside proven initialized menu data')
                cpu.map(menu_count_ptr,rom.block(menu_count_ptr,4))
            n=cpu.read(menu_count_ptr)
            if not 0<=n<=64:
                raise ValueError('Actual menu count is outside bounded ABI')
            if 0x80390000<=menu<0x80400000:
                if not 0x803903E0<=menu<=0x803929D0-n*12:
                    raise ValueError('Menu rows are outside proven initialized menu data')
                cpu.map(menu,rom.block(menu,n*12))
        requested,cache,services=[],{},[]
        def get_size(c):
            resource=c.r[4]
            if resource not in cache:
                cache[resource]=relocation_size(table,resource)
            requested.append(resource)
            c.r[2]=cache[resource]
        def file_setup(c):
            services.append(dict(kind='File status setup boundary',caller=c.r[31]))
        cpu.traps[0x800CDF78]=file_setup
        cpu.traps[0x800CDBD0]=get_size
        cpu.run(0x800D6FE0,limit=2000000)
        all_sizes=[[cpu.read(segment+i*12+j*4) for j in range(3)] for i in range(count)]
        if any(v==0xD3D3D3D for row in all_sizes for v in row):
            raise ValueError('Native initializer left an actual roster row unvisited')
        main,motion,menu=all_sizes[view.fighter_id]
        routes=[]
        expected_motion=expected_menu=0
        for kind,array,n in (
                ('motion',cpu.read(own+0x64),cpu.read(own+0x6C)),
                ('menu',cpu.read(own+0x68),cpu.read(cpu.read(own+0x70)))):
            if not 0<n<=(512 if kind=='motion' else 64):
                raise ValueError('Primary/menu count ABI mismatch')
            maximum=0
            for index in range(n):
                resource,flags=cpu.read(array+index*12),cpu.read(array+index*12+8)
                if resource and not flags&2:
                    size=relocation_size(table,resource)
                    maximum=max(maximum,size)
                    routes.append(dict(kind=kind,index=index,file=resource,flags=flags,required_aligned_bytes=size))
            if kind=='motion':expected_motion=maximum
            else:expected_menu=max(expected_motion,maximum)
        if (motion,menu)!=(expected_motion,expected_menu) or main!=relocation_size(table,cpu.read(own)):
            raise ValueError('Native roster maxima differ from independent current binding enumeration')
        own_run=[r for r in routes if r['kind']=='motion' and r['index']==view.run_binding['index']]
        if len(own_run)!=1 or own_run[0]['file']!=view.run_binding['file'] or own_run[0]['flags']!=1:
            raise ValueError('Fresh compiled RUN was not included in native allocation scan')
        entry_routes=[]
        for binding in view.entry_rows:
            matches=[r for r in routes if r['kind']=='motion'and r['index']==binding['index']]
            if (len(matches)!=1 or matches[0]['file']!=binding['file']or matches[0]['flags']!=1
                    or matches[0]['required_aligned_bytes']>motion):
                raise ValueError('Actual new ordinary entry role absent from native scan or exceeds motion request')
            entry_routes.append(dict(action=binding['action'],slot=binding['slot'],**matches[0]))
        allocations=[]
        cursor=0x81400000
        guard=bytes.fromhex('A65CF019')*8
        phase='initial'
        def malloc(c):
            nonlocal cursor
            size,alignment=c.r[4],c.r[5]
            if not 0<size<=0x1000000 or alignment not in (8,16):
                raise ValueError('Unexpected native malloc request')
            address=(cursor+32+alignment-1)&-alignment
            cpu.map(address-32,guard+bytes(size)+guard)
            cursor=address+size+32
            allocations.append(dict(phase=phase,caller=c.r[31],address=address,bytes=size,alignment=alignment))
            c.r[2]=address
        def bzero(c):
            at,length=c.r[4],c.r[5]
            if not any(row['address']<=at and at+length<=row['address']+row['bytes'] for row in allocations):
                raise ValueError('Native bzero escapes an actual malloc request')
            block,off=c.region(at,length)
            block[off:off+length]=bytes(length)
        def dma_boundary(c):
            services.append(dict(kind='File DMA/relocation omitted for allocation arithmetic',caller=c.r[31]))
            c.r[2]=c.r[5]
        def lighting_boundary(c):
            services.append(dict(kind='Menu lighting omitted; no appearance claim',caller=c.r[31]))
        def guards():
            for row in allocations:
                for at in (row['address']-32,row['address']+row['bytes']):
                    block,off=cpu.region(at,32)
                    if bytes(block[off:off+32])!=guard:
                        raise ValueError('Native allocation request guard overwritten')
        cpu.traps[0x80004980]=malloc
        cpu.traps[0x800315B0]=bzero
        cpu.traps[0x800CDC88]=dma_boundary
        cpu.traps[0x803904E0]=lighting_boundary
        selected=[]
        for flags in (2,1,3):
            phase='FTAlloc flags'+str(flags)
            cpu.r[5]=2
            cpu.run(0x800D7194,a0=flags,limit=2000000)
            expected=motion if flags==2 else menu
            if cpu.read(own+0x74)!=expected:
                raise ValueError('Actual native FTData animation capacity differs')
            before=len(allocations)
            phase='AnimHeap flags'+str(flags)
            cpu.run(0x800D78B4,a0=view.fighter_id,limit=120000)
            if (len(allocations)!=before+1 or allocations[-1]['bytes']!=expected
                    or allocations[-1]['alignment']!=16):
                raise ValueError('Actual native animation malloc request differs')
            guards()
            selected.append(dict(flags=flags,FTData_size=expected,allocation=allocations[-1]))
        result.update(passed=True,rom_sha256=C.sha(view.rom_path),symbols_sha256=C.sha(view.symbol_path),
            reader_source102_manifest_sha256=view.build['source_manifest_sha256'],
            helper_sha256=C.sha(Path(__file__)),fighter_id=view.fighter_id,
            actual_roster_count=count,actual_roster_size_rows=all_sizes,
            all_actual_roster_rows_written=True,actual_native_size_requests=len(requested),
            main_closure_bytes=main,motion_heap_bytes=motion,motion_menu_heap_bytes=menu,
            current_motion_menu_routes=routes,new_RUN_route=own_run[0],new_entry4_routes=entry_routes,
            compiled_reader_sha256=C.sha(args.compiled_reader),source62_sha256=Q.SOURCE62,
            native_allocation_requests=allocations,selected_native_animation_allocations=selected,
            all_allocation_guards_intact=True,synthetic_allocator_begin=0x81400000,
            initializer_executed='0x800D6FE0',allocation_branches_executed=['0x800D7194','0x800D78B4'],
            initialized_BSS_declared_zero=[dict(name=n,begin=a,end=b) for n,a,b in bss],
            initialized_ovl2_tail_not_zeroed=True,service_boundaries=services,
            parser_AObj_runtime_accounting_complete=False,continuous_RUN_player_executed=False,
            real8Mi_memory_reserve_or_cold_File_publication_qualified=False)
    except BaseException as exc:
        failure=exc
        result.update(exception_type=type(exc).__name__,exception=str(exc),
            traceback=''.join(traceback.format_exception(type(exc),exc,exc.__traceback__)))
    finally:
        try:
            result['protected_readset_RAW']=protected
            result['inputs_unchanged']=bool(protected)and all(C.sha(Path(p))==h for p,h in protected.items())
            result['captured_packages_unchanged']=view is not None and (
                Q.guard(view.package)['RAW']==view.build['source_inputs_sha256']
                and C.inventory(view.processed)==view.build['processed_inputs_sha256'])
            if not result['inputs_unchanged']or not result['captured_packages_unchanged']:
                raise ValueError('A native allocation input/readset changed')
        except BaseException as error:
            result['passed']=False;result['protection_error']=repr(error)
            if failure is None:failure=error
        output.parent.mkdir(parents=True,exist_ok=True)
        with output.open('xb') as stream:stream.write(C.encode(result))
    if failure is not None:raise failure.with_traceback(failure.__traceback__)
    print(json.dumps(dict(passed=True,fighter_id=result['fighter_id'],roster=result['actual_roster_count'],
        motion_heap=result['motion_heap_bytes'],menu_heap=result['motion_menu_heap_bytes'],
        actual8Mi_or_parser_proof=False)))


if __name__=='__main__':main()
