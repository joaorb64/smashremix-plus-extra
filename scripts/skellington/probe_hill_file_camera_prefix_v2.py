"""Observe native Jack VS File/common/camera initialization before items or a fighter.

This gate first verifies the passed native video/task setup, then runs the
actual scene-start prefix up to IT8016DEA0. Cameras and particle pools are
created natively; no fighter, host graphics arena, or display list is made. ROM-backed native code
owns every task/video/allocator write. ROM DMA, VPK decoding, the two synchronous
video-device submissions, native controller auto-read device event, and libc
bzero are explicit services. File lookup/relocation/publication remains native.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from tests.blitz_mips import symbols
from scripts.bomberman.probe_native_source_throw_v1 import Cpu, InitRom
from scripts.skellington.probe_native_hill_battle_v1 import chain, inventory, need, sha
from scripts.skellington.hill_native_file_io_v1 import NativeFileIO

SC_START = 0x8018E190
SCENE_START = 0x8018D228
VIDEO_CONFIG = 0x8018E3D8
TASK_CONFIG = 0x8018E3F4
GENERAL_HEAP = 0x800465E8
GRAPHICS_HEAP = 0x800465D8


class TaskCpu(Cpu):
    """Observation only; the inherited native CPU implementation is unchanged."""

    def __init__(self, rom):
        super().__init__(rom)
        self.task_allocations = []
        self.task_pending = []
        self.task_entries = []
        self.task_writes = []
        self.scene_events, self.scene_pending = [], []
        self.scene_targets = {0x8018E330:'VS_File_setup',0x800CDF78:'File_init',
            0x800CDEEC:'common_size',0x800CDE04:'common_load',0x80115890:'particle_pools',
            0x801159B0:'particle_bank_find',0x801159F8:'particle_bank_load',
            0x8000B9FC:'clear_camera',0x800EC130:'FT_game_params',0x800FC284:'MP',
            0x8010E598:'viewport',0x8010DB54:'wallpaper_camera',0x80104BDC:'wallpaper',
            0x8010DB00:'battle_camera',0x8010D7E8:'default_camera',
            0x8000B93C:'camera_ctor',0x80008CF0:'camera_matrix'}

    def heap(self, address=GENERAL_HEAP):
        return [self.read(address + i * 4) for i in range(4)]

    def _observe_fetch_core(self, pc):
        super()._observe_fetch_core(pc)
        if self.task_pending and pc == self.task_pending[-1]['return_pc'] and self.r[29] == self.task_pending[-1]['SP']:
            row = self.task_pending[-1]
            row.update(result=self.r[2], heap_after=self.heap(), returned=True)
            # Keep the rejected row if any following assertion refuses it.
            self.task_allocations.append(dict(row))
            before, after = row['heap_before'], row['heap_after']
            align, size = row['alignment'], row['bytes']
            need(align == 0 or align > 0 and not align & (align - 1), 'Actual malloc alignment is neither zero nor a positive power of two')
            if align == 0:
                words = {0x80006CF4:0x10C00007,0x80006D14:0x8CE3000C,
                         0x80006D1C:0x00651021,0x80006D48:0x00601025}
                need(all(self.read(at,instruction=True) == word == self.rom.word(at)
                         for at,word in words.items()), 'Actual native zero-alignment branch differs')
            pointer = before[3] if align == 0 else (before[3] + align - 1) & -align
            need(before[0] == 0x10000 and before[:3] == after[:3]
                 and 0x80000000 <= before[1] <= before[3] <= pointer <= pointer + size <= before[2] <= 0x80800000,
                 'Native Task malloc escaped its actual initialized physical arena')
            need(row['result'] == pointer and after[3] == pointer + size,
                 'Native Task malloc pointer/cursor differs from its actual alignment and request')
            self.task_pending.pop()
        if pc == 0x80004980:
            self.task_pending.append(dict(bytes=self.r[4], alignment=self.r[5],
                heap_before=self.heap(), return_pc=self.r[31], SP=self.r[29], returned=False))
        if pc in (SC_START, 0x80007024, 0x800A2698, 0x8000683C, 0x80006548,
                  0x80007168, 0x80004368):
            self.task_entries.append(dict(entry=pc, return_pc=self.r[31], arguments=list(self.r[4:8])))
        while self.scene_pending and pc == self.scene_pending[-1]['return_pc'] and self.r[29] == self.scene_pending[-1]['SP']:
            row = self.scene_pending.pop()
            row.update(returned=True,result=self.r[2])
            if row['entry'] == 0x801159F8:
                row.update(bank_count_after=self.read(0x80131A18))
        if pc in self.scene_targets:
            row = dict(entry=pc,name=self.scene_targets[pc],arguments=list(self.r[4:8]),
                return_pc=self.r[31],SP=self.r[29],returned=False)
            if pc == 0x800CDF78:
                row['native_setup_words'] = [self.read(self.r[4]+4*i) for i in range(8)]
            if pc == 0x8000B93C:
                row['native_stack_arguments'] = [self.read(self.r[29]+off) for off in range(0x10,0x38,4)]
            if pc == 0x801159F8:
                row['bank_count_before'] = self.read(0x80131A18)
            self.scene_events.append(row);self.scene_pending.append(row)

    def write(self, address, value, size=4):
        if getattr(self, 'executing', False) and (
                address < 0x8004669C and address + size > 0x80046548
                or address <= 0x8003B750 < address + size
                or address < TASK_CONFIG + 0x8C and address + size > VIDEO_CONFIG):
            self.task_writes.append(dict(PC=self.pc, address=address, size=size, value=value))
        return super().write(address, value, size)


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--readiness', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing coordinator sole heavy lease required')
    cap, ready_path, out = [chain(x) for x in (a.capture, a.readiness, a.output)]
    need(not out.exists() and '..' not in out.parts
         and out.is_relative_to(ROOT / 'artifacts/skellington')
         and not out.is_relative_to(cap) and not cap.is_relative_to(out), 'Fresh disjoint ignored output required')
    ready_raw = ready_path.read_bytes()
    ready = json.loads(ready_raw)
    need(ready['schema'] == 'skellington-real-VS-File-camera-prefix-readiness-v2', 'Exact pre-actor readiness required')
    parent_path = chain(ROOT / ready['passed_task_prefix']['path'])
    parent_raw = parent_path.read_bytes()
    parent = json.loads(parent_raw)
    need(sha(parent_raw) == ready['passed_task_prefix']['sha256']
         and parent['passed'] is True and parent['phase'] == 'complete-before-scene-start'
         and parent['ROM_sha256'] == ready['ROM_sha256'] and all(parent['protections'].values()),
         'The actual positive V3 task/video subject is required first')
    for relative, digest in ready['consumed_code_RAW'].items():
        need(sha((ROOT / relative).read_bytes()) == digest, 'Consumed code changed: ' + relative)
    for relative, digest in ready['primary_RAW'].items():
        need(sha((ROOT / relative).read_bytes()) == digest, 'Primary ABI evidence changed: ' + relative)
    for relative, digest in ready['capture_evidence_RAW'].items():
        need(sha((cap / relative).read_bytes()) == digest, 'Matching baseline capture evidence changed: ' + relative)
    source_before = inventory(cap / 'source-snapshot-Skellington', 512)
    need(source_before == ready['source105_RAW'] and len(source_before) == 105, 'Actual full29 original105 source role required')
    rom_path = chain(cap / ready['ROM_filename'])
    rom_sha = sha(rom_path.read_bytes())
    need(rom_sha == ready['ROM_sha256'], 'Exact delivered full29 ROM required')
    canonical = inventory(ROOT / 'extra_characters/Skellington', 512)
    need(canonical == ready['current107_RAW'] and len(canonical) == 107,
         'Current owned107 must remain exact; this baseline105 native subject is not an install projection')
    delays = {str(x): sha(x.read_bytes()) for x in (ROOT / 'src/InputDelay.asm', ROOT / 'smashremix/src/InputDelay.asm')}
    rom = InitRom(rom_path)
    labels = symbols(cap / 'symbols.log')
    own = rom.fighter_id(labels['Character.SKELLINGTON_character_struct'])
    q = TaskCpu(rom)
    report = dict(schema='skellington-real-VS-File-camera-prefix-v2', passed=False,
        ROM_sha256=rom_sha, symbols_sha256=sha((cap / 'symbols.log').read_bytes()), fighter_id=own,
        source105_RAW=source_before, readiness_sha256=sha(ready_raw),
        phase='initial-mapping', native_entries=[], device_messages=[], controller_device_events=[], bzero_calls=[],
        native_task_allocations=q.task_allocations, native_task_entries=q.task_entries,
        native_task_writes=q.task_writes, host_inputs=[],
        native_setup_files_executed=False, camera_constructed=False, fighter_constructed=False,
        visible_hill_Master_GPU_or_game_start_accepted=False,
        scope='Native video/task then actual File/common/particle-pool/ground/camera initialization; stop before IT or any fighter. No display, GPU or gameplay.')
    out.mkdir(parents=True)
    started = time.monotonic()
    report.update(native_DMA=[],native_VPK=[],native_scene_events=q.scene_events)

    def block(at, n):
        r = q.region(at, n)
        need(r is not None, 'Unmapped actual range: ' + hex(at))
        data, off = r
        return bytes(data[off:off+n])

    def run(entry, limit=2000000):
        need(entry not in q.traps and q.read(entry, instruction=True) == rom.word(entry),
             'Required native entry is trapped or differs from ROM: ' + hex(entry))
        report['native_entries'].append(entry)
        q.run(entry, limit=limit)

    class Boundary(Exception):
        pass

    def prefix(entry, stop, limit=2000000):
        need(stop not in q.traps, 'Prefix boundary already trapped')
        # Each prefix is a separate external call; never reuse an unfinished
        # predecessor's native stack frame after its declared observation stop.
        q.r[29] = 0x81301000
        def boundary(c):
            report['last_boundary'] = dict(entry=entry, stop=stop, actual_PC=c.pc,
                return_pc=c.r[31], SP=c.r[29], arguments=list(c.r[4:8]))
            raise Boundary()
        q.traps[stop] = boundary
        try:
            run(entry, limit=limit)
        except Boundary:
            return
        else:
            raise ValueError('Native prefix did not reach its declared boundary')
        finally:
            q.traps.pop(stop, None)

    def host_input(address, value, size=1):
        report['host_inputs'].append(dict(address=address, value=value, size=size))
        q.write(address, value, size)

    def zero(c):
        r = c.region(c.r[4], c.r[5])
        need(r is not None, 'libc bzero outside mapped memory')
        data, off = r
        data[off:off+c.r[5]] = bytes(c.r[5])
        report['bzero_calls'].append(dict(address=c.r[4], bytes=c.r[5], return_pc=c.r[31]))

    def video_message(c):
        caller = c.r[31]
        need(caller in (0x80006E08, 0x80007014), 'Unapproved synchronous scheduler caller: ' + hex(caller))
        n = 0x30 if caller == 0x80006E08 else 0x38
        raw = block(c.r[4], n)
        words = list(struct.unpack('>' + str(n // 4) + 'I', raw))
        config = report['video_config_before']
        need(words[:2] == [5 if n == 0x30 else 4, 100]
             and words[9:12] == (config[:3] if n == 0x30 else config[4:7]),
             'Actual native video-device message differs from the VS config')
        report['device_messages'].append(dict(entry=0x80000970, caller=caller,
            address=c.r[4], raw_hex=raw.hex(), words=words,
            boundary='Synchronous scheduler/VI device submission; void result, no register/native-state replacement'))

    def controller_event(c):
        # syControllerSetAutoRead itself executes. Only its synchronous device
        # dispatch is a service, after the real caller constructed this event.
        event = dict(entry=0x80004284, caller=c.r[31], address=c.r[4],
            type=c.read(c.r[4]), schedule_read=c.read(c.r[4]+12),
            boundary='Controller-thread device transport only; void result, no controller or task state replacement')
        report['controller_device_events'].append(event)
        need(event['caller'] == 0x80004384 and event['type'] == 4 and event['schedule_read'] == 1,
             'Only the actual VS auto-read device event is approved')

    try:
        io = NativeFileIO(rom,q)
        report.update(native_DMA=io.dma_rows,native_VPK=io.vpk_rows)
        q.scene_targets[labels['CharacterSelect.move_filetable_']] = 'compiled_status_hook'
        q.map(0x80000000, bytes(0x800000))
        # LocalCpu preserves the real initialized extents and leaves BSS zero.
        for begin, end, delta in ((0x80000400, 0x8003FAD0, 0x7FFFF400),
                (0x800C7840, 0x800D62B0, 0x80084620), (0x800D6FE0, 0x80116000, 0x80084800),
                (0x80116000, 0x80130D40, 0x80084800), (0x800A1980, 0x800A44D0, 0x800612B0),
                (0x80131B00, 0x8018CF80, 0x800855C0), (0x8018D0C0, 0x8018E480, 0x80083110)):
            q.map(begin, rom.data[begin-delta:end-delta])
        q.map(0x80400000, rom.block(0x80400000, labels['custom_heap']-0x80400000))
        q.map(0x81300000, bytes(0x2000))
        q.r[29] = 0x81301000
        need(block(GRAPHICS_HEAP, 0x94) == bytes(0x94), 'Native task/video BSS must start zero; no host heap/camera seeds')
        for span in ready['native_ROM_spans']:
            need(sha(block(span['begin'], span['bytes'])) == span['sha256'], 'Actual native ABI span differs: ' + hex(span['begin']))
        q.traps[0x800315B0] = zero
        q.traps[0x80000970] = video_message
        q.traps[0x80004284] = controller_event
        report['phase'] = 'native-SC-default-copy'
        default, scene = block(0x800A3FC8, 0x1F0), block(0x800A3F80, 0x48)
        prefix(0x800A19E0, 0x800D6FE0)
        expected = bytearray(default)
        for off, value in ((3, 3), (6, 8), (7, 3), (9, 1), (0x1C, 0)):
            expected[off] = value
        need(block(0x800A4B18, 0x1F0) == default and block(0x800A4EF8, 0x1F0) == default
             and block(0x800A4D08, 0x1F0) == expected and block(0x800A4AD0, 0x48) == scene,
             'Actual SC copy/compiled Settings hook differs')
        transfer = 0x800A4D08
        for off, value in ((1, 6), (2, 0), (4, 1), (5, 0)):
            host_input(transfer+off, value)
        host_input(0x800A4ADF, 6)
        host_input(0x800A4AD0, 0x16)
        for port in range(4):
            row = transfer+0x20+port*0x74
            host_input(row+2, 0 if port == 0 else 2)
            if port == 0:
                for off, value in ((3, own), (4, 0), (5, 0), (0xB, q.read(transfer+7, 1))):
                    host_input(row+off, value)
        report['video_config_before'] = list(struct.unpack('>7I', block(VIDEO_CONFIG, 28)))
        report['task_config_before'] = list(struct.unpack('>35I', block(TASK_CONFIG, 0x8C)))
        need(report['video_config_before'] == ready['VS_video_words'], 'Exact actual VS video config required')
        # The matching compiled stage patch reserves routines BELOW framebuffer0.
        # Derive its strict endpoint from the actual producer words, not a
        # framebuffer allowance or an observed allocation's convenient value.
        contract = ready['VS_arena_word_contract']
        for row in contract:
            need(q.read(row['PC'], instruction=True) == row['word'],
                 'Actual compiled VS arena producer differs: ' + hex(row['PC']))
        by_pc = {row['PC']: row['word'] for row in contract}
        signed16 = lambda x: (x & 0x7FFF) - (x & 0x8000)
        declared_end = ((by_pc[0x8018E1F8] & 0xFFFF) << 16) + signed16(by_pc[0x8018E208])
        declared_start = ((by_pc[0x8018E1FC] & 0xFFFF) << 16) + signed16(by_pc[0x8018E204])
        need(declared_start == report['task_config_before'][3]
             and declared_start < declared_end < report['video_config_before'][0],
             'Compiled VS arena start/reservation must match its actual setup')
        report['compiled_declared_arena'] = dict(start=declared_start, end=declared_end,
            bytes=declared_end-declared_start,
            reservation_before_framebuffer0=report['video_config_before'][0]-declared_end,
            actual_word_contract=contract, source='src/Stages.asm::reduce_heap_space_')
        report['phase'] = 'native-VS-video-task-prefix'
        prefix(SC_START, SCENE_START)
        report['task_config_after'] = list(struct.unpack('>35I', block(TASK_CONFIG, 0x8C)))
        report['task_config_changed_words'] = [dict(index=i, before=b, after=n)
            for i, (b, n) in enumerate(zip(report['task_config_before'], report['task_config_after'])) if b != n]
        expected_task = list(report['task_config_before'])
        expected_task[4] = declared_end-declared_start
        need(report['task_config_after'] == expected_task
             and report['task_config_changed_words'] == [dict(index=4, before=0, after=declared_end-declared_start)],
             'Only the exact native arena-size store may change the task config before scene start')
        report['video_config_after'] = list(struct.unpack('>7I', block(VIDEO_CONFIG, 28)))
        report['video_cells_after'] = {hex(at): q.read(at) for at in range(0x80046670, 0x80046694, 4)}
        report['general_heap_after'] = q.heap()
        report['graphics_heap_after'] = q.heap(GRAPHICS_HEAP)
        report['contexts'] = q.read(0x80046640)
        report['DL_buffers'] = [[dict(start=q.read(0x80046570+c*0x20+k*8),
            bytes=q.read(0x80046574+c*0x20+k*8)) for k in range(4)] for c in range(2)]
        report['graphics_context_heaps'] = [q.heap(0x80046648+c*16) for c in range(2)]
        report['RDP_output'] = dict(start=q.read(0x80046618), bytes=q.read(0x8004661C))
        report['actual_light_callback'] = q.read(0x8003B750)
        report['actual_controller_callback'] = q.read(0x80046668)
        report['native_pre_actor_state'] = dict(fighter_list=q.read(0x800466FC),
            battle_camera=q.read(0x80131460), controller_raw_hex=block(0x80045228, 10).hex())
        report['native_task_function'] = [q.read(0x800465F8+i*4) for i in range(5)]
        report['later_native_File_setup_contract'] = dict(entry=0x8018E330,
            source='scvsbattlefiles.c', status_BSS=0x8018E480, status_capacity=100,
            force_BSS=0x8018E7A0, force_capacity=7, executed=False,
            compiled_status_override='The actual matching CharacterSelect.move_filetable_ hook must also be observed when this later initializer executes.')
        config, task = report['video_config_before'], report['task_config_before']
        heap = report['general_heap_after']
        need([m['caller'] for m in report['device_messages']] == [0x80006E08, 0x80007014], 'Both actual native video submissions required')
        need(q.read(0x80046678) == config[4] and q.read(0x8004667C) == config[5]
             and q.read(0x80046674) == (2 if config[6] & 0x10 else 3)
             and [q.read(x) for x in (0x80046688, 0x8004668C, 0x80046690)] == config[:3]
             and q.read(0x80046670) == q.read(VIDEO_CONFIG+12), 'Native video globals differ from their configured values')
        need(heap[0] == 0x10000 and heap[1] == declared_start and heap[2] == declared_end
             and heap[2]-heap[1] == q.read(TASK_CONFIG+16), 'Actual native VS arena must match the strict compiled producer reservation')
        need(report['contexts'] == 2 and not q.task_pending, 'Exact two native task contexts and returned allocations required')
        ranges = []
        for c, buffers in enumerate(report['DL_buffers']):
            for k, item in enumerate(buffers):
                need(item['bytes'] == task[7+k], 'Native display-buffer size differs')
                if item['bytes']:
                    ranges.append((item['start'], item['start']+item['bytes'], 'DL'+str(c)+':'+str(k)))
            h = report['graphics_context_heaps'][c]
            need(h[0] == 0x10002 and h[2]-h[1] == task[11] and h[3] == h[1], 'Native graphics context heap differs')
            ranges.append((h[1], h[2], 'graphics'+str(c)))
        rdp = report['RDP_output']
        need(rdp['bytes'] == task[13], 'Native RDP output extent differs')
        ranges.append((rdp['start'], rdp['start']+rdp['bytes'], 'RDP'))
        for i, (b, e, name) in enumerate(ranges):
            need(heap[1] <= b < e <= heap[3] <= heap[2] and q.region(b, e-b) is not None,
                 'Native graphics/task extent exceeds the actual initialized arena: ' + name)
            need(not any(max(b, b2) < min(e, e2) for b2, e2, _ in ranges[:i]), 'Native task/graphics allocations overlap')
        need(report['actual_light_callback'] == task[14] == 0x8018E144,
             'Actual native battle-light callback was not installed')
        need(report['actual_controller_callback'] == task[15] and len(report['controller_device_events']) == 1,
             'Actual native controller callback or one auto-read event missing')
        need({x['entry'] for x in q.task_entries} >= {SC_START, 0x80007024, 0x800A2698,
             0x8000683C, 0x80006548, 0x80007168, 0x80004368}, 'Required actual native setup entries were not observed')
        # SYTaskFunction interleaves scene and task callbacks: +04 scene_update,
        # +08 task_update, +0C scene_draw, +10 task_draw. Exact native stores in
        # LoadScene/StartTask agree with the primary struct; no native state is
        # changed to accommodate this observer layout.
        need(report['native_task_function'] == [task[0], task[1], 0x80006350, task[2], 0x800063A0],
             'Actual interleaved native task-function layout differs')
        need(report['native_pre_actor_state'] == dict(fighter_list=0, battle_camera=0, controller_raw_hex=bytes(10).hex()),
             'Actor/camera/controller changed before the declared scene-start boundary')
        report.update(native_video_task_prefix_passed=True,native_graphics_ranges=ranges,
            phase='native-File-common-camera-prefix')
        prefix(SCENE_START,0x8016DEA0,limit=12000000)
        report['native_setup_files_executed'] = True
        report['general_heap_after_camera'] = q.heap()
        report['scene_pending'] = list(q.scene_pending)
        need(not q.scene_pending,'Native File/camera calls did not all return before IT boundary')
        hook,table = labels['CharacterSelect.move_filetable_'],labels['file_table']
        need(labels['custom_heap_address']-table == 0x800,'Actual native status reservation differs')
        hookwords=[0x3C0B0000,0x356B0300,0xAC4B001C,0x3C0B0000|(table>>16),
            0x356B0000|(table&0xFFFF),0xAC4B0020,0x03E00008,0xAC4E002C]
        need(q.read(0x800CE018,instruction=True) == 0x08000000|((hook>>2)&0x03FFFFFF)
             and [q.read(hook+4*i,instruction=True)for i in range(8)] == hookwords,
             'Actual compiled native File publisher hook differs')
        init = [e for e in q.scene_events if e['name']=='File_init']
        need(len(init)==1 and init[0]['native_setup_words']==[io.table_start,io.table_count,0,0,0x8018E480,100,0x8018E7A0,7],
             'Native VS File setup did not supply its own exact BSS buffers')
        report['native_File_status'] = []
        residents = {}
        for number,maximum,pointer,expected_at,capacity,physical in (
                (0x800D62F8,0x800D62FC,0x800D6300,table,768,256),
                (0x800D6304,0x800D6308,0x800D630C,0x8018E7A0,7,7)):
            count,cap_,at = [q.read(x)for x in(number,maximum,pointer)]
            row=dict(count=count,capacity=cap_,pointer=at,physical_records=physical,entries=[])
            report['native_File_status'].append(row)
            need(at==expected_at and cap_==capacity and 0<=count<=min(cap_,physical,io.table_count),
                 'Actual native File status metadata exceeds physical backing')
            for i in range(count):
                fid,base=q.read(at+8*i),q.read(at+8*i+4)
                need(0<=fid<io.table_count and base,'Actual native resident File ID/base invalid')
                size=len(io.table[fid].extract('data'))
                need(any(a['result']<=base<=base+size<=a['result']+a['bytes']for a in q.task_allocations),
                     'Native resident File lacks a real allocation extent')
                row['entries'].append(dict(file_id=fid,base=base,bytes=size))
                if at==table:
                    need(fid not in residents,'Duplicate native occupied File ID');residents[fid]=base
        common_ids = list(struct.unpack('>8I',block(0x80116BD0,32)))
        need(common_ids==ready['common_File_IDs'],'Actual common File list differs')
        report['common_files'] = [dict(file_id=fid,pointer=q.read(0x80130D40+4*i))for i,fid in enumerate(common_ids)]
        need(all(row['pointer'] and residents.get(row['file_id'])==row['pointer']for row in report['common_files']),
             'Native common-file output is not its actual resident publication')
        pools = [q.read(0x80131A10),q.read(0x80131A14)]
        report['particle_state'] = dict(pool_GObjs=pools,bank_count=q.read(0x80131A18),
            banks_ROM=[q.read(0x80131A20+4*i)for i in range(7)],
            actual_bank_load_events=[e for e in q.scene_events if e['name']=='particle_bank_load'])
        need(all(pools) and any(e['name']=='particle_pools'and e['returned']for e in q.scene_events),
             'Actual native particle pools were not constructed')
        need(0<=report['particle_state']['bank_count']<=7,'Native particle bank count exceeds its real storage')
        report['particle_bank_relocation_executed'] = any(
            e['bank_count_after'] > e['bank_count_before'] for e in report['particle_state']['actual_bank_load_events'])
        for e in report['particle_state']['actual_bank_load_events']:
            need(0<=e['result']<e['bank_count_after']<=7
                 and q.read(0x80131A20+4*e['result'])==e['arguments'][0],
                 'Native particle bank identity/publication differs')
        camera=q.read(0x80131460);cobj=q.read(camera+0x74) if camera else 0
        report['battle_camera'] = dict(GObj=camera,CObj=cobj,
            GObj_RAW_hex=block(camera,0x88).hex() if camera else None,
            CObj_RAW_hex=block(cobj,0x90).hex() if cobj else None)
        default=[e for e in q.scene_events if e['name']=='default_camera']
        need(len(default)==1 and default[0]['arguments'][:3]==[0x4C,0,0x8010CECC]
             and default[0]['result']==camera and camera and cobj,
             'Native battle camera arguments/return/publication differ')
        for at,size in ((camera,0x88),(cobj,0x90),*((at,0x88)for at in pools)):
            need(any(a['result']<=at<=at+size<=a['result']+a['bytes']for a in q.task_allocations),
                 'Native camera/particle object lacks an actual returned allocation extent')
        ctor=[e for e in q.scene_events if e['name']=='camera_ctor' and e['return_pc']==0x8010D860]
        # Primary gmCameraMakeDefaultCamera supplies the process after a
        # 64-bit camera mask and process-kind slots. Compiled stores put s0
        # (the incoming proc) at SP+0x2C, index7 of this SP+0x10 capture.
        # V1 wrongly inspected index6, which is process kind1. Preserve its
        # negative report; validate exact producer words and all10 arguments.
        producer = {0x8010D7F4:0x00C08025,0x8010D824:0xAFAA0030,
            0x8010D828:0xAFA90028,0x8010D83C:0xAFAE0010,
            0x8010D848:0xAFB0002C,0x8010D850:0xAFA00024,
            0x8010D854:0xAFA00034,0x8010D858:0x0C002E4F}
        need(all(q.read(at,instruction=True)==rom.word(at)==word for at,word in producer.items()),
             'Native camera argument producer differs from proven compiled ABI')
        expected = [0x8010D4C0,50,0,0,0xFFFFFFFF,0,1,0x8010CECC,3,0]
        need(len(ctor)==1 and ctor[0]['native_stack_arguments']==expected,
             'Native battle camera exact display/process argument registration differs')
        report['camera_argument_ABI'] = dict(actual=ctor[0]['native_stack_arguments'],
            expected=expected,producer_words=producer,process_SP_offset=0x2C,
            primary='gmcamera.c::gmCameraMakeDefaultCamera',
            retained_negative='hill-entry-File-camera-prefix-20261210-v1')
        need(any(e['name']=='camera_matrix'and e['arguments'][:2]==[cobj,0x4C]for e in q.scene_events),
             'Native battle camera matrixkind4C was not added')
        need(q.read(0x800466FC)==0 and block(0x80045228,10)==bytes(10),
             'Fighter/controller appeared before the declared pre-IT boundary')
        report.update(passed=True,camera_constructed=True,phase='complete-before-IT-no-fighter')
    except BaseException as e:
        report['error'] = dict(type=type(e).__name__, message=str(e), PC=q.pc, GPR=list(q.r), pending_allocations=q.task_pending,pending_scene_calls=q.scene_pending)
        raise
    finally:
        checks = dict(source_snapshot_unchanged=inventory(cap/'source-snapshot-Skellington',512) == source_before,
            canonical_source_unchanged=inventory(ROOT/'extra_characters/Skellington',512) == canonical,
            readiness_unchanged=sha(ready_path.read_bytes()) == sha(ready_raw),
            consumed_code_unchanged=all(sha((ROOT/n).read_bytes()) == v for n,v in ready['consumed_code_RAW'].items()),
            primary_unchanged=all(sha((ROOT/n).read_bytes()) == v for n,v in ready['primary_RAW'].items()),
            passed_task_receipt_unchanged=sha(parent_path.read_bytes()) == sha(parent_raw),
            InputDelay_unchanged=all(sha(Path(n).read_bytes()) == v for n,v in delays.items()))
        report.update(protections=checks, passed=report['passed'] and all(checks.values()), elapsed_seconds=time.monotonic()-started)
        (out/'native-File-camera-prefix.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        need(all(checks.values()), 'Protected inputs changed')


if __name__ == '__main__':
    main()
