"""Fresh real-GC/File/Demo context for Jack's declared ordinary25 movement consumer.

No module globals are replaced. API input structures live outside RDRAM; all
native allocations must use the declared real Task heap inside the zero8MiB
context. ROM I/O, VPK, bzero and unused particle registration are leaf services.
This module alone executes nothing and grants no native acceptance.
Engine lifecycle code is carried verbatim from the executed SubZero Demo
fixture; only explicit character File labels/context branding differ. No SubZero
source, actions, profile, package guard or qualification is imported.
"""
from pathlib import Path
import hashlib
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model'), str(ROOT/'tests')]
from SSB import VPK
from tests.blitz_mips import STOP, signed, float_word
from tests.css_native_files import compiled_fighter_count
from scripts.bomberman.probe_native_suit_materials_v9 import LocalCpu, LocalRom
from scripts.bomberman.runtime.verify_native_heap import relocation_size

HEAP_BEGIN, HEAP_END, HEAP_CURSOR = 0x802459D0, 0x803903E0, 0x800465F4
AOBJ_HEAD, AOBJ_ACTIVE, AOBJ_BYTES = 0x80046A20, 0x80046A24, 0x24
FILE_FORCE = 0x800CDDD8
TRS = (0x30, 0x34, 0x38, 0x1C, 0x20, 0x24, 0x40, 0x44, 0x48)
ENTRIES = {0x80004980: 'malloc', 0x80007E04: 'AObj_get',
           0x80007EB0: 'AObj_return', 0x80008E78: 'AObj_add_DObj',
           0x80008EE4: 'AObj_remove_DObj', 0x80008F44: 'AObj_add_MObj',
           0x80008FB0: 'AObj_remove_MObj', FILE_FORCE: 'File_force',
           0x800C8DB4: 'joint_setup', 0x800E07D4: 'animation_player',
           0x800EC238: 'native16_parser', 0x8000BB04: 'speed_API'}
TEXT = ((0x80007E04, 0xD8, '5f6655867d181ecd5b56d31275b4f3ab019e7126c64c7fbb5b2e119ad244b37a'),
        (0x800D78B4, 0x34, '5bf669c35837a64b1b364d96bfb1308e1f21f6bb9c276dffb53cdd4e507e663a'),
        (0x803905CC, 0x28, None),
        (0x80008F44, 0x6C, '75f61b157b0c0899185b655ccdf930d07e71d742606f6fe2f8c05b8396dd4853'),
        (0x80008FB0, 0x60, '7199fccf79eb712284b2e8de051f9bf7db4ca4450eaae64bb14fb59d4a7051ba'))
MENU_RECORD = (0x1079C0, 0x109FB0, 0x803903E0, 0x803903E0,
               0x80390BE0, 0x80390BE0, 0x803929D0, 0x803929D0, 0x80392A00)
PRIMARY = {
    'artifacts/bomberman/research/native/objanim.c': 'eddedabd7aaffb4090e01fe0edcfac77f4262f42b91a3fe8faeddae2e3356dde',
    'artifacts/bomberman/research/native/objdef.h': 'def1b49f37798713eff33c48c5fa6d479596a84eab4599bd885d9b0f09a06b3d',
    'artifacts/bomberman/research/native/objman.c': '65827df0a5de50300e9874cb1f008bebe009732315dc1c779f53f5f3ea07faf6',
    'artifacts/bomberman/research/native/objtypes.h': '08b5b3edd14d8576d29aef2a69cd088fdc2c7de25ec86c85076fd2cab42310af',
    'artifacts/bomberman/research/native/ftmanager.c': '092c5de5e77373822bd29f6ece8a84efedffb8705eb4310e9d3713b83fcac996',
    'artifacts/bomberman/research/native/ftmain.c': '16b94385756eba833da25f09c35a5566d9196c4026b482698f862f06422757b8',
    'artifacts/bomberman/research/native/ftanim.c': 'ce1117762b59daa30005b877d76300f9ab7d605f31261d8bc1eef21f67e5a370',
    'artifacts/bomberman/research/native/scsubsysfighter.c': 'd068ca054fbb2a30dfe70d44055fda0d6a4c9266d95c28303edf87c08aeba1ed',
}


