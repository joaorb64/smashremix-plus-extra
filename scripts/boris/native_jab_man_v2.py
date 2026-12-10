"""Boris Man V2: exact enabled common-part and hidden attachment domain.

This composes the existing private finite CPU/interrupt implementation and
native GC/File observation. It calls no Bomberman package guard or task main,
replaces no module globals, and supplies no FP, pose, collision or AObj bank.
"""
from pathlib import Path
import hashlib
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'tests'), str(ROOT/'scripts/ssb64_model')]
from SSB import VPK
from tests.blitz_mips import STOP, signed
from tests.css_native_files import compiled_fighter_count
from scripts.bomberman.probe_native_bomb_contact_v5 import Cpu as FiniteBattleCpu
from scripts.bomberman.runtime.verify_native_heap import relocation_size
from scripts.subzero import ground_compact_native_demo_v2 as N

CONTROLLER = 0x80045228
STAGE = 1


class ManRom(N.DemoRom):
    def offset(self, address):
        if 0x800A1980 <= address < 0x800A44D0:
            return address-0x800612B0
        if 0x80131B00 <= address < 0x8018CF80:
            return address-0x800855C0
        if 0x8018D0C0 <= address < 0x8018E480:
            return address-0x80083110
        return super().offset(address)


class ManCpu(FiniteBattleCpu, N.DemoCpu):
    initialization_context = 'boris-current129-fresh-US-native-Man-jab-v2'

    def __init__(self, rom):
        self.host_guard_live = False
        self.motion_binaries = {}
        self.host_controller_writes = []
        self.movement_close_returns = None
        self.heap_selector_address = None
        self.allocation_observation = None
        super().__init__(rom)
        # The inherited native fault recorder slices this history. The finite
        # battle CPU's deque otherwise masks a first fault with a slice error.
        self.calls = list(self.calls)

    def read(self, address, size=4, instruction=False):
        if (instruction and getattr(self, 'executing', False) and address == N.FILE_FORCE
                and address != self.previous_fetch):
            fid = self.r[4]
            self.allowed_motion = (fid, self.motion_binaries[fid]) if fid in self.motion_binaries else None
        result = super().read(address, size, instruction=instruction)
        if (instruction and getattr(self,'executing',False) and address==0x80004980
                and self.pending and self.pending[-1]['name']=='malloc'
                and 'arena_header_before' not in self.pending[-1]):
            self.pending[-1]['arena_header_before'] = self.arena_header()
        return result

    def arena_header(self):
        alternate=self.read(self.heap_selector_address) if self.heap_selector_address is not None else None
        arena=alternate if alternate else 0x800465E8
        return dict(selector_address=self.heap_selector_address,alternate=alternate,arena=arena,
            words=[self.read(arena+4*i) for i in range(4)])

    def close_returns(self, pc):
        first = len(self.events)
        if (self.pending and self.pending[-1]['return_pc']==pc
                and self.pending[-1]['stack']==self.r[29] and self.pending[-1]['name']=='malloc'):
            row=self.pending[-1]
            observation=dict(row,result=self.r[2],heap_after=self.read(N.HEAP_CURSOR),
                arena_header_after=self.arena_header())
            self.allocation_observation=observation
            if row['args'][1]==0:
                # Native syMallocSet explicitly branches around alignment for a2=0.
                # Keep the literal zero ABI argument and validate the exact raw span.
                words={0x80006CF4:0x10C00007,0x80006D14:0x8CE3000C,
                       0x80006D1C:0x00651021,0x80006D48:0x00601025}
                if any(self.read(at)!=word or self.rom.word(at)!=word for at,word in words.items()):
                    raise ValueError('Native zero-alignment allocator branch differs')
                before=row['heap_before'];after=observation['heap_after'];pointer=self.r[2];size=row['args'][0]
                bh=row['arena_header_before'];ah=observation['arena_header_after']
                if (bh['arena']!=0x800465E8 or ah['arena']!=0x800465E8 or bh['alternate'] or ah['alternate']
                        or bh['words'][:3]!=[0x10000,0x8013C4C0,N.HEAP_END]
                        or ah['words'][:3]!=bh['words'][:3] or bh['words'][3]!=before or ah['words'][3]!=after
                        or not N.HEAP_BEGIN<=before<=after<=N.HEAP_END
                        or pointer!=before or after!=before+size):
                    raise ValueError('Native zero-alignment allocation escaped its exact physical arena/span')
                row=self.pending.pop()
                row.update(result=pointer,heap_after=after,AObj_active_after=self.read(N.AOBJ_ACTIVE),
                    arena_header_after=ah,alignment_mode='native_zero_no_rounding')
                self.malloc_rows.append(dict(row));self.events.append(row)
        super().close_returns(pc)
        for row in self.events[first:]:
            if row['name'] == 'File_force' and row['args'][0] in self.motion_binaries:
                fid, destination = row['args'][:2]
                expected, _ = N.relocated_packet(self.motion_binaries[fid], destination)
                if N.block(self, destination, len(expected)) != expected:
                    raise ValueError('Native current motion differs from the entire compiled relocated packet')
                row['entire_compiled_motion_relocation_exact'] = True

    def write(self, address, value, size=4):
        if self.host_guard_live and not getattr(self, 'executing', False) and 0x80000000 <= address < 0x80800000:
            if not CONTROLLER <= address <= CONTROLLER+10-size:
                raise ValueError('Host RDRAM write after Man construction is not controller input')
            self.host_controller_writes.append(dict(address=address, size=size, value=value))
        return super().write(address, value, size)

    def run(self, *args, **kwargs):
        result = super().run(*args, **kwargs)
        if self.movement_close_returns is not None:
            self.movement_close_returns(STOP)
        return result


