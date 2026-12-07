"""Fresh native fighter construction, using no live-RAM seed or fabricated FP."""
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


class Cpu(LocalCpu):
    def ordinary(self, pc):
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
    report = dict(schema='bomberman-fresh-native-actor-v2', passed=False, phase='setup',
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
        report.update(native_default_descriptor=raw.hex(), submitted_descriptor=block(desc, 0x40).hex(),
            animation_heap=hex(anim), heap_before_constructor=hex(q.read(0x800465F4)))
        report['phase'] = 'native-constructor'
        actor = run(0x800D7F3C, desc)
        fp = q.read(actor + 0x84)
        if not fp or q.read(fp + 8) != own:
            raise ValueError('Native constructed fighter identity differs')
        joints = []
        for game in range(36):
            dobj = q.read(fp + 0x8E8 + game * 4)
            if dobj:
                joints.append(dict(game_joint=game, DObj=hex(dobj), parent=hex(q.read(dobj + 0x14)),
                    DL=hex(q.read(dobj + 0x50)), parts=hex(q.read(dobj + 0x84))))
        report.update(constructor_executed=True, actor=hex(actor), fp=hex(fp), joints=joints,
            heap_after_constructor=hex(q.read(0x800465F4)), fp_joint_word_offsets={hex(o):hex(q.read(fp+o)) for o in range(0x800,0xA00,4)})
        (a.output / 'native-constructed-FP-0xC00.bin').write_bytes(block(fp, 0xC00))
        (a.output / 'native-actor-0x90.bin').write_bytes(block(actor, 0x90))
        save()
        if not q.read(fp + 0x8E8 + 28 * 4):
            raise ValueError('Actual native heavy-item joint28 missing')
        report.update(constructor_executed=True, actor=hex(actor), fp=hex(fp),
            joints=joints, heap_after_constructor=hex(q.read(0x800465F4)), actual_heavy_joint28_exists=True)
        save()
        report['phase'] = 'native-destroy'
        run(0x800D78E8, actor)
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