def block(cpu, address, length):
    match = cpu.region(address, length)
    if match is None:
        raise ValueError('Required native RAM extent is unmapped')
    memory, offset = match
    return bytes(memory[offset:offset+length])


class DemoRom(LocalRom):
    def offset(self, address):
        if 0x803903E0 <= address < 0x803929D0:
            return address-0x80288A20
        return super().offset(address)


class DemoCpu(LocalCpu):
    initialization_context = 'skellington-movement-pinned-US-initialized-segments-v3'
    def __init__(self, rom):
        self.pending = []
        self.events = []
        self.malloc_rows = []
        self.entry_counts = {name: 0 for name in ENTRIES.values()}
        self.previous_fetch = None
        self.file_window = None
        self.allowed_motion = None
        self.motion_alloc = None
        self.motion_pointer_reads = {}
        self.motion_script_read_max = {}
        self.sizing_window = None
        self.sizing_writes = {}
        super().__init__(rom)

    def close_returns(self, pc):
        # Observe the first instruction after the actual return, including
        # branch-first callees. Ordinary() alone misses a leading J/JR.
        while (self.pending and self.pending[-1]['return_pc'] == pc
               and self.pending[-1]['stack'] == self.r[29]):
            row = self.pending.pop()
            row.update(result=self.r[2], heap_after=self.read(HEAP_CURSOR),
                       AObj_active_after=self.read(AOBJ_ACTIVE))
            if row['name'] == 'malloc':
                size, alignment = row['args'][:2]
                pointer = row['result']
                before, after = row['heap_before'], row['heap_after']
                if (not alignment or alignment & (alignment-1) or alignment > 0x1000
                        or not HEAP_BEGIN <= before <= after <= HEAP_END):
                    raise ValueError('Native Task allocation alignment/cursor is outside its real heap')
                if size:
                    if (not pointer or pointer < before or pointer % alignment
                            or pointer+size > after or after > HEAP_END):
                        raise ValueError('Native Task malloc failed or escaped its actual request extent')
                elif pointer and not before <= pointer <= after:
                    raise ValueError('Zero-size native Task allocation returned an unrelated address')
                self.malloc_rows.append(dict(row))
            if row['name'] == 'AObj_get':
                if not row['result'] or row['AObj_active_after'] != row['AObj_active_before']+1:
                    raise ValueError('Real AObj allocator did not return one active native object')
            if row['name'] == 'AObj_return' and row['AObj_active_after']+1 != row['AObj_active_before']:
                raise ValueError('Real AObj return did not decrement its native active count once')
            if row['name'] == 'File_force':
                self.file_window = None
            if row['name'] == 'AObj_add_MObj':
                row.update(material_head_after=self.read(row['args'][0]+0x90),
                           material_track_after=self.read(row['result']+4,1))
            if row['name'] == 'AObj_remove_MObj':
                row.update(material_head_after=self.read(row['args'][0]+0x90),
                           material_wait_after=self.read(row['args'][0]+0x98),
                           native_free_head_after=self.read(AOBJ_HEAD))
            self.events.append(row)

    def read(self, address, size=4, *, instruction=False):
        if instruction and address != self.previous_fetch:
            self.close_returns(address)
            if address in ENTRIES:
                if address in self.traps or super().read(address, size, instruction=True) != self.rom.word(address):
                    raise ValueError('Observed native entry is trapped or its effective text differs')
                name = ENTRIES[address]
                self.entry_counts[name] += 1
                row = dict(name=name, entry=address, args=list(self.r[4:8]),
                           return_pc=self.r[31], stack=self.r[29],
                           heap_before=super().read(HEAP_CURSOR),
                           AObj_active_before=super().read(AOBJ_ACTIVE))
                if name == 'File_force' and self.allowed_motion is not None:
                    fid, binary = self.allowed_motion
                    if self.motion_alloc is None or self.r[4:6] != [fid, self.motion_alloc[0]]:
                        raise ValueError('Actual status File load differs from the current compiled motion/real heap')
                    if len(binary) > self.motion_alloc[1]:
                        raise ValueError('Compiled motion exceeds genuine native animation allocation')
                    self.file_window = (self.motion_alloc[0], self.motion_alloc[1])
                if name in ('AObj_add_MObj','AObj_remove_MObj'):
                    row.update(material_head_before=super().read(self.r[4]+0x90),
                               native_free_head_before=super().read(AOBJ_HEAD))
                if name == 'joint_setup':
                    setup = super().read(self.r[29]+0x10)
                    row.update(setup_pointer=setup,
                               setup_words=[super().read(setup), super().read(setup+4)])
                self.pending.append(row)
            self.previous_fetch = address
        if not instruction and self.allowed_motion is not None and self.motion_alloc is not None:
            fid, binary = self.allowed_motion
            begin, extent = self.motion_alloc
            if begin <= address < begin+extent:
                if 0x800EC238 <= self.pc < 0x800ECCA4:
                    if address+size > begin+len(binary):
                        raise ValueError('Native16 parser read beyond the actual compiled animation payload')
                    self.motion_script_read_max[fid] = max(self.motion_script_read_max.get(fid, 0), address+size-begin)
                if 0x800C87F4 <= self.pc < 0x800C88AC and address < begin+26*4:
                    if size != 4 or (address-begin) % 4:
                        raise ValueError('Native ordinary pointer-array consumer uses an unexpected operand')
                    self.motion_pointer_reads.setdefault(fid, set()).add((address-begin)//4)
        return super().read(address, size, instruction=instruction)

    def write(self, address, value, size=4):
        if self.sizing_window is not None:
            begin, end = self.sizing_window
            if begin <= address < end:
                if size != 4 or (address-begin) % 4 or address+size > end:
                    raise ValueError('Native sizing wrote a partial/out-of-bounds sizing-table field')
                self.sizing_writes[address] = self.sizing_writes.get(address, 0)+1
        if self.file_window is not None and HEAP_BEGIN <= address < HEAP_END:
            begin, extent = self.file_window
            if not begin <= address <= begin+extent-size:
                raise ValueError('Native motion File relocation wrote another real Task allocation')
        return super().write(address, value, size)

    def ordinary(self, pc):
        instruction = self.read(pc, instruction=True)
        if instruction >> 26 == 0 and instruction & 63 in (26, 27):
            self.pc = pc
            a, b = self.r[instruction >> 21 & 31], self.r[instruction >> 16 & 31]
            if instruction & 63 == 26:
                a, b = signed(a), signed(b)
            if not b:
                raise ArithmeticError('Native integer division by zero')
            quotient = abs(a)//abs(b)*(-1 if (a < 0) != (b < 0) else 1)
            self.lo, self.hi = quotient & 0xFFFFFFFF, (a-quotient*b) & 0xFFFFFFFF
            return
        return super().ordinary(pc)

    def run(self, *args, **kwargs):
        self.previous_fetch = None
        try:
            result = super().run(*args, **kwargs)
            self.close_returns(STOP)
            if self.pending:
                raise ValueError('A watched native call lacks its matching SP/PC return')
            return result
        except BaseException as error:
            error.native_demo_fault = dict(pc=self.pc, ra=self.r[31], sp=self.r[29],
                registers=list(self.r), watched_pending=self.pending,
                recent_watched_events=self.events[-20:], last_service_calls=self.calls[-16:])
            raise


class NativeFiles:
    """Explicit CPU injection of the established NativePreviewFiles read set.

    Its CSS load() method fabricates FP inputs, so that method is deliberately
    absent here. Only native File initialization and ROM I/O leaves are reused.
    """
    def __init__(self, view):
        self.view = view
        self.rom = rom = DemoRom(view.rom_path)
        self.labels = labels = view.labels
        self.cpu = q = DemoCpu(rom)
        self.table, self.table_start, self.table_count = view.table, view.table_position, view.table_count
        self.fighter_count = compiled_fighter_count(labels)
        q.map(0x80000000, bytes(0x800000))
        q.map(0x80000400, rom.data[0x1000:0x81000])  # LocalCpu clamps initialized SYS exactly.
        for begin, end, delta in ((0x800CD620, 0x800CE050, 0x80084620),
                                  (0x800D6FE0, 0x800D78B4, 0x80084800)):
            q.map(begin, rom.data[begin-delta:end-delta])
        q.map(0x80116000, rom.block(0x80116000, 0x20000))
        q.map(0x80400000, rom.block(0x80400000, labels['custom_heap']-0x80400000))
        q.write(0x800A4AD0, 0x10, 1)  # Declared Demo/CSS scene API input only.
        q.write(labels['VsRemixMenu.vs_mode_flag'], 0)
        for fighter in range(self.fighter_count):
            data = q.read(0x80116E10+fighter*4)
            for field in (0x28, 0x2C, 0x30, 0x34, 0x3C, 0x40, 0x44, 0x48):
                cell = q.read(data+field)
                if cell:
                    q.write(cell, 0)
        for i, value in enumerate((0x10000, 0x8013C4C0, HEAP_END, HEAP_BEGIN)):
            q.write(0x800465E8+4*i, value)
        self.payloads, self.dma_reads, self.decompressions = {}, [], []
        data_start = self.table_start+(self.table_count+1)*12
        for index, entry in enumerate(self.table):
            offset = struct.unpack_from('>I', rom.data, self.table_start+12*index)[0] & 0x7FFFFFFF
            self.payloads[data_start+offset] = entry.data

        def store(address, data):
            if q.file_window is not None and HEAP_BEGIN <= address < HEAP_END:
                begin, extent = q.file_window
                if not begin <= address <= begin+extent-len(data):
                    raise ValueError('Motion ROM I/O leaf escapes the actual native animation allocation')
            memory, offset = q.region(address, len(data)) or (None, None)
            if memory is None:
                raise ValueError('Native File I/O outside mapped RAM')
            memory[offset:offset+len(data)] = data

        def dma(cpu):
            offset, length = cpu.r[4] & 0x0FFFFFFF, cpu.r[6]
            if offset+length > len(rom.data):
                raise ValueError('Native DMA ROM range exceeds matching image')
            self.dma_reads.append([offset, cpu.r[5], length])
            store(cpu.r[5], rom.data[offset:offset+length])

        def compressed(cpu):
            offset = cpu.r[4] & 0x0FFFFFFF
            payload = self.payloads[offset]
            if payload[:4] != b'vpk0':
                raise ValueError('VPK leaf requested non-VPK payload')
            data = VPK.dec_file(payload)
            if len(data) != int.from_bytes(payload[4:8], 'big'):
                raise ValueError('VPK output length differs')
            self.decompressions.append([offset, cpu.r[5], len(data)])
            store(cpu.r[5], data)

        q.traps[0x80002CA0] = dma
        q.traps[0x80003690] = compressed
        q.traps[0x801159F8] = lambda cpu: cpu.r.__setitem__(2, 0)
        q.traps[0x801159B0] = lambda cpu: cpu.r.__setitem__(2, 0)
        q.map(0x81000000, bytes(0x10000))  # External GC/File/FTDesc API inputs, never an allocation bank.
        self.file_init()

    def file_init(self):
        q = self.cpu
        for i, value in enumerate((self.table_start, self.table_count, 0, 0, 0x803A1000, 120, 0x803A2000, 7)):
            q.write(0x81009000+4*i, value)
        q.run(0x800CDF78, a0=0x81009000, limit=20000)
        if q.read(0x800D62F8) != 0:
            raise ValueError('Native fresh File status unexpectedly populated')


def relocated_packet(binary, base):
    """Independent internal-chain relocation; no ignored bytes or host pointers."""
    expected = bytearray(binary)
    site, seen = 0, set()
    while True:
        if site in seen or site % 4 or not 0 <= site <= len(binary)-4:
            raise ValueError('Motion internal relocation chain is cyclic or out of bounds')
        seen.add(site)
        word = int.from_bytes(binary[site:site+4], 'big')
        target = (word & 0xFFFF)*4
        if not 0 <= target < len(binary):
            raise ValueError('Motion relocation target escapes its compiled payload')
        struct.pack_into('>I', expected, site, base+target)
        following = word >> 16
        if following == 0xFFFF:
            break
        site = following*4
    return bytes(expected), sorted(seen)


class DemoContext:
    def __init__(self, view, facing):
        if type(facing) is not int or facing not in (-1, 1):
            raise ValueError('Exactly two declared native descriptor facings')
        self.view, self.facing = view, facing
        self.files = files = NativeFiles(view)
        q = files.cpu
        self.q, self.rom = q, files.rom
        for at in (0x41DE4, 0x923F0):
            if struct.unpack_from('>9I', self.rom.data, at) != MENU_RECORD:
                raise ValueError('Matching native MenuCore overlay mapping required')
        for begin, end, delta in ((0x800C7840, 0x800D62B0, 0x80084620),
                                  (0x800D6FE0, 0x80116000, 0x80084800),
                                  (0x803903E0, 0x803929D0, 0x80288A20)):
            q.map(begin, self.rom.data[begin-delta:end-delta])
        for begin, length, digest in TEXT:
            effective = block(q, begin, length)
            if effective != self.rom.block(begin, length) or (digest is not None and hashlib.sha256(effective).hexdigest() != digest):
                raise ValueError('Primary native AObj/heap/status ABI text differs')
        if ([q.read(0x800D7FF4), q.read(0x800D7FFC)] != [0x8ECF0038, 0xAC4F09D0]
                or q.read(0x800E7590) != 0x0C033776 or q.read(0x800E7594) != 0x8E2509D0):
            raise ValueError('Native FTDesc heap store/force-File-load ABI differs')
        for i in range(files.fighter_count):
            data = q.read(0x80116E10+4*i)
            primary = q.read(data+0x6C)  # Native inline count; only menu+70 is a pointer.
            menu, count_at = q.read(data+0x68), q.read(data+0x70)
            if not 0 <= primary <= 512:
                raise ValueError('Native inline primary count exceeds bounded scan')
            if 0x80390000 <= count_at < 0x80400000:
                q.map(count_at, self.rom.block(count_at, 4))
            count = q.read(count_at)
            if not 0 <= count <= 512:
                raise ValueError('Native menu indirect count exceeds bounded scan')
            if count and 0x80390000 <= menu < 0x80400000:
                q.map(menu, self.rom.block(menu, 12*count))

        def zero(cpu):
            address, length = cpu.r[4:6]
            memory, offset = q.region(address, length) or (None, None)
            if memory is None:
                raise ValueError('Native bzero request outside declared RAM')
            memory[offset:offset+length] = bytes(length)
        q.traps[0x800315B0] = zero
        task = 0x8013B99C-0x80001D80
        size = lambda offset: struct.unpack_from('>I', self.rom.data, task+offset)[0]
        setup = [0, 0, size(0x44), 0, 0, 0, 0, 0, 0, 0, size(0x58), 0, 0,
                 0, 0, 0, 0, 0, 0, 0, size(0x74), 0, 0, size(0x7C), 0, 0, size(0x84)]
        for i, value in enumerate(setup):
            q.write(0x81008000+4*i, value)
        self.invoke(0x8000A6E0, 0x81008000)
        if q.read(AOBJ_HEAD) or q.read(AOBJ_ACTIVE):
            raise ValueError('Fresh real GC setup unexpectedly contains preprovided AObj slots')
        self.native_GC_setup_words = setup
        cache, self.size_requests = {}, []
        def get_size(cpu):
            fid = cpu.r[4]
            if not 0 <= fid < files.table_count:
                raise ValueError('Native roster scan requested an invalid actual File')
            if fid not in cache:
                cache[fid] = relocation_size(files.table, fid)
            self.size_requests.append([fid, cache[fid]])
            cpu.r[2] = cache[fid]
        q.traps[0x800CDBD0] = get_size
        sizes = view.labels['Character.SEGMENT_SIZE_TABLE']
        size_end = view.labels['Character.SEGMENT_SIZE_TABLE_END']
        q.sizing_window = (sizes, size_end)
        self.invoke(0x800D6FE0)
        q.sizing_window = None
        if set(q.sizing_writes) != set(range(sizes, size_end, 4)):
            raise ValueError('Native sizing did not actually write all3 fields of every derived roster row')
        del q.traps[0x800CDBD0]  # All later File size/load/allocation paths are genuine native calls.
        self.roster_sizes = [[q.read(sizes+12*i+4*j) for j in range(3)] for i in range(files.fighter_count)]
        self.own_sizes = self.roster_sizes[view.fighter_id]
        if any(not 0 <= value <= 0x800000 for row in self.roster_sizes for value in row):
            raise ValueError('Native sizing result exceeds the physical8MiB addressable context')
        files.file_init()
        self.invoke(0x800D7194, 3, 1)
        self.invoke(0x800D786C, view.fighter_id)
        data = q.read(0x80116E10+4*view.fighter_id)
        # Primary ftManagerSetupFilesAllKind only enters full Kind setup when
        # Main is NULL. Demo manager initialization may already load Main.
        # Use the real documented Kind API, never repair the shared motion
        # bank235 publisher or suppress its Command parser.
        before_full_kind = {field: q.read(q.read(data+field)) for field in (0x28,0x2C,0x34)}
        self.invoke(0x800D7710, view.fighter_id)
        publications = {}
        for id_field, cell_field, role in ((0,0x28,'Main'),(4,0x2C,'motionbank'),(0xC,0x34,'model')):
            fid, cell = q.read(data+id_field), q.read(data+cell_field)
            if not 0 <= fid < files.table_count or not cell:
                raise ValueError('Actual native kind File ID/publisher missing: '+role)
            base = q.read(cell)
            payload_bytes = len(bytes(view.table[fid].extract('data')))
            if not base or q.region(base,payload_bytes) is None:
                raise ValueError('Genuine full Kind setup did not publish resident '+role)
            publications[role] = dict(File=fid,publisher_cell=cell,base=base,
                payload_bytes=payload_bytes,before=before_full_kind[cell_field])
        self.full_kind_file_setup = dict(native_entry=0x800D7710,after_all_kind_entry=0x800D786C,
            published_files=publications,no_host_pointer_or_moveset_parser_repair=True)
        self.ft_data = data
        self.anim_size = q.read(data+0x74)
        count_before = len(q.malloc_rows)
        self.anim = self.invoke(0x800D78B4, view.fighter_id)
        allocations = q.malloc_rows[count_before:]
        if (len(allocations) != 1 or allocations[0]['result'] != self.anim
                or allocations[0]['args'][:2] != [self.anim_size, 16]
                or self.anim_size != max(self.own_sizes[1:]) or not self.anim_size):
            raise ValueError('Real allocated animation extent differs from native FTData/sizing')
        q.motion_alloc = (self.anim, self.anim_size)
        self.resources = {}
        for field, name, definition in ((0x28, 'Main', 'SKELLINGTON_MAIN'), (0x34, 'model', 'SKELLINGTON_CHARACTER')):
            base = q.read(q.read(data+field))
            raw = bytes(view.table[view.definitions[definition]].extract('data'))
            if not base:
                raise ValueError('Native File publisher omitted own Main/model')
            self.resources[name] = (base, block(q, base, len(raw)))
        descriptor = 0x81004000
        self.default_descriptor = self.rom.block(0x80116DD0, 0x40)
        for i, value in enumerate(self.default_descriptor):
            q.write(descriptor+i, value, 1)
        for offset, value in ((0, view.fighter_id), (0x10, facing & 0xFFFFFFFF), (0x28, 3), (0x38, self.anim)):
            q.write(descriptor+offset, value)
        self.submitted_descriptor = block(q, descriptor, 0x40)
        self.actor = self.invoke(0x800D7F3C, descriptor)
        self.fp = q.read(self.actor+0x84)
        self.constructor_fp_heap = q.read(self.fp+0x9D0) if self.fp else 0
        if (not self.actor or not self.fp or q.read(self.fp+8) != view.fighter_id
                or q.read(self.fp+0x20) != 3 or self.constructor_fp_heap != self.anim
                or signed(q.read(self.fp+0x44)) != facing):
            raise ValueError('Real Demo constructor did not publish the requested identity/heap/facing')
        self.body = [q.read(self.fp+0x8E8+4*(i+4)) for i in range(25)]
        if not all(self.body) or len(set(self.body)) != 25:
            raise ValueError('Native constructor lacks25 distinct actual ordinary body DObjs')
        self.top = q.read(self.fp+0x8E8)
        self.constructor_top_TRS = [q.read(self.top+offset) for offset in TRS]
        self.actor_alive = True
        self.native_context_receipt = q.initialization_receipt
        self.check_resources()

    def invoke(self, entry, a0=0, a1=0, a2=0, a3=0, limit=4000000):
        q = self.q
        # A validation read is not an executed entry fetch. Observing it as an
        # instruction would fabricate an extra call before the ABI args exist.
        if entry in q.traps or q.read(entry) != self.rom.word(entry):
            raise ValueError('Required genuine native entry is trapped or mapped incorrectly')
        q.r[5:8] = [a1, a2, a3]
        q.run(entry, a0=a0, limit=limit)
        return q.r[2]

    def check_resources(self):
        if any(block(self.q, at, len(raw)) != raw for at, raw in self.resources.values()):
            raise ValueError('Native Demo/player changed its relocated Main/model resource')
        if getattr(self, 'actor_alive', False) and (
                [self.q.read(self.top+offset) for offset in TRS] != self.constructor_top_TRS
                or signed(self.q.read(self.fp+0x44)) != self.facing
                or self.q.read(self.fp+0x9D0) != self.anim or self.q.read(self.ft_data+0x74) != self.anim_size):
            raise ValueError('Animation-only Demo path changed actual constructor TopN TRS/facing')

    def set_motion(self, binding):
        q = self.q
        q.allowed_motion = (binding['file'], binding['binary'])
        first_event = len(q.events)
        self.invoke(0x803905CC, self.actor, binding['action'])
        expected, sites = relocated_packet(binding['binary'], self.anim)
        calls = [r for r in q.events[first_event:] if r['name'] == 'File_force']
        if (len(calls) != 1 or calls[0]['args'][:2] != [binding['file'], self.anim]
                or block(q, self.anim, len(expected)) != expected
                or q.read(self.fp+0x9CC) != self.anim or q.read(self.fp+0x198) != 1
                or q.read(self.fp+0x24) != binding['action']):
            raise ValueError('Actual status load/published resource/flags/action differs')
        self.loaded_packet = expected
        self.check_resources()
        return dict(File=binding['file'], real_animation_heap=self.anim,
                    real_animation_heap_bytes=self.anim_size, relocated_payload_bytes=len(expected),
                    internal_relocation_sites=sites, entire_relocated_packet_exact=True)

    def topology_and_aobjs(self):
        q = self.q
        visited = []
        def walk(node, parent):
            previous = 0
            while node:
                if node in visited or len(visited) >= 25 or node not in self.body:
                    raise ValueError('Actual ordinary body traversal is cyclic/extra/missing')
                if (q.read(node+4) != self.actor or q.read(node+0x14) != parent
                        or q.read(node+0xC) != previous):
                    raise ValueError('Native DObj owner/parent/previous-sibling differs')
                visited.append(node)
                walk(q.read(node+0x10), node)
                previous, node = node, q.read(node+8)
        walk(q.read(self.top+0x10), self.top)
        if visited != self.body:
            raise ValueError('Native ordinary DFS differs from source0..24/game4..28')
        rows, linked = [], set()
        allocated = {r['result'] for r in q.events if r['name'] == 'AObj_get'}
        native_allocated = {r['result'] for r in q.malloc_rows
                            if r['return_pc'] == 0x80007E28 and r['args'][:2] == [AOBJ_BYTES, 4]}
        if allocated != native_allocated:
            raise ValueError('AObj addresses lack exact native sizeof/align malloc provenance')
        for i, node in enumerate(self.body):
            parent = self.view.profile['joints'][i]['parent']
            if q.read(node+0x14) != (self.top if parent is None else self.body[parent]):
                raise ValueError('Actual parent differs from protected ordinary source profile')
            pointer, tracks, entries = q.read(node+0x6C), set(), []
            while pointer:
                if pointer in linked or pointer not in allocated or len(entries) >= 10:
                    raise ValueError('AObj chain is cyclic/aliased/unallocated or exceeds native track domain')
                track, kind = q.read(pointer+4, 1), q.read(pointer+5, 1)
                if not 1 <= track <= 10 or track in tracks:
                    raise ValueError('Native AObj track is invalid or duplicated')
                linked.add(pointer); tracks.add(track)
                entries.append(dict(address=pointer, track=track, kind=kind))
                pointer = q.read(pointer)
            rows.append(dict(source_joint=i, game_joint=i+4, DObj=node, AObjs=entries,
                             anim_joint=q.read(node+0x70), anim_wait_word=q.read(node+0x74)))
            if not self.anim+104 <= rows[-1]['anim_joint'] < self.anim+len(self.loaded_packet):
                raise ValueError('Actual DObj script cursor escapes the current compiled packet')
        pointer, free = q.read(AOBJ_HEAD), set()
        while pointer:
            if pointer in free or pointer in linked or pointer not in allocated:
                raise ValueError('Native AObj free chain is cyclic/foreign or aliases a live body track')
            free.add(pointer)
            pointer = q.read(pointer)
        if allocated-free != linked or q.read(AOBJ_ACTIVE) != len(linked):
            raise ValueError('Real native AObj pool does not account exactly for the live ordinary body')
        if block(q, self.anim, len(self.loaded_packet)) != self.loaded_packet:
            raise ValueError('Native parser changed loaded immutable script bytes')
        self.check_resources()
        return rows

    def pose(self):
        return [[self.q.float_at(node+off) for off in TRS] for node in self.body]

    def advance(self):
        # This is the actual animation/transform path, without later motion
        # event dispatch or registered physics/map/scheduler callbacks.
        self.invoke(0x800E07D4, self.actor)

    def set_quarter_speed(self):
        before = len(self.q.events)
        self.invoke(0x8000BB04, self.actor, float_word(.25))
        if (len([r for r in self.q.events[before:] if r['name'] == 'speed_API']) != 1
                or any(self.q.float_at(node+0x78) != .25 for node in [self.top]+self.body)):
            raise ValueError('Genuine speed API failed to set the complete actual tree')

    def destroy(self):
        self.invoke(0x800D78E8, self.actor)
        self.actor_alive = False
        recovered = self.invoke(0x800D7594)
        if recovered != self.fp:
            raise ValueError('Native Demo destroy did not return this exact FP to the real pool')
        self.invoke(0x800D75EC, recovered)
        self.check_resources()
        allocated = {r['result'] for r in self.q.events if r['name'] == 'AObj_get'}
        free, pointer = set(), self.q.read(AOBJ_HEAD)
        while pointer:
            if pointer in free or pointer not in allocated:
                raise ValueError('Post-destroy AObj free chain is cyclic or foreign')
            free.add(pointer)
            pointer = self.q.read(pointer)
        if free != allocated or self.q.read(AOBJ_ACTIVE) != 0:
            raise ValueError('Native destroy did not restore all actual AObj allocations to its real free pool')