class LogicalFiles:
    def __init__(self, table):
        self.table, self.loaded = table, {}

    def file(self, fid):
        if fid not in self.loaded:
            if type(fid) is not int or not 0 <= fid < len(self.table):
                raise ValueError('Invalid logical File ID')
            entry = self.table[fid]
            raw = bytes(entry.extract('data'))
            dependencies = [x[0] for x in struct.iter_unpack('>H', entry.idx)]
            refs = {}
            for head, external in ((entry.tbl, False), (entry.res, True)):
                if head is None:
                    continue
                site, seen, ordinal = head, set(), 0
                while True:
                    if site in seen or site % 4 or not 0 <= site <= len(raw)-4 or site in refs:
                        raise ValueError('Cyclic, duplicate or out-of-bounds logical relocation')
                    seen.add(site)
                    word = struct.unpack_from('>I', raw, site)[0]
                    if external and ordinal >= len(dependencies):
                        raise ValueError('External relocation exceeds its dependency list')
                    refs[site] = (dependencies[ordinal] if external else fid, (word & 0xFFFF)*4)
                    ordinal += int(external)
                    if word >> 16 == 0xFFFF:
                        break
                    site = (word >> 16)*4
                if external and ordinal != len(dependencies):
                    raise ValueError('External relocation omits a dependency')
            self.loaded[fid] = (raw, refs)
        return self.loaded[fid]

    def read(self, point, fmt):
        raw, _ = self.file(point[0])
        length = struct.calcsize(fmt)
        if not 0 <= point[1] <= len(raw)-length:
            raise ValueError('Logical typed read escapes File payload')
        return struct.unpack_from(fmt, raw, point[1])

    def pointer(self, point):
        return self.file(point[0])[1][point[1]]


def plus(point, offset):
    return point[0], point[1]+offset


def stage_record(rom, logical, stage):
    pair = 0x8012C520+8*stage
    fid, head = rom.word(pair), rom.word(pair+4)
    header = fid, head
    geometry = logical.pointer(plus(header, 0x40))
    vdata, ids, links, info, objects = [logical.pointer(plus(geometry, n)) for n in (4, 8, 12, 16, 24)]
    count = logical.read(geometry, '>H')[0]
    object_count = logical.read(plus(geometry, 20), '>H')[0]
    if not 1 <= count <= 32 or not 0 <= object_count <= 512:
        raise ValueError('Stage geometry cardinality exceeds the native domain')
    descriptors = logical.pointer(plus(header, 16))
    groups = []
    for number in range(count):
        row = plus(info, number*18)
        yak, start, total = logical.read(row, '>HHH')
        descriptor = logical.read(plus(descriptors, 44*yak), '>II9f')
        floors = []
        for line in range(start, start+total):
            first, length = logical.read(plus(links, 4*line), '>HH')
            if not 2 <= length <= 512:
                raise ValueError('Floor polyline vertex count outside native domain')
            indices = logical.read(plus(ids, first*2), '>'+'H'*length)
            points = [logical.read(plus(vdata, 6*i), '>hhH') for i in indices]
            floors.append(dict(line=line, points=points))
        groups.append(dict(yakumono=yak, descriptor_id=descriptor[0],
            descriptor_TRS=list(descriptor[2:]), floors=floors))
    raw, _ = logical.file(objects[0])
    return dict(stage=stage, file=fid, ground_header_offset=head, geometry=geometry,
        mapobj_count=object_count, mapobj_pointer=objects,
        mapobj_first96_hex=raw[objects[1]:objects[1]+96].hex(),
        map_objects_stride6=[logical.read(plus(objects, i*6), '>Hhh') for i in range(object_count)],
        collision_groups=groups)


