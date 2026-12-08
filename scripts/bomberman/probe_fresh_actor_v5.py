"""Fresh native fighter construction and genuine cold/warm File co-residence."""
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


class Cpu(LocalCpu):
    def ordinary(self, pc):
        if pc == 0x800C8DB4:
            setup = self.read(self.r[29] + 0x10)
            if not hasattr(self, 'joint_setup_calls'): self.joint_setup_calls = []
            self.joint_setup_calls.append(dict(root=self.r[4], common=self.r[5], detail=self.r[6], joint_array=self.r[7], setup_pointer=setup, setup_words=[self.read(setup+i*4) for i in range(2)]))
        ins = self.read(pc, instruction=True)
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
    p.add_argument('--costume',type=int,choices=range(5),default=0)
    p.add_argument('--detail',type=int,choices=(1,2),default=1)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh diagnostic required')
    a.output.mkdir(parents=True)
    build = json.loads((a.capture / 'build.json').read_bytes())
    heap = json.loads((a.capture / 'qualification-v1/motion-heap.json').read_bytes())
    if sha(a.capture / 'ssb64asm_extra.z64') != build['rom_sha256'] or heap['rom_sha256'] != build['rom_sha256']:
        raise ValueError('Same captured ROM and allocation receipt required')
    rom = LocalRom(a.capture / 'ssb64asm_extra.z64')
    labels = symbols(a.capture / 'symbols.log')
    FILES.Mips = Cpu
    files = FILES.NativePreviewFiles(rom, labels)
    q = files.cpu
    own = rom.fighter_id(labels['Character.BOMBERMAN_character_struct'])
    report = dict(schema='bomberman-fresh-native-actor-plus-aux-v4', passed=False, phase='setup',
        rom_sha256=build['rom_sha256'], symbols_sha256=sha(a.capture / 'symbols.log'), fighter_id=own,
        no_live_RAM_seed=True, no_fabricated_FP=True, constructor_executed=False,
        actual_Jet_moveset_or_item_or_GPU_or_gameplay_accepted=False,
        boundaries=['Exact ROM DMA', 'VPK decompression', 'recursive File size service during native all-fighter size scan only',
                    'libc bzero', 'unused particle bank registration'])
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
        task = 0x8013B99C - 0x80001D80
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
        run(0x800D7194, 3, 1)
        run(0x800D786C, own)
        anim = run(0x800D78B4, own)
        desc = 0x81004000
        raw = rom.block(0x80116DD0, 0x40)
        for i, value in enumerate(raw):
            q.write(desc + i, value, 1)
        # Actual native default FTDesc, changing only the requested fighter,
        # declared demo player mode and its genuinely allocated animation heap.
        q.write(desc, own)
        q.write(desc + 0x28, 3)
        q.write(desc + 0x38, anim)
        if a.costume:q.write(desc+0x17,a.costume,1)
        if a.detail!=1:q.write(desc+0x16,a.detail,1)
        report.update(native_default_descriptor=raw.hex(), submitted_descriptor=block(desc, 0x40).hex(),
            animation_heap=hex(anim), heap_before_constructor=hex(q.read(0x800465F4)))
        report['phase'] = 'native-constructor'
        actor = run(0x800D7F3C, desc)
        fp = q.read(actor + 0x84)
        if not fp or q.read(fp + 8) != own:
            raise ValueError('Native constructed fighter identity differs')
        if q.read(fp+0x10,1)!=a.costume or q.read(fp+0xE,1)!=a.detail:
            raise ValueError('Native costume/detail descriptor was not applied')
        joints = []
        for game in range(37):
            dobj = q.read(fp + 0x8E8 + game * 4)
            if dobj:
                joints.append(dict(game_joint=game, DObj=hex(dobj), parent=hex(q.read(dobj + 0x14)),
                    DL=hex(q.read(dobj + 0x50)), parts=hex(q.read(dobj + 0x84))))
        report.update(constructor_executed=True, actor=hex(actor), fp=hex(fp), joints=joints,
            heap_after_constructor=hex(q.read(0x800465F4)), fp_joint_word_offsets={hex(o):hex(q.read(fp+o)) for o in range(0x800,0xA00,4)})
        ft_data=q.read(0x80116E10+own*4);model_base=q.read(q.read(ft_data+0x34))
        model_raw=(a.capture/'inputs/character.bin').read_bytes()
        model=load_folder(a.capture/'inputs');detail_name='hi'if a.detail==1 else'lo';selected=[]
        for source_joint in (2,8):
            node=q.read(fp+0x8E8+(source_joint+4)*4);dl=q.read(node+0x50)
            expected=model.details[detail_name]['joints'][source_joint].dl
            if dl!=model_base+expected:raise ValueError('Native core selects a different packed geometry DL')
            selected.append(dict(source_joint=source_joint,native_game_joint=source_joint+4,DL_offset=expected,local_TRS=block(node+0x1C,0x30).hex()))
        report['native_costume_geometry']=dict(costume=a.costume,detail=detail_name,model_base=hex(model_base),model_sha256=hashlib.sha256(model_raw).hexdigest(),core=selected,base_part_selection_matches_packed=True)
        (a.output / 'native-constructed-FP-0xC00.bin').write_bytes(block(fp, 0xC00))
        (a.output / 'native-actor-0x90.bin').write_bytes(block(actor, 0x90))
        save()
        attrs = J.joint_attrs(load_folder(a.capture / 'inputs'))
        if len(q.joint_setup_calls) != 1:
            raise ValueError('Expected one genuine native common-parts setup call')
        setup_call = q.joint_setup_calls[0]
        if setup_call['setup_words'] != attrs['setup'] or setup_call['joint_array'] != fp + 0x8F8:
            raise ValueError('Native joint-array argument/setup mask differs from actual contract')
        expected_joints = {0} | {i+4 for i in range(attrs['joints']) if J.bit(attrs['setup'],i)}
        if set(row['game_joint'] for row in joints) != expected_joints:
            raise ValueError('Actual native DemoNull joint set differs from setup mask')
        if q.read(fp + 0x8E8 + 28*4) or attrs['item_heavy'] != 28 or [28,4,1,0] not in attrs['hidden']:
            raise ValueError('Expected actual withheld hidden28 contract differs')
        report.update(native_joint_setup_calls=q.joint_setup_calls, source_joint_attributes=attrs,
            actual_DemoNull_joint_set_exact=True,
            heavy28='Declared hidden [28,4,1,0]; not constructed in DemoNull',
            prior_V1_V2_unconditional_heavy_assertion_incorrect=True,
            hidden_insertion_25_program_actor_carry_capture_unproved=True)
        report.update(constructor_executed=True, actor=hex(actor), fp=hex(fp),
            joints=joints, heap_after_constructor=hex(q.read(0x800465F4)), actual_heavy_joint28_exists=False)
        save()
        report['phase'] = 'native-separate-bomb-File-co-resident'
        resources=json.loads((a.capture/'qualification-v1/resource-boot.json').read_bytes())
        entry=next(row for row in resources['resources'] if row['name']=='BOMBERMAN_FILE_BOMB')
        file_id=int(entry['file_id'],16)
        raw_bomb=(a.capture/'inputs/bomb.bin').read_bytes()
        if entry['bytes']!=len(raw_bomb) or entry['sha256']!=hashlib.sha256(raw_bomb).hexdigest():
            raise ValueError('Actual compiled separate bomb File differs')
        fp_before=block(fp,0xC00)
        io_before=(len(files.dma_reads),len(files.decompressions))
        size=run(0x800CDBD0,file_id)
        guard=bytes.fromhex('BA5ECAFE')*4
        if size==0:
            # Native get-size counts resources that still need allocation.
            # Main's owned-root closure may already have this exact File.
            caches=[]
            for count_off,cap_off,at_off in ((0x18,0x1C,0x20),(0x24,0x28,0x2C)):
                count,capacity,at=[q.read(0x800D62E0+off) for off in (count_off,cap_off,at_off)]
                if not 0<=count<=capacity:raise ValueError('Native File cache count outside its actual capacity')
                caches.extend((q.read(at+i*8),q.read(at+i*8+4)) for i in range(count))
            matches=[base for fid,base in caches if fid==file_id]
            data=q.read(0x80116E10+own*4)
            published=q.read(q.read(data+0x3C))
            if len(matches)!=1 or not published or matches[0]!=published:
                raise ValueError('Zero native size lacks exact cached/published bomb identity')
            loaded=published;co_residence='already resident through native Main dependency closure'
            guarded=False
        else:
            if size!=(len(raw_bomb)+15)&~15:raise ValueError('Uncached native bomb size differs')
            reservation=run(0x80004980,size+32,16);destination=reservation+16
            for address in (reservation,destination+size):
                for i,value in enumerate(guard):q.write(address+i,value,1)
            loaded=run(0x800CDC88,file_id,destination)
            if loaded!=destination or any(block(address,16)!=guard for address in (reservation,destination+size)):
                raise ValueError('Separate native File load/guards differ')
            co_residence='separate native File allocation/load';guarded=True
        pointers=J.MF.chain(raw_bomb,0x40)
        if any(q.read(loaded+field)!=loaded+target for field,target in pointers.items()):raise ValueError('Actual co-resident bomb internal relocations differ')
        pointer_bytes={field+i for field in pointers for i in range(4)}
        actual=block(loaded,len(raw_bomb))
        if any(value!=actual[i] for i,value in enumerate(raw_bomb) if i not in pointer_bytes):raise ValueError('Co-resident bomb non-pointer bytes differ')
        if block(fp,0xC00)!=fp_before:raise ValueError('Co-resident File verification changed live fighter')
        if not size and io_before!=(len(files.dma_reads),len(files.decompressions)):raise ValueError('Cached verification unexpectedly performed File IO')
        report['native_co_resident_bomb_File']=dict(file_id=hex(file_id),bytes=len(raw_bomb),native_unallocated_bytes=size,
            native_base=hex(loaded),internal_pointers=len(pointers),all_nonpointer_bytes_exact=True,
            co_residence=co_residence,separate16byte_guards_used=guarded,co_resident_live_FP_unchanged=True,
            zero_size_has_exact_native_cache_and_published_identity=not size,
            no_extra_File_IO_when_cached=not size,heap_highwater=hex(q.read(0x800465F4)),Item_construction_accepted=False)
        save()
        report['phase'] = 'native-destroy'
        run(0x800D78E8, actor)
        freed = run(0x800D7594)
        if freed != fp:
            raise ValueError('Native destructor did not return this FP to its native free pool')
        run(0x800D75EC, fp)
        report['native_FP_free_pool_roundtrip_exact'] = True
        report.update(passed=True, phase='complete', heap_after_destroy=hex(q.read(0x800465F4)),
            DMA_reads=len(files.dma_reads), decompressions=len(files.decompressions))
    except BaseException:
        report.update(exception=traceback.format_exc(), fault_pc=hex(q.pc), registers=[hex(x) for x in q.r],
            last_calls=[(hex(pc), args) for pc, args in q.calls[-16:]])
        raise
    finally:
        report['seconds'] = time.monotonic() - started
        save()
    print(json.dumps({k: report[k] for k in ('passed', 'phase', 'fighter_id', 'seconds', 'constructor_executed')}), flush=True)


if __name__ == '__main__':
    main()
