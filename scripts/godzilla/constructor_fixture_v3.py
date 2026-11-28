"""Execute actual constructor/hidden/matrix paths with bounded pool allocators.

This does not replace the frozen declared-construction loader fixture. Original
setup/animlock/motion flags stay unchanged. In particular, a32-entry descriptor
does not authorize allocating its four aliases when the actual setup mask omits
them. Native DObj/XObj linking, initialization and ejection execute as well.
"""
from collections import Counter
import math
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.rodman.kit_native_fixture import KitRom, KitMips
from scripts.godzilla.native_bank_fixture import need, TRS

O, FP, DESC_ARG = 0x81000000, 0x81001000, 0x81006000
MAIN, COMMON, DESC, MOTION = 0x81A00000, 0x81240000, 0x81241000, 0x81250000
EMPTY_MATERIALS, EMPTY_COSTUME = 0x81242000, 0x81242100
DRAW, MATRIX, PARTS = 0x81100000, 0x81120000, 0x81140000
CHARACTER = 0x81400000
PART_FREE_HEAD = 0x80130D88
COSTUME_SCRATCH = 0x80530AD4  # Captured two halfwords: image_index and special_part_index.
ALIAS_IDS = (32, 33, 34, 35)

ENTRIES = {
    'MakeFighter_parts_fragment': 0x800D8260,
    'setup_parts': 0x800C8DB4,
    'FTParts_native_initialization': 0x800D7604,
    'FTParts_native_return_to_pool': 0x800D767C,
    'SetAnimLocks': 0x800EB6EC,
    'ClearAnimLocks': 0x800EB7F4,
    'native_matrix': 0x800ECDE4,
    'native_sin': 0x800C7840,
    'native_cos': 0x800C78B8,
    'native_DObj_initialize': 0x8000926C,
    'native_DObj_for_GObj': 0x800092D0,
    'native_DObj_child': 0x800093F4,
    'native_DObj_eject': 0x8000948C,
    'native_XObj_initialize': 0x8000855C,
    'native_hidden_create': 0x800E69C4,
    'native_hidden_reparent_TransN': 0x800E6CE0,
    'native_hidden_eject': 0x800E6E00,
}


class ConstructorRom(KitRom):
    @staticmethod
    def offset(address):
        # Actual gcInitDObj anim_wait constant witnessed at PC800092A8.
        if 0x8003DD74 <= address < 0x8003DD78:
            return address - 0x7FFFF400
        # Exact actual resident object functions, defaults/jump table and
        # transform helper. Allocator entries are explicit services below.
        if (0x8000855C <= address < 0x80008CF0 or
                0x8000926C <= address < 0x80009614 or
                0x8000F2FC <= address < 0x8000F364 or
                0x8003B8DC <= address < 0x8003BC00):
            return address - 0x7FFFF400
        # Actual ovl0 setup/initialization and native trig with its real table.
        if (0x800C7840 <= address < 0x800C793C or
                0x800C89BC <= address < 0x800C9050 or
                0x800D4CA0 <= address < 0x800D5E6C):
            return address - 0x80084620
        return KitRom.offset(address)


class ConstructorMips(KitMips):
    def __init__(self, rom):
        super().__init__(rom)
        self.native_entries = Counter()

    def ordinary(self, pc):
        # The interpreter fetches an instruction repeatedly while decoding it.
        # Count each actual ordinary instruction step, not decoder reads.
        if pc in ENTRIES.values():
            self.native_entries[pc] += 1
        return super().ordinary(pc)


class Pools:
    """Only four finite allocator/free services; no object or math result trap."""
    def __init__(self, cpu):
        self.c = cpu
        self.available = {
            'DObj': [DRAW + i * 0x100 for i in reversed(range(96))],
            'XObj': [MATRIX + i * 0x50 for i in reversed(range(96))],
        }
        self.active = {'DObj': set(), 'XObj': set()}
        self.counts = Counter()
        cpu.map(DRAW, bytes([0xA5]) * (96 * 0x100))
        cpu.map(MATRIX, bytes([0xA5]) * (96 * 0x50))
        cpu.map(PARTS, bytes([0xA5]) * (96 * 0xE0))
        cpu.map(PART_FREE_HEAD, PARTS.to_bytes(4, 'big'))
        for i in range(96):
            cpu.write(PARTS + i * 0xE0 + 8, PARTS + (i + 1) * 0xE0 if i < 95 else 0)
        cpu.traps[0x80007F84] = lambda c: self.allocate('DObj', c)
        cpu.traps[0x80008004] = lambda c: self.release('DObj', c)
        cpu.traps[0x80007D5C] = lambda c: self.allocate('XObj', c)
        cpu.traps[0x80007DD8] = lambda c: self.release('XObj', c)

    def allocate(self, kind, cpu):
        need(bool(self.available[kind]), 'Finite ' + kind + ' pool exhausted')
        address = self.available[kind].pop()
        need(address not in self.active[kind], 'Duplicate pool allocation')
        self.active[kind].add(address)
        # Keep recycled/virgin bytes; the actual native initialization must
        # establish the fields it owns. No synthetic mode/TRS/parent writes.
        cpu.r[2] = address
        self.counts['allocate_' + kind] += 1

    def release(self, kind, cpu):
        address = cpu.r[4]
        need(address in self.active[kind], 'Foreign/double pool free: ' + kind)
        self.active[kind].remove(address)
        self.available[kind].append(address)
        self.counts['free_' + kind] += 1