class NativeFiles:
    """Explicit typed injection of the established File I/O leaves only."""
    def __init__(self, view):
        self.view, self.rom, self.labels = view, ManRom(view.rom_path), view.labels
        self.cpu = q = ManCpu(self.rom)
        q.heap_selector_address = view.labels['CharacterSelect.dynamic_css.alt_heap_pointer']
        rom, labels = self.rom, self.labels
        self.table, self.table_start, self.table_count = view.table, view.table_position, view.table_count
        self.fighter_count = compiled_fighter_count(labels)
        q.map(0x80000000, bytes(0x800000))
        q.map(0x80000400, rom.data[0x1000:0x81000])
        for begin, end, delta in ((0x800CD620, 0x800CE050, 0x80084620), (0x800D6FE0, 0x800D78B4, 0x80084800)):
            q.map(begin, rom.data[begin-delta:end-delta])
        q.map(0x80116000, rom.block(0x80116000, 0x20000))
        q.map(0x80400000, rom.block(0x80400000, labels['custom_heap']-0x80400000))
        q.write(0x800A4AD0, 0x10, 1)
        q.write(labels['VsRemixMenu.vs_mode_flag'], 0)
        for fighter in range(self.fighter_count):
            data = q.read(0x80116E10+fighter*4)
            for field in (0x28, 0x2C, 0x30, 0x34, 0x3C, 0x40, 0x44, 0x48):
                cell = q.read(data+field)
                if cell:
                    q.write(cell, 0)
        for i, value in enumerate((0x10000, 0x8013C4C0, N.HEAP_END, N.HEAP_BEGIN)):
            q.write(0x800465E8+4*i, value)
        self.payloads, self.dma_reads, self.decompressions = {}, [], []
        data_start = self.table_start+(self.table_count+1)*12
        for index, entry in enumerate(self.table):
            offset = struct.unpack_from('>I', rom.data, self.table_start+12*index)[0] & 0x7FFFFFFF
            self.payloads[data_start+offset] = entry.data

        def store(address, data):
            if q.file_window is not None and N.HEAP_BEGIN <= address < N.HEAP_END:
                begin, extent = q.file_window
                if not begin <= address <= begin+extent-len(data):
                    raise ValueError('Motion I/O exceeds the actual native animation allocation')
            memory, offset = q.region(address, len(data)) or (None, None)
            if memory is None:
                raise ValueError('Native File I/O escapes mapped RAM')
            memory[offset:offset+len(data)] = data

        def dma(cpu):
            offset, length = cpu.r[4] & 0x0FFFFFFF, cpu.r[6]
            if offset+length > len(rom.data):
                raise ValueError('DMA exceeds matching ROM')
            self.dma_reads.append([offset, cpu.r[5], length])
            store(cpu.r[5], rom.data[offset:offset+length])

        def compressed(cpu):
            offset = cpu.r[4] & 0x0FFFFFFF
            payload = self.payloads[offset]
            if payload[:4] != b'vpk0':
                raise ValueError('Native VPK leaf selected a non-VPK payload')
            raw = VPK.dec_file(payload)
            if len(raw) != int.from_bytes(payload[4:8], 'big'):
                raise ValueError('VPK output length differs')
            self.decompressions.append([offset, cpu.r[5], len(raw)])
            store(cpu.r[5], raw)

        q.traps[0x80002CA0], q.traps[0x80003690] = dma, compressed
        q.map(0x81000000, bytes(0x10000))
        self.file_init()

    def file_init(self):
        for i, value in enumerate((self.table_start, self.table_count, 0, 0, 0x803A1000, 120, 0x803A2000, 7)):
            self.cpu.write(0x81009000+4*i, value)
        self.cpu.run(0x800CDF78, a0=0x81009000, limit=20000)
        if self.cpu.read(0x800D62F8):
            raise ValueError('Fresh File status unexpectedly populated')


