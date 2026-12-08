"""Native fighter-owned placement, owner clearance and attributed self-hit."""
import argparse
from collections import deque
from copy import deepcopy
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
from scripts.bomberman.probe_native_bomb_contact_v5 import Cpu,InitRom
from scripts.bomberman.runtime.verify_native_heap import relocation_size
from scripts.bomberman.prepare import load_folder
import jointattrs as J


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--scenario',choices=('self-hit',),default='self-hit')
    a = p.parse_args()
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
    report = dict(schema='bomberman-native-default-stage-item-factory-versioned-neutral-bomb-fighter-contact-v5', passed=False, phase='setup',
        rom_sha256=build['rom_sha256'], symbols_sha256=sha(a.capture / 'symbols.log'), fighter_id=own,
        no_live_RAM_seed=True, no_fabricated_FP=True, constructor_executed=False,
        actual_Jet_moveset_or_item_or_GPU_or_gameplay_accepted=False,
        boundaries=['Exact ROM DMA', 'VPK decompression', 'recursive File size service during native all-fighter size scan only',
                    'libc bzero', 'native particle bank loader and pools execute; ROM DMA is the boundary'])
    report['native_initialization_context'] = q.initialization_receipt
    report['finite_double_adapter_sha256'] = sha(ROOT / 'scripts/bomberman/native_double_cpu_v1.py')
    report['declared_CP0_Status'] = hex(q.cp0_status)
    report['CP0_scope'] = 'Status moves and IE bit only; native nonblocking queue operations; no interrupt delivery/thread switching'
    report['interrupt_adapter_sha256'] = sha(ROOT / 'scripts/bomberman/native_interrupt_cpu_v1.py')
    report['double_word_order'] = 'FR0 even=low, odd=high; NEC VR43XX manual p590'
    started = time.monotonic()
    def save():
        (a.output / 'actor.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    def run(entry, a0=None, a1=0, a2=0, a3=0, limit=4000000):
        report['entry'] = hex(entry)
        if entry in q.traps or q.read(entry, instruction=True) != rom.word(entry):
            raise ValueError('Native required entry trapped or differs from matching ROM')
        q.r[5:8] = [a1, a2, a3]
        q.run(entry, a0=a0, limit=limit)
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
        run(0x800D7194, 2, 1)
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
        q.write(0x800A4D08+4,1,1);q.write(0x800A4D08+5,0,1)
        q.write(0x800A4D08+0x20+2,0,1);q.write(0x800A4D08+0x20+3,2,1)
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
            match=hex(match),stage=q.read(match+1,1),declared_scene_input=0x16,stage_input='native copied default scene',video_and_task_startup_executed=False))
        q.r[29]=0x81301000
        report['phase']='native-game-placement-and-ground-state-init'
        run(0x800EC130,limit=12000000)
        report['phase']='native-complete-MP-initializer'
        run(0x800FC284,limit=12000000)
        report['subsystem_phases'].append(dict(name='MP-complete-init',entry='0x800FC284',returned=True,heap_after=hex(q.read(0x800465F4))))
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
        report['phase']='native-neutral-bomb-factory'
        pos,vel=0x81005000,0x81005010
        run(0x800FAF64,0,pos)
        for i in range(3):q.write(vel+i*4,0)
        report['phase']='native-nonDemo-Man-DK-construction'
        diagnostic_audio=[]
        # The independent controller thread is outside gcRunAll. Observe its
        # outgoing rumble-dispatch API, like the sound-queue boundary; do not
        # execute an uninitialized OS controller queue or synthesize a motor.
        controller_dispatch=[]
        def controller_boundary(c):
            if c.r[4] not in range(4) or c.r[5] not in (0,1,2):
                raise ValueError('Unexpected native rumble-dispatch API input')
            controller_dispatch.append(dict(tick=getattr(c,'life',{}).get('tick',-1),port=c.r[4],command=c.r[5]))
        q.traps[0x800043C0]=controller_boundary
        report['controller_thread_dispatch_boundary']=controller_dispatch
        report['boundaries'].append('syControllerUpdateRumbleEvent outgoing controller-thread dispatch; port/command recorded, physical controller I/O omitted')
        def audio_boundary(c):diagnostic_audio.append(c.r[4]);c.r[2]=0
        q.traps[0x800269C0]=audio_boundary
        run(0x801156E4,limit=12000000) # Actual gmRumbleMakeActor precedes ftPublic in VS setup.
        if not q.read(0x801319F4):raise ValueError('Native rumble player links not initialized')
        run(0x801653E0,limit=12000000) # Actual ftPublicMakeActor, as in VS setup.
        victim_kind=own
        run(0x800D786C,victim_kind)
        anim=run(0x800D78B4,victim_kind)
        victim_data=q.read(0x80116E10+victim_kind*4)
        anim_size=q.read(victim_data+0x74)
        desc=0x81004000
        default=rom.block(0x80116DD0,0x40)
        for i,value in enumerate(default):q.write(desc+i,value,1)
        q.write(desc,victim_kind)
        run(0x800FAF64,0,desc+4)
        # Actual compiler consumes signed byte+1F for the skip-entry flag.
        if rom.word(0x800D8728)!=0x82CF001F or rom.word(0x800D872C)!=0x05E10007:
            raise ValueError('Exact native skip-entry flag consumer changed')
        q.write(desc+0x1F,q.read(desc+0x1F,1)|0x80,1)
        q.write(desc+0x1B,q.read(match+7,1),1)
        q.write(desc+0x28,0) # Native Man0, not Demo3.
        q.write(desc+0x2C,0x80045228) # Primary gSYControllerDevices[0], neutral device input.
        q.write(desc+0x38,anim)
        process_start=len(q.native_processes)
        victim=run(0x800D7F3C,desc,limit=12000000)
        fp=q.read(victim+0x84)
        if not fp or q.read(fp+8)!=victim_kind or q.read(fp+0x20)!=0:
            raise ValueError('Native non-Demo fighter identity differs')
        run(0x800E7C4C,0,victim,limit=12000000)
        report['native_registration_observation']=dict(victim=hex(victim),player_cell=hex(q.read(match+0x20+0x58)),fighter_link_head=hex(q.read(0x800466FC)))
        if rom.word(0x800D7F6C)!=0x24060003:raise ValueError('Exact native Fighter common-link argument changed')
        if q.read(match+0x20+0x58)!=victim or q.read(0x800466FC)!=victim:
            raise ValueError('Native player/fighter-list registration was not published')
        processes=[row for row in q.native_processes[process_start:] if int(row['gobj'],16)==victim]
        if len(processes)!=6 or {row['priority'] for row in processes}!={0,1,2,3,4,5}:
            raise ValueError('Non-Demo fighter did not register six native battle processes')
        report['constructor_executed']=True
        report['native_victim']=dict(gobj=hex(victim),fp=hex(fp),kind=victim_kind,pkind=0,
            default_descriptor=default.hex(),submitted_descriptor=block(desc,0x40).hex(),
            animation_heap=hex(anim),animation_heap_bytes=anim_size,controller='gSYControllerDevices[0] neutral device API input',
            registration=hex(q.read(match+0x20+0x58)),processes=processes,
            status_after_constructor=q.read(fp+0x24),percent_after_constructor=q.read(fp+0x2C))
        if rom.word(0x800E3BA4)!=0x8C8F05AC or rom.word(0x800E3BB0)!=0x8C9805B4 or rom.word(0x800E3BBC)!=0x8C9905B8:
            raise ValueError('Exact native normal-hitstatus predicate consumers changed')
        q.contact=dict(gobj=victim,fp=fp,own_gobj=None,own_ip=None,pending=[],event_serial=0,epoch_serial=0,current_epoch=None,item_search_serial=0,current_item_search=None,item_searches=[],queue_version=0,pending_damage=None,completed_damage=[],queue_writes=[],hitlog_writes=[],own_progress=[],searches=[],broadphase=[],geometry=[],candidates=[],stats=[],params=[],commits=[])
        report['victim_hurt_eligibility']=dict(hitstatus=[q.read(fp+off) for off in (0x5AC,0x5B4,0x5B8)],
            timers=[q.read(fp+off) for off in (0x5A4,0x5A8,0x5B0)],neutral_controller=block(0x80045228,10).hex(),
            hurt_parts=[dict(index=i,hitstatus=q.read(fp+0x5BC+i*44),joint=q.read(fp+0x5BC+i*44+8)) for i in range(11)])
        if report['victim_hurt_eligibility']['neutral_controller'] != '00'*10:
            raise ValueError('Native Man controller input is not neutral')
        if report['victim_hurt_eligibility']['hitstatus']!=[1,1,1]:raise ValueError('Native actor is not normally vulnerable')
        report['phase']='native-Man-DK-three-scheduler-ticks'
        report['native_victim']['ticks']=[]
        for tick in range(3):
            run(0x8000A5E4,limit=12000000)
            if q.read(victim+0x84)!=fp or q.read(fp+8)!=victim_kind or q.read(fp+0x20)!=0:
                raise ValueError('Born native Man fighter generation changed')
            report['native_victim']['ticks'].append(dict(tick=tick,status=q.read(fp+0x24),percent=q.read(fp+0x2C)))
        grounded=[]
        for tick in range(60):
            grounded.append(dict(tick=tick,kinetics=q.read(fp+0x14C),status=q.read(fp+0x24)))
            if q.read(fp+0x14C)==0:break
            run(0x8000A5E4,limit=12000000)
        else:raise ValueError('No genuine ground opportunity for owned place API')
        report['native_ground_opportunity']=grounded
        original_owner=dict(gobj=victim,FP=fp,kind=victim_kind,pkind=0,port=q.read(fp+0xD,1),team=q.read(fp+0xC,1))
        births=[];pending=[];clearances=[]
        descriptor=labels['Bomberman.BombermanBomb.item_info_array']
        def owner_fields(ip):
            return dict(owner=q.read(ip+8),team=q.read(ip+0x14,1),port=q.read(ip+0x15,1),creator_FP=q.read(ip+0x354),flags=q.read(ip+0x2CF,1))
        def observe(pc):
            if pending and pc==pending[-1]['return_pc'] and q.r[29]==pending[-1]['sp']:
                row=pending.pop();row['returned']=True
                if row['kind']=='factory':row['result']=q.r[2]
                else:row.update(after=owner_fields(q.contact['own_ip']),event_serial_after=q.contact['event_serial'])
            if pc==0x8016E174 and q.r[4]==victim and q.r[5]==descriptor:
                row=dict(kind='factory',parent=q.r[4],descriptor=q.r[5],position=block(q.r[6],12).hex(),velocity=block(q.r[7],12).hex(),return_pc=q.r[31],sp=q.r[29],returned=False)
                births.append(row);pending.append(row)
            if pc==0x8017279C and q.contact.get('own_gobj') is not None and q.r[4]==q.contact['own_gobj']:
                row=dict(kind='owner-clear',api=hex(pc),IT=q.contact['own_ip'],gobj=q.r[4],tick=q.life['tick'],before=owner_fields(q.contact['own_ip']),return_pc=q.r[31],sp=q.r[29],returned=False,event_serial_before=q.contact['event_serial'])
                clearances.append(row);pending.append(row)
        q.native_entry_observer=observe
        report['victim_states']=[]
        before_birth_nodes=[];at=q.read(0x8018D094)
        while at:
            if at in before_birth_nodes or at not in nodes:raise ValueError('Native post-GR Item free chain invalid')
            before_birth_nodes.append(at);at=q.read(at)
        if not before_birth_nodes:raise ValueError('Native stage used every Item slot before requested bomb spawn')
        report['native_post_GR_Item_baseline']=dict(free_slots=len(before_birth_nodes),free_nodes=[hex(x) for x in before_birth_nodes],stage_occupied_slots=len(nodes)-len(before_birth_nodes))
        process_start=len(q.native_processes)
        release_input=dict(entry=hex(labels['Bomberman.BombermanBomb.release_']),mode=1,
            owner_position=block(q.read(victim+0x74)+0x1C,12).hex(),LR=signed(q.read(fp+0x44)),kinetics=q.read(fp+0x14C))
        item=run(labels['Bomberman.BombermanBomb.release_'],victim,1,limit=12000000)
        release_input.update(returned=True,result=item)
        if len(births)!=1 or pending or not births[0]['returned'] or births[0]['result']!=item:
            raise ValueError('Owned release did not complete one matching native factory birth')
        if births[0]['velocity']!=struct.pack('>3f',0,-8,0).hex():raise ValueError('Native place velocity differs')
        # Copy the observed factory input into diagnostic scratch only; the
        # already constructed Item/DObj and live fighter remain untouched.
        for i,value in enumerate(bytes.fromhex(births[0]['position'])):q.write(pos+i,value,1)
        if not item:raise ValueError('Genuine native Bomberman factory returned NULL')
        ip=q.read(item+0x84);dobj=q.read(item+0x74)
        if ip!=before_birth_nodes[0] or (ip-pool)%stride or ip not in nodes or not dobj or q.read(ip+0x2C0)!=180 or q.read(ip+0x2D4)!=q.read(q.read(data+0x3C))+0x40:
            raise ValueError('Genuine native bomb pool/visual/fuse/attribute initialization differs')
        ejections=[row for row in q.root_ejections if int(row['gobj'],16)==item]
        if len(ejections)!=1 or not int(ejections[0]['child'],16) or ejections[0]['root_DL']!='0x0':
            raise ValueError('Native disposable-root/visual-child construction was not observed')
        ejection=ejections[0]
        if dobj!=int(ejection['child'],16) or q.read(dobj+4)!=item or q.read(dobj+0x14)!=int(ejection['parent_sentinel'],16):
            raise ValueError('Native root ejection did not promote the original visible child')
        if q.read(0x80046A30)!=int(ejection['root'],16):
            raise ValueError('Actual native DObj allocator did not recover the temporary wrapper')
        resource=json.loads((a.capture/'inputs/source-manifest.json').read_bytes())['bomb']['owned_Hero_fireball']
        expected_dl=q.read(q.read(data+0x3C))+resource['native_Item_tree']['visible_child_DL']
        if q.read(dobj+0x50)!=expected_dl:raise ValueError('Native surviving child flight DL identity differs')
        if block(dobj+0x1C,12)!=block(pos,12) or block(dobj+0x30,12)!=bytes(12) or block(dobj+0x40,12)!=struct.pack('>3f',1,1,1):
            raise ValueError('Native promoted visual child lost factory position or identity rotation/scale')
        report['native_root_promotion']=dict(before=ejection,after=dict(gobj=hex(item),root=hex(dobj),parent_sentinel=hex(q.read(dobj+0x14)),
            DL=hex(q.read(dobj+0x50)),recovered_wrapper_free_head=hex(q.read(0x80046A30))),unchanged_native_ejection_executed=True,native_promoted_transform_matches_factory_inputs=True)
        after_spawn=[];at=q.read(0x8018D094)
        while at:
            if at in after_spawn or len(after_spawn)>=16:raise ValueError('Post-spawn Item free chain cyclic/overlong')
            after_spawn.append(at);at=q.read(at)
        if len(after_spawn)!=len(before_birth_nodes)-1 or ip in after_spawn or set(after_spawn)!=set(before_birth_nodes)-{ip}:raise ValueError('Native spawn did not consume exactly its own pool slot')
        registered=q.native_processes[process_start:]
        if not any(int(row['gobj'],16)==item and int(row['function'],16)==0x8016F534 for row in registered):
            raise ValueError('Native factory did not register the actual Item main dispatcher')
        ownership=owner_fields(ip)
        if ownership['owner']!=victim or ownership['creator_FP']!=fp or ownership['team']!=original_owner['team'] or ownership['port']!=original_owner['port']:
            raise ValueError('Native wrapper ownership differs from original live owner generation')
        report['native_owner_birth']=dict(owner=original_owner,release_input=release_input,
            descriptor_from_symbols=descriptor,factory=births[0],after_release_wrapper=ownership,
            no_scheduler_between_factory_and_binding=True,explicit_release_API_mode=1,source_place_or_input_accepted=False)
        report['native_item']=dict(gobj=hex(item),ip=hex(ip),DObj=hex(dobj),parent=hex(victim),
            native_release_factory_position=[struct.unpack('>f',block(pos+i*4,4))[0] for i in range(3)],native_registered_processes=registered)
        report['phase']='native-natural-Item-gcRunAll-lifecycle'
        def free_nodes():
            out=[];at=q.read(0x8018D094)
            while at:
                if at in out or len(out)>=16 or at not in nodes:raise ValueError('Native Item free chain invalid')
                out.append(at);at=q.read(at)
            return out
        def active_processes():
            out=[];seen=set()
            for priority in range(6):
                at=q.read(0x800466D0+priority*4)
                while at:
                    if at in seen or len(seen)>=512:raise ValueError('Native process queues cyclic/overlong')
                    seen.add(at)
                    if q.read(at+0x10)!=priority:raise ValueError('Native process priority membership mismatch')
                    out.append(dict(address=at,priority=priority,kind=q.read(at+0x14,1),owner=q.read(at+0x18),function=q.read(at+0x1C)))
                    at=q.read(at+8)
            return out
        initial_processes=active_processes()
        own_processes=[row for row in initial_processes if row['owner']==item]
        if len(own_processes)!=3 or {row['priority'] for row in own_processes}!={0,1,3} or any(row['kind']!=1 for row in own_processes):
            raise ValueError('Native born Item does not own expected three function-process registrations')
        common=[]
        # Bounds/address producers are exact words from this compiled scheduler.
        if rom.word(0x8000A61C)!=0x263166F0 or rom.word(0x8000A618)!=0x26526774:
            raise ValueError('Actual native common-link inventory range changed')
        for link in range(33):
            at=q.read(0x800466F0+link*4);seen=set()
            while at:
                if at in seen or len(seen)>=512:raise ValueError('Native GObj links cyclic/overlong')
                seen.add(at);common.append(dict(address=hex(at),link=link,func_run=hex(q.read(at+0x14))))
                at=q.read(at+4)
        entry_map={0x8016F534:'Item-main',0x801728D4:'Item-destroy',
            labels['Bomberman.BombermanBomb.main_']:'Bom-fuse',labels['Bomberman.BombermanBomb.blast_main_']:'Bom-blast'}
        for row in own_processes:
            if row['function']!=0x8016F534:entry_map[row['function']]='Item-priority'+str(row['priority'])
        born_fuse=q.read(ip+0x2C0)
        q.contact['own_gobj']=item;q.contact['own_ip']=ip
        q.life=dict(serial=1,state='LIVE',gobj=item,ip=ip,dobj=dobj,kind=q.read(ip+0x0C),attr=q.read(ip+0x2D4),entries=entry_map,tick=-1,events=[])
        audio=[]
        def sound_boundary(c):
            audio.append(dict(tick=q.life['tick'],sound=c.r[4],caller=hex(c.r[31]-8)));c.r[2]=0
        q.traps[0x800269C0]=sound_boundary
        frames=[];after_retire=0;frame_counter_before=q.read(0x8003CB30)
        destroy_opcode=0x0C000000|((0x801728D4>>2)&0x3FFFFFF)
        update_destroy_sites=[at for at in range(0x8016F534,0x8016F900,4) if rom.word(at)==destroy_opcode]
        if not update_destroy_sites:raise ValueError('Native update-true destruction call-site absent')
        for tick in range(born_fuse+18+8+64):
            q.life['tick']=tick
            run(0x8000A5E4,limit=12000000)
            active=active_processes();free=free_nodes()
            if q.read(victim+0x84)!=fp or q.read(fp+8)!=victim_kind or q.read(fp+0x20)!=0 or q.read(match+0x20+0x58)!=victim:
                raise ValueError('Original owner generation changed during owned bomb lifecycle')
            victim_state=dict(tick=tick,status=q.read(fp+0x24),percent=q.read(fp+0x2C),
                hitstatus=[q.read(fp+off) for off in (0x5AC,0x5B4,0x5B8)],timers=[q.read(fp+off) for off in (0x5A4,0x5A8,0x5B0)])
            report['victim_states'].append(victim_state)
            if tick%16==0:
                print(json.dumps(dict(scenario=a.scenario,tick=tick,percent=victim_state['percent'],own_state=q.life['state'])),flush=True)
                save()
            if q.life['state']=='LIVE':
                if ip in free or len(free)!=len(before_birth_nodes)-1 or q.read(item+0x84)!=ip or q.read(item+0x74)!=dobj:
                    raise ValueError('Born Item generation silently disappeared or changed')
                live_procs=[row for row in active if row['owner']==item]
                if {row['address'] for row in live_procs}!={row['address'] for row in own_processes}:
                    raise ValueError('Live native Item process generations changed')
                frames.append(dict(tick=tick,fuse=q.read(ip+0x2C0),phase=q.read(ip+0x350),attack=q.read(ip+0x10C),
                    DL=hex(q.read(dobj+0x50)),position=[struct.unpack('>f',block(dobj+0x1C+i*4,4))[0] for i in range(3)]))
            elif q.life['state']=='RETIRING':
                if set(free)!=set(before_birth_nodes) or len(free)!=len(before_birth_nodes) or any(row['address'] in {x['address'] for x in own_processes} or row['owner']==item for row in active):
                    raise ValueError('Native retirement did not release/unlink exact Item generation')
                q.life['state']='RETIRED';report['retirement_tick']=tick
            else:
                after_retire+=1
                if after_retire==8:break
        else:raise ValueError('Bounded genuine scheduler run did not complete natural retirement plus suffix')
        events=q.life['events'];counts={name:sum(row['entry']==name for row in events) for name in entry_map.values()}
        if counts['Bom-fuse']!=180 or counts['Bom-blast']!=18 or counts['Item-destroy']!=1 or counts['Item-main']<198:
            raise ValueError('Actual natural native scheduler fuse/blast/destroy counts differ')
        retirement=q.life['retirement']
        if int(retirement['caller'],16)!=min(update_destroy_sites) or retirement['phase']!=1 or retirement['fuse']!=0:
            raise ValueError('Retirement did not come from the natural expired blast update')
        phase_frames=[row for row in frames if row['phase']==1]
        phase_counts=[sum(int(row['DL'],16)==q.read(q.read(data+0x3C))+part['display_list_offset'] for row in phase_frames) for part in resource['phases']]
        if any(value<baseline for value,baseline in zip(phase_counts,[3,5,5,3,1,1])):
            raise ValueError('Scheduler-visible fireball phases/attack duration differ')
        if any(block(at,16)!=guard for at in guard_addresses):raise ValueError('Native File guard changed during natural lifecycle')
        report['native_scheduler_lifecycle']=dict(passed=True,generation_serial=1,
            born=dict(gobj=hex(item),IT=hex(ip),pool_slot=(ip-pool)//stride,DObj=hex(dobj),fuse=born_fuse),
            initial_common_links=common,initial_processes=initial_processes,own_processes=own_processes,
            callbacks=events,callback_counts=counts,alive_after_update_states=frames,phase_visible_counts=phase_counts,
            damaging_scheduler_iterations=sum(bool(row['attack']) for row in phase_frames),effective_damaging_updates=1+sum(row['entry']=='Bom-blast' and row['fuse']>=17 for row in events),natural_retirement=retirement,post_retirement_scheduler_ticks=after_retire,
            final_free_slots=len(free_nodes()),frame_counter_before=frame_counter_before,frame_counter_after=q.read(0x8003CB30),
            sound_service_boundary=audio,no_fuse_or_position_or_process_pointer_seeding=True,
            scope='Native gcRunAll advances actual registered particle, Castle ground, Item and effect processes after genuine GR initialization; full SC frame/video orchestration omitted',
            full_stage_gameplay_GPU_or_hardware_accepted=False)
        report['native_item'].update(natural_scheduler_retirement_complete=True,explicit_destroy_call_used=False)
        report['contact_observations']=q.contact
        c = q.contact
        if q.cp0_status != 0x2000FF01:
            raise ValueError('Native interrupt primitives did not restore declared Status')
        if c['pending'] or c['pending_damage'] is not None or c['current_item_search'] is not None or c['current_epoch'] is not None:
            raise ValueError('Unclosed native function/damage lineage at observation end')
        if any(not row['returned'] for key in ('searches','item_searches','broadphase','geometry','candidates','stats','params','commits') for row in c[key]):
            raise ValueError('A native attribution call has no observed natural return')
        for search in c['searches']:
            resets=[row for row in c['hitlog_writes'] if row['epoch']==search['epoch'] and row['value']==0]
            if len(resets)!=1:
                raise ValueError('SearchAll did not execute exactly one native HitLog reset')
        progress=c['own_progress']
        if [row['before']['fuse'] for row in progress if row['callback']=='Bom-fuse']!=list(range(180,0,-1)):
            raise ValueError('Native fuse callbacks did not progress180 to1')
        if [row['before']['fuse'] for row in progress if row['callback']=='Bom-blast']!=list(range(18,0,-1)):
            raise ValueError('Native blast callbacks did not progress18 to1')
        progress_blast=[row['after'] for row in progress if row['after']['phase']==1 and row['after']['fuse']>0]
        effective_phase_counts=[sum(row['DL']==q.read(q.read(data+0x3C))+part['display_list_offset'] for row in progress_blast) for part in resource['phases']]
        if effective_phase_counts!=[3,5,5,3,1,1] or sum(bool(row['attack']) for row in progress_blast)!=3:
            raise ValueError('Actual progress callbacks changed visual/damaging phase durations')
        report['native_progress_phase_counts']=effective_phase_counts
        own_candidates=[row for row in c['candidates'] if row.get('item')==item and row.get('IT')==ip]
        own_stats=[row for row in c['stats'] if any(hit['attacker']==item for hit in row['rows'])]
        own_geometry=[row for row in c['geometry'] if row['IT']==ip and row['attack']==ip+0x10C]
        own_broad=[row for row in c['broadphase'] if row['IT']==ip and row['attack']==ip+0x10C]
        contributions=[merge for completed in c['completed_damage'] for merge in completed['merges']]
        positive_commits=[row for row in c['commits'] if row['after_percent']>row['before_percent']]
        candidate_by_id={row['id']:row for row in c['candidates']}
        own_merges=[row for row in contributions if candidate_by_id[row['candidate_id']] in own_candidates]
        other_merges=[row for row in contributions if row not in own_merges]
        def eligible(event, hurt=False):
            fields=event['eligibility']
            return fields['hitstatus']==[1,1,1] and fields['timers']==[0,0,0] and fields['controller']=='00'*10 and (not hurt or fields['hurt_status']==1)
        chain=None
        if a.scenario=='self-hit':
            if len(own_merges)!=1 or other_merges or len(positive_commits)!=1 or len(own_stats)!=1:
                raise ValueError('Native contact lacks a single isolated own damage contribution/commit')
            merge=own_merges[0];candidate=candidate_by_id[merge['candidate_id']]
            geometry=[row for row in own_geometry if row['epoch']==candidate['epoch'] and row['item_search_id']==candidate['item_search_id'] and row['id']<candidate['id'] and row['attack_id']==candidate['attack_id'] and row['hurt']==candidate['hurt']]
            matches=[row for row in candidate['inserted_rows'] if row['attacker']==item and row['attack']==ip+0x10C and row['attack_id']==candidate['attack_id'] and row['hurt']==candidate['hurt']]
            if len(matches)!=1 or not geometry or not geometry[-1]['result'] or not eligible(candidate,True) or not eligible(geometry[-1],True):
                raise ValueError('Own queue contribution lacks eligible true geometry and exact inserted HitLog')
            stats=own_stats[0]
            if stats['epoch']!=candidate['epoch'] or matches[0] not in stats['rows']:
                raise ValueError('Native Stats did not consume the exact own HitLog in its search epoch')
            consumed=[row for row in c['completed_damage'] if merge in row['merges']]
            if len(consumed)!=1:
                raise ValueError('Own pending queue version did not have one native consumption')
            consumed=consumed[0];commit=positive_commits[0]
            if commit['params_id']!=consumed['consumed_by'] or commit['pending_damage'] is None or commit['pending_damage']['version']!=consumed['version'] or commit['damage']!=consumed['queue'] or commit['queue_version_before']!=consumed['version']:
                raise ValueError('Applied native damage does not consume the attributed queue version')
            if merge['delta']!=12 or commit['damage']!=12 or commit['after_percent']-commit['before_percent']!=12:
                raise ValueError('Actual neutral-bomb damage differs from authored12-percent contract')
            chain=dict(geometry_id=geometry[-1]['id'],candidate_id=candidate['id'],search_epoch=candidate['epoch'],stats_id=stats['id'],
                pending_version=consumed['version'],params_id=commit['params_id'],commit_id=commit['id'],applied_percent=12,
                knockback_source_accepted=False,all_Stats_rows_preserved=True)
        else:
            eligible_rejections=[row for row in own_broad+own_geometry if not row['result'] and eligible(row)]
            if own_candidates or own_stats or own_merges or positive_commits or any(row['result'] for row in own_geometry) or not eligible_rejections:
                raise ValueError('Native distant scenario lacks an eligible actual geometric rejection')
        if len(births)!=1 or pending or len(clearances)!=1 or not clearances[0]['returned']:
            raise ValueError('Owned bomb lacks one completed native owner-clear transaction')
        cleared=clearances[0]
        if cleared['before']['owner']!=victim or cleared['after']['owner']!=0 or cleared['after']['team']!=4 or cleared['after']['creator_FP']!=fp or cleared['after']['port']!=ownership['port'] or cleared['after']['flags']!=(cleared['before']['flags']|0x80):
            raise ValueError('Native owner-clear fields differ from the exact native API')
        if chain['candidate_id']<=cleared['event_serial_after']:raise ValueError('Accepted self-contact preceded native owner clearance')
        audio_contract=json.loads((a.capture/'inputs/source-manifest.json').read_bytes()).get('owned_audio')
        if audio_contract is not None:
            binding=json.loads((a.capture/'audio-readback.json').read_bytes())
            if not binding['passed'] or binding['ROM_sha256']!=build['rom_sha256']:
                raise ValueError('Matching independently followed compiled audio binding required')
            sound_id=int(binding['generated_FGM_id'],16)
            callsite=binding['one_shot_call'][0]['pc']
            own_audio=[row for row in audio if row['caller']==callsite]
            if len(own_audio)!=1 or own_audio[0]['sound']!=sound_id or own_audio[0]['tick']!=cleared['tick']:
                raise ValueError('Natural detonation did not queue exactly its independently resolved Hero sound')
            report['native_Hero_audio_binding']=dict(passed=True,call=own_audio[0],binding_sha256=sha(a.capture/'audio-readback.json'),RSP_mixed_playback_accepted=False)
        report['native_owner_self_hit']=dict(passed=True,original_owner=original_owner,birth=report['native_owner_birth'],clearance=cleared,causal_chain=chain,controller_input_or_stock_generation_accepted=False)
        report['diagnostic_trace_rings_are_not_authoritative_proof_events']=True
        report['native_damage_attribution']=dict(scenario=a.scenario,causal_chain=chain,own_candidate_attempts=len(own_candidates),
            own_geometry_calls=len(own_geometry),own_broadphase_calls=len(own_broad),completed_damage_versions=c['completed_damage'],
            positive_commits=len(positive_commits),unaccounted_queue_changes=0,knockback_source_accepted=False,
            owner_constructor_MapSpawn_index=0,bomb_position_source='native owned release mode1 factory input',
            no_fighter_position_or_hurt_or_vulnerability_write=True)
        report['phase']='complete-native-fighter-'+a.scenario+'-and-natural-Item-lifecycle'
        report.update(passed=True,native_aux_publication_writes=q.aux_writes,screen=0x16,native_FT_allocation_flags=2,
            no_explicit_aux_repair_load_or_pointer_seed=True,
            captured_context='Native stage/particle/Item/Man-Bomberman owned-place API+self-hit; full video/task scene startup omitted',
            prior_V1_constructor_context_fault_retained=True,
            missing_own_aux_observed=False,native_owned_aux_publication_accepted=True,
            full_battle_startup_Item_or_GPU_accepted=False)
    except BaseException:
        if getattr(q,'contact',None):
            report['victim_at_fault'] = dict(percent=q.read(q.contact['fp']+0x2C),status=q.read(q.contact['fp']+0x24),queue=q.read(q.contact['fp']+0x7F0),knockback=q.read(q.contact['fp']+0x7E0))
        report.update(exception=traceback.format_exc(), fault_pc=hex(q.pc), registers=[hex(x) for x in q.r], fpu_registers=[hex(x) for x in q.f], life_observations=getattr(q,'life',None), contact_observations=getattr(q,'contact',None),
            last_calls=[(hex(pc), args) for pc, args in list(q.calls)[-16:]])
        raise
    finally:
        report['seconds'] = time.monotonic() - started
        save()
    print(json.dumps({k: report[k] for k in ('passed', 'phase', 'fighter_id', 'seconds', 'constructor_executed')}), flush=True)


if __name__ == '__main__':
    main()
