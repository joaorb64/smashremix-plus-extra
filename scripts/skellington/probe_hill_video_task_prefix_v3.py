"""Observe the native VS video/task prefix before a Jack actor exists.

This gate stops at the real scene-start entry. It creates no File fixture,
camera, fighter, host graphics arena, or display list. ROM-backed native code
owns every task/video/allocator write. Only the two synchronous video-device
submissions, native controller auto-read device event, and libc bzero are
explicit services.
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
            need(align > 0 and not align & (align - 1), 'Task malloc alignment must be an actual positive power of two')
            pointer = (before[3] + align - 1) & -align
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
    need(ready['schema'] == 'skellington-real-VS-pre-actor-video-task-readiness-v3', 'Exact pre-actor readiness required')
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
    delays = {str(x): sha(x.read_bytes()) for x in (ROOT / 'src/InputDelay.asm', ROOT / 'smashremix/src/InputDelay.asm')}
    rom = InitRom(rom_path)
    labels = symbols(cap / 'symbols.log')
    own = rom.fighter_id(labels['Character.SKELLINGTON_character_struct'])
    q = TaskCpu(rom)
    report = dict(schema='skellington-real-VS-pre-actor-video-task-prefix-v3', passed=False,
        ROM_sha256=rom_sha, symbols_sha256=sha((cap / 'symbols.log').read_bytes()), fighter_id=own,
        source105_RAW=source_before, readiness_sha256=sha(ready_raw),
        phase='initial-mapping', native_entries=[], device_messages=[], controller_device_events=[], bzero_calls=[],
        native_task_allocations=q.task_allocations, native_task_entries=q.task_entries,
        native_task_writes=q.task_writes, host_inputs=[],
        native_setup_files_executed=False, camera_or_actor_constructed=False,
        visible_hill_Master_GPU_or_game_start_accepted=False,
        scope='Native VS video/task initialization only; stop before the actual scene-start body or any actor.')
    out.mkdir(parents=True)
    started = time.monotonic()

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

    def prefix(entry, stop):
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
            run(entry)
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
        report.update(passed=True, phase='complete-before-scene-start', native_graphics_ranges=ranges)
    except BaseException as e:
        report['error'] = dict(type=type(e).__name__, message=str(e), PC=q.pc, GPR=list(q.r), pending_allocations=q.task_pending)
        raise
    finally:
        checks = dict(source_snapshot_unchanged=inventory(cap/'source-snapshot-Skellington',512) == source_before,
            canonical_source_unchanged=inventory(ROOT/'extra_characters/Skellington',512) == canonical,
            readiness_unchanged=sha(ready_path.read_bytes()) == sha(ready_raw),
            consumed_code_unchanged=all(sha((ROOT/n).read_bytes()) == v for n,v in ready['consumed_code_RAW'].items()),
            primary_unchanged=all(sha((ROOT/n).read_bytes()) == v for n,v in ready['primary_RAW'].items()),
            InputDelay_unchanged=all(sha(Path(n).read_bytes()) == v for n,v in delays.items()))
        report.update(protections=checks, passed=report['passed'] and all(checks.values()), elapsed_seconds=time.monotonic()-started)
        (out/'native-video-task-prefix.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        need(all(checks.values()), 'Protected inputs changed')


if __name__ == '__main__':
    main()