def main_memory(fighter):
    data = bytearray(fighter.main)
    for field, target in fighter.main_int.items():
        struct.pack_into('>I', data, field, MAIN + target)
    # Only the prospective own inline-material descriptor container changes
    # location in fixture memory. Exact native setup/animlock/hidden tables stay.
    struct.pack_into('>I', data, fighter.attr + 0x2D4, COMMON)
    return data


def construct(rom, fighter, descriptors, character_memory, detail):
    need(detail in (1, 2), 'Actual high/low detail only')
    need(len(descriptors) in (28 * 44 + 4, 32 * 44 + 4), 'Actual28/32 own descriptor required')
    c = ConstructorMips(rom)
    # Actual Costumes hook at800C8CE0 resets/increments these two writable
    # halfwords during real material setup. Preserve their native operations;
    # initialize only their exact captured four bytes, not a broad custom bank.
    need(rom.word(COSTUME_SCRATCH) == 0x0000FFFF, 'Actual costume scratch initializer changed')
    c.map(COSTUME_SCRATCH, rom.block(COSTUME_SCRATCH, 4))
    c.map(O, bytes(0x10000))
    c.map(MAIN, main_memory(fighter))
    c.map(CHARACTER, character_memory)
    c.map(DESC, descriptors)
    # The emitted600 proof verifies both own materials inline/no MObjs. Both
    # detail choices point to this same own descriptor for this constructor-only
    # study; this does not qualify a completed LOD/form asset bank.
    # Hidden-body creation indexes these arrays unconditionally even when a
    # material is inline. Real arrays of NULL entries are therefore required;
    # a NULL array pointer would be an invalid resource fixture.
    c.map(EMPTY_MATERIALS, bytes(32 * 4))
    c.map(EMPTY_COSTUME, bytes(32 * 4))
    common = b''.join(struct.pack('>3IB3x', DESC, EMPTY_MATERIALS, EMPTY_COSTUME, 1) for _ in range(2))
    c.map(COMMON, common)
    c.map(MOTION, bytes(12))
    pools = Pools(c)
    c.write(O + 0x84, FP)
    c.write(FP + 4, O)
    c.write(FP + 8, 0x35)  # Actual captured Giga template identity/static table.
    c.write(FP + 0xE, detail, 1)
    c.write(FP + 0x10, 0, 1)  # Actual default costume; accessory path is separate.
    c.write(FP + 0x9C8, MAIN + fighter.attr)
    c.write(FP + 0x190, 0)  # Declared pre-fragment fresh FTStruct; native parts init runs.
    c.r[29] -= 0x100
    c.r[3], c.r[4] = FP, O
    c.r[16], c.r[20], c.r[21], c.r[22] = 0, MAIN + fighter.attr, FP, DESC_ARG
    c.write(c.r[29] + 0x60, O)
    # Actual MakeFighter: clear37 pointers, TopN/create XObj, masked setup,
    # real FTParts init/tags, model/texture IDs, real SetAnimLocks/matrix math.
    try:
        c.run(0x800D8260, stop_at=0x800D8450, limit=1000000)
        need(c.native_entries[ENTRIES['setup_parts']] == 1 and
             c.native_entries[ENTRIES['SetAnimLocks']] == 1,
             'Actual constructor setup and initial SetAnimLocks must execute')
        need(c.native_entries[ENTRIES['FTParts_native_initialization']] > 0 and
             c.native_entries[ENTRIES['native_matrix']] > 0,
             'Real FTParts initialization and native matrices must execute')
    except BaseException as error:
        error.actual_constructor_cpu = c
        error.actual_allocator_counts = dict(pools.counts)
        raise
    return c, pools


