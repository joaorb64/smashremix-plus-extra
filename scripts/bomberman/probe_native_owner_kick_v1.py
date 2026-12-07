"""Real Bomberman grounded kick through native release APIs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from tests.blitz_mips import symbols, signed
import tests.css_native_files as FILES
from scripts.bomberman.probe_native_suit_materials_v9 import LocalCpu, LocalRom
from scripts.bomberman.runtime.verify_native_heap import relocation_size
from scripts.bomberman.prepare import load_folder
import jointattrs as J


class InitRom(LocalRom):
    def offset(self,address):
        if 0x800A1980<=address<0x800A44D0:return address-0x800612B0
        if 0x80131B00<=address<0x8018CF80:return address-0x800855C0
        if 0x8018D0C0<=address<0x8018E480:return address-0x80083110
        return super().offset(address)


class Cpu(LocalCpu):
    def read(self, address, size=4, instruction=False):
        value=super().read(address,size,instruction=instruction)
        pending=getattr(self,'factory_pending',[])
        if instruction and pending and address==pending[-1]['return_pc'] and self.r[29]==pending[-1]['sp']:
            row=pending.pop();row['result']=self.r[2];row['returned']=True
        return value

    def malloc_observe(self, pc):
        if not getattr(self, "observe_alloc", False): return
        if pc == 0x80004980:
            self.alloc_calls.append(dict(bytes=self.r[4], alignment=self.r[5], heap_before=hex(self.read(0x800465F4)),callsite=hex(self.r[31]-8)))
    def write(self, address, value, size=4):
        if hasattr(self,'aux_watch') and address in self.aux_watch:
            self.aux_writes.append(dict(pc=hex(self.pc),address=hex(address),value=hex(value),size=size))
        result=super().write(address,value,size)
        if getattr(self,'status_watch',False) and address in (0x800D62F8,0x800D6304):
            idx=0 if address==0x800D62F8 else 1
            self.status_peaks[idx]=max(self.status_peaks[idx],value)
        return result
    def ordinary(self, pc):
        self.malloc_observe(pc)
        if pc==0x8016E174 and getattr(self,'factory_observe',False):
            def data(at):
                memory,off=self.region(at,12)
                return bytes(memory[off:off+12]).hex()
            row=dict(ordinal=len(self.factory_calls),parent=self.r[4],descriptor=self.r[5],
                position=data(self.r[6]),velocity=data(self.r[7]),flags=self.read(self.r[29]+0x10),
                return_pc=self.r[31],sp=self.r[29],returned=False)
            self.factory_calls.append(row);self.factory_pending.append(row)
        life=getattr(self,'life',None)
        if life and pc in life['entries'] and self.r[4]==life['gobj']:
            if life['state']!='LIVE':raise ValueError('Stale Item callback after native retirement')
            ip=life['ip'];obj=life['gobj'];proc=self.read(0x80046A60)
            if self.read(obj+0x84)!=ip or self.read(obj+0x74)!=life['dobj'] or self.read(ip+0x0C)!=life['kind'] or self.read(ip+0x2D4)!=life['attr']:
                raise ValueError('Native callback no longer belongs to born Item generation')
            if not proc or self.read(proc+0x18)!=obj:raise ValueError('Item callback did not enter through native scheduler process ownership')
            row=dict(tick=life['tick'],entry=life['entries'][pc],pc=hex(pc),process=hex(proc),
                fuse=self.read(ip+0x2C0),phase=self.read(ip+0x350),attack=self.read(ip+0x10C),DL=hex(self.read(life['dobj']+0x50)))
            life['events'].append(row)
            if pc==0x801728D4:
                life['state']='RETIRING';life['retirement']=dict(row,caller=hex(self.r[31]-8))
        if pc==0x800C9424 and getattr(self,'record_processes',False):
            root=self.r[4];child=self.read(root+0x10)
            self.root_ejections.append(dict(root=hex(root),child=hex(child),parent_sentinel=hex(self.read(root+0x14)),
                gobj=hex(self.read(root+4)),root_DL=hex(self.read(root+0x50)),child_DL=hex(self.read(child+0x50)) if child else None))
        if pc==0x80008188 and getattr(self,'record_processes',False):
            self.native_processes.append(dict(gobj=hex(self.r[4]),function=hex(self.r[5]),kind=self.r[6],priority=self.r[7]))
        if pc == 0x800C8DB4:
            setup = self.read(self.r[29] + 0x10)
            if not hasattr(self, 'joint_setup_calls'): self.joint_setup_calls = []
            self.joint_setup_calls.append(dict(root=self.r[4], common=self.r[5], detail=self.r[6], joint_array=self.r[7], setup_pointer=setup, setup_words=[self.read(setup+i*4) for i in range(2)]))
        ins = self.read(pc, instruction=True)
        if ins>>26==17 and ins>>21&31==16 and ins&63==5:
            self.pc=pc;source=ins>>11&31;target=ins>>6&31
            if self.f[source]&0x7F800000==0x7F800000:raise ArithmeticError('Nonfinite input to native ABS.S')
            self.f[target]=self.f[source]&0x7FFFFFFF;return
        op=ins>>26
        if op in (0x22,0x26,0x2A,0x2E):
            self.pc=pc;rs,rt=ins>>21&31,ins>>16&31
            address=(self.r[rs]+signed(ins&0xFFFF,16))&0xFFFFFFFF
            aligned=address&~3;n=address&3;word=self.read(aligned);value=self.r[rt]
            if op==0x22:self.r[rt]=((word<<(8*n))|(value&((1<<(8*n))-1)))&0xFFFFFFFF
            elif op==0x26:self.r[rt]=((value&((0xFFFFFFFF<<((n+1)*8))&0xFFFFFFFF))|(word>>((3-n)*8)))&0xFFFFFFFF
            elif op==0x2A:self.write(aligned,(word&(~(0xFFFFFFFF>>(8*n))&0xFFFFFFFF))|(value>>(8*n)))
            else:self.write(aligned,((word&((1<<((3-n)*8))-1))|(value<<((3-n)*8)))&0xFFFFFFFF)
            self.r[0]=0;return
        if ins >> 26 == 0 and ins & 63 in (26, 27):
            self.pc = pc
            a, b = self.r[ins >> 21 & 31], self.r[ins >> 16 & 31]
            if ins & 63 == 26:
                a, b = signed(a), signed(b)
            if not b:
                raise ArithmeticError('Native integer division by zero')
            quotient = abs(a) // abs(b) * (-1 if (a < 0) != (b < 0) else 1)
            self.lo, self.hi = quotient & 0xFFFFFFFF, (a - quotient * b) & 0xFFFFFFFF
            return
        return super().ordinary(pc)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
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
        q.write(0x800A4D08+0x20+2,0,1);q.write(0x800A4D08+0x20+3,own,1)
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
        report['native_victim']=dict(gobj=hex(victim),fp=hex(fp),kind=victim_kind,pkind=0,
            default_descriptor=default.hex(),submitted_descriptor=block(desc,0x40).hex(),
            animation_heap=hex(anim),animation_heap_bytes=anim_size,controller='gSYControllerDevices[0] neutral device API input',
            registration=hex(q.read(match+0x20+0x58)),processes=processes,
            status_after_constructor=q.read(fp+0x24),percent_after_constructor=q.read(fp+0x2C))
        report['phase']='native-Man-DK-three-scheduler-ticks'
        report['native_victim']['ticks']=[]
        for tick in range(3):
            run(0x8000A5E4,limit=12000000)
            if q.read(victim+0x84)!=fp or q.read(fp+8)!=victim_kind or q.read(fp+0x20)!=0:
                raise ValueError('Born native Man fighter generation changed')
            report['native_victim']['ticks'].append(dict(tick=tick,status=q.read(fp+0x24),percent=q.read(fp+0x2C)))
        report.update(constructor_executed=True,native_victim_registration_and_three_updates_accepted=True,
            scene_roster_input='One Man0/Bomberman in native transfer state, rest native Not2 defaults',audio_service_boundary=diagnostic_audio)
        report['phase']='native-Bomberman-grounded-kick'
        q.factory_calls=[];q.factory_pending=[];q.factory_observe=True
        if block(0x80045228,10)!=bytes(10):raise ValueError('Real Man controller is not neutral')
        def free_nodes():
            out=[];at=q.read(0x8018D094)
            while at:
                if at in out or at not in nodes:raise ValueError('Native Item free list invalid')
                out.append(at);at=q.read(at)
            return out
        def live_chain():
            out=[];at=q.read(0x80046700)
            while at:
                if len(out)>=64 or at in out or not 0x80000000<=at<=0x807FFF78 or at%4:
                    raise ValueError('Native Item common list invalid or exceeds traversal contract')
                out.append(at);at=q.read(at+4)
            return out
        initial_free=free_nodes();initial_live=live_chain();births=[]
        report['native_single_place_birth']=dict(initial_free_slots=len(initial_free),initial_live_items=initial_live,births=births)
        release=labels['Bomberman.BombermanBomb.release_']
        descriptor=labels['Bomberman.BombermanBomb.item_info_array']
        main_callback=labels['Bomberman.BombermanBomb.main_']
        for index in range(1):
            before_free=free_nodes();before_live=live_chain();mark=len(q.factory_calls)
            lr=signed(q.read(fp+0x44))
            if lr not in (-1,1):raise ValueError('Native LR input outside facing contract')
            position=q.read(fp+0x78)
            x,y,_=struct.unpack('>3f',block(position,12))
            expected_position=struct.pack('>3f',x+85.0*lr,y+40.0,0.0)
            expected_velocity=struct.pack('>3f',0.0,-8.0,0.0)
            result=run(release,victim,1,limit=12000000)
            calls=q.factory_calls[mark:]
            if len(calls)!=1 or not calls[0]['returned'] or q.factory_pending:
                raise ValueError('Place did not complete one actual native factory call')
            call=calls[0];item=call['result']
            if not item or item!=result or call['parent']!=victim or call['descriptor']!=descriptor or call['flags']!=0:
                raise ValueError('Place/factory ABI or native parent differs')
            if bytes.fromhex(call['position'])!=expected_position or bytes.fromhex(call['velocity'])!=expected_velocity:
                raise ValueError('Actual place input differs from source-relative position/velocity')
            ip=q.read(item+0x84);dobj=q.read(item+0x74)
            if not dobj or item in before_live or ip not in before_free or set(free_nodes())!=set(before_free)-{ip} or set(live_chain())!=set(before_live)|{item}:
                raise ValueError('Place did not consume/publish exactly its born native Item')
            if q.read(ip+8)!=victim or q.read(ip+0x354)!=fp or q.read(ip+0x378)!=main_callback or block(ip+0x14,2)!=block(fp+0x0C,2) or block(ip+0x24,4)!=block(fp+0x44,4):
                raise ValueError('Native birth owner, creator pointer, team/port or facing differs')
            if q.read(ip+0x2C0)!=180 or q.read(ip+0x350)!=0 or q.read(ip+0x10C)!=0:
                raise ValueError('Born native bomb is not dormant flight with natural180 fuse')
            births.append(dict(ordinal=index+1,gobj=item,IT=ip,DObj=dobj,release_return=result,factory=call,
                owner=q.read(ip+8),creator_FP=q.read(ip+0x354),team=q.read(ip+0x14,1),port=q.read(ip+0x15,1),LR=signed(q.read(ip+0x24)),free_slots=len(free_nodes())))
            save()
        item=births[0]['gobj'];ip=births[0]['IT'];dobj=births[0]['DObj']
        report['native_grounded_kick']=dict(grounding=[],predicate=None,kick=None,updates=[])
        result=report['native_grounded_kick']
        def inputs():
            position=q.read(fp+0x78)
            fx,fy,fz=struct.unpack('>3f',block(position,12));ix,iy,iz=struct.unpack('>3f',block(dobj+0x1C,12))
            lr=signed(q.read(fp+0x44))
            if lr not in (-1,1):raise ValueError('Unsupported actual native integer facing')
            return dict(fighter_position=[fx,fy,fz],item_position=[ix,iy,iz],LR=lr,
                fighter_kinetics=q.read(fp+0x14C),item_kinetics=q.read(ip+0x108),fuse=q.read(ip+0x2C0),
                phase=q.read(ip+0x350),update=q.read(ip+0x378),dx=ix-fx,dy=iy-fy)
        for tick in range(60):
            state=inputs();state['tick']=tick;result['grounding'].append(state)
            if state['fighter_kinetics']==0 and state['item_kinetics']==0 and abs(state['dx'])<=125 and abs(state['dy'])<=65 and state['dx']*state['LR']>=0:
                break
            run(0x8000A5E4,limit=12000000)
            if q.read(item+0x84)!=ip or q.read(item+0x74)!=dobj or q.read(ip+0x378)!=main_callback or not 0<q.read(ip+0x2C0)<=180:
                raise ValueError('Born bomb did not remain a live flight generation during native grounding')
        else:raise ValueError('Incomplete native kick opportunity: no eligible grounding within60 ticks')
        # Both helper modes are observed before any subsequent scheduler step.
        before_free=free_nodes();before_live=live_chain();factory_mark=len(q.factory_calls);alloc_mark=len(q.alloc_calls)
        before_item=block(ip,stride);before_GObj=block(item,0x88);before_DObj=block(dobj,0x88)
        sp=q.r[29];write_mark=len(q.writes)
        predicate=run(release,victim,2,limit=12000000)
        writes=q.writes[write_mark:]
        if predicate!=1 or q.r[29]!=sp or len(q.factory_calls)!=factory_mark or len(q.alloc_calls)!=alloc_mark or free_nodes()!=before_free or live_chain()!=before_live:
            raise ValueError('Native grounded predicate changed allocation/list or refused valid opportunity')
        if any(not sp-0x68<=at or at+size>sp for at,size in writes) or block(ip,stride)!=before_item or block(item,0x88)!=before_GObj or block(dobj,0x88)!=before_DObj:
            raise ValueError('Native dry kick predicate mutated persistent state')
        result['predicate']=dict(returned=predicate,input=state,stack_restored=True,persistent_writes=0)
        write_mark=len(q.writes);kick=run(release,victim,3,limit=12000000)
        writes=q.writes[write_mark:];persistent=[(at,size) for at,size in writes if not sp-0x68<=at or at+size>sp]
        if kick!=1 or q.r[29]!=sp or sorted(persistent)!=sorted([(ip+0x2C,4),(ip+0x24,4)]):
            raise ValueError('Native kick refused or wrote outside its source-defined fields')
        velocity=struct.unpack('>f',block(ip+0x2C,4))[0]
        if velocity!=44.0*state['LR'] or signed(q.read(ip+0x24))!=state['LR'] or block(dobj,0x88)!=before_DObj:
            raise ValueError('Immediate kick velocity/facing/position differs')
        if len(q.factory_calls)!=factory_mark or len(q.alloc_calls)!=alloc_mark or free_nodes()!=before_free or live_chain()!=before_live:
            raise ValueError('Native kick allocated or changed the Item list')
        result['kick']=dict(returned=kick,velocity=velocity,LR=signed(q.read(ip+0x24)),persistent_writes=persistent,immediate_position_unchanged=True)
        for tick in range(3):
            before=inputs();vx_before=struct.unpack('>f',block(ip+0x2C,4))[0]
            run(0x8000A5E4,limit=12000000)
            after=inputs();vx_after=struct.unpack('>f',block(ip+0x2C,4))[0]
            result['updates'].append(dict(tick=tick,before=before,after=after,velocity_before=vx_before,velocity_after=vx_after))
            if q.read(item+0x84)!=ip or q.read(item+0x74)!=dobj:raise ValueError('Kicked Item generation changed')
        if (result['updates'][-1]['after']['item_position'][0]-state['item_position'][0])*state['LR']<=0:
            raise ValueError('Native kick trajectory obstructed or did not move forward; inspect map observations')
        if any(block(at,16)!=guard for at in guard_addresses):raise ValueError('Native File guard changed')
        result.update(passed=True,full_input_or_source_event_accepted=False,no_forced_kinetics_position_or_fuse=True,
            factory_calls=len(q.factory_calls),remaining_fuse=q.read(ip+0x2C0))
        report['phase']='complete-native-Man-Bomberman-grounding-predicate-kick-and-motion'
        report.update(passed=True,native_aux_publication_writes=q.aux_writes,screen=0x16,native_FT_allocation_flags=2,
            no_explicit_aux_repair_load_or_pointer_seed=True,
            captured_context='Native stage/particle/Item/Man-Bomberman subsystem; full video/task scene startup omitted',
            prior_V1_constructor_context_fault_retained=True,
            missing_own_aux_observed=False,native_owned_aux_publication_accepted=True,
            full_battle_startup_Item_or_GPU_accepted=False)
    except BaseException:
        report.update(exception=traceback.format_exc(), fault_pc=hex(q.pc), registers=[hex(x) for x in q.r], fpu_registers=[hex(x) for x in q.f], life_observations=getattr(q,'life',None),
            last_calls=[(hex(pc), args) for pc, args in q.calls[-16:]])
        raise
    finally:
        report['seconds'] = time.monotonic() - started
        save()
    print(json.dumps({k: report[k] for k in ('passed', 'phase', 'fighter_id', 'seconds', 'constructor_executed')}), flush=True)


if __name__ == '__main__':
    main()
