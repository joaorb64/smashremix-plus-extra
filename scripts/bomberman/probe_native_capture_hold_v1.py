"""Two native Man participants, actual catch geometry and descriptorless hold."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import time
import traceback
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from tests.blitz_mips import symbols,signed
import tests.css_native_files as FILES
from scripts.bomberman.probe_native_source_throw_v1 import Cpu as SourceCpu,InitRom
from scripts.bomberman.runtime.verify_native_heap import relocation_size
from scripts.bomberman.prepare import load_folder
import jointattrs as J

class Cpu(SourceCpu):
    def read(self,address,size=4,instruction=False):
        value=super().read(address,size,instruction=instruction)
        capture=getattr(self,'capture',None)
        if capture and not instruction and address==capture['owner_FP']+0x184 and self.pc in (0x8014A0DC,0x8014A0FC,0x8014A110):
            capture['throw_flag_reads'].append(dict(tick=capture['tick'],PC=hex(self.pc),address=address,value=value,size=size))
        return value

    def write(self,address,value,size=4):
        capture=getattr(self,'capture',None)
        if capture and address in capture['link_addresses']:
            capture['writes'].append(dict(tick=capture['tick'],PC=hex(self.pc),address=address,before=self.read(address,size),after=value,size=size))
        if capture and address in (capture['owner_FP']+0x184,capture['target_FP']+0x2C):
            field='throw_flag_writes'if address==capture['owner_FP']+0x184 else 'percent_writes'
            capture[field].append(dict(tick=capture['tick'],PC=hex(self.pc),word=hex(self.read(self.pc,instruction=True)),address=address,before=self.read(address,size),after=value,size=size,owner_clock=hex(self.read(capture['owner_GObj']+0x78)),ancestry=[x['id']for x in getattr(self,'native_pending',[])]))
        return super().write(address,value,size)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--target-x-offset',type=float,default=120)
    p.add_argument('--approach-once',action='store_true')
    p.add_argument('--approach-stick',type=int,choices=(20,80),default=80)
    p.add_argument('--stage',type=int,choices=(0,6),default=0)
    p.add_argument('--incoming-target',action='store_true')
    p.add_argument('--release-held',action='store_true')
    p.add_argument('--throw-direction',choices=('forward','backward'))
    p.add_argument('--target-kind',choices=('DK','Bomberman'),default='DK')
    p.add_argument('--settle-updates',type=int,choices=(3,64),default=3)
    p.add_argument('--settle-only',action='store_true')
    a = p.parse_args()
    if a.release_held and a.throw_direction:raise ValueError('Choose one actual held exit per fresh context')
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh diagnostic required')
    a.output.mkdir(parents=True)
    build = json.loads((a.capture / 'build.json').read_bytes())
    heap = json.loads((a.capture / 'qualification-v1/motion-heap.json').read_bytes())
    if sha(a.capture / 'ssb64asm_extra.z64') != build['rom_sha256'] or heap['rom_sha256'] != build['rom_sha256']:
        raise ValueError('Same captured ROM and allocation receipt required')
    rom = InitRom(a.capture / 'ssb64asm_extra.z64')
    labels = symbols(a.capture / 'symbols.log')
    if rom.word(0x80008004)!=0x3C028004 or rom.word(0x80008008)!=0x24426A30:
        raise ValueError('Exact native DObj free-head address producer required')
    FILES.Mips = Cpu
    files = FILES.NativePreviewFiles(rom, labels, screen=0x16)
    q = files.cpu
    own = rom.fighter_id(labels['Character.BOMBERMAN_character_struct'])
    target_kind=own if a.target_kind=='Bomberman'else 2
    absolute=Cpu(rom);absolute.map(0x81022000,(0x46002205).to_bytes(4,'big'))
    for source,expected in ((0xBFC00000,0x3FC00000),(0x3FC00000,0x3FC00000),(0x80000000,0)):
        absolute.f[4]=source;absolute.ordinary(0x81022000)
        if absolute.f[8]!=expected:raise ValueError('Private finite ABS.S witness failed')
    # Independent byte-level witnesses for the newly reached native unaligned copies.
    test=Cpu(rom);test.map(0x81020000,bytes(32));test.map(0x81021000,bytes(4))
    def set_word(address,value):
        memory,off=test.region(address,4);memory[off:off+4]=value.to_bytes(4,'big')
    for op in (0x22,0x26,0x2A,0x2E):
        for n in range(4):
            set_word(0x81020000,0x11223344);test.r[4]=0x81020000+n;test.r[8]=0xAABBCCDD
            set_word(0x81021000,(op<<26)|(4<<21)|(8<<16));test.ordinary(0x81021000)
            memory=bytes.fromhex('11223344');register=bytes.fromhex('AABBCCDD')
            if op==0x22:expected=memory[n:]+register[4-n:];actual=test.r[8].to_bytes(4,'big')
            elif op==0x26:expected=register[:3-n]+memory[:n+1];actual=test.r[8].to_bytes(4,'big')
            elif op==0x2A:expected=memory[:n]+register[:4-n];actual=test.read(0x81020000).to_bytes(4,'big')
            else:expected=register[3-n:]+memory[n+1:];actual=test.read(0x81020000).to_bytes(4,'big')
            if actual!=expected:raise ValueError('Private big-endian unaligned instruction witness failed')
    report = dict(schema='bomberman-native-default-stage-item-factory-native-registered-Man-DK-actor-v3', passed=False, phase='setup',
        rom_sha256=build['rom_sha256'], symbols_sha256=sha(a.capture / 'symbols.log'), fighter_id=own,
        no_live_RAM_seed=True, no_fabricated_FP=True, constructor_executed=False,
        actual_Jet_moveset_or_item_or_GPU_or_gameplay_accepted=False,
        boundaries=['Exact ROM DMA', 'VPK decompression', 'recursive File size service during native all-fighter size scan only',
                    'libc bzero', 'native particle bank loader and pools execute; ROM DMA is the boundary'])
    report['native_initialization_context'] = q.initialization_receipt
    started = time.monotonic()
    def save():
        (a.output / 'actor.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    def run(entry, a0=None, a1=0, a2=0, a3=0, limit=4000000):
        report['entry'] = hex(entry)
        if entry in q.traps or q.read(entry, instruction=True) != rom.word(entry):
            raise ValueError('Native required entry trapped or differs from matching ROM')
        q.r[5:8] = [a1, a2, a3]
        q.run(entry, a0=a0, limit=limit)
        # Mips.run stops before fetching its sentinel. Close only a matching
        # actual PC/SP return there; ordinary native returns remain observed
        # by instruction dispatch. This adds no simulated instruction/state.
        if q.pc==0x8FFFFFFC and getattr(q,'native_entry_observer',None):
            q.native_entry_observer(q.pc)
        return q.r[2]
    def block(address, length):
        data, offset = q.region(address, length)
        return bytes(data[offset:offset + length])
    def zero(c):
        data, offset = c.region(c.r[4], c.r[5])
        data[offset:offset + c.r[5]] = bytes(c.r[5])
    try:
        q.map(0x800C7840, rom.data[0x800C7840 - 0x80084620:0x800D62E0 - 0x80084620])
        q.map(0x800D6FE0, rom.data[0x800D6FE0 - 0x80084800:0x80116000 - 0x80084800])
        q.map(0x803903E0, rom.data[0x803903E0 - 0x80288A20:0x803929D0 - 0x80288A20])
        for i in range(files.fighter_count):
            data = q.read(0x80116E10 + i * 4)
            menu, count_at = q.read(data + 0x68), q.read(data + 0x70)
            if 0x80390000 <= count_at < 0x80400000:
                off = count_at - 0x80288A20
                q.map(count_at, rom.data[off:off + 4])
            count = q.read(count_at)
            if count > 64:
                raise ValueError('Matching native menu count outside bounded contract')
            if 0x80390000 <= menu < 0x80400000:
                off = menu - 0x80288A20
                q.map(menu, rom.data[off:off + count * 12])
        q.map(0x81000000, bytes(0x10000))
        q.traps.pop(0x80009968)
        q.traps[0x800315B0] = zero
        task = rom.offset(0x8018E3F4) # actual VS battle descriptor size fields
        size = lambda off: struct.unpack_from('>I', rom.data, task + off)[0]
        setup = [0, 0, size(0x44), 0, 0, 0, 0, 0, 0, 0, size(0x58), 0, 0, 0, 0, 0, 0, 0, 0, 0, size(0x74), 0, 0, size(0x7C), 0, 0, size(0x84)]
        for i, value in enumerate(setup):
            q.write(0x81008000 + i * 4, value)
        run(0x8000A6E0, 0x81008000)
        report['phase'] = 'native-all-fighter-sizing'
        cache, requests = {}, []
        def get_size(c):
            fid = c.r[4]
            if fid not in cache:
                cache[fid] = relocation_size(files.table, fid)
            requests.append(fid)
            c.r[2] = cache[fid]
        q.traps[0x800CDBD0] = get_size
        run(0x800D6FE0)
        q.traps.pop(0x800CDBD0)
        table = labels['Character.SEGMENT_SIZE_TABLE']
        actual = [q.read(table + own * 12 + i * 4) for i in range(3)]
        if actual != [heap['main_with_dependencies'], heap['complete_motion_heap_bytes'], heap['menu_and_motion_heap_bytes']]:
            raise ValueError('Actual fresh native sizing differs from matching qualified scan')
        report.update(native_sizing_row=actual, native_size_requests=len(requests))
        for i, value in enumerate([files.table_start, files.table_count, 0, 0, 0x803A1000, 120, 0x803A2000, 7]):
            q.write(0x81009000 + i * 4, value)
        run(0x800CDF78, 0x81009000)
        report['phase'] = 'native-FT-pools-and-files'
        data=q.read(0x80116E10+own*4)
        q.aux_watch={q.read(data+off) for off in (0x3C,0x40,0x44) if q.read(data+off)}
        q.aux_writes=[]
        guard=bytes.fromhex('5AFECA5E')*4
        guard_addresses=(0x803A1000-16,0x803A1000+120*8,0x803A2000-16,0x803A2000+7*8)
        for address in guard_addresses:
            for i,value in enumerate(guard):q.write(address+i,value,1)
        q.status_peaks=[0,0]
        q.status_watch=True
        q.alloc_calls=[];q.observe_alloc=True
        report['phase']='native-particle-pools-and-banks'
        q.traps.pop(0x801159F8);q.traps.pop(0x801159B0)
        run(0x80115890,limit=12000000)
        run(0x800D7194, 2, 2)
        pre_at=q.read(0x800D6300);pre_count=q.read(0x800D62F8)
        preexisting={q.read(pre_at+i*8):q.read(pre_at+i*8+4) for i in range(pre_count)}
        preexisting_bytes={fid:block(at,len(files.table[fid].extract('data'))) for fid,at in preexisting.items()}
        actual_main_size=run(0x800CDBD0,q.read(data))
        run(0x800D786C, own)
        graph=json.loads((a.capture/'owned-aux-graph-v1.json').read_bytes())
        if not graph['passed'] or graph['rom_sha256']!=build['rom_sha256']:
            raise ValueError('Matching materialized compiled dependency graph required')
        def status():
            rows=[]
            for number,maximum,pointer in ((0x18,0x1C,0x20),(0x24,0x28,0x2C)):
                n,cap,at=[q.read(0x800D62E0+off) for off in (number,maximum,pointer)]
                if not 0<=n<=cap:raise ValueError('Native status capacity exceeded')
                rows.append(dict(count=n,capacity=cap,rows=[dict(file_id=hex(q.read(at+i*8)),base=hex(q.read(at+i*8+4))) for i in range(n)]))
            return rows
        cache=status()
        residents={int(row['file_id'],16):int(row['base'],16) for buf in cache for row in buf['rows']}
        main_base=q.read(q.read(data+0x28));closure=graph['new_aligned_closure_bytes']
        if set(map(lambda x:int(x,16),graph['forward_closure_ids']))-set(residents):raise ValueError('Native Main closure left a dependency unresident')
        report.update(native_cache_before_Main={hex(fid):hex(at) for fid,at in preexisting.items()}, native_Main_malloc_bytes=actual_main_size, native_status_buffers=cache,native_malloc_requests=q.alloc_calls)
        for fid in map(lambda x:int(x,16),graph['forward_closure_ids']):
            length=len(files.table[fid].extract('data'));base=residents[fid]
            if fid in preexisting:
                if base!=preexisting[fid] or block(base,length)!=preexisting_bytes[fid]:raise ValueError('Genuine shared existing dependency changed')
            elif not main_base<=base or base+((length+15)&~15)>main_base+actual_main_size:raise ValueError('New native resource outside actual Main allocation')
        report.update(native_Main_base=hex(main_base),native_Main_allocation_end=hex(main_base+actual_main_size),all_forward_resources_fit_native_Main_or_unchanged_shared_allocation=True)
        report['native_owned_resources']=[]
        for id_off,cell_off,name in ((0x14,0x3C,'bomb'),(0x18,0x40,'sprites'),(0x1C,0x44,'shared129')):
            fid=q.read(data+id_off);cell=q.read(data+cell_off);base=q.read(cell)
            if not base or residents.get(fid)!=base:
                raise ValueError('Genuine cold native publication did not resolve owned '+name)
            entry=files.table[fid];raw=bytes(entry.extract('data'))
            if name!='shared129' and raw!=(a.capture/'inputs'/f'{name}.bin').read_bytes():
                raise ValueError('Actual native owned resource subject differs')
            pointers=J.MF.chain(raw,entry.tbl) if entry.tbl is not None else {}
            if any(q.read(base+off)!=base+target for off,target in pointers.items()):
                raise ValueError('Native owned resource internal relocation differs')
            fields={off+i for off in pointers for i in range(4)}
            loaded=block(base,len(raw))
            if any(value!=loaded[i] for i,value in enumerate(raw) if i not in fields):
                raise ValueError('Native owned resource nonpointer bytes differ')
            report['native_owned_resources'].append(dict(name=name,file_id=hex(fid),base=hex(base),bytes=len(raw),raw_sha256=hashlib.sha256(raw).hexdigest(),native_relocated_sha256=hashlib.sha256(loaded).hexdigest()))
        closure=graph['new_aligned_closure_bytes']
        if sum(x['bytes']==actual_main_size for x in q.alloc_calls)!=1:
            raise ValueError('Expected one actual native Main closure allocation')
        before=dict(heap=hex(q.read(0x800465F4)),allocations=len(q.alloc_calls),DMA=len(files.dma_reads),decompressions=len(files.decompressions),cache=status())
        report['same_kind_setup_repeats']=[]
        for i in range(3):
            run(0x800D786C,own)
            now=dict(heap=hex(q.read(0x800465F4)),allocations=len(q.alloc_calls),DMA=len(files.dma_reads),decompressions=len(files.decompressions),cache=status())
            if now!=before:raise ValueError('Native same-kind setup duplicated residency/allocation')
            if any(block(int(row['base'],16),row['bytes']) and hashlib.sha256(block(int(row['base'],16),row['bytes'])).hexdigest()!=row['native_relocated_sha256'] for row in report['native_owned_resources']):
                raise ValueError('Owned native resource changed during setup reuse')
            report['same_kind_setup_repeats'].append(dict(iteration=i,state=now))
        if any(block(at,16)!=guard for at in guard_addresses):raise ValueError('Native120/7 status buffer guard changed')
        report.update(native_status_buffers=cache,status_peaks=q.status_peaks,all_four_status_guards_intact=True,native_malloc_requests=q.alloc_calls,
            actual_Main_aligned_closure_bytes=closure,same_kind_setup_no_additional_alloc_or_IO=True)
        report['phase']='native-file-setup-publication-complete'
        report['cold_nonCSS_aux']=[]
        for id_off,cell_off in ((0x14,0x3C),(0x18,0x40),(0x1C,0x44)):
            fid=q.read(data+id_off)
            cell=q.read(data+cell_off)
            report['cold_nonCSS_aux'].append(dict(file_id=hex(fid),pointer_cell=hex(cell),published=hex(q.read(cell))))
        report['phase']='native-SC-default-copy'
        for begin,end in ((0x800A1980,0x800A44D0),(0x80131B00,0x8018CF80),(0x8018D0C0,0x8018E480)):
            q.map(begin,rom.block(begin,end-begin))
        q.map(0x81300000,bytes(0x2000))
        report['subsystem_phases']=[]
        class BoundaryReached(Exception):pass
        def boundary(c):raise BoundaryReached()
        default_battle=block(0x800A3FC8,0x1F0)
        default_scene=block(0x800A3F80,0x48)
        q.traps[0x800D6FE0]=boundary
        try:run(0x800A19E0,limit=200000)
        except BoundaryReached:pass
        else:raise ValueError('Native SC default prefix did not reach its declared boundary')
        finally:q.traps.pop(0x800D6FE0,None)
        if block(0x800A4B18,0x1F0)!=default_battle or block(0x800A4EF8,0x1F0)!=default_battle:
            raise ValueError('Native SC default battle copies differ')
        # Settings.set_vs_settings_ is an actual compiled jump within the copy
        # range; its tournament fields intentionally differ in transfer state.
        transfer=block(0x800A4D08,0x1F0)
        expected=bytearray(default_battle)
        for off,value in ((3,3),(6,8),(7,3),(9,1),(0x1C,0)):expected[off]=value
        if transfer!=expected or block(0x800A4AD0,0x48)!=default_scene:
            raise ValueError('Native Settings hook/default scene result differs')
        if block(0x800A3FC8,0x1F0)!=default_battle or block(0x800A3F80,0x48)!=default_scene:
            raise ValueError('Native default source descriptor changed')
        report['subsystem_phases'].append(dict(name='SC-defaults',entry='0x800A19E0',stop='0x800D6FE0',native_Settings_hook_executed=True,
            battle_default_sha256=hashlib.sha256(default_battle).hexdigest(),scene_default_sha256=hashlib.sha256(default_scene).hexdigest()))
        report['phase']='native-VS-match-publication-prefix'
        # Declared subsystem API scenario input, equivalent to requesting the
        # VS scene. Stage remains the real copied default; no pointers seeded.
        # Declared scene-roster API input, before native match publication.
        q.write(0x800A4D08+4,2,1);q.write(0x800A4D08+5,0,1)
        q.write(0x800A4D08+2,0,1)
        # Declared scene selection before its native publication, not a map or
        # actor coordinate rewrite. Dream Land's main floor removes the roof
        # slope from the opportunity diagnostic while preserving real MP/GR.
        q.write(0x800A4D08+1,a.stage,1)
        q.write(0x800A4ADF,a.stage,1)
        for port,kind in ((0,own),(1,target_kind)):
            row=0x800A4D08+0x20+port*0x74
            for off,value in ((2,0),(3,kind),(4,port),(5,port),(0xB,q.read(0x800A4D08+7,1))):q.write(row+off,value,1)
        q.write(0x800A4AD0,0x16,1)
        q.r[29]=0x81301000
        q.traps[0x80007024]=boundary
        try:run(0x8018E190,limit=200000)
        except BoundaryReached:pass
        else:raise ValueError('Native VS prefix did not reach pre-video boundary')
        finally:q.traps.pop(0x80007024,None)
        match=q.read(0x800A50E8)
        if match!=0x800A4D08 or q.read(match,1)!=1 or q.read(match+1,1)!=q.read(0x800A4ADF,1):
            raise ValueError('Native match pointer/game type/stage publication differs')
        report['subsystem_phases'].append(dict(name='VS-publication-prefix',entry='0x8018E190',stop='0x80007024',
            match=hex(match),stage=q.read(match+1,1),declared_scene_input=0x16,stage_input='explicit stage selection before native publication',video_and_task_startup_executed=False))
        q.r[29]=0x81301000
        report['phase']='native-game-placement-and-ground-state-init'
        run(0x800EC130,limit=12000000)
        report['phase']='native-complete-MP-initializer'
        run(0x800FC284,limit=12000000)
        report['subsystem_phases'].append(dict(name='MP-complete-init',entry='0x800FC284',returned=True,heap_after=hex(q.read(0x800465F4))))
        if a.throw_direction:
            # Same native order and viewport as scVSBattleFuncStart. A throw
            # legitimately creates a quake; its real update requires the
            # battle camera. Do not stub or discard the effect to hide a
            # missing fixture subsystem.
            if rom.word(0x8010D868)!=0xAC221460:raise ValueError('Actual battle-camera publication store differs')
            run(0x8010E598,10,10,310,230,limit=12000000)
            run(0x8010DB00,limit=12000000)
            camera=q.read(0x80131460);cobj=q.read(camera+0x74)
            if not camera or not cobj:raise ValueError('Native battle-camera constructor failed')
            report['native_battle_camera']=dict(entry='0x8010DB00',gobj=hex(camera),CObj=hex(cobj),native_viewport_API='0x8010E598',viewport=[10,10,310,230],host_camera_pointer_or_CObj_write=False)
        report['phase']='native-complete-IT-initializer'
        alloc_start=len(q.alloc_calls)
        run(0x8016DEA0,limit=12000000)
        pool=q.read(0x8018D094);common=q.read(0x8018D040)
        if not pool or not common:raise ValueError('Native Item manager did not publish pool/common resource')
        pool_allocation=next(x for x in q.alloc_calls[alloc_start:] if x['callsite']=='0x8016deac')
        pool_size=pool_allocation['bytes'];nodes=[];at=pool
        stride_word=rom.word(0x8016DEC0)
        if stride_word!=0x2525039C:raise ValueError('Actual native Item pool stride producer changed')
        stride=stride_word&0xFFFF
        if pool_size%stride:raise ValueError('Native Item pool size is not an exact record multiple')
        while at:
            if at in nodes or not pool<=at<pool+pool_size or len(nodes)>=256:raise ValueError('Native Item free chain invalid/cyclic/outside allocation')
            nodes.append(at);at=q.read(at)
        if not nodes or pool_size%len(nodes):raise ValueError('Native Item pool extent/count mismatch')
        if len(nodes)!=pool_size//stride:raise ValueError('Native Item free chain omits actual pool slots')
        if nodes!=list(range(pool,pool+pool_size,stride)):raise ValueError('Native Item free chain does not cover exact allocation')
        report['subsystem_phases'].append(dict(name='IT-complete-init',entry='0x8016DEA0',returned=True,
            native_pool=hex(pool),pool_bytes=pool_size,pool_nodes=len(nodes),pool_stride=stride,common_data=hex(common),native_free_chain_exact=True,
            allocations=q.alloc_calls[alloc_start:],EF_init_or_Item_spawn_or_dispatch_executed=False))
        ground,geometry=[q.read(at) for at in (0x80131300,0x80131368)]
        if not ground or not geometry or q.read(ground+0x40)!=geometry:
            raise ValueError('Native stage geometry publication differs from loaded header')
        for published,off in ((0x80131370,4),(0x80131374,8),(0x80131378,12),(0x80131380,24)):
            if q.read(published)!=q.read(geometry+off):raise ValueError('Native collision array/header pointers differ')
        bounds=[struct.unpack('>h',block(ground+0x74+i*2,2))[0] for i in range(4)]
        if not bounds[0]>bounds[1] or not bounds[2]>bounds[3]:raise ValueError('Actual stage map bounds invalid')
        report['native_stage']=dict(ground=hex(ground),geometry=hex(geometry),map_bounds=bounds,
            native_line_count=q.read(0x80131384),native_yakumono_count=q.read(0x8013138C),
            header_yakumono_count=q.read(geometry,2),mapobj_count=q.read(geometry+20,2),
            array_pointers={hex(at):hex(q.read(at)) for at in (0x80131370,0x80131374,0x80131378,0x80131380)})
        report['phase']='native-complete-GR-layer-and-collision-object-init'
        run(0x80105600,limit=12000000)
        collision_at=q.read(0x80131304);collision_count=q.read(0x8013138C)
        collision_objects=[q.read(collision_at+i*4) for i in range(collision_count)]
        if any(not x for x in collision_objects):raise ValueError('Native GR initialization left a collision DObj uninitialized')
        report['subsystem_phases'].append(dict(name='GR-complete-init',entry='0x80105600',returned=True,native_collision_DObjs=[hex(x) for x in collision_objects]))
        report['phase']='native-WP-pool-init'
        run(0x801654B0,limit=12000000)
        report['subsystem_phases'].append(dict(name='WP-complete-init',entry='0x801654B0',returned=True))
        report['phase']='native-complete-EF-initializer'
        q.record_processes=True;q.native_processes=[];q.root_ejections=[]
        run(0x800FD300,limit=12000000)
        if not q.read(0x801313BC) or not q.read(0x801313C0) or any(not q.read(0x801313B0+i*4) for i in range(3)):
            raise ValueError('Native effects manager did not publish pool/files')
        report['subsystem_phases'].append(dict(name='EF-complete-init',entry='0x800FD300',returned=True,
            free_pool=hex(q.read(0x801313BC)),free_count=q.read(0x801313C0),files=[hex(q.read(0x801313B0+i*4)) for i in range(3)]))
        if any(q.read(int(row['pointer_cell'],16))!=int(row['published'],16) for row in report.get('cold_nonCSS_aux',[])):
            raise ValueError('A later initializer changed genuine Bomberman publication')
        report['phase']='native-two-Man-construction-and-roster'
        controller_dispatch=[];audio=[]
        def controller_boundary(c):
            if c.r[4]not in range(4)or c.r[5]not in (0,1,2):raise ValueError('Invalid outgoing rumble command')
            controller_dispatch.append(dict(port=c.r[4],command=c.r[5]))
        def sound_boundary(c):audio.append(c.r[4]);c.r[2]=0
        q.traps[0x800043C0]=controller_boundary;q.traps[0x800269C0]=sound_boundary
        run(0x801156E4,limit=12000000);run(0x801653E0,limit=12000000)
        if q.read(match+4,1)!=2 or q.read(match+5,1)!=0:raise ValueError('Consumed roster count differs')
        if [rom.word(at)for at in (0x800E7C50,0x800E7C58,0x800E7C60,0x800E7C64,0x800E7C6C)]!=[0x000410C0,0x00441023,0x00021080,0x00441021,0x00021080]:raise ValueError('Native player stride116 producer differs')
        origin=0x81005000;run(0x800FAF64,0,origin)
        actors=[]
        def fighter_list():
            rows=[];at=q.read(0x800466FC)
            while at:
                if at in rows or len(rows)>=8:raise ValueError('Native fighter list invalid')
                rows.append(at);at=q.read(at+4)
            return rows
        default=rom.block(0x80116DD0,0x40)
        for port,kind in ((0,own),(1,target_kind)):
            scene=match+0x20+port*0x74
            if [q.read(scene+off,1)for off in (2,3,4,5)]!=[0,kind,port,port]:raise ValueError('Consumed scene identities differ')
            controller=0x80045228+port*0xA
            if block(controller,0xA)!=bytes(0xA):raise ValueError('Controller is not genuinely neutral')
            run(0x800D786C,kind);anim=run(0x800D78B4,kind)
            desc=0x81004000+port*0x100
            for i,value in enumerate(default):q.write(desc+i,value,1)
            q.write(desc,kind)
            for i in range(12):q.write(desc+4+i,q.read(origin+i,1),1)
            if port:q.write(desc+4,struct.unpack('>I',struct.pack('>f',struct.unpack('>f',block(origin,4))[0]+a.target_x_offset))[0])
            q.write(desc+0x10,1 if port==0 else 0xFFFFFFFF)
            q.write(desc+0x14,port,1);q.write(desc+0x15,port,1)
            q.write(desc+0x1B,q.read(scene+0xB,1),1)
            q.write(desc+0x1F,q.read(desc+0x1F,1)|0x80,1)
            q.write(desc+0x28,0);q.write(desc+0x2C,controller);q.write(desc+0x38,anim)
            start=len(q.native_processes);gobj=run(0x800D7F3C,desc,limit=12000000);fp=q.read(gobj+0x84)
            if q.read(fp+8)!=kind or q.read(fp+0x20)!=0 or q.read(fp+0xD,1)!=port or q.read(fp+0xC,1)!=port:raise ValueError('Native descriptor identity differs')
            run(0x800E7C4C,port,gobj,limit=12000000)
            procs=[row for row in q.native_processes[start:]if int(row['gobj'],16)==gobj]
            if len(procs)!=6 or {row['priority']for row in procs}!={0,1,2,3,4,5}:raise ValueError('Actor lacks six native battle processes')
            if q.read(scene+0x58)!=gobj or fighter_list().count(gobj)!=1:raise ValueError('Registration publisher did not bind intended actor')
            actors.append(dict(port=port,kind=kind,gobj=gobj,FP=fp,native_player_num=q.read(fp+0x18),descriptor=block(desc,0x40).hex(),controller=hex(controller),animation_heap=hex(anim),processes=procs))
        if any(len({row[key]for row in actors})!=2 for key in ('gobj','FP','native_player_num')):raise ValueError('Actor generations/identities alias')
        owner,target=actors;og,ofp=owner['gobj'],owner['FP'];tg,tfp=target['gobj'],target['FP']
        def state(actor):
            g,fp=actor['gobj'],actor['FP']
            return dict(status=q.read(fp+0x24),motion=q.read(fp+0x28),clock=hex(q.read(g+0x78)),kinetics=q.read(fp+0x14C),percent=q.read(fp+0x2C),catch=q.read(fp+0x840),captured_by=q.read(fp+0x844),heavy28=q.read(fp+0x8E8+28*4),position=block(q.read(g+0x74)+0x1C,12).hex(),LR=signed(q.read(fp+0x44)),current_stick_x=signed(q.read(fp+0x1C2,1),8),status_flags=block(fp+0x188,0x20).hex(),hitstatus=[q.read(fp+off)for off in (0x5AC,0x5B4,0x5B8)])
        report['native_two_Man']=dict(actors=actors,roster=block(match,0x20+4*0x74).hex(),constructor_opportunity=dict(native_MapSpawn_index=0,target_descriptor_X_offset=a.target_x_offset,no_post_construction_position_writes=True),controller_stride=10,SC_player_stride=116)
        settled=[]
        for tick in range(64 if a.settle_updates==64 else 30):
            run(0x8000A5E4,limit=12000000)
            settled.append(dict(tick=tick,owner=state(owner),target=state(target)))
            if a.settle_updates==3 and all(q.read(row['FP']+0x14C)==0 for row in actors) and tick>=2:break
        if not all(q.read(row['FP']+0x14C)==0 for row in actors):raise ValueError('No legitimate two-player ground opportunity')
        if any(q.read(row['FP']+off)for row in actors for off in (0x840,0x844)):raise ValueError('Participants already have catch links')
        report['native_settling']=settled
        if a.settle_only:
            if a.settle_updates!=64 or target_kind!=own:raise ValueError('Neutral spacing task requires the fixed64-update same-kind scenario')
            widths=[]
            for actor in actors:
                attr=q.read(actor['FP']+0x9C8);width=struct.unpack('>f',block(attr+0x80,4))[0]
                if width!=build.get('physics_profile',{}).get('value',112.5):raise ValueError('Native FP attribute width differs from compiled subject')
                widths.append(width)
                if q.read(actor['FP']+0x24)!=10:raise ValueError('Neutral spacing actor left native Wait')
            positions=[[struct.unpack('>3f',bytes.fromhex(f[who]['position']))for who in('owner','target')]for f in settled[-8:]]
            if any(p!=positions[0]for p in positions)or any(v[2]!=0 for p in positions for v in p):raise ValueError('Native neutral spacing did not settle with restored depth')
            distance=abs(positions[-1][1][0]-positions[-1][0][0])
            if not sum(widths)<=distance<=sum(widths)+13.5:raise ValueError('Native spacing is outside the raw halfwidth sum/push step')
            if any(block(at,16)!=guard for at in guard_addresses):raise ValueError('Native File guard changed')
            report['native_neutral_contact']=dict(passed=True,updates=64,actual_actor_halfwidths=widths,settled_root_X_separation=distance,stable_suffix_updates=8,depth_restored_zero=True,host_position_or_physics_or_attribute_write=False,destruction_or_GPU_accepted=False)
            report.update(passed=True,constructor_executed=True,phase='complete-native-same-kind-neutral-push-spacing')
            print(json.dumps(report['native_neutral_contact']),flush=True)
            return
        if a.approach_once or a.incoming_target:
            unlocked=[]
            for actor in actors:
                before_flags=block(actor['FP']+0x18C,4).hex()
                run(0x800E7F68,actor['gobj'],limit=12000000)
                after_flags=block(actor['FP']+0x18C,4).hex()
                if int(after_flags,16)!=(int(before_flags,16)&~2):raise ValueError('Native UnlockPlayerControl changed more than its actual control-disable bit')
                unlocked.append(dict(gobj=hex(actor['gobj']),before=before_flags,after=after_flags))
            report['native_playable_control_boundary']=dict(API='0x800E7F68 ftParamUnlockPlayerControl',actors=unlocked,full_countdown_scene_executed=False,no_host_FP_flag_write=True)
        if a.approach_once:
            controller=0x80045228;saved=block(controller,10)
            before=dict(owner=state(owner),target=state(target))
            q.write(controller+8,a.approach_stick,1)
            try:run(0x8000A5E4,limit=12000000)
            finally:q.write(controller+8,saved[8],1)
            after=dict(owner=state(owner),target=state(target))
            report['native_one_update_approach']=dict(before=before,after=after,controller_X_stimulus=a.approach_stick,only_controller_X_written=True,no_FP_or_position_write=True,stationary_opportunity_claimed=False)
            if block(controller,10)!=saved or after['owner']['current_stick_x']!=a.approach_stick:raise ValueError('Declared approach stimulus was not consumed natively or controller bytes changed')
            if a.approach_stick==20 and after['owner']['status']!=11:raise ValueError('Source-defined slow-walk stimulus did not enter actual WalkSlow')
        events=[];pending=[];q.native_pending=pending;q.capture=dict(link_addresses=sorted({ofp+0x830,ofp+0x840,ofp+0x844,tfp+0x830,tfp+0x840,tfp+0x844}),writes=[],tick=-1,owner_FP=ofp,target_FP=tfp,owner_GObj=og,throw_flag_reads=[],throw_flag_writes=[],percent_writes=[])
        watched={0x80149BA8:'CatchSet',0x800E5E58:'CatchSearch',0x800EFBA4:'geometry',0x800EE300:'rectangle',0x800E2B88:'CatchStat',0x80149F04:'PullCatch',0x8014A000:'CatchWait',0x80149FCC:'CatchWaitInterrupt',0x8014A860:'Capture',0x8014A6B4:'CapturePhysics',0x8014AA58:'CaptureWait',0x800E6F24:'SetStatus',0x800CDC88:'FileLoad'}
        watched.update({0x8014A1E8:'ThrowSet',0x8014A0C0:'ThrowUpdate',0x8014AB64:'ThrownPhysics',0x8014AFD0:'ThrownRelease',0x800EA54C:'StaledDamage',0x800EA248:'DamageCommit'})
        def local_pose():
            rows=[]
            for game in range(32):
                node=q.read(ofp+0x8E8+game*4)
                if node and q.read(node+4)==og:rows.append([game,hex(node),block(node+0x1C,12).hex(),block(node+0x30,12).hex(),block(node+0x40,12).hex()])
            return rows
        def observe(pc):
            if pending and pc==pending[-1]['return_pc'] and q.r[29]==pending[-1]['sp']:
                row=pending.pop();row.update(returned=True,result=q.r[2],owner_after=state(owner),target_after=state(target),return_event_index=len(events))
                if row['kind']=='SetStatus' and row['args'][:2]==[og,0xA8]:row['local_pose_after']=local_pose()
            a8=next((x for x in reversed(pending)if x['kind']=='SetStatus'and x['args'][:2]==[og,0xA8]),None)
            if a8 is not None and pc in (0x800E7544,0x800E754C,0x800E79EC):
                a8.setdefault('motion_sentinel_branch',[]).append(dict(PC=hex(pc),word=hex(q.read(pc,instruction=True)),v0=hex(q.r[2]),at=hex(q.r[1])))
            kind=watched.get(pc)
            if kind is None:return
            relevant=q.r[4]in (og,tg)
            if kind=='CatchStat':relevant=q.r[4]==ofp and q.r[6]==tfp
            if kind=='geometry':relevant=tfp+0x5BC<=q.r[5]<tfp+0x7A0
            if kind=='FileLoad':relevant=bool(pending)
            if kind=='rectangle':relevant=any(x['kind']=='geometry'for x in pending)
            if kind=='StaledDamage':relevant=any(x['kind']=='ThrownRelease'for x in pending)
            if kind=='DamageCommit':relevant=q.r[4]==tfp
            if not relevant:return
            row=dict(id=len(events),kind=kind,tick=q.capture['tick'],PC=hex(pc),args=list(q.r[4:8]),return_pc=q.r[31],sp=q.r[29],returned=False,owner_before=state(owner),target_before=state(target),ancestry=[x['id']for x in pending])
            if kind=='SetStatus' and q.r[4]==og and q.r[5]==0xA8:row['local_pose_before']=local_pose()
            if kind=='ThrownRelease':
                descriptor=q.read(ofp+0x848)
                row.update(throw_descriptor=hex(descriptor),descriptor_words=[q.read(descriptor+4*k)for k in range(7)],flag2=q.read(ofp+0x184),owner_LR=signed(q.read(ofp+0x44)))
            if kind=='geometry':row.update(attack=q.r[4],attack_bytes=block(q.r[4],0x60).hex(),hurt=q.r[5],hurt_bytes=block(q.r[5],44).hex())
            if kind=='geometry':
                hand=q.read(ofp+0x8E8+16*4);parts=q.read(hand+0x84)
                row['actual_hand16']=dict(DObj=hex(hand),parts=hex(parts),local_TRS=block(hand+0x1C,0x30).hex(),parts_transform=block(parts,0x90).hex())
            if kind=='rectangle':
                matrix,offset,extent,scale=[q.read(q.r[29]+off)for off in (0x10,0x14,0x18,0x1C)]
                row.update(current_position=block(q.r[4],12).hex(),previous_position=block(q.r[5],12).hex(),radius_word=hex(q.r[6]),operation=q.r[7],matrix=block(matrix,64).hex()if matrix else None,offset=block(offset,12).hex(),extent=block(extent,12).hex(),scale=block(scale,12).hex())
            events.append(row);pending.append(row)
        q.native_entry_observer=observe
        report['phase']='native-two-Man-catch-and-hold'
        run(0x80149BA8,og,limit=12000000)
        if q.read(ofp+0x24)!=0xA6:raise ValueError('Native catch initializer did not selectA6')
        frames=[];held=0;incoming_start=None;incoming_saved=None
        for tick in range(45):
            if a.incoming_target and incoming_start is None and struct.unpack('>f',block(og+0x78,4))[0]>=6:
                # One predeclared incoming-opponent trajectory, two source
                # clocks before catch activation. No geometry result selects
                # this timing or modifies positions, velocity or catch data.
                incoming_start=tick;incoming_controller=0x80045228+0xA
                incoming_saved=block(incoming_controller,10)
                q.write(incoming_controller+8,(-80)&0xFF,1)
                report['incoming_target_stimulus']=dict(start_tick=tick,owner_before=state(owner),target_before=state(target),controller_X=-80,planned_updates=4,catch_geometry_selected_timing=False)
            q.capture['tick']=tick;run(0x8000A5E4,limit=12000000)
            row=dict(tick=tick,owner=state(owner),target=state(target));frames.append(row)
            if a.incoming_target and incoming_start is not None:
                report['incoming_target_stimulus'].setdefault('native_updates',[]).append(row)
                if tick==incoming_start+3:
                    q.write(incoming_controller+8,incoming_saved[8],1)
                    if block(incoming_controller,10)!=incoming_saved:raise ValueError('Incoming controller restoration differs')
                    report['incoming_target_stimulus']['controller_restored_at_tick']=tick
            for actor in actors:
                if q.read(actor['gobj']+0x84)!=actor['FP'] or q.read(actor['FP']+8)!=actor['kind'] or q.read(actor['FP']+0x18)!=actor['native_player_num'] or q.read(match+0x20+actor['port']*0x74+0x58)!=actor['gobj']:raise ValueError('Capture participant generation changed')
            if row['owner']['status']==0xA8 and row['owner']['catch']==tg and row['target']['captured_by']==og and any(x['kind']=='CaptureWait' and x['returned']for x in events):held+=1
            if tick%8==0:
                report.update(events=events,frames=frames,capture=q.capture)
                print(json.dumps(dict(tick=tick,owner_status=row['owner']['status'],target_status=row['target']['status'],held=held,geometry_calls=sum(x['kind']=='geometry'for x in events))),flush=True)
                save()
            if held>=3:break
        else:raise ValueError('No genuine paired A8 hold; inspect opportunity/geometry before attribution')
        if pending or any(not row['returned']for row in events):raise ValueError('Unclosed catch/attachment observation')
        geometry=[row for row in events if row['kind']=='geometry' and row['result']]
        stats=[row for row in events if row['kind']=='CatchStat'];captures=[row for row in events if row['kind']=='Capture'];holds=[row for row in events if row['kind']=='SetStatus' and row['args'][:2]==[og,0xA8]]
        if not geometry or len(stats)!=1 or len(captures)!=1 or captures[0]['args'][:2]!=[tg,og] or len(holds)!=1:raise ValueError('Catch lacks true geometry-to-capture/hold chain')
        hold=holds[0];ownLoads=[row for row in events if row['kind']=='FileLoad' and hold['id']in row['ancestry']]
        if ownLoads or hold['local_pose_before']!=hold['local_pose_after']:raise ValueError('DescriptorlessA8 did not retain Pull pose without a new File load')
        hold['descriptor_words']=[q.read(0x80128DD8+0xA8*20+4*k)for k in range(5)]
        if (hold['descriptor_words'][0]>>22)&0x3FF!=0x3FE or hold['owner_after']['motion']!=0xFFFFFFFE:
            raise ValueError('Actual A8 descriptor and selected motion are not native minus2')
        branch=hold.get('motion_sentinel_branch',[])
        if [x['PC']for x in branch]!=['0x800e7544','0x800e79ec'] or branch[0]['word']!='0x10410129' or branch[0]['v0']!='0xfffffffe' or branch[0]['at']!='0xfffffffe':
            raise ValueError('A8 did not execute its exact native minus2 animation-preservation branch')
        if not hold['owner_after']['heavy28']:raise ValueError('Capture did not retain actual heavy28')
        owner_ticks={row['tick']for row in events if row['kind']=='CatchWaitInterrupt' and row['returned'] and row['owner_before']['status']==0xA8 and row['owner_after']['catch']==tg}
        victim_ticks={row['tick']for row in events if row['kind']=='CapturePhysics' and row['returned'] and row['owner_before']['status']==0xA8 and row['target_after']['captured_by']==og}
        if len(owner_ticks&victim_ticks)<3:raise ValueError('Held snapshots lack three actual paired native callbacks')
        heavy=hold['owner_after']['heavy28']
        if q.read(heavy+4)!=og or any(row['owner']['heavy28']!=heavy for row in frames if row['owner']['status']==0xA8):raise ValueError('Held heavy28 generation changed')
        if a.release_held:
            if incoming_start is not None and 'controller_restored_at_tick'not in report['incoming_target_stimulus']:
                raise ValueError('Held release must follow native stimulus restoration')
            before=dict(owner=state(owner),target=state(target));event_start=len(events)
            run(0x80149AC8,og,limit=12000000)
            after=dict(owner=state(owner),target=state(target));suffix=[]
            if after['owner']['status']!=26 or after['target']['status']!=(10 if before['target']['kinetics']==0 else 26):
                raise ValueError('Native abort-release did not take source-correct Fall/Wait branches')
            if any(q.read(fp+off)for fp in (ofp,tfp)for off in (0x840,0x844)):
                raise ValueError('Actual captured-state release left reciprocal links')
            for step in range(8):
                q.capture['tick']=tick+1+step;run(0x8000A5E4,limit=12000000)
                suffix.append(dict(tick=q.capture['tick'],owner=state(owner),target=state(target)))
                if any(q.read(fp+off)for fp in (ofp,tfp)for off in (0x840,0x844)):
                    raise ValueError('Released actors regained catch links')
                for actor in actors:
                    if q.read(actor['gobj']+0x84)!=actor['FP']or q.read(match+0x20+actor['port']*0x74+0x58)!=actor['gobj']:
                        raise ValueError('Release changed actor generations or registration')
            if pending or any(not e['returned']for e in events):raise ValueError('Held-release native return observation incomplete')
            report['native_held_release']=dict(API='0x80149AC8',before=before,after=after,native_events=events[event_start:],suffix=suffix,host_link_or_position_or_status_write=False)
        if a.throw_direction:
            report['phase']='native-held-input-'+a.throw_direction+'-throw'
            event_start=len(events);before=dict(owner=state(owner),target=state(target))
            run(0x800E7F68,og,limit=12000000)
            controller=0x80045228;saved=block(controller,10)
            stimulus=80*before['owner']['LR']*(1 if a.throw_direction=='forward'else -1)
            q.write(controller+8,stimulus&0xFF,1)
            q.capture['tick']=tick+1
            try:run(0x8000A5E4,limit=12000000)
            finally:q.write(controller+8,saved[8],1)
            expected_status=0xA9 if a.throw_direction=='forward'else 0xAA
            expected_clock=14 if a.throw_direction=='forward'else 17
            expected_flag=1 if a.throw_direction=='forward'else 2
            expected_damage=7 if a.throw_direction=='forward'else 8
            if block(controller,10)!=saved or q.read(ofp+0x24)!=expected_status:
                raise ValueError('Native held-input selector did not choose intended throw')
            throw_frames=[dict(tick=q.capture['tick'],owner=state(owner),target=state(target))]
            for step in range(56):
                q.capture['tick']=tick+2+step;run(0x8000A5E4,limit=12000000)
                throw_frames.append(dict(tick=q.capture['tick'],owner=state(owner),target=state(target)))
                if step%8==0:
                    report.update(events=events,throw_frames=throw_frames,capture=q.capture)
                    print(json.dumps(dict(throw_direction=a.throw_direction,tick=q.capture['tick'],owner_status=q.read(ofp+0x24),target_percent=q.read(tfp+0x2C))),flush=True);save()
            thrown=events[event_start:];select=[e for e in thrown if e['kind']=='ThrowSet'];release=[e for e in thrown if e['kind']=='ThrownRelease'];commits=[e for e in thrown if e['kind']=='DamageCommit'];stale=[e for e in thrown if e['kind']=='StaledDamage']
            if pending or any(not e['returned']for e in events):raise ValueError('Native throw observation has unclosed calls')
            if len(select)!=1 or select[0]['args'][:2]!=[og,0] or select[0]['owner_before']['current_stick_x']!=stimulus:
                raise ValueError('Throw did not originate from native consumed held-stick selection')
            if len(release)!=1 or release[0]['args']!=[tg,(-release[0]['owner_LR'] if expected_flag==1 else release[0]['owner_LR'])&0xFFFFFFFF,int(a.throw_direction=='backward'),1] or release[0]['flag2']!=expected_flag:
                raise ValueError('Native throw release ABI/flag/selector differs')
            rel=release[0]
            if rel['descriptor_words']!=[0x34,expected_damage,45,105 if expected_damage==7 else 110,0,65 if expected_damage==7 else 70,0]:
                raise ValueError('Native throw used another descriptor')
            if len(commits)!=1 or commits[0]['args'][:2]!=[tfp,expected_damage]or rel['id']not in commits[0]['ancestry']:
                raise ValueError('Throw-specific native percent commit lacks causal release ancestry')
            direct_stale=[e for e in stale if e['ancestry']and e['ancestry'][-1]==rel['id']]
            if len(direct_stale)!=1 or direct_stale[0]['return_pc']!=0x8014B0E0 or direct_stale[0]['args'][:2]!=[owner['port'],expected_damage]or direct_stale[0]['result']!=expected_damage:
                raise ValueError('Fresh-context native stale damage differs')
            flag=[w for w in q.capture['throw_flag_writes']if w['after']]
            if len(flag)!=1 or flag[0]['after']!=expected_flag or struct.unpack('>f',bytes.fromhex(flag[0]['owner_clock'][2:].zfill(8)))[0]!=expected_clock:
                raise ValueError('Throw release event is not the actual source clock/value')
            reads=[w for w in q.capture['throw_flag_reads']if w['value']]
            clears=[w for w in q.capture['throw_flag_writes']if w['before']==expected_flag and w['after']==0]
            read_path=[w['PC']for w in reads]
            if read_path not in (['0x8014a0dc','0x8014a110'],['0x8014a0fc','0x8014a110'])or any(w['value']!=expected_flag or w['address']!=ofp+0x184 for w in reads)or len(clears)!=1 or clears[0]['PC']!='0x8014a154':
                raise ValueError('Source flag lacks its exact native load/load/clear path')
            if not any(e['kind']=='ThrownPhysics'and e['returned']and e['args'][0]==tg and e['id']<rel['id']and e['ancestry']==rel['ancestry']for e in thrown):
                raise ValueError('Throw release lacks actual preceding native thrown physics')
            positive=[w for w in q.capture['percent_writes']if w['after']>w['before']]
            if len(positive)!=1 or positive[0]['after']-positive[0]['before']!=expected_damage or commits[0]['id']not in positive[0]['ancestry']:
                raise ValueError('Victim percent has unexplained or duplicate positive stores')
            if q.read(tfp+0x2C)!=before['target']['percent']+expected_damage or any(q.read(fp+off)for fp in (ofp,tfp)for off in (0x840,0x844)):
                raise ValueError('Throw damage or final detachment differs')
            if any(f['owner']['status']in(0xA9,0xAA)or f['owner']['catch']or f['target']['captured_by']for f in throw_frames[-8:]):
                raise ValueError('Finite throw did not exit/detach through suffix')
            origin=struct.unpack('>3f',bytes.fromhex(before['target']['position']))
            displacements=[]
            for frame in throw_frames:
                point=struct.unpack('>3f',bytes.fromhex(frame['target']['position']))
                displacements.append(sum((a-b)**2 for a,b in zip(point,origin))**.5)
            travel=max(displacements)
            if travel<150:raise ValueError('Native throw still lacks visible displacement')
            report['native_throw']=dict(passed=True,direction=a.throw_direction,stimulus=stimulus,before=before,events=thrown,frames=throw_frames,actual_percent_damage=expected_damage,source_clock=expected_clock,native_flag_field_offset='0x184',flag_value=expected_flag,direct_throw_stale=direct_stale,other_native_stale_calculations=[e for e in stale if e not in direct_stale],native_suffix_max_displacement=travel,measured_native_displacement=True,knockback_direction_or_GPU_accepted=False)
        if any(block(at,16)!=guard for at in guard_addresses):raise ValueError('Native File guard changed')
        report['native_capture_hold']=dict(passed=True,events=events,link_writes=q.capture['writes'],frames=frames,paired_hold_updates=held,A8_retains_Pull_pose_and_no_new_File=True,no_host_capture_links_or_position_or_status_fields=True,throw_detachment_controller_GPU_or_full_attachment_matrix_accepted=False)
        report.update(passed=True,constructor_executed=True,phase='complete-native-two-Man-catch-Pull-A8-hold')
        if a.throw_direction:report['phase']='complete-native-held-'+a.throw_direction+'-throw-and-damage'
    except BaseException:
        report.update(exception=traceback.format_exc(),events=locals().get('events'),frames=locals().get('frames'),pending=locals().get('pending'),capture=getattr(q,'capture',None),actors=locals().get('actors'),fault_pc=hex(q.pc),registers=[hex(x)for x in q.r],last_calls=[(hex(pc),args)for pc,args in list(q.calls)[-16:]])
        raise
    finally:
        report['seconds']=time.monotonic()-started;save()
    print(json.dumps({k:report[k]for k in ('passed','phase','fighter_id','seconds')}),flush=True)


if __name__=='__main__':main()