class ManContext:
    def invoke(self, entry, a0=0, a1=0, a2=0, a3=0, limit=12000000):
        q = self.q
        if entry in q.traps or q.read(entry) != self.rom.word(entry):
            raise ValueError('Required native entry is trapped or differs from ROM: '+hex(entry))
        q.r[5:8] = [a1, a2, a3]
        q.run(entry, a0=a0, limit=limit)
        return q.r[2]

    def block(self, address, size):
        return N.block(self.q, address, size)

    def __init__(self, view, facing):
        self.q = None
        try:
            self.build(view, facing)
        except BaseException as error:
            if self.q is not None:
                q = self.q
                error.native_man_fault = dict(PC=q.pc, RA=q.r[31], SP=q.r[29], registers=list(q.r),
                    pending=q.pending, last_native_calls=list(q.calls)[-16:],
                    phases=getattr(self,'phases',[]), initialization=q.initialization_receipt,
                    audio_service=getattr(self,'device_audio',[]),rumble_service=getattr(self,'device_rumble',[]),
                    allocation_observation=q.allocation_observation,
                    stage_observation=getattr(self,'stage_observation',None),
                    observed_body_domain=getattr(self,'body_domain',None),
                    observed_body_domain_proof=getattr(self,'body_domain_proof',None),
                    native_control_boundary=getattr(self,'control_boundary',None),
                    native_malloc_count=len(q.malloc_rows),
                    zero_alignment_allocations=[r for r in q.malloc_rows if r['args'][1]==0])
            raise

    def build(self, view, facing):
        if facing not in (-1, 1) or type(facing) is not int:
            raise ValueError('Declared constructor facings are exactly -1/+1')
        self.view, self.facing = view, facing
        self.files = NativeFiles(view)
        q = self.files.cpu
        self.q, self.rom = q, self.files.rom
        rom = self.rom
        self.phases, self.device_audio, self.device_rumble = [], [], []
        def rumble(cpu):
            if cpu.r[4] not in range(4) or cpu.r[5] not in (0,1,2):
                raise ValueError('Invalid outgoing rumble device command')
            self.device_rumble.append(list(cpu.r[4:6]))
        def audio(cpu):
            self.device_audio.append(dict(FGM=cpu.r[4], caller=cpu.r[31]-8))
            cpu.r[2] = 0
        q.traps[0x800043C0], q.traps[0x800269C0] = rumble, audio
        for begin, end, delta in ((0x800C7840, 0x800D62B0, 0x80084620), (0x800D6FE0, 0x80116000, 0x80084800),
                (0x803903E0, 0x803929D0, 0x80288A20), (0x800A1980, 0x800A44D0, 0x800612B0),
                (0x80131B00, 0x8018CF80, 0x800855C0), (0x8018D0C0, 0x8018E480, 0x80083110)):
            q.map(begin, rom.data[begin-delta:end-delta])
        for i in range(self.files.fighter_count):
            data = q.read(0x80116E10+i*4)
            primary, menu, count_at = q.read(data+0x6C), q.read(data+0x68), q.read(data+0x70)
            if not 0 <= primary <= 512:
                raise ValueError('Native inline primary count exceeds scan domain')
            if 0x80390000 <= count_at < 0x80400000:
                q.map(count_at, rom.block(count_at, 4))
            count = q.read(count_at)
            if not 0 <= count <= 512:
                raise ValueError('Native indirect menu count exceeds scan domain')
            if count and 0x80390000 <= menu < 0x80400000:
                q.map(menu, rom.block(menu, count*12))

        def zero(cpu):
            address, length = cpu.r[4:6]
            memory, offset = q.region(address, length) or (None, None)
            if memory is None:
                raise ValueError('Native bzero escapes declared RAM')
            memory[offset:offset+length] = bytes(length)
        q.traps[0x800315B0] = zero
        q.traps.pop(0x80009968, None)
        task = rom.offset(0x8018E3F4)
        size = lambda off: struct.unpack_from('>I', rom.data, task+off)[0]
        setup = [0,0,size(0x44),0,0,0,0,0,0,0,size(0x58),0,0,0,0,0,0,0,0,0,size(0x74),0,0,size(0x7C),0,0,size(0x84)]
        for i, value in enumerate(setup):
            q.write(0x81008000+4*i, value)
        self.invoke(0x8000A6E0, 0x81008000)
        if q.read(N.AOBJ_HEAD) or q.read(N.AOBJ_ACTIVE):
            raise ValueError('Fresh native GC has preprovided AObj slots')
        self.gc_setup = setup
        cache, self.size_requests = {}, []
        def get_size(cpu):
            fid = cpu.r[4]
            if not 0 <= fid < self.files.table_count:
                raise ValueError('Native sizing requested an absent File')
            if fid not in cache:
                cache[fid] = relocation_size(self.files.table, fid)
            self.size_requests.append([fid, cache[fid]])
            cpu.r[2] = cache[fid]
        q.traps[0x800CDBD0] = get_size
        begin, end = view.labels['Character.SEGMENT_SIZE_TABLE'], view.labels['Character.SEGMENT_SIZE_TABLE_END']
        q.sizing_window = begin, end
        self.invoke(0x800D6FE0)
        q.sizing_window = None
        del q.traps[0x800CDBD0]
        if set(q.sizing_writes) != set(range(begin, end, 4)):
            raise ValueError('Native sizing did not write all three fields per actual roster row')
        self.own_sizes = [q.read(begin+view.fighter_id*12+4*i) for i in range(3)]
        self.files.file_init()
        self.guard = bytes.fromhex('5AFECA5E')*4
        self.guards = (0x803A0FF0, 0x803A1000+120*8, 0x803A1FF0, 0x803A2000+7*8)
        for address in self.guards:
            for i, value in enumerate(self.guard):
                q.write(address+i, value, 1)
        q.alloc_calls, q.observe_alloc = [], True
        q.traps.pop(0x801159F8, None)
        q.traps.pop(0x801159B0, None)
        self.invoke(0x80115890)
        self.invoke(0x800D7194, 2, 1)
        self.invoke(0x800D786C, view.fighter_id)
        self.ft_data = q.read(0x80116E10+view.fighter_id*4)
        self.anim_size = q.read(self.ft_data+0x74)
        if self.anim_size != max(self.own_sizes[1:]) or not self.anim_size:
            raise ValueError('Native FTData motion allocation does not match real sizing')

        class PrefixBoundary(Exception):
            pass
        def boundary(cpu):
            raise PrefixBoundary()
        # Body entry19E0 expects an already-framed caller SP. The full
        # scManagerRunLoop prologue reserves0x418 bytes, but is not executed here.
        q.map(0x81300000, bytes(0x2000))
        frame_words = {0x800A1980:0x27BDFBE8, 0x800A19F4:0x27A20030,
                       0x800A19F8:0x27A30220, 0x800A1A88:0xAF0FFFF8}
        if q.r[29]!=0x81301000 or any(q.read(at)!=word or rom.word(at)!=word for at,word in frame_words.items()):
            raise ValueError('Native SC prefix framed-SP/prologue/copy operands differ')
        default_battle, default_scene = self.block(0x800A3FC8, 0x1F0), self.block(0x800A3F80, 0x48)
        q.traps[0x800D6FE0] = boundary
        try:
            self.invoke(0x800A19E0, limit=200000)
        except PrefixBoundary:
            pass
        else:
            raise ValueError('Native SC copy prefix did not reach its declared boundary')
        finally:
            del q.traps[0x800D6FE0]
        expected = bytearray(default_battle)
        for off, value in ((3,3),(6,8),(7,3),(9,1),(0x1C,0)):
            expected[off] = value
        if (self.block(0x800A4B18,0x1F0) != default_battle or self.block(0x800A4EF8,0x1F0) != default_battle
                or self.block(0x800A4D08,0x1F0) != expected or self.block(0x800A4AD0,0x48) != default_scene):
            raise ValueError('Native SC copy/Settings hook differs')
        for off, value in ((1,STAGE),(2,0),(4,1),(5,0)):
            q.write(0x800A4D08+off, value, 1)
        for off, value in ((2,0),(3,view.fighter_id),(4,0),(5,0),(0xB,q.read(0x800A4D08+7,1))):
            q.write(0x800A4D28+off, value, 1)
        q.write(0x800A4AD0, 0x16, 1)
        q.write(0x800A4ADF, STAGE, 1)
        q.r[29] = 0x81301000
        q.traps[0x80007024] = boundary
        try:
            self.invoke(0x8018E190, limit=200000)
        except PrefixBoundary:
            pass
        else:
            raise ValueError('Native VS prefix did not reach pre-video boundary')
        finally:
            del q.traps[0x80007024]
        self.match = q.read(0x800A50E8)
        if self.match != 0x800A4D08 or q.read(self.match,1) != 1 or q.read(self.match+1,1) != STAGE:
            raise ValueError('Native VS publication does not match declared scene input')
        self.invoke(0x800EC130)
        for entry in (0x800FC284,):
            self.invoke(entry)
            self.phases.append(hex(entry))
        if rom.word(0x8010D868) != 0xAC221460:
            raise ValueError('Native battle-camera publication ABI differs')
        self.invoke(0x8010E598, 10, 10, 310, 230)
        self.invoke(0x8010DB00)
        self.camera = q.read(0x80131460)
        if not self.camera or not q.read(self.camera+0x74):
            raise ValueError('Native battle camera did not publish GObj/CObj')
        for entry in (0x8016DEA0, 0x80105600, 0x801654B0, 0x800FD300):
            self.invoke(entry)
            self.phases.append(hex(entry))
        self.verify_stage()

        q.record_processes, q.native_processes, q.root_ejections = True, [], []
        self.invoke(0x801156E4)
        self.invoke(0x801653E0)
        if not q.read(0x801319F4) or self.block(CONTROLLER,10) != bytes(10):
            raise ValueError('Native rumble context or genuinely neutral controller is absent')
        self.saved_controller = self.block(CONTROLLER, 10)
        mark = len(q.malloc_rows)
        self.anim = self.invoke(0x800D78B4, view.fighter_id)
        alloc = q.malloc_rows[mark:]
        if len(alloc) != 1 or alloc[0]['result'] != self.anim or alloc[0]['args'][:2] != [self.anim_size,16]:
            raise ValueError('Native Man animation heap did not use its actual FTData allocation')
        q.motion_alloc = self.anim, self.anim_size
        q.motion_binaries = {view.definitions['BORIS_ANIM_'+slot]: bytes(view.table[view.definitions['BORIS_ANIM_'+slot]].extract('data')) for slot in view.animations}
        self.resources = {}
        for field, name in ((0x28,'BORIS_MAIN'),(0x34,'BORIS_CHARACTER')):
            base = q.read(q.read(self.ft_data+field))
            raw = bytes(view.table[view.definitions[name]].extract('data'))
            self.resources[name] = base, self.block(base, len(raw))
        desc = 0x81004000
        self.default_descriptor = rom.block(0x80116DD0, 0x40)
        for i, value in enumerate(self.default_descriptor):
            q.write(desc+i, value, 1)
        self.spawn = 0 if facing == 1 else 3
        self.invoke(0x800FAF64, self.spawn, desc+4)
        self.spawn_position = list(struct.unpack('>3f', self.block(desc+4,12)))
        candidates=[r for r in self.stage['map_objects_stride6'] if r[0]==self.spawn]
        if len(candidates)!=1 or self.spawn_position!=[float(candidates[0][1]),float(candidates[0][2]),0.]:
            raise ValueError('Native MapSpawn output differs from the inspected source-backed scene input')
        runway=(self.floor_points[-1][0]-self.spawn_position[0] if facing==1
            else self.spawn_position[0]-self.floor_points[0][0])
        if runway<6000:
            raise ValueError('Native MapSpawn does not retain the declared conservative runway')
        if (rom.word(0x800D8728),rom.word(0x800D872C)) != (0x82CF001F,0x05E10007):
            raise ValueError('Native supported skip-entry descriptor consumer differs')
        for off, value in ((0,view.fighter_id),(0x10,facing&0xFFFFFFFF),(0x28,0),(0x2C,CONTROLLER),(0x38,self.anim)):
            q.write(desc+off, value)
        for off, value in ((0x14,0),(0x15,0),(0x16,1),(0x17,0),(0x1B,q.read(self.match+7,1))):
            q.write(desc+off, value, 1)
        q.write(desc+0x1F, q.read(desc+0x1F,1)|0x80, 1)
        self.submitted_descriptor = self.block(desc,0x40)
        mark = len(q.native_processes)
        self.actor = self.invoke(0x800D7F3C, desc)
        self.fp = q.read(self.actor+0x84)
        self.top = q.read(self.actor+0x74)
        if (not self.actor or not self.fp or q.read(self.fp+8) != view.fighter_id or q.read(self.fp+0x20) != 0
                or signed(q.read(self.fp+0x44)) != facing or q.read(self.fp+0x9D0) != self.anim):
            raise ValueError('Native Man constructor identity/heap/facing differs')
        self.invoke(0x800E7C4C, 0, self.actor)
        # Native MakeFighter locks even skip-entry Man actors. Declare the normal
        # playable-control API boundary without simulating the scene countdown.
        words={0x800D873C:0x0C039FC5,0x800E7F68:0x8C820084,0x800E7F6C:0x904E018F,
               0x800E7F70:0x31CFFFFD,0x800E7F74:0x03E00008,0x800E7F78:0xA04F018F,
               0x800E12E8:0x8CC401B0,0x800E1308:0x808C0008,0x800E1314:0xA04C0006}
        before=q.read(self.fp+0x18C)
        self.control_boundary=dict(API=0x800E7F68,actor=self.actor,FP=self.fp,
            before_flags_word=before,controller_pointer=q.read(self.fp+0x1B0),
            controller_before_hex=self.block(CONTROLLER,10).hex(),
            full_countdown_scene_executed=False,no_host_FP_flag_write=True)
        if any(q.read(at)!=word or rom.word(at)!=word for at,word in words.items()):
            raise ValueError('Native control lock/unlock or Man controller consumer ABI differs')
        if not before&2 or self.control_boundary['controller_pointer']!=CONTROLLER:
            raise ValueError('Native skip-entry Man actor is not locked on its declared controller')
        self.invoke(0x800E7F68,self.actor)
        after=q.read(self.fp+0x18C)
        self.control_boundary.update(after_flags_word=after,
            controller_after_hex=self.block(CONTROLLER,10).hex())
        if after!=before&~2 or self.control_boundary['controller_after_hex']!=self.control_boundary['controller_before_hex']:
            raise ValueError('Native UnlockPlayerControl changed more than its actual control-disable bit')
        self.processes = [r for r in q.native_processes[mark:] if int(r['gobj'],16) == self.actor]
        if (len(self.processes) != 6 or {r['priority'] for r in self.processes} != set(range(6))
                or q.read(self.match+0x20+0x58) != self.actor or q.read(0x800466FC) != self.actor):
            raise ValueError('Native Man six-process/player/common-link registration differs')
        attr = q.read(self.fp+0x9C8)
        if attr != self.resources['BORIS_MAIN'][0]+view.profile['engine']['attribute_offset']:
            raise ValueError('Actual native FTAttributes pointer differs from Main provenance')
        self.attributes = {name: struct.unpack('>f',self.block(attr+off,4))[0] for name,off in (('traction',0x24),('dash_speed',0x28),('dash_decel',0x2C),('run_speed',0x30),('dash_to_run',0x70))}
        self.body_all = [q.read(self.fp+0x8E8+4*(i+view.profile['engine']['common_start']))
                         for i in range(len(view.profile['joints']))]
        self.body_domain = [dict(source_joint=i, name=j['name'], engine_joint=i+4,
                                 DObj=self.body_all[i]) for i,j in enumerate(view.profile['joints'])]
        self.body_domain_proof = self.validate_body_domain()
        self.body = [self.body_all[i] for i in self.body_domain_proof['enabled_source_indices']]

        self.actor_alive, q.host_guard_live = True, True
        self.check()

    def validate_body_domain(self):
        """Exact constructor setup mask, compiled static OR and entire live tree.

        Boris retains26 source tracks/descriptors. The native setup mask enables
        only0..24; descriptor25 is the separate unrequested heavy-item carrier.
        This proves that inactive slot, rather than filtering arbitrary NULLs.
        """
        q,view=self.q,self.view
        attr=q.read(self.fp+0x9C8);setup=q.read(attr+0x29C)
        words=[q.read(setup),q.read(setup+4)]
        table=view.labels['Character.static_part.table']
        static=[q.read(table+view.fighter_id*8+4*i) for i in range(2)]
        hook=view.labels['StaticPart.always_create_static_parts_']
        native={0x800C8E08:0x08000000|((hook>>2)&0x3FFFFFF),0x800C8E0C:0x8E160004,
            0x800C8E20:0x16A00003,0x800C8E28:0x52C0007E,0x800C8E30:0x8E840000,
            0x800C8E34:0x24010012,0x800C8E38:0x10810079,
            0x800C8E50:0x0002C800,0x800C8E54:0x07210063}
        body=[0x02A04025,0x8E150000,0x3C090000|(table>>16),0x35290000|(table&65535),
            0x8D010008,0x000108C0,0x01214821,0x8D210000,0x02A1A825,0x8D210004,
            0x08000000|((0x800C8E10>>2)&0x3FFFFFF),0x02C1B025]
        native.update({hook+4*i:w for i,w in enumerate(body)})
        if any(q.read(at)!=word or self.rom.word(at)!=word for at,word in native.items()):
            raise ValueError('Actual common-part mask/static-OR producer ABI differs')
        if words!=view.profile['engine']['setup_words'] or static!=[0,0]:
            raise ValueError('Actual Boris setup/static-part words differ from source authority')
        effective=[a|b for a,b in zip(words,static)]
        enabled=[i for i in range(26) if effective[i//32]&(1<<(31-i%32))]
        if enabled!=list(range(25)) or [i for i,j in enumerate(view.profile['joints']) if j['setup']]!=enabled:
            raise ValueError('Boris setup mask is not the exact declared25-enabled/one-heavy-inactive domain')
        if any(not self.body_all[i] for i in enabled) or self.body_all[25]!=0 or len(set(self.body_all[:25]))!=25:
            error=ValueError('Native Boris pointer table differs from its exact setup-derived domain')
            error.observed_body_domain=self.body_domain;raise error
        hidden=view.profile['engine']['hidden_parts']
        if [r['root_engine_id'] for r in hidden]!=[2,1,3,29] or q.read(self.fp+0x198)!=1:
            raise ValueError('Own hidden-part/ordinaryflags1 role differs')
        hidden_ptr=q.read(attr+0x2D0)
        actual_hidden=[list(struct.unpack('>4I',self.block(hidden_ptr+16*i,16))) for i in range(4)]
        expected_hidden=[[r[k] for k in ('root_engine_id','parent_engine_id','initialize_matrix','joint_kind')] for r in hidden]
        if actual_hidden!=expected_hidden or any(q.read(self.fp+0x8E8+4*r[0]) for r in actual_hidden):
            raise ValueError('Unused hidden carriers are not exactly absent under current ordinaryflags1')
        descriptor=[]
        raw=bytes(view.table[view.definitions['BORIS_CHARACTER']].extract('data'))
        for detail in ('high_offset','low_offset'):
            off=view.profile['descriptor'][detail]
            kinds=[struct.unpack_from('>I',raw,off+44*i)[0] for i in range(27)]
            if kinds[:26]!=[j['kind_depth'] for j in view.profile['joints']] or kinds[26]!=18:
                raise ValueError('Compiled full26 descriptor topology/terminator differs')
            empty=struct.unpack_from('>I',raw,off+44*25+4)[0]
            if empty!=0 or view.profile['joints'][25]['name']!='item_heavy':
                raise ValueError('Inactive heavy carrier unexpectedly owns a compiled display')
            descriptor.append(dict(detail=detail,offset=off,kinds=kinds,heavy_display_word=empty))
        # Exact children and siblings, then an exhaustive traversal: no missing,
        # duplicated, cyclic or foreign live body node is excused by a NULL slot.
        children={None:[0]}
        for i in enabled:children.setdefault(i,[])
        for i in enabled[1:]:children[view.profile['joints'][i]['parent']].append(i)
        if q.read(self.top+0x10)!=self.body_all[0]:raise ValueError('Native TopN child is not body root0')
        for parent,ids in children.items():
            parent_node=self.top if parent is None else self.body_all[parent]
            if q.read(parent_node+0x10)!=(self.body_all[ids[0]] if ids else 0):
                raise ValueError('Native body child head differs from exact source tree')
            for k,i in enumerate(ids):
                node=self.body_all[i]
                actual=[q.read(node+off) for off in (4,0x14,0xC,8)]
                expected=[self.actor,parent_node,self.body_all[ids[k-1]] if k else 0,self.body_all[ids[k+1]] if k+1<len(ids) else 0]
                if actual!=expected:raise ValueError('Native body owner/parent/sibling topology differs')
        seen=[]
        def visit(node):
            while node:
                if node in seen or node not in self.body_all[:25]:raise ValueError('Native full body tree is cyclic or foreign')
                seen.append(node);visit(q.read(node+0x10));node=q.read(node+8)
        visit(q.read(self.top+0x10))
        if seen!=self.body_all[:25]:raise ValueError('Full native body DFS differs from25 enabled descriptors')
        return dict(source_descriptor_and_packet_count=26,enabled_source_indices=enabled,
            disabled_source_indices=[25],inactive_role='item_heavy engine29: setup bit0, displayNULL, hidden flag absent',
            setup_pointer=setup,actual_setup_words=words,actual_static_OR_words=static,effective_words=effective,
            actual_hidden_table=actual_hidden,actual_compiled_descriptors=descriptor,
            entire_native_body_DFS=seen,live_body_count=len(seen),native_producer_words={hex(a):hex(w) for a,w in native.items()})

    def status_cache(self):
        q = self.q
        out = []
        for n, cap, at in ((0x18,0x1C,0x20),(0x24,0x28,0x2C)):
            count, maximum, pointer = [q.read(0x800D62E0+v) for v in (n,cap,at)]
            if not 0 <= count <= maximum:
                raise ValueError('Native File status capacity exceeded')
            # The compiled occupied-File hook advertises768 while its exact
            # file_table..custom_heap_address reservation holds256 records.
            # Prove the physical extent independently, without changing it.
            if n == 0x18:
                begin = self.view.labels['file_table']
                end = self.view.labels['custom_heap_address']
                if end-begin != 0x800 or pointer != begin or count > (end-begin)//8:
                    raise ValueError('Native File occupied status exceeds its actual compiled backing')
            elif pointer != 0x803A2000 or maximum != 7 or count > 7:
                raise ValueError('Native File force status exceeds its declared7-record backing')
            out.extend((q.read(pointer+8*i),q.read(pointer+8*i+4)) for i in range(count))
        return out

    def verify_stage(self):
        q = self.q
        logical = LogicalFiles(self.view.table)
        self.stage = stage_record(self.rom, logical, STAGE)
        residents = self.status_cache()
        def native(point):
            matches = [base for fid,base in residents if fid == point[0]]
            if len(matches) != 1:
                raise ValueError('Stage logical File is absent or aliased in native status')
            return matches[0]+point[1]
        header = (self.stage['file'],self.stage['ground_header_offset'])
        geo = self.stage['geometry']
        if q.read(0x80131300) != native(header) or q.read(0x80131368) != native(geo):
            raise ValueError('Actual native MP header/geometry is not the inspected stage File')
        for off,cell in ((4,0x80131370),(8,0x80131374),(12,0x80131378),(24,0x80131380)):
            if q.read(cell) != native(logical.pointer((geo[0],geo[1]+off))):
                raise ValueError('Native stage arrays differ from logical File relocation')
        yak_base = q.read(0x80131304)
        self.floor_carrier = q.read(yak_base+8)
        self.floor_points = [list(p) for p in next(f['points'] for g in self.stage['collision_groups'] for f in g['floors'] if f['line']==1)]
        self.floor_carrier_words = self.block(self.floor_carrier+0x1C,0x30)
        identity = struct.pack('>3f',0,0,0)
        if (self.block(self.floor_carrier+0x1C,12) != identity or self.block(self.floor_carrier+0x30,12) != identity
                or self.block(self.floor_carrier+0x40,12) != struct.pack('>3f',1,1,1)):
            raise ValueError('Declared Sector Z main-floor carrier is not static identity')
        # This is the generated MPVertexInfo table, not source MPLineInfo.
        # Native allocation, initialization, and ownership consumer all use10 bytes.
        words={0x800FB024:0x00042080,0x800FB028:0x00812021,0x800FB02C:0x00042040,
               0x800FB040:0xAC22136C,0x800FB218:0xA1DE0000,0x800FB2B8:0x2407000A,
               0x800FB2E8:0x01270019,0x800FB2F4:0xA1620001,
               0x800FC77C:0x00117880,0x800FC780:0x01F17821,0x800FC788:0x000F7840,
               0x800FC790:0x93020000}
        info,line_count=q.read(0x8013136C),q.read(0x80131384)
        self.stage_observation=dict(vertex_info_pointer=info,native_line_count=line_count,
            line_id=1,stride_bytes=10,row_address=info+10,
            native_stride_and_store_words={hex(at):hex(q.read(at)) for at in words})
        if not info or line_count<2:
            raise ValueError('Native MPVertexInfo table cannot contain main-floor line1')
        row=self.block(info+10,10)
        values=struct.unpack('>BBhhhh',row)
        self.stage_observation.update(raw_hex=row.hex(),fields=dict(zip(
            ('yakumono_id','line_type','coll_pos_next','coll_pos_prev','edge_next_line_id','edge_prev_line_id'),values)),
            vertex_info_malloc=[r for r in q.malloc_rows if r['result']==info])
        if any(q.read(at)!=word or self.rom.word(at)!=word for at,word in words.items()):
            raise ValueError('Native MPVertexInfo allocation/initialization/consumer ABI differs')
        if values[:2]!=(2,0):
            raise ValueError('Native main-floor line1 does not belong to floor-kind/yakumono2')
        if self.runtime_floor_points()!=self.floor_points:
            raise ValueError('Native MP/GR main-floor vertices differ from the inspected File geometry')

    def runtime_floor_points(self):
        q = self.q
        links, ids, vertices = [q.read(at) for at in (0x80131378,0x80131374,0x80131370)]
        first, count = [q.read(links+4+off,2) for off in (0,2)]
        if not 2 <= count <= 32:
            raise ValueError('Native controlled floor polyline has an unexpected vertex domain')
        points=[]
        for i in range(count):
            index=q.read(ids+2*(first+i),2)
            points.append(list(struct.unpack('>hhH',self.block(vertices+6*index,6))))
        return points

    def check(self):
        q = self.q
        self.status_cache()
        if any(self.block(at,16) != self.guard for at in self.guards):
            raise ValueError('Native File guard changed')
        if any(self.block(at,len(raw)) != raw for at,raw in self.resources.values()):
            raise ValueError('Native actor altered relocated Main/model bytes')
        if self.block(self.floor_carrier+0x1C,0x30) != self.floor_carrier_words:
            raise ValueError('Main-floor carrier moved during the controlled runway')
        if self.runtime_floor_points()!=[list(p) for p in self.floor_points]:
            raise ValueError('Native main-floor geometry changed during the controlled runway')
        if self.actor_alive and (q.read(self.actor+0x84) != self.fp or q.read(self.fp+0x9D0) != self.anim
                or q.read(self.ft_data+0x74) != self.anim_size):
            raise ValueError('Native actor generation or real animation allocation changed')

    def restore_controller(self):
        for i, value in enumerate(self.saved_controller):
            self.q.write(CONTROLLER+i, value, 1)

    def actor_aobjs(self):
        q = self.q
        allocated = {r['result'] for r in q.events if r['name']=='AObj_get'}
        native_allocated = {r['result'] for r in q.malloc_rows
            if r['return_pc']==0x80007E28 and r['args'][:2]==[N.AOBJ_BYTES,4]}
        if allocated != native_allocated:
            raise ValueError('Live native AObj address lacks exact sizeof/align malloc provenance')
        linked, rows = set(), []
        for i, node in enumerate(self.body):
            parent = self.view.profile['joints'][i]['parent']
            if q.read(node+4)!=self.actor or q.read(node+0x14)!=(self.top if parent is None else self.body[parent]):
                raise ValueError('Native ordinary body owner/parent differs from protected source')
            at, tracks = q.read(node+0x6C), set()
            while at:
                if at in linked or at not in allocated:
                    raise ValueError('Native actor AObj list is cyclic/aliased/foreign')
                linked.add(at);track=q.read(at+4,1)
                if track in tracks or len(tracks)>=9:
                    raise ValueError('Native actor AObj track is duplicated or excessive')
                tracks.add(track);at=q.read(at)
            if not tracks or not tracks.issubset({1,2,3,5,6,7,8,9,10}):
                raise ValueError('Actual Boris body has an absent or foreign native track')
            rows.append(dict(source_joint=i,DObj=node,tracks=sorted(tracks)))
        at, free = q.read(N.AOBJ_HEAD), set()
        while at:
            if at in free or at in linked or at not in allocated:
                raise ValueError('Native global AObj free chain is cyclic/foreign/aliases actor')
            free.add(at);at=q.read(at)
        if q.read(N.AOBJ_ACTIVE)!=len(allocated-free):
            raise ValueError('Native global AObj pool accounting differs from real get/return provenance')
        return linked, dict(body_AObjs=len(linked),body_joint_count=len(self.body),body_rows=rows,
            global_active=q.read(N.AOBJ_ACTIVE),global_free=len(free),global_allocated=len(allocated))

    def destroy(self):
        self.restore_controller()
        own, pool_before = self.actor_aobjs()
        mark = len(self.q.events)
        self.invoke(0x800D78E8, self.actor)
        self.actor_alive = False
        returned = [r['args'][0] for r in self.q.events[mark:] if r['name']=='AObj_return']
        if any(returned.count(at)!=1 for at in own):
            raise ValueError('Native actor destruction did not return each actual body AObj exactly once')
        fp = self.invoke(0x800D7594)
        if fp != self.fp:
            raise ValueError('Native FP free-pool roundtrip differs')
        self.invoke(0x800D75EC, fp)
        self.check()
        return dict(native_destroy_executed=True, native_AObj_returns=len(returned),
            global_AObj_active_after=self.q.read(N.AOBJ_ACTIVE), FP_pool_roundtrip_exact=True,
            body_AObjs_returned_once=len(own),native_pool_before_destroy=pool_before,
            SC_scene_teardown_or_global_stage_AObj_zero_accepted=False)