def snapshot(c, pools):
    pointers = {g: c.read(FP + 0x8E8 + g * 4) for g in range(37)}
    inverse = {p: g for g, p in pointers.items() if p}
    need(len(inverse) == sum(bool(p) for p in pointers.values()), 'Duplicate actual joint pointers')
    def link(p):
        need(p in (0, 1) or p in inverse, 'Actual DObj link escaped observed native joint array')
        return None if p == 0 else 'GObj-root' if p == 1 else inverse[p]
    nodes = {}
    for game, node in pointers.items():
        if not node:
            continue
        need(node in pools.active['DObj'], 'Joint not owned by actual bounded allocator')
        part = c.read(node + 0x84)
        need(PARTS <= part < PARTS + 96 * 0xE0 and (part - PARTS) % 0xE0 == 0,
             'Native FTParts pointer out of bounded actual pool')
        need(c.read(part + 0xD, 1) == game and c.read(part + 0xE, 1) == 0 and c.read(part + 0xDC) == 0,
             'Actual FTParts tag/anim/accessory initialization differs')
        xobjs = []
        for i in range(c.read(node + 0x56, 1)):
            xobj = c.read(node + 0x58 + i * 4)
            need(xobj in pools.active['XObj'], 'Foreign native XObj pointer')
            xobjs.append(dict(kind=c.read(xobj + 4, 1), state=c.read(xobj + 5, 1)))
        nodes[game] = dict(parent=link(c.read(node + 0x14)), child=link(c.read(node + 0x10)),
            next=link(c.read(node + 8)), prev=link(c.read(node + 0xC)),
            local_TRS_words=[c.read(node + off) for off in TRS], flags=c.read(node + 0x54, 1),
            FTParts_flags=c.read(part + 0xC, 1), native_transform_mode=c.read(part),
            native_transform_aux_word=c.read(part + 4), native_local_matrix_words=[c.read(part + 0x10 + i * 4) for i in range(16)],
            matrix_layout='native4x4 storage; gmCollision writes12 row[0..3]/column[0..2] values, fourth column may retain pool bytes',
            XObjs=xobjs, actual_modelpart_status=None if game < 4 else [c.read(FP + 0x97C + 2 * (game - 4) + i, 1) for i in range(2)])
    need(len(nodes) == len(pools.active['DObj']), 'Allocated DObj outside actual joint ownership')
    return dict(present_game_joints=sorted(nodes), nodes=nodes,
        original_hidden_helper_game9_present=bool(pointers[9]), original_hidden_helper_game31_present=bool(pointers[31]),
        four_descriptor_alias_presence={g: bool(pointers[g]) for g in ALIAS_IDS},
        is_use_animlocks_bit=bool(c.read(FP + 0x190, 1) & 0x10), motion_flags=c.read(FP + 0x198),
        bounded_allocator_counts=dict(pools.counts))


def transition(c, pools, flags):
    """Real hidden dispatch then neutral reset/detach/lock path; no File/player."""
    saved = c.r.copy(), c.f.copy(), c.hi, c.lo, c.condition
    try:
        c.r[29] -= 0x100
        c.r[16], c.r[17], c.r[14] = 0, FP, MOTION
        c.write(MOTION + 8, flags)
        c.write(c.r[29] + 0x80, 0)
        c.run(0x800E75B8, stop_at=0x800E766C, limit=500000)
        before_reset = snapshot(c, pools)
        c.write(c.r[29] + 0x84, MAIN + c.constructor_attr)
        c.write(c.r[29] + 0x90, O)
        c.write(c.r[29] + 0x98, 0)
        c.float_at(c.r[29] + 0x9C, 1.)
        c.run(0x800E766C, stop_at=0x800E77C8, limit=250000)
        # The real FigaTree loader/player is deliberately a separate frozen
        # study. Execute the subsequent actual TransN detach and lock transition.
        c.run(0x800E7808, stop_at=0x800E78A8, limit=500000)
        after = snapshot(c, pools)
        need(after['motion_flags'] == flags, 'Actual hidden dispatcher changed selected flags')
        for row in after['nodes'].values():
            values = [struct.unpack('>f', w.to_bytes(4, 'big'))[0] for w in row['local_TRS_words']]
            need(all(math.isfinite(v) for v in values), 'Actual neutral reset left nonfinite TRS')
        return dict(pre_loader=before_reset, post_native_detach_and_locks=after)
    finally:
        c.r[:], c.f[:], c.hi, c.lo, c.condition = saved
